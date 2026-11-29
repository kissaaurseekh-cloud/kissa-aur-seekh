# Hindi voice for all videos (since 29 Nov 2026, chosen by Akshita by ear):
#   narrator (F) = Piper "pratham", men's dialogue (M) = Piper "rohan".
# Models come from the sherpa-onnx GitHub release (setup.sh downloads them to models/piper/).
# Speed is set INSIDE the model (length_scale) - never speed voice up with ffmpeg atempo,
# that is what made the old voice sound robotic.
import os, re, numpy as np
from piper import PiperVoice, SynthesisConfig

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'models', 'piper') + '/'
VOICES = {'female': 'hi_IN-pratham-medium', 'male': 'hi_IN-rohan-medium'}
_cache = {}

# words the Hindi phonemizer says badly -> spellings that come out right
FIX = {
    'सब्सक्राइब': 'सबस्क्राइब',   # was "sub-sa-kraib"
}

def _voice(spk):
    n = VOICES[spk]
    if n not in _cache:
        _cache[n] = PiperVoice.load(f'{D}vits-piper-{n}/{n}.onnx')
    return _cache[n]

def clean(t):
    for a, b in FIX.items():
        t = t.replace(a, b)
    t = t.replace('।', '.').replace('…', ',').replace('"', '').replace('—', ',')
    return re.sub(r'\s+', ' ', t).strip()

def say(text, spk='female', pace=1.0):
    """spk: 'female' (= narrator, pratham) or 'male' (rohan). pace > 1 speaks faster."""
    v = _voice(spk)
    cfg = SynthesisConfig(length_scale=1.0 / pace)
    w = np.concatenate([c.audio_float_array for c in v.synthesize(clean(text), syn_config=cfg)])
    return w.astype(np.float32), v.config.sample_rate

if __name__ == '__main__':
    import soundfile as sf
    for spk in ('female', 'male'):
        w, sr = say("ऐसी और कहानियों के लिए, चैनल को सब्सक्राइब कीजिए।", spk, 1.1)
        sf.write(f'test_voice_{spk}.wav', w, sr); print(spk, round(len(w) / sr, 2), sr)
