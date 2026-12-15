#!/usr/bin/env python3
"""素材目录每个条目拼一张缩略图总览：python -I contact.py assets out_dir"""
import sys, pathlib
from PIL import Image, ImageDraw, ImageFont
root, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import font_file
font = ImageFont.truetype(font_file()[0], 22, index=font_file()[1])
for d in sorted(p for p in root.iterdir() if p.is_dir()):
    files = sorted(f for f in d.iterdir() if f.suffix.lower() in (".jpg", ".png", ".webp", ".jpeg"))
    if not files: continue
    W, H, cols = 400, 260, 5
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (W * cols, H * rows), "black")
    for i, f in enumerate(files):
        try: im = Image.open(f).convert("RGB")
        except Exception: continue
        label = f"{i:02d} {im.width}x{im.height}"
        im.thumbnail((W - 6, H - 6))
        x, y = (i % cols) * W, (i // cols) * H
        sheet.paste(im, (x + 3, y + 3))
        ImageDraw.Draw(sheet).text((x + 8, y + 6), label, fill="yellow", font=font, stroke_width=3, stroke_fill="black")
    sheet.save(out / f"{d.name}.jpg", quality=80)
    (out / f"{d.name}.txt").write_text("\n".join(f"{i:02d} {f.name}" for i, f in enumerate(files)))
    print(d.name, len(files))
