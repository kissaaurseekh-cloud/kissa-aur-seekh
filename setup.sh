#!/usr/bin/env bash
# One-time setup for a fresh workspace: Python packages + Hindi voice model.
set -e
cd "$(dirname "$0")"
pip install --break-system-packages -q skia-python soundfile pillow numpy piper-tts 2>&1 | grep -v -i warning || true
which ffmpeg >/dev/null || { echo "ffmpeg missing"; exit 1; }
# Hindi voices (Piper, from the sherpa-onnx GitHub release): pratham = narrator, rohan = men. See engine/voice.py.
mkdir -p models/piper
for v in hi_IN-pratham-medium hi_IN-rohan-medium; do
  if [ ! -f models/piper/vits-piper-$v/$v.onnx ]; then
    curl -sSL https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-$v.tar.bz2 | tar xj -C models/piper
  fi
done
python3 -c "import sys; sys.path.insert(0,'engine'); from voice import say; say('नमस्ते'); print('voice model ready')"
