"""Spustí kroky 3–8 (po tom, co Claude připravil edit.json) a nastaví zakázku na kontrolu.
Použití ve složce zakázky:  python3 <app>/pipeline/render.py"""
import glob, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import APP, status

P = os.path.join(APP, "pipeline")
vers = [int(re.findall(r"v(\d+)\.mp4$", f)[0]) for f in glob.glob("out/v*.mp4")]
ver = str(max(vers, default=0) + 1)
py = sys.executable
try:
    subprocess.run([py, f"{P}/plan.py"], check=True)
    subprocess.run([py, f"{P}/cut.py"], check=True)
    subprocess.run([py, f"{P}/face.py"], check=True)
    status("processing", "Kreslím titulky")
    subprocess.run(["node", f"{P}/overlays.js"], check=True)
    subprocess.run([py, f"{P}/compose.py", ver], check=True)
    subprocess.run([py, f"{P}/cover.py", ver], check=True)
except subprocess.CalledProcessError as e:
    status("error", f"Výroba selhala v kroku {os.path.basename(str(e.cmd[1]))}")
    sys.exit(1)
status("review", f"Verze {ver} je připravená ke kontrole", version=int(ver))
print("VERZE", ver)
