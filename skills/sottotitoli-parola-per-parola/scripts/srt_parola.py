"""Modalita file: trasforma un SRT esportato da Resolve in sottotitoli parola per parola.
Uso: python3 -I srt_parola.py input.srt output.srt config.json
config.json: {"fix": {indice_cue: "testo corretto"}, "wordmerge": [[a, b, risultato]], "chunkmerge": [[blocco1, blocco2]]}
"""
import re, sys, json

src, dst, cfg = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3], encoding="utf-8"))
fix = {int(k): v for k, v in cfg.get("fix", {}).items()}
wmerge = [tuple(x) for x in cfg.get("wordmerge", [])]
cmerge = {tuple(x) for x in cfg.get("chunkmerge", [])}

def t2ms(t):
    h, m, r = t.split(":"); s, ms = r.split(",")
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(ms)

def ms2t(x):
    return f"{x//3600000:02}:{x%3600000//60000:02}:{x%60000//1000:02},{x%1000:03}"

words = []
for b in re.split(r"\n\s*\n", open(src, encoding="utf-8").read().strip()):
    L = b.strip().split("\n"); idx = int(L[0])
    a, z = [t2ms(x.strip()) for x in L[1].split("-->")]
    text = fix.get(idx, re.sub(r"</?b>", "", " ".join(L[2:])).strip())
    ws = text.split()
    if not ws:
        continue
    W = [len(w) + 1 for w in ws]; tot = sum(W); t = a
    for w, wt in zip(ws, W):
        d = round((z - a) * wt / tot); words.append([w, t, t + d]); t += d
    words[-1][2] = z

i = 0
while i + 1 < len(words):
    for a, b, r in wmerge:
        if words[i][0] == a and words[i + 1][0] == b:
            words[i] = [r, words[i][1], words[i + 1][2]]; words.pop(i + 1); break
    else:
        i += 1

attach = {"il","lo","la","i","gli","le","l'","un","una","un'","di","a","ad","da","in","con","su","per",
          "tra","fra","del","dello","della","dei","degli","delle","al","allo","alla","ai","agli","alle",
          "dal","dallo","dalla","dai","dagli","dalle","nel","nello","nella","nei","negli","nelle",
          "sul","sullo","sulla","sui","sugli","sulle","col","coi",
          "si","ne","vi","ve","non","mi","ci","li","è","sono","ha","sia"}
chunks = []; buf = []
for w in words:
    buf.append(w)
    if not (w[0].lower() in attach and not re.search(r"[.,?!]$", w[0])):
        chunks.append(buf); buf = []
if buf:
    chunks.append(buf)

i = 0
while i + 1 < len(chunks):
    a = " ".join(x[0] for x in chunks[i]); b = " ".join(x[0] for x in chunks[i + 1])
    if (a, b) in cmerge:
        chunks[i] += chunks.pop(i + 1)
    else:
        i += 1

out = []
for i, c in enumerate(chunks):
    s, e = c[0][1], c[-1][2]
    if i + 1 < len(chunks):
        n = chunks[i + 1][0][1]
        if 0 < n - e < 300:
            e = n
    out.append(f"{i+1}\n{ms2t(s)} --> {ms2t(e)}\n<b>{' '.join(x[0] for x in c)}</b>\n")
open(dst, "w", encoding="utf-8").write("\n".join(out))
print(len(out)); print(" | ".join(o.split("\n")[2][3:-4] for o in out))
