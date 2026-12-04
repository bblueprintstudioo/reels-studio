"""Efekty se screenshoty webů (swipe do strany, scroll nahoru/dolů). Používá compose.py.

plan.json "screens": [{"effect": "swipe"|"scroll", "images": [...], "start": s, "end": s,
                       "switches": [s, ...], "dir": "left"|"right"|"up"|"down", "layout": "karta"|"pul"|"cela"}]
Časy jsou už po střihu (plan.py je převede ze zdrojových).

Rozložení:
  karta – zaoblená karta 900×1040 uprostřed (y 600–1640), video za ní ztmavené, titulky nad kartou
  pul   – screenshot v horní polovině (0–900), video se posune dolů tak, aby byl vidět obličej, titulky na švu
  cela  – screenshot přes celou obrazovku, titulky na obvyklém místě
"""
from PIL import Image, ImageDraw, ImageFilter
from common import W, H, load_image

BG = (240, 241, 240)
TR = 0.42      # délka přechodu swipe
SC = 0.65      # délka jednoho scroll tahu
IN = 0.35      # nájezd / odjezd efektu
KARTA = (90, 600, 990, 1640)
PUL_H = 900


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


class Screen:
    def __init__(self, d, face):
        self.effect = d.get("effect", "swipe")
        self.start, self.end = float(d["start"]), float(d["end"])
        self.switches = sorted(float(x) for x in d.get("switches") or [])
        self.dir = d.get("dir") or ("up" if self.effect == "scroll" else "left")
        self.layout = d.get("layout") or "karta"
        if self.layout == "karta":
            x0, y0, x1, y1 = KARTA
            self.box = (x1 - x0, y1 - y0)
        elif self.layout == "pul":
            self.box = (W, PUL_H)
        else:
            self.box = (W, H)
        bw, bh = self.box
        imgs = [load_image(p) for p in d["images"]]
        if self.effect == "scroll":
            im = imgs[0]
            self.long = im.resize((bw, max(bh, round(im.height * bw / im.width))), Image.LANCZOS)
        else:
            self.tiles = [self._tile(im) for im in imgs]
        fy = face[1] if face else H * 0.49
        self.y0 = int(min(max(fy - 420, 0), H - (H - PUL_H)))  # řádek videa, který se v „pul“ dostane na šev
        if self.layout == "karta":
            r = 30
            self.mask = Image.new("L", self.box, 0)
            ImageDraw.Draw(self.mask).rounded_rectangle((0, 0, bw - 1, bh - 1), r, fill=255)
            sh = Image.new("L", (bw + 120, bh + 120), 0)
            ImageDraw.Draw(sh).rounded_rectangle((60, 72, 60 + bw, 72 + bh), r, fill=110)
            self.shadow = sh.filter(ImageFilter.GaussianBlur(26))

    def _tile(self, im):
        bw, bh = self.box
        h = round(im.height * bw / im.width)
        im = im.resize((bw, h), Image.LANCZOS)
        if h >= bh:
            return im.crop((0, 0, bw, bh))
        t = Image.new("RGB", (bw, bh), BG)
        t.paste(im, (0, (bh - h) // 2))
        return t

    def active(self, t):
        return self.start <= t < self.end

    def content(self, t):
        bw, bh = self.box
        if self.effect == "scroll":
            M = self.long.height - bh
            if self.switches:
                step = M / len(self.switches)
                off = sum(step * ease((t - s) / SC) for s in self.switches)
            else:
                off = M * smooth((t - self.start - IN) / max(0.1, self.end - self.start - 2 * IN))
            off = min(M, off)
            if self.dir == "down":
                off = M - off
            return self.long.crop((0, int(off), bw, int(off) + bh))
        k = sum(1 for s in self.switches if t >= s + TR)
        k = min(k, len(self.tiles) - 1)
        for s in self.switches:
            if s <= t < s + TR and k + 1 < len(self.tiles):
                p = ease((t - s) / TR)
                old, new = self.tiles[k], self.tiles[k + 1]
                c = Image.new("RGB", self.box, BG)
                dx, dy = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}[self.dir]
                c.paste(old, (int(dx * p * bw), int(dy * p * bh)))
                c.paste(new, (int(-dx * (1 - p) * bw), int(-dy * (1 - p) * bh)))
                return c
        return self.tiles[k]

    def draw(self, fr, t):
        """fr: RGB snímek 1080×1920. Vrací (nový snímek, y titulků nebo None)."""
        a = ease(min((t - self.start) / IN, (self.end - t) / IN))
        c = self.content(t)
        if self.layout == "karta":
            fr = Image.blend(fr, Image.new("RGB", (W, H), (0, 0, 0)), 0.45 * a)
            x0, y0, _, _ = KARTA
            s = 0.94 + 0.06 * a
            bw, bh = self.box
            sw, shh = int(bw * s), int(bh * s)
            cx, cy = x0 + (bw - sw) // 2, y0 + (bh - shh) // 2 + int((1 - a) * 40)
            m = self.mask.resize((sw, shh)).point(lambda v: int(v * a))
            sd = self.shadow.resize((int(self.shadow.width * s), int(self.shadow.height * s))).point(lambda v: int(v * a))
            fr.paste((0, 0, 0), (cx - int(60 * s), cy - int(60 * s)), sd)
            fr.paste(c.resize((sw, shh)), (cx, cy), m)
            return fr, 455
        if self.layout == "pul":
            h = int(PUL_H * a)
            out = Image.new("RGB", (W, H), BG)
            out.paste(fr, (0, int((PUL_H - self.y0) * a)))
            if h > 0:
                out.paste(c.crop((0, PUL_H - h, W, PUL_H)), (0, 0))
            return out, PUL_H if a > 0.5 else None
        return Image.blend(fr, c, a), None


def load_screens(plan, face):
    return [Screen(d, face) for d in plan.get("screens") or []]
