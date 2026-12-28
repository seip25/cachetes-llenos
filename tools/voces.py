"""Graba la voz de la narradora a partir de tools/guion.json.

Uso:  pip install qwen-tts soundfile scipy torch     (con placa de video; 6 GB alcanzan)
      python tools/voces.py CARPETA_DE_TRABAJO [id ...] [--a CARPETA_DE_SALIDA] [--nombre Lila,Sofía] [--tomas 5] [--lote 10]

Modelo: Qwen3-TTS-12Hz-1.7B-VoiceDesign (licencia Apache 2.0), que se baja solo de Hugging Face.

1. Parte de la abuela elegida (tools/abuela.pt: ella leyendo i2 y h1, y el texto de lo que dice).
   Si ese archivo no está, inventa una nueva a partir de la descripción de más abajo.
2. Las indicaciones van en castellano: en inglés se le pega el acento. Cada línea se graba como continuación de esa frase: así es siempre la misma señora. Lleva su
   propia indicación de actuación (tools/tonos.json).
3. De cada línea hace varias tomas y se queda con la que mejor conserva el timbre, dura lo que
   tiene que durar, tiene la entonación más viva y menos suena a inglés (r retroflejas, t y p sopladas).
4. La elección es automática y a veces premia una toma donde la voz pega un gallito en una palabra: escuchá
   siempre el resultado (las otras tomas quedan en CARPETA_DE_TRABAJO/tomas). i1, b4 y c3 están
   unidas de dos tomas, en una pausa. v4 y f3 se eligieron a mano entre más tomas: "Quietita" escrita con
   qu sale "cuietita", como quiet en inglés (por eso está en SUENA), y en "versión" la r tiene que dar un
   golpecito y la o no puede abrirse. La medida de acento de acá no detecta ninguna de las dos cosas.
Con --nombre graba solo las líneas que llaman a quien escucha, con esos nombres en lugar de "mi amor", en audio/<nombre>/.
   Después hay que sumarlos a NOMBRES en index.html y a tools/nombres.json.
Para cambiar de voz: borrá tools/abuela.pt, cambiá SEMILLA o ABUELA y usá otra carpeta de trabajo.
"""
import json, os, re, sys, time, warnings
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import lfilter, medfilt, resample_poly

warnings.filterwarnings("ignore"); raiz = Path(__file__).resolve().parent.parent
trab = Path(sys.argv[1]); (trab / "tomas").mkdir(parents=True, exist_ok=True)
FRASE_REF = "i2"
guion = json.loads((raiz / "tools/guion.json").read_text(encoding="utf-8")); tonos = json.loads((raiz / "tools/tonos.json").read_text(encoding="utf-8"))
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
if "--nombre" in sys.argv:
    import unicodedata; textos, dirs = {FRASE_REF: guion[FRASE_REF]}, {}; propias = json.loads((raiz / "tools/nombres.json").read_text(encoding="utf-8"))["propias"]
    for nom in arg("--nombre", "").split(","):
        clave = "".join(c for c in unicodedata.normalize("NFD", nom.lower()) if not unicodedata.combining(c))
        for i, x in (propias.get(clave) or {i: guion[i].replace("bien!", f"bien, {nom}!") if i == "salto2" else re.sub("mi (amor|cielo)", nom, guion[i], count=1) for i in "hola cap4 gato1 halcon4 esconde3 esquiva3 salto2 s0a fin1".split()}).items():
            textos[f"{clave}/{i}"] = x; dirs[f"{clave}/{i}"] = tonos[i]
    guion, tonos = textos, dirs
destino = Path(sys.argv[sys.argv.index("--a") + 1]) if "--a" in sys.argv else raiz / "audio"; ids = [x for x in sys.argv[2:] if x in guion] or list(tonos)
for i in ids: (trab / f"tomas/{i}").parent.mkdir(parents=True, exist_ok=True); (destino / i).parent.mkdir(parents=True, exist_ok=True)
SEMILLA, FRASE, TOMAS, LOTE = 21, FRASE_REF, int(arg("--tomas", 5)), int(arg("--lote", 10))     # si la placa se llena, --lote 5 va más rápido
SUENA = {"viento": "biento", "Quietita": "Kietita", "quietita": "kietita"}     # cómo escribírsela a la voz para que la diga bien; los subtítulos no cambian
ABUELA = ("A sweet old Argentine storyteller woman in her sixties with a natural Buenos Aires accent, speaking softly by the fireplace. Mellow low female voice, a little raspy, full of affection and mischief. "
          "She lingers on magical words, speeds up when excited, lowers to a near whisper for secrets. Spontaneous, intimate, never flat, never reading like a machine.")
ACTUA = ("Abuela argentina, porteña de toda la vida, de casi setenta años, que les cuenta un cuento a sus nietos antes de dormir. Habla en su lengua materna, el castellano rioplatense, con pronunciación bien porteña: "
         "la erre vibrante, la te y la de suaves, las vocales puras. Voz cálida, un poco ronca, cerca del micrófono, espontánea y humana. Ahora: ")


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


def acento(a, sr):
    """qué tanto suena a inglés: ms de r retrofleja por segundo de voz (F3 muy por debajo de lo normal en ella)
    y proporción de p, t, k sopladas (más de 50 ms entre el estallido y la voz)"""
    b = resample_poly(a, 10400, sr); q = lfilter([1, -.94], [1], b); n, h, o = 291, 52, 11; vent = lambda x: np.lib.stride_tricks.sliding_window_view(x, n)[::h]; ac = lambda x: np.fft.irfft(np.abs(np.fft.rfft(x, 2 * n)) ** 2)[:, :n]
    V = vent(b); E = np.sqrt((V ** 2).mean(1)); A = ac(V * np.hanning(n)); son = (A[:, 24:80].max(1) > .42 * A[:, 0]) & (E > E.max() * .07); R = ac(vent(q) * np.hamming(n)); F = np.full((len(V), 4), np.nan)
    for i in np.where(son)[0]:
        r = R[i, :o + 1]; z = np.roots(np.r_[1, -np.linalg.solve(r[np.abs(np.subtract.outer(np.arange(o), np.arange(o)))] + np.eye(o) * r[0] * 1e-6, r[1:])]); z = z[z.imag > 0]; f = np.angle(z) * 10400 / 2 / np.pi
        f = np.sort(f[(f > 200) & (-np.log(np.abs(z)) * 10400 / np.pi < 650)]); F[i, :min(4, len(f))] = f[:4]
    G = np.stack([medfilt(np.nan_to_num(F[:, c]), 5) for c in range(3)], 1); tope = .8 * np.nanpercentile(F[son, 2], 60)
    m = son & (G[:, 2] > 1300) & (G[:, 2] < tope) & (G[:, 1] > 1050) & (G[:, 1] < 2150) & (G[:, 0] > 330) & (G[:, 0] < 760); d = np.diff(np.r_[0, m.astype(int), 0]); t = np.where(d < 0)[0] - np.where(d > 0)[0]
    b = resample_poly(a, 16000, sr); n, h = 400, 32; V = vent(b) * np.hanning(n); P = np.abs(np.fft.rfft(V, 1024)) ** 2; fr = np.fft.rfftfreq(1024, 1 / 16000); hf = 10 * np.log10(P[:, (fr > 1800) & (fr < 7000)].sum(1) + 1e-9); A = ac(V); e = np.sqrt((vent(b) ** 2).mean(1))
    voz = (A[:, 38:123].max(1) > .45 * A[:, 0]) & (e > e.max() * .05); piso, s = np.percentile(hf, 95) - 32, []
    for i in np.where(voz[1:] & ~voz[:-1])[0] + 1:
        j = i - 1
        while j > 0 and not voz[j] and hf[j] > piso: j -= 1
        if voz[i:i + 12].all() and j > 12 and (hf[j - 10:j] < piso).mean() > .7 and i - j <= 65: s.append((i - j) * 2)
    return float(5 * t[t >= 5].sum() / max(son.sum() * .005, .1)), float(np.mean(np.array(s or [0]) > 50))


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
        if not pt.exists(): T.save(dict(codigos=v.di([guion[FRASE]], [ABUELA], seed=SEMILLA)[1][0], texto=guion[FRASE]), pt)
        d = T.load(pt); ref, dice = d["codigos"], d["texto"]; w, sr = v.m.model.speech_tokenizer.decode([{"audio_codes": ref}]); sf.write(trab / "referencia.wav", w[0], sr); pend.sort(key=lambda p: (p[1], len(guion[p[0]])))
        for k in range(0, len(pend), LOTE):
            g = pend[k:k + LOTE]; w, _, sr = v.di([re.sub(r"\w+", lambda m: SUENA.get(m[0], m[0]), guion[i]) for i, _ in g], [ACTUA + tonos[i] for i, _ in g], ref=ref, ref_txt=dice, seed=100 + k + SEMILLA, max_new_tokens=int(60 + 1.55 * max(len(guion[i]) for i, _ in g)))
            for (i, t), a in zip(g, w): sf.write(trab / f"tomas/{i}_{t}.wav", a, sr)
    R = medir(*sf.read(trab / "referencia.wav")); inf = {}
    for i in ids:
        c = []
        for t in range(TOMAS):
            a, sr = sf.read(trab / f"tomas/{i}_{t}.wav"); a = recorta(a, sr); h, rg, f0, sil = medir(a, sr); c.append([len(a) / sr, float(np.linalg.norm(h - R[0])), rg, f0, sil, a, t, acento(a, sr)])
        md = np.median([x[0] for x in c]); esp = .35 + len(guion[i]) / 13.5
        for x in c: x.append(x[1] + 1.6 * abs(np.log(x[0] / md)) + .9 * max(0, abs(np.log(x[0] / esp)) - .25) - .035 * min(x[2], 10) + .05 * abs(12 * np.log2(x[3] / R[2])) + 2 * max(0, x[4] - .42) + .022 * x[7][0] + 1.6 * x[7][1])
        x = min(c, key=lambda x: x[-1]); sf.write(destino / f"{i}.mp3", masteriza(x[5], sr), sr, format="MP3", subtype="MPEG_LAYER_III", bitrate_mode="VARIABLE", compression_level=.35)
        inf[i] = dict(toma=x[6], dura=round(x[0], 1), esperado=round(esp, 1), otras=[round(y[0], 1) for y in c], timbre=round(x[1], 2), rango=round(x[2], 1), f0=round(x[3]), ingles=[round(x[7][0]), round(x[7][1], 2)], ingles_otras=[round(y[7][0]) for y in c]); print(i, inf[i], flush=True)
    (trab / "informe.json").write_text(json.dumps(inf, indent=1), encoding="utf-8")
