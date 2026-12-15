#!/usr/bin/env python3
"""用同一段文字给多个 MiniMax 音色各生成一份试听 mp3。
用法：python3 voice_trial.py 输出目录 速度 "文字" voice_id:名字 ...
"""
import json, sys, pathlib, subprocess, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import minimax
KEY, API = minimax()
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
speed = float(sys.argv[2]); text = sys.argv[3]
for spec in sys.argv[4:]:
    vid, name = spec.split(":", 1)
    body = {"model": "speech-2.8-hd", "text": text, "stream": False, "language_boost": "Chinese",
            "voice_setting": {"voice_id": vid, "speed": speed, "vol": 1, "pitch": 0},
            "audio_setting": {"sample_rate": 44100, "bitrate": 128000, "format": "mp3", "channel": 1}}
    req = urllib.request.Request(API, method="POST", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    d = json.loads(urllib.request.urlopen(req, timeout=180).read().decode())
    if d.get("base_resp", {}).get("status_code") != 0:
        print("✗", name, d.get("base_resp")); continue
    f = out / f"{name}_{speed}x.mp3"; f.write_bytes(bytes.fromhex(d["data"]["audio"]))
    dur = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(f)],capture_output=True,text=True).stdout)
    n = sum(1 for c in text if '一' <= c <= '鿿' or c.isdigit())
    print(f"✓ {f.name}  {dur:.1f}s  约{n/dur*60:.0f}字/分")
