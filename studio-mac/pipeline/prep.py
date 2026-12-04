"""Krok 1: připraví zdroj. Videa ze src/ převede na 1080×1920, 30 fps, SDR (iPhone HDR jen technicky
přes tonemap hable, žádný barevný filtr), spojí je za sebe do base.mp4, vytáhne zvuk pro přepis
a převede fotku na cover (HEIC → JPG)."""
import glob, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import status, run, probe

VIDEO_EXT = (".mov", ".mp4", ".m4v", ".hevc", ".avi", ".mkv")
IMG_EXT = (".heic", ".heif", ".jpg", ".jpeg", ".png", ".webp")

status("processing", "Připravuji video")
videos = sorted(f for f in glob.glob("src/video*") if f.lower().endswith(VIDEO_EXT))
if not videos:
    status("error", "Ve složce zakázky chybí video")
    sys.exit(1)

parts = []
for i, v in enumerate(videos):
    st = probe(v, "stream=color_transfer")["streams"][0]
    trc = st.get("color_transfer", "")
    fit = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    if trc in ("arib-std-b67", "smpte2084"):
        tin = "arib-std-b67" if trc == "arib-std-b67" else "smpte2084"
        vf = (f"fps=30,{fit},zscale=tin={tin}:min=bt2020nc:pin=bt2020:t=linear:npl=203,format=gbrpf32le,"
              "zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
    else:
        vf = f"fps=30,{fit},format=yuv420p"
    out = f"part{i:02d}.mp4"
    status("processing", f"Převádím video {i+1}/{len(videos)}" + (" (HDR)" if trc else ""))
    run(["ffmpeg", "-v", "error", "-y", "-i", v, "-map", "0:v:0", "-map", "0:a:0", "-vf", vf,
         "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])
    parts.append(out)

if len(parts) == 1:
    os.replace(parts[0], "base.mp4")
else:
    open("parts.txt", "w").write("\n".join(f"file '{p}'" for p in parts))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "parts.txt", "-c", "copy", "base.mp4"])
    for p in parts:
        os.remove(p)

run(["ffmpeg", "-v", "error", "-y", "-i", "base.mp4", "-vn", "-ac", "1", "-ar", "16000", "audio16k.wav"])

# fotka na cover
imgs = [f for f in glob.glob("src/cover*") if f.lower().endswith(IMG_EXT)]
if imgs:
    src = imgs[0]
    if src.lower().endswith((".heic", ".heif")):
        if shutil.which("sips"):
            run(["sips", "-s", "format", "jpeg", src, "--out", "cover-src.jpg"], stdout=subprocess.DEVNULL)
        else:
            import pillow_heif
            from PIL import Image, ImageOps
            pillow_heif.register_heif_opener()
            ImageOps.exif_transpose(Image.open(src)).convert("RGB").save("cover-src.jpg", quality=95)
    else:
        from PIL import Image, ImageOps
        ImageOps.exif_transpose(Image.open(src)).convert("RGB").save("cover-src.jpg", quality=95)

status("processing", "Video připravené")
