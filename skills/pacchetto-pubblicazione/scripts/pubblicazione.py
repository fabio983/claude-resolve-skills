# pubblicazione.py - SRT pulito per YouTube da JSON WhisperX + correzioni
# uso:
#   python pubblicazione.py testo  <json>                      -> segmenti compatti [mm:ss.s] testo
#   python pubblicazione.py parole <json> <da_sec> <a_sec>     -> parole con tempi in un intervallo
#   python pubblicazione.py srt    <json> <correzioni.json> <out.srt>
# da importare: split_lines(testo) per impaginare una traduzione su massimo 2 righe da 42 caratteri
import json, sys, re, math

MAX_LINE = 42      # caratteri per riga
MAX_LINES = 2
MAX_DUR = 7.0      # secondi per sottotitolo
MIN_DUR = 1.0
GAP_BREAK = 1.5    # pausa che chiude il sottotitolo
SOFT_BREAK = 50    # dopo una virgola chiudi se il testo supera questi caratteri

def load_words(j):
    words = []
    for s in j["segments"]:
        for w in s.get("words", []):
            words.append({"t": w["word"].strip(), "s": w.get("start"), "e": w.get("end"), "seg0": False})
        if words and s.get("words"):
            words[-len(s["words"])]["seg0"] = True
    # interpola parole senza timing
    for i, w in enumerate(words):
        if w["s"] is None:
            prev = words[i-1]["e"] if i else 0
            nxt = next((x["s"] for x in words[i+1:] if x["s"] is not None), prev + 0.3)
            w["s"], w["e"] = prev, min(nxt, prev + 0.3)
    return words

def apply_fixes(words, fixes):
    log = []
    for f in fixes:
        old, new, at = f["old"], f["new"], f["at"]
        idx = next((i for i, w in enumerate(words) if abs(w["s"] - at) < 0.05 and
                    [x["t"] for x in words[i:i+len(old)]] == old), None)
        if idx is None:
            log.append("NON TROVATA: %s @ %.2f" % (" ".join(old), at)); continue
        span = words[idx:idx+len(old)]
        s0, e0 = span[0]["s"], span[-1]["e"]
        step = (e0 - s0) / max(len(new), 1)
        repl = [{"t": t, "s": s0 + k*step, "e": s0 + (k+1)*step, "seg0": span[0]["seg0"] and k == 0} for k, t in enumerate(new)]
        words[idx:idx+len(old)] = repl
    return log

def fix_case(words, keep):
    # minuscola a inizio segmento quando la frase precedente non e' finita
    for i, w in enumerate(words):
        if i and w["seg0"] and not re.search(r"[.?!]$", words[i-1]["t"]):
            t = w["t"]
            bare = t.strip(",.;:?!")
            if t and t[0].isupper() and not (len(bare) > 1 and bare.isupper()) and bare not in keep:
                w["t"] = t[0].lower() + t[1:]

NB = " "
def glue(words, pairs):
    # unisce sequenze da non spezzare (es. "Black Friday") in un solo token
    seqs = [p.split(" ") for p in pairs]
    out, i = [], 0
    while i < len(words):
        for sq in seqs:
            got = [w["t"].rstrip(",.;:?!") for w in words[i:i+len(sq)]]
            if len(sq) > 1 and got == sq and all(w["t"] == g for w, g in zip(words[i:i+len(sq)-1], sq[:-1])):
                span = words[i:i+len(sq)]
                out.append({"t": NB.join(w["t"] for w in span), "s": span[0]["s"], "e": span[-1]["e"], "seg0": span[0]["seg0"]})
                i += len(sq); break
        else:
            out.append(words[i]); i += 1
    return out

def tlen(ws): return len(" ".join(w["t"] for w in ws))

def split_lines(text):
    if len(text) <= MAX_LINE: return [text]
    ws = text.split(" "); best = None
    for k in range(1, len(ws)):
        a, b = " ".join(ws[:k]), " ".join(ws[k:])
        over = max(0, len(a) - MAX_LINE) + max(0, len(b) - MAX_LINE)
        score = over * 10 + abs(len(a) - len(b)) + (0 if a.endswith((",", ".", "?", "!", ":")) else 6)
        if best is None or score < best[0]: best = (score, a, b)
    return [best[1], best[2]]

def fits(c):
    ls = split_lines(" ".join(w["t"] for w in c))
    return all(len(l) <= MAX_LINE for l in ls) and c[-1]["e"] - c[0]["s"] <= MAX_DUR + 0.5

def chunk(ws):
    total, dur = tlen(ws), ws[-1]["e"] - ws[0]["s"]
    n = max(math.ceil(total / (MAX_LINE * MAX_LINES - 4)), math.ceil(dur / MAX_DUR), 1)
    while n < len(ws):
        parts = chunk_n(ws, n)
        if all(fits(c) for c in parts): return parts
        n += 1
    return [[w] for w in ws]

def chunk_n(ws, n):
    # divide una frase in n blocchi bilanciati, preferendo le virgole
    total = tlen(ws)
    if n == 1: return [ws]
    cuts, pos, acc = [], [], 0
    for i, w in enumerate(ws[:-1]):
        acc += len(w["t"]) + 1; pos.append((i + 1, acc, w["t"].endswith((",", ":", ";"))))
    for k in range(1, n):
        target = total * k / n
        cand = [c for c in pos if (not cuts or c[0] > cuts[-1])]
        best = min(cand, key=lambda c: abs(c[1] - target) - (14 if c[2] else 0))
        cuts.append(best[0])
    out, prev = [], 0
    for c in cuts + [len(ws)]:
        out.append(ws[prev:c]); prev = c
    return [o for o in out if o]

def build(words):
    sentences, cur = [], []
    for i, w in enumerate(words):
        if cur and w["s"] - cur[-1]["e"] > GAP_BREAK:
            sentences.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!]$", w["t"]): sentences.append(cur); cur = []
    if cur: sentences.append(cur)
    cues = [c for s in sentences for c in chunk(s)]
    out = []
    for n, c in enumerate(cues):
        s, e = c[0]["s"], c[-1]["e"]
        nxt = cues[n+1][0]["s"] if n + 1 < len(cues) else e + 2
        e = min(max(e + 0.15, s + MIN_DUR), nxt - 0.04)
        lines = [l.replace(NB, " ") for l in split_lines(" ".join(x["t"] for x in c))]
        out.append((s, e, lines))
    return out

def ts(x):
    ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)

def mmss(x):
    x = int(x); return "%02d:%02d" % divmod(x, 60) if x < 3600 else "%d:%02d:%02d" % (x // 3600, x % 3600 // 60, x % 60)

if __name__ == "__main__":
    cmd = sys.argv[1]
    j = json.load(open(sys.argv[2], encoding="utf-8"))
    if cmd == "testo":
        for s in j["segments"]:
            print("[%s.%d] %s" % (mmss(s["start"]), int(s["start"] * 10) % 10, s["text"].strip()))
        print("DURATA %s" % mmss(j["segments"][-1]["end"]))
    elif cmd == "parole":
        a, b = float(sys.argv[3]), float(sys.argv[4])
        ws = [w for w in load_words(j) if a <= w["s"] <= b]
        print(" ".join("%s@%.2f" % (w["t"], w["s"]) for w in ws))
    elif cmd == "srt":
        fx = json.load(open(sys.argv[3], encoding="utf-8"))
        words = load_words(j)
        log = apply_fixes(words, fx.get("fixes", []))
        fix_case(words, set(fx.get("keep_case", [])))
        words = glue(words, fx.get("no_break", []))
        cues = build(words)
        with open(sys.argv[4], "w", encoding="utf-8") as f:
            for n, (s, e, lines) in enumerate(cues, 1):
                f.write("%d\n%s --> %s\n%s\n\n" % (n, ts(s), ts(e), "\n".join(lines)))
        print(json.dumps({"cues": len(cues), "non_trovate": log, "max_line": max(len(l) for _, _, ls in cues for l in ls)}, ensure_ascii=False))
