"""Společné pomůcky pro kroky výroby. Každý krok běží ve složce zakázky (jobs/<id>/)."""
import json, os, subprocess, time

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30


def status(state, step="", **extra):
    """Zapíše stav zakázky, který Studio zobrazuje (processing / review / error)."""
    s = {}
    if os.path.exists("status.json"):
        try:
            s = json.load(open("status.json"))
        except Exception:
            s = {}
    s.update({"state": state, "step": step, "updated": time.time()}, **extra)
    tmp = "status.json.tmp"
    json.dump(s, open(tmp, "w"), ensure_ascii=False, indent=1)
    os.replace(tmp, "status.json")


def run(cmd, **kw):
    print("$", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def probe(path, entries, stream="v:0"):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", stream,
                                   "-show_entries", entries, "-of", "json", path])
    return json.loads(out)


def duration(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", path]))


def load(name, default=None):
    if not os.path.exists(name):
        return default
    return json.load(open(name))


def save(name, data):
    json.dump(data, open(name, "w"), ensure_ascii=False, indent=1)


def load_image(path):
    """Otevře obrázek včetně HEIC (iPhone); vrací PIL Image v RGB."""
    from PIL import Image
    if path.lower().endswith((".heic", ".heif")):
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError:
            import shutil, tempfile
            if shutil.which("sips"):
                tmp = tempfile.mktemp(suffix=".png")
                subprocess.run(["sips", "-s", "format", "png", path, "--out", tmp], stdout=subprocess.DEVNULL, check=True)
                path = tmp
    return Image.open(path).convert("RGB")
