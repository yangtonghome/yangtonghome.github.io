// Launch headless Chrome on the delivered video and query the HTMLVideoElement through CDP over Node's built-in fetch + WebSocket (Node 24).
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync, readFileSync } from 'node:fs';
import { setTimeout as sleep } from 'node:timers/promises';
const ROOT='/Users/yang/Downloads/擎天柱';
const CHROME='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const profile=ROOT+'/.tools/chrome_playback_profile';
const PORT=9333;
const pageUrl='file://'+ROOT+'/scripts/playback_test.html';
console.log('launching Chrome...');
const proc=spawn(CHROME, ['--headless=new','--remote-debugging-port='+PORT,'--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--autoplay-policy=no-user-gesture-required','--mute-audio','--window-size=1280,700','--disable-background-networking',pageUrl], {stdio:['ignore','ignore','ignore']});
const cdpLog=[];
let pages=null;
for(let i=0;i<60;i++){ try { const r=await fetch('http://127.0.0.1:'+PORT+'/json/list'); pages=await r.json(); if(pages && pages.length) break; } catch(e){} await sleep(500); }
if(!pages||!pages.length){ try{proc.kill('SIGTERM')}catch(e){} throw new Error('Chrome DevTools endpoint did not come up'); }
const pg=pages.find(p=>p.type==='page') || pages[0];
const ws=new WebSocket(pg.webSocketDebuggerUrl);
await new Promise((res,rej)=>{ ws.addEventListener('open',res,{once:true}); ws.addEventListener('error',rej,{once:true}); });
let nextId=1; const pending=new Map();
ws.addEventListener('message',(ev)=>{ const m=JSON.parse(typeof ev.data==='string'?ev.data:String(ev.data)); if(m.id && pending.has(m.id)){ pending.get(m.id)(m); pending.delete(m.id); } else if(m.method==='Runtime.exceptionThrown'||m.method==='Page.loadEventFired'||m.method==='Runtime.consoleAPICalled'){ cdpLog.push(m); } });
function call(method,params){ const id=nextId++; return new Promise((res,rej)=>{ const t=setTimeout(()=>{pending.delete(id);rej(new Error('CDP timeout '+method))},15000); pending.set(id,(m)=>{clearTimeout(t); if(m.error) rej(new Error(JSON.stringify(m.error))); else res(m.result);}); ws.send(JSON.stringify({id,method,params:params||{}})); }); }
await call('Runtime.enable',{}); await call('Page.enable',{});
await call('Runtime.evaluate',{expression:"JSON.stringify({title:document.title,videoSrc:document.getElementById('v')?.currentSrc,readyState:document.getElementById('v')?.readyState,error:document.getElementById('v')?.error?{code:document.getElementById('v').error.code,message:document.getElementById('v').error.message}:null})",returnByValue:true});
let snap=null; const tStart=Date.now(); let lastLog=0;
for(let i=0;i<85;i++){ await sleep(1000); let r; try{ r=await call('Runtime.evaluate',{expression:"JSON.stringify(window.__playback||null)",returnByValue:true,awaitPromise:true}); }catch(e){ cdpLog.push(String(e)); continue; } if(r.exceptionDetails){ cdpLog.push(r.exceptionDetails.text||JSON.stringify(r.exceptionDetails)); continue; } const val=JSON.parse(r.result.value||'null'); snap=val; if(val && (val.done||val.ended) && (Date.now()-tStart)>2000){ if(val.done) break; } if(Date.now()-lastLog>5000){ lastLog=Date.now(); console.log('watch', 't', val?.media?.currentTime, 'ready', val?.media?.readyState, 'rvfc', val?.rvfcCount, 'done', val?.done, 'err', val?.error); } }
try{ await call('Browser.close',{}); }catch(e){}
try{ proc.kill('SIGTERM'); }catch(e){}
const report={checked_at_local:new Date().toISOString(), video_path:ROOT+'/擎天柱-余烬信号.mp4', page_url:pageUrl, browser:'Google Chrome 159.0.8154.108, headless=new, real HTMLVideoElement media playback (muted for headless autoplay; audio stream independently verified)', chrome_pid:proc.pid, page_info:pg, state:snap, cdp_log_tail:cdpLog.slice(-20), notes:['Not a decode-only probe: playback runs through Chrome video pipeline and fires loadedmetadata/playing/ended; quality counters come from video.getVideoPlaybackQuality().','requestVideoFrameCallback counts frames presented to the compositor while playing.','Headless mode has no audible output; the master WAV/MP4 AAC stream is separately checked by ffprobe/wave/numpy.','startedAt is performance.now() at the first playing event; media currentTime at started event should be ~0; wallElapsedMs is playing->ended elapsed excluding load initial buffering.']};
const ok=(snap&&snap.ended&&snap.done&&snap.media&&snap.media.ended&&Math.abs(snap.media.currentTime-snap.media.duration)<0.2&&snap.media.videoWidth===1280&&snap.media.videoHeight===536&&snap.playbackQuality&&snap.playbackQuality.totalVideoFrames>0);
report.playback_pass=ok; report.checks={ended:!!(snap&&snap.ended&&snap.media&&snap.media.ended), duration_48s:!!(snap&&snap.media&&Math.abs(snap.media.duration-48.0)<=0.02), currentTime_reaches_duration:!!(snap&&snap.media&&Math.abs(snap.media.currentTime-snap.media.duration)<0.2), video_dimensions_1280x536:!!(snap&&snap.media&&snap.media.videoWidth===1280&&snap.media.videoHeight===536), playback_quality_reported:!!(snap&&snap.playbackQuality&&Number.isFinite(snap.playbackQuality.totalVideoFrames)), dropped_frame_ratio: snap&&snap.playbackQuality&&snap.playbackQuality.totalVideoFrames? +(snap.playbackQuality.droppedVideoFrames/snap.playbackQuality.totalVideoFrames).toFixed(5):null, wall_elapsed_ms: snap?.wallElapsedMs ?? null, wall_elapsed_s: snap?.wallElapsedMs? +(snap.wallElapsedMs/1000).toFixed(2):null, rvfc_presented_frames:snap?.rvfcCount ?? null, error:snap?.error??null, play_error:snap?.playError??null};
mkdirSync(ROOT+'/docs',{recursive:true}); writeFileSync(ROOT+'/docs/playback_report.json',JSON.stringify(report,null,2));
console.log('PLAYBACK_PASS',ok); console.log('PLAYBACK_CHECKS',JSON.stringify(report.checks)); console.log('PLAYBACK_QUALITY',JSON.stringify(snap?.playbackQuality||null)); console.log('PLAYBACK_MEDIA',JSON.stringify(snap?.media||null)); console.log('EVENTS_TAIL',JSON.stringify(snap?.events?.slice(-8)||[]));
process.exit(ok?0:2);