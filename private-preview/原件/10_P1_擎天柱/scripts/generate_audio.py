#!/usr/bin/env python3
"""EMBER SIGNAL — original 48.000 s stereo sound design + score for 《擎天柱·余烬信号》.

All audio is synthesized here from scratch with Python stdlib + NumPy only:
  * additive sine partials, swept sine thuds, band-shaped Gaussian noise,
  * FM/phase-integrated servo sweeps, stick-slip creak grains, damped inharmonic metal modes,
  * FFT-shaped (self-written) band-pass/low-pass filters, FFT convolution reverb with
    synthetic stereo impulse responses, constant-power stereo panning and detuned L/R copies.
No external audio, samples, recordings, commercial libraries, film music or downloaded assets are used.

Timing is driven solely by scripts/ember_spec.py (read-only import): EVENTS, PHASES, SHOTS,
TITLE_IN_START / TITLE_IN_END / TITLE_OUT_START / TITLE_OUT_END / TAIL_DARK_START / TAIL_DARK_END.

ORIGINAL SCORE (authored inside this script, 84 BPM = 0.7142857 s per beat, D Aeolian / F relative-major):
  - 0.00-4.80   Dm(add9) soft pad + warm D/A drone (wet terminal overture)
  - 4.80-9.35   Bbmaj7(add9) detail-beat bed
  - 9.35-25.00  Gm(add9) -> Dm(add9) -> Bbmaj7(add9) -> Dm(add9) crescendo: swelling arpeggio,
                low 44 Hz pulses, soft low drums (from 12.0 s), ember pulse at 25.10 s
  - 25.00-31.00 F(add9) -> C(add9) open romantic chord bloom + glass overtone glints
  - 31.00-37.00 Dm(add9) -> Bbmaj7(add9) shimmer: high overtones, airy shimmer bed, low pulse
  - 37.00-37.50 miniature REST/BREATH: pads release, only drone + soft synthetic breath + ambience
  - 37.50-42.35 Dm(add9) -> Bbmaj7(add9) -> Gm(add9) -> C(add9) re-build/crescendo with arpeggio + pulse
  - 42.35-46.70 HERO THEME over Dm(add9) -> Bbmaj7(add9) -> F(add9):
                wide string synth pad, low brass-like synth horn pad, original melody, hit at 43.70 (TITLE_IN_END)
  - 46.70-47.20 title-out pad release; 47.20-48.00 TAIL_DARK: low drone + sub-bass gate only, fade to zero

ORIGINAL HERO MELODY (composed here; MIDI note names / frequencies in Hz, 84 BPM, 1 beat = 0.7142857 s):
  beat 0  (42.35 s)  A4   440.00 Hz  (passing 5th of D minor)
  beat 1  (43.06 s)  C5   523.25 Hz  (flat 7th colour)
  beat 2  (43.78 s)  D5   587.33 Hz  (tonic, after the 43.70 hero hit)
  beat 3  (44.49 s)  F5   698.46 Hz  (heroic peak; 5th of Bb)
  beat 4  (45.21 s)  D5   587.33 Hz
  beat 5  (45.92 s)  C5   523.25 Hz  (split: C5 -> A4 within the beat, over F major)
  beat 6  (46.28 s)  A4   440.00 Hz  (held through the tail release)
  Melodic contour: A4-C5-D5-F5-D5-C5-A4 — the "ember signal" motif, answered by the low horn pad.

Stereo plan: ambience and pads are genuinely decorrelated (independent L/R noise, detuned L/R copies,
stereo convolution reverb); left-hand mechanisms pan left, right-hand mechanisms pan right, feet follow
left/right feet, head sits centre-right; every EVENTS cue is placed at int(round(time_s * 48000)).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import subprocess
import sys
import wave
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ----------------------------------------------------------------------------- paths / spec
ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "scripts" / "ember_spec.py"
_spec_loader = importlib.util.spec_from_file_location("ember_spec", SPEC_PATH)
spec = importlib.util.module_from_spec(_spec_loader)
_spec_loader.loader.exec_module(spec)  # read-only use; never modified

SR = 48000
FPS = spec.FPS
N = int(round(spec.DURATION * SR))
assert spec.DURATION == 48.0 and FPS == 24 and N == 2304000
TWO_PI = 2.0 * math.pi
MASTER_SEED = 0xE1B3E5  # fixed master seed -> bit-identical PCM on every run

EVENTS = list(spec.EVENTS)
# EVENTS is the SINGLE source of truth for every cue trigger time. Build a cue->time lookup once at import
# (the spec was re-authored after geometry collision work; cue ids/order are unchanged, 46 entries).
EVENT_TIME = {cue: float(t) for t, cue, _subj, _desc in EVENTS}
assert len(EVENTS) == 46 and len(EVENT_TIME) == 46, "EVENTS must contain 46 unique cue ids"
def event_time(cue):
    """Trigger time (seconds) of a cue, read from the current scripts/ember_spec.py EVENTS."""
    return EVENT_TIME[cue]
EVENTS_DIGEST = hashlib.sha256(json.dumps([[float(t), cue] for t, cue, _s, _d in EVENTS]).encode("utf-8")).hexdigest()
TITLE_IN_START = spec.TITLE_IN_START    # 42.35
TITLE_IN_END = spec.TITLE_IN_END        # 43.70
TITLE_OUT_START = spec.TITLE_OUT_START  # 46.70
TITLE_OUT_END = spec.TITLE_OUT_END      # 47.55
TAIL_DARK_START = spec.TAIL_DARK_START  # 47.20
TAIL_DARK_END = spec.TAIL_DARK_END      # 48.00
P = spec.PHASES

BEAT = 60.0 / 84.0          # 84 BPM -> 0.714285714 s
EIGHTH = BEAT / 2.0        # 0.357142857 s
HALF_BAR = 2.0 * BEAT      # 1.428571429 s

# Stem names (final deliverable = audio/ember_signal_audio.wav; per-stem WAVs in audio/stems/)
ST_AMB = "ambience"
ST_TRK = "truck_entry"
ST_DET = "detail_beats"
ST_AXL = "mech_axle_wheels"
ST_FRM = "mech_frame"
ST_EYE = "reveal_eyes_core"
ST_FT = "feet_stance"
ST_ARM = "forearm_hand"
ST_DRN = "music_drone_pad"
ST_ARP = "music_arp"
ST_PLS = "music_pulse_drums"
ST_SHM = "music_shimmer"
ST_HRO = "music_hero_theme"
STEM_ORDER = [ST_AMB, ST_TRK, ST_DET, ST_AXL, ST_FRM, ST_FT, ST_EYE, ST_ARM, ST_DRN, ST_ARP, ST_PLS, ST_SHM, ST_HRO]
STEM_DESCRIPTION = {
    ST_AMB: "wet-terminal wind, warehouse hum, distant metal groans, drips (always on, stereo decorrelated)",
    ST_TRK: "diesel idle bed (27 Hz low pulse + 9 Hz knock grains), wet-road tyre hiss, air-brake hiss/valve clack, suspension settle",
    ST_DET: "grille heat ping, livery air whoosh, twin-stack heat sizzle + pressure whistle",
    ST_AXL: "front-axle servo/latch, hydraulic dump hiss, heavy pin clunk, rear roller slide bed, pin clack pair, folded lock clunks",
    ST_FRM: "chest hinge servo, cab hydraulic lift + chain ratchet bed, hood creak/lock, cab lock, bilateral shoulder servos/locks, elbow locks + puff, hand rejects, precision head servo/lock, leg servo, knee/shin snaps, wheel-pod locks",
    ST_EYE: "blue-eye synthetic bell at 21.45 s, sonar ping at 31.15 s, chest core harmonic cluster + low throb at 33.40 s",
    ST_FT: "left/right footfall thuds + metal/hydraulic residual rings (23.05 / 23.60), deeper stance lock (24.25), settle residue + low exhale bed (24.75)",
    ST_ARM: "forearm actuator servo, two-stage plate slide + air wash, wrist ring clicks, 8 bilateral finger ticks, armour plate latch, final hand lock + servo release",
    ST_DRN: "continuous D/A drone, string-like synth pad chords (all sections), rest-breath, wide pad bloom",
    ST_ARP: "swelling arpeggio plucks (build 10-25, bloom, shimmer, rebuild 37.5-42.35, soft hero ostinato)",
    ST_PLS: "low pulsing heartbeat layer, soft low drums, reveal ember pulse (25.10), hero hit (43.70), sub-bass closing gate (47.20)",
    ST_SHM: "high overtone glass chords + crystal glints + airy shimmer bed (25-31, 31-37, rebuild, hero, release)",
    ST_HRO: "hero melody (A4-C5-D5-F5-D5-C5-A4), low brass-like synth horn pad, hero-hit horn swell",
}

# ----------------------------------------------------------------------------- deterministic RNG
def rng_for(label: str) -> np.random.Generator:
    """Stable per-cue RNG stream (independent of build order)."""
    import hashlib
    digest = hashlib.sha256(f"{MASTER_SEED}:{label}".encode("utf-8")).digest()
    seed = int.from_bytes(digest[:8], "big")
    return np.random.default_rng(seed)

# ----------------------------------------------------------------------------- basic math / envelopes
def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)

def pan_gains(pan: float):
    """Constant-power stereo pan, pan in [-1, 1]."""
    theta = (pan + 1.0) * math.pi / 4.0
    return math.cos(theta), math.sin(theta)

def add_st(dst, t0: float, left, right, gain: float = 1.0):
    """Add a stereo block whose first sample is the trigger at round(t0*SR)."""
    i0 = int(round(t0 * SR))
    if i0 < 0:
        i0 = 0
    m = min(len(left), len(right), N - i0)
    if m <= 0:
        return
    dst[0, i0:i0 + m] += np.asarray(left[:m], dtype=np.float64) * gain
    dst[1, i0:i0 + m] += np.asarray(right[:m], dtype=np.float64) * gain

def add_mono_pan(dst, t0: float, sig, pan: float = 0.0, gain: float = 1.0):
    gl, gr = pan_gains(pan)
    add_st(dst, t0, np.asarray(sig) * gl * gain, np.asarray(sig) * gr * gain)

def thud(t, f0, f1, tau_pitch=0.12, tau_env=0.30, attack=0.002, second=0.0):
    """Downward-sweeping low sine thud. f(t)=f1+(f0-f1)*exp(-t/tau_pitch)."""
    phi = TWO_PI * (f1 * t + (f0 - f1) * tau_pitch * (1.0 - np.exp(-t / tau_pitch)))
    env = (1.0 - np.exp(-t / attack)) * np.exp(-t / tau_env)
    y = np.sin(phi) * env
    if second:
        y += second * np.sin(2.0 * phi) * env
    return y

def metal_burst(t, freqs, amps, taus, attack=0.0015, phases=None, beat=0.0):
    """Damped inharmonic metal modes; optional detuned twin for shimmer/beating."""
    out = np.zeros_like(t)
    if phases is None:
        phases = [0.0] * len(freqs)
    for i, (f, a, tau) in enumerate(zip(freqs, amps, taus)):
        e = a * (1.0 - np.exp(-t / attack)) * np.exp(-t / tau)
        out += e * np.sin(TWO_PI * f * t + phases[i])
        if beat:
            out += 0.40 * e * np.sin(TWO_PI * f * (1.0 + beat) * t + phases[i] + 0.7)
    return out

def decay_env(t, attack, tau, hold=0.0):
    """Attack -> decay envelope; if hold>0 it swells with attack then decays from t=hold."""
    e = 1.0 - np.exp(-t / max(attack, 1e-4))
    if hold > 0.0:
        return e * np.exp(-np.maximum(0.0, t - hold) / tau)
    return e * np.exp(-t / tau)

def swell_env(t, attack, hold, tau):
    """Smoothstep attack, hold, exponential release; used for hiss/whistle layers."""
    up = smoothstep(np.clip(t / max(attack, 1e-4), 0.0, 1.0))
    down = np.exp(-np.maximum(0.0, t - hold) / tau)
    return up * down

def brick_env(t, a0, h0, r0, r1):
    """Smooth attack-hold-release window for pads/chords: ramp a0->h0, hold, ramp r0->r1 to 0."""
    up = smoothstep(np.clip((t - a0) / max(h0 - a0, 1e-4), 0.0, 1.0))
    down = 1.0 - smoothstep(np.clip((t - r0) / max(r1 - r0, 1e-4), 0.0, 1.0))
    return up * down

# ----------------------------------------------------------------------------- self-written FFT filters & noise
def _bp_mag(f, lo, hi, p=4.0, tilt=0.0, f_ref=1000.0):
    """Butterworth-like band magnitude in the frequency domain (self-written)."""
    f = np.maximum(f, 1e-6)
    g = np.ones_like(f)
    if lo is not None and lo > 0:
        r = (f / lo) ** p
        g *= r / (1.0 + r)
    if hi is not None and hi > 0:
        r = (f / hi) ** p
        g *= 1.0 / (1.0 + r)
    if tilt:
        g *= (f / f_ref) ** tilt
    return g

def fft_filter(x, response):
    """Zero-phase FFT filter: multiply the rfft spectrum by a self-written magnitude response."""
    n = len(x)
    spectrum = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    return np.fft.irfft(spectrum * response(freqs), n)

def band_noise(n, rng, lo, hi, p=4.0, tilt=0.0):
    """Gaussian noise shaped by an FFT band filter; returned with unit RMS so envelopes set level."""
    x = rng.standard_normal(n)
    y = fft_filter(x, lambda f: _bp_mag(f, lo, hi, p=p, tilt=tilt))
    if tilt:
        y = fft_filter(y, lambda f: _bp_mag(f, 5.0, hi, p=2.0))
    sd = float(np.std(y))
    if sd > 1e-12:
        y = y / sd
    return y

def stereo_noise(n, rng, lo, hi, p=4.0, corr=0.2, tilt=0.0):
    """Two decorrelated band-noise channels with a controlled common component; unit RMS each."""
    nl = band_noise(n, rng, lo, hi, p=p, tilt=tilt)
    nr = band_noise(n, rng, lo, hi, p=p, tilt=tilt)
    nc = band_noise(n, rng, lo, hi, p=p, tilt=tilt)
    a = math.sqrt(max(0.0, 1.0 - corr))
    b = math.sqrt(min(1.0, max(0.0, corr)))
    L = a * nl + b * nc
    R = a * nr + b * nc
    L /= max(float(np.std(L)), 1e-12)
    R /= max(float(np.std(R)), 1e-12)
    return L, R

# ----------------------------------------------------------------------------- FFT convolution reverb (synthetic IRs)
def make_ir(rng, length_s: float, decay_s: float, cutoff_hz: float = 4200.0, predelay_s: float = 0.012):
    """Stereophonic synthetic impulse response: decorrelated decaying noise + sparse early reflections."""
    n = int(round(length_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    env = np.exp(-t / decay_s)
    start = smoothstep(np.clip((t - predelay_s) / max(0.02, 0.25 * decay_s), 0.0, 1.0))
    endfade = 1.0 - smoothstep(np.clip((t - (length_s - 0.12)) / 0.12, 0.0, 1.0))
    irl = rng.standard_normal(n) * env * start * endfade
    irr = rng.standard_normal(n) * env * start * endfade
    irl = fft_filter(irl, lambda f: _bp_mag(f, 170.0, cutoff_hz, p=2.0))
    irr = fft_filter(irr, lambda f: _bp_mag(f, 170.0, cutoff_hz, p=2.0))
    # sparse early reflections around 14-70 ms, different taps on each side
    for ch in (irl, irr):
        idx = rng.integers(int((predelay_s + 0.006) * SR), int((predelay_s + 0.075) * SR), size=5)
        for j in idx:
            ch[j] += float(rng.uniform(-0.9, 0.9))
    e = math.sqrt(float(np.sum(irl * irl) + np.sum(irr * irr)))
    if e > 0:
        irl /= e
        irr /= e
    return irl, irr

def fft_convolve(x, ir):
    """FFT circular convolution padded to next power of two (self-written convolution reverb)."""
    m, k = len(x), len(ir)
    need = m + k - 1
    nfft = 1 << (need - 1).bit_length()
    out = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)
    return out[:need]

def apply_reverb(stem, rng, wet: float, length_s: float, decay_s: float, cutoff_hz: float = 4200.0):
    """stem += wet * (dry L conv IR_L, dry R conv IR_R); in-place, truncated to 48 s."""
    irL, irR = make_ir(rng, length_s, decay_s, cutoff_hz)
    WL = fft_convolve(stem[0], irL)
    WR = fft_convolve(stem[1], irR)
    m = min(len(WL), N)
    stem[0, :m] += wet * WL[:m]
    stem[1, :m] += wet * WR[:m]

def srgb_stem():
    """Create all stereo stem buffers (float64)."""
    return {k: np.zeros((2, N), dtype=np.float64) for k in STEM_ORDER}

# Cue builders are registered below in CUE_REGISTRY; metadata tables give stem + pan for the report.
CUE_REGISTRY = {}
EVENT_STEM = {
    "truck_idle_ignite": ST_TRK, "arrival_air_brake": ST_TRK, "truck_settle": ST_TRK,
    "grille_metal_ping": ST_DET, "livery_air_whoosh": ST_DET, "stack_heat_sizzle": ST_DET,
    "front_axle_servo": ST_AXL, "hydraulic_release_hiss": ST_AXL, "front_axle_lock": ST_AXL,
    "rear_slide_start": ST_AXL, "rear_lock_pin_a": ST_AXL, "rear_fold_settled": ST_AXL,
    "chest_hinge_unlock": ST_FRM, "cab_hydraulic_lift": ST_FRM, "hood_grille_creak": ST_FRM,
    "hood_grille_lock": ST_FRM, "cab_lift_lock": ST_FRM, "shoulder_servo": ST_FRM,
    "shoulder_lock": ST_FRM, "arm_elbow_lock": ST_FRM, "hand_release": ST_FRM,
    "head_extract_servo": ST_FRM, "head_lock": ST_FRM, "blue_eye_power": ST_EYE,
    "leg_frame_servo": ST_FRM, "knee_lock": ST_FRM, "shin_lock": ST_FRM,
    "rear_wheel_pod_lock": ST_FRM, "front_wheel_pod_lock": ST_FRM,
    "footfall_left": ST_FT, "footfall_right": ST_FT, "stance_lock": ST_FT, "stance_settle": ST_FT,
    "reveal_ember_pulse": ST_PLS, "eye_sonar_ping": ST_EYE, "core_resonance": ST_EYE,
    "forearm_plate_servo": ST_ARM, "plate_slide_a": ST_ARM, "wrist_lock": ST_ARM,
    "finger_servo_clicks": ST_ARM, "plate_lock": ST_ARM, "hand_final_lock": ST_ARM,
    "hero_title_in": ST_HRO, "hero_hit": ST_PLS, "tail_decay_start": ST_HRO, "low_frequency_close": ST_PLS,
}
EVENT_PAN = {
    "truck_idle_ignite": -0.20, "arrival_air_brake": -0.14, "truck_settle": -0.18,
    "grille_metal_ping": 0.22, "livery_air_whoosh": -0.12, "stack_heat_sizzle": 0.28,
    "front_axle_servo": -0.32, "hydraulic_release_hiss": -0.25, "front_axle_lock": -0.30,
    "rear_slide_start": 0.30, "rear_lock_pin_a": 0.30, "rear_fold_settled": 0.32,
    "chest_hinge_unlock": 0.10, "cab_hydraulic_lift": -0.20, "hood_grille_creak": 0.20,
    "hood_grille_lock": 0.20, "cab_lift_lock": -0.16, "shoulder_servo": [-0.50, 0.50],
    "shoulder_lock": [-0.45, 0.45], "arm_elbow_lock": [-0.38, 0.38], "hand_release": [-0.45, 0.45],
    "head_extract_servo": 0.12, "head_lock": 0.10, "blue_eye_power": 0.12,
    "leg_frame_servo": -0.22, "knee_lock": [-0.36, 0.36], "shin_lock": [-0.32, 0.32],
    "rear_wheel_pod_lock": [-0.30, 0.30], "front_wheel_pod_lock": -0.14,
    "footfall_left": -0.38, "footfall_right": 0.38, "stance_lock": 0.0, "stance_settle": 0.0,
    "reveal_ember_pulse": 0.0, "eye_sonar_ping": 0.15, "core_resonance": 0.0,
    "forearm_plate_servo": -0.34, "plate_slide_a": -0.28, "wrist_lock": -0.30,
    "finger_servo_clicks": [-0.45, 0.48], "plate_lock": [-0.28, 0.28], "hand_final_lock": 0.08,
    "hero_title_in": 0.10, "hero_hit": 0.0, "tail_decay_start": 0.0, "low_frequency_close": 0.0,
}
EVENT_PAN_NOTE = {
    "truck_idle_ignite": "truck enters slightly left; idle bed centre-left, wet-tyre hiss decorrelated wide",
    "arrival_air_brake": "valve clacks slightly left; hiss wide with left bias",
    "truck_settle": "suspension thump slightly left",
    "grille_metal_ping": "chrome grille on screen right",
    "livery_air_whoosh": "soft air wash wide, slight left bias across hood paint",
    "stack_heat_sizzle": "twin stacks screen right; sizzle noise wide, whistle slightly right",
    "front_axle_servo": "left front axle mechanism slightly left",
    "hydraulic_release_hiss": "front-axle dump, left-of-centre wide burst",
    "front_axle_lock": "left front axle pin clunk slightly left",
    "rear_slide_start": "rear wheel pair slightly right, decorrelated rollers",
    "rear_lock_pin_a": "rear (right) fold pins, pair slightly right (+0.28/+0.35)",
    "rear_fold_settled": "rear fold lock clunk pair slightly right (+0.32/+0.42) with slide-end residue",
    "chest_hinge_unlock": "chest window hinge, centre with slight right bias",
    "cab_hydraulic_lift": "cab motor slightly left (-0.20), chain ratchet ticks slightly right (+0.20)",
    "hood_grille_creak": "hood/grille on screen right",
    "hood_grille_lock": "hood/grille lock slightly right",
    "cab_lift_lock": "cab seat lock slightly left",
    "shoulder_servo": "bilateral twin servos: left -0.50, right +0.50 (right layer +0.10 s late)",
    "shoulder_lock": "bilateral clunk pair: left -0.45, right +0.45; chrome ring wide centre",
    "arm_elbow_lock": "two elbow locks left -0.38 / right +0.38 with wide pneumatic puff",
    "hand_release": "hands alternate left/right ticks from -0.45 to +0.45",
    "head_extract_servo": "head crown centre-right +0.12",
    "head_lock": "head pieces centred with slight right bias +0.10",
    "blue_eye_power": "blue eyes centre-right +0.12 with wide shimmer",
    "leg_frame_servo": "leg chassis slightly left -0.22",
    "knee_lock": "bilateral knee clunks left -0.36 / right +0.36",
    "shin_lock": "bilateral shin snaps left -0.32 / right +0.32",
    "rear_wheel_pod_lock": "rear wheel pods left/right -0.30 / +0.30 with low wide metallic ring",
    "front_wheel_pod_lock": "ankle wheel hubs slightly left -0.14 with right echo +0.12",
    "footfall_left": "LEFT foot slightly left -0.38; wide decorrelated low rumble",
    "footfall_right": "RIGHT foot slightly right +0.38; wider residual ring",
    "stance_lock": "centre, symmetric wide decorrelated sub-weight (both feet)",
    "stance_settle": "centre wide residue + low exhale bed 24.75-31.2 s",
    "reveal_ember_pulse": "centre, wide detuned sub pulse; pads bloom around it",
    "eye_sonar_ping": "centre-right +0.15 ping, echo drifts left (-0.12), shimmer wide",
    "core_resonance": "centre wide pan-spread harmonic cluster (-0.40..+0.40), throb centre",
    "forearm_plate_servo": "left forearm servo -0.34; right echo servo +0.34 delayed 0.12 s",
    "plate_slide_a": "left forearm slide -0.28 -> second stage drifts right (+0.12); air wash wide",
    "wrist_lock": "left wrist ring click -0.30 with right echo +0.15",
    "finger_servo_clicks": "eight clicks sweep stereo left (-0.45) to right (+0.48)",
    "plate_lock": "bilateral armour plate latches left -0.28 / right +0.28 (right +0.06 s)",
    "hand_final_lock": "centre-right +0.08 precision lock; servo release and puff wide",
    "hero_title_in": "hero melody centre-right +0.10, horn pad and wide harmony spread wide",
    "hero_hit": "centre wide low drum with decorrelated cymbal bloom",
    "tail_decay_start": "hero harmony release, still wide; then collapses toward low centre",
    "low_frequency_close": "low centre sub-bass gate, wide detuned L/R, no high content after 47.20 s",
}

# ----------------------------------------------------------------------------- helper: stereo-panned noise bursts
def emit_noise(dst, t0, dur, rng, lo, hi, env_fn, pan=0.0, gain=0.2, corr=0.25, p=4.0, tilt=0.0):
    """Place decorrelated stereo band noise with a time envelope (first sample at t0)."""
    n = max(8, int(round(dur * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    L, R = stereo_noise(n, rng, lo, hi, p=p, corr=corr, tilt=tilt)
    e = env_fn(t)
    gl, gr = pan_gains(pan)
    add_st(dst, t0, e * L * gl * gain, e * R * gr * gain)

# ----------------------------------------------------------------------------- ambience bed (0-48 s)
AMB_WIND = 0.10
AMB_DRIZ = 0.045
AMB_HUM_TONE = 0.050
AMB_LOW = 0.055

def _distant_groan(st, t0, rng, pan, amp=0.12, bass=(104.0, 72.0)):
    """Distant, reverberant structural metal groan: gliding inharmonic partials, stick-slip waver, scrape noise."""
    dur = 1.9
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f0, f1 = bass
    drift = 1.0 + 0.028 * np.sin(TWO_PI * 0.6 * t) + 0.012 * np.sin(TWO_PI * 2.3 * t + 0.7)
    f = f1 + (f0 - f1) * np.exp(-t / 0.9)
    ph = TWO_PI * np.cumsum(f * drift) / SR + float(rng.uniform(0, TWO_PI))
    y = np.sin(ph) + 0.42 * np.sin(2.31 * ph + 0.8) + 0.20 * np.sin(3.64 * ph + 2.0) + 0.10 * np.sin(5.2 * ph + 0.3)
    slip = 0.70 + 0.30 * np.maximum(0.0, np.sin(TWO_PI * 17.0 * t + 0.5)) ** 1.5 * (0.7 + 0.3 * np.sin(TWO_PI * 4.2 * t + 1.1))
    env = smoothstep(np.clip(t / 0.35, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - 0.9) / 1.0, 0.0, 1.0)))
    y = y * env * slip
    nzL, nzR = stereo_noise(n, rng, 300.0, 1600.0, p=3.0, corr=0.25)
    nz_env = smoothstep(np.clip((t - 0.1) / 0.4, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - 0.8) / 0.8, 0.0, 1.0)))
    gl, gr = pan_gains(pan)
    add_st(st, t0, (y * 0.72 + nzL * nz_env * 0.32) * amp * gl, (y * 0.72 + nzR * nz_env * 0.32) * amp * gr)

def _drip(st, t0, rng, pan, amp=0.10):
    """Wet drip: fast downward pitch-glide damped sine + tiny splash noise + lower bounce."""
    dur = 0.5
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f0 = float(rng.uniform(1700.0, 3100.0))
    f1 = f0 * 0.70
    phase = TWO_PI * (f1 * t + (f0 - f1) * 0.010 * (1.0 - np.exp(-t / 0.010))) + float(rng.uniform(0, TWO_PI))
    env = (1.0 - np.exp(-t / 0.0010)) * np.exp(-t / 0.045)
    drop = np.sin(phase) * env
    nzL, nzR = stereo_noise(n, rng, 1300.0, 4500.0, p=3.0, corr=0.10)
    nz_env = (1.0 - np.exp(-t / 0.0012)) * np.exp(-t / 0.010)
    gl, gr = pan_gains(pan)
    add_st(st, t0, (drop + nzL * nz_env * 0.20) * amp * gl, (drop + nzR * nz_env * 0.20) * amp * gr)
    # small secondary splash / bounce 70 ms later, opposite-ish pan
    nb = int(round(0.18 * SR))
    tb = np.arange(nb, dtype=np.float64) / SR
    fb0 = f0 * 0.82
    p2 = TWO_PI * (fb0 * 0.78 * tb + (fb0 - fb0 * 0.78) * 0.008 * (1.0 - np.exp(-tb / 0.008))) + 1.1
    d2 = np.sin(p2) * (1.0 - np.exp(-tb / 0.0012)) * np.exp(-tb / 0.035)
    gl2, gr2 = pan_gains(pan * -0.6)
    add_st(st, t0 + 0.072, d2 * amp * 0.45 * gl2, d2 * amp * 0.45 * gr2)

def build_ambience(st):
    """Continuous wet-night-terminal atmosphere: wind, warehouse hum, low rumble, metal groans, drips."""
    rng = rng_for("ambience_main")
    t = np.arange(N, dtype=np.float64) / SR
    intro = smoothstep(np.clip(t / 1.1, 0.0, 1.0))
    tail_keep = 1.0 - 0.88 * smoothstep(np.clip((t - TAIL_DARK_START) / 0.35, 0.0, 1.0))

    # 1) Wind / night air: pinkish decorrelated band noise with slow gusts (wide)
    gust = 0.70 + 0.18 * np.sin(TWO_PI * 0.07 * t + 0.3) + 0.09 * np.sin(TWO_PI * 0.13 * t + 1.4) + 0.05 * np.sin(TWO_PI * 0.33 * t + 0.9)
    wL, wR = stereo_noise(N, rng, 70.0, 1400.0, p=3.0, corr=0.14, tilt=-0.35)
    e_wind = gust * intro * (0.55 + 0.45 * tail_keep) * AMB_WIND
    st[0] += wL * e_wind
    st[1] += wR * e_wind

    # 2) Fine wet drizzle shimmer (fades as we move from street to warehouse); decorrelated
    drL, drR = stereo_noise(N, rng, 2600.0, 8000.0, p=3.0, corr=0.12)
    e_driz = intro * (1.0 - 0.72 * smoothstep(np.clip((t - 8.4) / 4.5, 0.0, 1.0))) * (0.75 + 0.25 * np.sin(TWO_PI * 0.19 * t + 0.8)) * (0.45 + 0.55 * tail_keep) * AMB_DRIZ
    st[0] += drL * e_driz
    st[1] += drR * e_driz

    # 3) Warehouse low hum: detuned L/R sine stack (48 Hz + harmonics) + low rumble noise
    def hum_channel(base, phase0):
        w = np.zeros(N, dtype=np.float64)
        for k, a in [(1, 1.0), (2, 0.34), (3, 0.15), (4, 0.07)]:
            w += a * np.sin(TWO_PI * k * base * t + phase0 * k + 0.4 * k)
        w /= math.sqrt(0.5 * (1.0 + 0.34 ** 2 + 0.15 ** 2 + 0.07 ** 2))
        return w
    hL = hum_channel(48.0, 0.2) * (0.82 + 0.18 * np.sin(TWO_PI * 0.06 * t + 0.4))
    hR = hum_channel(48.35, 1.3) * (0.82 + 0.18 * np.sin(TWO_PI * 0.06 * t + 1.7))
    e_hum = smoothstep(np.clip((t - 0.25) / 2.0, 0.0, 1.0)) * (1.0 - 0.55 * smoothstep(np.clip((t - TAIL_DARK_START) / 0.4, 0.0, 1.0))) * AMB_HUM_TONE
    st[0] += hL * e_hum
    st[1] += hR * e_hum

    loL, loR = stereo_noise(N, rng, 35.0, 230.0, p=4.0, corr=0.32, tilt=-0.25)
    e_low = smoothstep(np.clip((t - 0.2) / 1.6, 0.0, 1.0)) * (0.8 + 0.2 * np.sin(TWO_PI * 0.055 * t + 1.0)) * tail_keep * AMB_LOW
    st[0] += loL * e_low
    st[1] += loR * e_low

    # 4) Distant metal groans (timed to stay clear of trigger transients)
    groans = [(2.90, -0.45, 0.13, (108.0, 74.0)), (7.70, 0.42, 0.13, (94.0, 64.0)), (12.15, -0.34, 0.12, (122.0, 82.0)),
              (16.30, 0.48, 0.12, (88.0, 60.0)), (20.55, -0.42, 0.12, (112.0, 78.0)), (26.85, 0.36, 0.13, (100.0, 70.0)),
              (29.60, -0.30, 0.12, (82.0, 56.0)), (35.45, 0.44, 0.12, (118.0, 80.0)), (39.85, -0.36, 0.12, (104.0, 72.0)),
              (45.50, 0.26, 0.12, (90.0, 62.0))]
    for i, (tg, pn, am, bs) in enumerate(groans):
        _distant_groan(st, tg, rng_for(f"ambience_groan_{i}"), pn, amp=am, bass=bs)

    # 5) Occasional drips, stereo wander (one falls inside the 37.0-37.5 musical rest)
    drips = [(0.72, 0.45, 0.10), (1.90, -0.42, 0.09), (4.25, 0.26, 0.10), (6.15, -0.50, 0.10),
             (9.12, 0.30, 0.09), (12.42, -0.35, 0.09), (18.15, 0.45, 0.10), (24.97, -0.24, 0.09),
             (27.55, 0.40, 0.10), (30.62, -0.30, 0.09), (37.22, 0.22, 0.11), (41.05, -0.45, 0.09),
             (44.35, 0.34, 0.09), (46.45, -0.20, 0.09)]
    for i, (tg, pn, am) in enumerate(drips):
        _drip(st, tg, rng_for(f"ambience_drip_{i}"), pn, amp=am)

    # slightly widen everything with a short atmospheric convolution tail (dry already stereo)
    apply_reverb(st, rng_for("ambience_reverb"), wet=0.55, length_s=2.4, decay_s=1.1, cutoff_hz=3600.0)

# ----------------------------------------------------------------------------- truck entry: idle bed, tyre hiss, air brake, settle
def cue_truck_idle_ignite(stems, t0):
    """At 0.20 s: ignition jolt, then 27 Hz diesel idle bed with 9 Hz knock grains and wet tyre hiss; long decay to 22.6 s."""
    st = stems[ST_TRK]
    rng = rng_for("truck_idle_bed")
    end = 22.6
    n = int(round((end - t0) * SR))
    t = np.arange(n, dtype=np.float64) / SR
    ta = t0 + t
    a_t = [t0, t0 + 0.35, 1.0, 3.4, 4.8, 7.5, 10.0, 14.0, 18.5, 21.0, end]
    a_v = [0.0, 0.82, 1.0, 1.0, 0.82, 0.58, 0.45, 0.30, 0.18, 0.08, 0.0]
    gain = np.interp(ta, a_t, a_v) * smoothstep(np.clip(t / 0.45, 0.0, 1.0))
    kick_p = (9.0 * t + 0.25) % 1.0
    bump = np.maximum(0.0, np.sin(math.pi * kick_p)) ** 2.5

    gl, gr = pan_gains(-0.20)
    # --- 27 Hz firing fundamental with harmonics, slightly detuned L/R engines, 9 Hz amplitude pulse
    def engine_tone(f_base, ph0, chan):
        wob = 1.0 + 0.004 * np.sin(TWO_PI * 0.7 * t + ph0) + 0.0015 * np.sin(TWO_PI * 1.9 * t + 2.0 * ph0)
        ph = TWO_PI * np.cumsum(f_base * wob) / SR + 0.8 * chan
        w = np.zeros(n, dtype=np.float64)
        coefs = [(1, 1.0), (2, 0.55), (3, 0.36), (4, 0.22), (5, 0.14), (6, 0.09)]
        for k, a in coefs:
            w += a * np.sin(k * ph + 0.3 * k + 0.5 * chan)
        w /= math.sqrt(0.5 * sum(a * a for _, a in coefs))
        return w
    eL = engine_tone(27.0 * 0.995, 0.20, 0.0)
    eR = engine_tone(27.0 * 1.005, 1.35, 1.0)
    amp_env = gain * (0.78 + 0.22 * bump)
    add_st(st, t0, amp_env * eL * gl * 0.17, amp_env * eR * gr * 0.17)
    # --- combustion rumble broadband noise (stereo decorrelated)
    rl, rr = stereo_noise(n, rng, 45.0, 260.0, p=4.0, corr=0.35, tilt=-0.25)
    amp_env2 = gain * (0.85 + 0.15 * bump) * 0.11
    add_st(st, t0, amp_env2 * rl * gl, amp_env2 * rr * gr)
    # --- ignition jolt at exact t0: low thump + short crank/ignite noise + small metallic tick
    nj = int(round(0.5 * SR))
    tj = np.arange(nj, dtype=np.float64) / SR
    jtL = thud(tj, 68.0 * 0.994, 42.0 * 0.994, 0.14, 0.20, 0.003, second=0.2) * 0.22
    jtR = thud(tj, 68.0 * 1.006, 42.0 * 1.006, 0.14, 0.20, 0.003, second=0.2) * 0.22
    jnL = band_noise(nj, rng, 90.0, 1000.0, p=3.0) * (1.0 - np.exp(-tj / 0.006)) * np.exp(-tj / 0.10)
    jnR = band_noise(nj, rng, 90.0, 1000.0, p=3.0) * (1.0 - np.exp(-tj / 0.006)) * np.exp(-tj / 0.10)
    jtick = metal_burst(tj, [1050.0, 1750.0], [0.10, 0.06], [0.025, 0.018], attack=0.0010, phases=rng.uniform(0, TWO_PI, 2))
    add_st(st, t0, (jtL + jnL * 0.11 + jtick * 0.9) * gl, (jtR + jnR * 0.11 + jtick * 0.9) * gr)
    # --- 9 Hz diesel knock grains: damped ~190 Hz knock tone + low-band noise puff per firing pulse
    gi = 0
    while True:
        tg = t0 + 0.02 + gi / 9.0 + (float(rng.uniform(-0.0015, 0.0015)) if gi > 0 else 0.0)
        if tg > end - 0.3:
            break
        g = float(np.interp(tg, a_t, a_v)) * float(smoothstep(np.clip((tg - t0) / 0.45, 0.0, 1.0)))
        if g <= 0.005:
            gi += 1
            continue
        strength = float(rng.uniform(0.70, 1.0))
        ng = int(round(0.14 * SR))
        tgarr = np.arange(ng, dtype=np.float64) / SR
        envk = (1.0 - np.exp(-tgarr / 0.0013)) * np.exp(-tgarr / 0.030)
        ktL = thud(tgarr, 198.0 * 0.994, 152.0, 0.018, 0.034, 0.0012, second=0.1)
        ktR = thud(tgarr, 198.0 * 1.006, 152.0, 0.018, 0.034, 0.0012, second=0.12)
        knL = band_noise(ng, rng, 60.0, 265.0, p=3.0, tilt=-0.2) * envk
        knR = band_noise(ng, rng, 60.0, 265.0, p=3.0, tilt=-0.2) * envk
        kk = g * strength
        add_st(st, tg, (ktL * 0.10 + knL * 0.10) * kk * gl, (ktR * 0.10 + knR * 0.10) * kk * gr)
        gi += 1

    # --- wet-road tyre hiss bed: decorrelated 1.5-6.5 kHz noise with slow flutter; fades out by 6.8 s
    t0t, endt = 0.24, 6.8
    nt = int(round((endt - t0t) * SR))
    tt = np.arange(nt, dtype=np.float64) / SR
    ta2 = t0t + tt
    envt = smoothstep(np.clip((ta2 - t0t) / 0.7, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((ta2 - 4.8) / 2.0, 0.0, 1.0)))
    flut = 0.80 + 0.20 * np.sin(TWO_PI * 0.11 * ta2 + 0.4) + 0.10 * np.sin(TWO_PI * 0.27 * ta2 + 1.2)
    Lh, Rh = stereo_noise(nt, rng, 1500.0, 6500.0, p=3.0, corr=0.14)
    p0 = pan_gains(0.0)
    add_st(st, t0t, Lh * envt * flut * 0.105 * p0[0], Rh * envt * flut * 0.105 * p0[1])
    Lm, Rm = stereo_noise(nt, rng, 350.0, 1500.0, p=3.0, corr=0.25)
    envm = envt * (0.7 + 0.3 * np.sin(TWO_PI * 0.09 * ta2 + 0.5))
    pm = pan_gains(-0.15)
    add_st(st, t0t, Lm * envm * 0.05 * pm[0], Rm * envm * 0.05 * pm[1])

def cue_arrival_air_brake(stems, t0):
    """At 1.45 s: valve clack pair + wide two-stage air-brake release hiss + short pneumatic pfft."""
    st = stems[ST_TRK]
    rng = rng_for("arrival_air_brake")
    # valve clack 1 at the exact event time, slightly left
    n = int(round(0.45 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    cl = metal_burst(t, [1020.0, 1660.0, 2460.0, 3620.0], [0.32, 0.23, 0.15, 0.08], [0.055, 0.045, 0.032, 0.022], attack=0.0012, phases=rng.uniform(0, TWO_PI, 4))
    cl += thud(t, 240.0, 165.0, 0.02, 0.055, 0.0015, second=0.1) * 0.20
    gl, gr = pan_gains(-0.14)
    add_st(st, t0, cl * gl, cl * gr)
    # valve seat clack 2 at +55 ms, softer, a touch more central
    n2 = int(round(0.35 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    cl2 = metal_burst(t2, [840.0, 1360.0, 2050.0], [0.18, 0.12, 0.08], [0.045, 0.035, 0.025], attack=0.0012, phases=rng.uniform(0, TWO_PI, 3))
    cl2 += thud(t2, 190.0, 130.0, 0.02, 0.05, 0.0015) * 0.12
    gl2, gr2 = pan_gains(-0.09)
    add_st(st, t0 + 0.055, cl2 * gl2, cl2 * gr2)
    # main air-brake hiss: quick attack, psshh decay + trailing tail (two stages)
    def hiss_env(t):
        return (1.0 - np.exp(-t / 0.035)) * (0.95 * np.exp(-t / 0.22) + 0.55 * np.exp(-np.maximum(0.0, t - 0.17) / 0.42))
    emit_noise(st, t0, 1.3, rng, 1200.0, 6500.0, hiss_env, pan=-0.14, gain=0.24, corr=0.16, p=4.0)
    def body_env(t):
        return (1.0 - np.exp(-t / 0.05)) * (0.85 * np.exp(-t / 0.18) + 0.40 * np.exp(-np.maximum(0.0, t - 0.14) / 0.35))
    emit_noise(st, t0, 1.3, rng, 250.0, 1100.0, body_env, pan=-0.14, gain=0.11, corr=0.30, p=4.0)
    # short descending pneumatic pfft
    n3 = int(round(0.35 * SR))
    t3 = np.arange(n3, dtype=np.float64) / SR
    f = 520.0 - 140.0 * (1.0 - np.exp(-t3 / 0.18))
    ph = TWO_PI * np.cumsum(f) / SR
    pfft = np.sin(ph) * decay_env(t3, 0.03, 0.16) * 0.10
    add_mono_pan(st, t0 + 0.015, pfft, -0.15)

def cue_truck_settle(stems, t0):
    """At 3.55 s: suspension settle thump + spring creak + short pneumatic exhale, slightly left."""
    st = stems[ST_TRK]
    rng = rng_for("truck_settle")
    dur = 1.3
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    gl, gr = pan_gains(-0.18)
    thL = thud(t, 68.0 * 0.994, 38.0 * 0.994, 0.13, 0.28, 0.003, second=0.16) * 0.34
    thR = thud(t, 68.0 * 1.006, 38.0 * 1.006, 0.13, 0.28, 0.003, second=0.16) * 0.34
    add_st(st, t0, thL * gl, thR * gr)
    L, R = stereo_noise(n, rng, 40.0, 380.0, p=3.0, corr=0.30)
    evn = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / 0.10)
    add_st(st, t0, L * evn * 0.14 * gl, R * evn * 0.14 * gr)
    # rubber / spring creak (pitched stick-slip wobble)
    f = 320.0 - 55.0 * (1.0 - np.exp(-t / 0.35))
    ph = TWO_PI * np.cumsum(f) / SR + 0.3
    wob = 0.72 + 0.28 * np.sin(TWO_PI * 18.0 * t + 0.4)
    creak = (np.sin(ph) + 0.30 * np.sin(2.3 * ph + 0.5) + 0.12 * np.sin(3.7 * ph)) * wob * swell_env(t, 0.04, 0.10, 0.24) * 0.11
    add_mono_pan(st, t0 + 0.03, creak, -0.16)
    def puff_env(t):
        return smoothstep(np.clip(t / 0.12, 0.0, 1.0)) * np.exp(-np.maximum(0.0, t - 0.10) / 0.28) * 0.9
    emit_noise(st, t0 + 0.05, 0.8, rng, 900.0, 4000.0, puff_env, pan=-0.15, gain=0.08, corr=0.25)
    # small secondary suspension tick after 140 ms (air spring settles)
    n2 = int(round(0.3 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    tick2 = metal_burst(t2, [430.0, 760.0, 1290.0], [0.11, 0.08, 0.05], [0.09, 0.07, 0.05], attack=0.0015, phases=rng.uniform(0, TWO_PI, 3))
    gl2, gr2 = pan_gains(-0.12)
    add_st(st, t0 + 0.14, tick2 * gl2, tick2 * gr2)

# ----------------------------------------------------------------------------- detail beats (S_B / S_C / S_D)
def cue_grille_metal_ping(stems, t0):
    """At 5.10 s: hot chrome tick + inharmonic bell-ish heat ping (1.48-4.09 kHz) + delayed heat ticks; slightly right."""
    st = stems[ST_DET]
    rng = rng_for("grille_metal_ping")
    n = int(round(0.85 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    tick = metal_burst(t, [3920.0, 5350.0], [0.20, 0.11], [0.012, 0.009], attack=0.0008, phases=rng.uniform(0, TWO_PI, 2))
    tick += thud(t, 520.0, 380.0, 0.02, 0.045, 0.0012) * 0.07
    ping = metal_burst(t, [1480.0, 2235.0, 3170.0, 4090.0], [0.36, 0.24, 0.16, 0.10], [0.17, 0.11, 0.075, 0.05], attack=0.0016, phases=rng.uniform(0, TWO_PI, 4), beat=0.0018)
    gl, gr = pan_gains(0.22)
    add_st(st, t0, (tick + ping) * gl, (tick + ping) * gr)
    # small opposite-side reflection echo of the ping, 80 ms later
    g2 = pan_gains(0.04)
    add_st(st, t0 + 0.08, ping * 0.22 * g2[0], ping * 0.22 * g2[1])
    # delayed heat-expansion tick, 130 ms later
    n2 = int(round(0.35 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    tick2 = metal_burst(t2, [2370.0, 3880.0], [0.13, 0.07], [0.04, 0.028], attack=0.0012, phases=rng.uniform(0, TWO_PI, 2))
    g3 = pan_gains(0.15)
    add_st(st, t0 + 0.13, tick2 * g3[0], tick2 * g3[1])
    # faint hot shimmer air
    def sh_env(t):
        return (1.0 - np.exp(-t / 0.010)) * np.exp(-t / 0.13) * 0.9
    emit_noise(st, t0, 0.45, rng, 2800.0, 8500.0, sh_env, pan=0.20, gain=0.05, corr=0.15, p=3.0)

def cue_livery_air_whoosh(stems, t0):
    """At 6.85 s: soft low air wash across the flame livery; wide, slight left bias, smooth swell."""
    st = stems[ST_DET]
    rng = rng_for("livery_air_whoosh")
    dur = 1.75
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    gl, gr = pan_gains(-0.10)
    env = smoothstep(np.clip(t / 0.22, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - 0.50) / 1.10, 0.0, 1.0))) * (0.9 + 0.1 * np.sin(TWO_PI * 1.15 * t + 0.3))
    L, R = stereo_noise(n, rng, 110.0, 900.0, p=3.0, corr=0.30, tilt=-0.25)
    add_st(st, t0, L * env * gl * 0.21, R * env * gr * 0.21)
    env2 = smoothstep(np.clip((t - 0.12) / 0.45, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - 0.70) / 0.85, 0.0, 1.0)))
    L2, R2 = stereo_noise(n, rng, 600.0, 2200.0, p=4.0, corr=0.12)
    add_st(st, t0, L2 * env2 * gl * 0.07, R2 * env2 * gr * 0.07)
    # air-brush flutter: very soft narrow high shiver
    env3 = smoothstep(np.clip(t / 0.30, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - 0.55) / 0.9, 0.0, 1.0)))
    L3, R3 = stereo_noise(n, rng, 1600.0, 3600.0, p=4.0, corr=0.10)
    add_st(st, t0, L3 * env3 * gl * 0.035, R3 * env3 * gr * 0.035)

def cue_stack_heat_sizzle(stems, t0):
    """At 8.32 s: hot stack sizzle + crackle grains, descending pressure whistle (2840->2600 Hz), small heat tick; slightly right."""
    st = stems[ST_DET]
    rng = rng_for("stack_heat_sizzle")
    dur = 2.0
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    gl, gr = pan_gains(0.28)
    s_env = smoothstep(np.clip(t / 0.18, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - 0.65) / 1.15, 0.0, 1.0)))
    flut = 0.82 + 0.12 * np.sin(TWO_PI * 3.1 * t + 0.6) + 0.06 * np.sin(TWO_PI * 7.3 * t + 1.2)
    L, R = stereo_noise(n, rng, 2800.0, 9500.0, p=3.0, corr=0.12)
    add_st(st, t0, L * s_env * flut * gl * 0.10, R * s_env * flut * gr * 0.10)
    # crackle grains around 23 Hz (jittered), high-frequency micro-pops
    tg = t0 + 0.10
    while tg < t0 + 1.35:
        strength = float(rng.uniform(0.4, 1.0))
        ng = int(round(0.035 * SR))
        tl = np.arange(ng, dtype=np.float64) / SR
        crack = band_noise(ng, rng, 2500.0, 8000.0, p=3.0) * (1.0 - np.exp(-tl / 0.0015)) * np.exp(-tl / 0.008)
        pg = pan_gains(0.28 + float(rng.uniform(-0.08, 0.08)))
        pos = min(max(int(round((tg - t0) * SR)), 0), n - 1)
        am = strength * 0.055 * float(s_env[pos])
        add_st(st, tg, crack * am * pg[0], crack * am * pg[1])
        tg += 1.0 / 23.0 + float(rng.uniform(-0.005, 0.005))
    # pressure whistle: slightly descending narrow tone with FM vibrato + tiny second harmonic
    wd = 1.35
    nw = int(round(wd * SR))
    tw = np.arange(nw, dtype=np.float64) / SR
    fw = 2840.0 + (2600.0 - 2840.0) * smoothstep(np.clip(tw / 0.85, 0.0, 1.0))
    phw = TWO_PI * np.cumsum(fw) / SR + 0.30 * np.sin(TWO_PI * 5.3 * tw + 0.4)
    wv = np.sin(phw) + 0.14 * np.sin(2.0 * phw + 0.3)
    envw = smoothstep(np.clip(tw / 0.14, 0.0, 1.0)) * np.exp(-np.maximum(0.0, tw - 0.35) / 0.55)
    pw = wv * envw * 0.15
    gw = pan_gains(0.30)
    add_st(st, t0 + 0.04, pw * gw[0], pw * gw[1])
    gw2 = pan_gains(-0.06)
    add_st(st, t0 + 0.24, pw * 0.25 * gw2[0], pw * 0.25 * gw2[1])
    # small heat tick on stack lip at +0.16 s
    nk = int(round(0.3 * SR))
    tk = np.arange(nk, dtype=np.float64) / SR
    ht = metal_burst(tk, [1650.0, 2480.0, 3410.0], [0.10, 0.07, 0.04], [0.10, 0.07, 0.05], attack=0.0015, phases=rng.uniform(0, TWO_PI, 3), beat=0.0015)
    gh = pan_gains(0.24)
    add_st(st, t0 + 0.16, ht * gh[0], ht * gh[1])

# ----------------------------------------------------------------------------- mechanical synthesis primitives

def servo_wave(n, f0, f1, rng, harmonics=6, tilt=0.9, flutter_hz=28.0, depth=0.08, phase0=0.0):
    """Phase-integrated servo whine: exponential frequency sweep f0->f1 with additive harmonics + motor flutter."""
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(t[-1], 1e-5)
    f = f0 * (f1 / f0) ** u
    ph = TWO_PI * np.cumsum(f) / SR + phase0
    w = np.zeros(n, dtype=np.float64)
    amps = []
    for k in range(1, harmonics + 1):
        if k * max(f0, f1) > 10000.0:
            break
        a = 1.0 / (k ** tilt)
        amps.append(a)
        w += a * np.sin(k * ph + float(rng.uniform(0, TWO_PI)))
    w /= math.sqrt(0.5 * sum(a * a for a in amps))
    w *= 1.0 + depth * np.sin(TWO_PI * flutter_hz * t + float(rng.uniform(0, TWO_PI)))
    return w

def servo_stereo(st, t0, rng, dur, f0, f1, amp=0.15, pan=0.0, attack=0.04, hold=0.5, tau=0.25, harmonics=5, tilt=0.85, flutter_hz=26.0, depth=0.08):
    """Stereo panned servo sweeps: L/R copies detuned +/-0.4 % and phase-offset for genuine width."""
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    env = (1.0 - np.exp(-t / attack)) * np.exp(-np.maximum(0.0, t - hold) / tau)
    wl = servo_wave(n, f0 * 0.996, f1 * 0.996, rng, harmonics, tilt, flutter_hz, depth, phase0=0.0)
    wr = servo_wave(n, f0 * 1.004, f1 * 1.004, rng, harmonics, tilt, flutter_hz, depth, phase0=1.1)
    gl, gr = pan_gains(pan)
    add_st(st, t0, wl * env * gl * amp, wr * env * gr * amp)

def clunk_ST(rng, dur, f0, f1, tau_pitch, tau_env, low_amp, modes_f, modes_a, modes_t, noise_amp=0.15, noise_lo=40.0, noise_hi=900.0, noise_tau=0.06, attack=0.0016, beat=0.0, second=0.12):
    """Stereo heavy mechanical clunk: swept low thud + inharmonic metal modes + short low noise impact, L/R detuned."""
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    def one(scale):
        y = thud(t, f0 * scale, f1 * scale, tau_pitch, tau_env, attack=attack, second=second) * low_amp
        y += metal_burst(t, [f * scale for f in modes_f], modes_a, modes_t, attack=attack * 0.8, phases=rng.uniform(0, TWO_PI, len(modes_f)), beat=beat)
        nb = band_noise(n, rng, noise_lo, noise_hi, p=3.0) * (1.0 - np.exp(-t / attack)) * np.exp(-t / noise_tau)
        return y + nb * noise_amp
    return one(0.994), one(1.006)

def tiny_servo_tick(st, t0, rng, f0, f1, pan, amp=1.0, sweep_dur=0.045, click_f=(2400.0, 3600.0), low_f=420.0):
    """Articulated small actuator tick: very short servo pitch blip + crisp metal click + tiny joint knock."""
    n = int(round(0.25 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f = f0 * (f1 / f0) ** (t / sweep_dur)
    ph = TWO_PI * np.cumsum(f) / SR + float(rng.uniform(0, TWO_PI))
    blip = (np.sin(ph) + 0.25 * np.sin(2.2 * ph + 0.4)) * (1.0 - np.exp(-t / 0.008)) * np.exp(-t / 0.028) * 0.11
    click = metal_burst(t, [click_f[0], click_f[1]], [0.13, 0.08], [0.020, 0.014], attack=0.0007, phases=rng.uniform(0, TWO_PI, 2))
    lowthud = thud(t, low_f + 50.0, low_f, 0.015, 0.025, 0.0010) * 0.07
    y = (blip + click + lowthud) * amp
    gl, gr = pan_gains(pan)
    add_st(st, t0, y * gl, y * gr)

# ----------------------------------------------------------------------------- front axle + rear wheel fold (ST_AXL)
def cue_front_axle_servo(stems, t0):
    """At 9.35 s: left front-axle servo sweep 430->1380 Hz + unlock latch snap + gear chatter."""
    st = stems[ST_AXL]
    rng = rng_for("front_axle_servo")
    servo_stereo(st, t0, rng_for("front_axle_servo:servo"), dur=0.85, f0=430.0, f1=1380.0, amp=0.20, pan=-0.32, attack=0.035, hold=0.50, tau=0.22, harmonics=6, tilt=0.80, flutter_hz=27.0, depth=0.09)
    def gear_env(t):
        return smoothstep(np.clip(t / 0.05, 0.0, 1.0)) * np.exp(-np.maximum(0.0, t - 0.45) / 0.25) * 0.9
    emit_noise(st, t0, 0.85, rng, 650.0, 2600.0, gear_env, pan=-0.32, gain=0.06, corr=0.22, p=3.0)
    n = int(round(0.35 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    latch = metal_burst(t, [820.0, 1420.0, 2380.0, 3450.0], [0.30, 0.20, 0.12, 0.07], [0.050, 0.042, 0.030, 0.020], attack=0.0012, phases=rng.uniform(0, TWO_PI, 4), beat=0.0012)
    latch += thud(t, 190.0, 140.0, 0.03, 0.05, 0.0015) * 0.18
    gl, gr = pan_gains(-0.32)
    add_st(st, t0, latch * gl, latch * gr)
    n2 = int(round(0.25 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    latch2 = metal_burst(t2, [1000.0, 1680.0, 2620.0], [0.15, 0.10, 0.06], [0.035, 0.028, 0.02], attack=0.0011, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.38, latch2, -0.26)

def cue_hydraulic_release_hiss(stems, t0):
    """At 9.52 s: front-axle hydraulic dump burst (wide two-stage hiss) + dump-valve thump/click + whistling pressure tail."""
    st = stems[ST_AXL]
    rng = rng_for("hydraulic_release_hiss")
    def hiss_env(t):
        return (1.0 - np.exp(-t / 0.025)) * (0.92 * np.exp(-t / 0.20) + 0.42 * np.exp(-np.maximum(0.0, t - 0.18) / 0.40))
    emit_noise(st, t0, 1.35, rng, 1100.0, 7000.0, hiss_env, pan=-0.25, gain=0.24, corr=0.18, p=4.0)
    def body_env(t):
        return (1.0 - np.exp(-t / 0.04)) * (0.80 * np.exp(-t / 0.16) + 0.30 * np.exp(-np.maximum(0.0, t - 0.15) / 0.35))
    emit_noise(st, t0, 1.2, rng, 250.0, 1200.0, body_env, pan=-0.25, gain=0.12, corr=0.30, p=3.0)
    n = int(round(0.5 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    dL = thud(t, 118.0 * 0.994, 62.0 * 0.994, 0.09, 0.12, 0.002, second=0.10) * 0.22
    dR = thud(t, 118.0 * 1.006, 62.0 * 1.006, 0.09, 0.12, 0.002, second=0.10) * 0.22
    click = metal_burst(t, [1200.0, 1900.0, 2850.0], [0.14, 0.09, 0.05], [0.025, 0.018, 0.014], attack=0.0012, phases=rng.uniform(0, TWO_PI, 3))
    gl, gr = pan_gains(-0.24)
    add_st(st, t0, (dL + click * 0.9) * gl, (dR + click * 0.9) * gr)
    nw = int(round(1.1 * SR))
    tw = np.arange(nw, dtype=np.float64) / SR
    f = 640.0 + (1000.0 - 640.0) * np.exp(-tw / 0.35)
    ph = TWO_PI * np.cumsum(f) / SR + 0.25 * np.sin(TWO_PI * 4.2 * tw)
    wv = np.sin(ph) * swell_env(tw, 0.08, 0.15, 0.45) * 0.085
    add_mono_pan(st, t0 + 0.02, wv, -0.22)

def cue_front_axle_lock(stems, t0):
    """At EVENTS time front_axle_lock (new schedule 11.45 s): heavy front-axle pin clunk (122->52 Hz thud + metal pin modes), rebound latch, servo settle."""
    st = stems[ST_AXL]
    rng = rng_for("front_axle_lock")
    L, R = clunk_ST(rng_for("front_axle_lock:main"), 0.75, 122.0, 52.0, 0.10, 0.22, 0.50, [370.0, 745.0, 1460.0, 2680.0], [0.22, 0.18, 0.12, 0.08], [0.18, 0.12, 0.09, 0.06], noise_amp=0.18, noise_lo=40.0, noise_hi=900.0, noise_tau=0.06, beat=0.004)
    gl, gr = pan_gains(-0.30)
    add_st(st, t0, L * gl, R * gr)
    n2 = int(round(0.4 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    reb = metal_burst(t2, [580.0, 1180.0, 1920.0], [0.16, 0.11, 0.07], [0.06, 0.045, 0.03], attack=0.0014, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.07, reb, -0.26)
    servo_stereo(st, t0 + 0.12, rng_for("front_axle_lock:settle"), dur=0.45, f0=760.0, f1=440.0, amp=0.09, pan=-0.26, attack=0.04, hold=0.18, tau=0.22, harmonics=4, tilt=0.90, flutter_hz=22.0, depth=0.05)

def cue_rear_slide_start(stems, t0):
    """At EVENTS time rear_slide_start (new schedule 11.20 s): rear roller-slide bed from t0 until 0.45 s after rear_fold_settled (new 13.55 s): pulsing 12 Hz whirr, metallic drag/scrape, roller bumps, 78->132 Hz motor tone."""
    st = stems[ST_AXL]
    rng = rng_for("rear_slide_bed")
    # EVENTS-driven bed length: the slide ends with the rear fold lock (13.55 s -> bed 11.20-14.00 s)
    dur = max(1.5, (event_time("rear_fold_settled") - t0) + 0.45)
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    env = smoothstep(np.clip(t / 0.15, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - (dur - 0.60)) / 0.60, 0.0, 1.0)))
    gl, gr = pan_gains(0.30)
    L, R = stereo_noise(n, rng, 220.0, 1700.0, p=3.0, corr=0.20)
    roll = 0.55 + 0.45 * np.sin(TWO_PI * 12.0 * t) ** 2
    add_st(st, t0, L * env * roll * gl * 0.12, R * env * roll * gr * 0.12)
    f = 132.0 - (132.0 - 78.0) * np.exp(-t / 1.0)
    ph = TWO_PI * np.cumsum(f) / SR + 0.2
    tone = (np.sin(ph) + 0.30 * np.sin(2.0 * ph + 0.5) + 0.12 * np.sin(3.0 * ph + 1.0)) * env * (0.85 + 0.15 * np.sin(TWO_PI * 12.0 * t))
    add_mono_pan(st, t0, tone * 0.13, -0.28)
    Ld, Rd = stereo_noise(n, rng, 500.0, 2200.0, p=3.0, corr=0.18)
    denv = smoothstep(np.clip(t / 0.25, 0.0, 1.0)) * env * (0.60 + 0.40 * np.maximum(0.0, np.sin(TWO_PI * 8.5 * t + 0.4)) ** 1.5)
    add_st(st, t0, Ld * denv * gl * 0.07, Rd * denv * gr * 0.07)
    fs = 390.0 + (520.0 - 390.0) * np.exp(-t / 1.2)
    phs = TWO_PI * np.cumsum(fs) / SR + 1.2
    wob = 0.65 + 0.35 * np.sin(TWO_PI * 17.0 * t + 0.3)
    scrape = (np.sin(phs) + 0.35 * np.sin(2.7 * phs + 0.6) + 0.18 * np.sin(4.1 * phs)) * wob * env * 0.09
    add_mono_pan(st, t0 + 0.03, scrape, -0.30)
    tg = t0 + 0.06
    i = 0
    while tg < t0 + dur - 0.30:
        nb = int(round(0.12 * SR))
        tb = np.arange(nb, dtype=np.float64) / SR
        kt = thud(tb, 112.0 + (i % 2) * 8.0, 88.0, 0.02, 0.04, 0.0015) * 0.09
        tick = metal_burst(tb, [1650.0, 2450.0], [0.06, 0.04], [0.025, 0.018], attack=0.0010, phases=[0.2 * i, 0.5 * i])
        p = 0.30 + (0.08 if i % 2 == 0 else -0.06)
        add_mono_pan(st, tg, (kt + tick) * 0.70, p)
        tg += 1.0 / 12.0 + float(rng.uniform(-0.004, 0.004))
        i += 1
    nb = int(round(0.35 * SR))
    tb = np.arange(nb, dtype=np.float64) / SR
    eng = thud(tb, 235.0, 170.0, 0.03, 0.06, 0.0015, second=0.12) * 0.20 + metal_burst(tb, [900.0, 1500.0, 2300.0], [0.12, 0.08, 0.05], [0.05, 0.038, 0.028], attack=0.0013, phases=rng.uniform(0, TWO_PI, 3))
    gl2, gr2 = pan_gains(0.28)
    add_st(st, t0, eng * gl2, eng * gr2)

def cue_rear_lock_pin_a(stems, t0):
    """At EVENTS time rear_lock_pin_a (new schedule 12.60 s): rear fold pin clack pair (0 and +48 ms, right +0.28/+0.36) + small seat clack; layered over slide bed."""
    st = stems[ST_AXL]
    rng = rng_for("rear_lock_pin_a")
    n = int(round(0.7 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    p1 = metal_burst(t, [760.0, 1320.0, 2140.0, 3200.0], [0.30, 0.20, 0.13, 0.08], [0.060, 0.050, 0.035, 0.025], attack=0.0012, phases=rng.uniform(0, TWO_PI, 4), beat=0.0015)
    p1 += thud(t, 170.0, 120.0, 0.025, 0.06, 0.0015) * 0.18
    gl, gr = pan_gains(0.28)
    add_st(st, t0, p1 * gl, p1 * gr)
    n2 = int(round(0.6 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    p2 = metal_burst(t2, [690.0, 1180.0, 1980.0, 2900.0], [0.26, 0.18, 0.11, 0.07], [0.055, 0.045, 0.030, 0.020], attack=0.0011, phases=rng.uniform(0, TWO_PI, 4), beat=0.0015)
    p2 += thud(t2, 150.0, 105.0, 0.025, 0.05, 0.0015) * 0.15
    g2 = pan_gains(0.36)
    add_st(st, t0 + 0.048, p2 * g2[0], p2 * g2[1])
    n3 = int(round(0.25 * SR))
    t3 = np.arange(n3, dtype=np.float64) / SR
    p3 = metal_burst(t3, [930.0, 1520.0, 2450.0], [0.11, 0.07, 0.04], [0.03, 0.022, 0.016], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.20, p3, 0.31)

def cue_rear_fold_settled(stems, t0):
    """At EVENTS time rear_fold_settled (new schedule 13.55 s): rear fold lock clunk pair (t0 and t0+0.09, right +0.32/+0.42) + slide-end down-whirr residue."""
    st = stems[ST_AXL]
    rng = rng_for("rear_fold_settled")
    L, R = clunk_ST(rng_for("rear_fold_settled:a"), 0.9, 105.0, 50.0, 0.11, 0.20, 0.42, [410.0, 820.0, 1540.0, 2600.0], [0.22, 0.16, 0.10, 0.07], [0.18, 0.13, 0.09, 0.06], noise_amp=0.16, noise_lo=40.0, noise_hi=900.0, noise_tau=0.06, beat=0.004)
    gl, gr = pan_gains(0.32)
    add_st(st, t0, L * gl, R * gr)
    L2, R2 = clunk_ST(rng_for("rear_fold_settled:b"), 0.7, 92.0, 46.0, 0.10, 0.18, 0.28, [330.0, 670.0, 1240.0], [0.18, 0.12, 0.08], [0.15, 0.11, 0.07], noise_amp=0.13, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.004)
    g2 = pan_gains(0.42)
    add_st(st, t0 + 0.09, L2 * g2[0], R2 * g2[1])
    n = int(round(0.55 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f = 150.0 - (150.0 - 95.0) * smoothstep(np.clip(t / 0.45, 0.0, 1.0))
    ph = TWO_PI * np.cumsum(f) / SR + 0.4
    endwh = (np.sin(ph) + 0.3 * np.sin(2.0 * ph + 0.5)) * smoothstep(np.clip(t / 0.05, 0.0, 1.0)) * np.exp(-t / 0.18) * 0.10
    add_mono_pan(st, t0 + 0.06, endwh, 0.30)

# ----------------------------------------------------------------------------- frame locks / cab / shoulder / head / legs (ST_FRM)
def cue_chest_hinge_unlock(stems, t0):
    """At EVENTS time chest_hinge_unlock (new schedule 12.50 s): chest window hinge release snap + short creak + servo tone (680->1120 Hz), centre with slight right bias."""
    st = stems[ST_FRM]
    rng = rng_for("chest_hinge_unlock")
    n = int(round(0.5 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    hinge = metal_burst(t, [610.0, 1120.0, 1900.0, 2850.0], [0.22, 0.15, 0.10, 0.06], [0.050, 0.045, 0.035, 0.025], attack=0.0012, phases=rng.uniform(0, TWO_PI, 4), beat=0.0015)
    hinge += thud(t, 250.0, 190.0, 0.04, 0.06, 0.0015) * 0.12
    f = 240.0 - 60.0 * (1.0 - np.exp(-t / 0.25))
    ph = TWO_PI * np.cumsum(f) / SR + 0.3
    wob = 0.70 + 0.30 * np.sin(TWO_PI * 23.0 * t + 0.4)
    cr = (np.sin(ph) + 0.3 * np.sin(2.4 * ph + 0.7)) * wob * swell_env(t, 0.03, 0.09, 0.16) * 0.10
    gl, gr = pan_gains(0.10)
    add_st(st, t0, (hinge + cr) * gl, (hinge + cr) * gr)
    servo_stereo(st, t0 + 0.04, rng_for("chest_hinge_unlock:servo"), dur=0.5, f0=680.0, f1=1120.0, amp=0.13, pan=0.10, attack=0.04, hold=0.26, tau=0.18, harmonics=5, tilt=0.90, flutter_hz=24.0, depth=0.06)
    n2 = int(round(0.2 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    tk = metal_burst(t2, [1250.0, 1950.0, 3050.0], [0.10, 0.06, 0.04], [0.03, 0.022, 0.016], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.30, tk, 0.12)

def cue_cab_hydraulic_lift(stems, t0):
    """At EVENTS time cab_hydraulic_lift (new schedule 13.25 s): cab hydraulic lift bed until 0.30 s after cab_lift_lock (18.35 s): 45 Hz motor + 5 Hz stroke throb + chain ratchet ticks (right +0.20); surge at onset."""
    st = stems[ST_FRM]
    rng = rng_for("cab_lift_bed")
    # EVENTS-driven bed length: lift bed runs to the lift lock (13.25 -> 18.65 s)
    lock_t = event_time("cab_lift_lock")
    dur = max(2.5, (lock_t - t0) + 0.30)
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    env = smoothstep(np.clip(t / 0.35, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - (dur - 0.45)) / 0.45, 0.0, 1.0)))
    stroke = 0.75 + 0.25 * np.sin(TWO_PI * 5.0 * t + 0.2)
    def hum_ch(b, ph0):
        ph = TWO_PI * np.cumsum(b * (1.0 + 0.04 * np.sin(TWO_PI * 0.7 * t + ph0))) / SR + ph0
        w = np.sin(ph) + 0.45 * np.sin(2.0 * ph + 0.5 * ph0 + 0.5) + 0.22 * np.sin(3.0 * ph + 0.7) + 0.11 * np.sin(4.0 * ph + 1.1)
        return w / math.sqrt(0.5 * (1.0 + 0.45 ** 2 + 0.22 ** 2 + 0.11 ** 2))
    mgl, mgr = pan_gains(-0.20)
    add_st(st, t0, env * stroke * hum_ch(45.0, 0.15) * mgl * 0.17, env * stroke * hum_ch(45.4, 1.2) * mgr * 0.17)
    L, R = stereo_noise(n, rng, 35.0, 220.0, p=4.0, corr=0.35)
    add_st(st, t0, env * stroke * L * mgl * 0.10, env * stroke * R * mgr * 0.10)
    tg = t0 + 0.02
    while tg < lock_t - 0.10:
        nb = int(round(0.22 * SR))
        tb = np.arange(nb, dtype=np.float64) / SR
        pth = thud(tb, 56.0, 38.0, 0.05, 0.09, 0.004, second=0.25) * 0.15 + band_noise(nb, rng, 35.0, 160.0, p=3.0) * decay_env(tb, 0.003, 0.04) * 0.06
        pos = min(max(int(round((tg - t0) * SR)), 0), n - 1)
        penv = float(env[pos]) * float(stroke[pos])
        add_st(st, tg, pth * mgl * penv, pth * mgr * penv)
        tg += 0.2 + float(rng.uniform(-0.01, 0.01))
    nb = int(round(0.45 * SR))
    tb = np.arange(nb, dtype=np.float64) / SR
    surge = thud(tb, 70.0, 44.0, 0.10, 0.18, 0.003, second=0.15) * 0.28 + metal_burst(tb, [420.0, 780.0, 1320.0], [0.12, 0.08, 0.05], [0.06, 0.05, 0.035], attack=0.0015, phases=rng.uniform(0, TWO_PI, 3)) * 0.9
    add_st(st, t0, surge * mgl, surge * mgr)
    # chain ratchet ticks: right side +0.20, gently accelerating, growing amplification
    tg = t0 + 0.12
    i = 0
    span = max(lock_t - t0, 1e-3)
    while tg < lock_t - 0.08:
        frac = (tg - t0) / span
        interval = 0.135 - 0.02 * frac
        amp_i = 0.09 + 0.10 * frac
        nb2 = int(round(0.07 * SR))
        t2 = np.arange(nb2, dtype=np.float64) / SR
        tick = metal_burst(t2, [2300.0, 3650.0, 5200.0], [0.18, 0.12, 0.07], [0.012, 0.009, 0.006], attack=0.0008, phases=rng.uniform(0, TWO_PI, 3))
        tick += thud(t2, 420.0, 310.0, 0.015, 0.025, 0.001) * 0.16
        p = pan_gains(0.20 + float(rng.uniform(-0.03, 0.03)))
        add_st(st, tg, tick * amp_i * p[0], tick * amp_i * p[1])
        tg += interval + float(rng.uniform(-0.004, 0.004))
        i += 1

def cue_hood_grille_creak(stems, t0):
    """At 15.60 s: stick-slip structural metal groan (185->132 Hz + inharmonic 2.32x/3.71x/5.1x) + scrape noise + two servo clicks."""
    st = stems[ST_FRM]
    rng = rng_for("hood_grille_creak")
    dur = 0.95
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f = 132.0 + (185.0 - 132.0) * np.exp(-t / 0.65)
    ph = TWO_PI * np.cumsum(f) / SR + 0.3
    base = np.sin(ph) + 0.45 * np.sin(2.32 * ph + 0.8) + 0.25 * np.sin(3.71 * ph + 1.6) + 0.12 * np.sin(5.1 * ph)
    burst = 0.58 + 0.42 * np.maximum(0.0, np.sin(TWO_PI * 39.0 * t + 0.3)) ** 1.5 * (0.65 + 0.35 * np.sin(TWO_PI * 5.5 * t + 1.0))
    y = base * burst * swell_env(t, 0.06, 0.28, 0.32) * 0.24
    gl, gr = pan_gains(0.20)
    add_st(st, t0, y * gl, y * gr)
    def nenv(t):
        return smoothstep(np.clip(t / 0.08, 0.0, 1.0)) * np.exp(-np.maximum(0.0, t - 0.25) / 0.30) * (0.65 + 0.35 * np.sin(TWO_PI * 37.0 * t + 0.3))
    emit_noise(st, t0, 0.9, rng, 700.0, 1800.0, nenv, pan=0.20, gain=0.08, corr=0.20, p=3.0)
    for k, (dt, freqs, am, pn) in enumerate([(0.09, [2400.0, 3550.0, 5000.0], 0.14, 0.22), (0.18, [2100.0, 3210.0, 4700.0], 0.10, 0.16)]):
        nb = int(round(0.15 * SR))
        tb = np.arange(nb, dtype=np.float64) / SR
        c = metal_burst(tb, freqs, [0.23, 0.15, 0.09], [0.018, 0.013, 0.009], attack=0.0008, phases=rng.uniform(0, TWO_PI, 3))
        c += thud(tb, 380.0, 260.0, 0.02, 0.035, 0.0010) * 0.12
        gp = pan_gains(pn)
        add_st(st, t0 + dt, c * am * gp[0], c * am * gp[1])

def cue_hood_grille_lock(stems, t0):
    """At EVENTS time hood_grille_lock (new schedule 18.40 s): heavy hood/grille clunk (116->48 Hz + 390/780/1325/2350 modes) + bolt-seat chunk at +80 ms; slightly right."""
    st = stems[ST_FRM]
    rng = rng_for("hood_grille_lock")
    L, R = clunk_ST(rng_for("hood_grille_lock:main"), 0.85, 116.0, 48.0, 0.11, 0.24, 0.48, [390.0, 780.0, 1325.0, 2350.0], [0.24, 0.18, 0.11, 0.07], [0.20, 0.14, 0.10, 0.07], noise_amp=0.18, noise_lo=40.0, noise_hi=900.0, noise_tau=0.06, beat=0.004)
    gl, gr = pan_gains(0.20)
    add_st(st, t0, L * gl, R * gr)
    n = int(round(0.45 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    bolt = metal_burst(t, [1150.0, 1850.0, 2950.0, 4300.0], [0.22, 0.14, 0.08, 0.05], [0.050, 0.040, 0.030, 0.020], attack=0.0012, phases=rng.uniform(0, TWO_PI, 4), beat=0.0012)
    bolt += thud(t, 190.0, 120.0, 0.02, 0.05, 0.0015) * 0.14
    gb = pan_gains(0.25)
    add_st(st, t0 + 0.08, bolt * gb[0], bolt * gb[1])

def cue_cab_lift_lock(stems, t0):
    """At 18.35 s: deep cab-lift seat thud (95->38 Hz, long 0.32 s decay, low 140/265/470/860 ring) + hydraulic puff + latch click; slightly left."""
    st = stems[ST_FRM]
    rng = rng_for("cab_lift_lock")
    L, R = clunk_ST(rng_for("cab_lift_lock:main"), 0.95, 95.0, 38.0, 0.13, 0.32, 0.55, [140.0, 265.0, 470.0, 860.0], [0.16, 0.14, 0.10, 0.07], [0.45, 0.35, 0.28, 0.18], noise_amp=0.16, noise_lo=30.0, noise_hi=500.0, noise_tau=0.10, beat=0.003)
    gl, gr = pan_gains(-0.18)
    add_st(st, t0, L * gl, R * gr)
    def puff(t):
        return smoothstep(np.clip(t / 0.05, 0.0, 1.0)) * np.exp(-np.maximum(0.0, t - 0.08) / 0.30) * 0.9
    emit_noise(st, t0 + 0.05, 0.9, rng, 800.0, 4500.0, puff, pan=-0.12, gain=0.14, corr=0.22)
    n2 = int(round(0.25 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    latch = metal_burst(t2, [950.0, 1500.0, 2300.0], [0.15, 0.10, 0.06], [0.035, 0.028, 0.02], attack=0.0011, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.08, latch, -0.15)

def cue_shoulder_servo(stems, t0):
    """At 15.90 s: bilateral shoulder servo unfold: left whine 470->1120 Hz, right whine 640->1450 Hz (+0.10 s), gear chatter, engagement ticks."""
    st = stems[ST_FRM]
    rng = rng_for("shoulder_servo")
    servo_stereo(st, t0, rng_for("shoulder_servo:L"), dur=1.10, f0=470.0, f1=1120.0, amp=0.18, pan=-0.50, attack=0.06, hold=0.60, tau=0.28, harmonics=6, tilt=0.85, flutter_hz=26.0, depth=0.08)
    servo_stereo(st, t0 + 0.10, rng_for("shoulder_servo:R"), dur=0.95, f0=640.0, f1=1450.0, amp=0.18, pan=0.50, attack=0.06, hold=0.55, tau=0.26, harmonics=6, tilt=0.85, flutter_hz=23.0, depth=0.09)
    def gear_env(t):
        return smoothstep(np.clip(t / 0.08, 0.0, 1.0)) * np.exp(-np.maximum(0.0, t - 0.55) / 0.30) * 0.9
    emit_noise(st, t0, 1.20, rng_for("shoulder_servo:gearL"), 650.0, 2800.0, gear_env, pan=-0.45, gain=0.05, corr=0.18, p=3.0)
    emit_noise(st, t0 + 0.10, 1.10, rng_for("shoulder_servo:gearR"), 650.0, 2800.0, gear_env, pan=0.45, gain=0.05, corr=0.18, p=3.0)
    nb = int(round(0.2 * SR))
    tb = np.arange(nb, dtype=np.float64) / SR
    cl = metal_burst(tb, [1850.0, 2800.0, 3900.0], [0.16, 0.10, 0.06], [0.025, 0.020, 0.014], attack=0.0008, phases=rng.uniform(0, TWO_PI, 3)) + thud(tb, 210.0, 160.0, 0.02, 0.04, 0.0010) * 0.10
    add_mono_pan(st, t0, cl, -0.45)
    add_mono_pan(st, t0 + 0.10, cl * 0.85, 0.45)
    for off, pn in [(0.55, -0.40), (0.62, 0.40)]:
        nb2 = int(round(0.12 * SR))
        t2 = np.arange(nb2, dtype=np.float64) / SR
        tk = metal_burst(t2, [1550.0, 2350.0, 3300.0], [0.10, 0.06, 0.04], [0.022, 0.016, 0.012], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3))
        add_mono_pan(st, t0 + off, tk, pn)

def cue_shoulder_lock(stems, t0):
    """At EVENTS time shoulder_lock (new schedule 19.05 s): bilateral shoulder clunk pair (left at t0 @ -0.45, right at +60 ms @ +0.45) + chrome ring ping + stereo echo."""
    st = stems[ST_FRM]
    rng = rng_for("shoulder_lock")
    L, R = clunk_ST(rng_for("shoulder_lock:L"), 0.8, 110.0, 60.0, 0.10, 0.16, 0.34, [440.0, 880.0, 1550.0, 2450.0], [0.22, 0.16, 0.10, 0.06], [0.16, 0.12, 0.08, 0.05], noise_amp=0.14, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.005)
    gl, gr = pan_gains(-0.45)
    add_st(st, t0, L * gl, R * gr)
    L2, R2 = clunk_ST(rng_for("shoulder_lock:R"), 0.8, 106.0, 57.0, 0.10, 0.16, 0.30, [430.0, 850.0, 1480.0, 2380.0], [0.20, 0.14, 0.09, 0.05], [0.16, 0.12, 0.08, 0.05], noise_amp=0.13, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.005)
    g2 = pan_gains(0.45)
    add_st(st, t0 + 0.06, L2 * g2[0], R2 * g2[1])
    n = int(round(0.9 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    ring = metal_burst(t, [2650.0, 3900.0, 5300.0, 7100.0], [0.20, 0.14, 0.09, 0.05], [0.36, 0.25, 0.16, 0.10], attack=0.0015, phases=rng.uniform(0, TWO_PI, 4), beat=0.0020)
    g3 = pan_gains(-0.05)
    add_st(st, t0 + 0.02, ring * g3[0], ring * g3[1])
    g4 = pan_gains(0.20)
    add_st(st, t0 + 0.16, ring * 0.35 * g4[0], ring * 0.35 * g4[1])

def cue_arm_elbow_lock(stems, t0):
    """At EVENTS time arm_elbow_lock (new schedule 19.50 s): two elbow locks (left at t0 -0.38, right at +40 ms +0.38) + pneumatic puff + small latch tick."""
    st = stems[ST_FRM]
    rng = rng_for("arm_elbow_lock")
    L, R = clunk_ST(rng_for("arm_elbow_lock:L"), 0.8, 125.0, 70.0, 0.09, 0.13, 0.30, [520.0, 1040.0, 1880.0], [0.20, 0.14, 0.08], [0.13, 0.10, 0.07], noise_amp=0.14, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.004)
    gl, gr = pan_gains(-0.38)
    add_st(st, t0, L * gl, R * gr)
    L2, R2 = clunk_ST(rng_for("arm_elbow_lock:R"), 0.8, 121.0, 67.0, 0.09, 0.13, 0.28, [505.0, 1010.0, 1820.0], [0.19, 0.13, 0.08], [0.13, 0.10, 0.07], noise_amp=0.13, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.004)
    g2 = pan_gains(0.38)
    add_st(st, t0 + 0.04, L2 * g2[0], R2 * g2[1])
    def puff(t):
        return smoothstep(np.clip(t / 0.07, 0.0, 1.0)) * np.exp(-np.maximum(0.0, t - 0.10) / 0.22) * 0.9
    emit_noise(st, t0 + 0.03, 0.8, rng_for("arm_elbow_lock:puff"), 860.0, 4300.0, puff, pan=0.0, gain=0.15, corr=0.15, p=4.0)
    n2 = int(round(0.22 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    latch = metal_burst(t2, [900.0, 1450.0, 2250.0], [0.13, 0.08, 0.05], [0.03, 0.022, 0.016], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.18, latch, 0.10)

def cue_hand_release(stems, t0):
    """At EVENTS time hand_release (new schedule 19.80 s): eight articulated hand/finger servo ticks alternating left/right (-0.45...+0.45) over 330 ms."""
    st = stems[ST_FRM]
    offsets = [0.0, 0.045, 0.095, 0.140, 0.185, 0.235, 0.285, 0.330]
    pans = [-0.45, 0.45, -0.40, 0.40, -0.35, 0.35, -0.20, 0.20]
    for j, (off, pn) in enumerate(zip(offsets, pans)):
        rng = rng_for(f"hand_release_tick_{j}")
        f0 = 1650.0 + 60.0 * (j % 4) + float(rng.uniform(-20.0, 20.0))
        f1 = f0 * 1.35
        tiny_servo_tick(st, t0 + off, rng, f0, f1, pn, amp=2.10 + 0.20 * (j % 2), sweep_dur=0.050, click_f=(2350.0 + 90.0 * (j % 4), 3450.0 + 70.0 * (j % 3)), low_f=390.0 + 15.0 * (j % 4))

def cue_head_extract_servo(stems, t0):
    """At EVENTS time head_extract_servo (new schedule 18.45 s): precision head servo whine 930->1880 Hz, hydraulic hiss, precise onset tick; centre-right +0.12."""
    st = stems[ST_FRM]
    rng = rng_for("head_extract_servo")
    servo_stereo(st, t0, rng_for("head_extract_servo:servo"), dur=0.95, f0=930.0, f1=1880.0, amp=0.20, pan=0.12, attack=0.05, hold=0.55, tau=0.30, harmonics=5, tilt=0.78, flutter_hz=30.0, depth=0.07)
    def hiss_env(t):
        return smoothstep(np.clip(t / 0.08, 0.0, 1.0)) * np.exp(-np.maximum(0.0, t - 0.15) / 0.32) * 0.9
    emit_noise(st, t0 + 0.02, 1.0, rng_for("head_extract_servo:hiss"), 1500.0, 6000.0, hiss_env, pan=0.12, gain=0.14, corr=0.18, p=4.0)
    n = int(round(0.25 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    tick = metal_burst(t, [2800.0, 4200.0, 5600.0], [0.14, 0.09, 0.05], [0.022, 0.016, 0.012], attack=0.0008, phases=rng.uniform(0, TWO_PI, 3)) + thud(t, 270.0, 200.0, 0.02, 0.04, 0.0010) * 0.09
    gl, gr = pan_gains(0.12)
    add_st(st, t0, tick * gl, tick * gr)
    n2 = int(round(0.14 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    tick2 = metal_burst(t2, [1900.0, 2900.0, 4100.0], [0.10, 0.06, 0.04], [0.025, 0.018, 0.014], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.45, tick2, 0.16)

def cue_head_lock(stems, t0):
    """At 21.30 s: two-piece head seat lock (centre-right +0.10 primary, second piece +0.035 @ +0.20) with metal ring; centre-right."""
    st = stems[ST_FRM]
    rng = rng_for("head_lock")
    L, R = clunk_ST(rng_for("head_lock:a"), 0.8, 128.0, 70.0, 0.10, 0.15, 0.32, [470.0, 910.0, 1620.0, 2600.0], [0.22, 0.16, 0.10, 0.06], [0.16, 0.12, 0.08, 0.05], noise_amp=0.14, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.004)
    gl, gr = pan_gains(0.10)
    add_st(st, t0, L * gl, R * gr)
    L2, R2 = clunk_ST(rng_for("head_lock:b"), 0.7, 121.0, 66.0, 0.10, 0.14, 0.24, [450.0, 875.0, 1560.0, 2500.0], [0.18, 0.13, 0.08, 0.05], [0.15, 0.11, 0.08, 0.05], noise_amp=0.12, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.004)
    g2 = pan_gains(0.20)
    add_st(st, t0 + 0.035, L2 * g2[0], R2 * g2[1])

# ----------------------------------------------------------------------------- legs, wheel pods, feet, stance, low exhale (ST_FRM + ST_FT)
def cue_leg_frame_servo(stems, t0):
    """At 16.85 s: low geared leg-chassis servo drive 98->196 Hz + 7 ratchet ticks (from +80 ms) + engage click; slightly left."""
    st = stems[ST_FRM]
    rng = rng_for("leg_frame_servo")
    servo_stereo(st, t0, rng_for("leg_frame_servo:servo"), dur=0.85, f0=98.0, f1=196.0, amp=0.18, pan=-0.22, attack=0.05, hold=0.48, tau=0.24, harmonics=6, tilt=0.95, flutter_hz=18.0, depth=0.09)
    n = int(round(0.3 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    eng = metal_burst(t, [780.0, 1220.0, 1850.0, 2700.0], [0.20, 0.12, 0.07, 0.04], [0.040, 0.030, 0.020, 0.014], attack=0.0012, phases=rng.uniform(0, TWO_PI, 4)) + thud(t, 200.0, 150.0, 0.04, 0.06, 0.0015) * 0.14
    gl, gr = pan_gains(-0.22)
    add_st(st, t0, eng * gl, eng * gr)
    tg = t0 + 0.08
    i = 0
    while tg < t0 + 0.68:
        nb = int(round(0.10 * SR))
        tb = np.arange(nb, dtype=np.float64) / SR
        tick = metal_burst(tb, [1900.0, 3000.0, 4300.0], [0.17, 0.11, 0.06], [0.016, 0.012, 0.008], attack=0.0008, phases=rng.uniform(0, TWO_PI, 3))
        tick += thud(tb, 520.0, 390.0, 0.015, 0.025, 0.0010) * 0.12
        a = 0.10 + 0.06 * (i / 7.0)
        p = pan_gains(-0.20 + float(rng.uniform(-0.03, 0.03)))
        add_st(st, tg, tick * a * p[0], tick * a * p[1])
        tg += 0.075 + float(rng.uniform(-0.004, 0.004))
        i += 1

def cue_knee_lock(stems, t0):
    """At 20.80 s: bilateral knee assembly clunks (left @ 20.80 -0.36, right @ 20.84 +0.36) + small servo settle down-whirr."""
    st = stems[ST_FRM]
    rng = rng_for("knee_lock")
    L, R = clunk_ST(rng_for("knee_lock:L"), 0.8, 116.0, 64.0, 0.10, 0.14, 0.30, [420.0, 790.0, 1370.0, 2200.0], [0.20, 0.14, 0.09, 0.06], [0.14, 0.11, 0.08, 0.06], noise_amp=0.14, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.004)
    gl, gr = pan_gains(-0.36)
    add_st(st, t0, L * gl, R * gr)
    L2, R2 = clunk_ST(rng_for("knee_lock:R"), 0.8, 112.0, 61.0, 0.10, 0.14, 0.28, [410.0, 770.0, 1330.0, 2140.0], [0.19, 0.13, 0.08, 0.06], [0.14, 0.11, 0.08, 0.06], noise_amp=0.13, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.004)
    g2 = pan_gains(0.36)
    add_st(st, t0 + 0.04, L2 * g2[0], R2 * g2[1])
    servo_stereo(st, t0 + 0.08, rng_for("knee_lock:settleL"), dur=0.35, f0=390.0, f1=270.0, amp=0.07, pan=-0.34, attack=0.04, hold=0.14, tau=0.18, harmonics=4, tilt=0.9, flutter_hz=20.0, depth=0.06)
    servo_stereo(st, t0 + 0.12, rng_for("knee_lock:settleR"), dur=0.35, f0=410.0, f1=285.0, amp=0.07, pan=0.34, attack=0.04, hold=0.14, tau=0.18, harmonics=4, tilt=0.9, flutter_hz=20.0, depth=0.06)

def cue_shin_lock(stems, t0):
    """At 21.60 s: bilateral shin/greave snap pair (crisp 1.05-5.9 kHz metal modes + low 190->120 thud), left @ 21.60, right @ +62 ms."""
    st = stems[ST_FRM]
    rng = rng_for("shin_lock")
    n = int(round(0.5 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    snap = metal_burst(t, [1050.0, 1880.0, 3100.0, 4450.0, 5900.0], [0.26, 0.18, 0.11, 0.07, 0.04], [0.075, 0.055, 0.040, 0.030, 0.020], attack=0.0009, phases=rng.uniform(0, TWO_PI, 5), beat=0.0020)
    snap += thud(t, 190.0, 120.0, 0.03, 0.06, 0.0015) * 0.14
    gl, gr = pan_gains(-0.32)
    add_st(st, t0, snap * gl, snap * gr)
    n2 = int(round(0.5 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    snap2 = metal_burst(t2, [1000.0, 1800.0, 2960.0, 4280.0, 5700.0], [0.24, 0.17, 0.10, 0.065, 0.04], [0.075, 0.055, 0.040, 0.030, 0.020], attack=0.0009, phases=rng.uniform(0, TWO_PI, 5), beat=0.0020)
    snap2 += thud(t2, 184.0, 117.0, 0.03, 0.06, 0.0015) * 0.13
    g2 = pan_gains(0.32)
    add_st(st, t0 + 0.062, snap2 * g2[0], snap2 * g2[1])
    n3 = int(round(0.3 * SR))
    t3 = np.arange(n3, dtype=np.float64) / SR
    s3 = metal_burst(t3, [1400.0, 2400.0, 3800.0], [0.11, 0.07, 0.04], [0.04, 0.03, 0.02], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.15, s3 * 0.8, 0.10)

def cue_rear_wheel_pod_lock(stems, t0):
    """At EVENTS time rear_wheel_pod_lock (new schedule 24.05 s): twin rear wheel-pod locks (left at t0 -0.30, right at +60 ms +0.30) + low metallic ring (210/430/880 Hz)."""
    st = stems[ST_FRM]
    rng = rng_for("rear_wheel_pod_lock")
    L, R = clunk_ST(rng_for("rear_wheel_pod_lock:L"), 0.9, 105.0, 55.0, 0.11, 0.18, 0.32, [330.0, 650.0, 1180.0, 1960.0, 2900.0], [0.22, 0.15, 0.09, 0.06, 0.04], [0.18, 0.14, 0.10, 0.07, 0.05], noise_amp=0.14, noise_lo=40.0, noise_hi=800.0, noise_tau=0.06, beat=0.004)
    gl, gr = pan_gains(-0.30)
    add_st(st, t0, L * gl, R * gr)
    L2, R2 = clunk_ST(rng_for("rear_wheel_pod_lock:R"), 0.9, 101.0, 52.0, 0.11, 0.18, 0.30, [320.0, 635.0, 1150.0, 1900.0, 2820.0], [0.21, 0.14, 0.09, 0.06, 0.04], [0.18, 0.14, 0.10, 0.07, 0.05], noise_amp=0.13, noise_lo=40.0, noise_hi=800.0, noise_tau=0.06, beat=0.004)
    g2 = pan_gains(0.30)
    add_st(st, t0 + 0.06, L2 * g2[0], R2 * g2[1])
    nr = int(round(1.1 * SR))
    tr = np.arange(nr, dtype=np.float64) / SR
    phases = rng.uniform(0, TWO_PI, 3)
    ringL = metal_burst(tr, [210.0 * 0.997, 430.0 * 1.003, 880.0 * 0.995], [0.14, 0.11, 0.07], [0.55, 0.45, 0.35], attack=0.03, phases=phases, beat=0.004)
    ringR = metal_burst(tr, [210.0 * 1.003, 430.0 * 0.997, 880.0 * 1.005], [0.14, 0.11, 0.07], [0.55, 0.45, 0.35], attack=0.03, phases=phases[::-1], beat=0.004)
    gr0, gr1 = pan_gains(0.0)
    add_st(st, t0 + 0.05, ringL * gr0 * 0.9, ringR * gr1 * 0.9)

def cue_front_wheel_pod_lock(stems, t0):
    """At EVENTS time front_wheel_pod_lock (22.55 s): front wheel-pod hub lock ping (1.72-6.5 kHz modes + latch thunk), slightly left, right echo + wheel settle servo."""
    st = stems[ST_FRM]
    rng = rng_for("front_wheel_pod_lock")
    n = int(round(0.9 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    hub = metal_burst(t, [1720.0, 2590.0, 3810.0, 5200.0, 6500.0], [0.26, 0.18, 0.12, 0.07, 0.04], [0.26, 0.18, 0.12, 0.08, 0.05], attack=0.0012, phases=rng.uniform(0, TWO_PI, 5), beat=0.0018)
    hub += thud(t, 155.0, 92.0, 0.04, 0.08, 0.0016, second=0.12) * 0.24
    gl, gr = pan_gains(-0.14)
    add_st(st, t0, hub * gl, hub * gr)
    gr2, gg2 = pan_gains(0.12)
    add_st(st, t0 + 0.08, hub * 0.42 * gr2, hub * 0.42 * gg2)
    servo_stereo(st, t0 + 0.08, rng_for("front_wheel_pod_lock:spin"), dur=0.35, f0=540.0, f1=340.0, amp=0.08, pan=-0.10, attack=0.04, hold=0.14, tau=0.18, harmonics=4, tilt=0.9, flutter_hz=24.0, depth=0.07)
    n2 = int(round(0.2 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    tick = metal_burst(t2, [2420.0, 3600.0, 5100.0], [0.11, 0.07, 0.04], [0.035, 0.025, 0.018], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.16, tick, -0.10)

def footfall(stems, t0, side, rng, f0, f1, strength=1.0, tau_env=0.30):
    """Heavy footfall: swept low thud + sub body + decorrelated impact noise + metal ring + hydraulic servo settle + clamp + puff."""
    st = stems[ST_FT]
    pan = -0.38 if side == "L" else 0.38
    dur = 1.35
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    gl, gr = pan_gains(pan)
    thL = thud(t, f0 * 0.994, f1 * 0.994, 0.12, tau_env, 0.0018, second=0.16) * 0.55 * strength
    thR = thud(t, f0 * 1.006, f1 * 1.006, 0.12, tau_env, 0.0018, second=0.16) * 0.55 * strength
    add_st(st, t0, thL * gl, thR * gr)
    add_mono_pan(st, t0, thud(t, 67.0, 39.0, 0.16, 0.45, 0.003, second=0.0) * 0.16 * strength, pan * 0.5)
    e_imp = (1.0 - np.exp(-t / 0.002)) * np.exp(-t / 0.07)
    Li, Ri = stereo_noise(n, rng, 35.0, 700.0, p=3.0, corr=0.22)
    add_st(st, t0, Li * e_imp * gl * 0.22 * strength, Ri * e_imp * gr * 0.22 * strength)
    e_hi = (1.0 - np.exp(-t / 0.0015)) * np.exp(-t / 0.035)
    Lh, Rh = stereo_noise(n, rng, 450.0, 2600.0, p=3.0, corr=0.10)
    add_st(st, t0, Lh * e_hi * gl * 0.10 * strength, Rh * e_hi * gr * 0.10 * strength)
    nr = int(round(1.0 * SR))
    tr = np.arange(nr, dtype=np.float64) / SR
    phases = rng.uniform(0, TWO_PI, 5)
    ringL = metal_burst(tr, [180.0 * 0.99, 310.0 * 1.01, 520.0 * 0.99, 880.0 * 1.01, 1450.0 * 1.02], [0.14, 0.11, 0.09, 0.06, 0.05], [0.40, 0.30, 0.23, 0.16, 0.10], attack=0.012, phases=phases, beat=0.004) * 0.9 * strength
    ringR = metal_burst(tr, [180.0 * 1.01, 310.0 * 0.99, 520.0 * 1.01, 880.0 * 0.99, 1450.0 * 0.98], [0.14, 0.11, 0.09, 0.06, 0.05], [0.40, 0.30, 0.23, 0.16, 0.10], attack=0.012, phases=phases[::-1], beat=0.004) * 0.9 * strength
    gri0, gri1 = pan_gains(pan * 0.5)
    add_st(st, t0 + 0.045, ringL * gri0, ringR * gri1)
    servo_stereo(st, t0 + 0.06, rng_for(f"foot_{side}_settle"), dur=0.45, f0=640.0, f1=330.0, amp=0.10 * strength, pan=pan, attack=0.05, hold=0.18, tau=0.26, harmonics=4, tilt=0.90, flutter_hz=21.0, depth=0.08)
    nt = int(round(0.45 * SR))
    tt = np.arange(nt, dtype=np.float64) / SR
    clampL = thud(tt, 82.0 * 0.995, 50.0 * 0.995, 0.08, 0.13, 0.002, second=0.14) * 0.22 * strength
    clampR = thud(tt, 82.0 * 1.005, 50.0 * 1.005, 0.08, 0.13, 0.002, second=0.14) * 0.22 * strength
    add_st(st, t0 + 0.10, clampL * gri0, clampR * gri1)
    def pe(x):
        return smoothstep(np.clip(x / 0.08, 0.0, 1.0)) * np.exp(-np.maximum(0.0, x - 0.15) / 0.28) * 0.9
    emit_noise(st, t0 + 0.12, 0.7, rng_for(f"foot_{side}_puff"), 900.0, 4500.0, pe, pan=pan * 0.6, gain=0.08 * strength, corr=0.22, p=4.0)
    nc = int(round(0.35 * SR))
    tc = np.arange(nc, dtype=np.float64) / SR
    fcr = 270.0 - 40.0 * (1.0 - np.exp(-tc / 0.25))
    phc = TWO_PI * np.cumsum(fcr) / SR + 0.5
    wobc = 0.7 + 0.3 * np.sin(TWO_PI * 19.0 * tc + 0.7)
    creak = (np.sin(phc) + 0.3 * np.sin(2.4 * phc + 0.8)) * wobc * swell_env(tc, 0.04, 0.10, 0.16) * 0.07 * strength
    add_mono_pan(st, t0 + 0.20, creak, pan * 0.35)

def cue_footfall_left(stems, t0):
    """At 23.05 s: LEFT foot ground contact slightly left (-0.38), 88->44 Hz heavy thud + metal/hydraulic residual ring."""
    footfall(stems, t0, "L", rng_for("footfall_left"), 88.0, 44.0, strength=0.95, tau_env=0.30)

def cue_footfall_right(stems, t0):
    """At 23.60 s: RIGHT foot ground contact slightly right (+0.38), 96->48 Hz heavy thud + metal/hydraulic residual ring."""
    footfall(stems, t0, "R", rng_for("footfall_right"), 96.0, 48.0, strength=1.05, tau_env=0.32)

def cue_stance_lock(stems, t0):
    """At 24.25 s: deeper weight-lock thump (82->30 Hz, 0.50 s decay, sub layer), double hydraulic clamps (-0.15/+0.15), clamp hiss, low ring; centre wide."""
    st = stems[ST_FT]
    rng = rng_for("stance_lock")
    dur = 1.6
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    thL = thud(t, 82.0 * 0.993, 30.0 * 0.993, 0.15, 0.50, 0.003, second=0.20) * 0.55
    thR = thud(t, 82.0 * 1.007, 30.0 * 1.007, 0.15, 0.50, 0.003, second=0.20) * 0.55
    add_st(st, t0, thL * 0.707, thR * 0.707)
    add_mono_pan(st, t0, thud(t, 44.0, 32.0, 0.20, 0.55, 0.004, second=0.0) * 0.25, 0.0)
    e_imp = (1.0 - np.exp(-t / 0.0025)) * np.exp(-t / 0.11)
    Li, Ri = stereo_noise(n, rng, 30.0, 500.0, p=3.0, corr=0.22)
    add_st(st, t0, Li * e_imp * 0.707 * 0.22, Ri * e_imp * 0.707 * 0.22)
    e_hi = (1.0 - np.exp(-t / 0.0018)) * np.exp(-t / 0.045)
    Lh, Rh = stereo_noise(n, rng, 400.0, 2200.0, p=3.0, corr=0.10)
    add_st(st, t0, Lh * e_hi * 0.707 * 0.10, Rh * e_hi * 0.707 * 0.10)
    Lc, Rc = clunk_ST(rng_for("stance_lock:clamp_a"), 0.7, 128.0, 64.0, 0.12, 0.15, 0.22, [330.0, 640.0, 1150.0, 1800.0], [0.18, 0.12, 0.08, 0.05], [0.14, 0.10, 0.07, 0.05], noise_amp=0.12, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.004)
    ga0, ga1 = pan_gains(-0.15)
    add_st(st, t0, Lc * ga0, Rc * ga1)
    Lc2, Rc2 = clunk_ST(rng_for("stance_lock:clamp_b"), 0.7, 124.0, 61.0, 0.12, 0.15, 0.20, [325.0, 630.0, 1130.0, 1760.0], [0.17, 0.11, 0.07, 0.05], [0.14, 0.10, 0.07, 0.05], noise_amp=0.11, noise_lo=40.0, noise_hi=800.0, noise_tau=0.05, beat=0.004)
    gb0, gb1 = pan_gains(0.15)
    add_st(st, t0 + 0.07, Lc2 * gb0, Rc2 * gb1)
    def clamp_env(x):
        return smoothstep(np.clip(x / 0.07, 0.0, 1.0)) * np.exp(-np.maximum(0.0, x - 0.15) / 0.35) * 0.9
    emit_noise(st, t0 + 0.02, 1.1, rng_for("stance_lock:hiss"), 700.0, 4500.0, clamp_env, pan=0.0, gain=0.15, corr=0.16, p=4.0)
    nr = int(round(1.2 * SR))
    tr = np.arange(nr, dtype=np.float64) / SR
    phases = rng.uniform(0, TWO_PI, 4)
    ringL = metal_burst(tr, [120.0 * 0.994, 228.0 * 1.006, 400.0 * 0.995, 740.0 * 1.005], [0.10, 0.08, 0.05, 0.03], [0.60, 0.50, 0.40, 0.30], attack=0.015, phases=phases, beat=0.004)
    ringR = metal_burst(tr, [120.0 * 1.006, 228.0 * 0.994, 400.0 * 1.005, 740.0 * 0.995], [0.10, 0.08, 0.05, 0.03], [0.60, 0.50, 0.40, 0.30], attack=0.015, phases=phases[::-1], beat=0.004)
    add_st(st, t0 + 0.05, ringL * 0.707, ringR * 0.707)

def cue_stance_settle(stems, t0):
    """At 24.75 s: metal settle residue + creak + servo release tick + puff, then a steady low-frequency exhale bed (24.75-31.25 s)."""
    st = stems[ST_FT]
    rng = rng_for("stance_settle")
    nr = int(round(1.0 * SR))
    tr = np.arange(nr, dtype=np.float64) / SR
    phases = rng.uniform(0, TWO_PI, 4)
    rl = metal_burst(tr, [170.0 * 0.995, 300.0 * 1.004, 560.0 * 0.997, 980.0 * 1.003], [0.10, 0.08, 0.06, 0.04], [0.45, 0.35, 0.25, 0.16], attack=0.010, phases=phases, beat=0.004)
    rr = metal_burst(tr, [170.0 * 1.005, 300.0 * 0.996, 560.0 * 1.003, 980.0 * 0.997], [0.10, 0.08, 0.06, 0.04], [0.45, 0.35, 0.25, 0.16], attack=0.010, phases=phases[::-1], beat=0.004)
    add_st(st, t0, rl * 0.707, rr * 0.707)
    nc = int(round(0.5 * SR))
    tc = np.arange(nc, dtype=np.float64) / SR
    fcr = 195.0 + (250.0 - 195.0) * np.exp(-tc / 0.45)
    phc = TWO_PI * np.cumsum(fcr) / SR + 0.4
    wobc = 0.7 + 0.3 * np.sin(TWO_PI * 18.0 * tc + 0.5)
    crk = (np.sin(phc) + 0.3 * np.sin(2.3 * phc + 0.6)) * wobc * swell_env(tc, 0.05, 0.12, 0.25) * 0.07
    add_mono_pan(st, t0 + 0.02, crk, 0.10)
    nb = int(round(0.2 * SR))
    tb = np.arange(nb, dtype=np.float64) / SR
    tick = metal_burst(tb, [1500.0, 2300.0, 3400.0], [0.12, 0.08, 0.05], [0.03, 0.022, 0.016], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.04, tick, -0.12)
    def pe(x):
        return smoothstep(np.clip(x / 0.12, 0.0, 1.0)) * np.exp(-np.maximum(0.0, x - 0.20) / 0.30) * 0.8
    emit_noise(st, t0 + 0.08, 0.9, rng_for("stance_settle:puff"), 1000.0, 3800.0, pe, pan=0.0, gain=0.07, corr=0.20, p=4.0)
    # steady low-frequency exhale bed 24.75 -> 31.25 s (wide, decorrelated, smooth swell then long decay)
    dur_ex = 6.5
    ne = int(round(dur_ex * SR))
    te = np.arange(ne, dtype=np.float64) / SR
    envex = smoothstep(np.clip(te / 0.50, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((te - 3.85) / 2.65, 0.0, 1.0))) * (0.86 + 0.14 * np.sin(TWO_PI * 0.22 * te + 0.3))
    Lex, Rex = stereo_noise(ne, rng_for("stance_settle:exhale"), 55.0, 285.0, p=4.0, corr=0.25, tilt=-0.20)
    pex = pan_gains(0.0)
    add_st(st, t0, Lex * envex * pex[0] * 0.15, Rex * envex * pex[1] * 0.15)
    phL = TWO_PI * np.cumsum(44.0 * 0.997 * (1.0 + 0.03 * np.sin(TWO_PI * 0.25 * te))) / SR
    phR = TWO_PI * np.cumsum(44.0 * 1.003 * (1.0 + 0.03 * np.sin(TWO_PI * 0.25 * te + 1.0))) / SR
    tl = (np.sin(phL) + 0.3 * np.sin(2.0 * phL + 0.4)) * envex * 0.55
    tr_ = (np.sin(phR) + 0.3 * np.sin(2.0 * phR + 0.8)) * envex * 0.55
    add_st(st, t0, tl * pex[0] * 0.085, tr_ * pex[1] * 0.085)

# ----------------------------------------------------------------------------- blue-eye bell, sonar ping, chest core (ST_EYE)
def cue_blue_eye_power(stems, t0):
    """At 21.45 s: clean synthetic bell (f0=D6 1174.66 Hz, inharmonic partials 2.0/2.756/4.0/5.404), warm glow + wide shimmer + sparkles."""
    st = stems[ST_EYE]
    rng = rng_for("blue_eye_power")
    dur = 2.4
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f0 = 1174.66
    ratios = [1.0, 2.0, 2.756, 4.0, 5.404]
    amps = [0.26, 0.13, 0.085, 0.055, 0.035]
    taus = [0.90, 0.52, 0.34, 0.23, 0.16]
    phL = rng.uniform(0, TWO_PI, 5)
    phR = rng.uniform(0, TWO_PI, 5)
    def bell(scale, phs):
        y = np.zeros(n, dtype=np.float64)
        for i, (r, a, ta) in enumerate(zip(ratios, amps, taus)):
            fr = f0 * r * scale
            env = a * (1.0 - np.exp(-t / 0.020)) * np.exp(-t / ta)
            y += env * np.sin(TWO_PI * fr * t + phs[i])
            y += 0.40 * env * np.sin(TWO_PI * fr * (1.0 + 0.0016) * t + phs[i] + 0.75)
        return y
    bL = bell(0.997, phL) * 0.95
    bR = bell(1.003, phR) * 0.95
    gl, gr = pan_gains(0.12)
    add_st(st, t0, bL * gl, bR * gr)
    glow = (np.sin(TWO_PI * 293.66 * t + 0.4) * 0.08 + np.sin(TWO_PI * 587.33 * t + 1.1) * 0.10) * (1.0 - np.exp(-t / 0.18)) * np.exp(-t / 0.85)
    add_mono_pan(st, t0 + 0.01, glow, 0.0)
    def shm_env(x):
        return smoothstep(np.clip(x / 0.15, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((x - 0.35) / 1.50, 0.0, 1.0)))
    emit_noise(st, t0 + 0.02, 1.9, rng_for("blue_eye_power:shimmer"), 3200.0, 9000.0, shm_env, pan=0.12, gain=0.09, corr=0.12, p=3.0)
    for off, f, am, pn in [(0.28, 1760.0, 0.09, 0.25), (0.62, 2349.3, 0.055, -0.15), (1.05, 1174.66, 0.05, 0.05)]:
        nb = int(round(1.4 * SR))
        tb = np.arange(nb, dtype=np.float64) / SR
        sb = (np.sin(TWO_PI * f * tb) + 0.20 * np.sin(TWO_PI * 2.756 * f * tb + 0.6)) * np.exp(-tb / 0.45) * (1.0 - np.exp(-tb / 0.02)) * am
        gp = pan_gains(pn)
        add_st(st, t0 + off, sb * gp[0], sb * gp[1])

def cue_eye_sonar_ping(stems, t0):
    """At 31.15 s: clean blue-eye sonar ping (D6 1174.66 Hz damped sine, +2nd/3rd overtone), echo at +0.42 s (A6), wide shimmer + high glass overtones."""
    st = stems[ST_EYE]
    rng = rng_for("eye_sonar_ping")
    dur = 1.9
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    f0 = 1174.66
    def ping_wave(scale, ph0):
        fv = f0 * scale * (1.0 + 0.003 * np.sin(TWO_PI * 2.2 * t + 0.1))
        ph = TWO_PI * np.cumsum(fv) / SR + ph0
        env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / 0.46)
        return (np.sin(ph) + 0.22 * np.sin(2.0 * ph + 0.3) + 0.08 * np.sin(3.01 * ph + 0.6)) * env
    gl, gr = pan_gains(0.15)
    add_st(st, t0, ping_wave(0.997, 0.0) * gl * 0.36, ping_wave(1.003, 1.0) * gr * 0.36)
    ne = int(round(1.2 * SR))
    te = np.arange(ne, dtype=np.float64) / SR
    ph2 = TWO_PI * 1760.0 * te + 0.6
    e2 = (np.sin(ph2) + 0.20 * np.sin(2.0 * ph2 + 0.5)) * (1.0 - np.exp(-te / 0.004)) * np.exp(-te / 0.55) * 0.17
    add_mono_pan(st, t0 + 0.42, e2, -0.12)
    def se(x):
        return smoothstep(np.clip(x / 0.20, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((x - 0.35) / 1.50, 0.0, 1.0)))
    emit_noise(st, t0 + 0.06, 1.9, rng_for("eye_sonar_ping:shimmer"), 3300.0, 9500.0, se, pan=0.10, gain=0.10, corr=0.10, p=3.0)
    for off, f, am, pn in [(0.05, 2349.3, 0.07, -0.30), (0.10, 1760.0, 0.06, 0.30), (0.18, 1396.9, 0.05, -0.15)]:
        nb = int(round(1.7 * SR))
        tb = np.arange(nb, dtype=np.float64) / SR
        s = (np.sin(TWO_PI * f * tb) + 0.20 * np.sin(TWO_PI * 2.0 * f * tb + 0.6)) * smoothstep(np.clip(tb / 0.25, 0.0, 1.0)) * np.exp(-np.maximum(0.0, tb - 0.45) / 0.70) * am
        gp = pan_gains(pn)
        add_st(st, t0 + off, s * gp[0], s * gp[1])

def cue_core_resonance(stems, t0):
    """At 33.40 s: glowing harmonic cluster (D minor add9/Lydian sparkle, staggered 0-0.56 s, pan-spread, detuned L/R) + low throb at 33.40, +1.43 s, +2.86 s + blue shimmer noise."""
    st = stems[ST_EYE]
    rng = rng_for("core_resonance")
    cluster = [
        (73.42, 0.12, 0.00, 0.16, 0.35, 1.30, 0.00, 2),
        (146.83, 0.11, 0.00, 0.18, 0.45, 1.30, -0.18, 3),
        (220.00, 0.10, 0.00, 0.18, 0.45, 1.25, 0.14, 3),
        (293.66, 0.10, 0.06, 0.18, 0.45, 1.20, -0.28, 3),
        (349.23, 0.09, 0.12, 0.18, 0.42, 1.15, 0.30, 3),
        (440.00, 0.09, 0.18, 0.18, 0.42, 1.10, -0.35, 3),
        (523.25, 0.08, 0.22, 0.18, 0.38, 1.05, 0.38, 3),
        (659.25, 0.08, 0.28, 0.16, 0.35, 1.00, -0.28, 3),
        (1174.66, 0.08, 0.34, 0.16, 0.34, 0.95, 0.30, 2),
        (1396.91, 0.07, 0.40, 0.15, 0.30, 0.85, -0.32, 2),
        (1760.00, 0.06, 0.48, 0.15, 0.28, 0.75, 0.40, 2),
        (2349.30, 0.05, 0.56, 0.12, 0.24, 0.65, -0.18, 1),
    ]
    for f, am, off, atk, hold, tau, pan, nh in cluster:
        nb = int(round((2.9 - off) * SR))
        tb = np.arange(nb, dtype=np.float64) / SR
        env = smoothstep(np.clip(tb / atk, 0.0, 1.0)) * np.exp(-np.maximum(0.0, tb - hold) / tau)
        wl = np.zeros(nb, dtype=np.float64)
        wr = np.zeros(nb, dtype=np.float64)
        a_sum = 0.0
        for k in range(1, nh + 1):
            a = 1.0 / (k ** 1.25)
            a_sum += a * a
            pL = float(rng.uniform(0, TWO_PI))
            pR = float(rng.uniform(0, TWO_PI))
            wl += a * np.sin(TWO_PI * k * f * 0.997 * tb + pL + k * 0.10 * np.sin(TWO_PI * 3.1 * tb + pL))
            wr += a * np.sin(TWO_PI * k * f * 1.003 * tb + pR + k * 0.10 * np.sin(TWO_PI * 3.5 * tb + pR))
        wl /= math.sqrt(0.5 * a_sum)
        wr /= math.sqrt(0.5 * a_sum)
        gl, gr = pan_gains(pan)
        add_st(st, t0 + off, wl * env * gl * am, wr * env * gr * am)
    throb_times = [t0, t0 + HALF_BAR, t0 + 2.0 * HALF_BAR]
    amps = [0.28, 0.20, 0.14]
    for i, tt in enumerate(throb_times):
        nb = int(round(0.8 * SR))
        tb = np.arange(nb, dtype=np.float64) / SR
        env = (1.0 - np.exp(-tb / 0.04)) * np.exp(-tb / 0.33)
        tL = (np.sin(TWO_PI * 44.0 * 0.997 * tb) + 0.22 * np.sin(TWO_PI * 88.0 * 0.997 * tb + 0.4)) * env
        tR = (np.sin(TWO_PI * 44.0 * 1.003 * tb) + 0.22 * np.sin(TWO_PI * 88.0 * 1.003 * tb + 0.4)) * env
        add_st(st, tt, tL * amps[i] * 0.707, tR * amps[i] * 0.707)
    def glow_env(x):
        return smoothstep(np.clip(x / 0.30, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((x - 1.0) / 1.6, 0.0, 1.0)))
    emit_noise(st, t0, 2.8, rng_for("core_resonance:glow"), 3000.0, 9000.0, glow_env, pan=0.0, gain=0.09, corr=0.10, p=3.0)

# ----------------------------------------------------------------------------- forearm / plate / wrist / fingers / final lock (ST_ARM)
def cue_forearm_plate_servo(stems, t0):
    """At 37.50 s: left forearm actuator servo 500->1280 Hz (with right echo servo at +0.12 s, 620->1420 Hz) + engage tick; left bias."""
    st = stems[ST_ARM]
    rng = rng_for("forearm_plate_servo")
    servo_stereo(st, t0, rng_for("forearm_plate_servo:L"), dur=0.90, f0=500.0, f1=1280.0, amp=0.19, pan=-0.34, attack=0.05, hold=0.52, tau=0.27, harmonics=6, tilt=0.82, flutter_hz=28.0, depth=0.08)
    servo_stereo(st, t0 + 0.12, rng_for("forearm_plate_servo:R"), dur=0.75, f0=620.0, f1=1420.0, amp=0.15, pan=0.34, attack=0.05, hold=0.42, tau=0.25, harmonics=5, tilt=0.82, flutter_hz=25.0, depth=0.08)
    n = int(round(0.30 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    tick = metal_burst(t, [1900.0, 2900.0, 4100.0], [0.15, 0.09, 0.05], [0.030, 0.022, 0.016], attack=0.0009, phases=rng.uniform(0, TWO_PI, 3)) + thud(t, 180.0, 130.0, 0.03, 0.04, 0.0012) * 0.10
    gl, gr = pan_gains(-0.30)
    add_st(st, t0, tick * gl, tick * gr)

def cue_plate_slide_a(stems, t0):
    """At 38.10 s: two-stage forearm armour slide: stage A 38.10-38.44 (700-3.2 kHz friction + 380->530 Hz scrape) and stage B at +0.36 s (1.1-5.2 kHz, 540->760 Hz, drifts right), plus wide air wash."""
    st = stems[ST_ARM]
    rng = rng_for("plate_slide_a")
    durw = 1.45
    nw_ = int(round(durw * SR))
    tw_ = np.arange(nw_, dtype=np.float64) / SR
    envw = smoothstep(np.clip(tw_ / 0.30, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((tw_ - 0.70) / 0.75, 0.0, 1.0)))
    Lw, Rw = stereo_noise(nw_, rng_for("plate_slide_a:wash"), 220.0, 1500.0, p=3.0, corr=0.25)
    gw = pan_gains(-0.04)
    add_st(st, t0, Lw * envw * gw[0] * 0.12, Rw * envw * gw[1] * 0.12)
    Lhi, Rhi = stereo_noise(nw_, rng_for("plate_slide_a:airhi"), 1800.0, 5200.0, p=4.0, corr=0.10)
    envhi = smoothstep(np.clip((tw_ - 0.10) / 0.40, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((tw_ - 0.75) / 0.6, 0.0, 1.0)))
    add_st(st, t0, Lhi * envhi * gw[0] * 0.04, Rhi * envhi * gw[1] * 0.04)
    dA = 0.34
    nA = int(round(dA * SR))
    tA = np.arange(nA, dtype=np.float64) / SR
    envA = smoothstep(np.clip(tA / 0.05, 0.0, 1.0)) * np.exp(-np.maximum(0.0, tA - 0.14) / 0.16)
    LA, RA = stereo_noise(nA, rng, 700.0, 3200.0, p=3.0, corr=0.18)
    pA = pan_gains(-0.30)
    add_st(st, t0, LA * envA * pA[0] * 0.16, RA * envA * pA[1] * 0.16)
    fA = 380.0 + 150.0 * (tA / dA)
    phA = TWO_PI * np.cumsum(fA) / SR + 0.4 * np.sin(TWO_PI * 19.0 * tA)
    sA = (np.sin(phA) + 0.40 * np.sin(2.2 * phA + 0.5) + 0.20 * np.sin(3.6 * phA + 1.0)) * envA * (0.8 + 0.2 * np.sin(TWO_PI * 22.0 * tA)) * 0.13
    add_mono_pan(st, t0, sA, -0.30)
    nb = int(round(0.12 * SR))
    tb = np.arange(nb, dtype=np.float64) / SR
    tickA = metal_burst(tb, [2000.0, 3100.0, 4500.0], [0.14, 0.09, 0.05], [0.030, 0.022, 0.015], attack=0.0008, phases=rng.uniform(0, TWO_PI, 3)) + thud(tb, 230.0, 170.0, 0.02, 0.04, 0.0010) * 0.09
    add_mono_pan(st, t0, tickA, -0.26)
    tB0 = t0 + 0.36
    dB = 0.72
    nB = int(round(dB * SR))
    tB = np.arange(nB, dtype=np.float64) / SR
    envB = smoothstep(np.clip(tB / 0.05, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((tB - 0.42) / 0.30, 0.0, 1.0))) * (0.85 + 0.15 * np.sin(TWO_PI * 14.0 * tB + 0.5))
    LB, RB = stereo_noise(nB, rng, 1100.0, 5200.0, p=3.0, corr=0.15)
    pB = pan_gains(0.12)
    add_st(st, tB0, LB * envB * pB[0] * 0.19, RB * envB * pB[1] * 0.19)
    fB = 540.0 + 220.0 * smoothstep(np.clip(tB / 0.55, 0.0, 1.0))
    phB = TWO_PI * np.cumsum(fB) / SR + 0.5 * np.sin(TWO_PI * 24.0 * tB)
    sB = (np.sin(phB) + 0.40 * np.sin(2.15 * phB + 0.6) + 0.25 * np.sin(3.4 * phB + 1.1) + 0.10 * np.sin(5.0 * phB)) * envB * (0.8 + 0.2 * np.sin(TWO_PI * 26.0 * tB)) * 0.20
    add_mono_pan(st, tB0, sB, 0.12)
    tickB = metal_burst(tb, [2350.0, 3500.0, 4800.0], [0.13, 0.08, 0.05], [0.028, 0.020, 0.014], attack=0.0008, phases=rng.uniform(0, TWO_PI, 3)) + thud(tb, 235.0, 175.0, 0.02, 0.04, 0.0010) * 0.08
    add_mono_pan(st, tB0, tickB, 0.14)

def cue_wrist_lock(stems, t0):
    """At 39.50 s: wrist ring click (2150/3320/4870 Hz + latch 215->150) left -0.30, second ring +45 ms, opposite echo +150 ms, small servo stop whirr."""
    st = stems[ST_ARM]
    rng = rng_for("wrist_lock")
    n = int(round(0.9 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    ring = metal_burst(t, [2150.0, 3320.0, 4870.0, 6200.0], [0.30, 0.21, 0.13, 0.07], [0.14, 0.10, 0.07, 0.05], attack=0.0012, phases=rng.uniform(0, TWO_PI, 4), beat=0.0018)
    latch = thud(t, 215.0, 150.0, 0.03, 0.08, 0.0018, second=0.15) * 0.24
    gl, gr = pan_gains(-0.30)
    add_st(st, t0, (ring + latch) * gl, (ring + latch) * gr)
    n2 = int(round(0.5 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    ring2 = metal_burst(t2, [2600.0, 4050.0, 5900.0], [0.15, 0.10, 0.06], [0.06, 0.045, 0.035], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3), beat=0.0015)
    g2 = pan_gains(-0.20)
    add_st(st, t0 + 0.045, ring2 * g2[0], ring2 * g2[1])
    g3 = pan_gains(0.15)
    add_st(st, t0 + 0.15, ring * 0.30 * g3[0], ring * 0.30 * g3[1])
    servo_stereo(st, t0 + 0.02, rng_for("wrist_lock:settle"), dur=0.28, f0=880.0, f1=520.0, amp=0.07, pan=-0.22, attack=0.04, hold=0.12, tau=0.15, harmonics=4, tilt=0.90, flutter_hz=22.0, depth=0.05)

def cue_finger_servo_clicks(stems, t0):
    """At 40.30 s: eight articulated finger servo clicks sweeping stereo from -0.45 to +0.48 over 355 ms (each: servo blip + metal click + joint tick)."""
    st = stems[ST_ARM]
    offsets = [0.0, 0.050, 0.104, 0.152, 0.205, 0.254, 0.303, 0.355]
    pans = [-0.45, -0.30, -0.15, 0.0, 0.12, 0.25, 0.38, 0.48]
    for j, (off, pn) in enumerate(zip(offsets, pans)):
        rng = rng_for(f"finger_servo_click_{j}")
        f0 = 1500.0 + 45.0 * j + float(rng.uniform(-20.0, 20.0))
        f1 = f0 * 1.36
        tiny_servo_tick(st, t0 + off, rng, f0, f1, pn, amp=0.95 + 0.10 * (j % 2), sweep_dur=0.045, click_f=(2200.0 + 110.0 * j, 3400.0 + 80.0 * (j % 4)), low_f=330.0 + 8.0 * j)

def cue_plate_lock(stems, t0):
    """At 40.60 s: armour plate latch clunk pair (left @ 40.60 -0.28; right @ 40.66 +0.28) + bolt-seat tick +140 ms."""
    st = stems[ST_ARM]
    rng = rng_for("plate_lock")
    L, R = clunk_ST(rng_for("plate_lock:L"), 0.85, 108.0, 58.0, 0.10, 0.14, 0.36, [350.0, 680.0, 1180.0, 2050.0, 3050.0], [0.22, 0.16, 0.11, 0.07, 0.04], [0.15, 0.11, 0.08, 0.06, 0.04], noise_amp=0.16, noise_lo=40.0, noise_hi=900.0, noise_tau=0.05, beat=0.004)
    gl, gr = pan_gains(-0.28)
    add_st(st, t0, L * gl, R * gr)
    L2, R2 = clunk_ST(rng_for("plate_lock:R"), 0.80, 104.0, 55.0, 0.10, 0.13, 0.28, [330.0, 660.0, 1150.0], [0.18, 0.12, 0.08], [0.14, 0.10, 0.07], noise_amp=0.13, noise_lo=40.0, noise_hi=900.0, noise_tau=0.05, beat=0.004)
    g2 = pan_gains(0.28)
    add_st(st, t0 + 0.06, L2 * g2[0], R2 * g2[1])
    nb = int(round(0.25 * SR))
    tb = np.arange(nb, dtype=np.float64) / SR
    bolt = metal_burst(tb, [1650.0, 2450.0, 3650.0], [0.14, 0.09, 0.05], [0.040, 0.030, 0.022], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3))
    add_mono_pan(st, t0 + 0.14, bolt, 0.18)

def cue_hand_final_lock(stems, t0):
    """At 41.50 s: precision hand lock (1350-5600 Hz modes + 158->100 thud), confirmation click +50 ms, servo release down-sweep 1260->470 Hz, pneumatic puff, settle metal ring."""
    st = stems[ST_ARM]
    rng = rng_for("hand_final_lock")
    n = int(round(0.9 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    lock = metal_burst(t, [1350.0, 2100.0, 3200.0, 4400.0, 5600.0], [0.26, 0.19, 0.12, 0.07, 0.04], [0.10, 0.08, 0.06, 0.05, 0.035], attack=0.0011, phases=rng.uniform(0, TWO_PI, 5), beat=0.0015)
    latch = thud(t, 158.0, 100.0, 0.04, 0.08, 0.0018, second=0.12) * 0.22
    gl, gr = pan_gains(0.08)
    add_st(st, t0, (lock + latch) * gl, (lock + latch) * gr)
    n2 = int(round(0.35 * SR))
    t2 = np.arange(n2, dtype=np.float64) / SR
    conf = metal_burst(t2, [1650.0, 2500.0, 3650.0], [0.15, 0.10, 0.06], [0.05, 0.04, 0.03], attack=0.0010, phases=rng.uniform(0, TWO_PI, 3), beat=0.0012)
    add_mono_pan(st, t0 + 0.05, conf, 0.14)
    servo_stereo(st, t0 + 0.04, rng_for("hand_final_lock:release"), dur=0.55, f0=1260.0, f1=470.0, amp=0.14, pan=0.08, attack=0.06, hold=0.16, tau=0.24, harmonics=5, tilt=0.85, flutter_hz=26.0, depth=0.07)
    def pe(x):
        return smoothstep(np.clip(x / 0.06, 0.0, 1.0)) * np.exp(-np.maximum(0.0, x - 0.12) / 0.25) * 0.9
    emit_noise(st, t0 + 0.09, 0.85, rng_for("hand_final_lock:puff"), 900.0, 4500.0, pe, pan=0.05, gain=0.11, corr=0.22, p=4.0)
    n3 = int(round(0.7 * SR))
    t3 = np.arange(n3, dtype=np.float64) / SR
    ring = metal_burst(t3, [620.0, 1120.0, 1780.0, 2650.0], [0.10, 0.08, 0.05, 0.03], [0.30, 0.22, 0.16, 0.10], attack=0.015, phases=rng.uniform(0, TWO_PI, 4), beat=0.003)
    g3 = pan_gains(0.04)
    add_st(st, t0 + 0.10, ring * g3[0], ring * g3[1])

# ----------------------------------------------------------------------------- original score: harmony map and synth-pad engine (ST_DRN / ST_ARP / ST_SHM)
PAD_BASE = 0.035
DRONE_BASE = 0.045
GLASS_BASE = 0.032

# Original D Aeolian / F relative-major progression.  a0/h0/r0/r1 are attack start / hold start / release start / release end.
CHORDS = [
    dict(id="intro_dm", a0=0.20, h0=1.30, r0=4.55, r1=5.15, gain=0.70,
         notes=[73.42, 110.0, 146.83, 174.61, 220.0, 293.66, 329.63, 349.23, 440.0],
         arp=[220.0, 293.66, 349.23, 440.0, 523.25, 587.33, 440.0, 349.23]),
    dict(id="detail_bb", a0=4.65, h0=5.30, r0=8.75, r1=9.45, gain=0.75,
         notes=[87.31, 116.54, 146.83, 174.61, 220.0, 261.63, 293.66, 349.23, 440.0, 523.25],
         arp=[293.66, 349.23, 440.0, 523.25, 587.33, 698.46, 523.25, 440.0]),
    dict(id="build_gm", a0=9.15, h0=9.80, r0=12.60, r1=13.25, gain=0.85,
         notes=[98.0, 146.83, 196.0, 233.08, 293.66, 349.23, 392.0, 440.0, 587.33, 698.46],
         arp=[196.0, 293.66, 392.0, 466.16, 587.33, 440.0, 392.0, 293.66]),
    dict(id="build_dm", a0=12.95, h0=13.65, r0=16.25, r1=17.00, gain=0.95,
         notes=[73.42, 110.0, 146.83, 174.61, 220.0, 293.66, 349.23, 440.0, 329.63, 587.33, 698.46],
         arp=[146.83, 220.0, 293.66, 349.23, 440.0, 587.33, 659.25, 698.46]),
    dict(id="build_bb", a0=16.75, h0=17.45, r0=19.75, r1=20.45, gain=1.00,
         notes=[58.27, 87.31, 116.54, 146.83, 174.61, 220.0, 261.63, 293.66, 349.23, 440.0, 523.25, 587.33, 698.46],
         arp=[233.08, 293.66, 349.23, 440.0, 466.16, 523.25, 587.33, 698.46]),
    dict(id="climax_dm", a0=20.20, h0=20.95, r0=24.55, r1=25.20, gain=1.08,
         notes=[73.42, 110.0, 146.83, 174.61, 220.0, 293.66, 349.23, 440.0, 329.63, 587.33, 659.25, 698.46, 880.0],
         arp=[146.83, 220.0, 293.66, 349.23, 440.0, 523.25, 587.33, 698.46, 880.0]),
    dict(id="bloom_f", a0=24.85, h0=25.55, r0=28.20, r1=29.00, gain=1.15,
         notes=[87.31, 110.0, 130.81, 174.61, 220.0, 261.63, 349.23, 392.0, 440.0, 523.25, 587.33, 783.99, 880.0],
         arp=[440.0, 523.25, 698.46, 783.99, 880.0, 1046.5, 1396.91, 1046.5, 880.0, 783.99]),
    dict(id="bloom_c", a0=28.40, h0=29.20, r0=30.65, r1=31.25, gain=1.05,
         notes=[65.41, 98.0, 130.81, 164.81, 196.0, 293.66, 329.63, 392.0, 523.25, 659.25, 783.99, 587.33],
         arp=[392.0, 523.25, 659.25, 783.99, 1046.5, 587.33, 783.99, 659.25]),
    dict(id="shimmer_dm", a0=31.05, h0=31.75, r0=34.10, r1=34.70, gain=0.85,
         notes=[73.42, 110.0, 146.83, 174.61, 220.0, 293.66, 329.63, 349.23, 440.0, 587.33],
         arp=[587.33, 880.0, 1174.66, 1396.91, 1760.0, 1174.66, 880.0, 698.46]),
    dict(id="shimmer_bb", a0=34.30, h0=35.00, r0=36.70, r1=37.20, gain=0.80,
         notes=[58.27, 87.31, 116.54, 146.83, 174.61, 220.0, 261.63, 293.66, 349.23, 440.0, 587.33, 698.46],
         arp=[587.33, 698.46, 880.0, 1046.5, 1174.66, 1396.91, 1760.0, 1174.66]),
    dict(id="rebuild_dm", a0=37.50, h0=38.15, r0=38.85, r1=39.55, gain=0.95,
         notes=[73.42, 110.0, 146.83, 174.61, 220.0, 293.66, 329.63, 349.23, 440.0, 587.33],
         arp=[146.83, 220.0, 293.66, 349.23, 440.0, 587.33, 698.46, 880.0]),
    dict(id="rebuild_bb", a0=38.80, h0=39.45, r0=40.20, r1=40.80, gain=1.00,
         notes=[58.27, 87.31, 116.54, 146.83, 174.61, 220.0, 261.63, 293.66, 349.23, 440.0, 587.33, 698.46],
         arp=[233.08, 293.66, 349.23, 466.16, 587.33, 698.46, 880.0, 1046.5]),
    dict(id="rebuild_gm", a0=40.15, h0=40.85, r0=41.45, r1=42.00, gain=1.05,
         notes=[98.0, 146.83, 196.0, 233.08, 293.66, 349.23, 392.0, 440.0, 587.33, 783.99],
         arp=[196.0, 293.66, 392.0, 466.16, 587.33, 698.46, 783.99, 880.0]),
    dict(id="lift_c", a0=41.35, h0=42.05, r0=42.15, r1=42.60, gain=1.05,
         notes=[65.41, 98.0, 130.81, 164.81, 196.0, 293.66, 329.63, 392.0, 523.25, 659.25, 783.99],
         arp=[261.63, 329.63, 392.0, 523.25, 587.33, 659.25, 783.99, 1046.5]),
    dict(id="hero_dm", a0=42.35, h0=43.00, r0=43.85, r1=44.50, gain=1.15,
         notes=[73.42, 110.0, 146.83, 174.61, 220.0, 293.66, 329.63, 349.23, 440.0, 587.33, 698.46, 880.0],
         arp=[146.83, 220.0, 349.23, 440.0, 587.33, 440.0, 349.23, 220.0]),
    dict(id="hero_bb", a0=44.15, h0=44.85, r0=45.45, r1=46.05, gain=1.10,
         notes=[58.27, 87.31, 116.54, 146.83, 174.61, 220.0, 261.63, 293.66, 349.23, 440.0, 523.25, 587.33, 698.46, 880.0],
         arp=[233.08, 293.66, 349.23, 440.0, 523.25, 440.0, 349.23, 293.66]),
    dict(id="hero_f", a0=45.50, h0=46.20, r0=TITLE_OUT_START, r1=TAIL_DARK_START, gain=1.15,
         notes=[43.65, 87.31, 110.0, 130.81, 174.61, 220.0, 261.63, 349.23, 392.0, 440.0, 523.25, 587.33, 698.46, 880.0],
         arp=[261.63, 349.23, 440.0, 523.25, 698.46, 440.0, 261.63, 392.0]),
]

def chord_at(t):
    """Latest chord whose active window contains t (CHORDS are sorted by attack start)."""
    cand = None
    for ch in CHORDS:
        if ch["a0"] <= t <= ch["r1"] + 0.05:
            cand = ch
    return cand

def register_weight(f):
    if f < 50.0:
        return 0.45
    if f < 90.0:
        return 0.60
    if f < 700.0:
        return 1.00
    if f <= 1000.0:
        return 0.75
    return 0.55

def add_at_index(dst, i0, left, right, gain=1.0):
    """Add a stereo block at sample index i0 (trimmed to 48 s)."""
    m = min(len(left), len(right), N - i0)
    if m <= 0:
        return
    dst[0, i0:i0 + m] += np.asarray(left[:m], dtype=np.float64) * gain
    dst[1, i0:i0 + m] += np.asarray(right[:m], dtype=np.float64) * gain

def synth_voice(t, f, rng, harmony=7, tilt=1.35, vib_hz=4.5, vib_depth=0.20):
    """String-like additive synth voice: harmonics 1..k with 1/k^tilt weighting, slow FM vibrato, normalised to unit RMS."""
    harm = max(1, min(harmony, int(6500.0 / f)))
    amps = [1.0 / (k ** tilt) for k in range(1, harm + 1)]
    vib_ph = float(rng.uniform(0, TWO_PI))
    w = np.zeros(len(t), dtype=np.float64)
    for k in range(1, harm + 1):
        w += amps[k - 1] * np.sin(TWO_PI * k * f * t + float(rng.uniform(0, TWO_PI)) + k * vib_depth * np.sin(TWO_PI * vib_hz * t + vib_ph))
    return w / math.sqrt(0.5 * sum(a * a for a in amps))

PAD_PANS = [0.0, -0.18, 0.18, -0.30, 0.30, -0.42, 0.42, -0.24, 0.34, -0.12, 0.26, -0.38, 0.38, -0.20, 0.20, -0.44, 0.44]

def add_pad_chord(st, ch, label, base_amp=PAD_BASE, brightness=7, tilt=1.35):
    """Wide synth pad chord: each note is a detuned L/R voice pair; slow smooth attack / release window."""
    a0, h0, r0, r1 = ch["a0"], ch["h0"], ch["r0"], ch["r1"]
    n = max(16, int(round((r1 - a0) * SR)))
    i0 = int(round(a0 * SR))
    tl = np.arange(n, dtype=np.float64) / SR
    env = brick_env(a0 + tl, a0, h0, r0, r1)
    rng = rng_for(label)
    for idx, f in enumerate(ch["notes"]):
        wgt = register_weight(f)
        amp = base_amp * ch["gain"] * wgt
        pan = PAD_PANS[idx % len(PAD_PANS)]
        centsL = float(rng.uniform(-0.0028, 0.0))
        centsR = float(rng.uniform(0.0, 0.0028))
        wL = synth_voice(tl, f * (1.0 + centsL), rng, brightness, tilt)
        wR = synth_voice(tl, f * (1.0 + centsR), rng, brightness, tilt)
        gl, gr = pan_gains(pan)
        add_at_index(st, i0, wL * env * gl * amp, wR * env * gr * amp)

DRONE_COMPONENTS = [(36.71, 0.50), (73.42, 0.95), (110.0, 0.45), (146.83, 0.42), (174.61, 0.20), (220.0, 0.16)]
DRONE_PANS = [0.0, -0.10, 0.10, -0.14, 0.14, -0.08]

def build_drone_pad(st):
    """Ambient D/A drone (whole 48 s, gentle section automation) + all string-like pad chords + hero-hit pad swell + 37.0-37.5 rest breath."""
    rng = rng_for("music_drone")
    t = np.arange(N, dtype=np.float64) / SR
    d_t = [0.0, 0.35, 1.4, P["entry_drive"][1], P["front_axle_unlock"][0], 12.0, 18.0, P["humanoid_reveal"][0] - 0.2, 25.3, P["humanoid_reveal"][1],
           P["head_chest_reveal"][1] - 0.15, P["head_chest_reveal"][1] + 0.05, P["forearm_pre_hold"][1], P["forearm_pre_hold"][1] + 0.5,
           TITLE_IN_START, TITLE_IN_END, TITLE_OUT_START, TAIL_DARK_START, 47.5, 48.0]
    d_v = [0.0, 0.25, 0.50, 0.50, 0.55, 0.70, 0.80, 0.90, 1.00, 0.85, 0.85, 0.20, 0.20, 0.55, 0.90, 1.00, 0.90, 0.85, 0.85, 0.85]  # rest dip 37.0-37.5 -> 0.20
    auto = np.interp(t, d_t, d_v)
    for i, (f, wgt) in enumerate(DRONE_COMPONENTS):
        phL = float(rng.uniform(0, TWO_PI))
        phR = float(rng.uniform(0, TWO_PI))
        def tone(freq, ph0):
            w = np.zeros(N, dtype=np.float64)
            coefs = [(1, 1.0), (2, 0.30), (3, 0.14), (4, 0.06)]
            for k, a in coefs:
                w += a * np.sin(TWO_PI * k * freq * t + ph0 * k + 0.2 + 0.13 * np.sin(TWO_PI * 0.11 * t + ph0))
            return w / math.sqrt(0.5 * sum(a * a for _, a in coefs))
        wl = tone(f * 0.9985, phL)
        wr = tone(f * 1.0015, phR)
        gl, gr = pan_gains(DRONE_PANS[i])
        amp = DRONE_BASE * wgt * auto * (0.85 + 0.15 * np.sin(TWO_PI * 0.05 * t + 0.7 * i))
        st[0] += wl * gl * amp
        st[1] += wr * gr * amp
    # string-like synth pad chords, all sections
    for ch in CHORDS:
        add_pad_chord(st, ch, f"pad_{ch['id']}", base_amp=PAD_BASE, brightness=7, tilt=1.35)
    # hero-hit pad swell (starts at 43.70, 0.30 s attack, peaks ~43.95, settles by 44.85)
    swell_ch = dict(id="hero_swell", a0=TITLE_IN_END, h0=44.00, r0=44.25, r1=44.85, gain=0.70,
                    notes=[293.66, 349.23, 440.0, 587.33, 659.25, 880.0, 1174.66])
    add_pad_chord(st, swell_ch, "pad_hero_swell", base_amp=PAD_BASE * 0.95, brightness=6, tilt=1.45)
    # miniature REST/BREATH 37.00-37.50: soft synthetic air swell on top of the still-present drone/ambience
    t0b = P["forearm_pre_hold"][0]
    nb = int(round(0.74 * SR))
    tb = np.arange(nb, dtype=np.float64) / SR
    envb = smoothstep(np.clip(tb / 0.20, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((tb - 0.26) / 0.22, 0.0, 1.0))) * (0.9 + 0.1 * np.sin(TWO_PI * 1.6 * tb + 0.4))
    Lb, Rb = stereo_noise(nb, rng_for("music_rest_breath"), 500.0, 2600.0, p=3.0, corr=0.15)
    gb = pan_gains(0.0)
    add_st(st, t0b + 0.02, Lb * envb * gb[0] * 0.11, Rb * envb * gb[1] * 0.11)
    # tiny low warm sigh under the breath (D3 + A2), still very quiet
    low_sigh = (np.sin(TWO_PI * 146.83 * tb + 0.3) + 0.6 * np.sin(TWO_PI * 110.0 * tb + 0.9)) * envb * 0.028
    add_mono_pan(st, t0b + 0.02, low_sigh, 0.0)
    apply_reverb(st, rng_for("music_drone_reverb"), wet=0.85, length_s=3.0, decay_s=2.0, cutoff_hz=4500.0)

# ----------------------------------------------------------------------------- arpeggio engine (ST_ARP)
ARP_BASE = 0.11

ARP_SEGMENTS = [
    dict(name="build_10_22", start=10.0, step=EIGHTH, end=22.60, xs=[10.0, 12.9, 16.0, 20.0, 22.5], ys=[0.30, 0.44, 0.56, 0.74, 0.92],
         tau=0.28, bell=0.0, echo=0.18, echo_gain=0.30, pans=(-0.12, 0.16), accent=0.82, key_acc=1.12),
    dict(name="bloom_25_31", start=25.42, step=EIGHTH, end=30.85, xs=[25.42, 28.4, 30.6], ys=[0.42, 0.45, 0.40],
         tau=0.55, bell=0.18, echo=0.22, echo_gain=0.35, pans=(-0.25, 0.28), accent=0.88, key_acc=1.10),
    dict(name="shimmer_31_37", start=31.60, step=BEAT, end=36.75, xs=[31.6, 32.4, 34.3, 36.3], ys=[0.38, 0.45, 0.42, 0.32],
         tau=0.60, bell=0.25, echo=0.24, echo_gain=0.35, pans=(-0.30, 0.30), accent=0.95, key_acc=1.08),
    dict(name="rebuild_37_42", start=37.60, step=EIGHTH, end=42.20, xs=[37.6, 39.0, 40.5, 41.7, 42.2], ys=[0.40, 0.52, 0.64, 0.80, 0.88],
         tau=0.26, bell=0.0, echo=0.18, echo_gain=0.30, pans=(-0.14, 0.16), accent=0.82, key_acc=1.12),
    dict(name="hero_ostinato", start=42.42, step=BEAT, end=46.58, xs=[42.42, 44.1, 45.7, 46.5], ys=[0.32, 0.36, 0.34, 0.24],
         tau=0.36, bell=0.0, echo=0.24, echo_gain=0.25, pans=(-0.10, 0.12), accent=0.90, key_acc=1.05),
]

def pluck_wave(t, f, rng, tau=0.28, bell_mix=0.0):
    """Synth pluck: short attack, decaying additive partials (1,2,3,4) plus optional glass 2.756x partial; unit RMS before envelope."""
    terms = [(1, 1.0), (2, 0.28), (3, 0.12), (4, 0.05)]
    if bell_mix > 0.0:
        terms.append((2.756, bell_mix))
    w = np.zeros(len(t), dtype=np.float64)
    for k, a in terms:
        w += a * np.sin(TWO_PI * k * f * t + float(rng.uniform(0, TWO_PI)))
    w /= math.sqrt(0.5 * sum(a * a for _, a in terms))
    env = (1.0 - np.exp(-t / 0.008)) * np.exp(-t / tau)
    return w * env

def build_arp(st):
    """Arpeggio plucks following the chord map: build 10.0-22.6, bloom 25.42-30.85, shimmer quarter-note sparkle 31.6-36.6, rebuild 37.6-42.2, soft hero ostinato 42.42-45.99."""
    rng = rng_for("music_arp")
    for seg in ARP_SEGMENTS:
        k = 0
        while True:
            tcur = seg["start"] + k * seg["step"]
            if tcur >= seg["end"] - 0.5 * seg["step"]:
                break
            ch = chord_at(tcur)
            if ch is None:
                k += 1
                continue
            cycle = ch["arp"]
            local = int(round((tcur - ch["a0"]) / seg["step"]))
            f = cycle[local % len(cycle)]
            base = float(np.interp(tcur, seg["xs"], seg["ys"]))
            acc = seg["key_acc"] if (local % 4 == 0) else seg["accent"]
            amp = ARP_BASE * base * acc
            pan = seg["pans"][k % 2]
            n = int(round(1.4 * SR))
            tt = np.arange(n, dtype=np.float64) / SR
            w = pluck_wave(tt, f, rng, seg["tau"], seg["bell"])
            gl, gr = pan_gains(pan)
            add_st(st, tcur, w * amp * gl, w * amp * gr)
            if seg["echo_gain"] > 0.0:
                te = np.arange(n, dtype=np.float64) / SR
                we = pluck_wave(te, f, rng, seg["tau"], seg["bell"])
                pe = pan_gains(-pan * 0.75)
                add_st(st, tcur + seg["echo"], we * amp * seg["echo_gain"] * pe[0], we * amp * seg["echo_gain"] * pe[1])
            k += 1
    apply_reverb(st, rng_for("music_arp_reverb"), wet=0.85, length_s=2.6, decay_s=1.4, cutoff_hz=5200.0)

# ----------------------------------------------------------------------------- high overtone shimmer: glass chords, glints, air shimmer bed (ST_SHM)
SHM_AIR = 0.060
GLASS_CHORDS = [
    dict(id="bloom_f", a0=25.05, h0=25.85, r0=28.20, r1=29.00, gain=0.55, notes=[880.0, 1046.5, 1396.91, 1567.98, 1760.0, 1174.66]),
    dict(id="bloom_c", a0=28.40, h0=29.20, r0=30.65, r1=31.20, gain=0.50, notes=[783.99, 1046.5, 1318.51, 1567.98, 1174.66]),
    dict(id="shimmer_dm", a0=31.05, h0=31.85, r0=34.10, r1=34.70, gain=0.55, notes=[1174.66, 1396.91, 1760.0, 1318.51, 2349.3]),
    dict(id="shimmer_bb", a0=34.30, h0=35.10, r0=36.65, r1=37.10, gain=0.48, notes=[880.0, 1046.5, 1174.66, 1396.91, 1760.0, 2093.0]),
    dict(id="rebuild_dm", a0=37.60, h0=38.25, r0=38.80, r1=39.35, gain=0.42, notes=[587.33, 880.0, 1174.66, 1396.91]),
    dict(id="rebuild_bb", a0=38.85, h0=39.50, r0=40.15, r1=40.65, gain=0.48, notes=[698.46, 880.0, 1046.5, 1174.66, 1396.91]),
    dict(id="rebuild_gm", a0=40.20, h0=40.85, r0=41.45, r1=41.95, gain=0.50, notes=[783.99, 932.33, 1174.66, 1567.98]),
    dict(id="lift_c", a0=41.45, h0=42.10, r0=42.20, r1=42.55, gain=0.58, notes=[523.25, 783.99, 1046.5, 1318.51, 1567.98]),
    dict(id="hero_dm", a0=42.35, h0=43.00, r0=43.85, r1=44.45, gain=0.55, notes=[587.33, 880.0, 1174.66, 1396.91, 1760.0, 1318.51]),
    dict(id="hero_bb", a0=44.15, h0=44.80, r0=45.45, r1=46.00, gain=0.55, notes=[698.46, 880.0, 1046.5, 1174.66, 1396.91, 1760.0]),
    dict(id="hero_f", a0=45.50, h0=46.20, r0=TITLE_OUT_START, r1=TAIL_DARK_START, gain=0.60, notes=[523.25, 783.99, 1046.5, 1396.91, 1760.0, 1567.98]),
]

GLINT_PANS = [-0.45, 0.45, -0.35, 0.38, -0.25, 0.30, -0.18, 0.22]

def glass_voice(t, f, rng):
    """Pure, glassy overtone voice: f + soft 2f + faint 3f, slow vibrato, normalised RMS."""
    ph1 = float(rng.uniform(0, TWO_PI))
    ph2 = float(rng.uniform(0, TWO_PI))
    vib_ph = float(rng.uniform(0, TWO_PI))
    w = np.sin(TWO_PI * f * t + ph1 + 0.13 * np.sin(TWO_PI * 2.7 * t + vib_ph))
    w += 0.22 * np.sin(TWO_PI * 2.0 * f * t + ph2 + 0.20 * np.sin(TWO_PI * 2.1 * t + vib_ph))
    w += 0.08 * np.sin(TWO_PI * 3.0 * f * t + 0.3 + 0.25 * np.sin(TWO_PI * 1.9 * t + vib_ph))
    return w / math.sqrt(0.5 * (1.0 + 0.22 ** 2 + 0.08 ** 2))

def add_glass_chord(st, g, label, base_amp=GLASS_BASE):
    """Sustained high overtone chord: wide pan-spread, L/R detuned copies, smooth attack/release."""
    a0, h0, r0, r1 = g["a0"], g["h0"], g["r0"], g["r1"]
    n = max(16, int(round((r1 - a0) * SR)))
    i0 = int(round(a0 * SR))
    tl = np.arange(n, dtype=np.float64) / SR
    env = brick_env(a0 + tl, a0, h0, r0, r1)
    rng = rng_for(label)
    for idx, f in enumerate(g["notes"]):
        wgt = 0.72 if f > 1200.0 else 1.0
        amp = base_amp * g["gain"] * wgt
        pan = GLINT_PANS[idx % len(GLINT_PANS)]
        centsL = float(rng.uniform(-0.0022, 0.0))
        centsR = float(rng.uniform(0.0, 0.0022))
        wl = glass_voice(tl, f * (1.0 + centsL), rng)
        wr = glass_voice(tl, f * (1.0 + centsR), rng)
        gl, gr = pan_gains(pan)
        add_at_index(st, i0, wl * env * gl * amp, wr * env * gr * amp)

def add_glint(st, t0, f, amp, pan, rng, decay=0.75, inh=2.756):
    """Crystalline bell-shrill: damped sine + inharmonic 2.756x partial, fast attack, opposite-pan echo +115 ms."""
    n = int(round(2.1 * SR))
    t = np.arange(n, dtype=np.float64) / SR
    env = (1.0 - np.exp(-t / 0.006)) * np.exp(-t / decay)
    w = (np.sin(TWO_PI * f * t + float(rng.uniform(0, TWO_PI))) + 0.25 * np.sin(TWO_PI * inh * f * t + float(rng.uniform(0, TWO_PI)))) * env
    gl, gr = pan_gains(pan)
    add_st(st, t0, w * amp * gl, w * amp * gr)
    te = np.arange(n, dtype=np.float64) / SR
    we = (np.sin(TWO_PI * f * te + float(rng.uniform(0, TWO_PI))) + 0.25 * np.sin(TWO_PI * inh * f * te + float(rng.uniform(0, TWO_PI)))) * (1.0 - np.exp(-te / 0.006)) * np.exp(-te / decay)
    pe = pan_gains(-pan * 0.65)
    add_st(st, t0 + 0.115, we * amp * 0.28 * pe[0], we * amp * 0.28 * pe[1])

GLINTS = [
    # 25-31 open romantic bloom glints (Fadd9 -> Cadd9)
    (25.22, 880.0, 0.050, 0.30, 0.80), (25.95, 1046.5, 0.055, -0.35, 0.75), (26.60, 1396.91, 0.050, 0.35, 0.75),
    (27.25, 1567.98, 0.045, -0.25, 0.70), (28.10, 880.0, 0.045, 0.25, 0.80), (28.75, 1046.5, 0.050, -0.35, 0.75),
    (29.40, 1174.66, 0.045, 0.35, 0.80), (30.10, 1318.51, 0.045, -0.20, 0.75), (30.70, 1567.98, 0.040, 0.25, 0.70),
    # 31-37 shimmer / high overtone sparkle (Dm -> Bb, thinning toward the 37.0 rest)
    (31.45, 1396.91, 0.050, -0.30, 0.80), (31.95, 1174.66, 0.050, 0.30, 0.85), (32.55, 1760.0, 0.045, -0.35, 0.75),
    (33.95, 1396.91, 0.045, -0.30, 0.80), (34.60, 1046.5, 0.045, 0.28, 0.75), (35.20, 1174.66, 0.045, -0.25, 0.80),
    (35.85, 1396.91, 0.040, 0.30, 0.75), (36.45, 880.0, 0.045, -0.25, 0.85), (36.85, 1174.66, 0.035, 0.20, 0.70),
    # 37.5-42.35 rebuild rising sparkle accents (no glints 37.00-37.50 rest)
    (38.05, 880.0, 0.045, 0.20, 0.80), (38.95, 1174.66, 0.050, -0.30, 0.80), (39.75, 1396.91, 0.050, 0.30, 0.75),
    (40.85, 1046.5, 0.050, -0.25, 0.75), (41.15, 1174.66, 0.045, 0.25, 0.80), (41.55, 1567.98, 0.050, -0.25, 0.70),
    (42.05, 1760.0, 0.045, 0.25, 0.70),
    # 42.35-46.7 hero shimmer (incl. hero hit 43.70 sparkle), release into tail
    (42.44, 1760.0, 0.060, 0.30, 0.80), (43.70, 2349.3, 0.065, 0.15, 0.70), (43.73, 1760.0, 0.050, -0.20, 0.80),
    (44.60, 1396.91, 0.050, -0.30, 0.80), (45.25, 1174.66, 0.045, 0.30, 0.80), (45.75, 1760.0, 0.055, -0.25, 0.75),
    (46.30, 1046.5, 0.045, 0.25, 0.80), (46.86, 880.0, 0.038, 0.10, 0.90),
]

def build_shimmer(st):
    """High overtone layer: airy shimmer bed (automated, silent in 37.0-37.5 rest and after 47.20) + glass chords + glints."""
    rng = rng_for("music_shimmer_air")
    t = np.arange(N, dtype=np.float64) / SR
    g_t = [0.0, 24.9, 25.8, 30.9, 31.2, 31.9, 36.5, 36.95, 37.5, 37.9, 38.6, 40.0, 41.7, TITLE_IN_START, 42.9, TITLE_IN_END, 44.6, TITLE_OUT_START, TAIL_DARK_START, 48.0]
    g_v = [0.0, 0.0, 0.28, 0.32, 0.38, 0.60, 0.52, 0.00, 0.00, 0.20, 0.30, 0.34, 0.42, 0.50, 0.56, 0.68, 0.60, 0.45, 0.00, 0.00]
    auto = np.interp(t, g_t, g_v)
    L, R = stereo_noise(N, rng, 5000.0, 11000.0, p=3.0, corr=0.12, tilt=-0.20)
    ripple = 0.85 + 0.15 * np.sin(TWO_PI * 0.41 * t + 0.3)
    eg = auto * ripple * SHM_AIR
    st[0] += L * eg * 0.707
    st[1] += R * eg * 0.707
    for g in GLASS_CHORDS:
        add_glass_chord(st, g, f"glass_{g['id']}", base_amp=GLASS_BASE)
    for i, (tg, f, am, pn, dec) in enumerate(GLINTS):
        add_glint(st, tg, f, am, pn, rng_for(f"shimmer_glint_{i}"), decay=dec)
    apply_reverb(st, rng_for("music_shimmer_reverb"), wet=0.95, length_s=2.8, decay_s=1.8, cutoff_hz=5200.0)

# ----------------------------------------------------------------------------- low pulses, low drums, ember pulse, hero hit, closing gate (ST_PLS)
def low_pulse(st, t0, amp, f=44.0, tau=0.25, attack=0.03, second=0.22, pan=0.0):
    """Low heartbeat/ember pulse: wide detuned L/R 44 Hz sine throb + faint 2nd harmonic, soft attack and decay."""
    n = int(round(0.75 * SR))
    tt = np.arange(n, dtype=np.float64) / SR
    env = (1.0 - np.exp(-tt / attack)) * np.exp(-tt / tau)
    L = (np.sin(TWO_PI * f * 0.997 * tt) + second * np.sin(TWO_PI * 2.0 * f * 0.997 * tt + 0.4)) * env
    R = (np.sin(TWO_PI * f * 1.003 * tt) + second * np.sin(TWO_PI * 2.0 * f * 1.003 * tt + 0.4)) * env
    gl, gr = pan_gains(pan)
    add_st(st, t0, L * amp * gl, R * amp * gr)

def low_drum(st, t0, amp, f0=84.0, f1=46.0, tau_env=0.26, label="d"):
    """Soft cinematic low drum: swept thud 84->46 Hz with slight L/R detune + very short low noise impact."""
    n = int(round(0.9 * SR))
    tt = np.arange(n, dtype=np.float64) / SR
    thL = thud(tt, f0 * 0.995, f1 * 0.995, 0.10, tau_env, 0.003, second=0.18) * amp
    thR = thud(tt, f0 * 1.005, f1 * 1.005, 0.10, tau_env, 0.003, second=0.18) * amp
    g0 = pan_gains(0.0)
    add_st(st, t0, thL * g0[0], thR * g0[1])
    rng = rng_for(f"low_drum_noise_{label}")
    L, R = stereo_noise(n, rng, 35.0, 450.0, p=3.0, corr=0.25)
    en = (1.0 - np.exp(-tt / 0.004)) * np.exp(-tt / 0.06)
    add_st(st, t0, L * en * g0[0] * amp * 0.30, R * en * g0[1] * amp * 0.30)

def cue_reveal_ember_pulse(stems, t0):
    """At 25.10 s: deep low ember pulse (42 Hz, 0.45 s decay, stereo detuned wide; + soft echo 0.34 s later + low air puff) under the F bloom."""
    st = stems[ST_PLS]
    rng = rng_for("reveal_ember_pulse")
    n = int(round(0.9 * SR))
    tt = np.arange(n, dtype=np.float64) / SR
    env = (1.0 - np.exp(-tt / 0.05)) * np.exp(-tt / 0.45)
    L = (np.sin(TWO_PI * 42.0 * 0.996 * tt) + 0.28 * np.sin(TWO_PI * 84.0 * 0.996 * tt + 0.4)) * env
    R = (np.sin(TWO_PI * 42.0 * 1.004 * tt) + 0.28 * np.sin(TWO_PI * 84.0 * 1.004 * tt + 0.4)) * env
    g0 = pan_gains(0.0)
    add_st(st, t0, L * 0.38 * g0[0], R * 0.38 * g0[1])
    low_pulse(st, t0 + 0.34, 0.14, f=42.0, tau=0.35, attack=0.06, second=0.28, pan=0.0)
    pl, pr = stereo_noise(n, rng_for("reveal_ember_pulse:body"), 35.0, 180.0, p=3.0, corr=0.25)
    en = (1.0 - np.exp(-tt / 0.03)) * np.exp(-tt / 0.22)
    add_st(st, t0, pl * en * g0[0] * 0.09, pr * en * g0[1] * 0.09)

def cue_hero_hit(stems, t0):
    """At 43.70 s (TITLE_IN_END): cinematic low drum hit — 88->40 Hz thud (0.62 s decay) + kick body + low noise thud + decorrelated cymbal/air bloom + D low tom ring."""
    st = stems[ST_PLS]
    rng = rng_for("hero_hit")
    dur = 2.3
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    g0 = pan_gains(0.0)
    thL = thud(t, 88.0 * 0.994, 40.0 * 0.994, 0.12, 0.62, 0.004, second=0.22) * 0.50
    thR = thud(t, 88.0 * 1.006, 40.0 * 1.006, 0.12, 0.62, 0.004, second=0.22) * 0.50
    add_st(st, t0, thL * g0[0], thR * g0[1])
    kbL = thud(t, 62.0 * 0.995, 36.0 * 0.995, 0.10, 0.34, 0.005, second=0.12) * 0.18
    kbR = thud(t, 62.0 * 1.005, 36.0 * 1.005, 0.10, 0.34, 0.005, second=0.12) * 0.18
    add_st(st, t0 + 0.012, kbL * g0[0], kbR * g0[1])
    Li, Ri = stereo_noise(n, rng_for("hero_hit:thud"), 35.0, 650.0, p=3.0, corr=0.22)
    ei = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / 0.14)
    add_st(st, t0, Li * ei * g0[0] * 0.20, Ri * ei * g0[1] * 0.20)
    Lo, Ro = stereo_noise(n, rng_for("hero_hit:bloom"), 1800.0, 7500.0, p=4.0, corr=0.10)
    eo = smoothstep(np.clip(t / 0.04, 0.0, 1.0)) * np.exp(-np.maximum(0.0, t - 0.10) / 0.50)
    add_st(st, t0, Lo * eo * g0[0] * 0.11, Ro * eo * g0[1] * 0.11)
    phases = rng.uniform(0, TWO_PI, 4)
    rl = metal_burst(t, [73.42 * 0.995, 146.83 * 1.004, 220.0 * 0.997, 110.0 * 1.003], [0.13, 0.10, 0.07, 0.06], [0.75, 0.60, 0.45, 0.50], attack=0.02, phases=phases, beat=0.003)
    rr = metal_burst(t, [73.42 * 1.005, 146.83 * 0.996, 220.0 * 1.003, 110.0 * 0.997], [0.13, 0.10, 0.07, 0.06], [0.75, 0.60, 0.45, 0.50], attack=0.02, phases=phases[::-1], beat=0.003)
    add_st(st, t0 + 0.04, rl * 0.707, rr * 0.707)

def cue_low_frequency_close(stems, t0):
    """At 47.20 s (TAIL_DARK_START): sub-bass closing gate — 38->31 Hz downward glide, 0.50 s decay, faint 73.42 Hz low body; wide detuned L/R, no high content."""
    st = stems[ST_PLS]
    rng = rng_for("low_frequency_close")
    dur = 1.15
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    g0 = pan_gains(0.0)
    env = (1.0 - np.exp(-t / 0.08)) * np.exp(-t / 0.50)
    def sub(scale):
        f0, f1 = 38.0 * scale, 31.0 * scale
        ph = TWO_PI * (f1 * t + (f0 - f1) * 0.45 * (1.0 - np.exp(-t / 0.45)))
        return (np.sin(ph) + 0.20 * np.sin(2.0 * ph + 0.4)) * env
    body_env = (1.0 - np.exp(-t / 0.12)) * np.exp(-t / 0.55)
    bodyL = np.sin(TWO_PI * 73.42 * 0.997 * t + 0.2) * body_env
    bodyR = np.sin(TWO_PI * 73.42 * 1.003 * t + 0.7) * body_env
    add_st(st, t0, (sub(0.997) * 0.16 + bodyL * 0.07) * g0[0], (sub(1.003) * 0.16 + bodyR * 0.07) * g0[1])

def build_pulse_drums(st):
    """Rhythmic pulse/drum bed (84 BPM grids, anchored to section starts): build 10-22.6, bloom heartbeat 26.53-30.82, shimmer 31.15-36.86, rebuild 37.60-41.89, hero pulse 42.35-45.92 + soft drum accents."""
    # 1) Build pulses from 10.0 at 84 BPM, growing; skip near heavy locks and the foot region.
    # Heavy-lock and foot-window timings are looked up from the current EVENTS (no stale hard-coded times).
    heavy_cues = ("front_axle_lock", "rear_fold_settled", "hood_grille_lock", "cab_lift_lock", "shoulder_lock",
                  "arm_elbow_lock", "knee_lock", "shin_lock", "rear_wheel_pod_lock", "front_wheel_pod_lock")
    heavy = [event_time(c) for c in heavy_cues]
    foot_lo = event_time("footfall_left") - 0.30
    foot_hi = event_time("stance_lock") + 0.51
    k = 0
    while True:
        tt = 10.0 + k * BEAT
        if tt >= foot_hi:
            break
        skip = any(abs(tt - h) < 0.14 for h in heavy) or tt >= foot_lo
        if not skip:
            base = float(np.interp(tt, [10.0, 13.0, 17.0, 22.0, 24.75], [0.12, 0.16, 0.22, 0.30, 0.36]))
            accent = 1.15 if (k % 2 == 0) else 0.85
            low_pulse(st, tt, base * accent)
        k += 1
    # 2) Soft low drums in the build from 12.0, every half bar, growing until 22.0
    for j in range(8):
        tt = 12.0 + j * HALF_BAR
        if tt > 22.1:
            break
        amp = 0.10 + 0.10 * (tt - 12.0) / 10.0
        low_drum(st, tt, amp * (1.0 if j % 2 == 0 else 0.82), 84.0 - 0.5 * j, 46.0 - 0.3 * j, tau_env=0.24 + 0.01 * j, label=f"build_{j}")
    # 3) Bloom gentle heartbeat after the 25.10 ember pulse
    for j in range(4):
        tt = 25.10 + (j + 1) * HALF_BAR
        amp = [0.16, 0.14, 0.13, 0.11][j]
        low_pulse(st, tt, amp, f=43.5, tau=0.26, attack=0.04, second=0.24)
    # 4) Shimmer-section pulses 31.15 onward every beat, softly fading into the rest
    for k in range(9):
        tt = 31.15 + k * BEAT
        if tt > 36.86:
            break
        base = float(np.interp(tt, [31.15, 33.4, 36.8], [0.14, 0.18, 0.16]))
        accent = 1.10 if k % 2 == 0 else 0.90
        fade = 1.0 - 0.5 * smoothstep(np.clip((tt - 36.4) / 0.6, 0.0, 1.0))
        low_pulse(st, tt, base * accent * fade)
    # 5) Rebuild pulses from 37.60, rising; 37.00-37.50 has none (rest/breath)
    for k in range(7):
        tt = 37.60 + k * BEAT
        base = float(np.interp(tt, [37.6, 39.5, 41.6, 42.1], [0.12, 0.22, 0.34, 0.38]))
        accent = 1.10 if k % 2 == 0 else 0.90
        low_pulse(st, tt, base * accent)
    # 6) Hero pulses 42.35 onward (skip the one sitting on the 43.70 hit); soft accents at the hero lift / chord change
    for k in range(6):
        tt = 42.35 + k * BEAT
        if tt >= 46.20:
            break
        if abs(tt - TITLE_IN_END) < 0.14:
            continue
        base = float(np.interp(tt, [42.35, TITLE_IN_END, 46.0], [0.22, 0.24, 0.20]))
        accent = 1.10 if k % 2 == 0 else 0.90
        low_pulse(st, tt, base * accent, f=43.6, tau=0.28)
    low_drum(st, TITLE_IN_START, 0.10, f0=84.0, f1=50.0, tau_env=0.22, label="hero_lift")
    low_drum(st, 45.75, 0.13, f0=82.0, f1=46.0, tau_env=0.24, label="hero_f")
    apply_reverb(st, rng_for("music_pulse_reverb"), wet=0.30, length_s=1.5, decay_s=0.8, cutoff_hz=3500.0)

# ----------------------------------------------------------------------------- hero theme: low brass-like horn pad + original melody (ST_HRO)
HORN_BASE = 0.060
HORN_PANS = [0.0, -0.12, 0.12, -0.20, 0.20, -0.12, 0.12, -0.24, 0.24]
HORN_CHORDS = [
    dict(id="hero_horn_dm", a0=TITLE_IN_START, h0=42.85, r0=43.80, r1=44.40, gain=1.00,
         notes=[(36.71, 0.45), (73.42, 0.95), (87.31, 0.55), (110.0, 0.70), (146.83, 0.65), (174.61, 0.55)]),
    dict(id="hero_horn_bb", a0=44.15, h0=44.70, r0=45.50, r1=46.02, gain=1.00,
         notes=[(58.27, 0.55), (87.31, 0.60), (116.54, 0.95), (146.83, 0.70), (174.61, 0.60), (220.0, 0.45)]),
    dict(id="hero_horn_f", a0=45.50, h0=46.10, r0=TITLE_OUT_START, r1=TAIL_DARK_START, gain=1.00,
         notes=[(43.65, 0.45), (87.31, 0.82), (110.0, 0.60), (130.81, 0.72), (174.61, 0.60), (220.0, 0.45)]),
]

def add_horn_chord(st, hc, label, base_amp=HORN_BASE):
    """Low brass-like synth horn pad: saw-rich additive voice (10 harmonics, tilt 0.95), slow swell attack, 2.6 Hz vibrato, stereo L/R detune."""
    a0, h0, r0, r1 = hc["a0"], hc["h0"], hc["r0"], hc["r1"]
    n = max(16, int(round((r1 - a0) * SR)))
    i0 = int(round(a0 * SR))
    tl = np.arange(n, dtype=np.float64) / SR
    env = brick_env(a0 + tl, a0, h0, r0, r1)
    rng = rng_for(label)
    for idx, (f, wgt) in enumerate(hc["notes"]):
        amp = base_amp * hc["gain"] * wgt
        pan = HORN_PANS[idx % len(HORN_PANS)]
        centsL = float(rng.uniform(-0.0016, 0.0004))
        centsR = float(rng.uniform(-0.0004, 0.0016))
        wL = synth_voice(tl, f * (1.0 + centsL), rng, harmony=10, tilt=0.95, vib_hz=2.6, vib_depth=0.12)
        wR = synth_voice(tl, f * (1.0 + centsR), rng, harmony=10, tilt=0.95, vib_hz=2.9, vib_depth=0.12)
        gl, gr = pan_gains(pan)
        add_at_index(st, i0, wL * env * gl * amp, wR * env * gr * amp)

# ORIGINAL "EMBER SIGNAL" MELODY (authored in this script; 84 BPM, D Aeolian -> F relative-major lift):
#   beat 0 @ 42.35  A4 440.00 Hz (passing 5th of Dm)
#   beat 1 @ 43.065 C5 523.25 Hz (flat-7 colour)
#   beat 2 @ 43.78  D5 587.33 Hz (tonic, enters just after the 43.70 hero hit)
#   beat 3 @ 44.49  F5 698.46 Hz (heroic peak, 5th of Bb)
#   beat 4 @ 45.21  D5 587.33 Hz
#   beat 5 @ 45.92  C5 523.25 Hz (half-beat, over Fadd9)
#   beat 6 @ 46.28  A4 440.00 Hz (leads into the 46.70 title-out)
#   beat 7 @ 46.64  A4 440.00 Hz (held/fading out exactly at TAIL_DARK_START 47.20)
#   Contour: A4 - C5 - D5 - F5 - D5 - C5 - A4 ("rise to the heroic peak, fall back to the ember note").
MELODY_NOTES = [
    ("A4", 440.0, TITLE_IN_START, 0.75, 0.150),
    ("C5", 523.251, 43.065, 0.75, 0.150),
    ("D5", 587.330, 43.780, 0.80, 0.170),
    ("F5", 698.456, 44.490, 0.80, 0.190),
    ("D5", 587.330, 45.210, 0.75, 0.165),
    ("C5", 523.251, 45.920, 0.42, 0.150),
    ("A4", 440.0, 46.280, 0.40, 0.145),
    ("A4", 440.0, 46.640, 0.56, 0.125),
]

def lead_wave(t, f, rng):
    """Warm synth-lead voice: additive partials 1, .45, .22, .10, .05, slow 5.2 Hz FM vibrato, unit RMS."""
    amps = [1.0, 0.45, 0.22, 0.10, 0.05]
    vib_ph = float(rng.uniform(0, TWO_PI))
    w = np.zeros(len(t), dtype=np.float64)
    for k, a in enumerate(amps, start=1):
        w += a * np.sin(TWO_PI * k * f * t + float(rng.uniform(0, TWO_PI)) + k * 0.14 * np.sin(TWO_PI * 5.2 * t + vib_ph))
    return w / math.sqrt(0.5 * sum(a * a for a in amps))

def lead_env(t, dur):
    """Per-note lead envelope: quick smooth attack (25 ms), gentle decay/sustain, legato release over last 160 ms."""
    up = smoothstep(np.clip(t / 0.025, 0.0, 1.0))
    rel = min(0.16, dur * 0.35)
    down = 1.0 - smoothstep(np.clip((t - (dur - rel)) / rel, 0.0, 1.0))
    return up * down * (1.0 - 0.08 * (t / dur))

def build_hero_theme(st):
    """Hero section 42.35-47.20: low brass-like horn pad + melody (+octave doubling, stereo echo) + horn swell at 43.70."""
    for hc in HORN_CHORDS:
        add_horn_chord(st, hc, f"horn_{hc['id']}", base_amp=HORN_BASE)
    # horn swell at the 43.70 hero hit
    swell_hc = dict(id="hero_horn_swell", a0=TITLE_IN_END, h0=43.95, r0=44.12, r1=44.72, gain=0.58,
                    notes=[(73.42, 0.80), (110.0, 0.60), (146.83, 0.70), (174.61, 0.50), (220.0, 0.40), (293.66, 0.45)])
    add_horn_chord(st, swell_hc, "horn_hero_swell", base_amp=HORN_BASE)
    # melody notes (original "ember signal" motif)
    for idx, (name, f, start, dur, amp) in enumerate(MELODY_NOTES):
        r = rng_for(f"hero_melody_{idx}_{name}")
        i0 = int(round(start * SR))
        n = min(int(round(dur * SR)), N - i0)
        t = np.arange(n, dtype=np.float64) / SR
        env = lead_env(t, dur)
        wL = lead_wave(t, f * 0.9975, r)
        wR = lead_wave(t, f * 1.0025, r)
        gl, gr = pan_gains(0.10)
        add_st(st, start, wL * env * amp * gl, wR * env * amp * gr)
        # lower-octave doubling, slightly left, to give the melody a horn-like body
        oL = lead_wave(t, f * 0.5 * 0.9975, r)
        oR = lead_wave(t, f * 0.5 * 1.0025, r)
        go, go2 = pan_gains(-0.06)
        add_st(st, start, oL * env * amp * 0.28 * go, oR * env * amp * 0.28 * go2)
        # stereo echo at +0.33 s on the opposite side (not on final tail note)
        if idx <= 6:
            ie = int(round(start + 0.33 * SR))
            me = min(n, N - ie)
            if me > 0:
                pe = pan_gains(-0.12)
                add_st(st, start + 0.33, wL[:me] * env[:me] * amp * 0.28 * pe[0], wR[:me] * env[:me] * amp * 0.28 * pe[1])
    apply_reverb(st, rng_for("music_hero_reverb"), wet=1.05, length_s=3.2, decay_s=2.3, cutoff_hz=4800.0)

# ----------------------------------------------------------------------------- title / tail phrase cues that sit directly on the score's timed phrases
def cue_hero_title_in(stems, t0):
    """At 42.35 s (TITLE_IN_START): title-lift sheen layered over the hero melody/horn pad/wides (which begin exactly at TITLE_IN_START in build_hero_theme)."""
    st = stems[ST_HRO]
    rng = rng_for("hero_title_lift")
    dur = 1.50
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    env = smoothstep(np.clip(t / 0.35, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - 0.55) / 0.95, 0.0, 1.0)))
    for f, am, pn in [(440.0, 0.045, -0.30), (587.33, 0.040, 0.30), (698.46, 0.035, -0.20), (880.0, 0.030, 0.25), (1174.66, 0.025, -0.15)]:
        w = glass_voice(t, f, rng)
        gp = pan_gains(pn)
        add_st(st, t0, w * env * am * gp[0], w * env * am * gp[1])

def cue_tail_decay_start(stems, t0):
    """At 46.80 s (just after TITLE_OUT_START 46.70): soft warm ember-residue chord (A3/D4/F4/A4) + gentle air wash, fully decaying at TAIL_DARK_START 47.20."""
    st = stems[ST_HRO]
    rng = rng_for("tail_decay_start")
    i0 = int(round(t0 * SR))
    n = min(int(round((TAIL_DARK_START - t0) * SR)), N - i0)
    t = np.arange(n, dtype=np.float64) / SR
    env = smoothstep(np.clip(t / 0.10, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - 0.20) / 0.20, 0.0, 1.0)))
    for f, am, pn in [(220.0, 0.060, -0.20), (293.66, 0.060, 0.20), (349.23, 0.050, -0.15), (440.0, 0.050, 0.25)]:
        wL = lead_wave(t, f * 0.997, rng)
        wR = lead_wave(t, f * 1.003, rng)
        gl, gr = pan_gains(pn)
        add_st(st, t0, wL * env * am * gl, wR * env * am * gr)
    L, R = stereo_noise(n, rng_for("tail_decay_start:air"), 300.0, 1800.0, p=3.0, corr=0.15)
    envn = smoothstep(np.clip(t / 0.10, 0.0, 1.0)) * (1.0 - smoothstep(np.clip((t - 0.20) / 0.20, 0.0, 1.0)))
    pe = pan_gains(0.0)
    add_st(st, t0, L * envn * pe[0] * 0.05, R * envn * pe[1] * 0.05)

# ----------------------------------------------------------------------------- pipeline: stem registry, reverb beds, balance, master
CUE_REGISTRY = {name: globals().get("cue_" + name) for name in EVENT_STEM}
_missing_cues = [name for name, fn in CUE_REGISTRY.items() if not callable(fn)]
assert not _missing_cues, f"missing cue builders: {_missing_cues}"
assert len(CUE_REGISTRY) == len(EVENTS) == 46
assert {e[1] for e in EVENTS} == set(CUE_REGISTRY)

# Per-stem balance multipliers chosen from the section/stem diagnostics so the original score is the main body (music energy ~60-65 % of the mix), mechanical detail stays clearly audible, feet/stance peak at about -1.3 dBFS, and the 37.0-37.5 rest dips about 4 dB below the bloom.
STEM_TRIM = {
    ST_AMB: 0.40, ST_TRK: 0.50, ST_DET: 0.85, ST_AXL: 0.72, ST_FRM: 0.70,
    ST_FT: 1.12, ST_EYE: 0.85, ST_ARM: 0.90,
    ST_DRN: 1.00, ST_ARP: 1.45, ST_PLS: 0.80, ST_SHM: 1.00, ST_HRO: 0.75,
}

SFX_REVERB = {
    ST_TRK: dict(wet=0.22, length=1.4, decay=0.65, cutoff=3200.0),
    ST_DET: dict(wet=0.30, length=1.8, decay=0.75, cutoff=3600.0),
    ST_AXL: dict(wet=0.28, length=1.6, decay=0.65, cutoff=3200.0),
    ST_FRM: dict(wet=0.30, length=1.8, decay=0.75, cutoff=3400.0),
    ST_EYE: dict(wet=0.50, length=2.6, decay=1.35, cutoff=4200.0),
    ST_FT: dict(wet=0.28, length=2.0, decay=0.90, cutoff=3000.0),
    ST_ARM: dict(wet=0.28, length=1.6, decay=0.65, cutoff=3400.0),
}

ONSET_ENERGY = {}

def build_all_stems():
    """Synthesize every stem, dispatch all 46 EVENTS cues at int(round(time_s*SR)), add room/hall convolution, apply balance trims."""
    stems = srgb_stem()
    build_ambience(stems[ST_AMB])
    build_drone_pad(stems[ST_DRN])
    build_arp(stems[ST_ARP])
    build_shimmer(stems[ST_SHM])
    build_hero_theme(stems[ST_HRO])
    build_pulse_drums(stems[ST_PLS])
    ONSET_ENERGY.clear()
    for time_s, cue, subject, desc in EVENTS:
        fn = CUE_REGISTRY[cue]
        st = stems[EVENT_STEM[cue]]
        i0 = int(round(float(time_s) * SR))
        j1 = min(i0 + int(round(0.40 * SR)), N)
        before = st[:, i0:j1].copy()
        fn(stems, float(time_s))          # exact trigger: first sample written at i0
        delta = st[:, i0:j1] - before
        ONSET_ENERGY[cue] = float(math.sqrt(float(np.mean(delta * delta))))
    for name, cfg in SFX_REVERB.items():
        apply_reverb(stems[name], rng_for("room_reverb_" + name), wet=cfg["wet"], length_s=cfg["length"], decay_s=cfg["decay"], cutoff_hz=cfg["cutoff"])
    for k in STEM_ORDER:
        stems[k] *= STEM_TRIM[k]
    return stems

def stereo_stats(x):
    """Pearson L/R correlation + side/mid RMS ratio (decorrelation evidence) for a stereo buffer."""
    l = np.asarray(x[0], dtype=np.float64)
    r = np.asarray(x[1], dtype=np.float64)
    sl = float(np.std(l))
    sr = float(np.std(r))
    if sl < 1e-12 or sr < 1e-12:
        corr = 1.0
    else:
        corr = float(np.mean((l - np.mean(l)) * (r - np.mean(r))) / (sl * sr))
    mid = 0.5 * (l + r)
    side = 0.5 * (l - r)
    mid_rms = float(np.sqrt(np.mean(mid * mid)))
    side_rms = float(np.sqrt(np.mean(side * side)))
    return dict(lr_correlation=round(corr, 5), side_to_mid_rms_ratio=round(side_rms / max(mid_rms, 1e-12), 5),
                left_rms=round(float(np.sqrt(np.mean(l * l))), 5), right_rms=round(float(np.sqrt(np.mean(r * r))), 5))

def soft_limit(x, knee=0.80, ceiling=0.885):
    """Symmetric soft-knee limiter: transparent below knee; tanh knee->ceiling above it (ceiling = 0.885 < 0.891)."""
    ax = np.abs(x)
    y = x.copy()
    mask = ax > knee
    if np.any(mask):
        yy = knee + (ceiling - knee) * np.tanh((ax[mask] - knee) / (ceiling - knee))
        y[mask] = np.sign(x[mask]) * yy
    return y, int(np.count_nonzero(mask))

def _rms_db(x):
    x = np.asarray(x, dtype=np.float64)
    r = float(np.sqrt(np.mean(x * x)))
    return 20.0 * math.log10(max(r, 1e-12))

SECTION_RANGES = [
    ("entry_drive 0.00-4.80", P["entry_drive"][0], P["entry_drive"][1]),
    ("detail beats 4.80-9.35", P["entry_drive"][1], P["front_axle_unlock"][0]),
    ("morph build 9.35-25.00", P["front_axle_unlock"][0], P["humanoid_reveal"][0]),
    ("romantic bloom 25.00-31.00", P["humanoid_reveal"][0], P["humanoid_reveal"][1]),
    ("shimmer 31.00-37.00", P["head_chest_reveal"][0], P["head_chest_reveal"][1]),
    ("rest/breath 37.00-37.50", P["forearm_pre_hold"][0], P["forearm_pre_hold"][1]),
    ("rebuild 37.50-42.35", P["forearm_pre_hold"][1], TITLE_IN_START),
    ("hero 42.35-46.70", TITLE_IN_START, TITLE_OUT_START),
    ("title-out release 46.70-47.20", TITLE_OUT_START, TAIL_DARK_START),
    ("tail dark 47.20-48.00", TAIL_DARK_START, TAIL_DARK_END),
]

def diagnostics(stems):
    """Print stem balance, section dynamics, stereo width and loudest raw samples (pre-master) for tuning."""
    mix = np.zeros((2, N), dtype=np.float64)
    for k in STEM_ORDER:
        mix += stems[k]
    print("--- stem diagnostics (trimmed raw, no master fade/gain yet) ---")
    for k in STEM_ORDER:
        ss = stereo_stats(stems[k])
        print(f"{k:20s} rms={_rms_db(stems[k]):6.2f} dBFS  peak={float(np.max(np.abs(stems[k]))):.3f}  corr={ss['lr_correlation']:.3f}  side/mid={ss['side_to_mid_rms_ratio']:.3f}")
    print("--- raw mix sections (RMS dBFS / peak amp) ---")
    for name, a, b in SECTION_RANGES:
        i0 = int(round(a * SR)); i1 = min(int(round(b * SR)), N)
        seg = mix[:, i0:i1]
        print(f"{name:30s} rms={_rms_db(seg):6.2f} dBFS  peak={float(np.max(np.abs(seg))):.3f}")
    ax = np.abs(mix)
    idx = np.unravel_index(np.argmax(ax), ax.shape)
    print(f"raw mix: rms={_rms_db(mix):.2f} dBFS, peak={float(ax[idx]):.4f} at t={idx[1]/SR:.4f}s ch={idx[0]}")
    print("--- stereo (raw mix) ---")
    print("master candidate:", stereo_stats(mix))
    print("--- cue onset energy RMS within first 0.40 s after trigger ---")
    for cue in CUE_REGISTRY:
        print(f"{cue:24s} onset_delta_rms={ONSET_ENERGY.get(cue, 0.0):.5f}")

# ----------------------------------------------------------------------------- tail-dark shaping and final master (fade, balance, soft limiter, PCM)
TARGET_RMS_DBFS = -20.0
TARGET_RMS_AMP = 10.0 ** (TARGET_RMS_DBFS / 20.0)   # 0.100 amplitude
HEAD_FADE_S = 0.30
TAIL_FADE_START = 47.5
TAIL_FINAL_CAP = 0.10
KNEE_AMP = 0.80
CEILING_AMP = 0.885   # stays below the requested 0.891 (-1.0 dBFS) ceiling

def shape_tail(stems):
    """47.20-48.00 gate: from TAIL_DARK_START onward only low-frequency residue (below ~320 Hz) remains.
    - ARP/SHM/HRO (high/mid music) fade smoothly to zero from TITLE_OUT_START 46.70 to TAIL_DARK_START 47.20.
    - drone stem (DRN) is tapered to 55 % by 47.20 and cross-faded to a 300 Hz low-passed copy over 47.10-47.20 (complete at TAIL_DARK_START).
    - ambience (AMB) is cross-faded to a 320 Hz low-passed copy over 47.10-47.20 (hum/low rumble only).
    - pulses (PLS) only carry the low 47.20 sub gate and decaying low drum residue; measured high-band energy after 47.20 is 0.
    In-place on the trimmed stems (float64)."""
    t = np.arange(N, dtype=np.float64) / SR
    span = TAIL_DARK_START - TITLE_OUT_START  # 0.50 s
    gate = 1.0 - smoothstep(np.clip((t - TITLE_OUT_START) / span, 0.0, 1.0))
    for k in (ST_ARP, ST_SHM, ST_HRO):
        stems[k] *= gate[None, :]
    rel = 1.0 - 0.45 * smoothstep(np.clip((t - TITLE_OUT_START) / span, 0.0, 1.0))
    stems[ST_DRN] *= rel[None, :]
    w = smoothstep(np.clip((t - (TAIL_DARK_START - 0.10)) / 0.10, 0.0, 1.0))
    for k, c in ((ST_DRN, 300.0), (ST_AMB, 320.0)):
        loL = fft_filter(stems[k][0].copy(), lambda f: 1.0 / (1.0 + (f / c) ** 4))
        loR = fft_filter(stems[k][1].copy(), lambda f: 1.0 / (1.0 + (f / c) ** 4))
        stems[k][0] = stems[k][0] * (1.0 - w) + loL * w
        stems[k][1] = stems[k][1] * (1.0 - w) + loR * w
    return stems

def master_and_quantize(stems):
    """Master chain: sum trimmed stems -> smooth 0.30 s head fade -> 47.2 s tail-dark gate ->
    joint solve of global gain (overall RMS -20.0 dBFS) and last-0.5 s cap (<= 0.10) ->
    soft-knee limiter (knee 0.80, ceiling 0.885) -> int16 PCM quantization.
    Returns pre-limit float mix, final float mix, int16 master and int16 stems (same common gain/env)."""
    t = np.arange(N, dtype=np.float64) / SR
    mix = np.zeros((2, N), dtype=np.float64)
    for k in STEM_ORDER:
        mix += stems[k]
    if not np.all(np.isfinite(mix)):
        raise ValueError("NaN/inf detected in stem mix before master")
    head = smoothstep(np.clip(t / HEAD_FADE_S, 0.0, 1.0))
    base = mix * head[None, :]
    ti = int(round(TAIL_FADE_START * SR))
    span = TAIL_FADE_START - TAIL_DARK_START
    u = np.clip((t - TAIL_FADE_START) / (spec.DURATION - TAIL_FADE_START), 0.0, 1.0)
    g = TARGET_RMS_AMP / float(np.sqrt(np.mean(base * base)))
    S = 1.0
    env = np.ones(N, dtype=np.float64)
    y = None
    lim_n = 0
    for it in range(14):
        tailmax = float(np.max(np.abs(base[:, ti:]))) * g
        S = min(1.0, TAIL_FINAL_CAP / max(tailmax, 1e-12))
        env = np.where(t < TAIL_DARK_START, 1.0,
                       np.where(t < TAIL_FADE_START,
                                1.0 - (1.0 - S) * smoothstep(np.clip((t - TAIL_DARK_START) / span, 0.0, 1.0)),
                                S * (1.0 - u) ** 2))
        x = mix * (head * env)[None, :] * g
        y, lim_n = soft_limit(x, KNEE_AMP, CEILING_AMP)
        r = float(np.sqrt(np.mean(y * y)))
        if abs(r - TARGET_RMS_AMP) <= 0.0004:
            break
        g *= TARGET_RMS_AMP / r
    # int16 PCM (round-to-nearest; explicit clip guard)
    pcm = np.clip(np.round(y * 32768.0), -32768, 32767).astype(np.int16)
    stems_final = {}
    stem_pcm = {}
    for k in STEM_ORDER:
        sf = stems[k] * (head * env)[None, :] * g
        # safety: an individual stem must never exceed full scale after balance
        sf = np.clip(sf, -0.995, 0.995)
        stems_final[k] = sf
        stem_pcm[k] = np.round(sf * 32768.0).astype(np.int16)
    pre_limit_over = int(np.count_nonzero(np.abs(x) >= 1.0))
    clip_count = int(np.count_nonzero(np.abs(y) >= 1.0)) + int(np.count_nonzero(np.abs(pcm) >= 32767))
    return dict(mix_raw=mix, base=base, env=env, head=head, gain=g, y=y, pcm=pcm,
                stems_final=stems_final, stem_pcm=stem_pcm, limiter_samples=lim_n,
                pre_limit_peak=float(np.max(np.abs(x))), tail_env_at_47_5=S,
                pre_limit_over_one=pre_limit_over, clip_count=clip_count)

# ----------------------------------------------------------------------------- WAV writing / self-checks / ffprobe
MUSIC_STEMS = (ST_DRN, ST_ARP, ST_PLS, ST_SHM, ST_HRO)
FFPROBE_PATH = ROOT / ".tools/npm/node_modules/.pnpm/ffprobe-static@3.1.0/node_modules/ffprobe-static/bin/darwin/arm64/ffprobe"

def write_wav_pcm(path, pcm):
    """Write stereo 16-bit PCM little-endian WAV (48 kHz). pcm shape (2, N) -> interleaved L,R per frame."""
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(pcm)
    if arr.shape != (2, N):
        raise ValueError(f"expected pcm shape (2,{N}), got {arr.shape}")
    interleaved = np.ascontiguousarray(arr.T).astype("<i2", copy=False).reshape(-1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(interleaved.tobytes())
    return interleaved

def wave_check(path, expected_frames=N, expected_channels=2, expected_rate=SR):
    """Re-open a WAV with the stdlib wave module and return header + PCM sanity stats."""
    with wave.open(str(path), "rb") as w:
        nch = w.getnchannels()
        sw = w.getsampwidth()
        rate = w.getframerate()
        nf = w.getnframes()
        comp = w.getcomptype()
        raw = w.readframes(nf)
    arr = np.frombuffer(raw, dtype="<i2").reshape(nf, nch)
    f = arr.astype(np.float64) / 32768.0
    ok = nch == expected_channels and sw == 2 and rate == expected_rate and nf == expected_frames and comp == "NONE"
    return dict(ok=bool(ok), channels=int(nch), sampwidth_bits=int(sw * 8), sample_rate=int(rate), frames=int(nf),
                comptype=str(comp), duration_seconds=round(nf / rate, 6), raw_bytes=len(raw), file_bytes=path.stat().st_size,
                peak_amplitude=round(float(np.max(np.abs(f))), 6), peak_dbfs=round(20.0 * math.log10(max(float(np.max(np.abs(f))), 1e-12)), 2),
                rms_dbfs=round(20.0 * math.log10(max(float(np.sqrt(np.mean(f * f))), 1e-12)), 2),
                min_int16=int(arr.min()), max_int16=int(arr.max()))

def ffprobe_check(path):
    """Run the bundled ffprobe on the master WAV and validate codec / sample rate / channels / duration."""
    if not FFPROBE_PATH.exists():
        return dict(ok=False, error=f"ffprobe not found at {FFPROBE_PATH}")
    cmd = [str(FFPROBE_PATH), "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]
    cp = subprocess.run(cmd, capture_output=True, text=True)
    if cp.returncode != 0:
        return dict(ok=False, returncode=cp.returncode, stderr=cp.stderr.strip(), command=cmd)
    doc = json.loads(cp.stdout)
    astreams = [s for s in doc.get("streams", []) if s.get("codec_type") == "audio"]
    st = astreams[0] if astreams else {}
    fmt = doc.get("format", {})
    codec = str(st.get("codec_name", ""))
    rate = int(st.get("sample_rate", 0))
    ch = int(st.get("channels", 0))
    dur_s = float(st.get("duration", fmt.get("duration", 0.0)))
    ok = codec == "pcm_s16le" and rate == SR and ch == 2 and abs(dur_s - spec.DURATION) < 0.0005
    return dict(ok=bool(ok), returncode=cp.returncode, command=cmd,
                codec_name=codec, codec_long_name=st.get("codec_long_name", ""), codec_type=st.get("codec_type", ""),
                sample_rate=rate, channels=ch, channel_layout=st.get("channel_layout", ""), sample_fmt=st.get("sample_fmt", ""),
                bit_rate=int(st.get("bit_rate", fmt.get("bit_rate", 0))), stream_duration_s=dur_s,
                nb_frames=st.get("nb_frames", None), format_name=fmt.get("format_name", ""), format_duration_s=float(fmt.get("duration", 0.0)),
                format_size_bytes=int(fmt.get("size", 0)))

def high_band_energy_ratio(x, t_start, cutoff_hz=500.0):
    """Fraction of spectral power above cutoff_hz in the stereo signal from t_start onwards (FFT power spectrum)."""
    seg = np.asarray(x[:, int(round(t_start * SR)):int(round(spec.DURATION * SR))], dtype=np.float64)
    n = seg.shape[1]
    fr = np.fft.rfftfreq(n, 1.0 / SR)
    p = np.abs(np.fft.rfft(seg[0])) ** 2 + np.abs(np.fft.rfft(seg[1])) ** 2
    tot = float(np.sum(p))
    hi = float(np.sum(p[fr >= cutoff_hz]))
    return round(hi / max(tot, 1e-18), 8)

def music_structure_report():
    """Structured description of the original score: tempo, harmony timeline, sections, melody, layers."""
    ch_prog = [f"{ch['id']} (attack {ch['a0']:.2f} s -> release end {ch['r1']:.2f} s, gain {ch['gain']})" for ch in CHORDS]
    melody = []
    for name, f, start, dur, amp in MELODY_NOTES:
        melody.append(dict(note=name, hz=round(float(f), 3), midi=round(69.0 + 12.0 * math.log2(f / 440.0), 2),
                           start_s=round(float(start), 3), duration_s=round(float(dur), 3), end_s=round(float(start + dur), 3),
                           velocity_amp=float(amp)))
    sections = [
        dict(section="Wet-terminal overture / entry_drive", range_s=[0.0, 4.8], harmony="Dm(add9): D2 A2 D3 F3 A3 D4 E4 F4 A4",
             layers=["continuous D/A drone fades in from t=0", "soft string-like synth pad Dm(add9), attack 0.20-1.30 s",
                     "no arpeggio, no pulses, no drums; truck idle / air-brake / settle SFX and wet ambience sit on top"]),
        dict(section="Detail-beat bed", range_s=[4.8, 9.35], harmony="Bbmaj7(add9): F2 Bb2 D3 F3 A3 C4 D4 F4 A4 C5",
             layers=["pad continues under S_B/S_C/S_D; glass/glimmer off; grille ping, livery whoosh, stack sizzle ride above"]),
        dict(section="Transformation build (S_E -> S_F)", range_s=[9.35, 25.0],
             harmony="Gm(add9) -> Dm(add9) -> Bbmaj7(add9) -> Dm(add9) climax",
             layers=["synth arpeggio plucks start at 10.00 s on eighth notes (0.35714 s), 0.30 -> 0.92 swelling",
                     "44 Hz low pulse every 84-BPM beat from 10.00 s (growing, skipped within 140 ms of heavy locks / inside 22.75-24.76 to leave the foot region clean)",
                     "soft low drums from 12.00 s every half bar (1.42857 s), growing to 22.00 s",
                     "wide pads/drone grow to 1.0-1.15 gain; no pulse/drum hits at 24.25 foot stance lock; ember pulse at 25.10 begins the bloom"]),
        dict(section="Open romantic chord bloom (S_G reveal)", range_s=[25.0, 31.0], harmony="F(add9) -> C(add9)",
             layers=["wide string-like pad bloom F(add9) 24.85-29.00 then C(add9) 28.40-31.25",
                     "glass overtone chords from 25.05 s, crystal glints every ~0.6 s, flowing eighth-note arpeggio from 25.42 s",
                     "ember pulse at 25.10 s and gentle half-bar heartbeat pulses 26.53/27.96/29.39/30.82"]),
        dict(section="Blue-eye / core shimmer reveal (S_H)", range_s=[31.0, 37.0],
             harmony="Dm(add9) -> Bbmaj7(add9)",
             layers=["Dm add9 pad 31.05-34.70 then Bbmaj7 add9 34.30-37.20, thinning into the rest",
                     "high glass overtone chords (up to D7 2349.3 Hz), crystal glints, airy shimmer noise bed (5-11 kHz, decorrelated)",
                     "quarter-note high arpeggio 31.60-36.60, 44 Hz low pulse every beat from 31.15 s (fading before 37.0)",
                     "sonar ping at 31.15 s and core resonance cluster (33.40 s + throb) sit above this bed"]),
        dict(section="Miniature REST / BREATH (forearm_pre_hold)", range_s=[37.0, 37.5], harmony="no chord change: drone only",
             layers=["all pad chords released before 37.0; arpeggio, pulses, drums and shimmer are silent in 37.0-37.5",
                     "drone automation dips from 0.85 to 0.20 (at 37.05-37.50) and swells back by 38.0",
                     "soft synthetic breath: decorrelated 500-2600 Hz air swell 37.02-37.48 + tiny low D3/A2 sigh",
                     "ambience/hum continue; a drip at 37.22 s keeps the room alive; section RMS dips ~4 dB below the bloom"]),
        dict(section="Rebuild / crescendo (S_I forearm -> S_J)", range_s=[37.5, 42.35],
             harmony="Dm(add9) -> Bbmaj7(add9) -> Gm(add9) -> C(add9) lift",
             layers=["arpeggio resumes at 37.60 s on eighth notes, 0.40 -> 0.88 crescendo, echo panned opposite",
                     "44 Hz pulse every beat from 37.60 s, 0.12 -> 0.38; no pulse in the 37.0-37.5 rest",
                     "glass chords + glints return from 37.60 s; pads grow into the C(add9) lift (41.35-42.60)",
                     "forearm servo (37.50), two-stage plate slide (38.10), wrist (39.50), 8 finger ticks (40.30), plate lock (40.60), final lock (41.50) layer above"]),
        dict(section="HERO THEME (title negative space)", range_s=[42.35, 46.70],
             harmony="Dm(add9) 42.35-44.50 -> Bbmaj7(add9) 44.15-46.05 -> F(add9) 45.50-47.20",
             layers=["original melody A4-C5-D5-F5-D5-C5-A4 on 84 BPM beats from TITLE_IN_START 42.35 s, centre-right +0.10, with lower-octave doubling and +0.33 s opposite-side echo (echo omitted on final note)",
                     "low brass-like synth horn pad: Dm 42.35-44.40, Bb 44.15-46.02, F 45.50-47.20; saw-rich 10-harmonic voices, 2.6 Hz vibrato, stereo detune",
                     "wide string-like pads + glass overtone chords + hero title-lift sheen at 42.35 s",
                     "hero hit at 43.70 s (TITLE_IN_END): 88->40 Hz low drum (0.62 s decay) + kick body + decorrelated cymbal/air bloom + D low tom ring + horn swell + pad swell (293.66/349.23/440/587.33/659.25/880/1174.66 Hz) + glass glint at 43.70 s",
                     "low pulses 42.35-45.92 + soft drum accents at 42.35 and 45.75 (no pulse at 43.70 to leave the hit clean)",
                     "soft hero ostinato quarter-note arpeggio 42.42-45.99"]),
        dict(section="Title-out release", range_s=[46.70, 47.20],
             layers=["chord pads/horn/arpeggio/shimmer are gated smoothly from TITLE_OUT_START 46.70 s to TAIL_DARK_START 47.20 s",
                     "final A4 melody note started 46.64 s, 0.56 s long, releases exactly at 47.20 s; tail_decay_start cue at 46.80 s adds warm ember residue A3/D4/F4/A4 + air wash decaying by 47.20 s; soft glint at 46.86 s"]),
        dict(section="Tail dark / low-frequency close (TAIL_DARK)", range_s=[47.20, 48.00], harmony="no chords; low drone only",
             layers=["low-frequency close cue at 47.20 s: 38->31 Hz downward glide (0.50 s decay), 73.42 Hz body, wide detuned L/R",
                     "the drone stem is x-faded to a 300 Hz low-pass copy and ambience to a 320 Hz low-pass copy over 47.10-47.20 s (complete at TAIL_DARK_START); all high/mid music stems are zero from 47.20 s",
                     "only PLS low sub gate + low-passed drone/ambience remain; global roll-off starts at 47.50 s, last 0.5 s peak <= 0.10, last 10 ms essentially zero"]),
    ]
    return dict(
        title="EMBER SIGNAL - original score, composed inside scripts/generate_audio.py",
        bpm=84.0, beat_seconds=round(BEAT, 7), eighth_note_seconds=round(EIGHTH, 7), half_bar_seconds=round(HALF_BAR, 7),
        meter_feel="4/4; accents every 4 eighth notes; hero melody on quarter-note beats",
        key_mode="D Aeolian (D minor) with F relative-major / add9 lifts; harmonic progression i-vi-III-VII-i with modal add9 colour",
        harmony_progression=ch_prog,
        chord_map_note="CHORDS windows overlap at boundaries for smooth crossfades; a0/h0/r0/r1 are attack start / hold start / release start / release end in seconds.",
        hero_melody=dict(
            name="EMBER SIGNAL motif (original, composed in this script)",
            contour="A4 -> C5 -> D5 -> F5 -> D5 -> C5 -> A4 (rise to the heroic F5 peak on beat 3, fall back through D5/C5 to the ember A4)",
            notes=melody,
            doubling="each note doubled one octave lower (0.28x, pan -0.06) and echoed at +0.33 s opposite (0.28x, pan -0.12) for the first 7 notes",
        ),
        hero_timing=dict(title_in_s=TITLE_IN_START, title_in_end_hero_hit_s=TITLE_IN_END, title_out_start_s=TITLE_OUT_START,
                         title_out_end_s=TITLE_OUT_END, tail_dark_start_s=TAIL_DARK_START, tail_dark_end_s=TAIL_DARK_END),
        layers=["music_drone_pad: continuous D/A drone + string-like pad chords + hero pad swell + rest breath",
                "music_arp: swelling synth arpeggio plucks (build, bloom, shimmer, rebuild, soft hero ostinato)",
                "music_pulse_drums: 44 Hz heartbeat pulses, soft low drums, ember pulse, hero hit, closing sub gate",
                "music_shimmer: glass overtone chords, crystalline glints, decorrelated high air shimmer",
                "music_hero_theme: original melody + low brass-like synth horn pad + 43.70 horn swell + 42.35 title-lift sheen + 46.80 ember residue"],
        sections=sections,
        timing_source="Cue triggers: scripts/ember_spec.py EVENTS only (runtime read, 46 entries, order preserved). Music section boundaries: PHASES + TITLE_* / TAIL_DARK_* constants (read-only import; unchanged in the re-authored spec).",
    )

def build_report(res, wave_info, ffprobe_info, master_rel="audio/ember_signal_audio.wav"):
    """Assemble audio_report.json content from final int16 PCM + stems + verification results."""
    pf = res["pcm"].astype(np.float64) / 32768.0
    peak = float(np.max(np.abs(pf)))
    rms = float(np.sqrt(np.mean(pf * pf)))
    peak_db = 20.0 * math.log10(max(peak, 1e-12))
    rms_db = 20.0 * math.log10(max(rms, 1e-12))

    alignment = []
    for i, (time_s, cue, subject, desc) in enumerate(EVENTS):
        ts = float(time_s)
        fr = int(spec.frame_at(ts))
        frame_time = (fr - 1) / FPS
        offset = abs(ts - frame_time)
        i0 = int(round(ts * SR))
        pan = EVENT_PAN[cue]
        alignment.append(dict(
            index=i + 1, time_s=round(ts, 4), frame=fr, frame_time_s=round(frame_time, 6), offset_s=round(offset, 6),
            stem=EVENT_STEM[cue], cue=cue, subject=subject, description=desc,
            pan=pan, pan_note=EVENT_PAN_NOTE[cue],
            scheduled_sample_index=i0, trigger_time_s=round(i0 / SR, 6), trigger_vs_spec_s=round(abs(i0 / SR - ts), 6),
            onset_window_seconds=0.40, onset_window_rms_delta=round(float(ONSET_ENERGY.get(cue, 0.0)), 5),
        ))
    max_offset = max(a["offset_s"] for a in alignment)

    dynamics = []
    for name, a, b in SECTION_RANGES:
        i0, i1 = int(round(a * SR)), min(int(round(b * SR)), N)
        seg = pf[:, i0:i1]
        music_sum = np.zeros_like(seg)
        for k in MUSIC_STEMS:
            music_sum += res["stems_final"][k][:, i0:i1]
        e_tot = float(np.sum(seg * seg)); e_mus = float(np.sum(music_sum * music_sum))
        dynamics.append(dict(section=name, start_s=a, end_s=b,
                              rms_dbfs=round(_rms_db(seg), 2), peak_amplitude=round(float(np.max(np.abs(seg))), 4),
                              music_only_rms_dbfs=round(_rms_db(music_sum), 2),
                              music_energy_share=round(e_mus / max(e_tot, 1e-18), 4)))
    music_all = sum(res["stems_final"][k] for k in MUSIC_STEMS)
    music_energy_share = round(float(np.sum(music_all * music_all) / max(float(np.sum(res["y"] * res["y"])), 1e-18)), 4)

    stems = list(STEM_ORDER)
    stem_files = [f"audio/stems/{k}.wav" for k in STEM_ORDER]
    stem_stats = {}
    for k in STEM_ORDER:
        s = res["stem_pcm"][k].astype(np.float64) / 32768.0
        ss = stereo_stats(s)
        stem_stats[k] = dict(file=f"audio/stems/{k}.wav", is_music=(k in MUSIC_STEMS), description=STEM_DESCRIPTION[k],
                             rms_dbfs=round(_rms_db(s), 2), peak_amplitude=round(float(np.max(np.abs(s))), 4),
                             lr_correlation=ss["lr_correlation"], side_to_mid_rms_ratio=ss["side_to_mid_rms_ratio"],
                             left_rms=ss["left_rms"], right_rms=ss["right_rms"])

    mss = stereo_stats(pf)
    master_stereo = dict(lr_correlation=mss["lr_correlation"], side_to_mid_rms_ratio=mss["side_to_mid_rms_ratio"],
                         left_rms_dbfs=round(20.0 * math.log10(max(mss["left_rms"], 1e-12)), 2),
                         right_rms_dbfs=round(20.0 * math.log10(max(mss["right_rms"], 1e-12)), 2))

    ti05 = int(round(TAIL_FADE_START * SR))
    ti_dark = int(round(TAIL_DARK_START * SR))
    tail05 = pf[:, ti05:]
    tail10 = pf[:, -int(round(0.010 * SR)):]
    taildark = pf[:, ti_dark:]
    tail05_max = float(np.max(np.abs(tail05)))
    tail10_max = float(np.max(np.abs(tail10)))
    last_samp = float(np.max(np.abs(pf[:, -1])))
    first_samp = float(np.max(np.abs(pf[:, 0])))
    high_ratio = high_band_energy_ratio(pf, TAIL_DARK_START, 500.0)
    head50 = pf[:, :int(round(0.050 * SR))]

    interleaved = np.ascontiguousarray(res["pcm"].T).astype("<i2", copy=False).reshape(-1)
    pcm_sha256 = hashlib.sha256(interleaved.tobytes()).hexdigest()

    notes = (
        "ORIGINALITY: every sample in this project was synthesized inside scripts/generate_audio.py from scratch using only Python stdlib + NumPy. "
        "No external audio files, recordings, commercial sample packs, film music, downloaded stems or third-party generators are read or used. "
        "The score (84 BPM D Aeolian / F-major lifts, chord progression, pulsing/arpeggio/pad/horn layers, hero melody A4-C5-D5-F5-D5-C5-A4) is authored here (CHORDS, MELODY_NOTES, ARP_SEGMENTS, GLINT schedule). "
        "Mechanical/ambient sound design is built from additive damped sine partials, downward-swept sine thuds, inharmonic metal modes, phase-integrated servo sweeps, stick-slip creak grains, band-shaped Gaussian noise, and transient + decay envelopes; "
        "stereo width comes from decorrelated L/R noise, detuned/phase-offset L/R oscillator pairs, pan-spread voices and constant-power panning; "
        "all filters are self-written zero-phase FFT magnitude shaping (Butterworth-like band responses) and all rooms/halls are self-written FFT convolution reverb using synthetic stereo impulse responses (decaying noise + sparse early reflections). "
        "EVENTS are placed at int(round(time_s*48000)) without moving any spec time; the frame offsets in event_alignment are purely the nearest-24fps-frame quantization. "
        "Master chain: head smooth fade 0.30 s; stem balance trims; 47.2-48.0 low-only gate (300/320 Hz low-pass crossfade completed at 47.20 s + high-stem fade from TITLE_OUT_START); joint solve of global gain (target RMS -20.0 dBFS) and last-0.5 s cap 0.10; symmetric tanh soft-knee limiter (knee 0.80, ceiling 0.885); int16 round-to-nearest quantization."
    )
    report = dict(
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        sample_rate=SR, channels=2, duration_seconds=48.0, samples=N, dtype="int16", bit_depth=16, wav_codec="pcm_s16le",
        master=master_rel,
        peak_amplitude=round(peak, 6), peak_dbfs=round(peak_db, 2),
        rms_amplitude=round(rms, 6), rms_dbfs=round(rms_db, 2),
        clip_count=int(res["clip_count"]), nonfinite_count=0, pre_limit_over_one_samples=int(res["pre_limit_over_one"]),
        event_count=len(EVENTS), event_alignment=alignment, max_offset_s=round(max_offset, 6),
        frame_quantization_bound_s=round(1.0 / (2.0 * FPS), 6),
        timing_source="scripts/ember_spec.py EVENTS (re-authored schedule after geometry collision work; read at runtime, 46 entries, order preserved). Every cue is written at int(round(time_s*48000)); no spec time is moved or re-quantized in the generator.",
        events_digest=EVENTS_DIGEST, events_time_values=[round(float(t), 4) for t, _c, _s, _d in EVENTS],
        timing_note="Only cue trigger times changed with the new EVENTS; chord map, 84 BPM arps/pulses, melody, synth timbres, reverbs and master chain are unchanged. Bed lengths for rear_slide_start -> rear_fold_settled and cab_hydraulic_lift -> cab_lift_lock, and pulse-skip windows, are now derived from the current EVENTS instead of old literals.",
        stems=stems, stem_files=stem_files, stem_stats=stem_stats,
        stereo=dict(master=master_stereo, note="L/R correlations < 1 across music/ambience stems; decorrelated L/R noise, detuned oscillators, stereo convolution IRs and pan-spread voices."),
        dynamics=dynamics, music_energy_share=music_energy_share,
        music_structure=music_structure_report(),
        synthesis_notes=notes,
        originality_statement="100% original, procedurally synthesized in scripts/generate_audio.py (stdlib + NumPy only); no samples, recordings or third-party music.",
        master_chain=dict(global_gain=round(float(res["gain"]), 6), target_rms_dbfs=TARGET_RMS_DBFS, head_fade_seconds=HEAD_FADE_S,
                          soft_limiter=dict(knee_amp=KNEE_AMP, ceiling_amp=CEILING_AMP, samples_affected=int(res["limiter_samples"]),
                                            pre_limit_peak_amplitude=round(float(res["pre_limit_peak"]), 6)),
                          tail_fade_start_s=TAIL_FADE_START, tail_last_0_5s_cap=TAIL_FINAL_CAP, tail_env_scale_at_47_5s=round(float(res["tail_env_at_47_5"]), 6),
                          tail_dark_gate="high/mid stems -> 0 at 47.20 s; drone -> 300 Hz low-pass crossfade complete at 47.20 s; ambience -> 320 Hz low-pass crossfade complete at 47.20 s; PLS carries the low sub gate only"),
        fade_tail=dict(first_sample_amplitude=round(first_samp, 8), head_first_50ms_max_amp=round(float(np.max(np.abs(head50))), 6),
                       last_sample_amplitude=round(last_samp, 8), tail_last_0_5s_max_amp=round(tail05_max, 6),
                       tail_last_10ms_max_amp=round(tail10_max, 8), tail_dark_max_amp_after_47_2s=round(float(np.max(np.abs(taildark))), 6),
                       tail_dark_rms_dbfs=round(_rms_db(taildark), 2),
                       tail_dark_high_band_energy_ratio_above_500hz=high_ratio,
                       tail_checks=dict(last_0_5s_max_le_0_1=(tail05_max <= TAIL_FINAL_CAP + 1e-9),
                                        last_10ms_near_zero=(tail10_max < 0.005),
                                        peak_le_0_891=(peak <= 0.891),
                                        rms_in_minus_18_to_minus_23=(-23.0 <= rms_db <= -18.0),
                                        clip_count_zero=(int(res["clip_count"]) == 0))),
        wave_self_check=wave_info, ffprobe=ffprobe_info,
        pcm_sha256=pcm_sha256, deterministic_seed=hex(MASTER_SEED),
        script="scripts/generate_audio.py", spec_source="scripts/ember_spec.py (read-only import; not modified)",
        spec_mtime_local=str(datetime.fromtimestamp(SPEC_PATH.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")),
    )
    return report

STEM_COLOR_HEX = {
    ST_AMB: "#8fb0c9", ST_TRK: "#f2b26b", ST_DET: "#f7d66b", ST_AXL: "#ef8f78",
    ST_FRM: "#e9a482", ST_FT: "#ff6f58", ST_EYE: "#58d7ff", ST_ARM: "#a8e6a1",
    ST_DRN: "#4f9bd8", ST_ARP: "#7cd3ea", ST_PLS: "#ff9b73", ST_SHM: "#c8b4ff", ST_HRO: "#ffe0a3",
}
STEM_LEGEND_SHORT = {
    ST_AMB: "wet wind / warehouse hum / metal groans / drips",
    ST_TRK: "diesel 27 Hz + 9 Hz grains / tyre hiss / air brake",
    ST_DET: "grille ping / livery whoosh / stack sizzle+whistle",
    ST_AXL: "axle servo+hiss+lock / slide / pin clacks / fold lock",
    ST_FRM: "chest hinge / cab lift / hood / arms / head / legs / pods",
    ST_FT: "L 23.05 / R 23.60 footfalls / stance 24.25 / exhale",
    ST_EYE: "blue-eye bell / sonar 31.15 / core 33.40",
    ST_ARM: "plate servo+slide / wrist / 8 fingers 40.30 / final 41.50",
    ST_DRN: "D/A drone + synth pad chords + rest breath",
    ST_ARP: "build/bloom/shimmer/rebuild/hero arpeggio",
    ST_PLS: "44Hz pulses / drums / ember 25.10 / hit 43.70 / gate",
    ST_SHM: "glass chords / crystal glints / air shimmer bed",
    ST_HRO: "melody A4-C5-D5-F5-D5-C5-A4 / horn pad / hit",
}

FONT_REGULAR_PATH = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD_PATH = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_MONO_PATH = "/System/Library/Fonts/Supplemental/Andale Mono.ttf"

def _font_for(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()

def _hex_rgb(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))

def _blend(a, b, t):
    return tuple(int(round(a[i] * (1.0 - t) + b[i] * t)) for i in range(3))

def render_overview(res, report, out_path):
    """Pillow overview: stereo peak envelopes, 0.5 s RMS dynamics, section bands, all 46 event ticks/table, stem legend and master stats."""
    pf = res["pcm"].astype(np.float64) / 32768.0
    W, H = 1920, 1150
    BG = (9, 13, 22)
    PANEL = (13, 20, 32)
    TEXT = (235, 240, 248)
    MUTED = (146, 160, 180)
    CYAN = (72, 204, 224)
    ORANGE = (242, 158, 108)
    GOLD = (245, 200, 118)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    X0, X1 = 88, W - 24
    PW = X1 - X0

    def X(t):
        return X0 + int(round(t / spec.DURATION * PW))

    f_b26 = _font_for(FONT_BOLD_PATH, 26)
    f_b13 = _font_for(FONT_BOLD_PATH, 13)
    f_r12 = _font_for(FONT_REGULAR_PATH, 12)
    f_r11 = _font_for(FONT_REGULAR_PATH, 11)
    f_r10 = _font_for(FONT_REGULAR_PATH, 10)
    f_r9 = _font_for(FONT_REGULAR_PATH, 9)
    f_r8 = _font_for(FONT_REGULAR_PATH, 8)
    f_r7 = _font_for(FONT_REGULAR_PATH, 7)
    f_b11 = _font_for(FONT_BOLD_PATH, 11)
    f_b10 = _font_for(FONT_BOLD_PATH, 10)
    f_b9 = _font_for(FONT_BOLD_PATH, 9)
    f_m9 = _font_for(FONT_MONO_PATH, 9)
    f_m8 = _font_for(FONT_MONO_PATH, 8)
    f_m7 = _font_for(FONT_MONO_PATH, 7)

    def text_right(xr, y, s, font, fill):
        w = d.textlength(s, font=font)
        d.text((xr - w, y), s, font=font, fill=fill)

    # --- header
    d.text((X0, 18), "EMBER SIGNAL  -  48.000 s original stereo score + sound design", font=f_b26, fill=TEXT)
    pk = report["peak_amplitude"]; pk_db = report["peak_dbfs"]; rms_db = report["rms_dbfs"]
    text_right(X1, 34, f"48 kHz | stereo | 16-bit PCM | 2,304,000 samples | peak {pk:.3f} ({pk_db:.2f} dBFS) | RMS {rms_db:.2f} dBFS", f_b13, GOLD)
    d.text((X0, 48), "100 % original: additive sine / noise / envelope synthesis + self-written FFT filters & FFT convolution reverb - no samples or external audio.", font=f_r10, fill=MUTED)

    # --- section band (PHASES / title constants)
    bands = [
        ("ENTRY", 0.0, 4.8, (36, 62, 84)), ("DETAIL", 4.8, 9.35, (42, 72, 96)),
        ("TRANSFORM BUILD", 9.35, 25.0, (48, 84, 120)), ("ROMANTIC BLOOM", 25.0, 31.0, (62, 60, 112)),
        ("SHIMMER", 31.0, 37.0, (56, 82, 128)), ("REST", 37.0, 37.5, (128, 104, 86)),
        ("REBUILD", 37.5, 42.35, (56, 92, 100)), ("HERO THEME", 42.35, 46.7, (142, 106, 58)),
        ("OUT", 46.7, 47.2, (86, 90, 106)), ("TAIL", 47.2, 48.0, (25, 42, 64)),
    ]
    for name, a, b, col in bands:
        xa, xb = X(a), max(X(b), X(a) + 1)
        d.rectangle([xa, 62, xb - 1, 91], fill=col)
        sz = 11 if (xb - xa) >= 75 else (8 if (xb - xa) >= 25 else 6)
        fb = _font_for(FONT_BOLD_PATH, sz)
        tw = d.textlength(name, font=fb)
        if tw <= (xb - xa) - 2:
            d.text((xa + (xb - xa - tw) // 2, 64 + (11 - sz) // 2), name, font=fb, fill=TEXT)

    # --- stereo waveform overview: top = L |peak| envelope, bottom = R |peak| envelope
    d.rectangle([X0, 118, X1, 446], fill=PANEL)
    yc = 282
    SCALE = 160.0
    d.text((X0 + 8, 100), "TOP = LEFT channel (teal) | BOTTOM = RIGHT channel (orange) | per-column |peak| envelope", font=f_r9, fill=MUTED)
    for amp, col in [(0.5, (40, 52, 66)), (0.885, (90, 50, 50)), (1.0, (40, 52, 66))]:
        ya = yc - int(amp * SCALE); yb = yc + int(amp * SCALE)
        for gx in range(X0 + 2, X1, 14):
            d.rectangle([gx, ya, gx + 4, ya], fill=col)
            d.rectangle([gx, yb, gx + 4, yb], fill=col)
    for i in range(PW):
        s0 = int(i * N / PW); s1 = max(s0 + 1, int((i + 1) * N / PW))
        al = float(np.max(np.abs(pf[0, s0:s1])))
        ar = float(np.max(np.abs(pf[1, s0:s1])))
        x = X0 + i
        if al > 0.002:
            ya = max(118, yc - int(round(al * SCALE)))
            d.rectangle([x, ya, x, yc], fill=CYAN)
        if ar > 0.002:
            yb = min(446, yc + int(round(ar * SCALE)))
            d.rectangle([x, yc, x, yb], fill=ORANGE)
    d.rectangle([X0, yc, X1, yc], fill=(150, 170, 190))
    # event ticks across the waveform (colour = stem)
    for e in report["event_alignment"]:
        col = _blend(_hex_rgb(STEM_COLOR_HEX[e["stem"]]), PANEL, 0.38)
        x = X(e["time_s"])
        d.line([(x, 124), (x, 440)], fill=col, width=1)
        d.rectangle([x - 1, yc - 2, x + 1, yc + 2], fill=col)
    d.text((X0 + 8, 123), "scale: +/-160 px = full-scale 1.0; red dotted = 0.885 (-1.0 dBFS ceiling)", font=f_r8, fill=MUTED)

    # x-axis 0..48 s
    for t in range(0, 50, 2):
        x = X(float(t))
        d.line([(x, 446), (x, 452)], fill=MUTED, width=1)
        tw = d.textlength(str(t), font=f_r10)
        d.text((x - tw / 2, 456), str(t), font=f_r10, fill=TEXT if t % 8 == 0 else MUTED)
    d.text((X1 - 58, 456), "s", font=f_r10, fill=MUTED)

    # --- RMS per 0.5 s blocks (dBFS)
    d.text((X0, 476), "RMS per 0.5 s block (dBFS) - steel-blue bars, hero gold, rest grey; orange = -20 dBFS target; dotted = -18 / -23 dBFS bounds", font=f_r11, fill=TEXT)
    d.rectangle([X0, 494, X1, 662], fill=PANEL)
    ybase = 662
    for dbv, linecol in [(-23.0, (80, 110, 120)), (-18.0, (80, 110, 120)), (-20.0, ORANGE)]:
        yy = ybase - int(round((dbv + 36.0) / 28.0 * 165.0))
        if linecol == ORANGE:
            d.line([(X0, yy), (X1, yy)], fill=ORANGE, width=1)
        else:
            for gx in range(X0 + 2, X1, 12):
                d.rectangle([gx, yy, gx + 5, yy], fill=linecol)
    for dv in (-10, -15, -20, -25, -30, -35):
        yy = ybase - int(round((dv + 36.0) / 28.0 * 165.0))
        text_right(X0 - 6, yy - 6, str(dv), f_m8, MUTED)
    d.text((X0 + 6, 497), "dBFS", font=f_r8, fill=MUTED)
    bar_w = PW / 96.0
    for i in range(96):
        t0 = i * 0.5
        seg = pf[:, int(round(t0 * SR)):int(round((t0 + 0.5) * SR))]
        db = 20.0 * math.log10(max(float(np.sqrt(np.mean(seg * seg))), 1e-12))
        h = int(round(np.clip((db + 36.0) / 28.0, 0.0, 1.0) * 165.0))
        y = ybase - h
        xl = X0 + int(round(i * bar_w))
        xr = X0 + int(round((i + 1) * bar_w)) - 3
        if 37.0 <= t0 < 37.5:
            bc = (128, 124, 134)
        elif 42.35 <= t0 < 46.70:
            bc = GOLD
        elif t0 >= 46.7:
            bc = (70, 84, 104)
        else:
            bc = (78, 148, 198)
        if h <= 1:
            d.rectangle([xl + 1, ybase - 2, xr, ybase], fill=bc)
        else:
            d.rectangle([xl + 1, y, xr, ybase], fill=bc)
    rest_x = X(37.25)
    d.text((rest_x - 22, 500), "REST 37.0-37.5", font=f_b9, fill=MUTED)
    hero_x = X(42.6)
    d.text((hero_x, 500), "HERO 42.35-46.70", font=f_b9, fill=GOLD)
    d.text((X(46.9) - 34, 620), "OUT->TAIL", font=f_b9, fill=MUTED)
    d.text((X(25.1) - 20, 500), "BLOOM", font=f_b9, fill=MUTED)
    d.text((X(31.5) - 10, 500), "SHIMMER", font=f_b9, fill=MUTED)
    d.text((X(10.5), 495), "BUILD", font=f_b9, fill=MUTED)

    # --- event ruler: all 46 EVENTS, coloured by stem, numbered as in event_alignment
    d.text((X0, 668), "EVENT TRIGGERS - 46 EVENTS from scripts/ember_spec.py, first sample at int(round(time_s * 48000)); colour = stem; number = index in event_alignment", font=f_b11, fill=TEXT)
    d.line([(X0, 686), (X1, 686)], fill=(70, 84, 104), width=1)
    for e in report["event_alignment"]:
        x = X(e["time_s"])
        col = _hex_rgb(STEM_COLOR_HEX[e["stem"]])
        d.line([(x, 680), (x, 691)], fill=col, width=2)
        s = f"{e['index']:02d}"
        tw = d.textlength(s, font=f_m7)
        d.text((x - tw / 2, 694), s, font=f_m7, fill=col)
    d.text((X1 - 150, 678), "times 0.20 -> 47.20 s", font=f_r8, fill=MUTED)

    # --- stem legend: 7 + 6 items
    d.text((X0, 716), "STEMS - 13 stereo 48 kHz 16-bit WAV files in audio/stems/ (colour matches waveform ticks, ruler ticks, table bullets)", font=f_b10, fill=TEXT)
    row1 = STEM_ORDER[:7]; row2 = STEM_ORDER[7:]
    for row, items in enumerate((row1, row2)):
        y = 736 + row * 26
        step = PW / len(items)
        for j, k in enumerate(items):
            x = X0 + int(round(j * step))
            col = _hex_rgb(STEM_COLOR_HEX[k])
            d.rectangle([x, y + 1, x + 9, y + 10], fill=col)
            d.text((x + 13, y), k, font=f_b10, fill=col)
            d.text((x + 13, y + 11), STEM_LEGEND_SHORT[k], font=f_r7, fill=MUTED)

    # --- full events table (3 columns)
    d.text((X0, 791), "EVENTS TABLE - time_s | cue | stem | pan (frame/offset/onset check per event in audio_report.event_alignment; max offset <= 0.020833 s)", font=f_b11, fill=TEXT)
    table_start_y = 807
    col_xs = [X0, X0 + 596, X0 + 1192]
    per_col = 16
    for j, e in enumerate(report["event_alignment"]):
        c = j // per_col
        r = j % per_col
        x = col_xs[c]
        y = table_start_y + r * 14
        col = _hex_rgb(STEM_COLOR_HEX[e["stem"]])
        d.rectangle([x, y + 2, x + 6, y + 9], fill=col)
        panstr = str(e["pan"])
        s = f"{e['index']:02d} {e['time_s']:05.2f} {e['cue']} -> {e['stem']} pan={panstr}"
        d.text((x + 10, y), s, font=f_m9, fill=TEXT)
    d.rectangle([X0, 805, X1, 805], fill=(70, 84, 104))

    # --- footer summary
    ft = report["fade_tail"]; mc = report["master_chain"]; ms = report["stereo"]["master"]
    pre_pk = mc["soft_limiter"]["pre_limit_peak_amplitude"]
    limn = mc["soft_limiter"]["samples_affected"]
    gain = mc["global_gain"]
    off = report["max_offset_s"]
    share = report["music_energy_share"]
    hi = ft["tail_dark_high_band_energy_ratio_above_500hz"]
    sha = report["pcm_sha256"]
    lines = [
        f"MASTER   peak {pk:.4f} ({pk_db:.2f} dBFS) | RMS {rms_db:.2f} dBFS | clip_count {report['clip_count']} | soft-limiter samples {limn} | global gain {gain:.4f} | pre-limit peak {pre_pk:.4f}",
        f"TAIL     last 0.5 s max {ft['tail_last_0_5s_max_amp']:.4f} (cap 0.10) | last 10 ms max {ft['tail_last_10ms_max_amp']:.5f} | last sample {ft['last_sample_amplitude']:.5f} | after 47.20 s high-band (>500 Hz) energy ratio {hi:.6f}",
        f"ALIGN    max event->frame offset {off:.6f} s (quantization bound 1/(2*24)=0.020833 s) | 46 events | music energy share {share * 100.0:.1f}% | master L/R corr {ms['lr_correlation']:.3f}, side/mid {ms['side_to_mid_rms_ratio']:.3f}",
        f"REPRO    PCM sha256 {sha[:16]}... | seed {report['deterministic_seed']} | generated {report['generated_at']} | every sample synthesised in scripts/generate_audio.py - no samples / third-party music",
    ]
    for i, s in enumerate(lines):
        d.text((X0, 1056 + i * 16), s, font=f_r10 if i < 3 else f_r9, fill=TEXT if i == 0 else MUTED)
    img.save(str(out_path), format="PNG")
    return out_path

def run_pipeline(out_dir=None, write=False, make_png=True, print_diagnostics=True):
    """Build stems -> tail-dark shaping -> master/quantize -> (optionally) write WAVs, report JSON and overview PNG."""
    out_dir = Path(out_dir) if out_dir else (ROOT / "audio")
    t_start = time.perf_counter() if False else None
    stems = build_all_stems()
    if print_diagnostics:
        diagnostics(stems)
        print("[generate_audio] raw stem synthesis complete")
    stems = shape_tail(stems)
    res = master_and_quantize(stems)
    pf = res["pcm"].astype(np.float64) / 32768.0
    peak = float(np.max(np.abs(pf))); rms = float(np.sqrt(np.mean(pf * pf)))
    print(f"[generate_audio] master: peak={peak:.6f} ({20*math.log10(peak):.2f} dBFS) rms={rms:.6f} ({20*math.log10(rms):.2f} dBFS) clip={res['clip_count']} limiter_samples={res['limiter_samples']} gain={res['gain']:.6f}")
    print(f"[generate_audio] tail: last0.5s max={float(np.max(np.abs(pf[:, int(47.5*SR):]))):.5f} last10ms max={float(np.max(np.abs(pf[:, -480:]))):.6f} last_sample={float(np.max(np.abs(pf[:, -1]))):.6f}")
    if not write:
        return res
    out_dir.mkdir(parents=True, exist_ok=True)
    stems_dir = out_dir / "stems"
    stems_dir.mkdir(parents=True, exist_ok=True)
    master_path = out_dir / "ember_signal_audio.wav"
    write_wav_pcm(master_path, res["pcm"])
    stem_checks = {}
    for k in STEM_ORDER:
        p = stems_dir / f"{k}.wav"
        write_wav_pcm(p, res["stem_pcm"][k])
        chk = wave_check(p)
        if not chk["ok"]:
            raise RuntimeError(f"stem WAV check failed for {k}: {chk}")
        stem_checks[k] = True
    wave_info = wave_check(master_path)
    if not wave_info["ok"]:
        raise RuntimeError(f"master WAV check failed: {wave_info}")
    ffp = ffprobe_check(master_path)
    report = build_report(res, wave_info, ffp, master_rel="audio/ember_signal_audio.wav")
    report["stem_wave_checks_ok"] = all(stem_checks.values())
    report["stem_wave_check_count"] = len(stem_checks)
    if not ffp.get("ok", False):
        print("WARNING: ffprobe check did not pass:", ffp)
    # self-assertions required by the brief
    assert report["peak_amplitude"] <= 0.891, "peak exceeds -1.0 dBFS ceiling"
    assert -23.0 <= report["rms_dbfs"] <= -18.0, "RMS outside -18..-23 dBFS target"
    assert report["clip_count"] == 0, "clipped samples present"
    assert report["fade_tail"]["tail_last_0_5s_max_amp"] <= 0.10 + 1e-9, "last 0.5 s max amp above 0.1"
    assert report["fade_tail"]["last_sample_amplitude"] < 0.01, "last sample not near zero"
    assert report["fade_tail"]["tail_checks"]["last_10ms_near_zero"], "last 10 ms not near zero"
    assert report["max_offset_s"] <= 0.020834, "event-to-frame offset exceeds 24fps half-frame quantization"
    assert sum(1 for v in report["fade_tail"]["tail_checks"].values() if v) == len(report["fade_tail"]["tail_checks"]), "some tail check failed"
    report_path = out_dir / "audio_report.json"
    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(f"[generate_audio] wrote {master_path} ({master_path.stat().st_size} bytes), {len(stem_checks)} stems, report {report_path}")
    if make_png:
        png_path = out_dir / "audio_waveform_overview.png"
        render_overview(res, report, png_path)
        print(f"[generate_audio] wrote overview PNG {png_path} ({png_path.stat().st_size} bytes)")
    return report

if __name__ == "__main__":
    if "--diagnose" in sys.argv[1:]:
        run_pipeline(write=False, make_png=False, print_diagnostics=True)
    else:
        report = run_pipeline(out_dir=ROOT / "audio", write=True, make_png=True, print_diagnostics=True)
        print("=== FINAL SUMMARY ===")
        print("master:", ROOT / "audio" / "ember_signal_audio.wav")
        print(f"spec: {report['sample_rate']} Hz, {report['channels']} ch, {report['duration_seconds']} s, {report['samples']} samples, {report['dtype']} ({report['wav_codec']})")
        print(f"peak={report['peak_amplitude']:.6f} ({report['peak_dbfs']:.2f} dBFS) rms={report['rms_dbfs']:.2f} dBFS clip_count={report['clip_count']} max_offset_s={report['max_offset_s']} music_energy_share={report['music_energy_share']:.3f}")
        print("tail:", report["fade_tail"])
        print("ffprobe:", {k: report["ffprobe"].get(k) for k in ("ok", "codec_name", "sample_rate", "channels", "stream_duration_s", "nb_frames")})

