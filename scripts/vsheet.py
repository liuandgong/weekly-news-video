#!/usr/bin/env python3
"""视频截图表：python -I vsheet.py ep/videos ep/review_v [条目号…]  每 5 秒一格，标文件名和秒数。"""
import sys, pathlib, subprocess, io
from PIL import Image, ImageDraw, ImageFont
root, out = map(pathlib.Path, sys.argv[1:3]); out.mkdir(exist_ok=True)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import font_file
F = ImageFont.truetype(font_file()[0], 20, index=font_file()[1])
for d in sorted(p for p in root.iterdir() if p.is_dir() and (len(sys.argv) < 4 or p.name in sys.argv[3:])):
    rows = []
    for v in sorted(d.glob("*.mp4")):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(v), "-vf",
              "fps=1/5,scale=200:150:force_original_aspect_ratio=decrease,pad=200:150:(ow-iw)/2:(oh-ih)/2",
              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        n = len(raw) // 90000
        im = Image.new("RGB", (9 * 204, 28 + ((n + 8) // 9) * 154), (30, 30, 36)); dr = ImageDraw.Draw(im)
        dr.text((4, 1), f"{d.name}/{v.name}", font=F, fill=(255, 200, 80))
        for i in range(n):
            x, y = i % 9 * 204, 28 + i // 9 * 154
            im.paste(Image.frombytes("RGB", (200, 150), raw[i * 90000:(i + 1) * 90000]), (x, y))
            dr.text((x + 4, y + 2), f"{i*5+2}s", font=F, fill="yellow", stroke_width=2, stroke_fill="black")
        rows.append(im)
    for k in range(0, len(rows), 4):
        g = rows[k:k + 4]; S = Image.new("RGB", (1836, sum(r.height + 6 for r in g))); y = 0
        for r in g: S.paste(r, (0, y)); y += r.height + 6
        S.save(out / f"{d.name}_{k//4+1}.jpg", quality=85)
