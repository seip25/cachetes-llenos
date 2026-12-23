"""Graba la voz de la narradora a partir de tools/guion.json.

Uso:  pip install piper-tts numpy   (y ffmpeg instalado)
      python tools/voces.py MODELO.onnx [id ...]

Modelo: es_MX-claude-high de Piper (licencia Apache 2.0), incluido en
vits-piper-es_MX-claude-high.tar.bz2 de las versiones "tts-models" de k2-fsa/sherpa-onnx.

De cada frase graba varias tomas y se queda con la de entonación más viva. Para que además
controle que se entienda, poné en WHISPER la carpeta de un whisper de sherpa-onnx
(pip install sherpa-onnx): transcribe cada toma y descarta las que salen peor.
"""
import difflib, json, os, re, subprocess, sys, unicodedata
from pathlib import Path
import numpy as np
from piper_tts import PiperVoice, SynthesisConfig

raiz = Path(__file__).resolve().parent.parent
guion = json.loads((raiz / "tools/guion.json").read_text(encoding="utf-8"))
ids = sys.argv[2:] or list(guion)
voz = PiperVoice.load(sys.argv[1])
TOMAS = [(1.08, .667, .8), (1.1, .8, .9), (1.12, .8, 1.0), (1.1, .9, .9), (1.14, .75, 1.0)]  # duración, tono, ritmo
# sin eco ni estirones: es lo que más delata a una voz sintética
FILTRO = ("silenceremove=start_periods=1:start_threshold=-48dB,areverse,silenceremove=start_periods=1:start_threshold=-48dB,areverse,"
          "highpass=f=70,equalizer=f=210:t=q:w=1:g=2,equalizer=f=6500:t=q:w=1:g=-1.5,apad=pad_dur=0.35,loudnorm=I=-17:TP=-1.5:LRA=11")


def pausa(frase):
    """Segundos de silencio después de una oración: no todas respiran igual."""
    return .55 if frase.endswith("...") else .3 if frase[-1] in "!?" else .3 + min(.2, len(frase) / 400)


def toma(texto, dur, tono, ritmo):
    cfg, partes, sr = SynthesisConfig(length_scale=dur, noise_scale=tono, noise_w_scale=ritmo), [], 22050
    frases = re.findall(r"[^.!?]+[.!?]+", texto) or [texto]
    for n, f in enumerate(frases):
        f = f.strip()
        for c in voz.synthesize(f, cfg):
            sr = c.sample_rate
            partes.append(np.frombuffer(c.audio_int16_bytes, np.int16).astype(np.float32) / 32768)
        if n < len(frases) - 1:
            partes.append(np.zeros(int(sr * pausa(f)), np.float32))
    return np.concatenate(partes), sr


def viveza(a, sr):
    """Cuánto sube y baja el tono, en semitonos."""
    n, f0 = int(sr * .04), []
    for i in range(0, len(a) - n, n // 2):
        v = a[i:i + n] * np.hanning(n)
        if np.sqrt((v ** 2).mean()) < .02:
            continue
        c = np.fft.irfft(np.abs(np.fft.rfft(v, 2 * n)) ** 2)[:n]
        lo, hi = int(sr / 380), int(sr / 100)
        k = lo + int(c[lo:hi].argmax())
        if c[k] > .45 * c[0]:
            f0.append(12 * np.log2(sr / k))
    return float(np.subtract(*np.percentile(f0, [90, 10]))) if len(f0) > 8 else 0.


oir = lambda a, sr, t: 1.
if os.environ.get("WHISPER"):
    import sherpa_onnx
    d = Path(os.environ["WHISPER"])
    una = lambda p: str(next(d.glob(p)))
    rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=una("*encoder.int8.onnx"), decoder=una("*decoder.int8.onnx"), tokens=una("*tokens.txt"), language="es", num_threads=1)
    pal = lambda s: re.findall(r"\w+", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())

    def oir(a, sr, t):
        s = rec.create_stream()
        s.accept_waveform(sr, a)
        rec.decode_stream(s)
        return difflib.SequenceMatcher(None, pal(t), pal(s.result.text)).ratio()

(raiz / "audio").mkdir(exist_ok=True)
for i in ids:
    t = [(a, sr, oir(a, sr, guion[i]), viveza(a, sr)) for a, sr in (toma(guion[i], *k) for k in TOMAS)]
    tope = max(x[2] for x in t)
    a, sr, claro, vivo = max((x for x in t if x[2] >= tope - .03), key=lambda x: x[3])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", FILTRO, "-ar", "44100", "-ac", "1", "-b:a", "80k",
                    str(raiz / "audio" / f"{i}.mp3")], input=a.tobytes(), check=True)
    print(i, f"claridad {claro:.2f}  entonación {vivo:.1f} (tomas: {' '.join(f'{x[2]:.2f}/{x[3]:.1f}' for x in t)})", flush=True)
