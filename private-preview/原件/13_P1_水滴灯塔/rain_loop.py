#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
倒着下的雨 / Rain Falling Backwards
8 秒 · 16:9 · 24 fps · 无缝周期循环（1–192 帧；第 193 帧与第 1 帧同态，不进入成片）

运行（后台无头 Blender）：
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python rain_loop.py -- --mode still --frames 1,33,65
  ... -- --mode preview         # 960x540, 384 帧 = 连续两遍 8s 循环
  ... -- --mode final-frames    # 1920x1080, 1–192 帧 PNG 序列
  ... -- --mode verify          # 状态摘要 + 第1/193帧静帧对比
详见脚本末尾 CLI 帮助与 README_LOOP.txt。
"""
import bpy
import bmesh
import math
import random
import os
import sys
import json
import time
import hashlib
import shutil
import subprocess
import glob
import argparse
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon

# -----------------------------------------------------------------------------
# 全局配置
# -----------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.abspath(__file__))
SEED = 20260117
FPS = 24
LOOP_FRAMES = 192                 # 8 s @ 24 fps
PREVIEW_LOOPS = 2
PREVIEW_FRAMES = LOOP_FRAMES * PREVIEW_LOOPS   # 384 frames = 16 s
WATER_Z = 0.058
LAMP_X, LAMP_Y = -1.45, 1.22

# Camera: fixed, very low, wide angle; puddles fill the lower half.
CAM_LOC = Vector((0.12, -2.60, 0.34))
CAM_TARGET = Vector((-0.05, 1.50, 0.42))
CAM_LENS = 24.0
CAM_FSTOP = 3.0
CAM_SENSOR = 36.0
FOCUS_POINT = Vector((-0.75, 1.05, 0.40))

# Puddle outline (smooth polar superellipse-like basin, with two low bays at
# the bottom corners so wet flagstones remain visible beside the mirror).
PUD_CX, PUD_CY = 0.0, 0.45
PUD_RX, PUD_RY = 2.40, 2.85


def seeded(tag: str) -> random.Random:
    digest = hashlib.sha256((str(SEED) + "::" + tag).encode("utf-8")).hexdigest()
    return random.Random(int(digest[:16], 16))


def ensure_collection(name, parent=None):
    parent = parent or bpy.context.scene.collection
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    if col.name not in [c.name for c in parent.children]:
        parent.children.link(col)
    return col


def clear_scene():
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for block_group in (bpy.data.meshes, bpy.data.curves, bpy.data.lights,
                        bpy.data.cameras, bpy.data.materials,
                        bpy.data.node_groups, bpy.data.actions, bpy.data.images):
        for block in list(block_group):
            if block.users == 0:
                block_group.remove(block)


def color4(t):
    return (float(t[0]), float(t[1]), float(t[2]), 1.0)


def init_mat(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return mat, nt, bsdf


def set_bsdf(bsdf, name, value, *fallbacks):
    for nm in (name,) + fallbacks:
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = value
            return True
    return False


def nl(nt, a, b):
    nt.links.new(a, b)


def shader_noise(nt, vector_socket, scale, detail=5.0, roughness=0.55, distortion=0.0):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = roughness
    n.inputs["Distortion"].default_value = distortion
    n.location = (-620, 260)
    nt.links.new(vector_socket, n.inputs["Vector"])
    return n


def map_range(nt, value_socket, fmin, fmax, tmin, tmax):
    m = nt.nodes.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value = fmin
    m.inputs["From Max"].default_value = fmax
    m.inputs["To Min"].default_value = tmin
    m.inputs["To Max"].default_value = tmax
    nt.links.new(value_socket, m.inputs["Value"])
    return m


def add_bump(nt, bsdf, height_socket, strength, distance, normal_socket=None):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    nt.links.new(height_socket, b.inputs["Height"])
    if normal_socket is not None:
        nt.links.new(normal_socket, b.inputs["Normal"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return b


def make_plain_pbr(name, base, rough=0.5, metallic=0.0, ior=1.5,
                   coat=0.0, coat_rough=0.03, spec=0.5,
                   emission=None, emission_strength=0.0):
    mat, nt, b = init_mat(name)
    set_bsdf(b, "Base Color", color4(base))
    set_bsdf(b, "Roughness", rough)
    set_bsdf(b, "Metallic", metallic)
    set_bsdf(b, "IOR", ior)
    set_bsdf(b, "Specular IOR Level", spec, "Specular")
    if coat > 0.0:
        set_bsdf(b, "Coat Weight", coat, "Clearcoat")
        set_bsdf(b, "Coat Roughness", coat_rough, "Clearcoat Roughness")
    if emission is not None:
        set_bsdf(b, "Emission Color", color4(emission), "Emission")
        set_bsdf(b, "Emission Strength", emission_strength)
    return mat, nt, b


# -----------------------------------------------------------------------------
# Materials
# -----------------------------------------------------------------------------
MATS = {}


def build_materials():
    # 1) Wet bluestone pavers: dark slate, mineral variation, slick damp roughness.
    mat, nt, b = init_mat("MAT_StonePaver")
    set_bsdf(b, "Base Color", (0.055, 0.068, 0.088, 1.0))
    set_bsdf(b, "Metallic", 0.0)
    set_bsdf(b, "IOR", 1.45)
    set_bsdf(b, "Specular IOR Level", 0.5)
    set_bsdf(b, "Coat Weight", 0.13)
    set_bsdf(b, "Coat Roughness", 0.10)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    n_coarse = shader_noise(nt, geo.outputs["Position"], 3.1, 5.0, 0.55, 0.25)
    n_fine = shader_noise(nt, geo.outputs["Position"], 22.0, 8.0, 0.65, 0.25)
    n_fine2 = shader_noise(nt, geo.outputs["Position"], 55.0, 4.0, 0.6, 0.0)
    mr = map_range(nt, n_coarse.outputs["Factor"], 0.0, 1.0, 0.12, 0.92)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    a_col = next(s for s in mix.inputs if s.name == "A" and s.type == "RGBA")
    b_col = next(s for s in mix.inputs if s.name == "B" and s.type == "RGBA")
    f_col = next(s for s in mix.inputs if s.name == "Factor" and s.type == "VALUE")
    a_col.default_value = (0.028, 0.040, 0.058, 1.0)
    b_col.default_value = (0.070, 0.084, 0.106, 1.0)
    nt.links.new(mr.outputs["Result"], f_col)
    out_col = next(s for s in mix.outputs if s.name == "Result" and s.type == "RGBA")
    nt.links.new(out_col, b.inputs["Base Color"])
    rmap = map_range(nt, n_coarse.outputs["Factor"], 0.0, 1.0, 0.16, 0.58)
    nt.links.new(rmap.outputs["Result"], b.inputs["Roughness"])
    bump1 = add_bump(nt, b, n_coarse.outputs["Factor"], 0.25, 0.040)
    # chain fine bump on top of coarse bump
    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.44
    bump2.inputs["Distance"].default_value = 0.014
    nt.links.new(n_fine.outputs["Factor"], bump2.inputs["Height"])
    nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    nt.links.new(bump2.outputs["Normal"], b.inputs["Normal"])
    MATS["stone"] = mat

    # 2) Dark wet mortar / joints base
    mat, nt, b = make_plain_pbr("MAT_PavementMortar", (0.020, 0.024, 0.030), 0.62, 0.0, 1.45, 0.0, 0.03, 0.35)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    n = shader_noise(nt, geo.outputs["Position"], 38.0, 5.0, 0.6, 0.3)
    add_bump(nt, b, n.outputs["Factor"], 0.30, 0.008)
    MATS["mortar"] = mat

    # 3) Damp dark masonry walls: procedural brick courses in world Y/Z space.
    mat, nt, b = init_mat("MAT_WallStone")
    set_bsdf(b, "Base Color", (0.075, 0.085, 0.095, 1.0))
    set_bsdf(b, "Metallic", 0.0)
    set_bsdf(b, "IOR", 1.5)
    set_bsdf(b, "Specular IOR Level", 0.35)
    set_bsdf(b, "Coat Weight", 0.06)
    set_bsdf(b, "Coat Roughness", 0.25)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["Y"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    comb.inputs["Z"].default_value = 0.0
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.offset_frequency = 2
    brick.squash = 1.0
    brick.squash_frequency = 2
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])
    brick.inputs["Color1"].default_value = (0.110, 0.112, 0.118, 1.0)
    brick.inputs["Color2"].default_value = (0.075, 0.082, 0.092, 1.0)
    brick.inputs["Mortar"].default_value = (0.023, 0.026, 0.032, 1.0)
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.016
    brick.inputs["Mortar Smooth"].default_value = 0.3
    brick.inputs["Bias"].default_value = 0.72
    brick.inputs["Brick Width"].default_value = 0.52
    brick.inputs["Row Height"].default_value = 0.29
    n_big = shader_noise(nt, geo.outputs["Position"], 2.6, 5.0, 0.55, 0.3)
    n_fine = shader_noise(nt, geo.outputs["Position"], 24.0, 7.0, 0.62, 0.2)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    a_col = next(s for s in mix.inputs if s.name == "A" and s.type == "RGBA")
    b_col = next(s for s in mix.inputs if s.name == "B" and s.type == "RGBA")
    f_col = next(s for s in mix.inputs if s.name == "Factor" and s.type == "VALUE")
    nt.links.new(brick.outputs["Color"], a_col)
    b_col.default_value = (0.048, 0.060, 0.076, 1.0)
    fm = map_range(nt, n_big.outputs["Factor"], 0.0, 1.0, 0.0, 0.45)
    nt.links.new(fm.outputs["Result"], f_col)
    out_col = next(s for s in mix.outputs if s.name == "Result" and s.type == "RGBA")
    nt.links.new(out_col, b.inputs["Base Color"])
    rmap = map_range(nt, n_big.outputs["Factor"], 0.0, 1.0, 0.52, 0.90)
    nt.links.new(rmap.outputs["Result"], b.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.010
    nt.links.new(n_fine.outputs["Factor"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    MATS["wall"] = mat

    # 4) Dressed stone: window frames, sills, lintels, plinth, arch trim, jambs.
    mat, nt, b = init_mat("MAT_StoneTrim")
    set_bsdf(b, "Base Color", (0.095, 0.104, 0.110, 1.0))
    set_bsdf(b, "Metallic", 0.0)
    set_bsdf(b, "IOR", 1.45)
    set_bsdf(b, "Specular IOR Level", 0.4)
    set_bsdf(b, "Coat Weight", 0.10)
    set_bsdf(b, "Coat Roughness", 0.12)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = shader_noise(nt, geo.outputs["Position"], 4.0, 5.0, 0.5, 0.3)
    n2 = shader_noise(nt, geo.outputs["Position"], 32.0, 7.0, 0.55, 0.2)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    ac = next(s for s in mix.inputs if s.name == "A" and s.type == "RGBA")
    bc = next(s for s in mix.inputs if s.name == "B" and s.type == "RGBA")
    fc = next(s for s in mix.inputs if s.name == "Factor" and s.type == "VALUE")
    ac.default_value = (0.070, 0.084, 0.090, 1.0)
    bc.default_value = (0.155, 0.145, 0.130, 1.0)
    fm = map_range(nt, n1.outputs["Factor"], 0.0, 1.0, 0.0, 0.85)
    nt.links.new(fm.outputs["Result"], fc)
    oc = next(s for s in mix.outputs if s.name == "Result" and s.type == "RGBA")
    nt.links.new(oc, b.inputs["Base Color"])
    rmap = map_range(nt, n1.outputs["Factor"], 0.0, 1.0, 0.34, 0.70)
    nt.links.new(rmap.outputs["Result"], b.inputs["Roughness"])
    add_bump(nt, b, n2.outputs["Factor"], 0.28, 0.010)
    MATS["trim"] = mat

    # 5) Old dark timber: shutters, door leaf.
    mat, nt, b = init_mat("MAT_Wood")
    set_bsdf(b, "Base Color", (0.050, 0.038, 0.028, 1.0))
    set_bsdf(b, "Metallic", 0.0)
    set_bsdf(b, "IOR", 1.45)
    set_bsdf(b, "Specular IOR Level", 0.35)
    set_bsdf(b, "Coat Weight", 0.10)
    set_bsdf(b, "Coat Roughness", 0.18)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = shader_noise(nt, geo.outputs["Position"], 2.8, 4.0, 0.5, 0.4)
    n2 = shader_noise(nt, geo.outputs["Position"], 26.0, 6.0, 0.55, 0.4)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    ac = next(s for s in mix.inputs if s.name == "A" and s.type == "RGBA")
    bc = next(s for s in mix.inputs if s.name == "B" and s.type == "RGBA")
    fc = next(s for s in mix.inputs if s.name == "Factor" and s.type == "VALUE")
    ac.default_value = (0.030, 0.022, 0.016, 1.0)
    bc.default_value = (0.10, 0.070, 0.046, 1.0)
    fm = map_range(nt, n1.outputs["Factor"], 0.0, 1.0, 0.0, 0.8)
    nt.links.new(fm.outputs["Result"], fc)
    oc = next(s for s in mix.outputs if s.name == "Result" and s.type == "RGBA")
    nt.links.new(oc, b.inputs["Base Color"])
    rmap = map_range(nt, n1.outputs["Factor"], 0.0, 1.0, 0.42, 0.78)
    nt.links.new(rmap.outputs["Result"], b.inputs["Roughness"])
    add_bump(nt, b, n2.outputs["Factor"], 0.26, 0.008)
    MATS["wood"] = mat

    # 6) Dark window glass
    MATS["glass"] = make_plain_pbr("MAT_WindowGlass", (0.015, 0.022, 0.034), 0.05, 0.0, 1.5, 0.55, 0.03, 0.5)[0]

    # 7) Aged cast iron / bronze lamp metal
    mat, nt, b = init_mat("MAT_AgedIron")
    set_bsdf(b, "Base Color", (0.14, 0.10, 0.07, 1.0))
    set_bsdf(b, "Metallic", 1.0)
    set_bsdf(b, "IOR", 1.45)
    set_bsdf(b, "Specular IOR Level", 0.5)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = shader_noise(nt, geo.outputs["Position"], 8.0, 5.0, 0.6, 0.3)
    n2 = shader_noise(nt, geo.outputs["Position"], 40.0, 5.0, 0.6, 0.2)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    ac = next(s for s in mix.inputs if s.name == "A" and s.type == "RGBA")
    bc = next(s for s in mix.inputs if s.name == "B" and s.type == "RGBA")
    fc = next(s for s in mix.inputs if s.name == "Factor" and s.type == "VALUE")
    ac.default_value = (0.10, 0.070, 0.045, 1.0)
    bc.default_value = (0.34, 0.25, 0.17, 1.0)
    fm = map_range(nt, n1.outputs["Factor"], 0.0, 1.0, 0.0, 0.85)
    nt.links.new(fm.outputs["Result"], fc)
    oc = next(s for s in mix.outputs if s.name == "Result" and s.type == "RGBA")
    nt.links.new(oc, b.inputs["Base Color"])
    rmap = map_range(nt, n1.outputs["Factor"], 0.0, 1.0, 0.24, 0.52)
    nt.links.new(rmap.outputs["Result"], b.inputs["Roughness"])
    add_bump(nt, b, n2.outputs["Factor"], 0.20, 0.007)
    MATS["iron"] = mat

    # 8) Downpipes, zinc gutters
    MATS["pipe"] = make_plain_pbr("MAT_ZincPipe", (0.17, 0.20, 0.24), 0.42, 1.0, 1.45, 0.0, 0.03, 0.5)[0]

    # 9) Roof eaves / slate
    mat, nt, b = init_mat("MAT_RoofSlate")
    set_bsdf(b, "Base Color", (0.045, 0.055, 0.072, 1.0))
    set_bsdf(b, "Metallic", 0.0)
    set_bsdf(b, "IOR", 1.45)
    set_bsdf(b, "Specular IOR Level", 0.4)
    set_bsdf(b, "Coat Weight", 0.18)
    set_bsdf(b, "Coat Roughness", 0.10)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = shader_noise(nt, geo.outputs["Position"], 5.0, 4.0, 0.55, 0.3)
    n2 = shader_noise(nt, geo.outputs["Position"], 30.0, 6.0, 0.6, 0.2)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    ac = next(s for s in mix.inputs if s.name == "A" and s.type == "RGBA")
    bc = next(s for s in mix.inputs if s.name == "B" and s.type == "RGBA")
    fc = next(s for s in mix.inputs if s.name == "Factor" and s.type == "VALUE")
    ac.default_value = (0.030, 0.040, 0.058, 1.0)
    bc.default_value = (0.095, 0.110, 0.135, 1.0)
    fm = map_range(nt, n1.outputs["Factor"], 0.0, 1.0, 0.0, 0.75)
    nt.links.new(fm.outputs["Result"], fc)
    oc = next(s for s in mix.outputs if s.name == "Result" and s.type == "RGBA")
    nt.links.new(oc, b.inputs["Base Color"])
    rmap = map_range(nt, n1.outputs["Factor"], 0.0, 1.0, 0.28, 0.62)
    nt.links.new(rmap.outputs["Result"], b.inputs["Roughness"])
    add_bump(nt, b, n2.outputs["Factor"], 0.25, 0.008)
    MATS["roof"] = mat

    # 10) Puddle: near-black water, very low roughness, animated geometry shimmer.
    mat, nt, b = init_mat("MAT_PuddleWater")
    set_bsdf(b, "Base Color", (0.020, 0.031, 0.044, 1.0))
    set_bsdf(b, "Metallic", 0.0)
    set_bsdf(b, "IOR", 1.333)
    set_bsdf(b, "Specular IOR Level", 0.55)
    set_bsdf(b, "Coat Weight", 0.35)
    set_bsdf(b, "Coat Roughness", 0.015)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = shader_noise(nt, geo.outputs["Position"], 4.5, 5.0, 0.5, 0.25)
    n2 = shader_noise(nt, geo.outputs["Position"], 28.0, 7.0, 0.6, 0.3)
    rmap = map_range(nt, n1.outputs["Factor"], 0.0, 1.0, 0.008, 0.038)
    nt.links.new(rmap.outputs["Result"], b.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.010
    nt.links.new(n2.outputs["Factor"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    MATS["water"] = mat

    # 11) Warm lantern glass: glowing honey-amber body with a face-on emission gradient.
    mat, nt, b = init_mat("MAT_LampGlass")
    set_bsdf(b, "Base Color", (0.82, 0.42, 0.13, 1.0))
    set_bsdf(b, "Roughness", 0.13)
    set_bsdf(b, "Metallic", 0.0)
    set_bsdf(b, "IOR", 1.333)
    set_bsdf(b, "Coat Weight", 0.45)
    set_bsdf(b, "Coat Roughness", 0.04)
    set_bsdf(b, "Emission Color", (1.0, 0.55, 0.23, 1.0), "Emission")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY_ADD"
    nt.links.new(lw.outputs["Facing"], fac.inputs[0])
    fac.inputs[1].default_value = 7.5
    fac.inputs[2].default_value = 2.5
    nt.links.new(fac.outputs["Value"], b.inputs["Emission Strength"])
    MATS["lamp_glass"] = mat

    # 12) Warm refractive / glowing bead material for the reverse droplets.
    mat, nt, b = init_mat("MAT_ReverseBead")
    set_bsdf(b, "Base Color", (0.66, 0.35, 0.11, 1.0))
    set_bsdf(b, "Roughness", 0.075)
    set_bsdf(b, "Metallic", 0.0)
    set_bsdf(b, "IOR", 1.333)
    set_bsdf(b, "Coat Weight", 0.60)
    set_bsdf(b, "Coat Roughness", 0.03)
    set_bsdf(b, "Emission Color", (1.0, 0.45, 0.13, 1.0), "Emission")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY_ADD"
    nt.links.new(lw.outputs["Facing"], fac.inputs[0])
    fac.inputs[1].default_value = 4.5
    fac.inputs[2].default_value = 1.0
    nt.links.new(fac.outputs["Value"], b.inputs["Emission Strength"])
    MATS["bead"] = mat

    # 13) Warm, inward-contracting ripple rings (fine gold lines).
    MATS["ring_warm"] = make_plain_pbr("MAT_RingWarm", (0.86, 0.56, 0.22), 0.20, 1.0, 1.45, 0.0, 0.03, 0.5,
                                       emission=(1.0, 0.58, 0.22), emission_strength=0.50)[0]

    # 14) Cool, outward-expanding normal-impact ripples (small, subtle).
    MATS["ring_cold"] = make_plain_pbr("MAT_RingCold", (0.20, 0.35, 0.52), 0.35, 0.0, 1.333, 0.25, 0.05, 0.5,
                                       emission=(0.45, 0.72, 0.95), emission_strength=0.45)[0]

    # 15) Rain: near-warm, near-cool, far-cold. Water-like glossy, slight self-glow
    #     so thin streaks read against the dark alley without becoming white lines.
    MATS["rain_near_warm"] = make_plain_pbr("MAT_RainNearWarm", (0.30, 0.18, 0.09), 0.24, 0.0, 1.333, 0.20, 0.08, 0.35,
                                           emission=(1.0, 0.55, 0.24), emission_strength=0.76)[0]
    MATS["rain_near_cool"] = make_plain_pbr("MAT_RainNearCool", (0.030, 0.045, 0.070), 0.28, 0.0, 1.333, 0.08, 0.10, 0.25,
                                           emission=(0.16, 0.34, 0.62), emission_strength=0.40)[0]
    MATS["rain_far"] = make_plain_pbr("MAT_RainFarCold", (0.020, 0.035, 0.060), 0.32, 0.0, 1.333, 0.05, 0.12, 0.20,
                                     emission=(0.22, 0.42, 0.75), emission_strength=0.24)[0]

    # 16) Far dawn sky veil: cold grey gradient with thin cloud streaks.
    mat, nt, b = init_mat("MAT_FarSkyVeil")
    b.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    b.inputs["Roughness"].default_value = 1.0
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    zmap = map_range(nt, sep.outputs["Z"], 0.0, 7.0, 0.0, 1.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    while len(cr.elements) > 2:
        cr.elements.remove(cr.elements[-1])
    cr.elements[0].position = 0.00
    cr.elements[0].color = (0.50, 0.58, 0.68, 1.0)
    cr.elements[1].position = 1.00
    cr.elements[1].color = (0.012, 0.022, 0.040, 1.0)
    for pos, col in [(0.12, (0.44, 0.52, 0.62, 1.0)),
                     (0.22, (0.28, 0.35, 0.47, 1.0)),
                     (0.33, (0.16, 0.21, 0.31, 1.0)),
                     (0.50, (0.070, 0.100, 0.160, 1.0)),
                     (0.75, (0.030, 0.045, 0.075, 1.0))]:
        e = cr.elements.new(pos)
        e.color = col
    nt.links.new(zmap.outputs["Result"], ramp.inputs["Factor"])
    # soft cold cloud streaks
    ncloud = shader_noise(nt, geo.outputs["Position"], 1.1, 2.0, 0.5, 0.0)
    fm = map_range(nt, ncloud.outputs["Factor"], 0.50, 0.90, 0.0, 0.025)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    ac = next(s for s in mix.inputs if s.name == "A" and s.type == "RGBA")
    bc = next(s for s in mix.inputs if s.name == "B" and s.type == "RGBA")
    fc = next(s for s in mix.inputs if s.name == "Factor" and s.type == "VALUE")
    nt.links.new(ramp.outputs["Color"], ac)
    bc.default_value = (0.48, 0.56, 0.66, 1.0)
    nt.links.new(fm.outputs["Result"], fc)
    oc = next(s for s in mix.outputs if s.name == "Result" and s.type == "RGBA")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.00
    nt.links.new(oc, em.inputs["Color"])
    outn = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    MATS["sky"] = mat


# -----------------------------------------------------------------------------
# Geometry helpers
# -----------------------------------------------------------------------------
def mesh_obj(name, mesh, collection, mat=None, hide_render=False):
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    obj.hide_render = hide_render
    return obj


def smooth_mesh(mesh, smooth=True):
    if len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()


def build_boxes_plain(name, boxes, mat, collection, smooth=False):
    """boxes: (cx, cy, cz, sx, sy, sz) – simple cubes, no bevel."""
    bm = bmesh.new()
    for box in boxes:
        cx, cy, cz, sx, sy, sz = box[0:6]
        M = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    bm.normal_update()
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    smooth_mesh(me, smooth)
    return mesh_obj(name, me, collection, mat)


def build_boxes_beveled(name, specs, mat, collection, default_bevel=0.02, segments=2, smooth=True):
    """specs: (cx, cy, cz, sx, sy, sz, rot_z, bevel_or_None)."""
    bm = bmesh.new()
    for spec in specs:
        cx, cy, cz, sx, sy, sz = spec[0:6]
        rz = spec[6] if len(spec) > 6 else 0.0
        bev = spec[7] if len(spec) > 7 and spec[7] is not None else default_bevel
        M = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0))
        tb = bmesh.new()
        bmesh.ops.create_cube(tb, size=1.0, matrix=M)
        if bev > 0.0:
            bmesh.ops.bevel(tb, geom=list(tb.edges), offset=bev, segments=segments,
                            affect="EDGES", clamp_overlap=True, profile=0.5)
        tb.normal_update()
        tmp = bpy.data.meshes.new("_tmp_bevel")
        tb.to_mesh(tmp)
        tb.free()
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    bm.normal_update()
    if len(bm.faces):
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    smooth_mesh(me, smooth)
    return mesh_obj(name, me, collection, mat)


def lathe_mesh(profile, segments=16, bend=0.0, origin=(0.0, 0.0, 0.0)):
    """Surface of revolution along Z from profile [(z, radius), ...] with poles where r=0.
    bend shifts rings in local X by bend*(z-origin.z+0.5)^2 (for asymmetric rain streaks)."""
    bm = bmesh.new()
    ox, oy, oz = origin
    rings = []
    for z, r in profile:
        zz = oz + z
        shift = bend * ((z + 0.5) ** 2) if bend else 0.0
        if r <= 1e-8:
            v = bm.verts.new((ox + shift, oy, zz))
            rings.append(("pole", [v]))
        else:
            vs = []
            for j in range(segments):
                th = math.tau * j / segments
                vs.append(bm.verts.new((ox + shift + r * math.cos(th), oy + r * math.sin(th), zz)))
            rings.append(("ring", vs))
    for i in range(len(rings) - 1):
        ka, A = rings[i]
        kb, B = rings[i + 1]
        if ka == "pole" and kb == "ring":
            p = A[0]
            for j in range(segments):
                bm.faces.new((p, B[(j + 1) % segments], B[j]))
        elif ka == "ring" and kb == "pole":
            p = B[0]
            for j in range(segments):
                bm.faces.new((A[j], A[(j + 1) % segments], p))
        elif ka == "ring" and kb == "ring":
            for j in range(segments):
                bm.faces.new((A[j], A[(j + 1) % segments], B[(j + 1) % segments], B[j]))
    bm.normal_update()
    if len(bm.faces):
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("_lathe_mesh")
    bm.to_mesh(me)
    bm.free()
    smooth_mesh(me, True)
    return me


def tori_mesh(tori, major_segments=48, minor_segments=8):
    """tori: [(cx, cy, cz, major_radius, minor_radius), ...] merged into one mesh."""
    bm = bmesh.new()
    for cx, cy, cz, R, r in tori:
        rows = []
        for i in range(major_segments):
            th = math.tau * i / major_segments
            row = []
            for k in range(minor_segments):
                ph = math.tau * k / minor_segments
                rad = R + r * math.cos(ph)
                row.append(bm.verts.new((cx + rad * math.cos(th), cy + rad * math.sin(th), cz + r * math.sin(ph))))
            rows.append(row)
        for i in range(major_segments):
            a = rows[i]
            b = rows[(i + 1) % major_segments]
            for k in range(minor_segments):
                k2 = (k + 1) % minor_segments
                bm.faces.new((a[k], b[k], b[k2], a[k2]))
    bm.normal_update()
    if len(bm.faces):
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("_tori_mesh")
    bm.to_mesh(me)
    bm.free()
    smooth_mesh(me, True)
    return me


def cones_mesh(cones, segments=16):
    """cones: [(cx, cy, cz, r_bottom, r_top, depth), ...] merged into one mesh, axis Z."""
    bm = bmesh.new()
    for cx, cy, cz, r1, r2, depth in cones:
        M = Matrix.Translation((cx, cy, cz))
        tb = bmesh.new()
        bmesh.ops.create_cone(tb, cap_ends=True, cap_tris=False, segments=segments,
                              radius1=r1, radius2=r2, depth=depth, matrix=M)
        tb.normal_update()
        tmp = bpy.data.meshes.new("_tmp_cone")
        tb.to_mesh(tmp)
        tb.free()
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    bm.normal_update()
    if len(bm.faces):
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("_cones_mesh")
    bm.to_mesh(me)
    bm.free()
    smooth_mesh(me, True)
    return me


def torus_at(name, cx, cy, cz, major, minor, mat, collection, seg=40, mseg=10):
    me = tori_mesh([(cx, cy, cz, major, minor)], seg, mseg)
    me.name = name + "_mesh"
    return mesh_obj(name, me, collection, mat)


# -----------------------------------------------------------------------------
# Puddle outline
# -----------------------------------------------------------------------------
def _wrap_angle(a):
    while a > math.pi:
        a -= math.tau
    while a < -math.pi:
        a += math.tau
    return a


def puddle_shape(theta):
    """Radial factor in normalized polar coordinates. Smooth, organic outline with two
    concave bays towards the camera-bottom corners and a bulge toward the lamp pool."""
    f = 1.0 + 0.075 * math.sin(3.0 * theta + 0.55) + 0.055 * math.cos(5.0 * theta + 1.10) \
        + 0.032 * math.sin(8.0 * theta + 0.20) + 0.025 * math.cos(11.0 * theta - 0.50)
    for center, amp, width in [(-1.25, 0.42, 0.32), (-1.92, 0.38, 0.30),
                               (-0.57, 0.30, 0.24), (-0.16, 0.16, 0.20)]:
        d = _wrap_angle(theta - center)
        f -= amp * math.exp(-(d / width) ** 2)
    d = _wrap_angle(theta - 2.36)
    f += 0.13 * math.exp(-(d / 0.36) ** 2)
    return max(f, 0.50)


def puddle_rho(x, y):
    dx = (x - PUD_CX) / PUD_RX
    dy = (y - PUD_CY) / PUD_RY
    return math.hypot(dx, dy)


def inside_puddle(x, y, margin=0.0):
    th = math.atan2((y - PUD_CY) / PUD_RY, (x - PUD_CX) / PUD_RX)
    return puddle_rho(x, y) <= puddle_shape(th) - margin


def build_puddle_mesh(name, theta_seg=96, radial_rings=15):
    """Star-shaped smooth basin; fan at centre + quad rings. Normals face +Z."""
    bm = bmesh.new()
    center = bm.verts.new((PUD_CX, PUD_CY, WATER_Z))
    theta = [math.tau * j / theta_seg for j in range(theta_seg)]
    boundaries = [puddle_shape(t) for t in theta]
    ring_rows = []
    for ri in range(1, radial_rings + 1):
        frac = ri / radial_rings
        row = []
        for j, t in enumerate(theta):
            rn = boundaries[j] * frac
            x = PUD_CX + PUD_RX * rn * math.cos(t)
            y = PUD_CY + PUD_RY * rn * math.sin(t)
            row.append(bm.verts.new((x, y, WATER_Z)))
        ring_rows.append(row)
    # fan around centre
    r0 = ring_rows[0]
    for j in range(theta_seg):
        bm.faces.new((center, r0[j], r0[(j + 1) % theta_seg]))
    for i in range(len(ring_rows) - 1):
        a, b = ring_rows[i], ring_rows[i + 1]
        for j in range(theta_seg):
            j2 = (j + 1) % theta_seg
            bm.faces.new((a[j], b[j], b[j2], a[j2]))
    bm.normal_update()
    if len(bm.faces):
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    smooth_mesh(me, True)
    return me


# -----------------------------------------------------------------------------
# Stage: wet flagstones, puddle water, islands
# -----------------------------------------------------------------------------
def build_stage(col_stage, col_puddle):
    rng = seeded("cobbles")
    # Dark mortar bed under everything
    build_boxes_plain("GEO_Pavement_Mortar", [(0.0, 7.625, -0.002, 5.60, 21.75, 0.012)], MATS["mortar"], col_stage)

    # Irregular rows of wet bluestone flagstones; skip those submerged well inside puddle.
    slabs = []
    rows_y0, rows_y1 = -3.25, 12.7
    y = rows_y0
    row_no = 0
    while y < rows_y1:
        depth = rng.uniform(0.36, 0.56)
        if y + depth > rows_y1 + 0.35:
            depth = rows_y1 + 0.35 - y
        x = -2.66
        while x < 2.65:
            w = rng.uniform(0.34, 0.72)
            if x + w > 2.66:
                w = 2.66 - x
            if w < 0.15:
                break
            cx = x + w / 2.0
            cy = y + depth / 2.0
            if not inside_puddle(cx, cy, margin=0.02):
                top = rng.uniform(0.028, 0.050) + (0.012 if row_no % 2 == 0 else 0.0)
                base = -0.012
                sx = w - 0.028
                sy = depth - 0.028
                t = top - base
                cz = (top + base) / 2.0
                rz = rng.uniform(-0.018, 0.018)
                bev = min(0.020, 0.38 * t)
                slabs.append((cx, cy, cz, sx, sy, t, rz, bev))
            x += w
        y += depth
        row_no += 1
    geo_cobbles = build_boxes_beveled("GEO_Cobbles_Wet", slabs, MATS["stone"], col_stage, segments=2, smooth=True)

    # A few wet flagstone "islands" breaking through the mirror surface.
    islands = []
    island_centres = [(0.60, -0.58, 0.104, 0.86, 0.50, 0.035),
                      (0.98, -0.24, 0.092, 0.68, 0.46, -0.020),
                      (1.22, 0.35, 0.090, 0.76, 0.50, 0.045),
                      (0.66, 1.12, 0.081, 0.56, 0.42, -0.035),
                      (0.12, 1.88, 0.078, 0.62, 0.42, 0.030),
                      (-0.24, -1.10, 0.076, 0.55, 0.40, 0.040)]
    for cx, cy, top, w, h, rz in island_centres:
        t = top + 0.012
        islands.append((cx, cy, (top - 0.012) / 2.0, w, h, t, rz, 0.018))
    geo_islands = build_boxes_beveled("GEO_Puddle_StoneIslands", islands, MATS["stone"], col_puddle, segments=2, smooth=True)

    # Puddle water mesh
    water_obj = mesh_obj("GEO_PuddleWater", build_puddle_mesh("GEO_PuddleWater"), col_puddle, MATS["water"])
    water_obj["animation"] = "Geometry Nodes periodic wave shimmer, period 192 frames"
    return geo_cobbles, geo_islands, water_obj


# -----------------------------------------------------------------------------
# Alley architecture
# -----------------------------------------------------------------------------
WALL_X = 2.70

# (side, y0, y1, height)
WALL_SEGMENTS = [
    (-1, -3.25, 4.50, 3.45),
    (-1, 4.50, 7.45, 4.55),
    (-1, 7.45, 10.45, 3.85),
    (1, -3.25, 3.20, 4.15),
    (1, 3.20, 6.60, 3.55),
    (1, 6.60, 10.45, 4.85),
]


def build_alley(col):
    trim_specs, wood_specs, iron_specs, roof_specs = [], [], [], []

    def add_box(target, cx, cy, cz, sx, sy, sz, rz=0.0, bev=None):
        target.append((cx, cy, cz, sx, sy, sz, rz, bev))

    # --- Wall bodies ---
    wall_boxes = []
    for side, y0, y1, h in WALL_SEGMENTS:
        cx = side * (WALL_X + 0.20)
        wall_boxes.append((cx, (y0 + y1) / 2.0, h / 2.0, 0.40, y1 - y0, h))
    build_boxes_plain("GEO_Alley_WallBodies", wall_boxes, MATS["wall"], col, smooth=False)

    # --- Eaves, cornice bands, plinths, pilasters ---
    pilaster_ys_left = {-3.25, 4.50, 7.45, 10.45, 1.05, 6.20, 9.20}
    pilaster_ys_right = {-3.25, 3.20, 6.60, 10.45, 0.0, 4.80, 8.15}
    for side, y0, y1, h in WALL_SEGMENTS:
        inw = -1.0 if side > 0 else 1.0
        xf = side * WALL_X
        yc = (y0 + y1) / 2.0
        ylen = y1 - y0
        # Roof eave overhang into alley
        add_box(roof_specs, xf + inw * 0.12, yc, h - 0.06, 0.30, ylen - 0.03, 0.24, 0.0, 0.035)
        # Extra upper fascia / drip edge
        add_box(roof_specs, xf + inw * 0.05, yc, h + 0.04, 0.12, ylen - 0.02, 0.14, 0.0, 0.025)
        # Stone cornice band under the eave
        add_box(trim_specs, xf + inw * 0.06, yc, h - 0.44, 0.16, ylen - 0.05, 0.17, 0.0, 0.035)
        # Wet stone plinth at ground level
        add_box(trim_specs, xf + inw * 0.05, yc, 0.23, 0.14, ylen - 0.08, 0.46, 0.0, 0.045)
    # Pilasters (vertical dressed-stone strips)
    for side, ys, hs in [(-1, pilaster_ys_left, [3.45, 4.55, 3.85]), (1, pilaster_ys_right, [4.15, 3.55, 4.85])]:
        inw = -1.0 if side > 0 else 1.0
        xf = side * WALL_X
        for yy in sorted(ys):
            hh = 3.4 if side < 0 else 4.0
            add_box(trim_specs, xf + inw * 0.07, yy, hh / 2.0, 0.16, 0.24, hh, 0.0, 0.035)

    # --- Windows ---
    def window(side, y, zc, w, h, style):
        inw = -1.0 if side > 0 else 1.0
        xf = side * WALL_X
        # Glass panel (deep glossy blue-black)
        add_box(glass_specs, xf + inw * 0.055, y, zc, 0.035, w - 0.11, h - 0.11, 0.0, None)
        # Jambs
        for sy in (-1, 1):
            yy = y + sy * (w / 2.0 + 0.045)
            add_box(trim_specs, xf + inw * 0.11, yy, zc, 0.16, 0.09, h + 0.06, 0.0, 0.022)
        # Top / bottom rails
        for szsign in (-1, 1):
            zz = zc + szsign * (h / 2.0 + 0.05)
            add_box(trim_specs, xf + inw * 0.11, y, zz, 0.16, w + 0.18, 0.10, 0.0, 0.022)
        # Deep projecting sill
        add_box(trim_specs, xf + inw * 0.14, y, zc - h / 2.0 - 0.15, 0.24, w + 0.30, 0.11, 0.0, 0.030)
        # Lintel
        add_box(trim_specs, xf + inw * 0.10, y, zc + h / 2.0 + 0.13, 0.17, w + 0.32, 0.13, 0.0, 0.026)
        if style == "shutter":
            for sy in (-1, 1):
                yy = y + sy * (w / 2.0 + 0.29)
                add_box(wood_specs, xf + inw * 0.19, yy, zc, 0.06, 0.31, h - 0.05, 0.0, 0.016)
                # two slim iron hinge straps per shutter
                for zz in (zc - h * 0.27, zc + h * 0.27):
                    add_box(iron_specs, xf + inw * 0.235, yy, zz, 0.025, 0.27, 0.035, 0.0, 0.006)
        else:
            # iron grille across glass
            for yyoff in (-w * 0.32, 0.0, w * 0.32):
                add_box(iron_specs, xf + inw * 0.16, y + yyoff, zc, 0.035, 0.024, h - 0.18, 0.0, 0.006)
            add_box(iron_specs, xf + inw * 0.16, y, zc, 0.035, w - 0.13, 0.022, 0.0, 0.006)
            add_box(iron_specs, xf + inw * 0.16, y, zc - h / 2.0 + 0.10, 0.035, w - 0.13, 0.022, 0.0, 0.006)
            add_box(iron_specs, xf + inw * 0.16, y, zc + h / 2.0 - 0.10, 0.035, w - 0.13, 0.022, 0.0, 0.006)

    glass_specs = []
    # Left wall
    window(-1, 1.55, 1.80, 0.82, 1.25, "shutter")
    window(-1, 3.45, 1.90, 0.92, 1.25, "grille")
    window(-1, 5.90, 2.00, 0.80, 1.45, "shutter")
    window(-1, 8.50, 1.90, 0.88, 1.25, "grille")
    # Right wall
    window(1, 0.60, 1.75, 0.85, 1.25, "shutter")
    window(1, 2.85, 1.90, 0.80, 1.25, "shutter")
    window(1, 6.10, 2.10, 0.85, 1.45, "grille")
    window(1, 8.60, 2.30, 0.88, 1.55, "shutter")

    # --- Right wall old wooden door at y=4.75 ---
    side = 1
    inw = -1.0
    xf = side * WALL_X
    yd, door_w, door_h = 4.75, 0.98, 2.10
    # door leaf
    add_box(wood_specs, xf + inw * 0.075, yd, 0.05 + door_h / 2.0, 0.055, door_w - 0.04, door_h, 0.0, 0.018)
    # jambs
    for sy in (-1, 1):
        add_box(trim_specs, xf + inw * 0.11, yd + sy * (door_w / 2.0 + 0.10), (door_h + 0.26) / 2.0, 0.17, 0.15, door_h + 0.26, 0.0, 0.024)
    # lintel
    add_box(trim_specs, xf + inw * 0.12, yd, door_h + 0.29, 0.20, door_w + 0.46, 0.16, 0.0, 0.030)
    # threshold step
    add_box(trim_specs, xf + inw * 0.19, yd, 0.06, 0.35, door_w + 0.50, 0.12, 0.0, 0.025)
    # iron bands + rivets on door
    for zz in (0.50, 1.05, 1.60):
        add_box(iron_specs, xf + inw * 0.16, yd, zz, 0.030, door_w - 0.12, 0.035, 0.0, 0.006)
    for yy in (yd - 0.26, yd + 0.26):
        add_box(iron_specs, xf + inw * 0.16, yy, 1.06, 0.045, 0.075, 0.16, 0.0, 0.008)
    # small iron sign bracket above door lintel
    add_box(iron_specs, xf + inw * 0.10, yd, door_h + 0.52, 0.08, 0.03, 0.18, 0.0, 0.005)

    # --- Small hanging shop sign (aged iron bracket + dark wood board) ---
    # bracket project from right wall above door, between door and right wall edge
    sign_y, sign_z = 4.75, 2.83
    add_box(iron_specs, xf + inw * 0.18, sign_y, sign_z + 0.10, 0.08, 0.46, 0.03, 0.0, 0.005)
    add_box(iron_specs, xf + inw * 0.26, sign_y - 0.22, sign_z - 0.09, 0.08, 0.03, 0.22, 0.0, 0.004)
    add_box(wood_specs, xf + inw * 0.30, sign_y - 0.22, sign_z - 0.22, 0.05, 0.52, 0.34, 0.0, 0.028)

    # --- Downpipes: vertical zinc tubes with iron brackets ---
    pipe_specs = []
    # left wall at y=4.78, right wall at y=1.85
    pipes = [(-1, 4.78, 0.16, 4.20), (1, 1.85, 0.16, 3.80)]
    pipe_es = []
    for side, yy, zlo, zhi in pipes:
        inw = -1.0 if side > 0 else 1.0
        xf = side * WALL_X
        px = xf + inw * 0.075
        depth = zhi - zlo
        cz = (zlo + zhi) / 2.0
        pipe_objects_specs = [(px, yy, cz, 0.048, 0.048, depth)]
        # bracket rings: beveled iron collars around the pipe every ~0.9m
        for zz in [zlo + 0.38, zlo + 1.2, zlo + 2.0, zhi - 0.2]:
            add_box(iron_specs, px + inw * 0.02, yy, zz, 0.17, 0.14, 0.07, 0.0, 0.015)
        pipe_es.append((px, yy, cz, 0.048, 0.048, depth))
    geo_pipes = mesh_obj("GEO_Downpipes", cones_mesh(pipe_es, segments=16), col, MATS["pipe"])
    # one small drip spout at each pipe foot (angled lip into the puddle for right pipe)
    spout_es = []
    for side, yy, zlo, zhi in pipes:
        inw = -1.0 if side > 0 else 1.0
        px = side * WALL_X + inw * 0.075
        spout_es.append((px + inw * 0.05, yy, zlo - 0.02, 0.060, 0.050, 0.11))
    geo_spouts = mesh_obj("GEO_PipeSpouts", cones_mesh(spout_es, segments=16), col, MATS["pipe"])

    # --- Build aggregated detail meshes ---
    geo_trim = build_boxes_beveled("GEO_Alley_StoneTrim", trim_specs, MATS["trim"], col, default_bevel=0.022, segments=2)
    geo_wood = build_boxes_beveled("GEO_Alley_DarkTimber", wood_specs, MATS["wood"], col, default_bevel=0.014, segments=2)
    geo_iron = build_boxes_beveled("GEO_Alley_IronDetails", iron_specs, MATS["iron"], col, default_bevel=0.008, segments=2)
    geo_glass = build_boxes_plain("GEO_WindowGlass", glass_specs, MATS["glass"], col, smooth=False)
    geo_roof = build_boxes_beveled("GEO_Alley_RoofEaves", roof_specs, MATS["roof"], col, default_bevel=0.022, segments=2)

    # --- Far cross-wall with a semicircular arched opening (leads to grey dawn) ---
    arch_cx, arch_spring, arch_r, wall_top = 0.0, 1.55, 1.12, 4.80
    boundary = []
    boundary.append((-WALL_X, 0.0))
    boundary.append((-arch_r, 0.0))
    boundary.append((-arch_r, arch_spring))
    for k in range(1, 24):
        phi = math.pi * (1.0 - k / 24.0)
        boundary.append((arch_r * math.cos(phi), arch_spring + arch_r * math.sin(phi)))
    boundary.append((arch_r, arch_spring))
    boundary.append((arch_r, 0.0))
    boundary.append((WALL_X, 0.0))
    boundary.append((WALL_X, wall_top))
    boundary.append((-WALL_X, wall_top))
    # Ensure CCW
    area = sum(boundary[i][0] * boundary[(i + 1) % len(boundary)][1] -
               boundary[(i + 1) % len(boundary)][0] * boundary[i][1] for i in range(len(boundary)))
    if area < 0:
        boundary.reverse()
    y_front, y_back = 10.40, 10.82
    bm = bmesh.new()
    fverts = [bm.verts.new((x, y_front, z)) for x, z in boundary]
    bverts = [bm.verts.new((x, y_back, z)) for x, z in boundary]
    n = len(boundary)
    # front/back faces via tessellation of concave polygon
    tri_indices = tessellate_polygon([[Vector((x, 0.0, z)) for x, z in boundary]])
    for tri in tri_indices:
        a, b_, c = tri
        bm.faces.new((fverts[a], fverts[b_], fverts[c]))
        bm.faces.new((bverts[a], bverts[c], bverts[b_]))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fverts[i], fverts[j], bverts[j], bverts[i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me_arch = bpy.data.meshes.new("GEO_ArchGateway_Wall_mesh")
    bm.to_mesh(me_arch)
    bm.free()
    smooth_mesh(me_arch, False)
    geo_arch = mesh_obj("GEO_ArchGateway_Wall", me_arch, col, MATS["wall"])

    # Arch surround: a proud stone ring in front of the wall (from springline over the top)
    ring_inner, ring_outer = arch_r, 1.36
    RING_YF, RING_YB = 10.24, 10.41
    nseg = 28
    bm = bmesh.new()
    fin, fout, bin_, bout = [], [], [], []
    for k in range(nseg + 1):
        phi = math.pi * (1.0 - k / nseg)
        # boundary moves from left springline over the top to right springline
        ix, iz = arch_r * math.cos(phi), arch_spring + arch_r * math.sin(phi)
        ox, oz = ring_outer * math.cos(phi), arch_spring + ring_outer * math.sin(phi)
        fin.append(bm.verts.new((ix, RING_YF, iz)))
        fout.append(bm.verts.new((ox, RING_YF, oz)))
        bin_.append(bm.verts.new((ix, RING_YB, iz)))
        bout.append(bm.verts.new((ox, RING_YB, oz)))
    for k in range(nseg):
        # front face (visible from alley)
        bm.faces.new((fin[k], fout[k], fout[k + 1], fin[k + 1]))
        # back face
        bm.faces.new((bin_[k], bin_[k + 1], bout[k + 1], bout[k]))
        # inner rim
        bm.faces.new((fin[k], fin[k + 1], bin_[k + 1], bin_[k]))
        # outer rim
        bm.faces.new((fout[k], bout[k], bout[k + 1], fout[k + 1]))
    # end caps at springline
    bm.faces.new((fin[0], fout[0], bout[0], bin_[0]))
    bm.faces.new((fin[-1], bin_[-1], bout[-1], fout[-1]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me_ring = bpy.data.meshes.new("GEO_ArchGateway_Ring_mesh")
    bm.to_mesh(me_ring)
    bm.free()
    smooth_mesh(me_ring, False)
    geo_ring = mesh_obj("GEO_ArchGateway_StoneRing", me_ring, col, MATS["trim"])

    # Jamb blocks flanking the opening, plus keystone above the crown
    arch_trim = [
        (-(arch_r + 0.09), 10.30, arch_spring / 2.0, 0.21, 0.25, arch_spring + 0.12, 0.0, 0.030),
        ((arch_r + 0.09), 10.30, arch_spring / 2.0, 0.21, 0.25, arch_spring + 0.12, 0.0, 0.030),
        (0.0, 10.22, arch_spring + arch_r + 0.10, 0.26, 0.25, 0.38, 0.0, 0.030),
    ]
    geo_arch_trim = build_boxes_beveled("GEO_ArchGateway_JambsKeystone", arch_trim, MATS["trim"], col, default_bevel=0.028, segments=2)
    # Stone doorstep sill at the gateway
    geo_arch_threshold = build_boxes_beveled("GEO_ArchGateway_Sill",
        [(-1.62, 10.30, 0.04, 0.26, 0.36, 0.09, 0.13, 0.03),
         (1.62, 10.30, 0.04, 0.26, 0.36, 0.09, -0.13, 0.03)], MATS["trim"], col, default_bevel=0.025, segments=2)

    # --- Distant dawn-grey veil beyond the arch (covers only where alley roofs/openings leave sky) ---
    # Mesh in XZ plane at y=18; normal faces -Y toward camera.
    sky_mesh = bpy.data.meshes.new("GEO_FarDawnVeil_mesh")
    sky_mesh.from_pydata([(-14.0, 18.0, -2.0), (14.0, 18.0, -2.0), (14.0, 18.0, 16.0), (-14.0, 18.0, 16.0)], [], [(0, 1, 2, 3)])
    sky_mesh.update()
    smooth_mesh(sky_mesh, False)
    geo_sky = mesh_obj("GEO_FarDawnVeil", sky_mesh, col, MATS["sky"])

    return geo_arch, geo_ring, geo_sky, geo_cobbles if False else None


# -----------------------------------------------------------------------------
# Street lamp
# -----------------------------------------------------------------------------
def build_lamp(col):
    lx, ly = LAMP_X, LAMP_Y
    # Iron cones: base foot, tapered post, lantern support flange, finial, 8 cage rods, inner stem.
    cones = []
    # plinth foot
    cones.append((lx, ly, 0.11, 0.17, 0.11, 0.22))
    cones.append((lx, ly, 0.25, 0.125, 0.085, 0.10))
    # tapered post (z 0.22 .. 1.21)
    cones.append((lx, ly, 0.72, 0.050, 0.030, 1.02))
    # decorative mid collars (cones small)
    cones.append((lx, ly, 0.50, 0.062, 0.052, 0.06))
    cones.append((lx, ly, 0.97, 0.052, 0.044, 0.05))
    cones.append((lx, ly, 1.19, 0.043, 0.035, 0.06))
    # lower lantern collar / support flare
    cones.append((lx, ly, 1.25, 0.080, 0.152, 0.16))
    # 8 slender cage rods around radius 0.155, z 1.33..1.72
    for k in range(8):
        th = math.tau * k / 8.0 + math.pi / 8.0
        r = 0.157
        cones.append((lx + r * math.cos(th), ly + r * math.sin(th), 1.525, 0.0065, 0.0065, 0.39))
    # top finial / inner button
    cones.append((lx, ly, 1.885, 0.028, 0.012, 0.07))
    geo_iron = mesh_obj("GEO_Lamp_Iron", cones_mesh(cones, segments=14), col, MATS["iron"])

    # Tori: base ring, collars, cage hoops, crown ring.
    tori = [
        (lx, ly, 0.215, 0.112, 0.022),
        (lx, ly, 0.263, 0.078, 0.018),
        (lx, ly, 0.525, 0.055, 0.012),
        (lx, ly, 1.015, 0.046, 0.010),
        (lx, ly, 1.32, 0.155, 0.011),
        (lx, ly, 1.50, 0.157, 0.0055),
        (lx, ly, 1.72, 0.152, 0.010),
        (lx, ly, 1.765, 0.142, 0.009),
    ]
    geo_rings = mesh_obj("GEO_Lamp_Iron_Rings", tori_mesh(tori, 48, 10), col, MATS["iron"])

    # Glowing lantern glass body (profile absolute world z; origin at lamp x/y, z 0)
    glass_profile = [
        (1.225, 0.0), (1.245, 0.060), (1.31, 0.112), (1.39, 0.134),
        (1.48, 0.146), (1.56, 0.139), (1.63, 0.118), (1.68, 0.074), (1.705, 0.0),
    ]
    glass_mesh = lathe_mesh(glass_profile, segments=32, origin=(lx, ly, 0.0))
    glass_mesh.name = "GEO_Lamp_Glass_mesh"
    geo_glass = mesh_obj("GEO_Lamp_Glass", glass_mesh, col, MATS["lamp_glass"])

    # Crown cap / conical hood (iron lathe, absolute z)
    hood_profile = [
        (1.71, 0.0), (1.712, 0.156), (1.75, 0.153), (1.79, 0.142), (1.86, 0.115),
        (1.915, 0.080), (1.945, 0.040), (1.955, 0.0),
    ]
    hood_mesh = lathe_mesh(hood_profile, segments=32, origin=(lx, ly, 0.0))
    hood_mesh.name = "GEO_Lamp_Hood_mesh"
    geo_hood = mesh_obj("GEO_Lamp_Hood", hood_mesh, col, MATS["iron"])

    # Small cast finial orb on top
    sphere = lathe_mesh([(-0.05, 0.0), (-0.04, 0.03), (-0.025, 0.048), (0.0, 0.055),
                         (0.025, 0.048), (0.04, 0.03), (0.05, 0.0)], segments=20, origin=(lx, ly, 1.985))
    sphere.name = "GEO_Lamp_Finial_mesh"
    finial = mesh_obj("GEO_Lamp_Finial", sphere, col, MATS["iron"])

    # tiny iron spike through cap
    return geo_iron, geo_rings, geo_glass, geo_hood, finial


# -----------------------------------------------------------------------------
# World, lights, camera, compositor
# -----------------------------------------------------------------------------
def build_camera(col_cam):
    cam_data = bpy.data.cameras.new("CAM_Main")
    cam_data.lens = CAM_LENS
    cam_data.sensor_width = CAM_SENSOR
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.clip_start = 0.04
    cam_data.clip_end = 120.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = (FOCUS_POINT - CAM_LOC).length
    cam_data.dof.aperture_fstop = CAM_FSTOP
    cam_data.dof.aperture_blades = 7

    cam = bpy.data.objects.new("CAM_Main", cam_data)
    col_cam.objects.link(cam)
    cam.location = CAM_LOC
    cam.rotation_euler = (CAM_TARGET - CAM_LOC).to_track_quat("-Z", "Y").to_euler()
    cam["fixed_camera"] = True
    cam["lens_mm"] = CAM_LENS
    scene = bpy.context.scene
    scene.camera = cam

    # Focus helper empty (optional rig marker)
    focus = bpy.data.objects.new("CTL_Focus_LampPool", None)
    focus.empty_display_type = "SPHERE"
    focus.empty_display_size = 0.08
    focus.location = FOCUS_POINT
    col_cam.objects.link(focus)
    return cam, focus


def build_world_and_lights(col_lights):
    scene = bpy.context.scene
    # Cold pre-dawn ambient world for fill and reflections
    world = bpy.data.worlds.new("WORLD_DawnGray")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is None:
        bg = nt.nodes.new("ShaderNodeBackground")
        outn = nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(bg.outputs["Background"], outn.inputs["Surface"])
    bg.inputs["Color"].default_value = (0.060, 0.095, 0.145, 1.0)
    bg.inputs["Strength"].default_value = 0.58

    def add_light(name, kind, loc, energy, color, size=1.0, target=None, **extra):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        ld.color = color
        for k, v in extra.items():
            if hasattr(ld, k):
                setattr(ld, k, v)
        lo = bpy.data.objects.new(name, ld)
        col_lights.objects.link(lo)
        lo.location = loc
        if target is not None:
            lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    # Warm lamp: low key point for broad amber fill + downward spot for the puddle pool.
    lamp_center = (LAMP_X, LAMP_Y, 1.50)
    lamp_key = add_light("LGT_Lamp_Key", "POINT", lamp_center, 380.0, (1.0, 0.47, 0.19),
                         size=0.09, shadow_soft_size=0.08)
    lamp_spot = add_light("LGT_Lamp_PoolSpot", "SPOT", (LAMP_X, LAMP_Y, 1.52), 1100.0, (1.0, 0.50, 0.22),
                          target=(-1.25, 0.85, 0.05),
                          spot_size=math.radians(72.0), spot_blend=0.75, shadow_soft_size=0.11)
    # A soft warm bounce from the lantern shoulder to widen the golden crown on the wall.
    lamp_fill = add_light("LGT_Lamp_Fill", "AREA", (LAMP_X - 0.10, LAMP_Y - 0.15, 1.62), 55.0, (1.0, 0.52, 0.24),
                          target=(0.0, 0.45, 0.25), shape="DISK", size=0.65)
    if hasattr(lamp_fill.data, "spread"):
        lamp_fill.data.spread = math.radians(120.0)

    # Cold dawn backlight from the far end / arch, grazing walls and puddle.
    dawn_back = add_light("LGT_Dawn_Back", "AREA", (0.0, 10.6, 3.8), 1250.0, (0.48, 0.63, 0.82),
                          target=(-0.10, 0.80, 0.45), shape="RECTANGLE", size=4.5, size_y=3.6)
    if hasattr(dawn_back.data, "spread"):
        dawn_back.data.spread = math.radians(140.0)
    # High soft cold skylight overhead
    dawn_top = add_light("LGT_Dawn_Top", "AREA", (0.5, 3.3, 5.8), 360.0, (0.52, 0.66, 0.84),
                         target=(-0.1, 1.0, 0.5), shape="RECTANGLE", size=3.4, size_y=2.8)
    if hasattr(dawn_top.data, "spread"):
        dawn_top.data.spread = math.radians(150.0)
    # Low-intensity cool front fill just to keep right-hand near pavement legible.
    dawn_fill = add_light("LGT_Dawn_NearFill", "AREA", (2.3, -1.0, 3.0), 180.0, (0.50, 0.62, 0.78),
                          target=(0.2, 0.8, 0.4), shape="DISK", size=1.8)
    if hasattr(dawn_fill.data, "spread"):
        dawn_fill.data.spread = math.radians(125.0)
    return lamp_key, lamp_spot, lamp_fill, dawn_back, dawn_top, dawn_fill


def setup_render(scene, width, height, samples=32, engine="eevee"):
    r = scene.render
    r.resolution_x = width
    r.resolution_y = height
    r.resolution_percentage = 100
    r.fps = FPS
    r.fps_base = 1.0
    r.use_compositing = True
    r.film_transparent = False
    r.use_motion_blur = False
    if engine == "cycles":
        r.engine = "CYCLES"
        c = scene.cycles
        c.device = "GPU"
        c.samples = samples
        c.use_adaptive_sampling = True
        c.adaptive_threshold = 0.02
        c.use_denoising = True
        if hasattr(c, "denoiser"):
            c.denoiser = "OPENIMAGEDENOISE"
        c.max_bounces = 6
        c.glossy_bounces = 4
        c.transmission_bounces = 6
        c.use_animated_seed = False
        c.seed = 0
    else:
        r.engine = "BLENDER_EEVEE"
        e = scene.eevee
        e.taa_render_samples = max(4, int(samples))
        e.use_shadows = True
        e.use_raytracing = True
        try:
            e.ray_tracing_options.resolution_scale = "1"
            e.ray_tracing_options.screen_trace_quality = 0.5
            e.ray_tracing_options.screen_trace_thickness = 0.12
            e.ray_tracing_options.trace_max_roughness = 0.65
            e.ray_tracing_options.use_denoise = True
        except Exception:
            pass
        e.use_fast_gi = True
        e.shadow_ray_count = 2
        e.shadow_step_count = 8
    vs = scene.view_settings
    vs.view_transform = "AgX"
    try:
        vs.look = "AgX - Medium High Contrast"
    except Exception:
        vs.look = "None"
    vs.exposure = 0.55
    vs.gamma = 1.0


def build_compositor(scene):
    cg = bpy.data.node_groups.new("COMP_RainLoop", "CompositorNodeTree")
    cg.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = cg.nodes.new("CompositorNodeRLayers")
    rl.scene = scene
    rl.location_absolute = Vector((0, 0))
    glare = cg.nodes.new("CompositorNodeGlare")
    try:
        glare.inputs["Type"].default_value = "Bloom"
        glare.inputs["Quality"].default_value = "High"
    except Exception as ex:
        print("Glare config warning:", ex)
    glare.inputs["Threshold"].default_value = 1.10
    glare.inputs["Smoothness"].default_value = 0.25
    glare.inputs["Strength"].default_value = 0.45
    glare.inputs["Size"].default_value = 0.50
    glare.inputs["Saturation"].default_value = 1.0
    outn = cg.nodes.new("NodeGroupOutput")
    cg.links.new(rl.outputs["Image"], glare.inputs["Image"])
    cg.links.new(glare.outputs["Image"], outn.inputs["Image"])
    scene.compositing_node_group = cg
    scene.use_nodes = True
    try:
        scene.compositor_device = "GPU"
    except Exception:
        pass
    return cg


def build_scene():
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.name = "RainFallingBackwards_Loop8s"
    scene.frame_start = 1
    scene.frame_end = LOOP_FRAMES
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.use_nodes = True

    build_materials()

    cols = {
        "stage": ensure_collection("00_Stage_Pavement"),
        "alley": ensure_collection("01_Alley_Architecture"),
        "lamp": ensure_collection("02_WarmStreetLamp"),
        "puddle": ensure_collection("03_PuddleWater"),
        "rain_near": ensure_collection("04_Rain_Near_WarmCool"),
        "rain_far": ensure_collection("05_Rain_Far_Cold"),
        "reverse": ensure_collection("06_ReverseDrops_And_Ripples"),
        "normal_ripples": ensure_collection("07_NormalImpactRipples"),
        "lights": ensure_collection("08_Lights"),
        "camera": ensure_collection("09_Camera_Focus"),
        "sources": ensure_collection("99_Generator_SourceMeshes"),
    }

    build_stage(cols["stage"], cols["puddle"])
    build_alley(cols["alley"])
    build_lamp(cols["lamp"])
    cam, focus = build_camera(cols["camera"])
    build_world_and_lights(cols["lights"])
    setup_render(scene, 1920, 1080, samples=32, engine="eevee")
    build_compositor(scene)

    # Loop metadata baked into .blend
    scene["title"] = "倒着下的雨 / Rain Falling Backwards"
    scene["loop_seed"] = SEED
    scene["loop_fps"] = FPS
    scene["loop_frames"] = LOOP_FRAMES
    scene["loop_seconds"] = LOOP_FRAMES / FPS
    scene["loop_phase_rule"] = "All animated phases use ((frame - 1) mod 192); frame 193 is state-identical to frame 1."
    scene["final_frame_range"] = "1-192 (frame 193 is validation only; never included)"
    scene["author_note"] = "Most rain falls normally. Only the lamp-lit pool hosts upward-flying beads; their fine rings contract inward while normal impact rings elsewhere expand outward."

    return cols


# -----------------------------------------------------------------------------
# Procedural animation: Geometry Nodes for rain, reverse beads, ripples, water
# -----------------------------------------------------------------------------
# DESIGN NOTES
# • Every animated object derives its phase from Scene Time "Frame" with
#   t = (frame - 1 + period - phase) mod period.  Every period divides 192, so
#   frame 193 (frame-1 = 192) maps exactly onto frame 1 for every system.
# • Near rain: 30 faster, thicker, longer streaks close to camera (10 gilded by
#   the lamp, 20 cool). Far rain: 96 fine, short, slow cold streaks deep in the alley.
# • 12 reverse-bead landing points live only in the warm lamp pool.  Each has its
#   own period (96/192 frames), phase, duration, lift height, ballistic profile,
#   bead size, drift, and 2–4 concentric ripple radii.  Ripple radius contracts as
#   (1-p)^1.15, synchronised with the bead lift from its own landing point.
# • 8 small, cool, outward-expanding ripples elsewhere on the puddle mark normal
#   rain impacts (short duty, subtle brightness), so ordinary down-rain and reverse
#   beads coexist rather than the whole shot being time-reversed.
# • Puddle surface receives a Geometry Nodes periodic wave displacement whose
#   temporal phase is ((frame-1) mod 192), so the water itself also loops seamlessly.


def new_gn(name):
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    if hasattr(ng, "interface"):
        ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gin = ng.nodes.new("NodeGroupInput")
    gin.location = (-820, 0)
    gout = ng.nodes.new("NodeGroupOutput")
    gout.location = (920, 0)
    return ng, gin, gout


def gn_math(ng, op, a=None, b=None, c=None):
    n = ng.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = float(v)
        else:
            ng.links.new(v, n.inputs[i])
    return n.outputs[0]


def gn_combine(ng, x=None, y=None, z=None):
    n = ng.nodes.new("ShaderNodeCombineXYZ")
    for i, v in enumerate((x, y, z)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = float(v)
        else:
            ng.links.new(v, n.inputs[i])
    return n.outputs[0]


def gn_sep(ng, vector):
    n = ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(vector, n.inputs["Vector"])
    return n.outputs["X"], n.outputs["Y"], n.outputs["Z"]


def gn_named(ng, name, dtype="FLOAT"):
    n = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n.data_type = dtype
    n.inputs["Name"].default_value = name
    n.label = "attr:" + name
    return n.outputs[0]


def gn_scene_frame(ng):
    n = ng.nodes.new("GeometryNodeInputSceneTime")
    n.label = "Scene time frame"
    return n.outputs["Frame"]


def make_point_mesh(name, attrs):
    n = len(next(iter(attrs.values())))
    mesh = bpy.data.meshes.new(name + "_points_mesh")
    mesh.from_pydata([(0.0, 0.0, 0.0)] * n, [], [])
    mesh.update()
    for key, values in attrs.items():
        if key in ("instance_index", "ring_index"):
            a = mesh.attributes.new(key, "INT", "POINT")
            a.data.foreach_set("value", [int(v) for v in values])
        else:
            a = mesh.attributes.new(key, "FLOAT", "POINT")
            a.data.foreach_set("value", [float(v) for v in values])
    mesh.update()
    return mesh


def attach_gn(obj, ng):
    mod = obj.modifiers.new(name=ng.name + "_MOD", type="NODES")
    mod.node_group = ng
    return mod


# Sustained "wrap period" helper in nodes: t = (frame - 1 + period - phase) mod period
def gn_wrap_time(ng, frame, period, phase):
    base = gn_math(ng, "ADD", gn_math(ng, "SUBTRACT", frame, 1.0), gn_math(ng, "SUBTRACT", period, phase))
    return gn_math(ng, "MODULO", base, period)


# -----------------------------------------------------------------------------
# Hidden source meshes for Geometry Nodes instancing
# -----------------------------------------------------------------------------
RAIN_PROFILES = [
    # A – slender falling comet: small rounded lead at lower end, long thin tail, curved.
    ([(-0.50, 0.0), (-0.48, 0.06), (-0.44, 0.13), (-0.38, 0.20), (-0.30, 0.26),
      (-0.20, 0.29), (-0.10, 0.27), (0.02, 0.22), (0.15, 0.16), (0.30, 0.10),
      (0.43, 0.05), (0.50, 0.0)], 0.24),
    # B – fuller leading drop with a tapered, bending tail (never a straight line).
    ([(-0.50, 0.0), (-0.47, 0.08), (-0.42, 0.19), (-0.34, 0.30), (-0.26, 0.37),
      (-0.18, 0.40), (-0.08, 0.32), (0.04, 0.24), (0.18, 0.17), (0.32, 0.10),
      (0.44, 0.04), (0.50, 0.0)], -0.30),
    # C – fine needle-like streak with a tiny droplet head and long taper.
    ([(-0.50, 0.0), (-0.46, 0.12), (-0.40, 0.18), (-0.30, 0.21), (-0.16, 0.19),
      (-0.02, 0.15), (0.12, 0.11), (0.28, 0.07), (0.42, 0.03), (0.50, 0.0)], 0.28),
]

BEAD_PROFILES = [
    ([(-0.50, 0.0), (-0.42, 0.10), (-0.28, 0.21), (-0.12, 0.32), (0.00, 0.44),
      (0.11, 0.52), (0.21, 0.56), (0.30, 0.54), (0.38, 0.42), (0.45, 0.23), (0.50, 0.0)], 0.0),
    ([(-0.50, 0.0), (-0.46, 0.14), (-0.34, 0.32), (-0.20, 0.47), (-0.06, 0.55),
      (0.08, 0.55), (0.22, 0.47), (0.35, 0.30), (0.44, 0.12), (0.50, 0.0)], 0.0),
    ([(-0.50, 0.0), (-0.36, 0.11), (-0.20, 0.20), (-0.04, 0.29), (0.10, 0.39),
      (0.22, 0.50), (0.31, 0.55), (0.40, 0.48), (0.47, 0.22), (0.50, 0.0)], 0.0),
]

# concentric ripple sets (unit outer radius; scaled per landing point)
RING_SETS = [
    [(0.52, 0.010), (0.72, 0.0075), (0.94, 0.0055)],
    [(0.58, 0.0115), (0.88, 0.0075)],
    [(0.38, 0.0065), (0.60, 0.006), (0.80, 0.0075), (0.97, 0.0055)],
]


def build_source_collections(cols):
    parent = cols["sources"]
    src_rain = bpy.data.collections.new("SRC_RainStreakVariants")
    parent.children.link(src_rain)
    src_beads = bpy.data.collections.new("SRC_ReverseBeadVariants")
    parent.children.link(src_beads)
    src_rings = bpy.data.collections.new("SRC_RippleRingSets")
    parent.children.link(src_rings)

    for i, (prof, bend) in enumerate(RAIN_PROFILES):
        me = lathe_mesh(prof, segments=16, bend=bend)
        me.name = f"SRC_Streak_{chr(65 + i)}_mesh"
        obj = bpy.data.objects.new(f"SRC_Streak_{chr(65 + i)}", me)
        src_rain.objects.link(obj)
        obj.hide_render = True
        obj.hide_viewport = True

    for i, (prof, bend) in enumerate(BEAD_PROFILES):
        me = lathe_mesh(prof, segments=18, bend=bend)
        me.name = f"SRC_Bead_{chr(65 + i)}_mesh"
        obj = bpy.data.objects.new(f"SRC_Bead_{chr(65 + i)}", me)
        src_beads.objects.link(obj)
        obj.hide_render = True
        obj.hide_viewport = True

    for i, ring_list in enumerate(RING_SETS):
        me = tori_mesh([(0.0, 0.0, 0.0, R, r) for R, r in ring_list], 64, 10)
        me.name = f"SRC_Rings_{chr(65 + i)}_mesh"
        obj = bpy.data.objects.new(f"SRC_Rings_{chr(65 + i)}", me)
        src_rings.objects.link(obj)
        obj.hide_render = True
        obj.hide_viewport = True

    return src_rain, src_beads, src_rings


# -----------------------------------------------------------------------------
# Data generators (fixed-seed, deterministic)
# -----------------------------------------------------------------------------
WARM_LANDING_POINTS = [
    (-1.72, 0.35), (-1.35, 0.55), (-0.65, 0.85), (-1.55, 1.10),
    (-0.90, 1.30), (-0.35, 1.45), (-1.30, 1.80), (-0.70, 1.90),
    (-1.75, 1.70), (-0.25, 0.95), (-1.05, 2.05), (-1.55, 0.25),
]
REVERSE_SCHEDULE = [
    # (period, phase, duration_frames, lift_height, ballistic_b, bead_size, stretch, ripple_rmax)
    (192, 8, 30, 0.55, 1.70, 0.044, 1.80, 0.42),
    (192, 22, 22, 0.82, 2.00, 0.070, 1.60, 0.34),
    (96, 40, 28, 1.20, 1.45, 0.092, 2.10, 0.55),
    (192, 52, 34, 0.68, 1.90, 0.052, 1.90, 0.40),
    (96, 66, 30, 1.05, 1.30, 0.034, 1.50, 0.30),
    (192, 80, 24, 0.90, 1.55, 0.105, 2.00, 0.62),
    (192, 180, 36, 0.72, 2.00, 0.062, 1.70, 0.37),
    (96, 88, 31, 1.35, 1.50, 0.048, 1.80, 0.48),
    (192, 136, 27, 0.60, 1.80, 0.080, 1.90, 0.32),
    (192, 172, 30, 1.15, 1.40, 0.066, 1.60, 0.58),
    (96, 12, 33, 0.88, 1.70, 0.088, 2.10, 0.46),
    (192, 177, 28, 1.00, 2.00, 0.038, 1.50, 0.36),
]

NORMAL_RIPPLE_POINTS = [
    (0.45, -1.00), (0.30, -1.30), (0.20, 0.35), (0.75, 0.75),
    (0.35, 1.50), (0.85, 1.75), (0.65, 2.05), (0.10, 1.20),
]
NORMAL_SCHEDULE = [
    # (period, phase, duration_frames, rmax, rmin)
    (64, 60, 10, 0.19, 0.020),
    (64, 22, 11, 0.22, 0.025),
    (96, 34, 10, 0.18, 0.018),
    (48, 18, 8, 0.16, 0.020),
    (96, 88, 12, 0.24, 0.025),
    (64, 44, 9, 0.20, 0.020),
    (96, 72, 10, 0.21, 0.022),
    (48, 12, 8, 0.17, 0.020),
]


def make_rain_record(rng, x, y, z_top, length, width, periods, tilt_lo, tilt_hi):
    period = rng.choice(periods)
    # Never use phase 0: a phase-0 drop wraps from underground back to its top on
    # frame 193 (the seam). Keeping phases in [1, period-1] makes every drop move
    # smoothly across 192->193 just like across any other pair of frames.
    phase = rng.randrange(1, period)
    tilt = rng.uniform(tilt_lo, tilt_hi)
    variant = rng.randrange(3)
    bottom_center = -(0.25 + 0.48 * length)
    vertical = z_top - bottom_center
    cos_t = max(0.85, math.cos(tilt))
    dz_per_frame = -vertical / period
    dx_per_frame = -math.sin(tilt) * vertical / (period * cos_t)
    return {
        "x_top": x, "y_top": y, "z_top": z_top,
        "drift_per_frame": dx_per_frame, "fall_per_frame": dz_per_frame,
        "period": period, "phase": phase, "tilt": tilt,
        "width": width, "length": length, "instance_index": variant,
        "speed_m_s": (vertical / period) * FPS,
    }


def generate_rain():
    rng_near = seeded("rain_near_layer")
    rng_far = seeded("rain_far_layer")

    warm_xy = [
        (-1.90, 0.72), (-1.30, 0.48), (-0.72, 0.62), (-1.62, 1.38),
        (-0.95, 1.28), (-0.42, 1.62), (-1.82, 2.02), (-1.05, 2.18),
        (-0.18, 1.16), (-1.52, 0.92),
    ]
    warm = []
    for x, y in warm_xy:
        z_top = rng_near.uniform(0.95, 4.20)
        length = rng_near.uniform(0.20, 0.60)
        width = rng_near.uniform(0.018, 0.048)
        warm.append(make_rain_record(rng_near, x, y, z_top, length, width,
                                     [16, 24, 32, 48], -0.10, 0.04))

    cool = []
    tries = 0
    while len(cool) < 20 and tries < 5000:
        tries += 1
        x = rng_near.uniform(-2.42, 2.38)
        y = rng_near.uniform(-1.45, 1.80)
        # keep the lamp cone reserved for gilded streaks
        if ((x + 1.25) / 1.12) ** 2 + ((y - 1.10) / 1.25) ** 2 < 1.0:
            continue
        z_top = rng_near.uniform(0.80, 4.35)
        length = rng_near.uniform(0.18, 0.58)
        width = rng_near.uniform(0.014, 0.038 if y < -0.4 else 0.050)
        cool.append(make_rain_record(rng_near, x, y, z_top, length, width,
                                    [16, 24, 32, 48], -0.11, 0.03))

    far = []
    for _ in range(96):
        x = rng_far.uniform(-2.15, 2.15)
        y = rng_far.uniform(3.20, 10.15)
        z_top = rng_far.uniform(0.85, 4.60)
        length = rng_far.uniform(0.10, 0.28)
        width = rng_far.uniform(0.013, 0.032)
        far.append(make_rain_record(rng_far, x, y, z_top, length, width,
                                    [48, 64, 96], -0.06, 0.012))
    return warm, cool, far


def generate_reverse():
    rng = seeded("reverse_beads_and_rings")
    events = []
    for i, (period, phase, dur, lift, ballistic, size, stretch, rmax) in enumerate(REVERSE_SCHEDULE):
        x0, y0 = WARM_LANDING_POINTS[i]
        duty = dur / period
        pullx = (LAMP_X - x0) * rng.uniform(0.0, 0.16) + rng.uniform(-0.05, 0.05)
        pully = (LAMP_Y - y0) * rng.uniform(0.0, 0.10) + rng.uniform(-0.04, 0.04)
        launches = [phase + 1 + k * period for k in range(0, LOOP_FRAMES // period + 1)
                    if phase + 1 + k * period <= LOOP_FRAMES]
        events.append({
            "id": i, "x0": x0, "y0": y0,
            "z0": WATER_Z + 0.008, "ring_z": WATER_Z + 0.016,
            "period": period, "phase": phase, "duration_frames": dur,
            "duty": duty, "lift": lift, "ballistic": ballistic,
            "drift_x": pullx, "drift_y": pully,
            "arc": rng.uniform(-0.035, 0.035), "lean": rng.uniform(-0.11, 0.11),
            "size": size, "stretch": stretch, "rmax": rmax,
            "instance_index": rng.randrange(3), "ring_index": rng.randrange(3),
            "launch_frames_1based": launches,
            "duration_seconds": dur / FPS,
            "speed_m_s_avg": (lift / (dur / FPS)),
        })
    return events


def generate_normal_ripples():
    rng = seeded("normal_impact_ripples")
    out = []
    for i, (x0, y0) in enumerate(NORMAL_RIPPLE_POINTS):
        period, phase, dur, rmax, rmin = NORMAL_SCHEDULE[i]
        launches = [phase + 1 + k * period for k in range(0, LOOP_FRAMES // period + 1)
                    if phase + 1 + k * period <= LOOP_FRAMES]
        out.append({
            "id": i, "x0": x0, "y0": y0, "ring_z": WATER_Z + 0.014,
            "period": period, "phase": phase, "duration_frames": dur,
            "duty": dur / period, "rmax": rmax, "rmin": rmin,
            "ring_index": rng.randrange(3),
            "launch_frames_1based": launches,
        })
    return out


# -----------------------------------------------------------------------------
# Geometry Nodes builders for each animated object
# -----------------------------------------------------------------------------
def build_rain_object(name, drops, src_col, mat, col):
    attrs = {
        "x_top": [d["x_top"] for d in drops],
        "y_top": [d["y_top"] for d in drops],
        "z_top": [d["z_top"] for d in drops],
        "drift_per_frame": [d["drift_per_frame"] for d in drops],
        "fall_per_frame": [d["fall_per_frame"] for d in drops],
        "period": [d["period"] for d in drops],
        "phase": [d["phase"] for d in drops],
        "tilt": [d["tilt"] for d in drops],
        "width": [d["width"] for d in drops],
        "length": [d["length"] for d in drops],
        "instance_index": [d["instance_index"] for d in drops],
    }
    mesh = make_point_mesh(name, attrs)
    mesh.name = name + "_attributes_mesh"
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(mat)

    ng, gin, gout = new_gn("GN_" + name)
    attach_gn(obj, ng)

    frame = gn_scene_frame(ng)
    period = gn_named(ng, "period")
    phase = gn_named(ng, "phase")
    t = gn_wrap_time(ng, frame, period, phase)

    x = gn_math(ng, "ADD", gn_named(ng, "x_top"), gn_math(ng, "MULTIPLY", gn_named(ng, "drift_per_frame"), t))
    z = gn_math(ng, "ADD", gn_named(ng, "z_top"), gn_math(ng, "MULTIPLY", gn_named(ng, "fall_per_frame"), t))
    y = gn_named(ng, "y_top")
    position = gn_combine(ng, x, y, z)

    pts = ng.nodes.new("GeometryNodeMeshToPoints")
    pts.inputs["Radius"].default_value = 0.02
    ng.links.new(gin.outputs["Geometry"], pts.inputs["Mesh"])
    sp = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(pts.outputs["Points"], sp.inputs["Geometry"])
    ng.links.new(position, sp.inputs["Position"])

    rot = ng.nodes.new("FunctionNodeAxisAngleToRotation")
    ng.links.new(gn_combine(ng, 0.0, 1.0, 0.0), rot.inputs["Axis"])
    ng.links.new(gn_named(ng, "tilt"), rot.inputs["Angle"])

    w = gn_named(ng, "width")
    scale = gn_combine(ng, w, w, gn_named(ng, "length"))

    ci = ng.nodes.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = src_col
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True

    inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(sp.outputs["Geometry"], inst.inputs["Points"])
    ng.links.new(ci.outputs["Instances"], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True
    ng.links.new(gn_named(ng, "instance_index", "INT"), inst.inputs["Instance Index"])
    ng.links.new(rot.outputs["Rotation"], inst.inputs["Rotation"])
    ng.links.new(scale, inst.inputs["Scale"])

    real = ng.nodes.new("GeometryNodeRealizeInstances")
    ng.links.new(inst.outputs["Instances"], real.inputs["Geometry"])
    setm = ng.nodes.new("GeometryNodeSetMaterial")
    setm.inputs["Material"].default_value = mat
    ng.links.new(real.outputs["Geometry"], setm.inputs["Geometry"])
    ng.links.new(setm.outputs["Geometry"], gout.inputs["Geometry"])

    obj["loop_period_frames"] = LOOP_FRAMES
    obj["pattern"] = "normal falling rain (universal wrap phase)"
    obj["count"] = len(drops)
    return obj


def _bead_progress_nodes(ng, frame, period, phase, duty):
    """Shared p/q/active/rise logic for reverse events."""
    t = gn_wrap_time(ng, frame, period, phase)
    q = gn_math(ng, "DIVIDE", t, period)
    p_raw = gn_math(ng, "DIVIDE", q, duty)
    p = gn_math(ng, "MINIMUM", p_raw, 1.0)
    cmp = ng.nodes.new("FunctionNodeCompare")
    cmp.data_type = "FLOAT"
    cmp.operation = "LESS_THAN"
    ng.links.new(q, cmp.inputs["A"])
    ng.links.new(duty, cmp.inputs["B"])
    active = cmp.outputs["Result"]
    return q, p, t, active


def build_reverse_beads(name, events, src_beads, mat, col):
    attrs = {
        "x0": [e["x0"] for e in events],
        "y0": [e["y0"] for e in events],
        "z0": [e["z0"] for e in events],
        "period": [e["period"] for e in events],
        "phase": [e["phase"] for e in events],
        "duty": [e["duty"] for e in events],
        "lift": [e["lift"] for e in events],
        "ballistic": [e["ballistic"] for e in events],
        "drift_x": [e["drift_x"] for e in events],
        "drift_y": [e["drift_y"] for e in events],
        "arc": [e["arc"] for e in events],
        "lean": [e["lean"] for e in events],
        "size": [e["size"] for e in events],
        "stretch": [e["stretch"] for e in events],
        "instance_index": [e["instance_index"] for e in events],
    }
    mesh = make_point_mesh(name, attrs)
    mesh.name = name + "_attributes_mesh"
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(mat)
    ng, gin, gout = new_gn("GN_" + name)
    attach_gn(obj, ng)

    frame = gn_scene_frame(ng)
    period = gn_named(ng, "period")
    phase = gn_named(ng, "phase")
    duty = gn_named(ng, "duty")
    q, p, _, active = _bead_progress_nodes(ng, frame, period, phase, duty)

    # reverse-of-gravity rise: e = p * (1 + (b - 1) * (1 - p))
    b = gn_named(ng, "ballistic")
    part = gn_math(ng, "MULTIPLY", gn_math(ng, "SUBTRACT", b, 1.0), gn_math(ng, "SUBTRACT", 1.0, p))
    ease = gn_math(ng, "MULTIPLY", p, gn_math(ng, "ADD", 1.0, part))

    # sin(pi*p) envelope: emerges from the surface, peaks at mid-rise, dissolves at apex
    sinp = gn_math(ng, "SINE", gn_math(ng, "MULTIPLY", math.pi, p))
    env = gn_math(ng, "POWER", sinp, 0.9)

    px = gn_math(ng, "ADD", gn_math(ng, "ADD", gn_named(ng, "x0"),
               gn_math(ng, "MULTIPLY", gn_named(ng, "drift_x"), p)),
               gn_math(ng, "MULTIPLY", gn_named(ng, "arc"), sinp))
    py = gn_math(ng, "ADD", gn_named(ng, "y0"), gn_math(ng, "MULTIPLY", gn_named(ng, "drift_y"), p))
    pz = gn_math(ng, "ADD", gn_named(ng, "z0"), gn_math(ng, "MULTIPLY", gn_named(ng, "lift"), ease))
    pos = gn_combine(ng, px, py, pz)

    pts = ng.nodes.new("GeometryNodeMeshToPoints")
    pts.inputs["Radius"].default_value = 0.02
    ng.links.new(gin.outputs["Geometry"], pts.inputs["Mesh"])
    sp = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(pts.outputs["Points"], sp.inputs["Geometry"])
    ng.links.new(pos, sp.inputs["Position"])

    rot = ng.nodes.new("FunctionNodeAxisAngleToRotation")
    ng.links.new(gn_combine(ng, 0.0, 1.0, 0.0), rot.inputs["Axis"])
    ng.links.new(gn_named(ng, "lean"), rot.inputs["Angle"])

    s_xy = gn_math(ng, "MULTIPLY", gn_named(ng, "size"), env)
    s_z = gn_math(ng, "MULTIPLY", s_xy, gn_named(ng, "stretch"))
    scale = gn_combine(ng, s_xy, s_xy, s_z)

    ci = ng.nodes.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = src_beads
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True

    inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(sp.outputs["Geometry"], inst.inputs["Points"])
    ng.links.new(active, inst.inputs["Selection"])
    ng.links.new(ci.outputs["Instances"], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True
    ng.links.new(gn_named(ng, "instance_index", "INT"), inst.inputs["Instance Index"])
    ng.links.new(rot.outputs["Rotation"], inst.inputs["Rotation"])
    ng.links.new(scale, inst.inputs["Scale"])

    real = ng.nodes.new("GeometryNodeRealizeInstances")
    ng.links.new(inst.outputs["Instances"], real.inputs["Geometry"])
    setm = ng.nodes.new("GeometryNodeSetMaterial")
    setm.inputs["Material"].default_value = mat
    ng.links.new(real.outputs["Geometry"], setm.inputs["Geometry"])
    ng.links.new(setm.outputs["Geometry"], gout.inputs["Geometry"])

    obj["loop_period_frames"] = LOOP_FRAMES
    obj["pattern"] = "upward reverse beads; r<=duty; rise from own landing point"
    obj["event_count"] = len(events)
    return obj


def build_reverse_ripples(name, events, src_rings, mat, col):
    attrs = {
        "x0": [e["x0"] for e in events],
        "y0": [e["y0"] for e in events],
        "ring_z": [e["ring_z"] for e in events],
        "period": [e["period"] for e in events],
        "phase": [e["phase"] for e in events],
        "duty": [e["duty"] for e in events],
        "rmax": [e["rmax"] for e in events],
        "ring_index": [e["ring_index"] for e in events],
    }
    mesh = make_point_mesh(name, attrs)
    mesh.name = name + "_attributes_mesh"
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(mat)
    ng, gin, gout = new_gn("GN_" + name)
    attach_gn(obj, ng)

    frame = gn_scene_frame(ng)
    period = gn_named(ng, "period")
    phase = gn_named(ng, "phase")
    duty = gn_named(ng, "duty")
    q, p, _, active = _bead_progress_nodes(ng, frame, period, phase, duty)

    # INWARD CONTRACTION: radius shrinks from rmax to zero over p in [0,1)
    contract = gn_math(ng, "POWER", gn_math(ng, "SUBTRACT", 1.0, p), 1.15)
    s = gn_math(ng, "MULTIPLY", gn_named(ng, "rmax"), contract)
    pos = gn_combine(ng, gn_named(ng, "x0"), gn_named(ng, "y0"), gn_named(ng, "ring_z"))
    scale = gn_combine(ng, s, s, s)

    pts = ng.nodes.new("GeometryNodeMeshToPoints")
    pts.inputs["Radius"].default_value = 0.02
    ng.links.new(gin.outputs["Geometry"], pts.inputs["Mesh"])
    sp = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(pts.outputs["Points"], sp.inputs["Geometry"])
    ng.links.new(pos, sp.inputs["Position"])

    ci = ng.nodes.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = src_rings
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True

    inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(sp.outputs["Geometry"], inst.inputs["Points"])
    ng.links.new(active, inst.inputs["Selection"])
    ng.links.new(ci.outputs["Instances"], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True
    ng.links.new(gn_named(ng, "ring_index", "INT"), inst.inputs["Instance Index"])
    ng.links.new(scale, inst.inputs["Scale"])

    real = ng.nodes.new("GeometryNodeRealizeInstances")
    ng.links.new(inst.outputs["Instances"], real.inputs["Geometry"])
    setm = ng.nodes.new("GeometryNodeSetMaterial")
    setm.inputs["Material"].default_value = mat
    ng.links.new(real.outputs["Geometry"], setm.inputs["Geometry"])
    ng.links.new(setm.outputs["Geometry"], gout.inputs["Geometry"])

    obj["loop_period_frames"] = LOOP_FRAMES
    obj["pattern"] = "INWARD-contracting ripple rings unified with reverse event p"
    obj["event_count"] = len(events)
    return obj


def build_normal_ripples(name, events, src_rings, mat, col):
    attrs = {
        "x0": [e["x0"] for e in events],
        "y0": [e["y0"] for e in events],
        "ring_z": [e["ring_z"] for e in events],
        "period": [e["period"] for e in events],
        "phase": [e["phase"] for e in events],
        "duty": [e["duty"] for e in events],
        "rmax": [e["rmax"] for e in events],
        "rmin": [e["rmin"] for e in events],
        "ring_index": [e["ring_index"] for e in events],
    }
    mesh = make_point_mesh(name, attrs)
    mesh.name = name + "_attributes_mesh"
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(mat)
    ng, gin, gout = new_gn("GN_" + name)
    attach_gn(obj, ng)

    frame = gn_scene_frame(ng)
    period = gn_named(ng, "period")
    phase = gn_named(ng, "phase")
    duty = gn_named(ng, "duty")
    q, p, _, active = _bead_progress_nodes(ng, frame, period, phase, duty)

    # OUTWARD expansion + gentle fade: normal raindrop impact ripples, elsewhere on puddle
    sinp = gn_math(ng, "SINE", gn_math(ng, "MULTIPLY", math.pi, p))
    env = gn_math(ng, "POWER", sinp, 0.55)
    grow = gn_math(ng, "POWER", p, 0.75)
    rad = gn_math(ng, "ADD", gn_named(ng, "rmin"),
                  gn_math(ng, "MULTIPLY", gn_math(ng, "SUBTRACT", gn_named(ng, "rmax"), gn_named(ng, "rmin")), grow))
    s = gn_math(ng, "MULTIPLY", env, rad)
    pos = gn_combine(ng, gn_named(ng, "x0"), gn_named(ng, "y0"), gn_named(ng, "ring_z"))
    scale = gn_combine(ng, s, s, s)

    pts = ng.nodes.new("GeometryNodeMeshToPoints")
    pts.inputs["Radius"].default_value = 0.02
    ng.links.new(gin.outputs["Geometry"], pts.inputs["Mesh"])
    sp = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(pts.outputs["Points"], sp.inputs["Geometry"])
    ng.links.new(pos, sp.inputs["Position"])

    ci = ng.nodes.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = src_rings
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True

    inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(sp.outputs["Geometry"], inst.inputs["Points"])
    ng.links.new(active, inst.inputs["Selection"])
    ng.links.new(ci.outputs["Instances"], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True
    ng.links.new(gn_named(ng, "ring_index", "INT"), inst.inputs["Instance Index"])
    ng.links.new(scale, inst.inputs["Scale"])

    real = ng.nodes.new("GeometryNodeRealizeInstances")
    ng.links.new(inst.outputs["Instances"], real.inputs["Geometry"])
    setm = ng.nodes.new("GeometryNodeSetMaterial")
    setm.inputs["Material"].default_value = mat
    ng.links.new(real.outputs["Geometry"], setm.inputs["Geometry"])
    ng.links.new(setm.outputs["Geometry"], gout.inputs["Geometry"])

    obj["loop_period_frames"] = LOOP_FRAMES
    obj["pattern"] = "normal down-rain impact ripples: OUTWARD expansion, cool + subtle"
    obj["event_count"] = len(events)
    return obj


def attach_puddle_shimmer(water_obj):
    """Periodic 2D travelling wave displacement for the puddle; phase wraps at 192 frames."""
    ng, gin, gout = new_gn("GN_PuddleWater_Shimmer")
    attach_gn(water_obj, ng)

    frame = gn_scene_frame(ng)
    t_raw = gn_math(ng, "SUBTRACT", frame, 1.0)
    t_mod = gn_math(ng, "MODULO", t_raw, float(LOOP_FRAMES))
    phase = gn_math(ng, "MULTIPLY", t_mod, math.tau / LOOP_FRAMES)

    pos = ng.nodes.new("GeometryNodeInputPosition").outputs["Position"]
    x, y, _z = gn_sep(ng, pos)

    def wave(a, b, phase_mult, offset, amp):
        angle = gn_math(ng, "ADD", gn_math(ng, "ADD", gn_math(ng, "MULTIPLY", x, a),
                                         gn_math(ng, "MULTIPLY", y, b)), offset)
        angle = gn_math(ng, "ADD", angle, gn_math(ng, "MULTIPLY", phase, phase_mult))
        return gn_math(ng, "MULTIPLY", gn_math(ng, "SINE", angle), amp)

    w1 = wave(2.00, 1.25, 1.0, 0.00, 0.0040)
    w2 = wave(-1.35, 2.80, 2.0, 0.70, 0.0026)
    w3 = wave(3.20, -1.90, 3.0, 1.35, 0.0014)
    zoff = gn_math(ng, "ADD", gn_math(ng, "ADD", w1, w2), w3)
    offset = gn_combine(ng, 0.0, 0.0, zoff)

    sp = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(gin.outputs["Geometry"], sp.inputs["Geometry"])
    ng.links.new(offset, sp.inputs["Offset"])
    ng.links.new(sp.outputs["Geometry"], gout.inputs["Geometry"])

    water_obj["loop_period_frames"] = LOOP_FRAMES
    water_obj["pattern"] = "periodic traveling wave z-displacement; phase = 2*pi*((frame-1) mod 192)/192"
    return ng


def build_animation(cols):
    src_rain, src_beads, src_rings = build_source_collections(cols)

    water_obj = bpy.data.objects["GEO_PuddleWater"]
    attach_puddle_shimmer(water_obj)

    warm, cool, far = generate_rain()
    rain_warm = build_rain_object("GEO_Rain_NearWarm", warm, src_rain, MATS["rain_near_warm"], cols["rain_near"])
    rain_cool = build_rain_object("GEO_Rain_NearCool", cool, src_rain, MATS["rain_near_cool"], cols["rain_near"])
    rain_far = build_rain_object("GEO_Rain_FarCold", far, src_rain, MATS["rain_far"], cols["rain_far"])

    rev_events = generate_reverse()
    normal_events = generate_normal_ripples()
    reverse_on_puddle = all(inside_puddle(e["x0"], e["y0"], margin=0.02) for e in rev_events)
    normal_on_puddle = all(inside_puddle(e["x0"], e["y0"], margin=0.02) for e in normal_events)
    if not reverse_on_puddle:
        bad = [e["id"] for e in rev_events if not inside_puddle(e["x0"], e["y0"], margin=0.02)]
        raise ValueError("Reverse landing point(s) outside puddle: " + str(bad))
    if not normal_on_puddle:
        bad = [e["id"] for e in normal_events if not inside_puddle(e["x0"], e["y0"], margin=0.02)]
        raise ValueError("Normal impact point(s) outside puddle: " + str(bad))
    rev_beads = build_reverse_beads("GEO_ReverseBeads", rev_events, src_beads, MATS["bead"], cols["reverse"])
    rev_rings = build_reverse_ripples("GEO_ReverseRipples", rev_events, src_rings, MATS["ring_warm"], cols["reverse"])
    normal_rings = build_normal_ripples("GEO_NormalImpactRipples", normal_events, src_rings, MATS["ring_cold"], cols["normal_ripples"])

    scene = bpy.context.scene
    scene["animated_objects"] = [
        "GEO_PuddleWater", "GEO_Rain_NearWarm", "GEO_Rain_NearCool", "GEO_Rain_FarCold",
        "GEO_ReverseBeads", "GEO_ReverseRipples", "GEO_NormalImpactRipples",
    ]
    scene["reverse_bead_count"] = len(rev_events)
    scene["normal_ripple_event_count"] = len(normal_events)
    scene["near_rain_count"] = len(warm) + len(cool)
    scene["far_rain_count"] = len(far)

    plan = {
        "seed": SEED, "fps": FPS, "loop_frames": LOOP_FRAMES, "duration_seconds": LOOP_FRAMES / FPS,
        "preview_loops": PREVIEW_LOOPS,
        "phase_rule": "t=(frame-1+period-phase) mod period; all periods divide 192.",
        "warm_landing_points": WARM_LANDING_POINTS,
        "reverse_beads": rev_events,
        "normal_impact_ripples": normal_events,
        "rain": {
            "near": {
                "total": len(warm) + len(cool), "warm_lit": len(warm), "cool": len(cool),
                "periods": sorted(set(d["period"] for d in warm + cool)),
                "speed_m_s_min": round(min(d["speed_m_s"] for d in warm + cool), 3),
                "speed_m_s_max": round(max(d["speed_m_s"] for d in warm + cool), 3),
                "length_m_min": round(min(d["length"] for d in warm + cool), 3),
                "length_m_max": round(max(d["length"] for d in warm + cool), 3),
                "narrow_width_m_min": round(min(d["width"] for d in warm + cool), 4),
                "narrow_width_m_max": round(max(d["width"] for d in warm + cool), 4),
                "tilt_rad_min": round(min(d["tilt"] for d in warm + cool), 4),
                "tilt_rad_max": round(max(d["tilt"] for d in warm + cool), 4),
            },
            "far": {
                "total": len(far),
                "periods": sorted(set(d["period"] for d in far)),
                "speed_m_s_min": round(min(d["speed_m_s"] for d in far), 3),
                "speed_m_s_max": round(max(d["speed_m_s"] for d in far), 3),
                "length_m_min": round(min(d["length"] for d in far), 3),
                "length_m_max": round(max(d["length"] for d in far), 3),
                "width_m_min": round(min(d["width"] for d in far), 4),
                "width_m_max": round(max(d["width"] for d in far), 4),
            },
        },
        "puddle": {
            "center": [PUD_CX, PUD_CY], "rx": PUD_RX, "ry": PUD_RY,
            "water_base_z": WATER_Z, "wave_amplitude_m": round(0.0040 + 0.0026 + 0.0014, 4),
            "shimmer_period_frames": LOOP_FRAMES,
        },
        "animated_objects": scene["animated_objects"],
        "puddle_checks": {
            "all_reverse_landings_on_puddle": reverse_on_puddle,
            "all_normal_impact_points_on_puddle": normal_on_puddle,
            "reverse_landing_margin_m": 0.02,
        },
    }
    return plan, (warm, cool, far, rev_events, normal_events)


# -----------------------------------------------------------------------------
# QA: deterministic evaluated-state fingerprints for frame 1 vs frame 193
# -----------------------------------------------------------------------------
def object_state_fingerprint(obj, dg):
    eo = obj.evaluated_get(dg)
    try:
        me = eo.to_mesh(preserve_all_data_layers=False, depsgraph=dg)
    except TypeError:
        me = eo.to_mesh()
    count = len(me.vertices)
    coords = [f"{v.co.x:.5f},{v.co.y:.5f},{v.co.z:.5f}" for v in me.vertices]
    coords.sort()
    digest = hashlib.sha256("\n".join(coords).encode("utf-8")).hexdigest()
    faces = len(me.polygons)
    try:
        eo.to_mesh_clear()
    except Exception:
        pass
    return {"vertices": count, "faces": faces, "geometry_sha256": digest}


def state_signature(scene, frame):
    old_end = scene.frame_end
    if frame > old_end:
        scene.frame_end = frame
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for name in scene["animated_objects"]:
        obj = bpy.data.objects[name]
        out[name] = object_state_fingerprint(obj, dg)
    cam = bpy.data.objects["CAM_Main"]
    out["_fixed_camera"] = {
        "location": [round(float(v), 6) for v in cam.location],
        "rotation_euler": [round(float(v), 6) for v in cam.rotation_euler],
        "lens_mm": cam.data.lens,
        "fstop": cam.data.dof.aperture_fstop,
    }
    scene.frame_end = old_end
    combined = hashlib.sha256(json.dumps(out, sort_keys=True).encode("utf-8")).hexdigest()
    return {"frame": frame, "phase_index_0based": (frame - 1) % LOOP_FRAMES,
            "objects": out, "combined_sha256": combined}


def compare_frames_1_and_193(scene):
    s1 = state_signature(scene, 1)
    s193 = state_signature(scene, 193)
    per_object_equal = {
        k: s1["objects"][k].get("geometry_sha256") == s193["objects"][k].get("geometry_sha256")
        for k in s1["objects"] if k.startswith("GEO_")
    }
    equal = s1["combined_sha256"] == s193["combined_sha256"]
    return {
        "frame_1": s1, "frame_193": s193,
        "per_object_geometry_equal": per_object_equal,
        "all_animated_geometry_equal": all(per_object_equal.values()) and bool(per_object_equal),
        "camera_identical": s1["objects"]["_fixed_camera"] == s193["objects"]["_fixed_camera"],
        "note": "Frame 193 is a validation probe only. The final film contains frames 1–192; phase wraps ((frame-1) mod 192).",
    }


# -----------------------------------------------------------------------------
# Scene bookkeeping, markers, README
# -----------------------------------------------------------------------------
def add_timeline_bookkeeping(scene):
    for m in list(scene.timeline_markers):
        scene.timeline_markers.remove(m)
    scene.timeline_markers.new("LOOP_START_F001", frame=1)
    scene.timeline_markers.new("LAST_UNIQUE_F192", frame=192)
    txt = bpy.data.texts.get("README_LOOP") or bpy.data.texts.new("README_LOOP")
    txt.clear()
    txt.write(
        "倒着下的雨 / Rain Falling Backwards\n"
        "8 s · 24 fps · 16:9 · seamless loop over frames 1..192.\n\n"
        "SEAM RULE\n"
        "  All procedural motion reads Scene Time 'Frame' and wraps through\n"
        "  t = (frame - 1 + period - phase) mod period, where every period divides 192.\n"
        "  Hence frame 193 has t identical to frame 1. Render frames 1..192 only;\n"
        "  frame 193 is a QA probe.\n\n"
        "LAYERS\n"
        "  GEO_Rain_NearWarm / GEO_Rain_NearCool: 30 random, tilted, curved, variant-size\n"
        "      falling streaks close to camera; 10 inside the lamp cone are gold-lit.\n"
        "  GEO_Rain_FarCold: 96 fine, short, slower cold streaks deep in the alley.\n"
        "  GEO_ReverseBeads: 12 periodic upward flights only at warm landing points.\n"
        "  GEO_ReverseRipples: warm concentric rings, radius -> 0 (INWARD) with lift p.\n"
        "  GEO_NormalImpactRipples: small cool rings that EXPAND outward from ordinary rain\n"
        "      impacts on the puddle away from the lamp pool.\n"
        "  GEO_PuddleWater: Geometry Nodes travelling z-waves, period 192 frames.\n\n"
        "CAMERA / LIGHT\n"
        "  Fixed CAM_Main: 24 mm, f/3.0, low (z=0.34 m), focused on the lamp pool.\n"
        "  LGT_Lamp_Key + LGT_Lamp_PoolSpot + LGT_Lamp_Fill (amber).\n"
        "  LGT_Dawn_Back + LGT_Dawn_Top + LGT_Dawn_NearFill (cold grey-blue).\n"
        "  GEO_FarDawnVeil: cold-grey dawn gradient + soft cloud streaks through the arch.\n\n"
        "REPRODUCE\n"
        "  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup\n"
        "      --python rain_loop.py -- --mode preview   # 960x540, 384 frames = 2 full loops\n"
        "      --python rain_loop.py -- --mode final-frames  # 1920x1080 PNG frames 1..192\n"
        "      --python rain_loop.py -- --mode verify    # state hash + frame 1/193 probe stills\n"
        "  Fixed seed: 20260117\n"
    )


def save_project(scene):
    setup_render(scene, 1920, 1080, samples=32, engine="eevee")
    scene.frame_start = 1
    scene.frame_end = LOOP_FRAMES
    scene.frame_set(1)
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = os.path.join(ROOT, "frames", "final_1920x1080", "rain_%04d.png")
    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "rain_loop.blend"), compress=True)
        print("Saved project:", os.path.join(ROOT, "rain_loop.blend"))
    except Exception as ex:
        print("WARN save_as_mainfile failed:", ex)


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def build_everything(save=True):
    cols = build_scene()
    plan, arrays = build_animation(cols)
    scene = bpy.context.scene
    add_timeline_bookkeeping(scene)
    seam = compare_frames_1_and_193(scene)
    scene.frame_set(1)
    plan["seam_state_check"] = {
        "frame_1_combined_sha256": seam["frame_1"]["combined_sha256"],
        "frame_193_combined_sha256": seam["frame_193"]["combined_sha256"],
        "all_animated_geometry_equal": seam["all_animated_geometry_equal"],
        "per_object_geometry_equal": seam["per_object_geometry_equal"],
        "camera_identical": seam["camera_identical"],
    }
    print("ANIMATED OBJECTS:")
    for k, v in seam["frame_1"]["objects"].items():
        print(f"  {k}: verts={v.get('vertices')} faces={v.get('faces')} sha={v.get('geometry_sha256','')[:12]}")
    print("SEAM frame1==frame193:", seam["all_animated_geometry_equal"], "camera identical:", seam["camera_identical"])
    print("SEAM combined sha256:", seam["frame_1"]["combined_sha256"])
    if not seam["all_animated_geometry_equal"]:
        print("SEAM MISMATCH:", seam["per_object_geometry_equal"])
    if save:
        os.makedirs(os.path.join(ROOT, "qa"), exist_ok=True)
        write_json(os.path.join(ROOT, "animation_manifest.json"), plan)
        write_json(os.path.join(ROOT, "qa", "seam_state_check.json"), seam)
        save_project(scene)
    return cols, plan, arrays, seam


# -----------------------------------------------------------------------------
# Video helpers
# -----------------------------------------------------------------------------
def find_ffmpeg_binary():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    candidates = glob.glob(os.path.expanduser(
        "~/Library/Python/*/lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg-*"))
    candidates += glob.glob("/Applications/*/Contents/Resources/*/bin/ffmpeg*")
    if candidates:
        return sorted(candidates)[0]
    return None


def encode_png_sequence(frames_dir, prefix, out_path, start=1, count=192, fps=24, crf=17):
    ff = find_ffmpeg_binary()
    if not ff:
        print("WARN no ffmpeg binary found; PNG series remains the deliverable. Blender VSE fallback can be used separately.")
        return False
    pattern = os.path.join(frames_dir, prefix + "_%04d.png")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cmd = [ff, "-hide_banner", "-loglevel", "error", "-y",
           "-framerate", str(fps), "-start_number", str(start), "-i", pattern,
           "-frames:v", str(count),
           "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
           "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart", out_path]
    print("Encoding:", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("ffmpeg error:", res.stderr[-2000:])
        return False
    print("Encoded:", out_path, "bytes:", os.path.getsize(out_path))
    return True


def render_still(scene, frame, path, width, height, samples, engine):
    setup_render(scene, width, height, samples=samples, engine=engine)
    scene.frame_set(frame)
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t


def run_stills(scene, frames, width, height, samples, engine, prefix="still"):
    outdir = os.path.join(ROOT, "qa")
    os.makedirs(outdir, exist_ok=True)
    for f in frames:
        path = os.path.join(outdir, f"{prefix}_f{f:04d}.png")
        sec = render_still(scene, f, path, width, height, samples, engine)
        print(f"STILL {prefix} frame {f}: {path} ({sec:.2f}s)")


def run_preview(scene, width, height, samples, engine, loops, out_name=None):
    os.makedirs(os.path.join(ROOT, "preview"), exist_ok=True)
    total_frames = LOOP_FRAMES * loops
    setup_render(scene, width, height, samples=samples, engine=engine)
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.frame_set(1)
    r = scene.render
    r.image_settings.media_type = "VIDEO"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "HIGH"
    r.ffmpeg.ffmpeg_preset = "GOOD"
    r.ffmpeg.gopsize = FPS // 2
    r.ffmpeg.audio_codec = "NONE"
    r.use_file_extension = True
    if out_name is None:
        out_name = f"rain_loop_preview_{loops}loops_{width}x{height}_{FPS}fps.mp4"
    out_path = os.path.join(ROOT, "preview", out_name)
    r.filepath = out_path
    print(f"PREVIEW: rendering frames 1..{total_frames} ({total_frames / FPS:.2f}s = {loops} full loops), {width}x{height}, {engine}, {samples} spp")
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    elapsed = time.time() - t0
    print(f"PREVIEW DONE in {elapsed:.1f}s ({elapsed / total_frames:.2f}s/frame) -> {out_path}")
    print("Preview file exists:", os.path.exists(out_path), "bytes:", os.path.getsize(out_path) if os.path.exists(out_path) else 0)
    # Meta sidecar: makes the seam intent explicit
    sidecar = {
        "file": out_path, "width": width, "height": height, "fps": FPS,
        "frames": total_frames, "duration_seconds": total_frames / FPS,
        "loops": loops, "loop_length_frames": LOOP_FRAMES, "loop_length_seconds": LOOP_FRAMES / FPS,
        "frame_mapping": "frames 1..192 = loop A; frames 193..384 = loop B (phase ((frame-1) mod 192)); no held/duplicated seam frame",
        "seam_boundaries_in_preview": [192, 193, 384],
        "engine": engine, "samples": samples, "seed": SEED,
    }
    write_json(os.path.join(ROOT, "preview", "preview_meta.json"), sidecar)
    return out_path


def run_final_frames(scene, width, height, samples, engine, crf=17, with_video=True):
    total = LOOP_FRAMES
    frames_dir = os.path.join(ROOT, "frames", f"final_{width}x{height}")
    os.makedirs(frames_dir, exist_ok=True)
    setup_render(scene, width, height, samples=samples, engine=engine)
    scene.frame_start = 1
    scene.frame_end = LOOP_FRAMES
    r = scene.render
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    t0 = time.time()
    for f in range(1, LOOP_FRAMES + 1):
        scene.frame_set(f)
        r.filepath = os.path.join(frames_dir, f"rain_{f:04d}.png")
        ts = time.time()
        bpy.ops.render.render(write_still=True)
        if f == 1 or f % 12 == 0 or f == LOOP_FRAMES:
            print(f"FINAL {f}/{LOOP_FRAMES} ({time.time()-ts:.2f}s/frame, elapsed {time.time()-t0:.1f}s)")
    print(f"FINAL FRAMES DONE: {LOOP_FRAMES} PNGs in {frames_dir}, {time.time()-t0:.1f}s")
    print("Frame count check:", len([n for n in os.listdir(frames_dir) if n.startswith("rain_") and n.endswith(".png")]))
    if with_video:
        out_dir = os.path.join(ROOT, "final")
        os.makedirs(out_dir, exist_ok=True)
        out_mp4 = os.path.join(out_dir, f"rain_loop_8s_{width}x{height}_{FPS}fps.mp4")
        encode_png_sequence(frames_dir, "rain", out_mp4, start=1, count=LOOP_FRAMES, fps=FPS, crf=crf)
        write_json(os.path.join(out_dir, "final_meta.json"), {
            "frames_dir": frames_dir, "frame_count": LOOP_FRAMES,
            "frame_range": "1..192", "fps": FPS, "duration_seconds": LOOP_FRAMES / FPS,
            "resolution": [width, height], "engine": engine, "samples": samples,
            "video": out_mp4 if os.path.exists(out_mp4) else None,
            "excluded_from_film": [193],
            "phase_rule": "((frame-1) mod 192); frame 193 equals frame 1",
        })
    return frames_dir


def run_verify(scene, width=960, height=540, samples=32, engine="eevee", render_probe=True):
    seam = compare_frames_1_and_193(scene)
    os.makedirs(os.path.join(ROOT, "qa"), exist_ok=True)
    write_json(os.path.join(ROOT, "qa", "seam_state_check.json"), seam)
    print(f"VERIFY animated geometry equal (frame 1 vs 193): {seam['all_animated_geometry_equal']}")
    print(f"VERIFY camera identical: {seam['camera_identical']}")
    print("VERIFY combined sha256 frame 1 :", seam["frame_1"]["combined_sha256"])
    print("VERIFY combined sha256 frame 193:", seam["frame_193"]["combined_sha256"])
    for k in seam["per_object_geometry_equal"]:
        v = seam["frame_1"]["objects"][k]
        print(f"  {k}: f1 sha={v.get('geometry_sha256','')[:12]} f193 sha={seam['frame_193']['objects'][k].get('geometry_sha256','')[:12]} equal={seam['per_object_geometry_equal'][k]} verts={v.get('vertices')}")
    if render_probe:
        # Render both with identical settings for a byte/image diff check (external Pillow/numpy).
        run_stills(scene, [1, 193], width, height, samples, engine, prefix="seam_probe")
    scene.frame_set(1)
    return seam


def parse_cli():
    tokens = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="倒着下的雨 / Rain Falling Backwards – 8s seamless Blender loop")
    p.add_argument("--mode", default="build",
                   choices=["build", "still", "preview", "final-frames", "verify", "encode-final"])
    p.add_argument("--engine", default="eevee", choices=["eevee", "cycles"])
    p.add_argument("--frames", default="1,33,65", help="comma-separated frames for --mode still")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--height", type=int, default=540)
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--loops", type=int, default=PREVIEW_LOOPS)
    p.add_argument("--crf", type=int, default=17, help="x264 CRF for final frame-sequence encode")
    p.add_argument("--no-video", action="store_true", help="skip ffmpeg encode after final-frames")
    p.add_argument("--no-probe-render", action="store_true", help="verify state hashes only, no probe PNGs")
    return p.parse_args(tokens)


def main():
    args = parse_cli()
    mode = args.mode
    cols, plan, arrays, seam = build_everything(save=True)
    scene = bpy.context.scene

    if mode == "build":
        print("BUILD COMPLETE. Frame 193 state equals frame 1:", seam["all_animated_geometry_equal"])
        return

    if mode == "still":
        frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
        samples = args.samples if args.samples is not None else 24
        run_stills(scene, frames, args.width, args.height, samples, args.engine, prefix="still")
        return

    if mode == "preview":
        samples = args.samples if args.samples is not None else 24
        run_preview(scene, args.width, args.height, samples, args.engine, args.loops)
        return

    if mode == "final-frames":
        samples = args.samples if args.samples is not None else 48
        run_final_frames(scene, args.width, args.height, samples, args.engine, crf=args.crf, with_video=not args.no_video)
        return

    if mode == "verify":
        samples = args.samples if args.samples is not None else 32
        run_verify(scene, width=args.width, height=args.height, samples=samples, engine=args.engine,
                   render_probe=not args.no_probe_render)
        return

    if mode == "encode-final":
        frames_dir = os.path.join(ROOT, "frames", f"final_{args.width}x{args.height}")
        out_mp4 = os.path.join(ROOT, "final", f"rain_loop_8s_{args.width}x{args.height}_{FPS}fps.mp4")
        encode_png_sequence(frames_dir, "rain", out_mp4, start=1, count=LOOP_FRAMES, fps=FPS, crf=args.crf)
        return


if __name__ == "__main__":
    main()
