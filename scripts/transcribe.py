import sys, json, subprocess, numpy as np
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
model_name = sys.argv[3] if len(sys.argv) > 3 else "medium"
pcm = subprocess.run(["ffmpeg","-v","error","-i",src,"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout
audio = np.frombuffer(pcm, np.int16).astype(np.float32)/32768
m = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=2)
segs, info = m.transcribe(audio, language="zh", word_timestamps=True, vad_filter=True,
    initial_prompt="以下是普通话的AI新闻播报，使用简体中文和标点。")
res=[]
for s in segs:
    res.append({"start":s.start,"end":s.end,"text":s.text,"words":[{"s":w.start,"e":w.end,"w":w.word} for w in s.words]})
    print(f"[{s.start:6.1f}-{s.end:6.1f}] {s.text}", flush=True)
json.dump(res, open(out,"w"), ensure_ascii=False, indent=1)
