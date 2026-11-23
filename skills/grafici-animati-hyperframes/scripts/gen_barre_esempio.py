"""Esempio di riferimento: grafico a barre animato con dati (HyperFrames + GSAP), sfondo bianco.
Uso: python gen_barre_esempio.py <cartella_output>
Genera index.html: titolo, sottotitolo, barra in due fasi con contatori, totale e valore finale.
Tutti i testi, i dati, i colori e i tempi sono qui in cima: e' il punto di partenza per qualsiasi grafico con numeri.
"""
import sys, os

FPS = "25"                       # uguale al frame rate della timeline: 25, 50, "24000/1001", "30000/1001"...
FONT_FILE = "fonts/{{FONT_TITLE_FILE}}"   # es. bebas-neue-latin-400-normal.woff2
INK, GREY = "#141414", "#8c8c8c"
COL_A, COL_B, ACCENT = "{{COLOR_PRIMARY}}", "{{COLOR_ACCENT}}", "{{COLOR_PRIMARY}}"   # es. #1f6feb, #f28c28

DATA = dict(id="esempio", dur=14, title="TEMPO DI LAVORAZIONE", sub="ESEMPIO: VIDEO DA 15 MINUTI",
            label_a="RENDER", a=8, label_b="TRASCRIZIONE E SOTTOTITOLI", b=3,
            unit="MIN", total="CIRCA 11 MIN", final_label="RISPARMIATI OGNI VIDEO", final=10.0, final_unit="MIN")
SCALE = 12        # valore che corrisponde a BAR_W (scala comune se fai piu' grafici da confrontare)
BAR_W = 1000      # px

TPL = r"""<!doctype html>
<html lang="it" data-resolution="landscape">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1920, height=1080" />
<script src="gsap.min.js"></script>
<style>
@font-face { font-family:"Main"; src:url("__FONT__") format("woff2"); }
* { margin:0; padding:0; box-sizing:border-box; }
html, body { width:1920px; height:1080px; overflow:hidden; background:#fff; }
#root { position:relative; width:1920px; height:1080px; font-family:"Main"; color:__INK__; background:#fff; }
.abs { position:absolute; }
#title { left:110px; top:110px; font-size:118px; line-height:1; letter-spacing:.01em; }
#bar0 { left:110px; top:234px; width:0; height:8px; background:__INK__; }
#sub { left:110px; top:258px; font-size:36px; letter-spacing:.04em; color:__GREY__; }
.lab { top:400px; line-height:1; }
.lab .n { font-size:30px; letter-spacing:.05em; color:__GREY__; display:block; }
.lab .v { font-size:60px; display:block; margin-top:2px; }
#laba { left:110px; } #laba .v { color:__COLA__; }
#labb .v { color:__COLB__; }
.seg { top:504px; height:74px; width:0; }
#sega { left:110px; background:__COLA__; border-radius:10px 0 0 10px; }
#segb { background:__COLB__; border-radius:0 10px 10px 0; }
#brk { left:110px; top:598px; height:22px; width:0; border:4px solid __INK__; border-top:none; }
#tot { left:110px; top:640px; font-size:64px; line-height:1; }
#tot span { color:__GREY__; font-size:36px; letter-spacing:.05em; margin-right:14px; }
#fin { left:110px; top:780px; }
#fin .n { font-size:36px; letter-spacing:.05em; color:__GREY__; display:block; line-height:1; }
#fin .v { font-size:120px; line-height:.9; color:__ACC__; display:block; }
</style>
</head>
<body>
<div id="root" data-composition-id="__ID__" data-start="0" data-duration="__DUR__" data-width="1920" data-height="1080" data-fps="__FPS__">
  <div class="clip abs" id="title" data-start="0" data-duration="__DUR__">__TITLE__</div>
  <div class="clip abs" id="bar0" data-start="0" data-duration="__DUR__"></div>
  <div class="clip abs" id="sub" data-start="0" data-duration="__DUR__">__SUB__</div>
  <div class="clip abs lab" id="laba" data-start="0" data-duration="__DUR__"><span class="n">__LA__</span><span class="v"><b id="ca">0</b> __UNIT__</span></div>
  <div class="clip abs lab" id="labb" data-start="0" data-duration="__DUR__" style="left:__BX__px"><span class="n">__LB__</span><span class="v"><b id="cb">0</b> __UNIT__</span></div>
  <div class="clip abs seg" id="sega" data-start="0" data-duration="__DUR__"></div>
  <div class="clip abs seg" id="segb" data-start="0" data-duration="__DUR__" style="left:__BX__px"></div>
  <div class="clip abs" id="brk" data-start="0" data-duration="__DUR__"></div>
  <div class="clip abs" id="tot" data-start="0" data-duration="__DUR__"><span>TOTALE</span>__TOT__</div>
  <div class="clip abs" id="fin" data-start="0" data-duration="__DUR__"><span class="n">__FL__</span><span class="v"><b id="cf">0</b> __FU__</span></div>
</div>
<script>
window.__timelines = window.__timelines || {};
const tl = gsap.timeline({ paused: true });
const E = "power3.out";
const fmtI = v => Math.round(v).toString();
const fmtD = v => v.toFixed(1).replace(".", ",");
gsap.set(["#title","#sub","#laba","#labb","#tot","#fin","#brk"], { opacity:0 });
gsap.set(["#sega","#segb","#brk","#bar0"], { width:0 });
tl.fromTo("#title", { opacity:0, y:30, scale:0.98 }, { opacity:1, y:0, scale:1, duration:0.7, ease:E }, 0.2);
tl.to("#bar0", { width:150, duration:0.6, ease:E }, 0.6);
tl.fromTo("#sub", { opacity:0, y:16 }, { opacity:1, y:0, duration:0.6, ease:E }, 0.8);
tl.fromTo("#laba", { opacity:0, y:14 }, { opacity:1, y:0, duration:0.4, ease:E }, 2.2);
tl.to("#sega", { width:__AW__, duration:2.0, ease:"power2.inOut" }, 2.3);
const oa = { v:0 }; tl.to(oa, { v:__A__, duration:2.0, ease:"power2.out", onUpdate:() => { document.getElementById("ca").textContent = fmtI(oa.v); } }, 2.3);
tl.fromTo("#labb", { opacity:0, y:14 }, { opacity:1, y:0, duration:0.4, ease:E }, 5.0);
tl.to("#segb", { width:__BW__, duration:1.4, ease:"power2.inOut" }, 5.1);
const ob = { v:0 }; tl.to(ob, { v:__B__, duration:1.4, ease:"power2.out", onUpdate:() => { document.getElementById("cb").textContent = fmtI(ob.v); } }, 5.1);
tl.to("#brk", { opacity:1, duration:0.15, ease:"power1.out" }, 7.2);
tl.to("#brk", { width:__TW__, duration:0.8, ease:E }, 7.2);
tl.fromTo("#tot", { opacity:0, y:16 }, { opacity:1, y:0, duration:0.6, ease:E }, 7.6);
tl.fromTo("#fin", { opacity:0, y:24 }, { opacity:1, y:0, duration:0.6, ease:E }, 8.9);
const of = { v:0 }; tl.to(of, { v:__F__, duration:1.8, ease:"power2.out", onUpdate:() => { document.getElementById("cf").textContent = fmtD(of.v); } }, 9.1);
tl.set({}, {}, __DUR__);
window.__timelines["__ID__"] = tl;
tl.seek(0);
</script>
</body>
</html>
"""


def build(outdir):
    d = DATA
    aw = round(BAR_W * d["a"] / SCALE); bw = round(BAR_W * d["b"] / SCALE)
    rep = {"__ID__": d["id"], "__DUR__": str(d["dur"]), "__FPS__": FPS, "__FONT__": FONT_FILE,
           "__INK__": INK, "__GREY__": GREY, "__COLA__": COL_A, "__COLB__": COL_B, "__ACC__": ACCENT,
           "__TITLE__": d["title"], "__SUB__": d["sub"], "__LA__": d["label_a"], "__LB__": d["label_b"],
           "__UNIT__": d["unit"], "__BX__": str(110 + aw), "__AW__": str(aw), "__BW__": str(bw),
           "__TW__": str(aw + bw), "__A__": str(d["a"]), "__B__": str(d["b"]), "__TOT__": d["total"],
           "__FL__": d["final_label"], "__F__": str(d["final"]), "__FU__": d["final_unit"]}
    s = TPL
    for k, v in rep.items():
        s = s.replace(k, v)
    open(os.path.join(outdir, "index.html"), "w", encoding="utf-8").write(s)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else ".")
