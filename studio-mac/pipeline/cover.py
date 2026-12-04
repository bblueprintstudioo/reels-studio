"""Krok 8: cover podle edit.json → out/cover-vN.png.
"cover": {"variant": "foto" | "svetly" | "tmavy", "title": "Opravuji web|po *AI*", "sub": "aneb …",
          "kicker": null, "handle": false, "photo": true,      # true = fotka od Lucie (cover-src.jpg)
          "frameAt": 26.5,                                     # jinak snímek z videa (zdrojový čas)
          "textY": 74, "size": 140, "focus": "center", "series": null, "seriesNo": null, "accent": null}
| = zalomení řádku, *slovo* = kurzíva Forum. Text drží v pásu y 240–1680 (ořez 3:4 v mřížce profilu)."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import APP, status, run, load

ver = sys.argv[1] if len(sys.argv) > 1 else "1"
status("processing", "Dělám cover")
E = load("edit.json", {})
c = dict(E.get("cover") or {})
if not c.get("title"):
    print("cover bez nadpisu, přeskočeno")
    sys.exit(0)
c.setdefault("variant", "foto")
if c["variant"] != "foto":
    c.pop("textY", None)   # světlý má pevné rozložení (text nahoře, fotka dole), tmavý text uprostřed
want_photo = c.pop("photo", None)
frame = c.pop("frameAt", None)
if c["variant"] in ("foto", "svetly"):
    if want_photo is not False and os.path.exists("cover-src.jpg"):
        c["photo"] = "cover-src.jpg"
    else:
        t = frame if frame is not None else 2.0
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", "base.mp4", "-frames:v", "1", "-q:v", "2", "cover-frame.jpg"])
        c["photo"] = "cover-frame.jpg"
c["name"] = f"cover-v{ver}"
json.dump([c], open("cover-spec.json", "w"), ensure_ascii=False)
run(["node", os.path.join(APP, "covers", "render.js"), "cover-spec.json", "out"])
