# primo_taglio.py - pipeline "primo taglio A-Roll" per DaVinci Resolve (via MCP run_script_unsafe)
# Uso: exec(open(PATH, encoding="utf-8").read(), globals()) poi chiamare le funzioni con `project`.
# I valori {{...}} vengono sostituiti dalla skill quando copia il modulo sul computer.
# 1.3: cifre convertite in parole prima dell'allineamento WhisperX (trascrizione e allineamento in due fasi),
#      coda delle clip estesa oltre le pause brevi, modalita "traccia" per script non letti alla lettera,
#      marker rossi solo su voce non trascritta e nel punto giusto, risoluzione timeline opzionale.
# 1.4: file di lavoro (job, WAV, trascrizione) nella cartella del progetto, in <progetto>/_temp/Primo taglio,
#      dove <progetto> e' la cartella sotto projects_root che contiene i file del media pool. Documenti solo
#      come ripiego (o se un lavoro iniziato con la 1.3 e' ancora li').
VERSION = "1.4"
import os, re, json, glob, math, wave, array, difflib, bisect, subprocess, time, shutil

CFG = {
    "bin": r"{{WHISPERX_BIN_DIR}}",          # cartella che contiene l'eseguibile whisperx
    "module": os.path.join(r"{{MODULES_DIR}}", "primo_taglio.py"),
    "workroot": os.path.join(os.path.expanduser("~"), "Documents", "Primo Taglio"),  # solo ripiego
    "projects_root": r"{{PROJECTS_ROOT}}",   # cartella che contiene le cartelle dei progetti video; vuoto = Documenti
    "temp_dir": "_temp",
    "fairlight_preset": "{{FAIRLIGHT_PRESET}}",   # vuoto = nessun preset
    "group": "{{COLOR_GROUP}}",
    "model": "large-v3",
    "language": "{{LANGUAGE}}",
    "compute_type": "{{COMPUTE_TYPE}}",
    "batch_size": "16",
    "maxpause": 13,      # pause interne tenute fino a 13 frame (valore di partenza: adattalo al tuo montaggio)
    "head": 1,           # frame di testa prima della voce
    "tail": 2,           # frame di coda dopo la voce
    "off_voice": -13.2,  # soglia voce = p75 livello clip + off_voice (dB)
    "off_sil": -15.2,    # soglia silenzio = p75 + off_sil (dB)
    "red_voice_s": 1.5,  # marker rosso: almeno 1,5 s di voce non trascritta in una pausa >10 s
}

WIN = os.name == "nt"

# ---------------- numeri in lettere (solo italiano) ----------------
# Il modello di allineamento conosce solo lettere: cifre e simboli vanno scritti come si pronunciano.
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

def _conv(s):
    return _num_it(s) if CFG["language"].lower().startswith("it") else s

# ---------------- utilita ----------------
def _ffmpeg():
    la = os.environ.get("LOCALAPPDATA", "")
    if la:
        for p in glob.glob(os.path.join(la, r"Microsoft\WinGet\Packages\Gyan.FFmpeg*\*\bin\ffmpeg.exe")) + \
                 [os.path.join(la, r"Microsoft\WinGet\Links\ffmpeg.exe")]:
            if os.path.exists(p):
                return p
    return shutil.which("ffmpeg")

def _whisperx_exe():
    return os.path.join(CFG["bin"], "whisperx.exe" if WIN else "whisperx")

def _popen(cmd, log, env):
    kw = {"creationflags": 0x8 | 0x200} if WIN else {"start_new_session": True}
    return subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, **kw)

def _proj_dir(project):
    """Cartella del progetto: la sottocartella di projects_root che contiene i file del media pool."""
    root = CFG.get("projects_root") or ""
    if not root or "{{" in root:
        return None
    rn = os.path.normcase(os.path.normpath(root))
    for _, c in _iter_clips(project.GetMediaPool().GetRootFolder()):
        fp = c.GetClipProperty("File Path") or ""
        if fp and os.path.normcase(os.path.normpath(fp)).startswith(rn + os.sep):
            return os.path.join(root, os.path.relpath(os.path.normpath(fp), os.path.normpath(root)).split(os.sep)[0])
    return None

def _wd(project):
    old = os.path.join(CFG["workroot"], re.sub(r'[<>:"/\\|?*]', "_", project.GetName()))
    pd = _proj_dir(project)
    if pd and not os.path.exists(os.path.join(old, "job.json")):
        d = os.path.join(pd, CFG["temp_dir"], "Primo taglio")
    else:
        d = old
    os.makedirs(d, exist_ok=True)
    return d

def _job(project):
    j = json.load(open(os.path.join(_wd(project), "job.json"), encoding="utf-8"))
    if "clips" not in j:
        j["clips"] = [{"name": j["clip"], "path": j["path"], "fps": j["fps"], "tcbase": j["tcbase"],
                       "base": j["base"], "frames": j["frames"], "offset": 0}]
    return j

def _locate(job, g):
    """Frame globale (audio concatenato) -> (indice clip, frame locale)."""
    cl = job["clips"]
    for k, ci in enumerate(cl):
        if g < ci["offset"] + ci["frames"]:
            return k, g - ci["offset"]
    return len(cl) - 1, g - cl[-1]["offset"]

def _iter_clips(folder, path="Master"):
    for c in folder.GetClipList() or []:
        yield path, c
    for s in folder.GetSubFolderList() or []:
        yield from _iter_clips(s, path + "/" + s.GetName())

def _find_clip(project, name):
    for _, c in _iter_clips(project.GetMediaPool().GetRootFolder()):
        if c.GetName() == name:
            return c
    raise RuntimeError("Clip non trovata nel media pool: " + name)

def _fps(prop):
    f = float(prop["FPS"]); n = round(f)
    return (n * 1000 / 1001 if abs(f - n) > 0.01 else float(n)), n

def _tc2f(tc, n):
    h, m, s, f = [int(x) for x in re.split("[:;]", tc)]
    return ((h * 60 + m) * 60 + s) * n + f

def _f2tc(fr, n):
    return "%02d:%02d:%02d:%02d" % (fr // (3600 * n), fr // (60 * n) % 60, fr // n % 60, fr % n)

def _norm(s):
    s = _conv(s)
    s = s.lower().replace("’", " ").replace("'", " ")
    s = re.sub(r"(\d)([a-z])", r"\1 \2", s)
    s = re.sub(r"[^\w\s]", " ", s)
    return s.split()

def _script_tokens(text):
    toks, ends = [], set()
    for raw in re.findall(r"\S+", text):
        t = _norm(raw)
        if not t:
            continue
        toks += t
        if re.search(r"[.?!\u2026:]+[\"\u201d\u00bb)]*$", raw):
            ends.add(len(toks) - 1)
    return toks, ends

# ---------------- step 1: candidati e preparazione ----------------
def candidates(project):
    """Clip Video+Audio ordinate per durata: per individuare il parlato."""
    out = []
    for path, c in _iter_clips(project.GetMediaPool().GetRootFolder()):
        p = c.GetClipProperty()
        if p.get("Type") != "Video + Audio":
            continue
        try:
            fps, _ = _fps(p); fr = int(p.get("Frames") or 0)
        except Exception:
            continue
        out.append({"name": c.GetName(), "folder": path, "min": round(fr / fps / 60, 1),
                    "res": p.get("Resolution"), "codec": p.get("Video Codec"), "usage": p.get("Usage")})
    return sorted(out, key=lambda x: -x["min"])[:10]

def _clip_info(c):
    p = c.GetClipProperty()
    if ";" in p["Start TC"]:
        raise RuntimeError("Timecode drop-frame non supportato: " + c.GetName())
    fps, n = _fps(p)
    return {"name": c.GetName(), "path": p["File Path"], "fps": fps, "tcbase": n,
            "base": _tc2f(p["Start TC"], n), "frames": int(p["Frames"]),
            "res": p.get("Resolution"), "codec": p.get("Video Codec")}

def _speech_pool(project):
    pool = []
    for path, c in _iter_clips(project.GetMediaPool().GetRootFolder()):
        if c.GetClipProperty().get("Type") != "Video + Audio":
            continue
        try:
            i = _clip_info(c)
        except Exception:
            continue
        i["folder"] = path
        pool.append(i)
    return pool

def _num(name):
    m = re.match(r"^(.*?)(\d+)(\.\w+)?$", name)
    return (m.group(1), int(m.group(2))) if m else (None, None)

def _next_of(ci, pool, used, max_gap):
    """Clip che prosegue ci: stessa cartella/formato, TC che riparte entro max_gap frame o numerazione +1."""
    end = ci["base"] + ci["frames"]; pre, nn = _num(ci["name"]); best = None
    for i2 in pool:
        if i2["name"] in used or i2["folder"] != ci["folder"]:
            continue
        if (i2["res"], i2["codec"], i2["tcbase"]) != (ci["res"], ci["codec"], ci["tcbase"]):
            continue
        gap = i2["base"] - end
        by_tc = 0 <= gap <= max_gap
        p2, n2 = _num(i2["name"])
        by_name = pre is not None and p2 == pre and n2 == nn + 1
        if by_tc or by_name:
            score = (0 if (by_tc and by_name) else 1, gap if by_tc else 10 ** 9)
            if best is None or score < best[0]:
                best = (score, i2, gap, by_tc, by_name)
    return best

def continuation(project, clip_name, max_gap_min=30):
    """Ricostruisce la registrazione di parlato che contiene clip_name, cercando anche le clip
    precedenti: stessa cartella e formato, timecode che riparte entro max_gap_min dalla fine
    della clip prima, oppure numerazione file consecutiva."""
    pool = _speech_pool(project); byname = {i["name"]: i for i in pool}
    if clip_name not in byname:
        raise RuntimeError("Clip non trovata: " + clip_name)
    max_gap = max_gap_min * 60 * byname[clip_name]["tcbase"]
    first = byname[clip_name]; seen = {first["name"]}
    while True:
        prev = None
        for cand in pool:
            if cand["name"] in seen:
                continue
            nx = _next_of(cand, pool, {cand["name"]}, max_gap)
            if nx and nx[1]["name"] == first["name"]:
                prev = cand; break
        if not prev:
            break
        seen.add(prev["name"]); first = prev
    chain = [first]; used = {first["name"]}; out = []
    while True:
        nx = _next_of(chain[-1], pool, used, max_gap)
        if not nx:
            break
        _, i2, gap, by_tc, by_name = nx
        chain.append(i2); used.add(i2["name"])
        out.append({"name": i2["name"], "pausa_s": round(gap / chain[-2]["fps"], 1) if by_tc else None,
                    "per_timecode": by_tc, "per_numerazione": by_name})
    return {"richiesta": clip_name, "prima": first["name"], "seguenti": out,
            "ordine": [c["name"] for c in chain]}

def prepare(project, clips, script_text):
    """clips: nome della clip di parlato oppure lista ordinata di nomi (registrazione spezzata)."""
    if isinstance(clips, str):
        clips = [clips]
    wd = _wd(project)
    infos = [_clip_info(_find_clip(project, nm)) for nm in clips]
    fps = infos[0]["fps"]
    if any(abs(i["fps"] - fps) > 1e-6 for i in infos):
        raise RuntimeError("Le clip hanno frame rate diversi")
    open(os.path.join(wd, "script.txt"), "w", encoding="utf-8").write(script_text)
    ff = _ffmpeg()
    if not ff:
        raise RuntimeError("ffmpeg non trovato")
    wav = os.path.join(wd, "audio.wav")
    out = wave.open(wav, "wb"); out.setnchannels(2); out.setsampwidth(2); out.setframerate(48000)
    env = []; offset = 0; spf = 48000 / fps * 2
    for k, ci in enumerate(infos):
        tmp = os.path.join(wd, "clip%d.wav" % k)
        subprocess.run([ff, "-y", "-v", "error", "-i", ci["path"], "-vn", "-ac", "2", "-ar", "48000",
                        "-c:a", "pcm_s16le", tmp], check=True, timeout=55)
        w = wave.open(tmp, "rb"); data = array.array("h", w.readframes(w.getnframes())); w.close()
        need = int(round(ci["frames"] * 48000 / fps)) * 2   # audio allineato esattamente ai frame video
        if len(data) < need:
            data.extend(array.array("h", bytes(2 * (need - len(data)))))
        else:
            del data[need:]
        out.writeframes(data.tobytes())
        for f in range(ci["frames"]):
            seg = data[int(f * spf):int((f + 1) * spf)]
            pk = max(max(seg), -min(seg)) if len(seg) else 0
            env.append(round(20 * math.log10(pk / 32768), 1) if pk > 0 else -96.0)
        ci["offset"] = offset; offset += ci["frames"]
        os.remove(tmp)
    out.close()
    s_ = sorted(env); p75 = s_[int(0.75 * len(s_))]
    job = {"version": VERSION, "clips": infos, "clip": infos[0]["name"], "fps": fps, "tcbase": infos[0]["tcbase"],
           "frames": offset, "p75": p75, "voice_db": p75 + CFG["off_voice"], "sil_db": p75 + CFG["off_sil"]}
    json.dump(env, open(os.path.join(wd, "env.json"), "w"))
    json.dump(job, open(os.path.join(wd, "job.json"), "w", encoding="utf-8"))
    return {"workdir": wd, "clip": [i["name"] for i in infos], "minutes": round(offset / fps / 60, 1),
            "p75_db": p75, "voice_db": job["voice_db"], "sil_db": job["sil_db"]}

# ---------------- step 2: WhisperX (trascrizione, numeri in lettere, allineamento) ----------------
_DRIVER = '''import sys
exec(open(sys.argv[1], encoding="utf-8").read(), globals())
_wx_pipeline(sys.argv[2], sys.argv[3])
print("ALIGN_DONE", flush=True)
'''

def _wx_pipeline(wav, out):
    """Gira nel Python del venv WhisperX (processo in background): trascrizione senza allineamento,
    conversione delle cifre in parole (italiano), allineamento con il modello della lingua."""
    raw = os.path.join(out, "raw"); os.makedirs(raw, exist_ok=True)
    r = subprocess.run([_whisperx_exe(), wav, "--model", CFG["model"], "--language", CFG["language"],
                        "--compute_type", CFG["compute_type"], "--batch_size", CFG["batch_size"],
                        "--no_align", "--output_format", "json", "--output_dir", raw])
    if r.returncode:
        raise RuntimeError("whisperx terminato con codice %d" % r.returncode)
    d = json.load(open(os.path.join(raw, os.path.splitext(os.path.basename(wav))[0] + ".json"), encoding="utf-8"))
    segs = [{"start": s["start"], "end": s["end"], "text": " " + _conv(s["text"])}
            for s in d["segments"] if s.get("text", "").strip()]
    print("Allineamento di %d segmenti" % len(segs), flush=True)
    import whisperx, torch
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, meta = whisperx.load_align_model(language_code=CFG["language"], device=device)
    audio = whisperx.load_audio(wav)
    res = whisperx.align(segs, model, meta, audio, device, return_char_alignments=False)
    tmp = os.path.join(out, "audio.json.tmp")
    json.dump({"segments": res["segments"], "language": CFG["language"]}, open(tmp, "w", encoding="utf-8"),
              ensure_ascii=False, default=float)
    os.replace(tmp, os.path.join(out, "audio.json"))

def start_whisperx(project):
    wd = _wd(project); out = os.path.join(wd, "whisperx"); os.makedirs(out, exist_ok=True)
    for f in (os.path.join(out, "audio.json"), os.path.join(out, "raw", "audio.json")):
        if os.path.exists(f):
            os.remove(f)
    drv = os.path.join(out, "run_pipeline.py")
    open(drv, "w", encoding="utf-8").write(_DRIVER)
    ff = _ffmpeg(); envv = dict(os.environ)
    envv["PATH"] = (os.path.dirname(ff) + os.pathsep if ff else "") + CFG["bin"] + os.pathsep + envv.get("PATH", "")
    envv["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    envv["PYTHONIOENCODING"] = "utf-8"
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")
    py = os.path.join(CFG["bin"], "python.exe" if WIN else "python")
    pr = _popen([py, drv, CFG["module"], os.path.join(wd, "audio.wav"), out], log, envv)
    return {"pid": pr.pid}

def whisperx_status(project, wait=50):
    out = os.path.join(_wd(project), "whisperx"); jf = os.path.join(out, "audio.json")
    t0 = time.time()
    while time.time() - t0 < wait:
        if os.path.exists(jf):
            try:
                d = json.load(open(jf, encoding="utf-8"))
                if any("start" in w for s in d.get("segments", []) for w in s.get("words", [])):
                    return {"done": True, "segments": len(d["segments"])}
            except Exception:
                pass
        log = open(os.path.join(out, "run.log"), encoding="utf-8", errors="replace").read()
        if "Traceback" in log:
            return {"done": False, "error": log[-1500:]}
        time.sleep(3)
    log = open(os.path.join(out, "run.log"), encoding="utf-8", errors="replace").read()
    lines = [l for l in log.splitlines() if l.strip() and "%|" not in l and "warn" not in l.lower()]
    return {"done": False, "log": "\n".join(lines[-4:])[-600:]}

def _words(project):
    job = _job(project); fps = job["fps"]
    d = json.load(open(os.path.join(_wd(project), "whisperx", "audio.json"), encoding="utf-8"))
    W = []
    for s in d["segments"]:
        for w in s.get("words", []):
            if "start" not in w or not w.get("word", "").strip():
                continue
            a = round(w["start"] * fps); b = max(a + 1, round(w["end"] * fps))
            W.append({"t": w["word"].strip(), "a": a, "b": b, "tok": _norm(w["word"])})
    return W, d

def apply_transcription(project):
    """Scrive la trascrizione WhisperX su ciascuna clip di parlato (backup della precedente)."""
    job = _job(project); wd = _wd(project); fps = job["fps"]
    _, d = _words(project)
    by = [[] for _ in job["clips"]]
    for s in d["segments"]:
        groups = {}
        for w in s.get("words", []):
            if "start" not in w or not w.get("word", "").strip():
                continue
            k, _ = _locate(job, round(w["start"] * fps))
            groups.setdefault(k, []).append(w)
        for k, g in groups.items():
            by[k].append(g)
    res = []
    for k, ci in enumerate(job["clips"]):
        c = _find_clip(project, ci["name"]); off = ci["offset"]; nfr = ci["frames"]
        bk = os.path.join(wd, "transcription_backup_%d.json" % k)
        if not os.path.exists(bk):
            try:
                json.dump(c.GetTranscription(), open(bk, "w", encoding="utf-8"), ensure_ascii=False)
            except Exception:
                pass
        def tc(fr):
            return _f2tc(ci["base"] + max(0, min(nfr - 1, fr)), ci["tcbase"])
        segs = []; prev = 0
        for ws in by[k]:
            a = max(prev, round(ws[0]["start"] * fps) - off)
            if a >= nfr:
                continue
            b = min(nfr, max(a + 1, round(ws[-1]["end"] * fps) - off))
            out = []; last = a
            for w in ws:
                wa = max(last, round(w["start"] * fps) - off)
                wb = min(max(wa + 1, round(w["end"] * fps) - off), b)
                if wa >= b:
                    out.append({"text": " " + w["word"].strip()}); continue
                out.append({"text": " " + w["word"].strip(), "start": tc(wa), "end": tc(wb)}); last = wb
            segs.append({"start": tc(a), "end": tc(b), "text": " ".join(w["word"].strip() for w in ws),
                         "words": out}); prev = b
        ok = c.SetTranscription({"language": CFG["language"], "segments": segs}) if segs else None
        res.append({"clip": ci["name"], "set": ok, "segments": len(segs)})
    return res

# ---------------- step 3: decisioni sulle take ----------------
def _decide(W, stoks, ends, traccia=False):
    """traccia=True: lo script e' solo una traccia (parlato non letto alla lettera), soglie di
    completezza piu' basse per tenere come alternative anche le letture improvvisate."""
    takes = []; cur = [0]
    for i in range(1, len(W)):
        # nuova take dopo una pausa >= 10 frame o dopo una parola interrotta ("...")
        if W[i]["a"] - W[i - 1]["b"] >= 10 or W[i - 1]["t"].endswith(("...", "\u2026")):
            takes.append(cur); cur = [i]
        else:
            cur.append(i)
    takes.append(cur)
    takeof = {i: ti for ti, tk in enumerate(takes) for i in tk}
    sidx = [None] * len(W); ratio = []
    for tk in takes:
        toks = []; o = []
        for i in tk:
            for x in W[i]["tok"]:
                toks.append(x); o.append(i)
        sm = difflib.SequenceMatcher(None, toks, stoks, autojunk=False)
        bl = [b for b in sm.get_matching_blocks() if b.size >= 3]
        for b in bl:
            for k in range(b.size):
                wi = o[b.a + k]
                if sidx[wi] is None:
                    sidx[wi] = b.b + k
        ratio.append(sum(b.size for b in bl) / max(1, len(toks)))

    def follow(i, s):
        ti = takeof[i]; last = s; nn = 0
        for tk in takes[ti:ti + 3]:
            for j in tk:
                if j <= i or sidx[j] is None:
                    continue
                if last <= sidx[j] <= last + 25:
                    last = sidx[j]; nn += 1
        return nn, last

    def complete(seg, s):
        m = [sidx[j] for j in seg if sidx[j] is not None]
        if not m:
            return False
        top = max(m); span = top - s + 1
        if span < 6:
            return False
        fluent = len(m) / max(1, len(seg))
        covered = len(set(x for x in m if s <= x <= top)) / span
        last_txt = W[seg[-1]]["t"]
        truncated = last_txt.endswith("...") or last_txt.endswith("\u2026")
        if traccia:
            near_end = any(0 <= e - top <= 3 for e in ends)
            return near_end and not truncated and fluent >= 0.5 and covered >= 0.6
        return (top in ends) and not truncated and fluent >= 0.8 and covered >= 0.9

    min_ratio = 0.25 if traccia else 0.35
    kept = []; locked = set(); segs = []; maxs = -1
    for ti, tk in enumerate(takes):
        if ratio[ti] < min_ratio:
            continue
        for i in tk:
            s = sidx[i]
            if s is not None and maxs >= 0:
                if s > maxs + 40:
                    if follow(i, s)[0] < 8:
                        sidx[i] = None; s = None
                elif s < maxs - 3:
                    _, far = follow(i, s)
                    if maxs - s < 400 and far >= maxs - 10:
                        k = len(kept)
                        while k > 0 and kept[k - 1] not in locked and \
                                (sidx[kept[k - 1]] is None or sidx[kept[k - 1]] >= s):
                            k -= 1
                        # le parole non riconosciute in coda alla stessa take della frase precedente
                        # (es. "brevissimo sul canale") restano a quella frase
                        while k < len(kept) and k > 0 and sidx[kept[k]] is None and \
                                takeof[kept[k]] == takeof[kept[k - 1]]:
                            k += 1
                        seg = kept[k:]
                        if seg and complete(seg, s):
                            locked.update(seg); segs.append((seg[0], seg[-1], s))
                        else:
                            kept = kept[:k]
                        mm = [sidx[x] for x in kept if sidx[x] is not None and x not in locked]
                        maxs = max(mm) if mm else s - 1
                    else:
                        sidx[i] = None; s = None
            kept.append(i)
            if s is not None:
                maxs = max(maxs, s)

    keptset = set(kept); order = sorted(keptset); garbage = []
    def latin(x):
        return all(ord(ch) < 0x250 or ch == "\u20ac" for ch in x)
    def tm(a, b):
        return a == b or b.startswith(a) or (len(a) > 3 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.75)
    for tk in takes:
        if any(i in keptset for i in tk):
            continue
        txt = " ".join(W[i]["t"] for i in tk)
        if not latin(txt):
            garbage.append(W[tk[0]]["a"]); continue
        toks = [x for i in tk for x in W[i]["tok"]]
        if not toks or len(toks) > 6:
            continue
        k = bisect.bisect_left(order, tk[0])
        prev = [sidx[j] for j in order[:k] if sidx[j] is not None]
        nxt = [sidx[j] for j in order[k:] if sidx[j] is not None]
        if not prev:
            continue
        if not nxt:
            if any(tm(x, y) for x in toks for y in stoks[prev[-1] + 1:]):
                keptset.update(tk)
            continue
        pp, nn = prev[-1], nxt[0]
        if nn <= pp or nn - pp > len(toks) + 8:
            continue
        if sum(1 for x in toks if any(tm(x, y) for y in stoks[pp + 1:nn])) / len(toks) >= 0.5:
            keptset.update(tk)
    # letture interrotte ("...") la cui parte di script viene riletta piu' avanti: via
    for tk in takes:
        run = [i for i in tk if i in keptset and i not in locked]
        if not run or not W[run[-1]]["t"].endswith(("...", "\u2026")):
            continue
        m = set(sidx[i] for i in run if sidx[i] is not None)
        if not m:
            if len(run) <= 6:
                keptset.difference_update(run)
            continue
        later = set(sidx[j] for j in keptset if j > run[-1] and sidx[j] is not None)
        if m <= later:
            keptset.difference_update(run)
    # take B = prima parola tenuta dopo la take A che riparte dallo stesso punto dello script
    order = sorted(keptset); pairs = []
    for fa, la, s in segs:
        b = next((j for j in order if j > la and j not in range(fa, la + 1) and sidx[j] is not None
                  and s <= sidx[j] <= s + 3), None)
        pairs.append((fa, la, b))
    # al massimo due take per la stessa frase: in una catena A->B->C si scarta A
    alts = []
    for a in pairs:
        if a[2] is None:
            continue
        if any(x[0] == a[2] for x in pairs if x[2] is not None):
            keptset.difference_update(range(a[0], a[1] + 1))
            continue
        alts.append(a)
    alts = [a for a in alts if a[0] in keptset and a[2] in keptset]
    covered = set(sidx[i] for i in keptset if sidx[i] is not None)
    return sorted(keptset), alts, garbage, round(len(covered) / len(stoks), 3)

# ---------------- step 4: timeline ----------------
def build_cut(project, timeline_name=None, traccia=False, res=None):
    """traccia: script usato solo come traccia. res: (larghezza, altezza) della timeline, es. (1080, 1920)
    per un reel; None = impostazioni di progetto."""
    job = _job(project); wd = _wd(project); nfr = job["frames"]; fps = job["fps"]
    env = json.load(open(os.path.join(wd, "env.json")))
    stoks, ends = _script_tokens(open(os.path.join(wd, "script.txt"), encoding="utf-8").read())
    W, _ = _words(project)
    ks, alts, garbage, cov = _decide(W, stoks, ends, traccia)
    SIL = job["sil_db"]; MP = CFG["maxpause"]
    def sil(f):
        return not (0 <= f < len(env)) or env[f] < SIL
    breaks = set(a[2] for a in alts) | set(a[0] for a in alts)
    runs = []
    for i in ks:
        if runs and i == runs[-1][-1] + 1 and i not in breaks:
            runs[-1].append(i)
        else:
            runs.append([i])
    R = []
    for run in runs:
        f, l = run[0], run[-1]
        lo = (W[f - 1]["b"] + W[f]["a"]) // 2 if f > 0 else 0
        hi = (W[l]["b"] + W[l + 1]["a"] + 1) // 2 if l + 1 < len(W) else nfr
        a = W[f]["a"]
        while a - 1 > lo and not sil(a - 1):
            a -= 1
        while a < W[f]["b"] and sil(a):
            a += 1
        # coda: prosegue anche oltre le pause brevi (<= maxpause) finche' c'e' voce prima di hi
        b = W[l]["b"]
        while b < hi:
            if not sil(b):
                b += 1; continue
            r = b
            while r < hi and sil(r):
                r += 1
            if r < hi and r - b <= MP:
                b = r
            else:
                break
        while b > a + 1 and sil(b - 1) and b > W[l]["a"]:
            b -= 1
        st = a; k = a
        while k < b:
            if sil(k):
                r = k
                while r < b and sil(r):
                    r += 1
                if r - k > MP:
                    R.append([max(lo, st - CFG["head"]), min(hi, k + CFG["tail"]), f]); st = r
                k = r
            else:
                k += 1
        R.append([max(lo, st - CFG["head"]), min(hi, b + CFG["tail"]), f])
    R = [r for r in R if r[1] - r[0] >= 6]
    R.sort()
    out = []
    for r in R:
        if out and r[0] <= out[-1][1] and r[2] not in breaks:
            out[-1][1] = max(out[-1][1], r[1])
        else:
            if out and r[0] < out[-1][1]:
                r[0] = out[-1][1]
            out.append(r)
    R = [r for r in out if r[1] - r[0] >= 6]
    bounds = [ci["offset"] for ci in job["clips"][1:]]
    R2 = []
    for a, b, f in R:
        pts = [a] + [x for x in bounds if a < x < b] + [b]
        R2 += [[x, y, f] for x, y in zip(pts, pts[1:]) if y - x >= 6]
    R = R2

    mp = project.GetMediaPool()
    mpi = [_find_clip(project, ci["name"]) for ci in job["clips"]]
    infos = []
    for a, b, _ in R:
        k, la = _locate(job, a)
        infos.append({"mediaPoolItem": mpi[k], "startFrame": la, "endFrame": la + (b - a)})
    names = [project.GetTimelineByIndex(i).GetName() for i in range(1, project.GetTimelineCount() + 1)]
    name = timeline_name or "Primo taglio A-Roll"; base_name = name; v = 2
    while name in names:
        name = "%s v%d" % (base_name, v); v += 1
    mp.SetCurrentFolder(mp.GetRootFolder())
    tl = mp.CreateEmptyTimeline(name)
    if not tl:
        raise RuntimeError("CreateEmptyTimeline fallita (Resolve occupato in un'altra analisi?)")
    project.SetCurrentTimeline(tl)
    res_ok = None
    if res:
        res_ok = all([tl.SetSetting("useCustomSettings", "1"),
                      tl.SetSetting("timelineResolutionWidth", str(res[0])),
                      tl.SetSetting("timelineResolutionHeight", str(res[1])),
                      tl.SetSetting("timelineInputResMismatchBehavior", "scaleToCrop")])
    preset = CFG["fairlight_preset"].strip()
    preset_ok = project.ApplyFairlightPresetToCurrentTimeline(preset) if preset else None
    mp.AppendToTimeline(infos)
    ts = tl.GetStartFrame(); items = tl.GetItemListInTrack("video", 1) or []
    pos = [(R[k][0], R[k][1], items[k].GetStart() - ts) for k in range(min(len(R), len(items)))]

    def tpos(src):
        for a, b, t0 in pos:
            if a <= src < b:
                return t0 + (src - a)
            if a >= src:
                return t0
        return pos[-1][2] if pos else 0

    def mark(src, color, name_, note):
        t = int(tpos(src))
        for k in range(20):
            if tl.AddMarker(t + k, color, name_, note, 1, ""):
                return True
        return False

    nred = 0; kset = set(ks); VO = job["voice_db"]
    for g in garbage:
        nred += mark(g, "Red", "Da rivedere", "Trascrizione illeggibile: possibile parlato da recuperare")
    # pausa >10 s a ridosso di materiale tenuto, ma con voce che WhisperX non ha trascritto
    for i in range(1, len(W)):
        pk, ck = (i - 1) in kset, i in kset
        if W[i]["a"] - W[i - 1]["b"] < 10 * fps or not (pk or ck):
            continue
        voiced = sum(1 for f in range(W[i - 1]["b"], W[i]["a"]) if 0 <= f < len(env) and env[f] >= VO)
        if voiced < CFG["red_voice_s"] * fps:
            continue
        src = W[i - 1]["b"] - 1 if pk else W[i]["a"]
        nred += mark(src, "Red", "Da rivedere",
                     "Pausa >10s con %.1f s di voce non trascritta: controllare se manca parlato" % (voiced / fps))
    nyel = 0
    for gi, (fa, la, fb) in enumerate(alts, 1):
        txt = " ".join(w["t"] for w in W[fa:la + 1])[:120]
        nyel += mark(W[fa]["a"], "Yellow", "Take A #%d" % gi, "Take alternativa A: " + txt)
        nyel += mark(W[fb]["a"], "Yellow", "Take B #%d" % gi, "Take alternativa B (la successiva)")
    json.dump({"ranges": R, "alts": alts}, open(os.path.join(wd, "cut.json"), "w"))
    return {"timeline": name, "preset": preset_ok, "risoluzione": res_ok, "traccia": traccia,
            "clips": len(items), "sorgenti": len(job["clips"]),
            "durata_min": round((tl.GetEndFrame() - ts) / fps / 60, 2),
            "copertura_script": cov, "take_doppie": len(alts), "marker_rossi": nred, "marker_gialli": nyel}

# ---------------- step 5: gruppo e audio ----------------
def finish(project, timeline_name):
    tl = None
    for i in range(1, project.GetTimelineCount() + 1):
        t = project.GetTimelineByIndex(i)
        if t.GetName() == timeline_name:
            tl = t
    if tl is None:
        raise RuntimeError("Timeline non trovata: " + timeline_name)
    project.SetCurrentTimeline(tl)
    names = set(ci["name"] for ci in _job(project)["clips"])
    grp = next((g for g in project.GetColorGroupsList() or [] if g.GetName() == CFG["group"]), None) \
        or project.AddColorGroup(CFG["group"])
    vids = [it for it in tl.GetItemListInTrack("video", 1) or [] if it.GetName() in names]
    assigned = sum(1 for it in vids if it.AssignToColorGroup(grp))
    auds = [it for it in tl.GetItemListInTrack("audio", 1) or [] if it.GetName() in names]
    probe = auds[len(auds) // 2] if auds else None
    before = probe.AnalyzeAudioLevels("YouTube") if probe else None
    norm = tl.NormalizeAudioLevel(auds, {"normalizationMode": "YouTube",
                                         "setLevelMode": resolve.NORMALIZE_AUDIO_SET_LEVEL_RELATIVE})
    after = probe.AnalyzeAudioLevels("YouTube") if probe else None
    return {"gruppo": CFG["group"], "assegnate": assigned, "su": len(vids), "normalizzazione": norm,
            "clip_campione_prima": before, "clip_campione_dopo": after}
