#!/usr/bin/env python3
"""MiniMax 配音：lines.json → voice/<id>.wav (32 kHz, 首尾静音已裁) + voice/dur.json
音色：精英青年 male-qn-jingying, 1.35x，模型 speech-2.8-hd。已生成的行跳过（删掉 wav 可重配）。
用法：python3 tts.py lines.json voice/ [id ...]
"""
import json, sys, pathlib, subprocess, urllib.request, urllib.error

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import minimax
KEY, API = minimax()
VOICE = "male-qn-jingying"
MODEL = "speech-2.8-hd"

lines = json.loads(pathlib.Path(sys.argv[1]).read_text())
out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
only = set(sys.argv[3:])
durs = json.loads((out / "dur.json").read_text()) if (out / "dur.json").exists() else {}

for L in lines:
    wav = out / f"{L['id']}.wav"
    if (only and L["id"] not in only) or (not only and wav.exists()):
        continue
    body = {"model": MODEL, "text": L.get("say", L["text"]), "stream": False, "language_boost": "Chinese",
            "voice_setting": {"voice_id": VOICE, "speed": L.get("speed", 1.35), "vol": 1, "pitch": L.get("pitch", 0)},
            "audio_setting": {"sample_rate": 32000, "bitrate": 128000, "format": "mp3", "channel": 1}}
    req = urllib.request.Request(API, method="POST", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            d = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"✗ {L['id']} HTTP {e.code}: {e.read().decode()[:500]}")
    if d.get("base_resp", {}).get("status_code") != 0 or not (d.get("data") or {}).get("audio"):
        sys.exit(f"✗ {L['id']}: {json.dumps(d)[:500]}")
    mp3 = out / f"{L['id']}.mp3"
    mp3.write_bytes(bytes.fromhex(d["data"]["audio"]))
    trim = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,"
            "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-af", trim, "-ar", "32000", "-ac", "1", str(wav)], check=True)
    mp3.unlink()
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
                       capture_output=True, text=True, check=True)
    durs[L["id"]] = round(float(p.stdout), 3)
    print(f"✓ {L['id']} {durs[L['id']]:.2f}s  {L['text']}")
    (out / "dur.json").write_text(json.dumps(durs, indent=1, ensure_ascii=False))
print("total", round(sum(durs.values()), 1), "s")
