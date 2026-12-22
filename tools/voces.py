"""Graba la voz del narrador a partir de tools/guion.json.

Uso:  pip install piper-tts   (y ffmpeg instalado)
      python tools/voces.py MODELO.onnx [id ...]

Modelo: es_MX-claude-high de Piper (licencia Apache 2.0), incluido en
vits-piper-es_MX-claude-high.tar.bz2 de las versiones "tts-models" de k2-fsa/sherpa-onnx.
"""
import json, subprocess, sys, wave
from pathlib import Path
from piper_tts import PiperVoice, SynthesisConfig

raiz = Path(__file__).resolve().parent.parent
guion = json.loads((raiz / "tools/guion.json").read_text(encoding="utf-8"))
ids = sys.argv[2:] or list(guion)
voz = PiperVoice.load(sys.argv[1])
cfg = SynthesisConfig(length_scale=1.2, noise_scale=.667, noise_w_scale=.8)
PAUSA = .4  # segundos entre oraciones
# sin silencios en las puntas, voz más cálida, un poco de sala y volumen parejo
FILTRO = ("silenceremove=start_periods=1:start_threshold=-48dB,areverse,silenceremove=start_periods=1:start_threshold=-48dB,areverse,"
          "highpass=f=70,equalizer=f=210:t=q:w=1:g=2.5,equalizer=f=3200:t=q:w=1.2:g=1.5,"
          "apad=pad_dur=0.45,aecho=0.95:0.6:31|47:0.06|0.04,loudnorm=I=-17:TP=-1.5:LRA=9")
(raiz / "audio").mkdir(exist_ok=True)
for i in ids:
    tmp = raiz / "audio" / f"{i}.wav"
    with wave.open(str(tmp), "wb") as w:
        for n, c in enumerate(voz.synthesize(guion[i], cfg)):
            if not n:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(c.sample_rate)
            else:
                w.writeframes(bytes(2 * int(c.sample_rate * PAUSA)))
            w.writeframes(c.audio_int16_bytes)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", FILTRO, "-ar", "44100", "-ac", "1", "-b:a", "64k", raiz / "audio" / f"{i}.mp3"], check=True)
    tmp.unlink()
