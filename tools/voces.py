"""Graba la voz de la narradora a partir de tools/guion.json.

Uso:  pip install qwen-tts soundfile torch     (con placa de video; 6 GB alcanzan)
      python tools/voces.py CARPETA_DE_TRABAJO [id ...]

Modelo: Qwen3-TTS-12Hz-1.7B-VoiceDesign (licencia Apache 2.0), que se baja solo de Hugging Face.

1. Parte de la abuela elegida (tools/abuela.pt: ella leyendo la frase i2). Si ese archivo no está,
   inventa una nueva a partir de la descripción de más abajo.
2. Cada línea se graba como continuación de esa frase: así es siempre la misma señora. Lleva su
   propia indicación de actuación (tools/tonos.json).
3. De cada línea hace varias tomas y se queda con la que mejor conserva el timbre, dura lo que
   tiene que durar y tiene la entonación más viva.
Para cambiar de voz: borrá tools/abuela.pt, cambiá SEMILLA o ABUELA y usá otra carpeta de trabajo.
"""
import json, os, re, sys, time, warnings
from pathlib import Path
import numpy as np, soundfile as sf

warnings.filterwarnings("ignore"); raiz = Path(__file__).resolve().parent.parent
trab = Path(sys.argv[1]); (trab / "tomas").mkdir(parents=True, exist_ok=True)
guion = json.loads((raiz / "tools/guion.json").read_text(encoding="utf-8")); tonos = json.loads((raiz / "tools/tonos.json").read_text(encoding="utf-8")); ids = sys.argv[2:] or list(guion)
SEMILLA, FRASE, TOMAS, LOTE = 21, "i2", 4, 12
ABUELA = ("A sweet old Argentine storyteller woman in her sixties with a natural Buenos Aires accent, speaking softly by the fireplace. Mellow low female voice, a little raspy, full of affection and mischief. "
          "She lingers on magical words, speeds up when excited, lowers to a near whisper for secrets. Spontaneous, intimate, never flat, never reading like a machine.")
ACTUA = "An Argentine grandmother in her late sixties telling a bedtime story to her grandchildren, Rioplatense Spanish, warm and slightly husky, close to the microphone, spontaneous and human. Right now: "


class Voz:
    def __init__(s):
        import torch; from qwen_tts import Qwen3TTSModel; s.t = torch
        s.m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa")
        s.m.model.generate_speaker_prompt = lambda p: [None] * len(p["ref_code"])     # la referencia entra como comienzo de la frase: no hace falta el modelo clonador

    def di(s, textos, dirs, ref=None, ref_txt=None, seed=0, **k):
        m, t0, n = s.m, time.time(), len(textos); s.t.manual_seed(seed); kw = {}
        ids_ = m._tokenize_texts([m._build_assistant_text(x) for x in textos]); ins = [m._tokenize_texts([m._build_instruct_text(d)])[0] for d in dirs]
        if ref is not None: kw = dict(ref_ids=[m._tokenize_texts([m._build_ref_text(ref_txt)])[0]] * n, voice_clone_prompt=dict(ref_code=[ref] * n, ref_spk_embedding=[None] * n, x_vector_only_mode=[False] * n, icl_mode=[True] * n))
        with s.t.no_grad():
            cod, _ = m.model.generate(input_ids=ids_, instruct_ids=ins, languages=["Spanish"] * n, non_streaming_mode=True, **kw, **m._merge_generate_kwargs(**{"max_new_tokens": 300, **k})); out = []
            for c in cod:
                w, sr = m.model.speech_tokenizer.decode([{"audio_codes": s.t.cat([ref.to(c.device), c]) if ref is not None else c}]); w = w[0]; out.append(w[int(len(ref) / (len(ref) + len(c)) * len(w)):] if ref is not None else w)
        print(f"{n} tomas en {time.time() - t0:.0f} s", flush=True); return out, [c.cpu() for c in cod], sr


# ---------- medidas ----------
def medir(a, sr):
    """timbre (envolvente espectral media y su variación), rango de entonación en semitonos y porcentaje de silencio"""
    n, h, m = 1024, 256, 40; X = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(a, n)[::h] * np.hanning(n))) ** 2; E = X.sum(1); f = np.linspace(0, sr / 2, X.shape[1])
    M = lambda x: 2595 * np.log10(1 + x / 700); c = 700 * (10 ** (np.linspace(M(80), M(8000), m + 2) / 2595) - 1); B = np.maximum(0, np.minimum((f[None] - c[:-2, None]) / (c[1:-1] - c[:-2])[:, None], (c[2:, None] - f[None]) / (c[2:] - c[1:-1])[:, None]))
    L = np.log(X @ B.T + 1e-8)[E > E.max() * .01]; L -= L.mean(1, keepdims=True); C = L @ np.cos(np.pi / m * (np.arange(m) + .5)[None] * np.arange(1, 17)[:, None]).T / m
    n = int(.04 * sr); V = np.lib.stride_tricks.sliding_window_view(a, n)[::n // 2]; r = np.sqrt((V ** 2).mean(1)); ac = np.fft.irfft(np.abs(np.fft.rfft(V * np.hanning(n), 2 * n)) ** 2)[:, :n]; lo, hi = sr // 420, sr // 90; k = lo + ac[:, lo:hi].argmax(1)
    f0 = (sr / k)[(ac[np.arange(len(k)), k] > .5 * ac[:, 0]) & (r > r.max() * .06)]; return np.concatenate([C.mean(0), .7 * C.std(0)]), float(np.subtract(*np.percentile(12 * np.log2(f0), [90, 10]))), float(np.median(f0)), float((r < r.max() * .03).mean())


def recorta(a, sr, tope=.85):
    """saca el silencio de las puntas y acorta las pausas demasiado largas"""
    n = int(.02 * sr); r = np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)); v = r > max(r.max() * .022, .0025); i = np.where(v)[0]; i0, i1 = max(i[0] - 3, 0), min(i[-1] + 9, len(r)); out, k = [], i0
    while k < i1:
        j = k
        while j < i1 and v[j] == v[k]: j += 1
        p = a[k * n:j * n]; m = int(tope * sr)
        if not v[k] and len(p) > m: q = int(.02 * sr); g = np.linspace(0, 1, q); x, y = p[:m // 2].copy(), p[-(m - m // 2):].copy(); x[-q:] = x[-q:] * (1 - g) + y[:q] * g; p = np.concatenate([x, y[q:]])
        out.append(p); k = j
    a = np.concatenate(out); q = int(.008 * sr); a[:q] *= np.linspace(0, 1, q); q = int(.06 * sr); a[-q:] *= np.linspace(1, 0, q); return a


def masteriza(a, sr):
    """sin eco ni efectos: saca el retumbe, iguala el volumen y ataja los picos"""
    F = np.fft.rfft(a, len(a) + sr); f = np.fft.rfftfreq(len(a) + sr, 1 / sr); a = np.fft.irfft(F / np.sqrt(1 + (65 / np.maximum(f, 1)) ** 6))[:len(a)]
    n = int(.4 * sr); r = np.sqrt((np.lib.stride_tricks.sliding_window_view(a, n)[::n // 4] ** 2).mean(1)); a = a * (10 ** (-17.1 / 20) / np.sqrt((r[r > r.max() * .1] ** 2).mean()))
    u = .5; a = np.where(np.abs(a) > u, np.sign(a) * (u + (.86 - u) * np.tanh((np.abs(a) - u) / (.86 - u))), a); return np.concatenate([a, np.zeros(int(.3 * sr))]).astype(np.float32)


if __name__ == "__main__":
    pend = [(i, t) for t in range(TOMAS) for i in ids if not (trab / f"tomas/{i}_{t}.wav").exists()]; pt = raiz / "tools/abuela.pt"
    if pend or not pt.exists():
        v = Voz(); T = v.t
        if not pt.exists(): T.save(v.di([guion[FRASE]], [ABUELA], seed=SEMILLA)[1][0], pt)
        ref = T.load(pt); w, sr = v.m.model.speech_tokenizer.decode([{"audio_codes": ref}]); sf.write(trab / "referencia.wav", w[0], sr); pend.sort(key=lambda p: (p[1], len(guion[p[0]])))
        for k in range(0, len(pend), LOTE):
            g = pend[k:k + LOTE]; w, _, sr = v.di([guion[i] for i, _ in g], [ACTUA + tonos[i] for i, _ in g], ref=ref, ref_txt=guion[FRASE], seed=100 + k + SEMILLA, max_new_tokens=int(60 + 1.55 * max(len(guion[i]) for i, _ in g)))
            for (i, t), a in zip(g, w): sf.write(trab / f"tomas/{i}_{t}.wav", a, sr)
    R = medir(*sf.read(trab / "referencia.wav")); inf = {}
    for i in ids:
        c = []
        for t in range(TOMAS):
            a, sr = sf.read(trab / f"tomas/{i}_{t}.wav"); a = recorta(a, sr); h, rg, f0, sil = medir(a, sr); c.append([len(a) / sr, float(np.linalg.norm(h - R[0])), rg, f0, sil, a, t])
        md = np.median([x[0] for x in c]); esp = .35 + len(guion[i]) / 13.5
        for x in c: x.append(x[1] + 1.6 * abs(np.log(x[0] / md)) + .9 * max(0, abs(np.log(x[0] / esp)) - .25) - .035 * min(x[2], 10) + .05 * abs(12 * np.log2(x[3] / R[2])) + 2 * max(0, x[4] - .42))
        x = min(c, key=lambda x: x[-1]); sf.write(raiz / f"audio/{i}.mp3", masteriza(x[5], sr), sr, format="MP3", subtype="MPEG_LAYER_III", bitrate_mode="VARIABLE", compression_level=.35)
        inf[i] = dict(toma=x[6], dura=round(x[0], 1), esperado=round(esp, 1), otras=[round(y[0], 1) for y in c], timbre=round(x[1], 2), rango=round(x[2], 1), f0=round(x[3])); print(i, inf[i], flush=True)
    (trab / "informe.json").write_text(json.dumps(inf, indent=1), encoding="utf-8")
