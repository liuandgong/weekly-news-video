#!/usr/bin/env python3
"""检查这台机器能不能跑整套流程（不联网、不花钱、不显示密钥）。用法：python -I doctor.py"""
import sys, shutil, subprocess, pathlib, importlib.util
S = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(S))
import common
bad = 0
def ok(name, good, fix):
    global bad; bad += not good
    print("✓" if good else "✗", name, "" if good else f"→ {fix}")
ok(f"Python {sys.version.split()[0]}", sys.version_info >= (3, 10), "需要 3.10 以上")
for m, p in (("numpy", "numpy"), ("PIL", "pillow"), ("faster_whisper", "faster-whisper")):
    ok(p, importlib.util.find_spec(m) is not None, "pip install -r requirements.txt（要用项目的 .venv 来跑本脚本）")
for c in ("ffmpeg", "ffprobe", "node"): ok(c, shutil.which(c), f"请先安装 {c}")
try: ok("中文字体 " + common.font_file("bold")[0], True, ""); common.font_file("regular")
except SystemExit as e: ok("中文字体", False, str(e))
if shutil.which("node"):
    r = subprocess.run(["node", str(S / "sniff_videos.cjs"), "--check"], capture_output=True, text=True)
    ok("抓视频用的浏览器 " + r.stdout.strip(), r.returncode == 0, "在 skill 目录运行 npm install 和 npx playwright install chromium-headless-shell，或设 CHROME_PATH")
ok("MINIMAX_API_KEY", bool(common.setting("MINIMAX_API_KEY")), "写进项目目录的 .env（在项目目录里运行，或设 WEEKLY_NEWS_HOME）")
print("✓ 都齐了" if not bad else f"✗ 还差 {bad} 项"); sys.exit(bool(bad))
