"""Najde rychlé pohyby ruky (swipe) v base.mp4 a vypíše je se zdrojovým časem a směrem.
Použití ve složce zakázky:  "$REELS_PY" "$REELS_APP/pipeline/gestures.py" [od do]
Výstup gestures.json: [{"t": 12.4, "dir": "left"|"right"|"up"|"down", "sila": 0.31}]
Směr je tak, jak ho vidí divák ve videu. Je to pomůcka: porovnej s přepisem (kdy Lucie o webu mluví)."""
import json, subprocess, sys
import numpy as np
import cv2

FPS, SW, SH = 15, 144, 256
a = float(sys.argv[1]) if len(sys.argv) > 2 else 0.0
b = float(sys.argv[2]) if len(sys.argv) > 2 else None
cmd = ["ffmpeg", "-v", "error", "-ss", str(a)] + (["-t", str(b - a)] if b else []) + \
      ["-i", "base.mp4", "-vf", f"fps={FPS},scale={SW}:{SH}", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
raw = subprocess.run(cmd, capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, SH, SW)

rows = []
for i in range(1, len(fr)):
    f = cv2.calcOpticalFlowFarneback(fr[i - 1], fr[i], None, 0.5, 3, 15, 3, 5, 1.2, 0)
    mag = np.hypot(f[..., 0], f[..., 1])
    m = mag > 2.5                                  # rychle se pohybující pixely (ruka, ne kývnutí hlavou)
    frac = m.mean()
    dx, dy = (f[..., 0][m].mean(), f[..., 1][m].mean()) if m.any() else (0.0, 0.0)
    rows.append((a + i / FPS, frac, dx, dy))

ev, i = [], 0
while i < len(rows):
    if rows[i][1] > 0.06:
        j = i
        while j + 1 < len(rows) and rows[j + 1][1] > 0.02:
            j += 1
        seg = rows[i:j + 1]
        w = np.array([r[1] for r in seg])
        dx = float(np.average([r[2] for r in seg], weights=w))
        dy = float(np.average([r[3] for r in seg], weights=w))
        if 0.1 <= (j - i + 1) / FPS <= 1.5 and max(abs(dx), abs(dy)) > 1.5:
            d = ("right" if dx > 0 else "left") if abs(dx) >= abs(dy) else ("down" if dy > 0 else "up")
            k = i + int(np.argmax(w))
            ev.append({"t": round(rows[k][0], 2), "dir": d, "sila": round(float(w.max()), 3)})
        i = j + 1
    else:
        i += 1
json.dump(ev, open("gestures.json", "w"), ensure_ascii=False, indent=1)
print(f"nalezeno pohybů: {len(ev)}")
for e in ev:
    print(f"{e['t']:7.2f}  {e['dir']:5s}  síla {e['sila']}")
