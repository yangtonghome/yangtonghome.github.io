import imageio_ffmpeg, subprocess, os, sys
d='/Users/yang/Downloads/blender测试/spider_run/renders/walk_frames'
out='/Users/yang/Downloads/blender测试/spider_run/renders/arachnid_walk_preview_960x540.mp4'
exe=imageio_ffmpeg.get_ffmpeg_exe()
cmd=[exe,'-y','-framerate','24','-start_number','0','-i',os.path.join(d,'frame_%04d.png'),'-vf','format=yuv420p','-c:v','libx264','-crf','18','-preset','medium','-r','24','-an','-movflags','+faststart',out]
p=subprocess.run(cmd,capture_output=True,text=True)
print('FFMPEG_EXE',exe); print('RC',p.returncode); print(p.stderr[-1500:])
print('OUT',out,os.path.exists(out),os.path.getsize(out) if os.path.exists(out) else 0)
# verify decodable frame count
gen=imageio_ffmpeg.read_frames(out,pix_fmt='rgb24')
meta=next(gen); n=0; first=None
for fr in gen: n+=1
print('VIDEO_META',meta,'DECODED_FRAMES',n)