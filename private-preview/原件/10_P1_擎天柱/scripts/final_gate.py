#!/usr/bin/env python3
"""Final delivery gate: assert independent verification reports and inventory from disk."""
import json, os, hashlib, sys
ROOT='/Users/yang/Downloads/擎天柱'
def load(n): return json.load(open(os.path.join(ROOT,n)))
def sha(n): return hashlib.sha256(open(os.path.join(ROOT,n),'rb').read()).hexdigest()
def exists(n): return os.path.isfile(os.path.join(ROOT,n))
audit=load('docs/audit_report.json'); video=load('docs/video_verify.json'); audio=load('docs/audio_alignment.json'); play=load('docs/playback_report.json'); coll=load('docs/collision_report.json'); frame=load('docs/camera_framing_audit.json')
raw_names=[f'renders/frames/frame_{f:04d}.png' for f in range(1,1153)]; ov_names=[f'renders/frames_overlay/frame_{f:04d}.png' for f in range(1,1153)]; key_names=sorted(os.listdir(os.path.join(ROOT,'renders/keyframes')))
files=['ember-signal.blend','擎天柱-余烬信号.mp4','验收记录.md','assembly_manifest.json','README.md','audio/ember_signal_audio.wav','audio/audio_report.json','audio/audio_waveform_overview.png','docs/audit_report.json','docs/collision_report.json','docs/audio_alignment.json','docs/video_verify.json','docs/playback_report.json','docs/camera_framing_audit.json']
checks={
 'audit_passed': audit.get('passed') is True and not audit.get('failures'),
 'video_ffprobe_checks': video.get('checks_all_pass') is True, 'video_decoded_1152': video['decode']['frames_decoded']==1152,
 'video_black_strict_zero': len(video['decode']['black_frames_strict'])==0, 'video_tail_nonzero_dark': video['decode']['brightness']['tail_last_mean']>0,
 'audio_spec_and_46_alignment': audio.get('checks_all_pass') is True and audio.get('max_frame_offset_s')==0.02,
 'playback_ended_and_no_drop': play.get('playback_pass') is True and play['state']['ended'] and play['state']['playbackQuality']['droppedVideoFrames']==0 and play['state']['playbackQuality']['totalVideoFrames']==1152,
 'collision_honest_residual_14_4': coll['counts']['unexpected_overlap_events']==14 and coll['counts']['unexpected_pair_count']==4 and len(coll['unresolved'])==4,
 'collision_final_hold_no_unexpected': all(e['frame']<510 for e in coll['unexpected_events']),
 'framing_title_window_no_hero_AABB_intersection': frame['summary']['hero_envelope_never_intersects_title_rect_in_title_window'] is True,
 'raw_frames_1152_all': all(exists(n) for n in raw_names), 'overlay_frames_1152_all': all(exists(n) for n in ov_names), 'keyframes_13': len(key_names)==13,
 'core_files_exist': all(exists(n) for n in files)
}
inv=[{'path':n,'bytes':os.path.getsize(os.path.join(ROOT,n)),'sha256':sha(n)} for n in files]
out={'checked_at_local':__import__('time').strftime('%Y-%m-%d %H:%M:%S'),'checks':checks,'all_pass':all(checks.values()),'inventory':inv,'keyframes':key_names,'raw_frames_bytes':sum(os.path.getsize(os.path.join(ROOT,n)) for n in raw_names),'overlay_frames_bytes':sum(os.path.getsize(os.path.join(ROOT,n)) for n in ov_names),'collision_counts':coll['counts']}
json.dump(out,open(os.path.join(ROOT,'docs/final_gate.json'),'w'),indent=2,ensure_ascii=False)
print('FINAL_GATE',all(checks.values())); print(json.dumps(checks,ensure_ascii=False)); print('INVENTORY',[(x['path'],x['bytes'],x['sha256'][:16]) for x in inv]); print('KEYFRAMES',key_names); print('RAW_BYTES',out['raw_frames_bytes'],'OVERLAY_BYTES',out['overlay_frames_bytes'])
sys.exit(0 if all(checks.values()) else 1)