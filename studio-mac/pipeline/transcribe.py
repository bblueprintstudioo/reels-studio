"""Krok 2: přepis řeči (faster-whisper large-v3, čeština, časy slov) → transcript.json a transcript.txt."""
import json, os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import status

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
from faster_whisper import WhisperModel

status("processing", "Přepisuji řeč (může to trvat pár minut)")
model = WhisperModel(os.environ.get("WHISPER_MODEL", "large-v3"), device="cpu", compute_type="int8",
                     cpu_threads=os.cpu_count() or 4)
wf = wave.open("audio16k.wav")
audio = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
segs, _ = model.transcribe(audio, language="cs", word_timestamps=True, vad_filter=True, beam_size=5)
out, lines = [], []
for s in segs:
    out.append({"start": s.start, "end": s.end, "text": s.text.strip(),
                "words": [{"w": w.word.strip(), "s": w.start, "e": w.end, "p": round(w.probability, 2)}
                          for w in s.words if w.word.strip()]})
    lines.append(f"[{len(out)-1}] {s.start:6.2f}-{s.end:6.2f}  {s.text.strip()}")
    print(lines[-1], flush=True)
json.dump(out, open("transcript.json", "w"), ensure_ascii=False, indent=1)
open("transcript.txt", "w").write("\n".join(lines) + "\n")
status("processing", "Přepis hotový, Claude připravuje střih")
