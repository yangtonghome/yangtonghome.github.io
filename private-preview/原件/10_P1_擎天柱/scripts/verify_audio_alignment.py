#!/usr/bin/env python3
"""Independent WAV spec + 46-event alignment verification against scripts/ember_spec.py."""
import os, sys, json, wave, argparse, numpy as np
ROOT = '/Users/yang/Downloads/擎天柱'; sys.path.insert(0, os.path.join(ROOT,'scripts'))
import ember_spec as S
ap = argparse.ArgumentParser(); ap.add_argument('--wav', default=os.path.join(ROOT,'audio/ember_signal_audio.wav')); ap.add_argument('--report', default=os.path.join(ROOT,'audio/audio_report.json')); ap.add_argument('--out', default=os.path.join(ROOT,'docs/audio_alignment.json'))
args = ap.parse_args()
w = wave.open(args.wav,'rb')
sr=w.getframerate(); ch=w.getnchannels(); n=w.getnframes(); sw=w.getsampwidth(); data=w.readframes(n); w.close()
if sw != 2: raise RuntimeError('WAV sample width is not 16-bit PCM')
a=np.frombuffer(data,dtype=np.int16).reshape(-1,ch) if ch else np.empty((0,0))
a16=np.frombuffer(data,dtype='<i2').reshape(-1,ch)
peak=int(np.abs(a16).max()); peak_norm=peak/32768.0; peak_db=20*np.log10(max(peak_norm,1e-12)); rms=float(np.sqrt(np.mean(a16.astype(np.float64)**2))/32768.0); rms_db=20*np.log10(max(rms,1e-12))
dur=n/sr
tail=int(round(47.20*sr)); tail_max=int(np.abs(a16[tail:]).max())/32768.0
last10ms=n-int(round(0.010*sr)); last10ms_max=int(np.abs(a16[last10ms:]).max())/32768.0
spec={'sample_rate':sr,'channels':ch,'bits':sw*8,'samples':n,'duration_s':dur,'peak_sample':peak,'peak_dbfs':round(peak_db,3),'rms_dbfs':round(rms_db,3),'tail_after_47_2_max_sample':int(np.abs(a16[tail:]).max()),'tail_after_47_2_max_amplitude':round(tail_max,6),'last_10ms_max_amplitude':round(last10ms_max,7),'first_sample_abs':int(np.abs(a16[0]).max()),'last_sample_abs':int(np.abs(a16[-1]).max())}
rep=json.load(open(args.report)); ev=S.EVENTS; align=rep.get('event_alignment',[])
max_off=0.0; rows=[]; mismatches=[]
for i,e in enumerate(ev):
    t,cue,subject,desc=e
    row=align[i] if i < len(align) else {}
    fr=S.frame_at(t); ft=S.time_at(fr); off=abs(ft-t)
    max_off=max(max_off,off)
    ok_time=abs(float(row.get('time_s',-1))-t)<1e-6; ok_cue=row.get('cue')==cue; ok_frame=int(row.get('frame',-1))==fr; ok_all=ok_time and ok_cue and ok_frame
    if not ok_all: mismatches.append({'index':i+1,'cue':cue,'spec_t':t,'row':row})
    rows.append({'index':i+1,'cue':cue,'stem':row.get('stem'),'spec_time_s':t,'reported_time_s':row.get('time_s'),'frame':fr,'frame_time_s':round(ft,6),'offset_s':round(off,6),'report_offset_s':row.get('offset_s'),'trigger_vs_spec_s':row.get('trigger_vs_spec_s'),'onset_window_rms_delta':row.get('onset_window_rms_delta'),'cue_match':ok_cue,'frame_match':ok_frame})
onset_min=min((r['onset_window_rms_delta'] for r in rows if r['onset_window_rms_delta'] is not None), default=None)
stim_max=sum(abs(r['trigger_vs_spec_s']) if r['trigger_vs_spec_s'] is not None else 0 for r in rows)
checks={'46_events':len(ev)==46, 'alignment_46':len(align)==46, 'all_rows_match_spec':not mismatches, 'max_frame_offset_lt_0_15s':max_off < 0.15, 'trigger_time_matches_spec':stim_max < 1e-9, 'report_event_count_46':rep.get('event_count')==46, 'report_max_offset_matches':abs(rep.get('max_offset_s',999)-max_off)<1e-6, 'all_onsets_positive':onset_min is not None and onset_min>0, 'peak_le_minus1_dbfs':peak_db <= -1.0, 'pcm_16bit_stereo_48k_48s':sr==48000 and ch==2 and sw==2 and n==2304000 and abs(dur-48.0)<1e-9, 'tail_after_47_2_max_le_0_1':tail_max<=0.1, 'soft_tail_last_10ms_lt_0_01':last10ms_max<0.01}
checks={k: bool(v) for k,v in checks.items()}
report={'wav':os.path.abspath(args.wav),'wav_spec_recomputed':spec,'audio_report_fields':{k:rep.get(k) for k in ('sample_rate','channels','dtype','bit_depth','duration_seconds','samples','peak_dbfs','rms_dbfs','clip_count','nonfinite_count','event_count','max_offset_s','pcm_sha256')},'event_count_spec':len(ev),'alignment_count':len(align),'max_frame_offset_s':round(max_off,6),'event_rows':rows,'mismatches':mismatches,'onset_window_rms_delta_min':onset_min,'checks':checks,'checks_all_pass':all(checks.values()),'note':'Offsets are 24 fps frame quantization |(frame-1)/24 - time_s|. Cues were scheduled at round(time_s*48000) in the generator (trigger_vs_spec_s=0 in report). No claim of perceptual audio listening was made.'}
def _json_scalar(o):
    if isinstance(o, np.bool_): return bool(o)
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    raise TypeError('non-scalar '+type(o).__name__)
os.makedirs(os.path.dirname(args.out),exist_ok=True); json.dump(report,open(args.out,'w'),indent=2,ensure_ascii=False,default=_json_scalar)
print('AUDIO_ALIGN_OK', all(checks.values()), 'max_offset', round(max_off,6), 'mismatches', len(mismatches))
print('AUDIO_WAV', json.dumps(spec))
print('AUDIO_CHECKS', json.dumps(checks))
for k in checks:
    if not checks[k]: print('FAIL', k)
print('AUDIO_ROWS', json.dumps([{'cue':r['cue'],'t':r['spec_time_s'],'frame':r['frame'],'off':r['offset_s']} for r in rows]))