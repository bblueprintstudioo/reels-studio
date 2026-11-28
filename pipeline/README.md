# Postup výroby reelska

1. Stažení z Google Disku (odkaz „Kdokoli s odkazem“): `curl -L "https://drive.usercontent.google.com/download?id=ID&export=download&confirm=t" -o src/video.bin`
2. iPhone HDR (HLG) → SDR 1080×1920 30 fps: zscale + `tonemap=mobius` (viz base.mp4 v historii sezení).
3. Přepis: `HF_HUB_DISABLE_XET=1 python3 transcribe.py audio16k.wav transcript.json large-v3` (medium dělá v češtině víc chyb).
4. Ruční opravy slov a zvýraznění: `reels/<id>/words.py`; titulky, střihy, zoomy a štítky: `plan.py` → plan.json.
5. Sledování obličeje pro zoom: `face.py` (opencv-python-headless < 5).
6. Grafika (titulky styl A, hook, štítky sekcí, závěrečná karta): `node overlays.js`.
7. Složení: `python3 compose.py` → out.mp4 (H.264 high, CRF 17, AAC 192k, faststart, +3,2 s závěrečná karta).
8. Cover: `node covers/render.js reels/<id>/cover.json out/`.
