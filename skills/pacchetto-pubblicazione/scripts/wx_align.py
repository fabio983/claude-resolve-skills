# wx_align.py - WhisperX con cifre allineate correttamente (modulo condiviso).
# Il modello di allineamento italiano conosce solo lettere: cifre e simboli ("455€", "50%", "360\u00b0")
# restano senza tempi propri e schiacciano le parole vicine. Qui la trascrizione viene allineata con le
# cifre scritte in lettere e poi i tempi vengono riportati sui token originali, che restano in cifre.
# Inoltre la fine di ogni segmento viene estesa fino all'inizio del successivo (max `cap` s), perche'
# Whisper a volte chiude un segmento prima della fine reale del parlato.
#
# La conversione in lettere esiste per ora solo per l'italiano (--language it); con le altre lingue
# il modulo fa solo l'estensione dei segmenti e l'allineamento normale.
#
# Uso (python del venv WhisperX, con ffmpeg nel PATH):
#   python wx_align.py run   <audio> <out.json> [argomenti whisperx...]   trascrizione + allineamento
#   python wx_align.py align <raw.json> <audio> <out.json>                solo allineamento di un JSON gia' trascritto
# Da altri moduli: exec del file e chiamata a realign(...) o run(...).
# 1.1: secondo passaggio di riparazione. Su segmenti lunghi (cambio microfono, parlato senza pause)
#      l'allineamento puo' perdersi: una parola si allunga per secondi e le successive restano schiacciate
#      con score bassissimi. I tratti con >= 3 parole di fila sotto 0.3 (piu' le parole allungate > 1.2 s
#      fino a 3 parole prima o dopo) vengono riallineati su una finestra stretta; i nuovi tempi si tengono
#      solo se lo score medio sale di almeno 0.1.
VERSION = "1.1"
import os, re, sys, json, subprocess

WIN = os.name == "nt"

# ---------------- numeri in lettere (italiano) ----------------
_U = ("zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici "
      "quindici sedici diciassette diciotto diciannove").split()
_T = {2: "venti", 3: "trenta", 4: "quaranta", 5: "cinquanta", 6: "sessanta", 7: "settanta",
      8: "ottanta", 9: "novanta"}

def _it99(n):
    if n < 20:
        return _U[n]
    t, u = divmod(n, 10); w = _T[t]
    if u in (1, 8):
        w = w[:-1]
    return w + (_U[u] if u else "")

def _it999(n):
    h, r = divmod(n, 100)
    w = "" if h == 0 else ("cento" if h == 1 else _U[h] + "cento")
    if r:
        rw = _it99(r)
        if h and rw.startswith("ott"):
            w = w[:-1]
        w += rw
    return w or "zero"

def _it_int(n):
    if n < 1000:
        return _it999(n)
    if n < 10 ** 6:
        k, r = divmod(n, 1000)
        return ("mille" if k == 1 else _it999(k) + "mila") + (_it999(r) if r else "")
    if n < 10 ** 9:
        m, r = divmod(n, 10 ** 6)
        return ("un milione" if m == 1 else _it999(m) + " milioni") + (" " + _it_int(r) if r else "")
    return " ".join(_U[int(c)] for c in str(n))

def _num_it(s):
    """Cifre e simboli in parole italiane, come vengono pronunciati: il modello di allineamento
    conosce solo lettere, quindi '455€' deve diventare 'quattrocentocinquantacinque euro'."""
    s = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", s)          # 1.000 -> 1000
    def rep(m):
        a, dec = m.group(1), m.group(2)
        w = _it_int(int(a)) if not (len(a) > 1 and a.startswith("0")) else " ".join(_U[int(c)] for c in a)
        if dec:
            w += " virgola " + (" ".join(_U[int(c)] for c in dec) if dec.startswith("0") else _it_int(int(dec)))
        return " " + w + " "
    s = re.sub(r"(\d+)(?:,(\d+))?", rep, s)
    s = s.replace("\u20ac", " euro ").replace("%", " per cento ").replace("\u00b0", " gradi ").replace("$", " dollari ")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r" +([.,;:!?\u2026])", r"\1", s)
    return s.strip()

def _disp_tokens(text):
    """Token mostrati nei sottotitoli: "455€" diventa "455" + "euro" (come viene detto);
    "50%" e "360\u00b0" restano un token."""
    out = []
    for tok in text.split():
        m = re.match(r"^(.*\d)\u20ac(\W*)$", tok)
        if m:
            out += [m.group(1), "euro" + m.group(2)]
        else:
            out.append(tok)
    return out

def _repair(segments, model, meta, audio, device, thr=0.3, minrun=3, stretch=1.2):
    import whisperx
    W = [w for s in segments for w in s.get("words", [])]
    sc = lambda w: w.get("score", 0) if "start" in w else 0
    du = lambda w: (w["end"] - w["start"]) if "start" in w else 0
    runs, i = [], 0
    while i < len(W):
        if sc(W[i]) < thr:
            j = i
            while j < len(W) and sc(W[j]) < thr:
                j += 1
            if j - i >= minrun:
                runs.append((i, j))
            i = j
        else:
            i += 1
    aend = len(audio) / 16000.0
    report = []
    for a, b in runs:
        for k in range(a - 1, max(a - 4, -1), -1):   # parola allungata fino a 3 parole prima del tratto
            if du(W[k]) > stretch:
                a = k; break
        for k in range(b, min(b + 3, len(W))):        # o fino a 3 parole dopo
            if du(W[k]) > stretch:
                b = k + 1; break
        while a > 0 and du(W[a - 1]) > stretch:
            a -= 1
        while b < len(W) and du(W[b]) > stretch:
            b += 1
        if du(W[a]) > stretch:
            t0 = W[a]["start"]
        else:
            t0 = next((W[k]["end"] for k in range(a - 1, -1, -1) if "start" in W[k]), 0.0)
        t1 = next((W[k]["start"] for k in range(b, len(W)) if "start" in W[k]), aend)
        groups, norm = [], []
        for w in W[a:b]:
            n = _num_it(w["word"]).split() or [w["word"]]
            groups.append(len(n)); norm += n
        try:
            r = whisperx.align([{"start": t0, "end": t1, "text": " " + " ".join(norm)}], model, meta, audio,
                               device, return_char_alignments=False)
        except Exception as e:
            report.append({"da": W[a]["word"], "a": W[b - 1]["word"], "esito": "errore " + str(e)[:80]}); continue
        aw = [w for s in r["segments"] for w in s.get("words", [])]
        if len(aw) != sum(groups):
            report.append({"da": W[a]["word"], "a": W[b - 1]["word"], "esito": "conteggio diverso"}); continue
        new, p = [], 0
        for n in groups:
            tm = [x for x in aw[p:p + n] if "start" in x]; p += n
            new.append((tm[0]["start"], tm[-1]["end"], min(x.get("score", 0) for x in tm)) if tm else None)
        old_m = sum(sc(w) for w in W[a:b]) / (b - a)
        new_m = sum(x[2] if x else 0 for x in new) / (b - a)
        ok = bool(new_m > old_m + 0.1)   # gli score possono essere numpy: bool() per il JSON
        if ok:
            for w, x in zip(W[a:b], new):
                if x:
                    w["start"], w["end"], w["score"] = x[0], x[1], round(x[2], 3)
        report.append({"da": W[a]["word"], "a": W[b - 1]["word"], "finestra": [round(t0, 2), round(t1, 2)],
                       "parole": b - a, "score_prima": round(old_m, 2), "score_dopo": round(new_m, 2),
                       "applicato": ok})
    for s in segments:
        tw = [w for w in s.get("words", []) if "start" in w]
        if tw:
            s["start"], s["end"] = tw[0]["start"], tw[-1]["end"]
    return report

def realign(raw_json, audio_path, out_json, language="it", cap=5.0, device=None, repair=True):
    conv = _num_it if language.lower().startswith("it") else (lambda x: x)
    d = json.load(open(raw_json, encoding="utf-8"))
    S = [s for s in d["segments"] if s.get("text", "").strip()]
    segs, groups = [], []
    for k, s in enumerate(S):
        end = s["end"]
        if k + 1 < len(S):
            end = max(end, min(S[k + 1]["start"] - 0.05, end + cap))
        norm = []
        for t in _disp_tokens(s["text"]):
            n = conv(t).split() or [t]
            groups.append((t, len(n))); norm += n
        segs.append({"start": s["start"], "end": end, "text": " " + " ".join(norm)})
    import whisperx
    if device is None:
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
    model, meta = whisperx.load_align_model(language_code=language, device=device)
    audio = whisperx.load_audio(audio_path)
    res = whisperx.align(segs, model, meta, audio, device, return_char_alignments=False)
    aw = [(si, w) for si, s in enumerate(res["segments"]) for w in s.get("words", [])]
    total = sum(n for _, n in groups)
    mapped = len(aw) == total
    if mapped:
        out = [{"words": []} for _ in res["segments"]]; p = 0
        for t, n in groups:
            part = aw[p:p + n]; p += n
            timed = [w for _, w in part if "start" in w]
            w = {"word": t}
            if timed:
                w.update(start=timed[0]["start"], end=timed[-1]["end"],
                         score=round(min(x.get("score", 0) for x in timed), 3))
            out[part[0][0]]["words"].append(w)
        segments = []
        for s in out:
            if not s["words"]:
                continue
            tw = [w for w in s["words"] if "start" in w]
            s["start"] = tw[0]["start"] if tw else None
            s["end"] = tw[-1]["end"] if tw else None
            s["text"] = " " + " ".join(w["word"] for w in s["words"])
            segments.append(s)
        for k, s in enumerate(segments):   # segmenti senza parole allineate: tempi dei vicini
            if s["start"] is None:
                prev = segments[k - 1]["end"] if k else 0
                s["start"] = s["end"] = prev
    else:   # conteggio diverso (caso raro): restano le parole in lettere, con i tempi giusti
        segments = res["segments"]
    rip = _repair(segments, model, meta, audio, device) if repair else []
    d2 = {"segments": segments, "language": language,
          "wx_align": {"version": VERSION, "cifre_ripristinate": mapped, "riparazioni": rip}}
    json.dump(d2, open(out_json + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, default=float)
    os.replace(out_json + ".tmp", out_json)
    return {"segmenti": len(segments), "cifre_ripristinate": mapped, "riparazioni": rip, "parole": sum(len(s.get("words", [])) for s in segments)}

def run(audio, out_json, extra):
    """WhisperX senza allineamento (JSON grezzo in <cartella di out>/raw), poi realign."""
    raw = os.path.join(os.path.dirname(os.path.abspath(out_json)), "raw"); os.makedirs(raw, exist_ok=True)
    exe = os.path.join(os.path.dirname(sys.executable), "whisperx.exe" if WIN else "whisperx")
    lang = extra[extra.index("--language") + 1] if "--language" in extra else "it"
    cmd = [exe, audio] + list(extra) + ["--no_align", "--output_format", "json", "--output_dir", raw]
    r = subprocess.run(cmd)
    if r.returncode:
        raise RuntimeError("whisperx terminato con codice %d" % r.returncode)
    rawj = os.path.join(raw, os.path.splitext(os.path.basename(audio))[0] + ".json")
    print("Allineamento...", flush=True)
    return realign(rawj, audio, out_json, language=lang)

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "run":
        info = run(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif mode == "align":
        info = realign(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        raise SystemExit("modalita sconosciuta: " + mode)
    print("ALIGN_DONE " + json.dumps(info, default=float), flush=True)
