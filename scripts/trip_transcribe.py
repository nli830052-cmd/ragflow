"""출장 음성녹음 → 텍스트 (로컬 faster-whisper large-v3). Usage: python -X utf8 scripts/trip_transcribe.py <audio> <out.txt>"""
import sys, time
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
try:
    m = WhisperModel("large-v3", device="cuda", compute_type="int8_float16")
except Exception as e:
    print("cuda fail", e); m = WhisperModel("medium", device="cpu", compute_type="int8")
t0 = time.time()
segs, info = m.transcribe(src, language="ko", vad_filter=True, beam_size=5, condition_on_previous_text=False)
with open(out, "w", encoding="utf-8") as f:
    for s in segs:
        f.write(f"[{int(s.start//60):02d}:{int(s.start%60):02d}] {s.text.strip()}\n"); f.flush()
        if int(s.start) % 300 < 5: print(f"{int(s.start)}s / {info.duration:.0f}s  elapsed {time.time()-t0:.0f}s", flush=True)
print("done", time.time()-t0)
