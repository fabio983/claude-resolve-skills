# reel_subs.py - sottotitoli parola per parola per reel/short con WhisperX (via MCP run_script_unsafe)
# Uso: exec(open(PATH, encoding="utf-8").read(), globals()) poi chiamare le funzioni con `project`.
# I valori {{...}} vengono sostituiti dalla skill quando copia il modulo sul computer.
# 1.3: trascrizione tramite wx_align.py (cifre allineate in lettere e poi ripristinate, segmenti estesi
#      fino al successivo): niente piu' parole schiacciate vicino a prezzi e numeri.
# 1.4: WAV cercato anche nelle sottocartelle (Resolve puo' creare una sottocartella di render),
#      wx_align 1.1 (riparazione dei tratti allineati male), opzione chunk_size, riparazioni in whisperx_status.
# 1.5: file temporanei (WAV, JSON WhisperX, backup sottotitoli) nella cartella del progetto, in
#      <cartella del primo clip video>/_temp/<timeline>; Documenti solo come ripiego se la timeline
#      non ha clip video con un percorso.
VERSION = "1.5"
import os, re, json, glob, time, shutil, subprocess

CFG = {
    "bin": r"{{WHISPERX_BIN_DIR}}",          # cartella che contiene l'eseguibile whisperx
    "wx_align": os.path.join(r"{{MODULES_DIR}}", "wx_align.py"),
    "workroot": os.path.join(os.path.expanduser("~"), "Documents", "Sottotitoli Reel"),  # solo ripiego
    "temp_dir": "_temp",
    "model": "large-v3",
    "language": "{{LANGUAGE}}",
    "compute_type": "{{COMPUTE_TYPE}}",
    "batch_size": "16",
    "audio_preset": "{{AUDIO_RENDER_PRESET}}",     # preset di render solo audio creato in Resolve
    "voice_keyword": "{{VOICE_TRACK_KEYWORD}}",    # parola nel nome delle tracce audio del parlato
    "gap_close_ms": 300,
    "chunk_size": None,   # None = 30 s di WhisperX (testo migliore); 15 solo come seconda passata se la riparazione fallisce
}

WIN = os.name == "nt"

ATTACH = {"il", "lo", "la", "i", "gli", "le", "l'", "un", "uno", "una", "un'",
          "di", "a", "ad", "da", "in", "con", "su", "per", "tra", "fra",
          "del", "dello", "della", "dei", "degli", "delle",
          "al", "allo", "alla", "ai", "agli", "alle",
          "dal", "dallo", "dalla", "dai", "dagli", "dalle",
          "nel", "nello", "nella", "nei", "negli", "nelle",
          "sul", "sullo", "sulla", "sui", "sugli", "sulle", "col", "coi",
          "si", "ne", "vi", "ve", "non", "mi", "ci", "li", "è", "sono", "ha", "sia"}
# "uno" numerale resta da solo: viene staccato in build_srt se seguito da congiunzione o punteggiatura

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

def _safe(s):
    return re.sub(r'[<>:"/\\|?*]', "_", s)

def _clip_dir(tl):
    """Cartella del primo clip video della timeline (cartella del progetto), oppure None."""
    for k in range(1, tl.GetTrackCount("video") + 1):
        its = tl.GetItemListInTrack("video", k) or []
        mpi = its[0].GetMediaPoolItem() if its else None
        fp = mpi.GetClipProperty("File Path") if mpi else ""
        if fp:
            return os.path.dirname(fp)
    return None

def _wd(project, tl_name):
    cd = _clip_dir(_tl(project, tl_name))
    if cd:
        d = os.path.join(cd, CFG["temp_dir"], _safe(tl_name))
    else:
        d = os.path.join(CFG["workroot"], _safe(project.GetName()), _safe(tl_name))
    os.makedirs(d, exist_ok=True)
    return d

def _tl(project, name):
    for i in range(1, project.GetTimelineCount() + 1):
        t = project.GetTimelineByIndex(i)
        if t.GetName() == name:
            return t
    raise RuntimeError("Timeline non trovata: " + name)

def _fps(tl):
    f = float(tl.GetSetting("timelineFrameRate")); n = round(f)
    return n * 1000 / 1001 if abs(f - n) > 0.01 else float(n)

def _ms2t(x):
    x = max(0, int(x))
    return "%02d:%02d:%02d,%03d" % (x // 3600000, x % 3600000 // 60000, x % 60000 // 1000, x % 1000)

# ---------------- step 1: audio della sola voce ----------------
def start_render(project, tl_name, keep_tracks=None):
    """Renderizza in WAV l'audio della timeline tenendo attive solo le tracce voce
    (default: tracce il cui nome contiene CFG['voice_keyword'], altrimenti la 1). Lo stato delle tracce
    viene salvato e ripristinato da render_status."""
    tl = _tl(project, tl_name); project.SetCurrentTimeline(tl); wd = _wd(project, tl_name)
    n = tl.GetTrackCount("audio")
    states = {k: bool(tl.GetIsTrackEnabled("audio", k)) for k in range(1, n + 1)}
    if not keep_tracks:
        kw = CFG["voice_keyword"].lower()
        keep_tracks = [k for k in range(1, n + 1) if kw and kw in (tl.GetTrackName("audio", k) or "").lower()] or [1]
    json.dump({"states": states, "keep": keep_tracks}, open(os.path.join(wd, "track_states.json"), "w"))
    for k in range(1, n + 1):
        tl.SetTrackEnable("audio", k, states[k] and k in keep_tracks)
    for f in glob.glob(os.path.join(wd, "**", "voce*.wav"), recursive=True):
        os.remove(f)
    resolve.OpenPage("deliver")
    if not project.LoadRenderPreset(CFG["audio_preset"]):
        resolve.OpenPage("edit"); _restore_tracks(project, tl_name)
        raise RuntimeError("Preset di render '%s' non trovato" % CFG["audio_preset"])
    project.SetRenderSettings({"SelectAllFrames": True, "TargetDir": wd, "CustomName": "voce",
                               "ExportVideo": False, "ExportAudio": True,
                               "AudioBitDepth": 16, "AudioSampleRate": 48000})
    jid = project.AddRenderJob()
    if not jid:
        resolve.OpenPage("edit"); _restore_tracks(project, tl_name)
        raise RuntimeError("AddRenderJob fallito")
    project.StartRendering([jid], False)
    json.dump({"job": jid}, open(os.path.join(wd, "render.json"), "w"))
    return {"job": jid, "tracce_voce": keep_tracks, "durata_s": round((tl.GetEndFrame() - tl.GetStartFrame()) / _fps(tl), 1)}

def _restore_tracks(project, tl_name):
    """Riporta le tracce audio allo stato salvato e lo verifica rileggendolo (va fatto dalla pagina Edit)."""
    tl = _tl(project, tl_name); wd = _wd(project, tl_name)
    p = os.path.join(wd, "track_states.json")
    if not os.path.exists(p):
        return False
    if resolve.GetCurrentPage() != "edit":
        resolve.OpenPage("edit")
    st = {int(k): bool(v) for k, v in json.load(open(p))["states"].items()}
    for _ in range(3):
        for k, v in st.items():
            tl.SetTrackEnable("audio", k, v)
        if all(bool(tl.GetIsTrackEnabled("audio", k)) == v for k, v in st.items()):
            return True
        time.sleep(1)
    return False

def render_status(project, tl_name, wait=50):
    wd = _wd(project, tl_name); jid = json.load(open(os.path.join(wd, "render.json")))["job"]
    t0 = time.time(); s = {}
    while time.time() - t0 < wait:
        s = project.GetRenderJobStatus(jid) or {}
        if s.get("JobStatus") in ("Complete", "Failed", "Cancelled"):
            break
        time.sleep(1)
    if s.get("JobStatus") in ("Complete", "Failed", "Cancelled"):
        project.DeleteRenderJob(jid)
        resolve.OpenPage("edit")
        restored = _restore_tracks(project, tl_name)
        wavs = glob.glob(os.path.join(wd, "**", "voce*.wav"), recursive=True)
        if s.get("JobStatus") == "Complete" and wavs:
            if wavs[0] != os.path.join(wd, "voce.wav"):
                shutil.move(wavs[0], os.path.join(wd, "voce.wav"))
            return {"done": True, "tracce_ripristinate": restored}
        return {"done": False, "error": s, "tracce_ripristinate": restored}
    return {"done": False, "status": s}

# ---------------- step 2: WhisperX ----------------
def start_whisperx(project, tl_name, hotwords=None, prompt=None, chunk_size=None):
    """hotwords: elenco di nomi del tema (prodotti, brand, persone) da suggerire al modello.
    Trascrizione e allineamento passano da wx_align.py (cifre allineate correttamente)."""
    wd = _wd(project, tl_name); out = os.path.join(wd, "whisperx"); os.makedirs(out, exist_ok=True)
    jf = os.path.join(out, "voce.json")
    if os.path.exists(jf):
        os.remove(jf)
    if not os.path.exists(CFG["wx_align"]):
        raise RuntimeError("Manca " + CFG["wx_align"])
    ff = _ffmpeg(); envv = dict(os.environ)
    envv["PATH"] = (os.path.dirname(ff) + os.pathsep if ff else "") + CFG["bin"] + os.pathsep + envv.get("PATH", "")
    envv["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    envv["PYTHONIOENCODING"] = "utf-8"
    py = os.path.join(CFG["bin"], "python.exe" if WIN else "python")
    cmd = [py, CFG["wx_align"], "run", os.path.join(wd, "voce.wav"), jf, "--model", CFG["model"],
           "--language", CFG["language"], "--compute_type", CFG["compute_type"], "--batch_size", CFG["batch_size"]]
    if hotwords:
        cmd += ["--hotwords", ", ".join(hotwords)]
    if prompt:
        cmd += ["--initial_prompt", prompt]
    cs = chunk_size or CFG.get("chunk_size")
    if cs:
        cmd += ["--chunk_size", str(cs)]
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")
    pr = _popen(cmd, log, envv)
    return {"pid": pr.pid}

def whisperx_status(project, tl_name, wait=50):
    out = os.path.join(_wd(project, tl_name), "whisperx"); jf = os.path.join(out, "voce.json")
    t0 = time.time()
    while time.time() - t0 < wait:
        if os.path.exists(jf):
            try:
                d = json.load(open(jf, encoding="utf-8"))
                if any("start" in w for s in d.get("segments", []) for w in s.get("words", [])):
                    wa = d.get("wx_align", {})
                    return {"done": True, "cifre_ripristinate": wa.get("cifre_ripristinate"),
                            "riparazioni": wa.get("riparazioni")}
            except Exception:
                pass
        log = open(os.path.join(out, "run.log"), encoding="utf-8", errors="replace").read()
        if "Traceback" in log:
            return {"done": False, "error": log[-1500:]}
        time.sleep(2)
    return {"done": False}

def _raw_words(project, tl_name):
    d = json.load(open(os.path.join(_wd(project, tl_name), "whisperx", "voce.json"), encoding="utf-8"))
    W = []
    for s in d["segments"]:
        for w in s.get("words", []):
            t = w.get("word", "").strip()
            if not t:
                continue
            if "start" in w:
                W.append([t, round(w["start"] * 1000), round(w["end"] * 1000)])
            else:   # parole senza allineamento (numeri, simboli): agganciate alla precedente
                W.append([t, None, None])
    for i, w in enumerate(W):   # interpola i timing mancanti
        if w[1] is None:
            a = W[i - 1][2] if i > 0 and W[i - 1][2] is not None else 0
            nxt = next((x[1] for x in W[i + 1:] if x[1] is not None), a + 300)
            w[1], w[2] = a, max(a + 80, nxt)
    return W

def words(project, tl_name):
    """Parole numerate (1-based) per la revisione: 'n:parola' separate da spazio."""
    W = _raw_words(project, tl_name)
    return {"n": len(W), "testo": " ".join("%d:%s" % (i + 1, w[0]) for i, w in enumerate(W))}

# ---------------- step 3: blocchi e SRT ----------------
def _apply(W, cfg):
    fix = {int(k): v for k, v in (cfg.get("fix") or {}).items()}
    drop = set(int(x) for x in (cfg.get("drop") or []))
    out = []
    for i, (t, a, b) in enumerate(W, 1):
        if i in drop:
            continue
        t = fix.get(i, t)
        parts = t.split()
        if not parts:
            continue
        if len(parts) == 1:
            out.append([t, a, b]); continue
        tot = sum(len(p) + 1 for p in parts); x = a     # una parola diventata due o piu': timing in proporzione
        for p in parts:
            d = round((b - a) * (len(p) + 1) / tot); out.append([p, x, x + d]); x += d
        out[-1][2] = b
    i = 0
    wm = [tuple(x) for x in cfg.get("wordmerge") or []]
    while i + 1 < len(out):
        for a, b, r in wm:
            if out[i][0] == a and out[i + 1][0] == b:
                out[i] = [r, out[i][1], out[i + 1][2]]; out.pop(i + 1); break
        else:
            i += 1
    return out

def build_srt(project, tl_name, tema, cfg=None, dest_dir=None):
    """cfg: {'fix': {n: 'testo'}, 'drop': [n], 'wordmerge': [[a,b,risultato]], 'chunkmerge': [[blocco1, blocco2]]}.
    Gli indici n sono quelli restituiti da words(). Scrive <Tema>_parola.srt nella cartella del primo
    clip video della timeline (o dest_dir) e restituisce i blocchi per il controllo."""
    cfg = cfg or {}
    tl = _tl(project, tl_name); wd = _wd(project, tl_name)
    W = _apply(_raw_words(project, tl_name), cfg)
    for i in range(1, len(W)):   # maiuscola a inizio frase
        if re.search(r"[.?!]$", W[i - 1][0]) and W[i][0][:1].islower():
            W[i][0] = W[i][0][0].upper() + W[i][0][1:]
    def attaches(i):
        t = W[i][0].lower()
        if t not in ATTACH or re.search(r"[.,?!]$", W[i][0]) or i + 1 >= len(W):
            return False
        nxt = W[i + 1][0].lower()
        if t == "uno" and (nxt in ("e", "o", "ma", "che", "se") or re.match(r"^[.,?!]", nxt)):
            return False   # "uno" numerale: "uno" | "o" | "più"
        return True
    chunks = []; buf = []
    for i, w in enumerate(W):
        buf.append(w)
        if not attaches(i):
            chunks.append(buf); buf = []
    if buf:
        chunks.append(buf)
    cm = {tuple(x) for x in cfg.get("chunkmerge") or []}
    i = 0
    while i + 1 < len(chunks):
        a = " ".join(x[0] for x in chunks[i]); b = " ".join(x[0] for x in chunks[i + 1])
        if (a, b) in cm:
            chunks[i] += chunks.pop(i + 1)
        else:
            i += 1
    cues = []
    for i, c in enumerate(chunks):
        s, e = c[0][1], c[-1][2]
        if i + 1 < len(chunks):
            n = chunks[i + 1][0][1]
            if 0 < n - e < CFG["gap_close_ms"]:
                e = n
            e = min(e, n) if n > s else e
        cues.append([" ".join(x[0] for x in c), s, max(e, s + 40)])
    if dest_dir is None:
        dest_dir = _clip_dir(tl) or wd
    path = os.path.join(dest_dir, "%s_parola.srt" % _safe(tema))
    srt = "\n".join("%d\n%s --> %s\n<b>%s</b>\n" % (i + 1, _ms2t(s), _ms2t(e), t) for i, (t, s, e) in enumerate(cues))
    open(path, "w", encoding="utf-8").write(srt)
    json.dump(cues, open(os.path.join(wd, "cues.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return {"srt": path, "n": len(cues), "blocchi": " | ".join(c[0] for c in cues)}

# ---------------- step 4: sostituzione in timeline ----------------
def replace_subtitles(project, tl_name, srt_path):
    """Toglie i sottotitoli della traccia 1 (backup in JSON), importa l'SRT e lo accoda alla traccia vuota.
    AppendToTimeline ignora trackIndex/recordFrame per i sottotitoli: con la traccia vuota parte da inizio timeline."""
    tl = _tl(project, tl_name); project.SetCurrentTimeline(tl); wd = _wd(project, tl_name)
    fps = _fps(tl); ts = tl.GetStartFrame(); end_before = tl.GetEndFrame()
    old = tl.GetItemListInTrack("subtitle", 1) or []
    json.dump([[o.GetName(), o.GetStart(), o.GetEnd()] for o in old],
              open(os.path.join(wd, "subs_backup.json"), "w", encoding="utf-8"), ensure_ascii=False)
    mp = project.GetMediaPool(); mp.SetCurrentFolder(mp.GetRootFolder())
    clips = mp.ImportMedia([srt_path]) or []
    if not clips:
        raise RuntimeError("ImportMedia dell'SRT fallito")
    if old:
        tl.DeleteClips(old, False)
    if tl.GetTrackCount("subtitle") < 1:
        tl.AddTrack("subtitle")
    mp.AppendToTimeline([clips[0]])
    new = tl.GetItemListInTrack("subtitle", 1) or []
    cues = json.load(open(os.path.join(wd, "cues.json"), encoding="utf-8"))
    exp_first = round(cues[0][1] * fps / 1000) + ts if cues else None
    ok = len(new) == len(cues) and tl.GetEndFrame() == end_before and \
        (not new or abs(new[0].GetStart() - exp_first) <= 1)
    return {"ok": ok, "items": len(new), "attesi": len(cues), "fine_timeline_invariata": tl.GetEndFrame() == end_before,
            "primi": [(x.GetName(), x.GetStart(), x.GetEnd()) for x in new[:4]],
            "ultimi": [(x.GetName(), x.GetStart(), x.GetEnd()) for x in new[-2:]]}

def restore_subtitles(project, tl_name, tema="ripristino"):
    """Ripristina i sottotitoli salvati da replace_subtitles (se la verifica fallisce)."""
    tl = _tl(project, tl_name); wd = _wd(project, tl_name); fps = _fps(tl); ts = tl.GetStartFrame()
    old = json.load(open(os.path.join(wd, "subs_backup.json"), encoding="utf-8"))
    srt = "\n".join("%d\n%s --> %s\n<b>%s</b>\n" % (i + 1, _ms2t((a - ts) * 1000 / fps), _ms2t((b - ts) * 1000 / fps), t)
                    for i, (t, a, b) in enumerate(old))
    p = os.path.join(wd, "%s_backup.srt" % _safe(tema)); open(p, "w", encoding="utf-8").write(srt)
    cur = tl.GetItemListInTrack("subtitle", 1) or []
    if cur:
        tl.DeleteClips(cur, False)
    mp = project.GetMediaPool(); clips = mp.ImportMedia([p]) or []
    mp.AppendToTimeline([clips[0]]) if clips else None
    return {"items": len(tl.GetItemListInTrack("subtitle", 1) or []), "attesi": len(old)}
