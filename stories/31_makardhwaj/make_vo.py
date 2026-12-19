import os as _os, sys as _sys
_ENGINE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'engine')
_sys.path.insert(0, _ENGINE)
import sys, json, numpy as np, soundfile as sf, subprocess
from voice import say  # Piper pratham/rohan, see engine/voice.py
from script import SCENES
out={}
for sid,lines in SCENES:
    for i,item in enumerate(lines):
        spk,txt=item[0],item[1]
        w,sr=say(txt,'female' if spk=='F' else 'male',pace=1.25 if sid=='hook' else 1.12)  # v4: hook line <= 2 s
        a=np.abs(w); idx=np.where(a>0.015)[0]; w=w[max(0,idx[0]-300):idx[-1]+700]
        sf.write('raw.wav',w,sr)
        f=f'vo/{sid}_{i}.wav'
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i','raw.wav','-af','aresample=24000',f],check=True)
        d=sf.info(f).duration; out[f]=d; print(f,round(d,2),flush=True)
json.dump(out,open('vo/durs.json','w')); print('speech',sum(out.values()))
