#!/usr/bin/env python3
# assemble_final.py -- film-grade four raw render chunks in parallel, assemble 1440 final frames into delivery/frames, verify
import os, sys, glob, shutil, subprocess, time, json, hashlib
ROOT='/Users/yang/Downloads/清明上河图'
RAW=os.path.join(ROOT,'renders','final_raw')
GRADED=os.path.join(ROOT,'renders','final_graded')
DEST=os.path.join(ROOT,'delivery','frames')
def main():
    raw_chunks=[]
    for i in range(1,5): raw_chunks.append(os.path.join(RAW,'w%d'%i))
    for i in range(1,5):
        files=sorted(glob.glob(os.path.join(raw_chunks[i-1],'frame_*.png')))
        print('RAW_CHUNK',i,len(files),flush=True)
        if len(files)!=360: raise SystemExit('raw chunk %d incomplete: %d'%(i,len(files)))
    procs=[]; t0=time.time()
    for i in range(1,5):
        outdir=os.path.join(GRADED,'w%d'%i)
        lg=open(os.path.join(ROOT,'logs','grade_final_w%d.log'%i),'w')
        p=subprocess.Popen([sys.executable,os.path.join(ROOT,'src','film_grade.py'),'--src',raw_chunks[i-1],'--dst',outdir],stdout=lg,stderr=lg)
        procs.append((i,p,lg))
    ok=True
    for i,p,lg in procs:
        rc=p.wait(); lg.close(); print('GRADE_CHUNK',i,'exit',rc,flush=True)
        if rc!=0: ok=False
    if not ok: raise SystemExit('grading failed')
    os.makedirs(DEST,exist_ok=True)
    # replace stale delivery/frames with fresh graded receipts only
    for old in glob.glob(os.path.join(DEST,'frame_*.png')): os.remove(old)
    n=0; total=0
    for i in range(1,5):
        files=sorted(glob.glob(os.path.join(GRADED,'w%d'%i,'frame_*.png')))
        if len(files)!=360: raise SystemExit('graded chunk %d incomplete %d'%(i,len(files)))
        for src in files:
            dst=os.path.join(DEST,os.path.basename(src)); shutil.copyfile(src,dst); n+=1; total+=os.path.getsize(dst)
    missing=[k for k in range(1,1441) if not os.path.isfile(os.path.join(DEST,'frame_%04d.png'%k))]
    print('ASSEMBLED',n,'total_GB',round(total/1e9,2),'missing',len(missing),'seconds',round(time.time()-t0,1),flush=True)
    if n!=1440 or missing: raise SystemExit('assembly incomplete')
    # metadata provenance (RAW pngs carry EXIF PNG metadata; graded copies are film finish without render metadata)
    man={'assembled_at':time.strftime('%Y-%m-%d %H:%M:%S'),'candidate_master':os.path.join(ROOT,'tests','realism_r5_master.blend'),'raw_chunks':raw_chunks,'graded_chunks':[os.path.join(GRADED,'w%d'%i) for i in range(1,5)],'frames':n,'missing':len(missing),'total_bytes':total,'grade_seconds':round(time.time()-t0,1)}
    open(os.path.join(ROOT,'delivery','final_frames_manifest.json'),'w').write(json.dumps(man,ensure_ascii=False,indent=2))
    print('FINAL_FRAMES_MANIFEST_WRITTEN')
if __name__=='__main__': main()