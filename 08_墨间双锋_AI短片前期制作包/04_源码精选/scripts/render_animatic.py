from pathlib import Path
import json,sys,subprocess,concurrent.futures,wave
import numpy as np
import imageio_ffmpeg
P=Path(__file__).resolve().parents[1];O=P/'07_剪辑与预演';C=O/'segments';C.mkdir(exist_ok=True)
shots=json.loads((P/'00_制作规范/storyboard.json').read_text());ff=imageio_ffmpeg.get_ffmpeg_exe()
if not all(s['image_status']=='通过' and (P/s['image_path']).exists() for s in shots):
 raise SystemExit('Only render full animatic when all 56 frames are passed and present.')
sr=48000;audio=np.zeros(sr*300,dtype=np.float32);rng=np.random.default_rng(3056)
def cue(at,duration,freq,amp,noise=.1):
 n=int(duration*sr);t=np.arange(n)/sr
 signal=(np.sin(2*np.pi*freq*t)*np.exp(-t*7/duration)+noise*rng.standard_normal(n)*np.exp(-t*9/duration))*amp
 signal*=np.minimum(t/.008,1);i=int(at*sr);k=min(n,len(audio)-i)
 if i>=0 and k>0:audio[i:i+k]+=signal[:k]
for s in shots:
 n=int(s['id'][1:]);at=s['start'];d=s['duration']
 if n>=54:continue
 if n<=9:
  if n in [1,2,3,5,6]:cue(at+.8,.28,90 if n==3 else 160,.10,.2)
 elif n<=45:
  cue(at+.65,.30,115 if n%2 else 960,.075,.14)
  if n in [14,18,37,38]:cue(at+1.2,.4,420,.085,.08)
 else:
  if n not in [50]:cue(at+.7,.65,65 if n%2==0 else 150,.06,.12)
audio*=.75;st=np.column_stack([audio,audio*.97]);pcm=(np.clip(st,-.85,.85)*32767).astype('<i2')
wav=O/'临时节奏_自合成_48k.wav'
with wave.open(str(wav),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes(pcm.tobytes())
def render(s):
 out=C/(s['id']+'.mp4');frames=s['duration']*24
 if out.exists():return s['id']+' cached'
 if s['id']=='S056':vf='scale=1280:720,setsar=1,fade=t=out:st=4:d=2:color=white'
 else:
  # A very restrained virtual camera; does not animate character action.
  vf=f"scale=1920:1080,zoompan=z='1+0.022*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1280x720:fps=24,setsar=1"
 cmd=[ff,'-hide_banner','-loglevel','error','-y','-loop','1','-framerate','24','-i',str(P/s['image_path']),'-vf',vf,'-frames:v',str(frames),'-an','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-threads','2',str(out)]
 r=subprocess.run(cmd,capture_output=True,text=True)
 if r.returncode:raise RuntimeError(s['id']+r.stderr[-1000:])
 return s['id']+' encoded'
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
 for result in ex.map(render,shots):print(result,flush=True)
lst=C/'concat.txt';lst.write_text(''.join("file '"+str(C/(s['id']+'.mp4')).replace("'","'\\''")+"'\n" for s in shots))
out=O/'墨间双锋_300秒静态分镜动态预演.mp4'
subprocess.run([ff,'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(lst),'-i',str(wav),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','160k','-t','300','-movflags','+faststart',str(out)],check=True)
(O/'声音来源.md').write_text('全部临时声音由scripts/render_animatic.py从零合成，NumPy确定性随机种子3056；无第三方采样、音乐或录音。用于本项目节奏定位，可随本项目使用。非正式拟音或正式配乐。S056保持静音。\n')
print(out,flush=True)
