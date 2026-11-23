"""Sottotitoli animati per reel (HyperFrames) da una lista di parole [testo, start_ms, end_ms].

Uso: python gen_reel_caps.py parole.json parole_chiave.json out.html --dur 61.5 [--fps 25] [--bg frame.jpg]
- parole.json: [["Ciao", 0, 320], ["a", 320, 400], ...]  (timing reale per parola, es. da WhisperX)
- parole_chiave.json: ["server", "95 euro"]  (evidenziate in giallo con un pop)
- --bg serve solo per i controlli visivi: nel render finale lascialo vuoto (sfondo trasparente).
Stile di partenza: font titolo bianco, font secondario corsivo per le parole funzionali, contorno nero.
"""
import argparse, json, re, html

ATTACH = {"il","lo","la","i","gli","le","l'","un","una","un'","di","a","ad","da","in","con","su","per",
          "tra","fra","del","dello","della","dei","degli","delle","al","allo","alla","ai","agli","alle",
          "dal","dallo","dalla","dai","dagli","dalle","nel","nello","nella","nei","negli","nelle",
          "sul","sullo","sulla","sui","sugli","sulle","col","coi",
          "si","ne","vi","ve","non","mi","ci","li","è","sono","ha","sia"}
THIN = ATTACH | {"e","o","ma","che","se","come","perché","anche","solo","ora","cui","questo","questi",
                 "quelli","sempre","più","me","io","so","va","può","ho","hanno","essere","potrebbe"}

# Stile (valori di partenza, da adattare)
FONT_MAIN = "fonts/{{FONT_TITLE_FILE}}"       # es. bebas-neue-latin-400-normal.woff2
FONT_THIN = "fonts/{{FONT_TEXT_ITALIC_FILE}}" # es. montserrat-latin-300-italic.woff2
KEY_COLOR = "#FFD60A"


def build(words, keys, out, fps="25", dur=None, bg=None, cfg=None):
    cfg = cfg or {}
    y = cfg.get("y", 1390)
    W = [list(w) for w in words]
    cap = True
    for w in W:
        if cap and w[0][:1].islower():
            w[0] = w[0][:1].upper() + w[0][1:]
        cap = bool(re.search(r"[.?!]$", w[0]))
    norm = lambda s: re.sub(r"[.,?!]", "", s).lower()
    iskey = [False] * len(W); keyid = [None] * len(W)
    for kn, k in enumerate(keys):
        ks = k.lower().split()
        for i in range(len(W) - len(ks) + 1):
            if [norm(W[i + j][0]) for j in range(len(ks))] == ks:
                for j in range(len(ks)):
                    iskey[i + j] = True; keyid[i + j] = (kn, i)
    groups, g, chars = [], [], 0
    for i, w in enumerate(W):
        if g:
            prev = W[i - 1]
            gap = w[1] - prev[2]
            cost = len(w[0]) * (0.55 if norm(w[0]) in THIN and not iskey[i] else 1)
            hard = re.search(r"[.?!]$", prev[0]) or gap > 450
            soft = prev[0].endswith(",") or chars + cost > cfg.get("maxchars", 17) or len(g) >= 4
            glue = (norm(prev[0]) in THIN and not iskey[i-1] and not re.search(r"[.,?!]$", prev[0])) or \
                   (iskey[i-1] and iskey[i] and keyid[i-1] == keyid[i])
            if hard or (soft and not glue) or chars + cost > cfg.get("maxchars", 17) + 7:
                groups.append(g); g, chars = [], 0
        g.append(i)
        chars += len(w[0]) * (0.55 if norm(w[0]) in THIN and not iskey[i] else 1)
    if g:
        groups.append(g)
    total = dur if dur else W[-1][2] / 1000 + 0.6
    blocks, js = [], []
    for gi, g in enumerate(groups):
        s = max(0, W[g[0]][1] / 1000 - 0.05)
        e = W[g[-1]][2] / 1000 + 0.45
        if gi + 1 < len(groups):
            e = min(e, W[groups[gi + 1][0]][1] / 1000 - 0.05)
        e = max(e, W[g[-1]][2] / 1000)
        spans = []
        for i in g:
            t = W[i][0]
            cls = "k" if iskey[i] else ("t" if norm(t) in THIN else "c")
            txt = (t.lower() if cls == "t" else t.upper()).rstrip(",")
            spans.append(f'<span id="w{i}" class="w {cls}">{html.escape(txt)}</span>')
            if cls == "k":
                js.append(f'tl.fromTo("#w{i}",{{opacity:0,scale:1.45}},{{opacity:1,scale:1,duration:0.22,ease:"back.out(2.2)"}},{W[i][1]/1000:.3f});')
            else:
                js.append(f'tl.fromTo("#w{i}",{{opacity:0,y:26}},{{opacity:1,y:0,duration:0.14,ease:"power2.out"}},{W[i][1]/1000:.3f});')
        js.append(f'tl.to("#g{gi}",{{opacity:0,duration:0.08,ease:"power1.in"}},{max(s, e-0.08):.3f});')
        blocks.append(f'<div id="g{gi}" class="clip grp" data-start="{s:.3f}" data-duration="{e-s:.3f}" data-track-index="1">{"".join(spans)}</div>')
    bgcss = f"background:#000 url('{bg}') center/cover no-repeat;" if bg else "background:transparent;"
    doc = f"""<!doctype html>
<html lang="it" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="gsap.min.js"></script>
<style>
@font-face {{ font-family:"Main"; src:url("{FONT_MAIN}") format("woff2"); }}
@font-face {{ font-family:"Thin"; src:url("{FONT_THIN}") format("woff2"); font-style:italic; font-weight:300; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; overflow:hidden; {bgcss} }}
#root {{ position:relative; width:1080px; height:1920px; }}
.grp {{ position:absolute; left:70px; right:70px; top:{y}px; transform:translateY(-50%);
       display:flex; flex-wrap:wrap; justify-content:center; align-items:baseline;
       column-gap:22px; row-gap:0; text-align:center; }}
.w {{ display:inline-block; opacity:0; paint-order:stroke fill; -webkit-text-stroke:10px rgba(0,0,0,.9);
      text-shadow:0 6px 22px rgba(0,0,0,.45); will-change:transform,opacity; }}
.c {{ font-family:"Main"; font-size:{cfg.get('c',132)}px; line-height:.95; color:#fff; letter-spacing:.01em; }}
.k {{ font-family:"Main"; font-size:{cfg.get('k',160)}px; line-height:.95; color:{KEY_COLOR}; letter-spacing:.01em; }}
.t {{ font-family:"Thin"; font-style:italic; font-weight:300; font-size:{cfg.get("t",72)}px; line-height:1.1;
      color:#fff; -webkit-text-stroke:7px rgba(0,0,0,.9); }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="1080" data-height="1920" data-fps="{fps}">
{chr(10).join(blocks)}
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
tl.set({{}}, {{}}, {total:.3f});
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
"""
    open(out, "w", encoding="utf-8").write(doc)
    return [" ".join(W[i][0] for i in g) for g in groups]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("words"); ap.add_argument("keys"); ap.add_argument("out")
    ap.add_argument("--fps", default="25", help='25, 50, "24000/1001", "30000/1001"...')
    ap.add_argument("--dur", type=float, default=None, help="durata totale in secondi (default: fine ultima parola + 0,6 s)")
    ap.add_argument("--bg", default=None)
    a = ap.parse_args()
    gs = build(json.load(open(a.words, encoding="utf-8")), json.load(open(a.keys, encoding="utf-8")),
               a.out, fps=a.fps, dur=a.dur, bg=a.bg)
    print(len(gs)); print(" || ".join(gs))
