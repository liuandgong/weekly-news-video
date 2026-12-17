#!/usr/bin/env python3
"""一周XX大事 · 封面模板（不放品牌名和图片来源）：固定栏目名 + 一句点睛标题 + 和标题有关的人物（真实照片，存 封面素材_人名/）
照片只裁剪缩放放进斜边画框，不抠图、不改表情、不换背景。
用法：python -I cover.py 期目录/封面/cover.json [表情名 …]
cover.json: {"series":"一周汽车大事","date":"12.7–12.14","hook":["FSD","卖6.4万"],"person":"马斯克","photo":"微笑"}
"""
import sys, json, pathlib
from PIL import Image, ImageDraw, ImageFont
cfg = pathlib.Path(sys.argv[1]).resolve(); C = json.loads(cfg.read_text()); OUT = cfg.parent; ROOT = OUT.parent.parent          # 项目目录/期目录/封面/cover.json
LIB = ROOT / f"封面素材_{C['person']}"          # 人物必须和标题说的事有关
OR, BG, WH = (254, 88, 44), (13, 14, 19), (255, 255, 255)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import font_file
F, FI = font_file("black")
def font(s): return ImageFont.truetype(F, int(s), index=FI)
META = json.loads((LIB / "photos.json").read_text())
def photo(name, w, h):
    im = Image.open(LIB / f"{name}.png").convert("RGB"); x0, y0, x1, y1 = META[name].get("box_wide" if w > h * 1.2 else "box", META[name]["box"])   # 3:4 画框偏扁，可单独给更宽的裁剪框
    if x1 <= 1: y0 = int(y0 * im.height); x0, x1, y1 = 0, im.width, y0 + im.width       # 竖图：取整宽的正方形
    bw, bh = x1 - x0, y1 - y0
    if w / h > bw / bh: bh = bw * h / w                                                # 裁下不裁头
    else: nw = bh * w / h; x0 += (bw - nw) / 2; bw = nw
    return im.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh))
def base(W, H):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    for i in range(-H, W, 90): d.line((i, H, i + H, 0), fill=(22, 24, 31), width=26)    # 斜纹底
    return im
def slant(im, ph, xy, poly):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).polygon(poly, fill=255)
    lay = Image.new("RGB", im.size); lay.paste(ph, xy); im.paste(lay, (0, 0), m)
def words(d, x, y, w, k, mx):
    s = 74 * k; tw = font(s).getlength(C["series"]); h = s * 1.6
    d.polygon([(x + 18 * k, y), (x + tw + 78 * k, y), (x + tw + 60 * k, y + h), (x, y + h)], fill=OR)
    d.text((x + 38 * k, y + h / 2), C["series"], font=font(s), fill=WH, anchor="lm")
    d.text((x + tw + 100 * k, y + h / 2), C["date"], font=font(34 * k), fill=(190, 192, 200), anchor="lm"); y += h + 46 * k
    for t, col in zip(C["hook"], (WH, OR) if len(C["hook"]) > 1 else (WH,)):
        s = mx
        while font(s).getlength(t) > w: s -= 2
        b = font(s).getbbox(t); d.text((x - b[0], y - b[1]), t, font=font(s), fill=col, stroke_width=6, stroke_fill=BG); y += b[3] - b[1] + 48 * k
for name in sys.argv[2:] or [C["photo"]]:
    tag = "" if len(sys.argv) < 3 else f"_{name}"
    im = base(1920, 1080); x = 840; slant(im, photo(name, 1080, 1080), (x, 0), [(x + 190, 0), (1920, 0), (1920, 1080), (x, 1080)])
    d = ImageDraw.Draw(im); d.polygon([(x + 172, 0), (x + 196, 0), (x + 6, 1080), (x - 18, 1080)], fill=OR)
    words(d, 80, 270, 760, 1.0, 270); im.save(OUT / f"封面_横版16x9{tag}.jpg", quality=95)
    for nm, H, ph, k, mx in (("竖版9x16", 1920, 1010, 1.05, 264), ("3x4", 1440, 760, .78, 190)):
        im = base(1080, H); slant(im, photo(name, 1080, ph), (0, 0), [(0, 0), (1080, 0), (1080, ph - 90), (0, ph)])
        d = ImageDraw.Draw(im); d.polygon([(0, ph - 10), (1080, ph - 100), (1080, ph - 78), (0, ph + 12)], fill=OR)
        words(d, 60, ph + 50 * k, 950, k, mx); im.save(OUT / f"封面_{nm}{tag}.jpg", quality=95)
    # 横 4:3（B站首页推荐封面）：照片在上，钩子一行在下；photos.json 可用 box_43 单独给裁剪框
    META[name] = dict(META[name], box_wide=META[name].get("box_43", META[name]["box"]))
    im = base(1440, 1080); ph = 690; slant(im, photo(name, 1440, ph), (0, 0), [(0, 0), (1440, 0), (1440, ph - 70), (0, ph)])
    d = ImageDraw.Draw(im); d.polygon([(0, ph - 10), (1440, ph - 80), (1440, ph - 58), (0, ph + 12)], fill=OR)
    s = 200; tot = "".join(C["hook"])
    while font(s).getlength(tot) > 1320: s -= 2
    k = .95; b = 74 * k; tw = font(b).getlength(C["series"]); y = ph + 42
    d.polygon([(78, y), (60 + tw + 74, y), (60 + tw + 57, y + b * 1.5), (60, y + b * 1.5)], fill=OR)
    d.text((97, y + b * .75), C["series"], font=font(b), fill=WH, anchor="lm"); d.text((60 + tw + 100, y + b * .75), C["date"], font=font(38), fill=(190, 192, 200), anchor="lm")
    x = 60
    for t, col in zip(C["hook"], (WH, OR)): d.text((x, y + b * 1.5 + 22 + s * .5), t, font=font(s), fill=col, anchor="lm"); x += font(s).getlength(t)
    im.save(OUT / f"封面_横版4x3{tag}.jpg", quality=95)
