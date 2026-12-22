# reel_titoli.py - sottotitoli a frasi (1-2 righe) con la parola corrente evidenziata, come titoli Text+
# modificabili dall'Inspector della pagina Edit (campo "Testo"), senza aprire Fusion.
# Uso: eseguire prima reel_subs.py (audio, trascrizione, correzioni), poi questo file, nello stesso script.
# I valori {{...}} vengono sostituiti dalla skill quando copia il modulo sul computer.
# Ogni titolo ha due campi: "Testo" e "Tempi parole (frame)" (attacchi dall'inizio del titolo). Le posizioni
# delle parole sono calcolate da espressioni: correggere una parola non sposta i tempi.
VERSION_TITOLI = "1.0"
import os, re, json, time

STILE = {
    "font": "{{SUB_FONT}}",
    "style": "{{SUB_FONT_STYLE}}",
    "size": float("{{SUB_SIZE}}"),             # campo Size del Text+
    "y": float("{{SUB_Y}}"),                   # bordo alto del testo: 0 = fondo del fotogramma, 1 = cima
    "evidenziato": "{{SUB_HIGHLIGHT_COLOR}}",  # colore della parola corrente, #RRGGBB
    "ombra": 0.55,
}
TRACCIA = "Sottotitoli"   # nome della traccia video dei titoli
RIGA_MAX = 20             # oltre questi caratteri la riga viene segnalata, non bloccata

def _rgb(h):
    h = h.lstrip("#")
    return tuple(round(int(h[i:i + 2], 16) / 255, 4) for i in (0, 2, 4))

# ---------------- titolo Text+ ----------------
def _espr(cosa):
    lua = (":local t=Bianco.StyledText.Value; local q=Bianco.Tempi.Value; local k,m=0,0; "
           "for n in string.gmatch(q,'%d+') do m=m+1; if time>=tonumber(n) then k=k+1 end end; "
           "local function u(s) local c=0; for i=1,#s do local b=string.byte(s,i); if b<128 or b>191 then c=c+1 end end; return c end; "
           "local A,B={},{}; for a,b in string.gmatch(t,'()%S+()') do A[#A+1]=u(string.sub(t,1,a-1)); B[#B+1]=u(string.sub(t,1,b-1)) end; "
           "local N=math.max(1,u(t)); if k>#A then k=#A end; ")
    lua += {"bianco": "if k<2 then return 0 end; return (B[k-1]+0.3)/N",
            "ini": "if k<1 then return 0 end; return math.max(0,(A[k]-0.3)/N)",
            "fin": "if k<1 then return 0 end; if k>=m then return 1 end; return math.min(1,(B[k]+0.3)/N)"}[cosa]
    return lua

def comp_titolo(testo, attacchi, y=None, durata=125, formato=(1080, 1920, 25)):
    """Comp Fusion di un titolo: gruppo con due Text+ (Bianco = parole gia' dette, Giallo = parola corrente).
    MediaOut va collegato al Merge interno e non al gruppo, altrimenti il titolo resta nero."""
    st = STILE; L, H, FPS = formato; r, g_, b_ = _rgb(st["evidenziato"])
    q = lambda s: s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    y = st["y"] if y is None else y
    com = ("GlobalOut = Input { Value = %d }, Width = Input { Value = %d }, Height = Input { Value = %d }, UseFrameFormatSettings = Input { Value = 1 }, "
           "VerticalTopCenterBottom = Input { Value = -1 }, VerticalJustificationNew = Input { Value = 3 }, HorizontalJustificationNew = Input { Value = 3 }, "
           "Enabled3 = Input { Value = 1 }, SoftnessX3 = Input { Value = 6 }, SoftnessY3 = Input { Value = 6 }, Offset3 = Input { Value = { 0, -0.02 } }, ") % (durata - 1, L, H)
    val = {"StyledText": '"%s"' % q(testo), "Font": '"%s"' % st["font"], "Style": '"%s"' % st["style"], "Size": "%g" % st["size"],
           "Center": "{ 0.5, %g }" % y, "Opacity3": "%g" % st["ombra"]}
    b = com + "Red1 = Input { Value = 1 }, Green1 = Input { Value = 1 }, Blue1 = Input { Value = 1 }, " + \
        ", ".join("%s = Input { Value = %s }" % kv for kv in val.items()) + \
        ', Tempi = Input { Value = "%s" }, End = Input { Value = 1, Expression = "%s" }' % (" ".join(map(str, attacchi)), _espr("bianco"))
    g = com + "Red1 = Input { Value = %g }, Green1 = Input { Value = %g }, Blue1 = Input { Value = %g }, " % (r, g_, b_) + \
        ", ".join('%s = Input { Value = %s, Expression = "Bianco.%s" }' % (k, v, k) for k, v in val.items()) + \
        ', Start = Input { Value = 0, Expression = "%s" }, End = Input { Value = 1, Expression = "%s" }' % (_espr("ini"), _espr("fin"))
    ii = lambda n, op, src, extra="": '%s = InstanceInput { SourceOp = "%s", Source = "%s", Page = "Controls"%s }' % (n, op, src, extra)
    pub = ",\n".join([
        ii("Testo", "Bianco", "StyledText", ', Name = "Testo"'), ii("TempiParole", "Bianco", "Tempi", ', Name = "Tempi parole (frame)"'),
        ii("Font", "Bianco", "Font", ", ControlGroup = 1"), ii("Style", "Bianco", "Style", ", ControlGroup = 1"),
        ii("Size", "Bianco", "Size", ', Default = %g' % st["size"]), ii("Center", "Bianco", "Center", ', Name = "Posizione"'),
        ii("BR", "Bianco", "Red1", ', Name = "Colore testo", ControlGroup = 2, Default = 1'), ii("BG", "Bianco", "Green1", ", ControlGroup = 2, Default = 1"),
        ii("BB", "Bianco", "Blue1", ", ControlGroup = 2, Default = 1"),
        ii("GR", "Giallo", "Red1", ', Name = "Colore evidenziato", ControlGroup = 3, Default = %g' % r), ii("GG", "Giallo", "Green1", ", ControlGroup = 3, Default = %g" % g_),
        ii("GB", "Giallo", "Blue1", ", ControlGroup = 3, Default = %g" % b_),
        ii("Ombra", "Bianco", "Opacity3", ', Name = "Opacita ombra", Default = %g' % st["ombra"])])
    return """Composition {
CurrentTime = 0, RenderRange = { 0, %d }, GlobalRange = { 0, %d }, HiQ = true,
Tools = ordered() {
Template = GroupOperator {
Inputs = ordered() { %s },
Outputs = { MainOutput1 = InstanceOutput { SourceOp = "Unione", Source = "Output" } },
ViewInfo = GroupInfo { Pos = { 0, 0 } },
Tools = ordered() {
Bianco = TextPlus { CtrlWZoom = false, Inputs = { %s }, ViewInfo = OperatorInfo { Pos = { 0, 0 } },
UserControls = ordered() { Tempi = { LINKS_Name = "Tempi parole (frame)", LINKID_DataType = "Text", INPID_InputControl = "TextEditControl", TEC_Lines = 1, INP_External = false, ICS_ControlPage = "Controls" } } },
Giallo = TextPlus { CtrlWZoom = false, Inputs = { %s }, ViewInfo = OperatorInfo { Pos = { 0, 66 } } },
Unione = Merge { Inputs = { Background = Input { SourceOp = "Bianco", Source = "Output" }, Foreground = Input { SourceOp = "Giallo", Source = "Output" }, PerformDepthMerge = Input { Value = 0 } }, ViewInfo = OperatorInfo { Pos = { 165, 0 } } }
} },
MediaOut1 = Saver { Inputs = { Index = Input { Value = "0" }, Input = Input { SourceOp = "Unione", Source = "Output" } }, ViewInfo = OperatorInfo { Pos = { 330, 0 } } }
},
Prefs = { Comp = { FrameFormat = { Rate = %g, Width = %d, Height = %d }, Unsorted = { GlobalEnd = %d } } }
}""" % (durata - 1, durata - 1, pub, b, g, FPS, L, H, durata - 1)

# ---------------- parole e frasi ----------------
def parole_corrette(project, tl_name, cfg=None):
    """Parole [testo, inizio_ms, fine_ms] dopo le correzioni (stesso cfg di build_srt: fix, drop, wordmerge)."""
    W = _apply(_raw_words(project, tl_name), cfg or {})
    for i in range(1, len(W)):   # maiuscola a inizio frase
        if re.search(r"[.?!]$", W[i - 1][0]) and W[i][0][:1].islower():
            W[i][0] = W[i][0][0].upper() + W[i][0][1:]
    return W

def prepara_frasi(project, tl_name, frasi, W, coda_ms=400, buco_ms=600):
    """frasi: una stringa per titolo, '|' = a capo; prefisso "@0.585 " = altezza diversa per quel titolo
    (split screen, grafiche). Le parole devono coincidere in ordine con W. Una frase resta fino alla
    successiva se la pausa e' sotto buco_ms, altrimenti sparisce coda_ms dopo l'ultima parola."""
    tl = _tl(project, tl_name); fps = _fps(tl); fine = tl.GetEndFrame() - tl.GetStartFrame()
    fr = lambda ms: int(round(ms * fps / 1000))
    F, i = [], 0
    for f in frasi:
        y = None
        if f.startswith("@"):
            y, f = f[1:].split(" ", 1); y = float(y)
        righe = [x.split() for x in f.split("|")]; ps = []
        for w in sum(righe, []):
            if i >= len(W) or W[i][0] != w:
                raise ValueError("Non combacia: %r / %r in %r" % (w, W[i][0] if i < len(W) else None, f))
            ps.append(W[i]); i += 1
        F.append({"testo": "\n".join(" ".join(x) for x in righe), "y": y, "in": fr(ps[0][1]), "parole": ps})
    if i != len(W):
        raise ValueError("Parole avanzate: %r" % W[i:])
    for k, f in enumerate(F):
        ps = f.pop("parole"); e = ps[-1][2]
        nxt = F[k + 1]["in"] if k + 1 < len(F) else fine
        f["out"] = nxt if nxt - fr(e) <= fr(buco_ms) else min(nxt, fr(e + coda_ms))
        f["attacchi"], last = [], -1
        for w in ps:
            last = max(fr(w[1]) - f["in"], last + 1); f["attacchi"].append(last)
        if last >= f["out"] - f["in"]:
            raise ValueError("Frase troppo corta: %r" % f["testo"])
        if f["out"] - f["in"] > 5 * fps:
            raise ValueError("Frase oltre 5 s, va divisa: %r" % f["testo"])
    json.dump(F, open(os.path.join(_wd(project, tl_name), "frasi.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return {"n": len(F), "righe_lunghe": [x for f in F for x in f["testo"].split("\n") if len(x) > RIGA_MAX],
            "piu_di_2_righe": [f["testo"] for f in F if f["testo"].count("\n") > 1]}

# ---------------- timeline ----------------
def _traccia(tl, crea=False):
    for k in range(1, tl.GetTrackCount("video") + 1):
        if tl.GetTrackName("video", k) == TRACCIA:
            return k
    if not crea:
        raise RuntimeError("Traccia '%s' non trovata" % TRACCIA)
    n = tl.GetTrackCount("video")   # prima traccia vuota sopra tutte quelle usate, altrimenti una nuova
    k = 1 + max([j for j in range(1, n + 1) if tl.GetItemListInTrack("video", j)] or [0])
    if k > n and not tl.AddTrack("video"):
        raise RuntimeError("AddTrack fallito")
    tl.SetTrackName("video", k, TRACCIA)
    return k

def _tc(frame, fps):
    n = round(fps)
    return "%02d:%02d:%02d:%02d" % (frame // (n * 3600), frame // (n * 60) % 60, frame // n % 60, frame % n)

def inserisci_titoli(project, tl_name, da=0, limite_s=40):
    """Mette in timeline le frasi di prepara_frasi, sulla traccia video "Sottotitoli" (se manca, la prima
    vuota sopra le altre o una nuova).
    Ripetere con da=<prossimo> finche' done. InsertFusionTitle inserisce sempre su V1 con ripple: si inserisce
    quindi a fine timeline, si accorcia e si sposta. Se qualcosa non torna il titolo viene tolto e ci si ferma."""
    t0 = time.time(); tl = _tl(project, tl_name); project.SetCurrentTimeline(tl)
    if resolve.GetCurrentPage() != "edit":
        resolve.OpenPage("edit")
    wd = _wd(project, tl_name); fps = _fps(tl); ts, fine = tl.GetStartFrame(), tl.GetEndFrame()
    F = json.load(open(os.path.join(wd, "frasi.json"), encoding="utf-8"))
    formato = (int(tl.GetSetting("timelineResolutionWidth")), int(tl.GetSetting("timelineResolutionHeight")), fps)
    tr = _traccia(tl, crea=True); cart = os.path.join(wd, "titoli"); os.makedirs(cart, exist_ok=True)
    for o in tl.GetItemListInTrack("video", tr) or []:
        if any(o.GetStart() < ts + f["out"] and o.GetEnd() > ts + f["in"] for f in F[da:]):
            raise RuntimeError("Traccia V%d gia' occupata da %r" % (tr, o.GetName()))
    for k in range(da, len(F)):
        if time.time() - t0 > limite_s:
            return {"done": False, "prossimo": k, "totale": len(F)}
        f = F[k]; dur = f["out"] - f["in"]
        if not tl.SetCurrentTimecode(_tc(fine, fps)):
            raise RuntimeError("SetCurrentTimecode fallito: titolo %d" % k)
        it = tl.InsertFusionTitleIntoTimeline("Text+")
        if not it:
            raise RuntimeError("Inserimento fallito: titolo %d" % k)
        if it.GetStart() != fine:
            tl.DeleteClips([it], True)
            raise RuntimeError("Titolo %d non inserito a fine timeline: tolto" % k)
        p = os.path.join(cart, "titolo_%05d.comp" % f["in"])
        with open(p, "w", encoding="utf-8") as h:
            h.write(comp_titolo(f["testo"], f["attacchi"], f["y"], max(dur, round(5 * fps)), formato))
        ok = it.SetEnd(fine + dur) and it.SetPosition({"startFrame": ts + f["in"], "trackIndex": tr}) and it.ImportFusionComp(p)
        if not ok or (it.GetStart(), it.GetEnd(), tl.GetEndFrame()) != (ts + f["in"], ts + f["out"], fine):
            tl.DeleteClips([it], False)
            raise RuntimeError("Posizionamento fallito: titolo %d tolto" % k)
        it.SetName(f["testo"].replace("\n", " "))
    n = len(tl.GetItemListInTrack("video", tr) or [])
    return {"done": True, "traccia": tr, "titoli": n, "attesi": len(F), "fine_timeline_invariata": tl.GetEndFrame() == fine}

def _bianco(it):
    c = it.GetFusionCompByIndex(1) if it.GetFusionCompCount() else None
    return c.FindTool("Bianco") if c else None

def leggi_titoli(project, tl_name):
    """Titoli presenti in timeline con le eventuali correzioni a mano: [n, testo, inizio, fine] (n da 1)."""
    tl = _tl(project, tl_name); ts = tl.GetStartFrame(); out = []
    for n, it in enumerate(tl.GetItemListInTrack("video", _traccia(tl)) or [], 1):
        b = _bianco(it)
        if b:
            out.append([n, b.GetInput("StyledText"), it.GetStart() - ts, it.GetEnd() - ts])
    return out

def correggi_titoli(project, tl_name, cambi):
    """cambi: {n: "nuovo testo"} con i numeri di leggi_titoli e "\\n" per l'a capo. I tempi restano quelli.
    In parole_diverse finiscono i titoli in cui il numero di parole non coincide piu' con i tempi."""
    tl = _tl(project, tl_name); its = tl.GetItemListInTrack("video", _traccia(tl)) or []; r = {"corretti": 0, "parole_diverse": []}
    for n, testo in cambi.items():
        it = its[int(n) - 1]; b = _bianco(it)
        if not b:
            raise RuntimeError("Il titolo %s non e' stato creato da questo modulo" % n)
        b.SetInput("StyledText", testo); it.SetName(testo.replace("\n", " "))
        if b.GetInput("StyledText") != testo:
            raise RuntimeError("Correzione non applicata: titolo %s" % n)
        r["corretti"] += 1
        if len(testo.split()) != len(b.GetInput("Tempi").split()):
            r["parole_diverse"].append(n)
    return r
