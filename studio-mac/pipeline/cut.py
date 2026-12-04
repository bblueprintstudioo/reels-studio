"""Krok 4: vystřihne úseky z plan.json (bez barevných úprav), spojí je do cut.mp4 a přepočítá časy
v plan.json podle skutečných délek kousků (AAC přidává pár ms na kousek)."""
import os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import load, save, status, run

status("processing", "Stříhám")
p = load("plan.json")
K = p["keep"]
shutil.rmtree("seg", ignore_errors=True)
os.makedirs("seg")
act, L = [], []
for i, (a, b) in enumerate(K):
    d = b - a
    o = f"seg/s{i:03d}.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", "base.mp4", "-t", f"{d:.3f}",
         "-af", f"afade=t=in:d=0.02,afade=t=out:st={max(0, d-0.03):.3f}:d=0.03",
         "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", o])
    L.append(f"file 's{i:03d}.mp4'")
    act.append(float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                              "stream=duration", "-of", "csv=p=0", o])))
open("seg/list.txt", "w").write("\n".join(L))
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "seg/list.txt", "-c", "copy", "cut.mp4"])

oc, ac = [0], [0]
for (a, b), d in zip(K, act):
    oc.append(oc[-1] + b - a)
    ac.append(ac[-1] + d)


def r(t):
    for k in range(len(K)):
        if t <= oc[k + 1] + 1e-6:
            return round(ac[k] + (t - oc[k]), 3)
    return round(ac[-1], 3)


for c in p["captions"]:
    c["s"], c["e"] = r(c["s"]), r(c["e"])
p["zooms"] = [[r(a), r(b)] for a, b in p["zooms"]]
p["labels"] = [[r(t), x] for t, x in p["labels"]]
p["total"] = ac[-1]
save("plan.json", p)
shutil.rmtree("seg", ignore_errors=True)
print(f"cut.mp4 {ac[-1]:.2f} s")
