import json, sys
from faster_whisper import WhisperModel
m = WhisperModel(sys.argv[3], device='cpu', compute_type='int8', download_root='/tmp/claude-0/whisper', cpu_threads=4)
import wave, numpy as np
wf=wave.open(sys.argv[1]); a=np.frombuffer(wf.readframes(wf.getnframes()),dtype=np.int16).astype(np.float32)/32768
segs, info = m.transcribe(a, language='cs', word_timestamps=True, vad_filter=True, beam_size=5)
out = []
for s in segs:
    out.append({"start": s.start, "end": s.end, "text": s.text, "words": [{"w": w.word, "s": w.start, "e": w.end, "p": w.probability} for w in s.words]})
    print(f"{s.start:6.2f}-{s.end:6.2f} {s.text}", flush=True)
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
