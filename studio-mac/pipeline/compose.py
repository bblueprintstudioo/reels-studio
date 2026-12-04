"""Krok 7: složí finální video: cut.mp4 + zoomy na obličej + screenshoty (screens.py) + titulky + štítky + ukazatel průběhu
+ plynulé ztmavnutí na konci. Výstup out/vN.mp4 (číslo verze z argumentu)."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from common import status, W, H, FPS, duration, load
from screens import load_screens

ver = sys.argv[1] if len(sys.argv) > 1 else "1"
os.makedirs("out", exist_ok=True)
OUT = f"out/v{ver}.mp4"
status("processing", "Skládám video")
plan = json.load(open("plan.json"))
man = json.load(open("ov/manifest.json"))
faces = json.load(open("faces.json")) if os.path.exists("faces.json") else []
E = json.load(open("edit.json")) if os.path.exists("edit.json") else {}

ZMAX = 1 + float(E.get("zoomAmount", 12)) / 100
EASE, FADE = 0.4, float(E.get("fade", 1.0))
CAP_H2 = 215  # výška dvouřádkového titulku


def face_at(a, b):
    pts = [(cx, cy, w) for t, cx, cy, w in faces if a <= t <= b] or [(W / 2, H * 0.45, 380)]
    return tuple(float(np.median([p[k] for p in pts])) for k in range(3))


# poloha titulků: pod bradou, když je obličej v záběru výš; jinak nad hlavou na stěně
capy = plan.get("captionY")
if not capy:
    fx, fy, fw = face_at(0, 1e9)
    chin, top = fy + 0.62 * fw, fy - 0.78 * fw
    capy = chin + 40 + CAP_H2 / 2 if chin + 40 + CAP_H2 <= 1530 else max(330, top - 40 - CAP_H2 / 2)
capy = int(capy)
print("titulky na y =", capy)

FX = (load("brief.json", {}) or {}).get("effects")       # vybrané efekty; None = staré zakázky, vše zapnuto
PROGRESS = FX is None or "progress" in FX
SCREENS = load_screens(plan, face_at(0, 1e9))

Z = [(a, b) + face_at(a, b)[:2] for a, b in plan["zooms"]]


def ease(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


def zoom(t):
    for a, b, fx, fy in Z:
        if a <= t < b:
            p = ease((t - a) / EASE)
            return 1 + (ZMAX - 1) * p, fx, fy, p
    return 1, W / 2, H / 2, 0


def ld(f):
    return Image.open("ov/" + f).convert("RGBA")


caps = [(c["s"], c["e"], ld(c["file"])) for c in man["captions"]]
labels = [(l["s"], ld(l["file"])) for l in man["labels"]]
LABY, LABD, TAUPE = 236, 2.6, (150, 142, 135, 255)


def put(base, im, x, y, alpha=1.0):
    if alpha <= 0:
        return
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    base.alpha_composite(im, (int(x), int(y)))


dur = duration("cut.mp4")
N = int(round(dur * FPS))
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "cut.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                        "-r", str(FPS), "-i", "-", "-i", "cut.mp4", "-map", "0:v", "-map", "1:a",
                        "-af", f"afade=t=out:st={max(0, dur-FADE):.2f}:d={FADE}", "-t", f"{dur:.3f}",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", OUT],
                       stdin=subprocess.PIPE)
i = 0
while True:
    raw = dec.stdout.read(W * H * 3)
    if len(raw) < W * H * 3:
        break
    t = i / FPS
    fr = Image.frombuffer("RGB", (W, H), raw)
    scr = next((x for x in SCREENS if x.active(t)), None)
    z, fx, fy, p = zoom(t)
    if z > 1.0005 and not scr:
        cw, ch = W / z, H / z
        cx, cy = W / 2 + (fx - W / 2) * p, H / 2 + (fy - H / 2) * p
        x0, y0 = min(max(cx - cw / 2, 0), W - cw), min(max(cy - ch / 2, 0), H - ch)
        fr = fr.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    cy_now = capy
    if scr:
        fr, cy2 = scr.draw(fr, t)
        cy_now = cy2 or capy
    base = fr.convert("RGBA")
    for s, e, im in caps:
        if s <= t < e:
            a = min(1, (t - s) / 0.12)
            put(base, im, (W - im.width) // 2, cy_now - im.height // 2 + (1 - a) * 10, a)
            break
    for s, im in labels:
        if s <= t < s + LABD:
            a = min(1, (t - s) / 0.35, (s + LABD - t) / 0.35)
            put(base, im, 46 - (1 - min(1, (t - s) / 0.35)) * 30, LABY, a)
    arr = np.asarray(base).copy()
    if PROGRESS:
        bw = int(W * min(1, t / dur))
        arr[H - 8:H, :, :3] = (arr[H - 8:H, :, :3] * 0.65 + 255 * 0.35).astype(np.uint8)
        arr[H - 8:H, :bw] = TAUPE
    if t > dur - FADE:
        arr[:, :, :3] = (arr[:, :, :3] * max(0.0, (dur - t) / FADE)).astype(np.uint8)
    enc.stdin.write(Image.fromarray(arr, "RGBA").convert("RGB").tobytes())
    i += 1
    if i % 150 == 0:
        status("processing", f"Skládám video {int(100*i/N)} %")
enc.stdin.close()
enc.wait()
print("hotovo", OUT, i, "snímků")
