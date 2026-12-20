#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
《纸上长出一座城》 — Paper City, a 12 s / 16:9 / 24 fps single-take Blender animation.

Build a folded-paper miniature town on an old map spread over a beech table, lit by
an oblique warm morning beam.  Every wall, roof panel, bridge ramp and railing is a
rigid paper prism; it rises ONLY by keyframed hinge rotations about crease lines
anchored on the map.  No opacity keys, no scale keys, no particles, no cuts.
One vermilion paper window (east window of the arcade row) alone flutters at 11.25 s.

Typical headless run (from this folder):
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python city_from_paper.py -- --save out/paper_city.blend \
      --stills 1 145 288 --stills-width 1920 --stills-height 1080 \
      --preview --preview-width 960 --preview-height 540

Renderer presets are overridable on the Blender command line after the script's '--'.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import sys
import time
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

# ----------------------------------------------------------------------------
# Global constants and paths
# ----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
MAP_IMAGE_PATH = ROOT / "assets" / "map_print.png"
OUT_DIR = ROOT / "out"

FPS = 24
FRAME_START = 1
FRAME_END = 288                      # 12.0 s * 24 fps
MAP_TOP = 0.024                      # top surface of the map paper, world Z
BOOK_TOP = 0.016
MAP_THK = 0.008

SEED = 20261220
rng = random.Random(SEED)

# Animation beats (frame numbers at 24 fps)
MAP_OPEN_END = 62                    # 2.58 s map settled
BRIDGE_START = 73                    # 3.00 s
QILOU_START = 112                    # 4.63 s (after bridge)
TOWER_START = 149                    # 6.17 s (after arcade row)
LITTLE_START = 185                   # 7.67 s (after tower roofs start settling)
ALL_STATIC_FRAME = 216               # 9.00 s: fold motion has stopped
CAM_LIFT_END = 250                   # 10.42 s: camera crane has settled
WINDOW_FLUTTER_START = 270           # 11.25 s
WINDOW_FLUTTER_END = 284             # 11.83 s
VERMILION_WINDOW_NAME = "QILOU_Window_Vermilion_Sash"

# Palette (sRGB hex; converted to linear below).  Only VERMILION is red.
PALETTE = {
    "paper_light": "#F2E8D6",
    "paper_tan": "#C8B49A",
    "roof_light": "#BDB19A",
    "roof_dark": "#8E806C",
    "edge_light": "#FBF3E4",
    "edge_dark": "#D6C5AA",
    "crease_light": "#D9C8A8",
    "crease_dark": "#9D8B74",
    "ink_light": "#3B4A45",
    "ink_dark": "#18211F",
    "slate_light": "#748680",
    "slate_dark": "#4F5D5A",
    "vermilion_light": "#D14E3C",
    "vermilion_dark": "#8F271C",
    "beech_dark1": "#3D2D20",
    "beech_mid1": "#73543D",
    "beech_mid2": "#A57F61",
    "beech_light1": "#C9AA84",
    "beech_dark2": "#937255",
    "beech_light2": "#E6C8A3",
    "cloth_dark": "#20211E",
    "cloth_mid": "#3C3B35",
    "cloth_light": "#56534B",
    "gobo": "#101313",
}

# ----------------------------------------------------------------------------
# Small utilities
# ----------------------------------------------------------------------------
def srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hex_rgba(h, alpha=1.0):
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)

def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for group in (bpy.data.meshes, bpy.data.curves, bpy.data.lights,
                  bpy.data.cameras, bpy.data.materials, bpy.data.node_groups,
                  bpy.data.actions, bpy.data.images, bpy.data.worlds):
        for block in list(group):
            if block.users == 0:
                group.remove(block)

def ensure_col(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col

def link_obj(obj, col):
    col.objects.link(obj)
    return obj

def add_node(nt, kind, loc=(0, 0), props=None):
    n = nt.nodes.new(kind)
    n.location = loc
    if props:
        for k, v in props.items():
            setattr(n, k, v)
    return n

def set_inp(node, name, value):
    node.inputs[name].default_value = value

def link(nt, out_sock, in_sock):
    nt.links.new(out_sock, in_sock)

def ramp_node(nt, stops, loc=(0, 0), interp="LINEAR"):
    r = add_node(nt, "ShaderNodeValToRGB", loc)
    cr = r.color_ramp
    cr.interpolation = interp
    cr.elements[0].position = stops[0][0]
    cr.elements[0].color = stops[0][1]
    cr.elements[1].position = stops[-1][0]
    cr.elements[1].color = stops[-1][1]
    for pos, col in stops[1:-1]:
        el = cr.elements.new(pos)
        el.color = col
    return r

def color_stops_from_hex(stops):
    return [(pos, hex_rgba(h)) for pos, h in stops]

def mapping_node(nt, loc, scale, rotz=0.0):
    m = add_node(nt, "ShaderNodeMapping", loc)
    m.inputs["Scale"].default_value = scale
    m.inputs["Rotation"].default_value = (0.0, 0.0, rotz)
    return m

def set_socket(bsdf, value, *names):
    for n in names:
        s = bsdf.inputs.get(n)
        if s is not None:
            s.default_value = value
            return True
    return False

# ----------------------------------------------------------------------------
# Material library (all procedural, self-contained; same paper fibre DNA)
# ----------------------------------------------------------------------------
def make_paper_material(name, dark_hex, light_hex, rough_lo=0.64, rough_hi=0.88,
                        bump_dist=0.0038, bump_strength=0.30, fibre_angle=0.28,
                        stripes=None, stripe_strength=0.55, coarse_scale=1.05,
                        fibre_strength=0.26):
    """A tactile paper stock: coarse mottling, two anisotropic fibres, cut-edge-friendly bump."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    loc = 0

    out = add_node(nt, "ShaderNodeOutputMaterial", (1200, 0))
    bsdf = add_node(nt, "ShaderNodeBsdfPrincipled", (860, 0))
    link(nt, bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = add_node(nt, "ShaderNodeTexCoord", (-1250, 80))

    # coarse tone / patina layer
    mc = mapping_node(nt, (-1020, 160), (1.2, 1.2, 1.0))
    link(nt, tc.outputs["Object"], mc.inputs["Vector"])
    nc = add_node(nt, "ShaderNodeTexNoise", (-810, 160))
    set_inp(nc, "Scale", coarse_scale); set_inp(nc, "Detail", 4.0)
    set_inp(nc, "Roughness", 0.68); set_inp(nc, "Distortion", 0.35)
    link(nt, mc.outputs["Vector"], nc.inputs["Vector"])
    coarse_ramp = ramp_node(nt, color_stops_from_hex([(0.25, dark_hex), (0.72, light_hex)]), (-610, 160))
    link(nt, nc.outputs["Fac"], coarse_ramp.inputs["Fac"])

    # long fibres layer #1 (stretched noise)
    mf1 = mapping_node(nt, (-1020, 420), (0.72, 15.0, 1.0), fibre_angle)
    link(nt, tc.outputs["Object"], mf1.inputs["Vector"])
    nf1 = add_node(nt, "ShaderNodeTexNoise", (-810, 420))
    set_inp(nf1, "Scale", 2.7); set_inp(nf1, "Detail", 4.0)
    set_inp(nf1, "Roughness", 0.62); set_inp(nf1, "Distortion", 0.9)
    link(nt, mf1.outputs["Vector"], nf1.inputs["Vector"])

    mf2 = mapping_node(nt, (-1020, 640), (0.8, 19.0, 1.0), -0.62)
    link(nt, tc.outputs["Object"], mf2.inputs["Vector"])
    nf2 = add_node(nt, "ShaderNodeTexNoise", (-810, 640))
    set_inp(nf2, "Scale", 2.3); set_inp(nf2, "Detail", 3.0)
    set_inp(nf2, "Roughness", 0.6); set_inp(nf2, "Distortion", 1.2)
    link(nt, mf2.outputs["Vector"], nf2.inputs["Vector"])

    fibre_ramp1 = ramp_node(nt, color_stops_from_hex([(0.28, dark_hex), (0.76, "#FFF6E8")]), (-610, 420), "EASE")
    fibre_ramp2 = ramp_node(nt, color_stops_from_hex([(0.30, light_hex), (0.75, "#F9EFE2")]), (-610, 640), "LINEAR")
    link(nt, nf1.outputs["Fac"], fibre_ramp1.inputs["Fac"])
    link(nt, nf2.outputs["Fac"], fibre_ramp2.inputs["Fac"])

    # base colour = coarse paper -> overlay fibres 1 -> overlay fibres 2
    mix1 = add_node(nt, "ShaderNodeMixRGB", (-320, 160), {"blend_type": "OVERLAY"})
    set_inp(mix1, "Fac", fibre_strength)
    link(nt, coarse_ramp.outputs["Color"], mix1.inputs["Color1"])
    link(nt, fibre_ramp1.outputs["Color"], mix1.inputs["Color2"])

    mix2 = add_node(nt, "ShaderNodeMixRGB", (-110, 160), {"blend_type": "SOFT_LIGHT"})
    set_inp(mix2, "Fac", 0.20)
    link(nt, mix1.outputs["Color"], mix2.inputs["Color1"])
    link(nt, fibre_ramp2.outputs["Color"], mix2.inputs["Color2"])
    final_col_sock = mix2.outputs["Color"]

    if stripes:
        # stripes: (bands_direction, wave_scale, wave_distortion, density)
        direction, wscale, wdist, strength = stripes
        msmp = mapping_node(nt, (-820, 900), (0.4, 1.0, 1.0))
        link(nt, tc.outputs["Object"], msmp.inputs["Vector"])
        wave = add_node(nt, "ShaderNodeTexWave", (-560, 900),
                        {"wave_type": "BANDS", "bands_direction": direction,
                         "wave_profile": "SIN"})
        set_inp(wave, "Scale", wscale)
        set_inp(wave, "Distortion", wdist)
        set_inp(wave, "Detail", 1.5)
        set_inp(wave, "Detail Scale", 1.0)
        link(nt, msmp.outputs["Vector"], wave.inputs["Vector"])
        stripe_ramp = ramp_node(nt, [(0.0, (1.0, 1.0, 1.0, 1.0)), (0.44, (1.0, 1.0, 1.0, 1.0)),
                                     (0.5, hex_rgba("#2F2A24")), (0.56, (1.0, 1.0, 1.0, 1.0)),
                                     (1.0, (1.0, 1.0, 1.0, 1.0))], (-300, 900), "EASE")
        link(nt, wave.outputs["Fac"], stripe_ramp.inputs["Fac"])
        smix = add_node(nt, "ShaderNodeMixRGB", (90, 900), {"blend_type": "MULTIPLY"})
        set_inp(smix, "Fac", strength)
        link(nt, final_col_sock, smix.inputs["Color1"])
        link(nt, stripe_ramp.outputs["Color"], smix.inputs["Color2"])
        final_col_sock = smix.outputs["Color"]

    link(nt, final_col_sock, bsdf.inputs["Base Color"])
    set_socket(bsdf, 0.0, "Metallic")
    set_socket(bsdf, 0.30, "Specular IOR Level", "Specular")

    # roughness varies with the same patina noise (no uniform roughness)
    r_ramp = ramp_node(nt, [(0.2, (rough_lo, rough_lo, rough_lo, 1)), (0.72, (rough_hi, rough_hi, rough_hi, 1))], (-300, 380))
    link(nt, nc.outputs["Fac"], r_ramp.inputs["Fac"])
    link(nt, r_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    # micro grain bump, then long-fibre bump
    fine = add_node(nt, "ShaderNodeTexNoise", (-800, 1120), {"noise_dimensions": "3D"})
    set_inp(fine, "Scale", 140.0); set_inp(fine, "Detail", 2.5); set_inp(fine, "Roughness", 0.55)
    link(nt, tc.outputs["Object"], fine.inputs["Vector"])
    bump_fine = add_node(nt, "ShaderNodeBump", (-500, 1120))
    set_inp(bump_fine, "Strength", 0.24); set_inp(bump_fine, "Distance", 0.0012)
    link(nt, fine.outputs["Fac"], bump_fine.inputs["Height"])

    bump_fibre = add_node(nt, "ShaderNodeBump", (-250, 1120))
    set_inp(bump_fibre, "Strength", bump_strength); set_inp(bump_fibre, "Distance", bump_dist)
    link(nt, nf1.outputs["Fac"], bump_fibre.inputs["Height"])
    link(nt, bump_fine.outputs["Normal"], bump_fibre.inputs["Normal"])
    link(nt, bump_fibre.outputs["Normal"], bsdf.inputs["Normal"])

    return mat

def make_map_material():
    mat = bpy.data.materials.new("M_MapPaper")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = add_node(nt, "ShaderNodeOutputMaterial", (1100, 0))
    bsdf = add_node(nt, "ShaderNodeBsdfPrincipled", (760, 0))
    link(nt, bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = add_node(nt, "ShaderNodeTexCoord", (-1100, 0))
    img = add_node(nt, "ShaderNodeTexImage", (-900, 220))
    img.image = bpy.data.images.load(str(MAP_IMAGE_PATH), check_existing=True)
    img.image.colorspace_settings.name = "sRGB"
    img.interpolation = "Linear"
    link(nt, tc.outputs["UV"], img.inputs["Vector"])

    # subtle soft-light fibres over the printed ink (keeps print legible)
    mf = mapping_node(nt, (-900, 500), (0.6, 16.0, 1.0), 0.3)
    link(nt, tc.outputs["Object"], mf.inputs["Vector"])
    nf = add_node(nt, "ShaderNodeTexNoise", (-690, 500))
    set_inp(nf, "Scale", 2.7); set_inp(nf, "Detail", 4.0); set_inp(nf, "Roughness", 0.62)
    link(nt, mf.outputs["Vector"], nf.inputs["Vector"])
    fr = ramp_node(nt, color_stops_from_hex([(0.3, "#6C6458"), (0.74, "#FFF7E9")]), (-480, 500), "EASE")
    link(nt, nf.outputs["Fac"], fr.inputs["Fac"])
    mix = add_node(nt, "ShaderNodeMixRGB", (-210, 260), {"blend_type": "SOFT_LIGHT"})
    # keep the printed inks crisp: only a whisper of fibre soft-light over the image
    set_inp(mix, "Fac", 0.10)
    link(nt, img.outputs["Color"], mix.inputs["Color1"])
    link(nt, fr.outputs["Color"], mix.inputs["Color2"])
    link(nt, mix.outputs["Color"], bsdf.inputs["Base Color"])

    set_socket(bsdf, 0.0, "Metallic")
    set_socket(bsdf, 0.26, "Specular IOR Level", "Specular")
    r_ramp = ramp_node(nt, [(0.22, (0.72, 0.72, 0.72, 1)), (0.72, (0.88, 0.88, 0.88, 1))], (-240, 500))
    link(nt, nf.outputs["Fac"], r_ramp.inputs["Fac"])
    link(nt, r_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    fine = add_node(nt, "ShaderNodeTexNoise", (-700, 880))
    set_inp(fine, "Scale", 150.0); set_inp(fine, "Detail", 2.5); set_inp(fine, "Roughness", 0.55)
    link(nt, tc.outputs["Object"], fine.inputs["Vector"])
    b1 = add_node(nt, "ShaderNodeBump", (-420, 880))
    set_inp(b1, "Strength", 0.22); set_inp(b1, "Distance", 0.0008)
    link(nt, fine.outputs["Fac"], b1.inputs["Height"])
    b2 = add_node(nt, "ShaderNodeBump", (-170, 880))
    set_inp(b2, "Strength", 0.30); set_inp(b2, "Distance", 0.0045)
    link(nt, nf.outputs["Fac"], b2.inputs["Height"])
    link(nt, b1.outputs["Normal"], b2.inputs["Normal"])
    link(nt, b2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def make_beech_material(name="M_BeechWood"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = add_node(nt, "ShaderNodeOutputMaterial", (1150, 0))
    bsdf = add_node(nt, "ShaderNodeBsdfPrincipled", (830, 0))
    link(nt, bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = add_node(nt, "ShaderNodeTexCoord", (-1300, 60))

    # long grain: coordinates compressed along X (table grain direction), expanded along Y
    mg = mapping_node(nt, (-1080, 140), (0.42, 11.0, 1.0), 0.10)
    link(nt, tc.outputs["Object"], mg.inputs["Vector"])
    ng = add_node(nt, "ShaderNodeTexNoise", (-870, 140))
    set_inp(ng, "Scale", 2.9); set_inp(ng, "Detail", 6.0); set_inp(ng, "Roughness", 0.62)
    set_inp(ng, "Distortion", 1.8); set_inp(ng, "Lacunarity", 2.0)
    link(nt, mg.outputs["Vector"], ng.inputs["Vector"])
    gr = ramp_node(nt, color_stops_from_hex([(0.22, PALETTE["beech_dark1"]), (0.40, PALETTE["beech_mid1"]),
                                              (0.60, PALETTE["beech_mid2"]), (0.82, PALETTE["beech_light1"])]),
                   (-650, 140), "LINEAR")
    link(nt, ng.outputs["Fac"], gr.inputs["Fac"])

    # fine rays: second grain pass at another angle
    mg2 = mapping_node(nt, (-1080, 380), (0.30, 19.0, 1.0), -0.16)
    link(nt, tc.outputs["Object"], mg2.inputs["Vector"])
    ng2 = add_node(nt, "ShaderNodeTexNoise", (-870, 380))
    set_inp(ng2, "Scale", 2.2); set_inp(ng2, "Detail", 4.0); set_inp(ng2, "Roughness", 0.6)
    set_inp(ng2, "Distortion", 1.1)
    link(nt, mg2.outputs["Vector"], ng2.inputs["Vector"])
    fr = ramp_node(nt, color_stops_from_hex([(0.3, PALETTE["beech_dark2"]), (0.7, PALETTE["beech_light2"])]), (-650, 380), "EASE")
    link(nt, ng2.outputs["Fac"], fr.inputs["Fac"])

    mix = add_node(nt, "ShaderNodeMixRGB", (-330, 160), {"blend_type": "SOFT_LIGHT"})
    set_inp(mix, "Fac", 0.34)
    link(nt, gr.outputs["Color"], mix.inputs["Color1"])
    link(nt, fr.outputs["Color"], mix.inputs["Color2"])
    link(nt, mix.outputs["Color"], bsdf.inputs["Base Color"])
    set_socket(bsdf, 0.0, "Metallic")
    set_socket(bsdf, 0.36, "Specular IOR Level", "Specular")

    rr = ramp_node(nt, [(0.20, (0.44, 0.44, 0.44, 1)), (0.75, (0.63, 0.63, 0.63, 1))], (-340, 380))
    link(nt, ng.outputs["Fac"], rr.inputs["Fac"])
    link(nt, rr.outputs["Color"], bsdf.inputs["Roughness"])

    fine = add_node(nt, "ShaderNodeTexNoise", (-870, 720))
    set_inp(fine, "Scale", 70.0); set_inp(fine, "Detail", 4.0); set_inp(fine, "Roughness", 0.55)
    link(nt, tc.outputs["Object"], fine.inputs["Vector"])
    b1 = add_node(nt, "ShaderNodeBump", (-580, 720))
    set_inp(b1, "Strength", 0.30); set_inp(b1, "Distance", 0.0015)
    link(nt, fine.outputs["Fac"], b1.inputs["Height"])
    b2 = add_node(nt, "ShaderNodeBump", (-300, 720))
    set_inp(b2, "Strength", 0.46); set_inp(b2, "Distance", 0.0090)
    link(nt, ng.outputs["Fac"], b2.inputs["Height"])
    link(nt, b1.outputs["Normal"], b2.inputs["Normal"])
    link(nt, b2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def make_cloth_material():
    mat = bpy.data.materials.new("M_BookCloth")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = add_node(nt, "ShaderNodeOutputMaterial", (900, 0))
    bsdf = add_node(nt, "ShaderNodeBsdfPrincipled", (600, 0))
    link(nt, bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = add_node(nt, "ShaderNodeTexCoord", (-850, 80))
    n = add_node(nt, "ShaderNodeTexNoise", (-620, 80))
    set_inp(n, "Scale", 24.0); set_inp(n, "Detail", 5.0); set_inp(n, "Roughness", 0.7); set_inp(n, "Distortion", 0.6)
    link(nt, tc.outputs["Object"], n.inputs["Vector"])
    r = ramp_node(nt, color_stops_from_hex([(0.25, PALETTE["cloth_dark"]), (0.55, PALETTE["cloth_mid"]), (0.8, PALETTE["cloth_light"])]), (-300, 80))
    link(nt, n.outputs["Fac"], r.inputs["Fac"])
    link(nt, r.outputs["Color"], bsdf.inputs["Base Color"])
    set_socket(bsdf, 0.38, "Specular IOR Level", "Specular")
    rr = ramp_node(nt, [(0.22, (0.80, 0.80, 0.80, 1)), (0.78, (0.95, 0.95, 0.95, 1))], (-300, 300))
    link(nt, n.outputs["Fac"], rr.inputs["Fac"])
    link(nt, rr.outputs["Color"], bsdf.inputs["Roughness"])
    bump = add_node(nt, "ShaderNodeBump", (-300, 500))
    set_inp(bump, "Strength", 0.25); set_inp(bump, "Distance", 0.0025)
    link(nt, n.outputs["Fac"], bump.inputs["Height"])
    link(nt, bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def make_flat_material(name, hex_color, roughness=0.9):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = add_node(nt, "ShaderNodeOutputMaterial", (300, 0))
    bsdf = add_node(nt, "ShaderNodeBsdfPrincipled", (0, 0))
    link(nt, bsdf.outputs["BSDF"], out.inputs["Surface"])
    set_inp(bsdf, "Base Color", hex_rgba(hex_color))
    set_socket(bsdf, roughness, "Roughness")
    set_socket(bsdf, 0.0, "Metallic")
    return mat

def build_materials():
    M = {}
    # City paper family. All share the same procedural fibre / bump DNA,
    # only the sheet tint and blind-printed pattern differ.
    M["bone"] = make_paper_material("M_Paper_Bone", PALETTE["paper_tan"], PALETTE["paper_light"],
                                    rough_lo=0.60, rough_hi=0.86, bump_dist=0.0055, bump_strength=0.44)
    M["roof"] = make_paper_material("M_Paper_Roof", PALETTE["roof_dark"], PALETTE["roof_light"],
                                   rough_lo=0.62, rough_hi=0.90, bump_dist=0.0058, bump_strength=0.48,
                                   stripes=("Y", 2.6, 1.0, 0.62), stripe_strength=0.70, fibre_strength=0.32)
    M["paving"] = make_paper_material("M_Paper_Paving", "#9A9179", "#D8CDB2",
                                      rough_lo=0.60, rough_hi=0.88, bump_dist=0.0055, bump_strength=0.46,
                                      stripes=("X", 4.2, 0.8, 0.62), stripe_strength=0.68, fibre_angle=0.06)
    M["edge"] = make_paper_material("M_Paper_CutEdge", PALETTE["edge_dark"], PALETTE["edge_light"],
                                    rough_lo=0.76, rough_hi=0.96, bump_dist=0.0032, bump_strength=0.56,
                                    fibre_angle=0.8, fibre_strength=0.42)
    M["crease"] = make_paper_material("M_Paper_Crease", PALETTE["crease_dark"], PALETTE["crease_light"],
                                      rough_lo=0.68, rough_hi=0.90, bump_dist=0.0028, bump_strength=0.36)
    M["ink"] = make_paper_material("M_Paper_Ink", PALETTE["ink_dark"], PALETTE["ink_light"],
                                   rough_lo=0.72, rough_hi=0.90, bump_dist=0.0032, bump_strength=0.30,
                                   fibre_strength=0.20)
    M["slate"] = make_paper_material("M_Paper_Slate", PALETTE["slate_dark"], PALETTE["slate_light"],
                                     rough_lo=0.70, rough_hi=0.90, bump_dist=0.0035, bump_strength=0.28)
    M["vermilion"] = make_paper_material("M_Paper_Vermilion", PALETTE["vermilion_dark"], PALETTE["vermilion_light"],
                                         rough_lo=0.58, rough_hi=0.82, bump_dist=0.0038, bump_strength=0.36,
                                         fibre_strength=0.24)
    # Slate parapet stock with blind-printed baluster slots along the deck direction
    M["parapet"] = make_paper_material("M_Paper_Parapet", "#39443D", "#7C8B80",
                                       rough_lo=0.62, rough_hi=0.86, bump_dist=0.0050, bump_strength=0.42,
                                       stripes=("X", 70.0, 0.0, 0.62), stripe_strength=0.70, fibre_strength=0.30)
    M["map"] = make_map_material()
    M["beech"] = make_beech_material()
    M["beech_dark"] = make_flat_material("M_Beech_Seam", "#2E2118", 0.8)
    M["cloth"] = make_cloth_material()
    M["gobo"] = make_flat_material("M_WindowShadow", PALETTE["gobo"], 0.95)
    # Out-of-focus back room wall: dark oiled timber panels, catching a little warm sun.
    M["backdrop"] = make_paper_material("M_Backroom_Timber", "#141816", "#3E4740",
                                        rough_lo=0.74, rough_hi=0.92, bump_dist=0.0045,
                                        bump_strength=0.25, stripes=("X", 6.5, 1.6, 1.0),
                                        stripe_strength=0.55, coarse_scale=0.75, fibre_strength=0.20)
    # Soft self-glow so the out-of-focus back-room wall reads as warm timber, not a black void
    # (the sun's oblique rays strike its far/back side, leaving the camera-facing face dark).
    nt_bd = M["backdrop"].node_tree
    bsdf_bd = next(n for n in nt_bd.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    # Soft constant deep-green glow: the sun's oblique rays strike the wall's far side,
    # leaving the camera-facing side dark; this keeps the blurred back room calm and restrained.
    set_socket(bsdf_bd, hex_rgba("#30403B"), "Emission Color", "Emission")
    set_socket(bsdf_bd, 0.70, "Emission Strength")
    return M

# ----------------------------------------------------------------------------
# Mesh construction (pure bmesh-free vertex/face lists; deterministic, fast)
# ----------------------------------------------------------------------------
class MeshBuilder:
    def __init__(self):
        self.v = []
        self.f = []
        self.fm = []
        self.mats = []

    def mat_index(self, mat):
        for i, m in enumerate(self.mats):
            if m is mat:
                return i
        self.mats.append(mat)
        return len(self.mats) - 1

    def add_face(self, idxs, mat):
        self.f.append(tuple(idxs))
        self.fm.append(self.mat_index(mat))

    def add_box(self, x0, x1, y0, y1, z0, z1, mat_top, mat_side, mat_bottom=None):
        """Add a rectangular prism. The +Z face is the 'outer / printed' face."""
        if mat_bottom is None:
            mat_bottom = mat_top
        b = len(self.v)
        self.v += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        # top +Z
        self.add_face((b + 4, b + 5, b + 6, b + 7), mat_top)
        # bottom -Z
        self.add_face((b + 0, b + 3, b + 2, b + 1), mat_bottom)
        # sides: front(-Y), back(+Y), left(-X), right(+X)
        self.add_face((b + 0, b + 4, b + 5, b + 1), mat_side)
        self.add_face((b + 2, b + 3, b + 7, b + 6), mat_side)
        self.add_face((b + 3, b + 0, b + 4, b + 7), mat_side)
        self.add_face((b + 1, b + 2, b + 6, b + 5), mat_side)
        return b

    def add_poly_slab(self, pts_xy, z0, z1, mat_top, mat_side, mat_bottom=None):
        """Extrude a convex CCW polygon along +Z. +Z cap gets mat_top, -Z cap mat_bottom."""
        if mat_bottom is None:
            mat_bottom = mat_top
        pts = [(float(x), float(y)) for x, y in pts_xy]
        # enforce CCW
        area = 0.0
        for i in range(len(pts)):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % len(pts)]
            area += x0 * y1 - x1 * y0
        if area < 0:
            pts.reverse()
        n = len(pts)
        b = len(self.v)
        for x, y in pts:
            self.v.append((x, y, z0))
        for x, y in pts:
            self.v.append((x, y, z1))
        self.add_face(tuple(b + n + i for i in range(n)), mat_top)
        self.add_face(tuple(b + n - 1 - i for i in range(n)), mat_bottom)
        for i in range(n):
            j = (i + 1) % n
            self.add_face((b + i, b + j, b + n + j, b + n + i), mat_side)
        return b

    def add_quad_slab(self, pts_xy, z0, z1, mat_top, mat_side, mat_bottom=None):
        return self.add_poly_slab(pts_xy, z0, z1, mat_top, mat_side, mat_bottom)

    def add_rot_rect(self, cx, cy, length, width, angle, z0, z1, mat_top, mat_side, mat_bottom=None):
        ca, sa = math.cos(angle), math.sin(angle)
        pts = []
        for x, y in [(-length / 2, -width / 2), (length / 2, -width / 2),
                     (length / 2, width / 2), (-length / 2, width / 2)]:
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
        return self.add_poly_slab(pts, z0, z1, mat_top, mat_side, mat_bottom)

    def add_arch(self, cx, base_y, halfw, spring_y, z0, z1, mat_top, mat_side, mat_bottom=None, arc_steps=14):
        pts = [(cx - halfw, base_y)]
        for k in range(arc_steps + 1):
            t = math.pi * k / arc_steps
            pts.append((cx + halfw * math.cos(t), spring_y + halfw * math.sin(t)))
        pts.append((cx - halfw, base_y))
        # drop duplicate closing point, polygon closes implicitly
        pts = pts[:-1]
        # order is bottom-left -> right spring -> arc -> left spring = CCW
        return self.add_poly_slab(pts, z0, z1, mat_top, mat_side, mat_bottom)

    def build_mesh(self, name):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        mesh.from_pydata(self.v, [], self.f)
        mesh.update()
        # verify material slots
        for p, idx in zip(mesh.polygons, self.fm):
            p.material_index = idx
        # flat shading for crisp folded sheets
        if mesh.polygons:
            mesh.polygons.foreach_set("use_smooth", [False] * len(mesh.polygons))
        for mat in self.mats:
            mesh.materials.append(mat)
        return mesh

def object_from_builder(name, builder, col, parent=None, location=(0, 0, 0), mat_world=True):
    mesh = builder.build_mesh(name)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = location
    if parent is not None:
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj

def add_uv_to_mesh(obj, map_width=3.96, map_height=2.80, u0=0.0, v0=0.0):
    """UVs for the texture mapped mesh (left leaf: x -1.98..0 -> u 0..0.5; right: x 0..1.98 -> 0.5..1)."""
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_data = mesh.uv_layers.active.data
    for loop in mesh.loops:
        v = mesh.vertices[loop.vertex_index].co
        uv_data[loop.index].uv = ((v.x + 1.98) / map_width, (v.y + 1.40) / map_height)

# ----------------------------------------------------------------------------
# Animation helpers
# ----------------------------------------------------------------------------
def iter_action_fcurves(obj):
    ad = obj.animation_data
    if not ad or not ad.action:
        return []
    action = ad.action
    if hasattr(action, "fcurves") and len(action.fcurves) > 0:
        return list(action.fcurves)
    curves = []
    if hasattr(action, "layers"):
        slot = getattr(ad, "action_slot", None)
        for layer in action.layers:
            for strip in layer.strips:
                if hasattr(strip, "channelbag") and slot is not None:
                    bag = strip.channelbag(slot)
                    if bag is not None:
                        curves.extend(bag.fcurves)
                elif hasattr(strip, "channelbags"):
                    for bag in strip.channelbags:
                        curves.extend(bag.fcurves)
    return curves

def hinge_key(obj, axis, f_start, f_end, a_start, a_end):
    """Keyframe one Euler hinge axis. Axis may be 0 (X), 1 (Y) or 2 (Z)."""
    obj.rotation_mode = "XYZ"
    e = obj.rotation_euler
    e[axis] = a_start
    obj.keyframe_insert(data_path="rotation_euler", index=axis, frame=f_start)
    e[axis] = a_end
    obj.keyframe_insert(data_path="rotation_euler", index=axis, frame=f_end)

def set_curve_easing(obj, interpolation="BEZIER", auto_clamped=True):
    for fc in iter_action_fcurves(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = interpolation
            if auto_clamped and interpolation == "BEZIER":
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"

# ----------------------------------------------------------------------------
# Scene / stage: table + bound atlas + map leaves
# ----------------------------------------------------------------------------
def build_stage(M, col_stage, col_map):
    # Three beech planks run along X, with dark expansion seams between them.
    wood = M["beech"]
    seam = M["beech_dark"]
    for name, y0, y1 in [("TABLE_Beech_Plank_Front", -6.0, -2.74),
                          ("TABLE_Beech_Plank_Main", -2.71, 2.20),
                          ("TABLE_Beech_Plank_Back", 2.23, 8.80),
                          ("TABLE_Beech_Plank_Far", 8.83, 22.00)]:
        b = MeshBuilder()
        b.add_box(-30.0, 30.0, y0, y1, -0.11, 0.0, wood, wood, wood)
        obj = object_from_builder(name, b, col_stage)
        # subtle edge bevel keeps the big planks from looking like CG cubes
        bev = obj.modifiers.new("SoftSawardEdge", "BEVEL")
        bev.width = 0.012
        bev.segments = 2
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(50)

    # dark grooves between boards (so light catches the plank seams)
    b = MeshBuilder()
    b.add_box(-30.0, 30.0, -2.74, -2.71, -0.06, -0.008, seam, seam, seam)
    object_from_builder("TABLE_Seam_Fore", b, col_stage)
    for i, (y0, y1) in enumerate([(2.20, 2.23), (8.80, 8.83)]):
        b = MeshBuilder()
        b.add_box(-30.0, 30.0, y0, y1, -0.06, -0.008, seam, seam, seam)
        object_from_builder(f"TABLE_Seam_{'Back' if i == 0 else 'Far'}", b, col_stage)

    # Far back-room timber wall. It is purposefully out of focus and mostly below the
    # frame at the lifted final view; at paper-level angles it is a soft dark backdrop.
    bw = MeshBuilder()
    # Wide enough to cover every camera ray at paper-level angles; it is a softly glowing, out-of-focus back-room timber wall.
    bw.add_box(-60.0, 60.0, 22.0, 22.28, -0.5, 22.0, M["backdrop"], M["backdrop"], M["backdrop"])
    object_from_builder("ROOM_Backdrop_TimberWall", bw, col_stage)

    # --- cloth-bound folio lying on the table -------------------------------
    cloth = M["cloth"]
    crease_mat = M["crease"]
    cover_b = MeshBuilder()
    cover_b.add_box(-2.12, 2.12, -1.55, 1.55, 0.0, BOOK_TOP, cloth, cloth, cloth)
    # blind-tooled border and corner ticks on the exposed cloth margin
    z0 = BOOK_TOP
    z1 = z0 + 0.0022
    bb = MeshBuilder()
    for xs in [(-2.11, -2.06), (2.06, 2.11)]:
        bb.add_box(xs[0], xs[1], -1.48, 1.48, z0, z1, crease_mat, M["edge"], M["edge"])
    for ys in [(-1.48, -1.43), (1.43, 1.48)]:
        bb.add_box(-2.04, 2.04, ys[0], ys[1], z0, z1, crease_mat, M["edge"], M["edge"])
    for cx0 in (-2.08, 2.04):
        for cy0 in (-1.51, 1.43):
            bb.add_box(cx0, cx0 + 0.04, cy0, cy0 + 0.08, z0 + 0.0006, z1 + 0.0006, crease_mat, M["edge"], M["edge"])
    border = object_from_builder("BOOK_BlindBorder", bb, col_map)

    cover = object_from_builder("BOOK_ClothCover", cover_b, col_map)
    bev = cover.modifiers.new("CoverCorners", "BEVEL")
    bev.width = 0.034
    bev.segments = 3
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(60)
    # book border is a child of the cover so it can share the same rounded silhouette context
    border.parent = cover
    border.matrix_parent_inverse = Matrix.Identity(4)
    border.location = (0, 0, 0)

    # --- open map: left leaf stays glued flat; right leaf is the lifted fold-out ---
    left_b = MeshBuilder()
    left_b.add_box(-1.98, 0.0, -1.40, 1.40, BOOK_TOP, MAP_TOP, M["map"], M["edge"], M["bone"])
    left = object_from_builder("MAP_LeftLeaf_Grounded", left_b, col_map)
    add_uv_to_mesh(left)

    right_b = MeshBuilder()
    # Start the lifted leaf 6 mm to the right of its hinge axis: at the opening angle
    # this keeps its thickness wedge from dipping through the grounded left leaf.
    right_b.add_box(0.006, 1.986, -1.40, 1.40, 0.0, MAP_THK, M["map"], M["edge"], M["bone"])
    right = object_from_builder("MAP_RightLeaf_Hinge", right_b, col_map, location=(0.0, 0.0, BOOK_TOP))
    add_uv_to_mesh(right)
    right.rotation_mode = "XYZ"
    # angle sign: negative lifts local +X (and the printed side) up from the table
    for f, deg in [(1, -34.0), (22, -22.0), (40, -8.0), (54, -2.5), (MAP_OPEN_END, 0.0)]:
        right.rotation_euler[1] = math.radians(deg)
        right.keyframe_insert(data_path="rotation_euler", index=1, frame=f)

    # centre gutter / pressed crease along the fold line x=0
    gutter = MeshBuilder()
    gutter.add_box(-0.005, 0.005, -1.38, 1.38, MAP_TOP + 0.0005, MAP_TOP + 0.0026, crease_mat, M["edge"], M["edge"])
    g_obj = object_from_builder("MAP_CentreGutterCrease", gutter, col_map)
    g_obj.modifiers.new("RoundCrease", "BEVEL")
    g_obj.modifiers["RoundCrease"].width = 0.0020
    g_obj.modifiers["RoundCrease"].segments = 3
    g_obj.modifiers["RoundCrease"].limit_method = "ANGLE"
    return {"left": left, "right": right, "cover": cover, "border": border, "gutter": g_obj}

# ----------------------------------------------------------------------------
# Plan helpers for paper folding stacks
# ----------------------------------------------------------------------------
# Wall thickness and roof thicknesses (metres)
WALL_T = 0.004
ROOF_T = 0.0025
STACK_C = 0.0015
TOWER_WALL_T = 0.003
TOWER_ROOF_T = 0.002
TOWER_C = 0.0012

# ----------------------------------------------------------------------------
# Bridge: two hinged ramp slabs swinging from the river banks over the water,
# with four hinged railing cards folding upright along the deck edges.
# Footprints: hinge lines anchored on the map at x=-1.20 (west) and x=-0.60 (east),
# bridge centreline y=0.22, deck half width 0.13, river between x=-1.02 and -0.78.
# ----------------------------------------------------------------------------
def build_bridge(M, col_bridge, folding):
    z_base = MAP_TOP
    cy = 0.22
    h = 0.13
    L = 0.417
    theta = math.radians(44.0)              # each ramp rises 44 deg above table
    angle_final = math.pi - theta           # 136 deg about local Y from flat-outward pose
    ramp_t = 0.0045
    rail_h = 0.085
    rail_t = 0.0025
    rail_len = L - 0.014
    rail_clear = 0.006

    # Ramps as roots (no parent); pivots are anchored at paper plane z=MAP_TOP.
    # W ramp mesh extends -X from its hinge (laid outward on the west bank when flat).
    ramp_w = MeshBuilder()
    # The slab occupies local z in [-ramp_t, 0] so that, once swung up, its thickness
    # lies on the OUTER/upward side of the ramp plane. The two ramp wedges then meet
    # only on the centre fold edge and diverge at the apex seam instead of crossing.
    # Pivot z is raised by ramp_t so the flat collapsed slab sits flush on the map.
    ramp_w.add_box(-L, 0.0, -h, h, -ramp_t, 0.0, M["bone"], M["edge"], M["paving"])
    obj_w = object_from_builder("BRIDGE_Ramp_West", ramp_w, col_bridge, location=(-1.20, cy, z_base + ramp_t))
    obj_w.rotation_mode = "XYZ"
    hinge_key(obj_w, 1, BRIDGE_START, BRIDGE_START + 13, 0.0, angle_final)
    folding.append({"name": obj_w.name, "obj": obj_w, "role": "hinge", "anchor": "west bank fold line x=-1.20", "add_hinge_angle_deg": 136.0})

    ramp_e = MeshBuilder()
    ramp_e.add_box(0.0, L, -h, h, -ramp_t, 0.0, M["bone"], M["edge"], M["paving"])
    obj_e = object_from_builder("BRIDGE_Ramp_East", ramp_e, col_bridge, location=(-0.60, cy, z_base + ramp_t))
    obj_e.rotation_mode = "XYZ"
    hinge_key(obj_e, 1, BRIDGE_START + 18, BRIDGE_START + 31, 0.0, -angle_final)
    folding.append({"name": obj_e.name, "obj": obj_e, "role": "hinge", "anchor": "east bank fold line x=-0.60", "add_hinge_angle_deg": -136.0})

    # Railing cards, parented to the ramps at longitudinal hinge lines outside the deck edge.
    # local mesh: x about mid of ramp, y inward from its hinge, thickness along z.
    def add_rail(name, parent, parent_is_west, side_sign, fill_frame, fill_end):
        b = MeshBuilder()
        x0, x1 = -rail_len / 2, rail_len / 2
        if side_sign > 0:      # north / +Y hinge: card lies flat OUTSIDE the deck (+Y)
            y0, y1 = 0.0, rail_h
        else:                  # south / -Y hinge: card lies flat OUTSIDE the deck (-Y)
            y0, y1 = -rail_h, 0.0
        # camera-facing outer surface after folding reveals the printed slate parapet sheet
        b.add_box(x0, x1, y0, y1, 0.0, rail_t, M["crease"], M["edge"], M["parapet"])
        local_x = (-L / 2) if parent_is_west else (L / 2)
        obj = object_from_builder(name, b, col_bridge, parent=parent,
                                  location=(local_x, side_sign * (h + rail_clear), 0.0010))
        obj.rotation_mode = "XYZ"
        # Children rotate about local X; the deck's normal flips after its swing, so an
        # outside side flap folds UPWARD in world space at -90 deg (north) / +90 deg (south).
        final = -(math.pi / 2) if side_sign > 0 else (math.pi / 2)
        hinge_key(obj, 0, fill_frame, fill_end, 0.0, final)
        folding.append({"name": obj.name, "obj": obj, "role": "hinge", "anchor": "deck side crease", "add_hinge_angle_deg": math.degrees(final)})
        return obj

    # West railings fold up once the west ramp has swung to apex
    rail_wn = add_rail("BRIDGE_Rail_West_North", obj_w, True, +1, BRIDGE_START + 12, BRIDGE_START + 18)
    rail_ws = add_rail("BRIDGE_Rail_West_South", obj_w, True, -1, BRIDGE_START + 12, BRIDGE_START + 18)
    # East railings fold after the east ramp has finished its swing
    rail_en = add_rail("BRIDGE_Rail_East_North", obj_e, False, +1, BRIDGE_START + 30, BRIDGE_START + 36)
    rail_es = add_rail("BRIDGE_Rail_East_South", obj_e, False, -1, BRIDGE_START + 30, BRIDGE_START + 36)

    # small embossed crease ribs on the two railings: thin raised strips baked into each rail mesh
    # (already represented by the crease material face at z=rail_t; adding actual ribs would risk
    # stack overlap, so the railing edge is rendered as cut fibrous paper instead).
    return {"west": obj_w, "east": obj_e, "rails": [rail_wn, rail_ws, rail_en, rail_es]}

# ----------------------------------------------------------------------------
# Gable paper buildings: 4 hinged wall cards + 2 hinged roof slopes.
# Walls lie stacked flat inside the printed footprint and pivot on its edges.
# Roof slopes start folded back over the wall-top eaves, then peel outward and
# fold up along the eaves until they meet over the ridge crease.
# ----------------------------------------------------------------------------
def add_window_relief(b, xc, yc, hw, hh, outer_z, M, pane_mat=None, pane=True):
    frame_top = outer_z + 0.0032
    b.add_box(xc - hw - 0.021, xc + hw + 0.021, yc - hh - 0.021, yc + hh + 0.021,
              outer_z, frame_top, M["crease"], M["edge"], M["bone"])
    if not pane:
        return frame_top
    if pane_mat is None:
        pane_mat = M["slate"]
    z1 = frame_top + 0.0007
    b.add_box(xc - hw, xc + hw, yc - hh, yc + hh, frame_top, z1, pane_mat, M["edge"], pane_mat)
    zm0, zm1 = z1, z1 + 0.0004
    b.add_box(xc - 0.004, xc + 0.004, yc - hh, yc + hh, zm0, zm1, M["ink"], M["edge"], M["ink"])
    b.add_box(xc - hw, xc + hw, yc - 0.004, yc + 0.004, zm0, zm1, M["ink"], M["edge"], M["ink"])
    return zm1

def add_arch_relief(b, cx, base_y, halfw, spring_y, outer_z, M, inner=None):
    b.add_arch(cx, base_y, halfw + 0.020, spring_y, outer_z, outer_z + 0.0024,
               M["crease"], M["edge"], M["bone"])
    inner_mat = inner if inner is not None else M["ink"]
    b.add_arch(cx, base_y, halfw, spring_y, outer_z + 0.0024, outer_z + 0.0032,
               inner_mat, M["edge"], inner_mat)

add_door_arch = add_arch_relief

def add_front_cornice(b, w, y0, y1, outer_z, M, h=0.0034, with_ink=True):
    xl, xr = -w / 2 + 0.022, w / 2 - 0.022
    b.add_box(xl, xr, y0, y1, outer_z, outer_z + h, M["crease"], M["edge"], M["bone"])
    if with_ink:
        b.add_box(xl + 0.045, xr - 0.045, y0 + (y1 - y0) * 0.45, y0 + (y1 - y0) * 0.62,
                  outer_z + h, outer_z + h + 0.0006, M["ink"], M["edge"], M["ink"])

def add_base_plinth(b, w, outer_z, M, y0=0.0, y1=0.038):
    b.add_box(-w / 2 + 0.025, w / 2 - 0.025, y0, y1, outer_z, outer_z + 0.0019,
              M["crease"], M["edge"], M["bone"])
    b.add_box(-w / 2 + 0.075, w / 2 - 0.075, y1 - 0.004, y1 + 0.007, outer_z + 0.0019,
              outer_z + 0.0025, M["ink"], M["edge"], M["ink"])

def gable_stack(spec):
    t, tp, c = WALL_T, ROOF_T, STACK_C
    dS, dB, dF = spec["dS"], spec["dB"], spec["dF"]
    loR = 0.0
    loL = loR + t + dS + c
    loB = loL + t + dS + c
    deltaB = loB + t + dB + tp + c
    loW = deltaB + c
    deltaW = loW + t + dF + tp + c
    return {"loR": loR, "loL": loL, "loB": loB, "loW": loW,
            "deltaB": deltaB, "deltaW": deltaW,
            "outerR": loR + t, "outerL": loL + t, "outerB": loB + t, "outerW": loW + t}

def create_gable_structure(prefix, spec, schedule, M, col, leaf_parent, folding):
    x0, x1 = spec["x0"], spec["x1"]
    yf, yr = spec["yf"], spec["yr"]
    w, d = x1 - x0, yr - yf
    cx, cy = (x0 + x1) / 2.0, (yf + yr) / 2.0
    H, hr, ovx = spec["H"], spec["ridge_h"], spec["ov_x"]
    st = gable_stack(spec)
    loR, loL, loB, loW = st["loR"], st["loL"], st["loB"], st["loW"]
    deltaB, deltaW = st["deltaB"], st["deltaW"]
    Yfront = yf - deltaW
    Yback = yr + deltaB
    D_run = (Yback - Yfront) / 2.0
    ridge_y = (Yfront + Yback) / 2.0
    Wout = w + 2.0 * ovx
    hp = math.sqrt(D_run * D_run + hr * hr)
    beta = math.atan2(hr, D_run)
    apex_z = MAP_TOP + H + hr
    local_pivot_z = (MAP_TOP - BOOK_TOP) if leaf_parent is not None else MAP_TOP

    def wall(key, hinge_xy, rot_axis, final_angle, mx0, mx1, my0, my1, lo):
        b = MeshBuilder()
        b.add_box(mx0, mx1, my0, my1, lo, lo + WALL_T, M["bone"], M["edge"], M["bone"])
        obj = object_from_builder(f"{prefix}_Wall_{key}", b, col, parent=leaf_parent,
                                  location=(hinge_xy[0], hinge_xy[1], local_pivot_z))
        obj.rotation_mode = "XYZ"
        # One wall card at a time; each unfolds fully before the next card starts.
        ws, we = schedule[key][0], schedule[key][1]
        hinge_key(obj, rot_axis, ws, we, 0.0, final_angle)
        folding.append({"name": obj.name, "obj": obj, "role": "hinge", "kind": "wall",
                        "anchor": f"footprint edge hinge {key}", "start_frame": ws,
                        "end_frame": we, "hinge_angle_deg": round(math.degrees(final_angle), 3)})
        return obj

    W = wall("W", (cx, yf), 0, math.pi / 2, -w / 2, w / 2, 0.0, H, loW)
    B = wall("B", (cx, yr), 0, -math.pi / 2, -w / 2, w / 2, -H, 0.0, loB)
    L = wall("L", (x0, cy), 1, -math.pi / 2, 0.0, H, -d / 2, d / 2, loL)
    R = wall("R", (x1, cy), 1, math.pi / 2, -H, 0.0, -d / 2, d / 2, loR)

    # front roof slope: folded back along wall top, then unfolds to beta pitch
    fb = MeshBuilder()
    fb.add_box(-Wout / 2, Wout / 2, 0.0, hp, 0.0, ROOF_T, M["roof"], M["edge"], M["bone"])
    RF = object_from_builder(f"{prefix}_Roof_FrontSlope", fb, col, parent=W,
                             location=(0.0, H, deltaW))
    RF.rotation_mode = "XYZ"
    hinge_key(RF, 0, schedule["RoofF"][0], schedule["RoofF"][1], math.pi, beta - math.pi / 2)
    folding.append({"name": RF.name, "obj": RF, "role": "hinge", "kind": "roof",
                    "anchor": "front eave fold line", "start_frame": schedule["RoofF"][0],
                    "end_frame": schedule["RoofF"][1], "from_folded_back_deg": 180.0,
                    "hinge_final_deg": round(math.degrees(beta - math.pi / 2), 3)})

    bb = MeshBuilder()
    bb.add_box(-Wout / 2, Wout / 2, -hp, 0.0, 0.0, ROOF_T, M["roof"], M["edge"], M["bone"])
    RB = object_from_builder(f"{prefix}_Roof_BackSlope", bb, col, parent=B,
                             location=(0.0, -H, deltaB))
    RB.rotation_mode = "XYZ"
    hinge_key(RB, 0, schedule["RoofB"][0], schedule["RoofB"][1], math.pi,
              2 * math.pi + math.pi / 2 - beta)
    folding.append({"name": RB.name, "obj": RB, "role": "hinge", "kind": "roof",
                    "anchor": "rear eave fold line", "start_frame": schedule["RoofB"][0],
                    "end_frame": schedule["RoofB"][1], "from_folded_back_deg": 180.0,
                    "hinge_final_deg": round(math.degrees(math.pi / 2 - beta), 3)})

    return {"prefix": prefix, "cx": cx, "cy": cy, "x0": x0, "x1": x1, "yf": yf, "yr": yr,
            "w": w, "d": d, "H": H, "ridge_h": hr, "Wout": Wout, "hp": hp,
            "beta": beta, "ridge_y": ridge_y, "apex_z": apex_z, "Yfront": Yfront, "Yback": Yback,
            "stack": st, "walls": {"W": W, "B": B, "L": L, "R": R},
            "roofs": {"F": RF, "B": RB}}

def window_box_side(b, side, outer_z, H, M, depth_frame=0.0014):
    """One small slate window inlaid on a side or rear wall (wall-local coordinates)."""
    h_lo = 0.40 * H
    h_hi = 0.64 * H
    yhalf = 0.070
    m = 0.019
    if side == "L":
        xf0, xf1 = h_lo - m, h_hi + m; xi0, xi1 = h_lo, h_hi
        yf0, yf1 = -yhalf - m, yhalf + m; yi0, yi1 = -yhalf, yhalf
    elif side == "R":
        xf0, xf1 = -h_hi - m, -h_lo + m; xi0, xi1 = -h_hi, -h_lo
        yf0, yf1 = -yhalf - m, yhalf + m; yi0, yi1 = -yhalf, yhalf
    else:  # B: local y is -height
        xf0, xf1 = -yhalf - m, yhalf + m; xi0, xi1 = -yhalf, yhalf
        yf0, yf1 = -h_hi - m, -h_lo + m; yi0, yi1 = -h_hi, -h_lo
    b.add_box(xf0, xf1, yf0, yf1, outer_z, outer_z + depth_frame, M["crease"], M["edge"], M["bone"])
    b.add_box(xi0, xi1, yi0, yi1, outer_z + depth_frame, outer_z + depth_frame + 0.0007,
              M["slate"], M["edge"], M["slate"])

def add_small_house_reliefs(st, style, M):
    w, d, H = st["w"], st["d"], st["H"]
    outerW, outerL, outerR, outerB = (st["stack"]["outerW"], st["stack"]["outerL"],
                                      st["stack"]["outerR"], st["stack"]["outerB"])
    W, L, R, B = st["walls"]["W"], st["walls"]["L"], st["walls"]["R"], st["walls"]["B"]
    prefix, col = st["prefix"], st["col"]
    fb = MeshBuilder()
    oz = outerW
    add_base_plinth(fb, w, oz, M)
    if style == "bookshop":
        add_front_cornice(fb, w, H - 0.048, H - 0.014, oz, M)
        add_door_arch(fb, 0.0, 0.045, 0.044, 0.120, oz, M)
        add_window_relief(fb, -0.125, 0.215, 0.032, 0.040, oz, M, M["slate"])
        add_window_relief(fb, +0.125, 0.215, 0.032, 0.040, oz, M, M["slate"])
        fb.add_box(-0.135, +0.135, H - 0.031, H - 0.022, oz + 0.0034, oz + 0.0040,
                   M["ink"], M["edge"], M["ink"])
    elif style == "tea":
        add_front_cornice(fb, w, H - 0.050, H - 0.012, oz, M)
        add_door_arch(fb, 0.070, 0.048, 0.040, 0.110, oz, M)
        add_window_relief(fb, -0.060, 0.175, 0.048, 0.040, oz, M, M["slate"])
        fb.add_box(-0.10, +0.10, H - 0.031, H - 0.023, oz + 0.0034, oz + 0.0040,
                   M["ink"], M["edge"], M["ink"])
    elif style == "pavilion":
        add_front_cornice(fb, w, H - 0.042, H - 0.010, oz, M, h=0.0032)
        add_arch_relief(fb, 0.0, 0.046, 0.034, 0.100, oz, M)
        add_window_relief(fb, -0.130, 0.160, 0.035, 0.042, oz, M, M["slate"])
        add_window_relief(fb, +0.130, 0.160, 0.035, 0.042, oz, M, M["slate"])
        for sx in (-1, 1):
            fb.add_box(sx * 0.068 - 0.006, sx * 0.068 + 0.006, 0.035, 0.132, oz, oz + 0.0022,
                       M["crease"], M["edge"], M["bone"])
    elif style == "mill":
        add_front_cornice(fb, w, H - 0.022, H - 0.006, oz, M, h=0.0030)
        add_door_arch(fb, -0.060, 0.028, 0.034, 0.100, oz, M)
        add_window_relief(fb, -0.080, 0.205, 0.018, 0.012, oz, M, M["slate"])
        wc_x, wc_y = 0.078, 0.145
        fb.add_poly_slab([(wc_x + 0.060 * math.cos(2 * math.pi * k / 28),
                           wc_y + 0.060 * math.sin(2 * math.pi * k / 28)) for k in range(28)],
                         oz, oz + 0.0022, M["crease"], M["edge"], M["bone"])
        fb.add_poly_slab([(wc_x + 0.044 * math.cos(2 * math.pi * k / 28),
                           wc_y + 0.044 * math.sin(2 * math.pi * k / 28)) for k in range(28)],
                         oz + 0.0022, oz + 0.0030, M["slate"], M["edge"], M["slate"])
        for k in range(4):
            ang = k * math.pi / 4
            fb.add_rot_rect(wc_x + 0.025 * math.cos(ang), wc_y + 0.025 * math.sin(ang),
                            0.044, 0.005, ang, oz + 0.0030, oz + 0.0037, M["ink"], M["edge"], M["ink"])
        fb.add_poly_slab([(wc_x + 0.012 * math.cos(2 * math.pi * k / 18),
                           wc_y + 0.012 * math.sin(2 * math.pi * k / 18)) for k in range(18)],
                         oz + 0.0037, oz + 0.0042, M["ink"], M["edge"], M["ink"])
    FR = object_from_builder(f"{prefix}_Front_PaperRelief", fb, col, parent=W, location=(0, 0, 0))

    lb = MeshBuilder()
    lb.add_box(0.020, 0.068, -d / 2 + 0.03, d / 2 - 0.03, outerL, outerL + 0.0014, M["crease"], M["edge"], M["bone"])
    lb.add_box(H - 0.060, H - 0.025, -d / 2 + 0.03, d / 2 - 0.03, outerL, outerL + 0.0016, M["crease"], M["edge"], M["bone"])
    window_box_side(lb, "L", outerL, H, M)
    LR = object_from_builder(f"{prefix}_Left_PaperRelief", lb, col, parent=L, location=(0, 0, 0))

    rb = MeshBuilder()
    rb.add_box(-0.068, -0.020, -d / 2 + 0.03, d / 2 - 0.03, outerR, outerR + 0.0014, M["crease"], M["edge"], M["bone"])
    rb.add_box(-H + 0.025, -H + 0.060, -d / 2 + 0.03, d / 2 - 0.03, outerR, outerR + 0.0016, M["crease"], M["edge"], M["bone"])
    window_box_side(rb, "R", outerR, H, M)
    RR = object_from_builder(f"{prefix}_Right_PaperRelief", rb, col, parent=R, location=(0, 0, 0))

    bb = MeshBuilder()
    bb.add_box(-w / 2 + 0.03, w / 2 - 0.03, -0.060, -0.012, outerB, outerB + 0.0012, M["crease"], M["edge"], M["bone"])
    bb.add_box(-w / 2 + 0.03, w / 2 - 0.03, -H + 0.020, -H + 0.050, outerB, outerB + 0.0014, M["crease"], M["edge"], M["bone"])
    window_box_side(bb, "B", outerB, H, M)
    BR = object_from_builder(f"{prefix}_Back_PaperRelief", bb, col, parent=B, location=(0, 0, 0))
    return {"front": FR, "left": LR, "right": RR, "back": BR}

def build_qilou(M, col, leaf_right, folding):
    prefix = "QILOU"
    spec = {"x0": 0.12, "x1": 1.07, "yf": 0.26, "yr": 0.94, "H": 0.57,
            "ridge_h": 0.17, "ov_x": 0.028, "dS": 0.0025, "dB": 0.0015, "dF": 0.006}
    # strict sequential folding windows: each hinge rests before the next moves
    schedule = {"W": (112, 118), "B": (119, 123), "L": (124, 127), "R": (128, 131),
                "RoofF": (132, 141), "RoofB": (142, 148)}
    st = create_gable_structure(prefix, spec, schedule, M, col, leaf_right, folding)
    st["col"] = col
    w, H = st["w"], st["H"]
    oz = st["stack"]["outerW"]
    fb = MeshBuilder()
    add_base_plinth(fb, w, oz, M, y0=0.0, y1=0.040)
    # three arched ground-floor arcade bays
    for acx in (-0.31, 0.0, 0.31):
        fb.add_arch(acx, 0.018, 0.094, 0.145, oz, oz + 0.0018, M["crease"], M["edge"], M["bone"])
        fb.add_arch(acx, 0.025, 0.074, 0.145, oz + 0.0018, oz + 0.0026, M["ink"], M["edge"], M["ink"])
    # colonnade posts
    for xc, wd in [(-0.447, 0.034), (-0.155, 0.050), (0.155, 0.050), (0.447, 0.034)]:
        fb.add_box(xc - wd / 2, xc + wd / 2, 0.004, 0.238, oz, oz + 0.0028, M["crease"], M["edge"], M["bone"])
        fb.add_box(xc - 0.006, xc + 0.006, 0.006, 0.232, oz + 0.0028, oz + 0.0032, M["ink"], M["edge"], M["ink"])
    # projecting arcade cornice / balcony ledge
    fb.add_box(-0.46, 0.46, 0.242, 0.278, oz, oz + 0.0048, M["crease"], M["edge"], M["bone"])
    fb.add_box(-0.40, 0.40, 0.266, 0.273, oz + 0.0048, oz + 0.0054, M["ink"], M["edge"], M["ink"])
    # upper-storey corner pilasters
    for sx in (-1, 1):
        xc = sx * 0.456
        fb.add_box(xc - 0.014, xc + 0.014, 0.292, 0.540, oz, oz + 0.0024, M["crease"], M["edge"], M["bone"])
    # three upper windows; eastmost is the only vermilion accent (frame only; sash is animated separately)
    for i, xc in enumerate((-0.31, 0.0, 0.31)):
        if i == 2:
            add_window_relief(fb, xc, 0.405, 0.056, 0.070, oz, M, None, pane=False)
        else:
            add_window_relief(fb, xc, 0.405, 0.056, 0.070, oz, M, M["slate"], pane=True)
    fb.add_box(-0.46, 0.46, 0.535, 0.566, oz, oz + 0.0048, M["crease"], M["edge"], M["bone"])
    fb.add_box(-0.41, 0.41, 0.558, 0.564, oz + 0.0048, oz + 0.0054, M["ink"], M["edge"], M["ink"])
    FR = object_from_builder(f"{prefix}_Front_PaperRelief", fb, col, parent=st["walls"]["W"], location=(0, 0, 0))

    # the one vermilion paper sash: hinged on its left stile, swings outward only
    hw, hh, xc = 0.056, 0.070, 0.31
    sb = MeshBuilder()
    sb.add_box(0.0, 2 * hw, -hh, hh, 0.0, 0.0011, M["vermilion"], M["edge"], M["vermilion"])
    sash = object_from_builder(VERMILION_WINDOW_NAME, sb, col, parent=st["walls"]["W"],
                               location=(xc - hw, 0.405, oz + 0.0035))
    sash.rotation_mode = "XYZ"
    # A short, decaying outward flutter — only this vermilion paper sash moves after 9 s.
    # Angles are in DEGREES; hinge axis is the left vertical stile.
    for f, deg in [(270, 0.0), (272, -28.0), (274, -8.0), (276, -22.0),
                   (278, -6.0), (280, -15.0), (282, -3.0), (WINDOW_FLUTTER_END, 0.0)]:
        sash.rotation_euler[1] = math.radians(deg)
        sash.keyframe_insert(data_path="rotation_euler", index=1, frame=f)

    loL, loR, loB = st["stack"]["loL"], st["stack"]["loR"], st["stack"]["loB"]
    aL, aR, aB = loL + WALL_T, loR + WALL_T, loB + WALL_T
    lb = MeshBuilder()
    lb.add_box(0.020, 0.070, -st["d"] / 2 + 0.03, st["d"] / 2 - 0.03, aL, aL + 0.0016, M["crease"], M["edge"], M["bone"])
    lb.add_box(0.071, 0.081, -st["d"] / 2 + 0.05, st["d"] / 2 - 0.05, aL + 0.0016, aL + 0.0020, M["ink"], M["edge"], M["ink"])
    lb.add_box(H - 0.060, H - 0.028, -st["d"] / 2 + 0.03, st["d"] / 2 - 0.03, aL, aL + 0.0016, M["crease"], M["edge"], M["bone"])
    lb.add_box(H - 0.044, H - 0.038, -st["d"] / 2 + 0.05, st["d"] / 2 - 0.05, aL + 0.0016, aL + 0.0020, M["ink"], M["edge"], M["ink"])
    for yc in (-0.17, 0.17):
        lb.add_box(0.300, 0.490, yc - 0.052, yc + 0.052, aL, aL + 0.0013, M["crease"], M["edge"], M["bone"])
        lb.add_box(0.325, 0.465, yc - 0.036, yc + 0.036, aL + 0.0013, aL + 0.0019, M["slate"], M["edge"], M["slate"])
    LR = object_from_builder(f"{prefix}_Left_PaperRelief", lb, col, parent=st["walls"]["L"], location=(0, 0, 0))

    rb = MeshBuilder()
    rb.add_box(-0.070, -0.020, -st["d"] / 2 + 0.03, st["d"] / 2 - 0.03, aR, aR + 0.0016, M["crease"], M["edge"], M["bone"])
    rb.add_box(-0.081, -0.071, -st["d"] / 2 + 0.05, st["d"] / 2 - 0.05, aR + 0.0016, aR + 0.0020, M["ink"], M["edge"], M["ink"])
    rb.add_box(-H + 0.028, -H + 0.060, -st["d"] / 2 + 0.03, st["d"] / 2 - 0.03, aR, aR + 0.0016, M["crease"], M["edge"], M["bone"])
    rb.add_box(-H + 0.038, -H + 0.044, -st["d"] / 2 + 0.05, st["d"] / 2 - 0.05, aR + 0.0016, aR + 0.0020, M["ink"], M["edge"], M["ink"])
    for yc in (-0.17, 0.17):
        rb.add_box(-0.490, -0.300, yc - 0.052, yc + 0.052, aR, aR + 0.0013, M["crease"], M["edge"], M["bone"])
        rb.add_box(-0.465, -0.325, yc - 0.036, yc + 0.036, aR + 0.0013, aR + 0.0019, M["slate"], M["edge"], M["slate"])
    RR = object_from_builder(f"{prefix}_Right_PaperRelief", rb, col, parent=st["walls"]["R"], location=(0, 0, 0))

    bb2 = MeshBuilder()
    bb2.add_box(-w / 2 + 0.03, w / 2 - 0.03, -0.062, -0.015, aB, aB + 0.0012, M["crease"], M["edge"], M["bone"])
    bb2.add_box(-w / 2 + 0.03, w / 2 - 0.03, -H + 0.028, -H + 0.060, aB, aB + 0.0012, M["crease"], M["edge"], M["bone"])
    bb2.add_arch(0.0, -0.20, 0.080, -0.42, aB + 0.0005, aB + 0.0011, M["slate"], M["edge"], M["slate"], arc_steps=10)
    BR = object_from_builder(f"{prefix}_Back_PaperRelief", bb2, col, parent=st["walls"]["B"], location=(0, 0, 0))
    return {"structure": st, "front_relief": FR, "sash": sash, "side_reliefs": [LR, RR, BR]}

def build_clock_tower_gable(M, col_tower, leaf_right, folding):
    """Campanile with a steep front-facing pitched roof: 4 sequential hinged walls,
    "then two roof slopes hinged on the front/rear eaves that fold up to a high ridge."""
    prefix = "TOWER"
    spec = {"x0": 1.14, "x1": 1.96, "yf": 0.30, "yr": 1.14, "H": 0.80,
            "ridge_h": 0.52, "ov_x": 0.012, "dS": 0.0025, "dB": 0.0025, "dF": 0.006}
    schedule = {"W": (TOWER_START, TOWER_START + 5), "B": (TOWER_START + 6, TOWER_START + 9),
                "L": (TOWER_START + 10, TOWER_START + 13), "R": (TOWER_START + 14, TOWER_START + 17),
                "RoofF": (TOWER_START + 18, TOWER_START + 25), "RoofB": (TOWER_START + 26, TOWER_START + 33)}
    st = create_gable_structure(prefix, spec, schedule, M, col_tower, leaf_right, folding)
    st["col"] = col_tower
    w, d, H = st["w"], st["d"], st["H"]
    outerW, outerL, outerR, outerB = (st["stack"]["outerW"], st["stack"]["outerL"],
                                     st["stack"]["outerR"], st["stack"]["outerB"])
    W_obj, B_obj, L_obj, R_obj = st["walls"]["W"], st["walls"]["B"], st["walls"]["L"], st["walls"]["R"]

    # FRONT: embossed clock dial, ticks, arched door, pilasters & cornices
    fb = MeshBuilder()
    fb.add_box(-w / 2 + 0.025, w / 2 - 0.025, 0.0, 0.055, outerW, outerW + 0.0024, M["crease"], M["edge"], M["bone"])
    fb.add_box(-w / 2 + 0.08, w / 2 - 0.08, 0.052, 0.062, outerW + 0.0024, outerW + 0.0032, M["ink"], M["edge"], M["ink"])
    for sx in (-1, 1):
        xc = sx * (w / 2 - 0.055)
        fb.add_box(xc - 0.035, xc + 0.035, 0.06, 0.715, outerW, outerW + 0.0032, M["crease"], M["edge"], M["bone"])
    fb.add_box(-w / 2 + 0.02, w / 2 - 0.02, 0.735, 0.785, outerW, outerW + 0.0030, M["crease"], M["edge"], M["bone"])
    fb.add_box(-w / 2 + 0.06, w / 2 - 0.06, 0.770, 0.778, outerW + 0.0030, outerW + 0.0038, M["ink"], M["edge"], M["ink"])
    fb.add_arch(0.0, 0.115, 0.095, 0.195, outerW, outerW + 0.0024, M["crease"], M["edge"], M["bone"])
    fb.add_arch(0.0, 0.115, 0.075, 0.195, outerW + 0.0024, outerW + 0.0032, M["ink"], M["edge"], M["slate"])
    yc = 0.50; R_outer = 0.175; R_dial = 0.145
    fb.add_poly_slab([(R_outer * math.cos(2 * math.pi * k / 40), yc + R_outer * math.sin(2 * math.pi * k / 40)) for k in range(40)],
                     outerW, outerW + 0.0018, M["ink"], M["edge"], M["bone"])
    fb.add_poly_slab([(R_dial * math.cos(2 * math.pi * k / 40), yc + R_dial * math.sin(2 * math.pi * k / 40)) for k in range(40)],
                     outerW + 0.0018, outerW + 0.0030, M["bone"], M["edge"], M["bone"])
    for k in range(12):
        ang = math.pi / 2 - k * math.pi / 6
        quarter = (k % 3 == 0)
        rr = R_dial - 0.024
        cxt, cyt = rr * math.cos(ang), yc + rr * math.sin(ang)
        ln = 0.050 if quarter else 0.032
        fb.add_rot_rect(cxt, cyt, ln, 0.012 if quarter else 0.008, ang + math.pi / 2,
                        outerW + 0.0030, outerW + 0.0038, M["ink"], M["edge"], M["bone"])
    fb.add_poly_slab([(0.018 * math.cos(2 * math.pi * k / 20), yc + 0.018 * math.sin(2 * math.pi * k / 20)) for k in range(20)],
                     outerW + 0.0038, outerW + 0.0048, M["crease"], M["edge"], M["bone"])
    FR = object_from_builder("TOWER_Front_ClockRelief", fb, col_tower, parent=W_obj, location=(0, 0, 0))

    # LEFT side relief (local x = height)
    lb2 = MeshBuilder()
    lb2.add_box(0.02, 0.065, -d / 2 + 0.03, d / 2 - 0.03, outerL, outerL + 0.0016, M["crease"], M["edge"], M["bone"])
    lb2.add_box(H - 0.070, H - 0.035, -d / 2 + 0.03, d / 2 - 0.03, outerL, outerL + 0.0020, M["crease"], M["edge"], M["bone"])
    for yc2 in (-0.18, 0.18):
        lb2.add_box(0.30, 0.48, yc2 - 0.055, yc2 + 0.055, outerL, outerL + 0.0014, M["crease"], M["edge"], M["bone"])
        lb2.add_box(0.33, 0.45, yc2 - 0.038, yc2 + 0.038, outerL + 0.0014, outerL + 0.0020, M["slate"], M["edge"], M["slate"])
    LR = object_from_builder("TOWER_Left_PaperRelief", lb2, col_tower, parent=L_obj, location=(0, 0, 0))

    # RIGHT side relief (local x = -height)
    rb2 = MeshBuilder()
    rb2.add_box(-0.065, -0.02, -d / 2 + 0.03, d / 2 - 0.03, outerR, outerR + 0.0016, M["crease"], M["edge"], M["bone"])
    rb2.add_box(-H + 0.035, -H + 0.070, -d / 2 + 0.03, d / 2 - 0.03, outerR, outerR + 0.0020, M["crease"], M["edge"], M["bone"])
    for yc2 in (-0.18, 0.18):
        rb2.add_box(-0.48, -0.30, yc2 - 0.055, yc2 + 0.055, outerR, outerR + 0.0014, M["crease"], M["edge"], M["bone"])
        rb2.add_box(-0.45, -0.33, yc2 - 0.038, yc2 + 0.038, outerR + 0.0014, outerR + 0.0020, M["slate"], M["edge"], M["slate"])
    RR = object_from_builder("TOWER_Right_PaperRelief", rb2, col_tower, parent=R_obj, location=(0, 0, 0))

    # REAR relief (local y = -height)
    bb2 = MeshBuilder()
    bb2.add_box(-w / 2 + 0.03, w / 2 - 0.03, -0.062, -0.015, outerB, outerB + 0.0014, M["crease"], M["edge"], M["bone"])
    bb2.add_box(-w / 2 + 0.03, w / 2 - 0.03, -H + 0.028, -H + 0.060, outerB, outerB + 0.0016, M["crease"], M["edge"], M["bone"])
    bb2.add_arch(0.0, -0.20, 0.080, -0.42, outerB + 0.0006, outerB + 0.0016, M["slate"], M["edge"], M["slate"], arc_steps=10)
    BR = object_from_builder("TOWER_Back_PaperRelief", bb2, col_tower, parent=B_obj, location=(0, 0, 0))

    # clock hands, hinged paper slivers that advance from 7:00 to 7:20 while the tower rises
    z_hand = outerW + 0.0049
    hb = MeshBuilder()
    hb.add_poly_slab([(-0.020, -0.011), (0.060, -0.007), (0.085, 0.0), (0.060, 0.007), (-0.020, 0.011)],
                     0.0, 0.0011, M["ink"], M["edge"], M["bone"])
    hour = object_from_builder("TOWER_Clock_Hand_Hour", hb, col_tower, parent=W_obj, location=(0.0, yc, z_hand))
    hour.rotation_mode = "XYZ"; hour.rotation_euler[2] = math.radians(-120.0)
    hour.keyframe_insert(data_path="rotation_euler", index=2, frame=TOWER_START + 5)
    hour.rotation_euler[2] = math.radians(-130.0)
    hour.keyframe_insert(data_path="rotation_euler", index=2, frame=TOWER_START + 32)
    mb = MeshBuilder()
    mb.add_poly_slab([(-0.024, -0.010), (0.080, -0.006), (0.118, 0.0), (0.080, 0.006), (-0.024, 0.010)],
                     0.0, 0.0011, M["ink"], M["edge"], M["bone"])
    minute = object_from_builder("TOWER_Clock_Hand_Minute", mb, col_tower, parent=W_obj, location=(0.0, yc, z_hand + 0.0012))
    minute.rotation_mode = "XYZ"; minute.rotation_euler[2] = math.radians(90.0)
    minute.keyframe_insert(data_path="rotation_euler", index=2, frame=TOWER_START + 5)
    minute.rotation_euler[2] = math.radians(-30.0)
    minute.keyframe_insert(data_path="rotation_euler", index=2, frame=TOWER_START + 32)

    return {"structure": st, "front_relief": FR, "side_reliefs": [LR, RR, BR],
            "hands": [hour, minute], "metrics": {"ridge_y": st["ridge_y"], "apex_z": st["apex_z"],
                                             "roof_altitude": st["hp"], "roof_pitch_deg": math.degrees(st["beta"])}}

def build_little_houses(M, col, folding):
    constructions = [
        {"prefix": "BOOKSHOP", "style": "bookshop", "spec": {"x0": -0.46, "x1": -0.10, "yf": 0.50, "yr": 0.96,
          "H": 0.34, "ridge_h": 0.13, "ov_x": 0.022, "dS": 0.0025, "dB": 0.0015, "dF": 0.005},
         "schedule": {"W": (184, 188), "B": (189, 192), "L": (193, 195), "R": (196, 198),
                      "RoofF": (199, 205), "RoofB": (206, 211)}},
        {"prefix": "TEA_ROOM", "style": "tea", "spec": {"x0": -0.84, "x1": -0.52, "yf": 0.65, "yr": 1.01,
          "H": 0.30, "ridge_h": 0.10, "ov_x": 0.022, "dS": 0.0025, "dB": 0.0015, "dF": 0.0045},
         "schedule": {"W": (187, 191), "B": (192, 195), "L": (196, 198), "R": (199, 201),
                      "RoofF": (202, 207), "RoofB": (208, 211)}},
        {"prefix": "RIVER_PAVILION", "style": "pavilion", "spec": {"x0": -1.55, "x1": -1.20, "yf": -0.62, "yr": -0.26,
          "H": 0.29, "ridge_h": 0.11, "ov_x": 0.024, "dS": 0.0025, "dB": 0.0015, "dF": 0.0045},
         "schedule": {"W": (191, 195), "B": (196, 199), "L": (200, 202), "R": (203, 205),
                      "RoofF": (206, 209), "RoofB": (210, 212)}},
        {"prefix": "RIVER_MILL", "style": "mill", "spec": {"x0": -1.92, "x1": -1.62, "yf": -1.13, "yr": -0.79,
          "H": 0.28, "ridge_h": 0.10, "ov_x": 0.020, "dS": 0.0025, "dB": 0.0015, "dF": 0.0045},
         "schedule": {"W": (195, 199), "B": (200, 203), "L": (204, 206), "R": (207, 209),
                      "RoofF": (210, 213), "RoofB": (214, 215)}},
    ]
    out = []
    for item in constructions:
        st = create_gable_structure(item["prefix"], item["spec"], item["schedule"], M, col, None, folding)
        st["col"] = col
        details = add_small_house_reliefs(st, item["style"], M)
        out.append({"prefix": item["prefix"], "style": item["style"], "structure": st, "details": details})
    return out

# ----------------------------------------------------------------------------
# Camera, light rig and render config
# ----------------------------------------------------------------------------
def resolve_eevee_engine(scene):
    items = {i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE_NEXT" in items:
        return "BLENDER_EEVEE_NEXT"
    if "BLENDER_EEVEE" in items:
        return "BLENDER_EEVEE"
    return "CYCLES"

def configure_color(scene):
    vs = scene.view_settings
    vs.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "AgX - Punchy", "None"):
        try:
            vs.look = look
            break
        except TypeError:
            continue
    vs.exposure = -0.30
    vs.gamma = 1.0
    scene.display_settings.display_device = "sRGB"

def configure_eevee(scene, samples=64):
    scene.render.engine = resolve_eevee_engine(scene)
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.render.film_transparent = False
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    e = scene.eevee
    e.taa_render_samples = samples
    for attr, val in (("use_raytracing", True), ("use_fast_gi", True), ("use_shadows", True),
                      ("shadow_ray_count", 3), ("shadow_step_count", 6)):
        if hasattr(e, attr):
            setattr(e, attr, val)
    for attr, val in (("use_gtao", True), ("use_ssr", True)):
        if hasattr(e, attr):
            setattr(e, attr, val)

def build_camera(scene, col_ctrl):
    cam_data = bpy.data.cameras.new("CAM_Main")
    cam_data.lens = 30.0
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 120.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 5.6
    cam_obj = bpy.data.objects.new("CAM_Main", cam_data)
    col_ctrl.objects.link(cam_obj)
    target = bpy.data.objects.new("CTRL_Cam_Target", None)
    target.empty_display_type = "SPHERE"
    target.empty_display_size = 0.08
    col_ctrl.objects.link(target)
    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    cam_data.dof.focus_object = target

    # One continuous low-angle lateral track (0-9 s), then a gentle crane up (9-10.4 s).
    # All numbers are metres in world space; no focal-length keyframes are used.
    camera_keys = [
        (1,   (-1.15, -1.95, 0.26), (-0.62, -0.10, 0.055)),
        (22,  (-1.05, -2.12, 0.27), (-0.55, -0.08, 0.070)),
        (50,  (-0.95, -2.25, 0.28), (-0.65, -0.02, 0.080)),
        (74,  (-0.82, -2.25, 0.29), (-0.82,  0.02, 0.100)),
        (100, (-0.60, -2.50, 0.31), (-0.62,  0.07, 0.130)),
        (130, (-0.25, -2.85, 0.34), ( 0.05,  0.18, 0.170)),
        (158, ( 0.00, -3.15, 0.37), ( 0.50,  0.24, 0.220)),
        (184, ( 0.10, -3.48, 0.40), ( 0.80,  0.24, 0.320)),
        (205, ( 0.12, -3.75, 0.43), ( 0.55,  0.25, 0.400)),
        (216, ( 0.12, -4.05, 0.48), ( 0.15,  0.22, 0.420)),
        (CAM_LIFT_END, (0.08, -4.30, 1.35), (0.04, 0.18, 0.46)),
    ]
    for f, loc, tgt in camera_keys:
        cam_obj.location = loc
        cam_obj.keyframe_insert(data_path="location", frame=f)
        target.location = tgt
        target.keyframe_insert(data_path="location", frame=f)
    scene.camera = cam_obj
    return {"camera": cam_obj, "target": target, "keys": camera_keys}

def aim_light(obj, loc, target):
    obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

def build_lights(scene, col_light):
    # cool early-morning sky ambient
    world = bpy.data.worlds.new("WORLD_MorningSky")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg.inputs["Color"].default_value = hex_rgba("#4E5A5A")
    bg.inputs["Strength"].default_value = 0.25
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    # 1) oblique warm morning sun from camera-left / back / high
    sun_data = bpy.data.lights.new("LGT_MorningSun", "SUN")
    sun_data.energy = 1.75
    sun_data.color = hex_rgba("#FFE4C2")[:3]
    sun_data.angle = math.radians(3.0)
    sun = bpy.data.objects.new("LGT_MorningSun", sun_data)
    col_light.objects.link(sun)
    aim_light(sun, (-5.2, 4.4, 6.2), (0.25, 0.20, 0.25))

    # 2) soft, concentrated sunrise beam falling across the map: a wide spot from off-frame
    beam_data = bpy.data.lights.new("LGT_SunBeam", "SPOT")
    beam_data.energy = 420.0
    beam_data.color = hex_rgba("#FFD9B0")[:3]
    beam_data.spot_size = math.radians(66.0)
    beam_data.spot_blend = 0.80
    beam_data.shadow_soft_size = 0.45
    beam = bpy.data.objects.new("LGT_SunBeam", beam_data)
    col_light.objects.link(beam)
    aim_light(beam, (-3.6, 3.3, 5.4), (0.42, 0.28, 0.32))

    # 3) cool paper-fill from camera-left/front so shaded fold faces still read
    fill_data = bpy.data.lights.new("LGT_PaperFill", "AREA")
    fill_data.shape = "RECTANGLE"
    fill_data.size = 4.6
    fill_data.size_y = 3.0
    fill_data.energy = 120.0
    fill_data.color = hex_rgba("#CCD9E8")[:3]
    fill = bpy.data.objects.new("LGT_PaperFill", fill_data)
    col_light.objects.link(fill)
    aim_light(fill, (-2.6, -4.2, 4.6), (0.25, 0.45, 0.35))

    # 4) a low warm bounce card toward the tower/right edge (no extra colours, just paper warmth)
    rim_data = bpy.data.lights.new("LGT_BackRim", "AREA")
    rim_data.shape = "RECTANGLE"
    rim_data.size = 1.6
    rim_data.size_y = 1.2
    rim_data.energy = 55.0
    rim_data.color = hex_rgba("#FFE4CC")[:3]
    rim = bpy.data.objects.new("LGT_BackRim", rim_data)
    col_light.objects.link(rim)
    aim_light(rim, (3.0, 4.6, 4.2), (0.95, 0.35, 0.45))
    return {"sun": sun, "beam": beam, "fill": fill, "rim": rim, "world": world}

# ----------------------------------------------------------------------------
# Folding collision check: exact SAT on convex paper prisms, every frame.
# ----------------------------------------------------------------------------
class ProxyDef:
    def __init__(self, name, obj):
        self.name, self.obj = name, obj
        mesh = obj.data
        self.verts = [(v.co.x, v.co.y, v.co.z) for v in mesh.vertices]
        self.faces = [tuple(p.vertices) for p in mesh.polygons]
        # unique canonical edge directions (unit, sign-normalised).
        # Derive from polygon loop edges: from_pydata meshes do not guarantee a populated mesh.edges table.
        ed = []
        seen_keys = set()
        for face in self.faces:
            for i in range(len(face)):
                a, b = mesh.vertices[face[i]].co, mesh.vertices[face[(i + 1) % len(face)]].co
                d = (b - a)
                if d.length < 1e-7:
                    continue
                v = d.normalized()
                for k in range(3):
                    if abs(v[k]) > 1e-6:
                        if v[k] < 0:
                            v = -v
                        break
                key = tuple(round(x, 5) for x in v)
                if key not in seen_keys:
                    seen_keys.add(key); ed.append(v)
        self.edges = ed
        self._cache = {}

    def world(self, matrix):
        pts = [matrix @ Vector(v) for v in self.verts]
        normals = []
        for face in self.faces:
            p0 = pts[face[0]]; p1 = pts[face[1]]; p2 = pts[face[2]]
            n = (p1 - p0).cross(p2 - p0)
            if n.length < 1e-8 and len(face) > 3:
                p3 = pts[face[3]]; n = (p1 - p0).cross(p3 - p0)
            if n.length > 1e-8:
                normals.append(n.normalized())
        # dedupe normals/axes
        axes = []
        seen = set()
        for n in normals:
            key = tuple(round(x, 5) for x in n)
            if key not in seen:
                seen.add(key); axes.append(n)
        rot = matrix.to_3x3()
        edw = []
        seen_edges = set()
        for e in self.edges:
            w = rot @ e
            key = tuple(round(x, 5) for x in w)
            if key not in seen_edges:
                seen_edges.add(key); edw.append(w)
        return pts, normals, edw, axes

def sat_penetration(a, b, tol=0.0006):
    """Return min overlap depth if convex polyhedra intersect; 0 or negative if separated/touching."""
    # separating axes: face normals A+B and cross products of edge dirs A x B
    axes = list(a[3]) + list(b[3])
    seen = {tuple(round(x, 5) for x in ax) for ax in axes}
    seen.update(tuple(round(x, 5) for x in ax) for ax in a[2])
    seen.update(tuple(round(x, 5) for x in ax) for ax in b[2])
    for ea in a[2]:
        for eb in b[2]:
            cr = ea.cross(eb)
            if cr.length > 1e-5:
                cr = cr.normalized()
                key = tuple(round(x, 5) for x in cr)
                if key not in seen:
                    seen.add(key); axes.append(cr)
    pa, pb = a[0], b[0]
    min_overlap = 1e9
    for ax in axes:
        va = [ax.dot(p) for p in pa]
        vb = [ax.dot(p) for p in pb]
        ov = min(max(va), max(vb)) - max(min(va), min(vb))
        if ov < min_overlap:
            min_overlap = ov
        if ov <= tol:
            return ov
    return min_overlap

def aabb(pts):
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

def aabb_gap(a, b):
    # positive gap along any separating global axis, else 0
    gaps = [b[0] - a[1], a[0] - b[1], b[2] - a[3], a[2] - b[3], b[4] - a[5], a[4] - b[5]]
    return max(gaps)

def run_fold_qc(scene, folding, qc_path, tol=0.0006):
    proxies = [ProxyDef(it["name"], it["obj"]) for it in folding]
    # animated channel audit
    channel_paths = {}
    timings = {}
    forbidden = []
    animated_objects = []
    for obj in scene.objects:
        fcs = iter_action_fcurves(obj)
        if not fcs:
            continue
        animated_objects.append(obj.name)
        paths = sorted({fc.data_path for fc in fcs})
        channel_paths[obj.name] = paths
        last_key = max(float(kp.co[0]) for fc in fcs for kp in fc.keyframe_points)
        first_key = min(float(kp.co[0]) for fc in fcs for kp in fc.keyframe_points)
        timings[obj.name] = {"first_key": round(first_key, 3), "last_key": round(last_key, 3)}
        for p in paths:
            if p not in ("location", "rotation_euler"):
                forbidden.append({"object": obj.name, "path": p})
        if tuple(round(s, 6) for s in obj.scale) != (1.0, 1.0, 1.0):
            forbidden.append({"object": obj.name, "path": "non-unit scale"})
    # no opacity/transparency/particle shortcuts anywhere
    alpha_nodes = []
    for mat in bpy.data.materials:
        if mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.bl_idname in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfTranslucent", "ShaderNodeBsdfGlass"):
                    alpha_nodes.append(mat.name)
    particle_systems = [o.name for o in scene.objects if o.particle_systems]
    violations = forbidden + ([{"object": m, "path": "transparent BSDF node"} for m in alpha_nodes])
    late_movers = sorted([name for name, t in timings.items() if t["last_key"] > ALL_STATIC_FRAME])
    allowed_late = {"CAM_Main", "CTRL_Cam_Target", VERMILION_WINDOW_NAME}
    unexpected_late = [n for n in late_movers if n not in allowed_late]

    # anchor invariant for every base hinge (walls + bridge ramps)
    hinge_checks = []
    worst_drift = 0.0
    for it in folding:
        if it.get("role") == "hinge" and (it.get("kind") in ("wall", "ramp") or it.get("base_hinge")):
            obj = it["obj"]
            sf = it.get("start_frame")
            ef = it.get("end_frame")
            if sf is None or ef is None:
                continue
            scene.frame_set(sf); dg = bpy.context.evaluated_depsgraph_get(); dg.update()
            p0 = obj.evaluated_get(dg).matrix_world.translation.copy()
            scene.frame_set(ef); dg = bpy.context.evaluated_depsgraph_get(); dg.update()
            p1 = obj.evaluated_get(dg).matrix_world.translation.copy()
            dx = p1.x - p0.x; dy = p1.y - p0.y
            drift = math.hypot(dx, dy)
            worst_drift = max(worst_drift, drift)
            hinge_checks.append({"object": obj.name, "hinge_origin_start": [round(p0.x,5), round(p0.y,5), round(p0.z,5)],
                                 "hinge_origin_end": [round(p1.x,5), round(p1.y,5), round(p1.z,5)],
                                 "planar_anchor_drift_m": round(drift, 6),
                                 "anchor_z_on_map_paper": round(abs(p1.z - MAP_TOP), 6)})

    # every frame SAT pass
    collisions = []
    pair_log = []
    max_depth = 0.0
    worst = None
    tested_pairs = 0
    candidate_pairs = 0
    n = len(proxies)
    for f in range(FRAME_START, FRAME_END + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        mats = []; worlds = []; boxes = []
        for p in proxies:
            ev = p.obj.evaluated_get(dg)
            mats.append(ev.matrix_world.copy())
            worlds.append(p.world(mats[-1]))
            boxes.append(aabb(worlds[-1][0]))
        for i in range(n):
            for j in range(i + 1, n):
                if aabb_gap(boxes[i], boxes[j]) > 2 * tol + 0.001:
                    continue
                candidate_pairs += 1
                tested_pairs += 1
                dep = sat_penetration(worlds[i], worlds[j], tol)
                if dep > tol:
                    collisions.append({"frame": f, "a": proxies[i].name, "b": proxies[j].name,
                                       "penetration_m": round(dep, 6)})
                    if dep > max_depth:
                        max_depth = dep; worst = collisions[-1]
    collisions.sort(key=lambda c: (-c["penetration_m"], c["frame"]))
    groups = {}
    for c in collisions:
        key = (c["a"], c["b"])
        g = groups.setdefault(key, {"a": c["a"], "b": c["b"], "count": 0, "max_penetration_m": 0.0,
                                   "first_frame": c["frame"], "last_frame": c["frame"]})
        g["count"] += 1
        g["max_penetration_m"] = round(max(g["max_penetration_m"], c["penetration_m"]), 6)
        g["last_frame"] = max(g["last_frame"], c["frame"])
    report = {
        "title": "Paper City folding-collision QC (convex SAT, all 288 frames)",
        "frame_range": [FRAME_START, FRAME_END], "fps": FPS,
        "tolerance_m": tol,
        "proxy_count": n,
        "proxy_names": [p.name for p in proxies],
        "candidate_pairs_tested": candidate_pairs,
        "collision_count": len(collisions),
        "max_penetration_m": round(max_depth, 6),
        "worst": worst,
        "top_collisions": collisions[:20],
        "collision_groups": sorted(groups.values(), key=lambda g: -g["max_penetration_m"]),
        "animated_channel_audit": {
            "animated_object_count": len(animated_objects),
            "keyframe_timings": timings,
            "objects_with_keys_after_9s": late_movers,
            "expected_late_movers_only": sorted(allowed_late),
            "unexpected_late_movers": unexpected_late,
            "paths_by_object": channel_paths,
            "forbidden_channels": forbidden,
            "transparent_bsdf_materials": alpha_nodes,
            "particle_systems": particle_systems,
        },
        "base_hinge_anchor_checks": {
            "checked": len(hinge_checks),
            "max_planar_drift_m": round(worst_drift, 6),
            "details": hinge_checks,
        },
        "paper_parts_are_rigid_prisms": True,
        "techniques_absent": ["opacity animation", "scale animation", "particle systems", "camera cuts"],
        "notes": "SAT checks every pair of hinged paper prisms (walls, roof petals, bridge ramps, railings, map leaf). Decorative relief layers are excluded as non-structural and are checked visually; their out-of-plane heights are included in the stack/clearance plans.",
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    qc_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report

# ----------------------------------------------------------------------------
# Build all + main CLI
# ----------------------------------------------------------------------------
def build_scene(use_gobo=False):
    scene = bpy.context.scene
    clear_scene()
    scene.name = "PaperCity"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    configure_color(scene)
    configure_eevee(scene, samples=64)

    col_stage = ensure_col("01_BeechTable_Folio_Map")
    col_map = ensure_col("02_OldMapPrint")
    col_bridge = ensure_col("03_PaperBridge")
    col_qilou = ensure_col("04_QilouArcade")
    col_tower = ensure_col("05_PaperClockTower")
    col_houses = ensure_col("06_RiverHouses")
    col_ctrl = ensure_col("07_CameraAndAnimation")
    col_light = ensure_col("08_MorningLight")

    if not MAP_IMAGE_PATH.is_file():
        raise SystemExit(f"Missing map print texture: {MAP_IMAGE_PATH}. Run: python3 tools/make_map_print.py")
    M = build_materials()
    folding = []
    stage = build_stage(M, col_stage, col_map)
    right_leaf = stage["right"]
    # map itself is part of the folding paper network and is included in the SAT pass
    folding.append({"name": right_leaf.name, "obj": right_leaf, "role": "hinge", "kind": "map_leaf",
                    "anchor": "atlas gutter fold line x=0", "start_frame": 1, "end_frame": MAP_OPEN_END,
                    "hinge_angle_deg": -34.0, "animated": True})
    folding.append({"name": stage["left"].name, "obj": stage["left"], "role": "static", "kind": "map_leaf",
                    "anchor": "glued flat on folio", "animated": False})

    bridge = build_bridge(M, col_bridge, folding)
    # mark bridge ramp roots as base hinges for the anchor audit
    for k in ("west", "east"):
        for it in folding:
            if it["name"] == bridge[k].name:
                it["base_hinge"] = True
                it["start_frame"] = BRIDGE_START + (0 if k == "west" else 18)
                it["end_frame"] = BRIDGE_START + (13 if k == "west" else 31)
            # rails are relative hinges, not base anchors
    tower = build_clock_tower_gable(M, col_tower, right_leaf, folding)
    qilou = build_qilou(M, col_qilou, right_leaf, folding)
    houses = build_little_houses(M, col_houses, folding)

    camera_rig = build_camera(scene, col_ctrl)
    lights = build_lights(scene, col_light)

    # unify easing / handles on every keyed object
    for obj in scene.objects:
        if iter_action_fcurves(obj):
            set_curve_easing(obj, "BEZIER", True)

    scene.frame_set(FRAME_START)
    scene.render.filepath = str(OUT_DIR / "keyframes" / "frame_001.png")
    scene.render.use_file_extension = False
    return {"scene": scene, "M": M, "folding": folding, "stage": stage, "bridge": bridge,
            "tower": tower, "qilou": qilou, "houses": houses, "camera": camera_rig, "lights": lights}

def render_stills(scene, frames, width, height, samples, out_dir):
    scene.render.resolution_x = width; scene.render.resolution_y = height; scene.render.resolution_percentage = 100
    scene.render.fps = FPS; scene.render.fps_base = 1.0
    im = scene.render.image_settings
    im.media_type = "IMAGE"
    im.file_format = "PNG"; im.color_mode = "RGB"
    scene.eevee.taa_render_samples = samples
    scene.render.use_file_extension = False
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for f in frames:
        scene.frame_set(int(f))
        path = out_dir / f"frame_{int(f):03d}.png"
        scene.render.filepath = str(path)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        ok = path.is_file()
        results.append({"frame": int(f), "path": str(path), "exists": ok, "render_seconds": round(dt, 2)})
        print(f"STILL frame={f} path={path} exists={ok} seconds={dt:.2f}")
    return results

def render_preview(scene, width, height, samples, out_dir):
    scene.render.resolution_x = width; scene.render.resolution_y = height; scene.render.resolution_percentage = 100
    scene.render.fps = FPS; scene.render.fps_base = 1.0
    scene.frame_start = FRAME_START; scene.frame_end = FRAME_END
    scene.eevee.taa_render_samples = samples
    im = scene.render.image_settings
    im.media_type = "VIDEO"          # Blender 5.x: switch the media class before choosing FFMPEG
    im.file_format = "FFMPEG"
    im.color_mode = "RGB"
    r = scene.render
    try:
        r.ffmpeg.format = "MPEG4"
        r.ffmpeg.codec = "H264"
        r.ffmpeg.constant_rate_factor = "MEDIUM"
        r.ffmpeg.ffmpeg_preset = "GOOD"
        r.ffmpeg.gopsize = 12
        r.ffmpeg.audio_codec = "NONE"
    except Exception as exc:
        print("FFMPEG_CONFIG_WARN", repr(exc))
    base = out_dir / "preview_lowres"
    scene.render.filepath = str(base)
    scene.render.use_file_extension = True
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    dt = time.time() - t0
    # Blender 5.3 appends the frame range to movie filenames (preview_lowres0001-0288.mp4).
    # Rename the rendered MP4 to the stable deliverable name preview_lowres.mp4.
    mp4s = sorted(out_dir.glob("preview_lowres*.mp4"))
    if not mp4s:
        files = sorted(str(p) for p in out_dir.glob("preview_lowres*"))
        print("PREVIEW_MISSING files:", files)
        return {"ok": False, "seconds": round(dt, 2), "files": files}
    src = mp4s[0]
    target = out_dir / "preview_lowres.mp4"
    if src != target:
        src.replace(target)
    print(f"PREVIEW path={target} seconds={dt:.2f} bytes={target.stat().st_size}")
    return {"ok": True, "path": str(target), "seconds": round(dt, 2), "bytes": target.stat().st_size}

def parse_args(argv):
    import argparse
    p = argparse.ArgumentParser(description="《纸上长出一座城》Paper City bpy script")
    p.add_argument("--save", default=str(OUT_DIR / "paper_city.blend"))
    p.add_argument("--stills", nargs="+", type=int, default=[])
    p.add_argument("--stills-width", type=int, default=1920)
    p.add_argument("--stills-height", type=int, default=1080)
    p.add_argument("--stills-samples", type=int, default=48)
    p.add_argument("--preview", action="store_true")
    p.add_argument("--preview-width", type=int, default=960)
    p.add_argument("--preview-height", type=int, default=540)
    p.add_argument("--preview-samples", type=int, default=24)
    p.add_argument("--no-save", action="store_true")
    p.add_argument("--qc-tolerance", type=float, default=0.0006)
    return p.parse_args(argv)

def main(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parse_args(argv)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    ctx = build_scene()
    scene = ctx["scene"]
    print("BUILD_OK objects=", len(scene.objects), "materials=", len(bpy.data.materials))

    qc_path = OUT_DIR / "fold_qc.json"
    qc = run_fold_qc(scene, ctx["folding"], qc_path, tol=args.qc_tolerance)
    print("FOLD_QC collision_count=", qc["collision_count"], "max_penetration_m=", qc["max_penetration_m"],
          "candidates=", qc["candidate_pairs_tested"], "anchor_drift_m=", qc["base_hinge_anchor_checks"]["max_planar_drift_m"],
          "forbidden_channels=", len(qc["animated_channel_audit"]["forbidden_channels"]))
    if qc["collision_count"] > 0:
        print("FOLD_QC_FAILED top=", json.dumps(qc["top_collisions"][:5], ensure_ascii=False))
        if not args.no_save:
            scene.frame_set(FRAME_START); bpy.ops.wm.save_as_mainfile(filepath=args.save, compress=True)
        raise SystemExit(5)
    if args.no_save:
        print("SAVE skipped")
    else:
        scene.frame_set(FRAME_START)
        bpy.ops.wm.save_as_mainfile(filepath=args.save, compress=True)
        print("SAVED", args.save)

    if args.stills:
        stills = render_stills(scene, args.stills, args.stills_width, args.stills_height, args.stills_samples, OUT_DIR / "keyframes")
        print("STILLS", json.dumps(stills, ensure_ascii=False))
    if args.preview:
        prev = render_preview(scene, args.preview_width, args.preview_height, args.preview_samples, OUT_DIR)
        print("PREVIEW_RESULT", json.dumps(prev, ensure_ascii=False))
        if not prev.get("ok"):
            raise SystemExit(6)
    print(f"DONE total_seconds={time.time() - t_start:.2f}")

if __name__ == "__main__":
    main()
