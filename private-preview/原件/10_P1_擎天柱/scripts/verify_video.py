#!/usr/bin/env python3
"""Independent final-video verification: ffprobe facts + full 1152-frame RGB24 decode (brightness, dark fraction, frame-to-frame MAD)."""
import os, sys, json, subprocess, argparse, math
import numpy as np
ROOT = '/Users/yang/Downloads/擎天柱'
FFMPEG = '/Users/yang/Downloads/擎天柱/.tools/py/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1'
FFPROBE = '/Users/yang/Downloads/擎天柱/.tools/npm/node_modules/.pnpm/ffprobe-static@3.1.0/node_modules/ffprobe-static/bin/darwin/arm64/ffprobe'
ap = argparse.ArgumentParser(); ap.add_argument('--video', default=os.path.join(ROOT, '擎天柱-余烬信号.mp4')); ap.add_argument('--out', default=os.path.join(ROOT, 'docs/video_verify.json')); ap.add_argument('--framesdir', default=os.path.join(ROOT, 'renders/frames_overlay')); ap.add_argument('--report-html', default=os.path.join(ROOT, 'scripts/playback_test.html'))
args = ap.parse_args()
W, H, N = 1280, 536, 1152; SZ = W*H*3
def run(cmd): return subprocess.run(cmd, capture_output=True, text=True)
probe = run([FFPROBE, '-v', 'error', '-show_format', '-show_streams', '-of', 'json', args.video])
if probe.returncode != 0: raise RuntimeError('ffprobe failed: '+probe.stderr)
raw = json.loads(probe.stdout)
count = run([FFPROBE, '-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries', 'stream=nb_read_frames,nb_frames', '-of', 'json', args.video])
counts = json.loads(count.stdout) if count.returncode == 0 else {}
vs = [s for s in raw.get('streams', []) if s.get('codec_type') == 'video'][0]
as_ = [s for s in raw.get('streams', []) if s.get('codec_type') == 'audio']
fmt = raw.get('format', {})
def frac(x): return x.split('/')[0] if isinstance(x, str) and '/' in x else None
video_facts = {
    'codec_name': vs.get('codec_name'), 'codec_long_name': vs.get('codec_long_name'), 'profile': vs.get('profile'), 'pix_fmt': vs.get('pix_fmt'),
    'width': vs.get('width'), 'height': vs.get('height'), 'avg_frame_rate': vs.get('avg_frame_rate'), 'r_frame_rate': vs.get('r_frame_rate'), 'nb_frames': vs.get('nb_frames'),
    'duration': float(vs.get('duration', 0) or 0), 'bit_rate': vs.get('bit_rate'), 'nb_read_frames': (counts.get('streams',[{}])[0].get('nb_read_frames') if counts.get('streams') else None),
}
audio_facts = [{'codec_name': s.get('codec_name'), 'sample_rate': int(s.get('sample_rate',0)), 'channels': s.get('channels'), 'channel_layout': s.get('channel_layout'), 'duration': float(s.get('duration',0) or 0), 'bit_rate': s.get('bit_rate')} for s in as_]
checks = {
    'resolution_1280x536': vs.get('width') == W and vs.get('height') == H,
    'h264': vs.get('codec_name') == 'h264',
    'yuv420p': vs.get('pix_fmt') == 'yuv420p',
    '24fps': vs.get('avg_frame_rate') == '24/1' and vs.get('r_frame_rate') == '24/1',
    'duration_48_000': abs(float(fmt.get('duration', 0)) - 48.0) <= 0.0005,
    'audio_aac_2ch_48k': bool(audio_facts) and audio_facts[0]['codec_name'] == 'aac' and audio_facts[0]['channels'] == 2 and audio_facts[0]['sample_rate'] == 48000,
    'audio_duration_48_000': bool(audio_facts) and abs(audio_facts[0]['duration'] - 48.0) <= 0.001,
    'frame_count_1152': str(video_facts['nb_frames']) == '1152' or str(video_facts['nb_read_frames']) == '1152',
}
# --- full video decode via ffmpeg RGB24 pipe ---
proc = subprocess.Popen([FFMPEG, '-v', 'error', '-nostdin', '-i', args.video, '-an', '-map', '0:v:0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=SZ)
def read_exact(n):
    b = bytearray(); need=n
    while need > 0:
        chunk = proc.stdout.read(need)
        if not chunk: break
        b.extend(chunk); need -= len(chunk)
    return bytes(b)
frames = []
prev = None
for f in range(1, N+1):
    b = read_exact(SZ)
    if len(b) != SZ: raise RuntimeError(f'short read frame {f}: {len(b)} of {SZ}')
    arr = np.frombuffer(b, dtype=np.uint8).reshape(H, W, 3).astype(np.float32)
    R, G, B = arr[:,:,0], arr[:,:,1], arr[:,:,2]
    Y = 0.2126*R + 0.7152*G + 0.0722*B
    mean_y = float(Y.mean()); dark_frac = float((Y < 10.0).mean()); mid_bright_frac = float((Y > 80.0).mean())
    mad = None; changed_frac = None
    if prev is not None:
        d = np.abs(arr - prev)
        mad = float(d.mean()); changed_frac = float((d.max(axis=2) > 8.0).mean())
    frames.append({'frame': f, 't': round((f-1)/24.0, 4), 'mean_luma': round(mean_y, 3), 'dark_frac_lt10': round(dark_frac, 4), 'bright_frac_gt80': round(mid_bright_frac, 4), 'mad_prev': None if mad is None else round(mad, 4), 'changed_pixel_frac': None if changed_frac is None else round(changed_frac, 4)})
    prev = arr
tail = proc.stdout.read(1); err = proc.stderr.read(); rc = proc.wait()
if rc != 0: raise RuntimeError('ffmpeg decode failed: '+err.decode('utf-8','replace')[:2000])
if tail: raise RuntimeError('ffmpeg returned more than 1152 frames')
# black / near-black: conservative mean<4 and 98% pixels Y<10. Tail is intentionally darkened but fitted: last retained brightness factor 0.22; classify separately.
black = [x for x in frames if x['mean_luma'] < 4.0 and x['dark_frac_lt10'] > 0.98]
dark_after_title = [x for x in frames if x['t'] >= 47.2 and x['mean_luma'] < 12.0]
mads = [x for x in frames if x['mad_prev'] is not None]
lowest = sorted([x for x in mads if x['t'] < 47.2], key=lambda x: x['mad_prev'])[:12]
# freeze candidate: near-zero MAD consecutive; report actual lowest rather than claiming none.
freeze_candidates = [x for x in mads if x['mad_prev'] < 0.05]
max_jump = sorted(mads, key=lambda x: -x['mad_prev'])[:10]
k = [x for x in frames if x['t'] >= 47.2]
tail_ramp = [(x['frame'], x['mean_luma']) for x in k[::max(1,len(k)//12)]]
brightness = {'pre_tail_min': min(x['mean_luma'] for x in frames if x['t'] < 47.2), 'pre_tail_max': max(x['mean_luma'] for x in frames if x['t'] < 47.2), 'tail_first_mean': k[0]['mean_luma'] if k else None, 'tail_last_mean': k[-1]['mean_luma'] if k else None, 'tail_monotonic_non_increasing': all(k[i+1]['mean_luma'] <= k[i]['mean_luma'] + 0.8 for i in range(len(k)-1))}
# --- PNG deliverables count/size check independent of mp4 ---
pngs = []
if os.path.isdir(args.framesdir):
    for f in range(1, N+1):
        p=os.path.join(args.framesdir, f'frame_{f:04d}.png'); pngs.append((f, os.path.exists(p), os.path.getsize(p) if os.path.exists(p) else None))
png_missing = [f for f,ok,sz in pngs if not ok]; png_small = [f for f,ok,sz in pngs if ok and sz < 50000]
report = {
    'video': os.path.abspath(args.video), 'video_bytes': os.path.getsize(args.video) if os.path.exists(args.video) else None, 'ffprobe_raw': raw, 'ffprobe_frames_count': counts,
    'format': {'format_name': fmt.get('format_name'), 'duration': float(fmt.get('duration',0) or 0), 'size': fmt.get('size'), 'bit_rate': fmt.get('bit_rate'), 'nb_streams': fmt.get('nb_streams')},
    'video': video_facts, 'audio': audio_facts, 'checks': checks, 'checks_all_pass': all(checks.values()),
    'decode': {'frames_decoded': len(frames), 'rgb_bytes': len(frames)*SZ, 'frame_size_rgb24': SZ, 'black_frames_strict': black, 'framewise_summary_path': os.path.join(ROOT, 'docs/video_frame_metrics.json'), 'brightness': brightness, 'lowest_adjacent_MAD_pre_tail': lowest, 'freeze_candidates_MAD_lt_0.05': freeze_candidates, 'largest_adjacent_MAD': max_jump, 'tail_ramp_mean_luma_samples': tail_ramp, 'tail_end_brightness_ratio_to_first_explained': 'tail overlay multiplies RGB by smoothstep 1.0->0.22 over t=47.20..48.00 after title fade-out (composite_titles.py)'},
    'png_overlay_files': {'count': len([p for p in pngs if p[1]]), 'missing': png_missing, 'smaller_than_50KB': png_small},
    'report_html_exists': os.path.exists(args.report_html),
    'method_notes': 'ffprobe checks container/stream facts. The app-layer playback check is separate (docs/playback_report.json from a real Chrome HTMLVideoElement). Decoded RGB frames are not a substitute for playback.'
}
os.makedirs(os.path.dirname(args.out), exist_ok=True)
json.dump(report, open(args.out,'w'), indent=2, ensure_ascii=False)
json.dump(frames, open(os.path.join(ROOT,'docs/video_frame_metrics.json'),'w'), indent=1)
print('VIDEO_VERIFY_CHECKS', json.dumps(checks))
print('VIDEO_VERIFY_OK', all(checks.values()), 'frames_decoded', len(frames), 'black_strict', len(black), 'freeze_candidates', len(freeze_candidates), 'min/MAD', min(x['mad_prev'] for x in mads), 'tail_last_mean', brightness['tail_last_mean'])
print('VIDEO_VERIFY_BRIEF', json.dumps({'video': video_facts, 'audio': audio_facts, 'format': report['format'], 'pre_tail_luma_range': [brightness['pre_tail_min'], brightness['pre_tail_max']], 'lowest_mads': lowest[:5], 'largest_mads': max_jump[:5], 'dark_after_title_count': len(dark_after_title)}))