"""Krok 3: z transcript.json a edit.json (rozhodnutí Clauda) udělá plan.json:
titulky (časy po střihu), úseky k ponechání, zoomy a štítky sekcí.

edit.json:
{
  "fix":    {"3": "opravený text celého segmentu 3"},      # opravy přepisu (celý segment)
  "emph":   {"3": "slovo,"},                               # zvýrazněné slovo v segmentu (přesně jak je v textu)
  "select": [0, 1, 5, 6],                                  # které segmenty zůstanou (null = všechny)
  "cutAfter": {"seg": 49, "word": "slepě,", "replace": "slepě."},  # volitelně: ukončit video tímto slovem
  "zooms":  [[43.26, 44.75]],                              # zdrojové časy (z transcript.txt)
  "labels": [[45.16, "Jak na to jdu já"]],                 # štítek sekce, zdrojový čas začátku
  "captionY": null,                                        # null = automaticky podle obličeje
  "tail": 1.0,                                             # kolik sekund nechat po posledním slově (ztmavnutí)
  "screens": [...],                                        # efekty se screenshoty, viz screens.py a effects/
  "cover": {...}                                           # viz cover.py
}
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import load, save, status

status("processing", "Plánuji střih a titulky")
d = load("transcript.json")
E = load("edit.json", {})
FIX = {int(k): v for k, v in (E.get("fix") or {}).items()}
EMPH = {int(k): v for k, v in (E.get("emph") or {}).items()}
SEL = set(E["select"]) if E.get("select") else set(range(len(d)))

# --- slova (s opravami); časy opraveného textu se rozloží podle původních slov
allw = []
for i, s in enumerate(d):
    ow = [(w["w"], w["s"], w["e"]) for w in s["words"]]
    if not ow:
        continue
    txt = FIX.get(i)
    if txt is None:
        nw = [[w, a, b] for w, a, b in ow]
    else:
        toks = txt.split()
        if len(toks) == len(ow):
            nw = [[t, a, b] for t, (w, a, b) in zip(toks, ow)]
        else:
            oc = [0]
            for w, a, b in ow:
                oc.append(oc[-1] + len(w) + 1)
            L = sum(len(t) + 1 for t in toks)

            def tt(f):
                x = f * oc[-1]
                for k, (w, a, b) in enumerate(ow):
                    if x <= oc[k + 1]:
                        return a + (b - a) * (x - oc[k]) / max(1e-6, oc[k + 1] - oc[k])
                return ow[-1][2]
            nw, c = [], 0
            for t in toks:
                nw.append([t, tt(c / L), tt((c + len(t)) / L)])
                c += len(t) + 1
    em = EMPH.get(i)
    for t, a, b in nw:
        allw.append({"w": t, "s": a, "e": b, "seg": i, "emph": bool(em) and t == em, "i": len(allw)})

words = [w for w in allw if w["seg"] in SEL]
ca = E.get("cutAfter")
if ca:
    k = [j for j, w in enumerate(words) if w["seg"] == ca["seg"] and w["w"] == ca["word"]][0]
    words = words[:k + 1]
    if ca.get("replace"):
        words[-1]["w"] = ca["replace"]

# --- titulky: max 4 slova / 22 znaků, předložky a spojky jdou do dalšího titulku, 1 zvýraznění
CLING = {'v', 'u', 's', 'k', 'a', 'i', 'o', 'z', 'na', 'do', 'že', 'to', 'je', 'se', 'si', 'mi', 'ten', 'ty', 'tu',
         'by', 'jak', 'aby', 'pro', 'od', 'jsem', 'můj', 'moje', 'moji', 'těch', 'těma', 'co', 'kde', 'ale', 'nebo',
         'jako', 'když'}
caps, cur = [], []
for i, w in enumerate(words):
    chars = sum(len(x["w"]) + 1 for x in cur)
    if cur and (len(cur) >= 4 or chars + len(w["w"]) > 22 or (w["emph"] and any(x["emph"] for x in cur))):
        carry = []
        while len(cur) > 1 and cur[-1]["w"].lower() in CLING:
            carry.insert(0, cur.pop())
        caps.append(cur)
        cur = carry
    cur.append(w)
    nxt = words[i + 1] if i + 1 < len(words) else None
    if w["w"][-1] in ".?!":
        caps.append(cur); cur = []
    elif w["w"][-1] in ",;:" and len(cur) >= 2:
        caps.append(cur); cur = []
    elif nxt and (nxt["s"] - w["e"] > 0.45 or nxt["i"] != w["i"] + 1):
        caps.append(cur); cur = []
if cur:
    caps.append(cur)

# --- úseky k ponechání: střih v pauzách > 0,5 s a všude, kde se přeskakuje vynechaný text
keep, start = [], max(0, words[0]["s"] - 0.12)
for a, b in zip(words, words[1:]):
    jump = b["i"] != a["i"] + 1
    if b["s"] - a["e"] > 0.5 or jump:
        nxt = allw[a["i"] + 1]["s"] if a["i"] + 1 < len(allw) else a["e"] + 1
        prv = allw[b["i"] - 1]["e"] if b["i"] > 0 else b["s"] - 1
        pa = min(0.15, max(0.0, nxt - a["e"] - 0.03)) if jump else 0.15
        pb = min(0.1, max(0.0, b["s"] - prv - 0.03)) if jump else 0.1
        keep.append([start, a["e"] + pa])
        start = b["s"] - pb
keep.append([start, words[-1]["e"] + float(E.get("tail", 1.0))])


def m(t):
    o = 0
    for a, b in keep:
        if t < a:
            return o
        if t <= b:
            return o + (t - a)
        o += b - a
    return o


C = []
for k, c in enumerate(caps):
    s, e = c[0]["s"], c[-1]["e"]
    nxt = caps[k + 1][0]["s"] if k + 1 < len(caps) else None
    e = nxt if (nxt is not None and nxt - e < 0.6 and caps[k + 1][0]["i"] == c[-1]["i"] + 1) else e + 0.25
    C.append({"s": round(m(s), 3), "e": round(m(e), 3), "words": [{"w": x["w"], "emph": x["emph"]} for x in c]})
total = sum(b - a for a, b in keep)
plan = {"keep": keep, "total": total, "captions": C,
        "zooms": [[round(m(a), 3), round(m(b), 3)] for a, b in (E.get("zooms") or [])],
        "labels": [[round(m(t), 3), x] for t, x in (E.get("labels") or [])],
        "captionY": E.get("captionY"), "labelTone": E.get("labelTone", "dark"),
        "screens": [dict(x, start=round(m(x["start"]), 3), end=round(m(x["end"]), 3),
                         switches=[round(m(t), 3) for t in x.get("switches") or []]) for x in (E.get("screens") or [])]}
save("plan.json", plan)
print(f"střihů {len(keep)-1}, délka {total:.1f} s, titulků {len(C)}")
for x in plan["screens"]:
    print(f"efekt {x['effect']} {x['start']:.2f}-{x['end']:.2f} přechody {x['switches']}")
for c in C:
    print(f"{c['s']:7.2f}-{c['e']:7.2f} " + " ".join(("*" + w["w"] + "*") if w["emph"] else w["w"] for w in c["words"]))
