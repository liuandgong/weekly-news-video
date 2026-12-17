#!/usr/bin/env python3
"""一周XX大事 · 竖屏合成器（画面不放品牌名、不放图片/资料来源；出处只留在本地 manifest 和口播稿）
输入（期目录里）：lines.json（逐句稿）、voice/*.wav + dur.json（配音）、plan.json（分镜）、assets/<条目>/（新闻图片 + manifest.json）
输出：期目录/out/ 下的 voice.wav、bgm.wav、video.mp4（无声）和最终成片。
用法：python -I render.py 期目录 [--preview 秒数] [--landscape]
--landscape：1920×1080 横屏（B站），素材铺满全屏、少放字；分镜用 plan_h.json；输出 final_h.mp4，不动竖屏 final.mp4
"""
import sys, json, re, pathlib, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

EP = pathlib.Path(sys.argv[1]).resolve()
PREVIEW = float(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
OUT = EP / "out"; OUT.mkdir(exist_ok=True)
TOOLS = pathlib.Path(__file__).resolve().parent

LAND = "--landscape" in sys.argv
W, H, FPS = (1920, 1080, 30) if LAND else (1080, 1920, 30)
SFX = "_h" if LAND else ""
ORANGE = (254, 88, 44)
BG = (13, 14, 19)
# 1080×1920 抖音竖屏。素材可铺满宽度，文字避开导航、右侧操作栏和底部评论。
PANEL = (0, 0, W, H) if LAND else (0, (H - 810) // 2, W, 810)   # x, y, w, h（横屏素材铺满全屏）
LEFT, RIGHT = 100, 912
TEXT_WIDTH = RIGHT - LEFT
TEXT_CENTER = (LEFT + RIGHT) // 2
TAG_Y, HEAD_CENTER, PROGRESS_Y = 252, 353, 407
HIGHLIGHT_CENTER = 493
SUB_CENTER = 1220
CARD_HEIGHT = 600
SUB_Y = 978                          # 横屏字幕位置
LABEL_SEC = 2.4                      # 横屏：每条开头左下角的小标题显示几秒
GAP, ITEM_GAP, LEAD, ENDCARD = 0.10, 0.22, 0.15, 3.2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import font_file
_fc = {}


def font(size, bold=True):
    k = (size, bold)
    if k not in _fc:
        _fc[k] = (lambda f: ImageFont.truetype(f[0], size, index=f[1]))(font_file("bold" if bold else "regular"))
    return _fc[k]


# ---------- 时间轴 ----------
lines = json.loads((EP / "lines.json").read_text())
dur = json.loads((EP / "voice" / "dur.json").read_text())
plan = json.loads((EP / ("plan_h.json" if LAND else "plan.json")).read_text())
items = list(plan["items"].keys())
t = LEAD
prev_item = None
for L in lines:
    if prev_item and L["item"] != prev_item:
        t += ITEM_GAP - GAP
    L["start"], L["end"] = t, t + dur[L["id"]]
    t = L["end"] + GAP
    prev_item = L["item"]
END_START = lines[-1]["end"] + 0.6
TOTAL = END_START + ENDCARD
if PREVIEW:
    TOTAL = min(TOTAL, PREVIEW)
NF = int(TOTAL * FPS)
print(f"时长 {TOTAL:.1f}s，{NF} 帧")


# ---------- 字幕切分 ----------
def weight(ch):
    if ch.isdigit():
        return 1.1
    if ch in "%":
        return 3
    if ch in ".":
        return 0.8
    if ch.isascii() and ch.isalpha():
        return 0.55
    if ch in " ，。；、：“”":
        return 0.3
    return 1.0


def chunks(text):
    parts = [p for p in re.split(r"[，。；、：！？]", text) if p.strip()]
    merged = []
    for p in parts:
        if merged and (len(merged[-1]) < 5 or len(p) < 4) and len(merged[-1]) + len(p) <= 16:
            merged[-1] += " " + p
        else:
            merged.append(p)
    out = []
    for p in merged:
        while dwidth(p) > 16:
            cut = best_cut(p)
            out.append(p[:cut]); p = p[cut:]
        out.append(p)
    return out


def dwidth(p):
    return sum(0.55 if (c.isascii() and c != " ") else (0.3 if c == " " else 1) for c in p)


def best_cut(p):
    """在中间附近找断点：不拆英文单词/数字，优先断在“的了和是在，”后面。"""
    mid = dwidth(p) / 2
    best, score = len(p) // 2, 1e9
    acc = 0
    for i in range(1, len(p)):
        acc += dwidth(p[i - 1])
        a, b = p[i - 1], p[i]
        if (a.isascii() and a.isalnum() or a in ".%") and (b.isascii() and b.isalnum() or b in ".%"):
            continue
        if b in "万亿%年月日号辆元km":
            continue
        sc = abs(acc - mid) - (2.5 if a in "的了和是在把将就都还也" or a == " " else 0)
        if sc < score:
            best, score = i, sc
    return best


subs = []
for L in lines:
    cs = [re.sub(r"[，。；：]+", " ", c).strip() for c in L["sub"].split("|")] if L.get("sub") else chunks(L["text"])
    ws = [sum(weight(c) for c in x) for x in cs]
    tot = sum(ws)
    t0 = L["start"]
    for c, w_ in zip(cs, ws):
        d = (L["end"] - L["start"]) * w_ / tot
        subs.append((t0, t0 + d, c.strip()))
        t0 += d


# ---------- 镜头表 ----------
def asset(ref):
    item, idx = ref.split("/")
    d = EP / "assets" / item
    files = (EP / "review" / f"{item}.txt").read_text().split("\n")
    name = [l.split(" ", 1)[1] for l in files if l.startswith(idx + " ")][0]
    return d / name


shots = []
for L in lines:
    spec = plan["shots"][L["id"]]
    tw = sum(s.get("w", 1) for s in spec)      # w：镜头时长权重，默认平分
    a = L["start"]
    for s in spec:
        b = a + (L["end"] - L["start"]) * s.get("w", 1) / tw
        shots.append(dict(s, t0=a, t1=b, item=L["item"], line=L["id"]))
        a = b
# 镜头首尾相接，覆盖句间空隙
for i in range(len(shots) - 1):
    shots[i]["t1"] = shots[i + 1]["t0"]
shots[0]["t0"] = 0
shots[-1]["t1"] = END_START


# ---------- 视频镜头 ----------
# 写法：{"vid": "条目/文件.mp4@起始秒", "crop": [x0,y0,x1,y1]（0–1，先裁掉原片字幕条）, "fit": 完整显示}
class Clip:
    """按需从 ffmpeg 读帧，原声不用；素材短于镜头时停在最后一帧。"""
    def __init__(self, s):
        ref, _, ss = s["vid"].partition("@")
        x, y, w, h = PANEL
        self.w, self.h = w, h
        self.n, self.frame = -1, None
        x0, y0, x1, y1 = s.get("crop", [0, 0, 1, 1])
        vf = f"crop=iw*{x1-x0:.4f}:ih*{y1-y0:.4f}:iw*{x0:.4f}:ih*{y0:.4f}:exact=1,"
        fit = s.get("fit")
        if LAND and not fit:
            a, b = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                            "-of", "csv=p=0", str(EP / "videos" / ref)], capture_output=True, text=True).stdout.strip().split(",")[:2])
            fit = a * (x1 - x0) / (b * (y1 - y0)) < 1.6
        if fit:
            vf += (f"split[a][b];[a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},gblur=sigma=24,eq=brightness=-0.25[c];"
                   f"[b]scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos[d];[c][d]overlay=(W-w)/2:(H-h)/2,")
        else:
            vf += f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},"
        vf += f"fps={FPS},setsar=1"
        path = EP / "videos" / ref
        assert path.exists(), path
        self.ref = ref
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", ss or "0", "-i", str(path), "-an", "-t",
                                   f"{s['t1'] - s['t0'] + 0.5:.2f}", "-filter_complex", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def at(self, k):
        while self.n < k and self.p:
            raw = self.p.stdout.read(self.w * self.h * 3)
            if len(raw) < self.w * self.h * 3:
                if self.frame is None:
                    raise RuntimeError(f"视频读不到画面：{self.ref}")
                print(f"  ! 素材不够长，停在末帧：{self.ref} 第 {self.n} 帧")
                self.close(); break
            self.frame = Image.frombytes("RGB", (self.w, self.h), raw); self.n += 1
        return self.frame

    def close(self):
        if self.p:
            self.p.stdout.close(); self.p.terminate(); self.p.wait(); self.p = None


# ---------- 绘图小工具 ----------
def text_layer(txt, size, fill=(255, 255, 255), stroke=0, stroke_fill=(0, 0, 0), bold=True):
    f = font(size, bold)
    l, tp, r, bt = f.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 4, bt - tp + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - tp), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return im


def cover(img, w, h):
    r = max(w / img.width, h / img.height)
    im = img.resize((max(w, int(img.width * r + 0.5)), max(h, int(img.height * r + 0.5))), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def blurred_bg(img):
    small = cover(img, *((480, 270) if LAND else (270, 480))).filter(ImageFilter.GaussianBlur(14))
    bg = small.resize((W, H), Image.BILINEAR)
    return Image.blend(bg, Image.new("RGB", (W, H), BG), 0.62)


def rounded(size, r, fill):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=fill)
    return im


def fit_text(txt, size, width, *a):
    """字太长就缩小，直到放得下。"""
    while font(size).getlength(txt) > width:
        size -= 2
    return text_layer(txt, size, *a)


def hl_layer_land(l1, l2):
    """横屏：左下角一小块，不占画面中间。"""
    a, b = text_layer(l1, 40, (255, 255, 255), 5, (0, 0, 0)), fit_text(l2, 72, 760, (255, 255, 255))
    pad = 26
    box = rounded((b.width + pad * 2, b.height + pad + 8), 18, ORANGE + (255,))
    box.alpha_composite(b, (pad, pad // 2 + 4))
    im = Image.new("RGBA", (max(a.width, box.width), a.height + 14 + box.height), (0, 0, 0, 0))
    im.alpha_composite(a, (0, 0))
    im.alpha_composite(box, (0, a.height + 14))
    return im


def fit_layer(layer, width, height):
    scale = min(1, width / layer.width, height / layer.height)
    if scale == 1:
        return layer
    return layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.LANCZOS)


def hl_layer(l1, l2):
    if LAND:
        return hl_layer_land(l1, l2)
    # 单行花字放在进度条下，给画面下方的字幕留出独立空间。
    a = text_layer(l1, 36, stroke=2)
    b = text_layer(l2, 52)
    box = rounded((b.width + 40, b.height + 20), 14, ORANGE + (255,))
    box.alpha_composite(b, (20, 10))
    im = Image.new("RGBA", (a.width + 22 + box.width, max(a.height, box.height)))
    im.alpha_composite(a, (0, (im.height - a.height) // 2))
    im.alpha_composite(box, (a.width + 22, (im.height - box.height) // 2))
    return fit_layer(im, TEXT_WIDTH, 84)


def card_layer_land(card):
    w, h = 1180, 860
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im.alpha_composite(rounded((w - 80, h - 60), 36, (13, 14, 19, 225)), (40, 30))
    d = ImageDraw.Draw(im)
    tl = text_layer(card["title"], 64, ORANGE)
    im.alpha_composite(tl, ((w - tl.width) // 2, 90))
    d.line((w / 2 - 60, 90 + tl.height + 22, w / 2 + 60, 90 + tl.height + 22), fill=ORANGE, width=6)
    top = 90 + tl.height + 70
    if "bars" in card:
        mx = max(v for _, v in card["bars"])
        rowh = (h - top - 110) / len(card["bars"])
        for i, (lab, v) in enumerate(card["bars"]):
            cy = top + i * rowh + rowh / 2
            lt = text_layer(lab, 44)
            im.alpha_composite(lt, (110, int(cy - lt.height / 2)))
            bw = int(560 * v / mx)
            d.rounded_rectangle((330, cy - 22, 330 + bw, cy + 22), 10, fill=ORANGE)
            vt = text_layer(f"{v}%", 44, ORANGE)
            im.alpha_composite(vt, (330 + bw + 20, int(cy - vt.height / 2)))
        if card.get("note"):
            nt = text_layer(card["note"], 30, (170, 170, 180), bold=False)
            im.alpha_composite(nt, ((w - nt.width) // 2, h - 95))
    else:
        rows = card["rows"]
        rowh = min(130, (h - top - 70) / len(rows))
        for i, (lab, val) in enumerate(rows):
            cy = top + i * rowh + rowh / 2
            if val:
                lt = text_layer(lab, 52)
                vt = text_layer(val, 58, ORANGE)
                im.alpha_composite(lt, (120, int(cy - lt.height / 2)))
                im.alpha_composite(vt, (w - 120 - vt.width, int(cy - vt.height / 2)))
                if i < len(rows) - 1:
                    d.line((120, cy + rowh / 2, w - 120, cy + rowh / 2), fill=(60, 62, 70), width=2)
            else:
                lt = text_layer(lab, 60)
                im.alpha_composite(lt, ((w - lt.width) // 2, int(cy - lt.height / 2)))
    return im


def card_layer(card):
    if LAND:
        return card_layer_land(card)
    # 信息卡和字幕各占独立高度。最多五行，额外预留入场动画的 40 px。
    w, h = TEXT_WIDTH, CARD_HEIGHT
    im = rounded((w, h), 32, (13, 14, 19, 230))
    d = ImageDraw.Draw(im)
    pad = 32
    inner = w - pad * 2
    tl = fit_layer(text_layer(card["title"], 54, ORANGE), inner, 62)
    im.alpha_composite(tl, ((w - tl.width) // 2, 32))
    d.line((w // 2 - 52, 112, w // 2 + 52, 112), fill=ORANGE, width=5)
    top = 135
    if "bars" in card:
        mx = max(1, max(v for _, v in card["bars"]))
        rowh = (h - top - 72) / len(card["bars"])
        for i, (lab, v) in enumerate(card["bars"]):
            cy = int(top + (i + .5) * rowh)
            lt = fit_layer(text_layer(lab, 40), 180, rowh - 12)
            im.alpha_composite(lt, (pad, cy - lt.height // 2))
            bw = int(390 * v / mx)
            d.rounded_rectangle((230, cy - 16, 230 + bw, cy + 16), 8, fill=ORANGE)
            vt = fit_layer(text_layer(f"{v}%", 40, ORANGE), inner - 230 - bw, rowh - 12)
            im.alpha_composite(vt, (246 + bw, cy - vt.height // 2))
        if card.get("note"):
            nt = fit_layer(text_layer(card["note"], 30, (170, 170, 180), bold=False), inner, 40)
            im.alpha_composite(nt, ((w - nt.width) // 2, h - 56))
    else:
        rows = card["rows"]
        rowh = min(144, (h - top - 25) / len(rows))
        top += (h - top - 25 - rowh * len(rows)) / 2
        for i, (lab, val) in enumerate(rows):
            cy = int(top + (i + .5) * rowh)
            if val:
                lt = fit_layer(text_layer(lab, 46), inner * .43, rowh - 16)
                vt = fit_layer(text_layer(val, 50, ORANGE), inner - lt.width - 28, rowh - 16)
                im.alpha_composite(lt, (pad, cy - lt.height // 2))
                im.alpha_composite(vt, (w - pad - vt.width, cy - vt.height // 2))
                if i < len(rows) - 1:
                    d.line((pad, cy + rowh / 2, w - pad, cy + rowh / 2), fill=(60, 62, 70), width=2)
            else:
                lt = fit_layer(text_layer(lab, 52), inner, rowh - 16)
                im.alpha_composite(lt, ((w - lt.width) // 2, cy - lt.height // 2))
    return im


def header_layer(item):
    if LAND:                                    # 只在每条开头出现 2 秒多
        tl = fit_text(plan["items"][item], 60, 800)
        nonum = item in plan.get("nonum", [])
        nt = None if nonum else text_layer(f"{items.index(item) + 1:02d}", 60)
        nw = 0 if nonum else nt.width + 44
        im = Image.new("RGBA", (nw + tl.width + 56, 96), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, 95), 16, fill=(13, 14, 19, 215))
        if nt:
            ImageDraw.Draw(im).rounded_rectangle((0, 0, nw, 95), 16, fill=ORANGE)
            im.alpha_composite(nt, (22, (96 - nt.height) // 2))
        im.alpha_composite(tl, (nw + 26, (96 - tl.height) // 2))
        return im
    im = Image.new("RGBA", (W, PROGRESS_Y))
    tag = fit_layer(text_layer(f"{plan['title']} · {plan['range']}", 36, (220, 220, 225)), TEXT_WIDTH, 46)
    im.alpha_composite(tag, (LEFT, TAG_Y))
    nonum = plan.get("nonum", [])
    x = LEFT
    if item not in nonum:
        numbered = [i for i in items if i not in nonum]
        num = fit_layer(text_layer(f"{numbered.index(item) + 1:02d}", 100, ORANGE), 150, 94)
        of = text_layer(f"/{len(numbered):02d}", 31, (180, 180, 190))
        im.alpha_composite(num, (x, HEAD_CENTER - num.height // 2))
        x += num.width + 6
        im.alpha_composite(of, (x, HEAD_CENTER + num.height // 2 - of.height - 4))
        x += of.width + 24
    tl = text_layer(plan["items"][item], 82 if item in nonum else 65,
                    ORANGE if item in nonum else (255, 255, 255))
    tl = fit_layer(tl, RIGHT - x, 88)
    im.alpha_composite(tl, (x, HEAD_CENTER - tl.height // 2))
    return im


def progress_layer(item):
    im = Image.new("RGBA", (W, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    n, gap, x0 = len(items), 8, LEFT
    sw = (TEXT_WIDTH - gap * (n - 1)) / n
    cur = items.index(item)
    for i in range(n):
        col = ORANGE + (255,) if i == cur else ((235, 235, 240, 200) if i < cur else (255, 255, 255, 60))
        d.rounded_rectangle((x0 + i * (sw + gap), 14, x0 + i * (sw + gap) + sw, 24), 5, fill=col)
    return im


def sub_layer(txt):
    if LAND:
        return text_layer(txt, 56 if dwidth(txt) <= 15 else max(40, int(56 * 15 / dwidth(txt))), (255, 255, 255), 7, (0, 0, 0))
    sl = fit_layer(text_layer(txt, 56, stroke=3), TEXT_WIDTH - 40, 68)
    plate = rounded((sl.width + 40, sl.height + 22), 16, (8, 9, 14, 195))
    plate.alpha_composite(sl, (20, 11))
    return plate


def hook_layer():
    pad = 40
    if LAND:                                    # 参考栏目的做法：右下角小角标
        big = text_layer(plan["title"], 64)
        box = rounded((big.width + 64, big.height + 44), 18, ORANGE + (255,))
        box.alpha_composite(big, (32, 20))
        return box
    big = fit_text(plan["title"], 104, 900)
    box = rounded((big.width + pad * 2, big.height + 50), 30, ORANGE + (255,))
    box.alpha_composite(big, (pad, 22))
    sm = text_layer(plan.get("tagline", "三分钟带你看完"), 50, (255, 255, 255), 6, (0, 0, 0))
    im = Image.new("RGBA", (box.width, box.height + 30 + sm.height), (0, 0, 0, 0))
    im.alpha_composite(box, (0, 0))
    im.alpha_composite(sm, ((im.width - sm.width) // 2, box.height + 30))
    return fit_layer(im, TEXT_WIDTH, 265)


def endcard():
    im = Image.new("RGB", (W, H), BG)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    dy = lambda v: int((v - 580) * 0.86 + 230) if LAND else v
    a = text_layer(plan["title"], 120)
    if not LAND:
        a = fit_layer(a, TEXT_WIDTH - 70, 135)
    lay.alpha_composite(a, ((W - a.width) // 2, dy(580)))
    t1 = text_layer("感谢观看", 72)
    lay.alpha_composite(t1, ((W - t1.width) // 2, dy(860)))
    d.line((W / 2 - 90, dy(980), W / 2 + 90, dy(980)), fill=ORANGE, width=6)
    parts = [("关注我", ORANGE), ("，每周更新", (255, 255, 255))]
    ls = [text_layer(p, 46, c) for p, c in parts]
    x = (W - sum(l.width for l in ls)) // 2
    for l in ls:
        lay.alpha_composite(l, (x, dy(1030))); x += l.width
    labels = ["点赞", "投币", "收藏"] if LAND else ["点赞", "收藏", "转发"]
    bw, gap = 190, 40
    x = (W - (bw * 3 + gap * 2)) // 2
    for lab in labels:
        b = rounded((bw, 84), 42, (245, 245, 245, 255))
        tl = text_layer(lab, 40, (30, 30, 30))
        b.alpha_composite(tl, ((bw - tl.width) // 2, (84 - tl.height) // 2 - 4))
        lay.alpha_composite(b, (x, dy(1160))); x += bw + gap
    im.paste(lay, (0, 0), lay)
    return im


# ---------- 预计算每个镜头 ----------
print("准备镜头…")
for s in shots:
    if "pair" in s:                                        # 横屏：两张竖图并排，中间留缝
        ims = []
        for ref, (x0, y0, x1, y1) in s["pair"]:
            q = Image.open(asset(ref)).convert("RGB")
            q = q.crop((int(q.width * x0), int(q.height * y0), int(q.width * x1), int(q.height * y1)))
            ims.append(q.resize((round(q.width * H / q.height), H), Image.LANCZOS))
        s["image"] = Image.new("RGB", (sum(q.width for q in ims) + 16 * (len(ims) - 1), H), BG); xx = 0
        for q in ims: s["image"].paste(q, (xx, 0)); xx += q.width + 16
    if "img" in s:
        path = asset(s["img"])
        s["image"] = Image.open(path).convert("RGB")
        if s.get("crop"):                                  # 图片也能裁：竖图要指定，不然默认居中会切掉头
            x0, y0, x1, y1 = s["crop"]; iw, ih = s["image"].size
            s["image"] = s["image"].crop((int(iw * x0), int(ih * y0), int(iw * x1), int(ih * y1)))
    if LAND and s.get("image") and not s.get("pan") and s["image"].width / s["image"].height < 1.45:
        s["fit"] = True                                    # 太窄的图完整显示，两边模糊
    if "vid" in s:
        c = Clip(s); s["image"] = c.at(0); c.close()      # 首帧做模糊背景，正式播放时再开
    if "bg" in s:
        path = asset(s["bg"])
        s["bgimg"] = Image.open(path).convert("RGB")
    base = s.get("image") or s.get("bgimg")
    s["bgframe"] = blurred_bg(base) if base else Image.new("RGB", (W, H), BG)
    if "card" in s:
        s["cardlayer"] = card_layer(s["card"])
        s["panelbg"] = cover(base, PANEL[2], PANEL[3]).filter(ImageFilter.GaussianBlur(8)) if base else None
    if s.get("hl"):
        s["hllayer"] = hl_layer(*s["hl"])
    if s.get("hook"):
        s["hooklayer"] = hook_layer()
headers = {it: header_layer(it) for it in items}
progress = {it: progress_layer(it) for it in items}
sublayers = [(a, b, sub_layer(txt)) for a, b, txt in subs]
END = endcard()
item_start = {}
for s in shots:                                            # 开场 hook 镜头不算，小标题从正文第一镜开始
    if not s.get("hook"):
        item_start.setdefault(s["item"], s["t0"])
for s in shots:
    item_start.setdefault(s["item"], s["t0"])
SHADE = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
for yy in range(260):
    ImageDraw.Draw(SHADE).line((0, yy, W, yy), fill=(0, 0, 0, int(150 * (yy / 260) ** 1.5)))


def ease(x):
    return 1 - (1 - min(max(x, 0), 1)) ** 3


def panel_image(s, p):
    """p: 0..1 镜头进度。普通图：缓慢推近；长图（pan）：宽度铺满，从上往下滑。"""
    x, y, w, h = PANEL
    img = s["image"]
    if s.get("pan") and img.height / img.width > h / w * 1.05:
        r = w / img.width
        sh = int(img.height * r)
        big = s.setdefault("_panbig", img.resize((w, sh), Image.LANCZOS))
        off = int((sh - h) * (0.08 + 0.84 * p))
        return big.crop((0, off, w, off + h))
    if s.get("fit"):
        if "_fit" not in s:
            m = 0 if LAND else 40
            r = min((w - m) / img.width, (h - m) / img.height)
            fim = img.resize((int(img.width * r), int(img.height * r)), Image.LANCZOS)
            base = Image.blend(cover(img, w, h).filter(ImageFilter.GaussianBlur(18)), Image.new("RGB", (w, h), BG), 0.5)
            base.paste(fim, ((w - fim.width) // 2, (h - fim.height) // 2))
            s["_fit"] = base
        z = 1.0 + 0.03 * p
        return s["_fit"].resize((int(w * z), int(h * z)), Image.BILINEAR).crop(
            (int(w * (z - 1) / 2), int(h * (z - 1) / 2), int(w * (z - 1) / 2) + w, int(h * (z - 1) / 2) + h))
    z = 1.0 + 0.07 * p
    r = max(w / img.width, h / img.height) * z
    cw, ch = w / r, h / r
    cx = img.width / 2 + (p - 0.5) * 0.04 * img.width
    cy = img.height / 2
    cx = min(max(cx, cw / 2), img.width - cw / 2)
    cy = min(max(cy, ch / 2), img.height - ch / 2)
    box = (max(0, cx - cw / 2), max(0, cy - ch / 2), min(img.width, cx + cw / 2), min(img.height, cy + ch / 2))
    return img.resize((w, h), Image.BILINEAR, box=box)


# ---------- 逐帧渲染 ----------
enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                        "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17" if LAND else "19",
                        "-pix_fmt", "yuv420p", str(OUT / f"video{SFX}.mp4")], stdin=subprocess.PIPE)
si = 0
sub_i = 0
for f in range(NF):
    t = f / FPS
    if t >= END_START:
        frame = END.copy()
        k = ease((t - END_START) / 0.35)
        if k < 1:
            frame = Image.blend(Image.new("RGB", (W, H), BG), frame, k)
        enc.stdin.write(frame.tobytes())
        continue
    while si < len(shots) - 1 and t >= shots[si]["t1"]:
        si += 1
    s = shots[si]
    p = (t - s["t0"]) / max(s["t1"] - s["t0"], 1e-3)
    frame = s["bgframe"].copy()
    x, y, w, h = PANEL
    if "card" in s:
        if s.get("panelbg"):
            frame.paste(Image.blend(s["panelbg"], Image.new("RGB", (w, h), BG), 0.35), (x, y))
        k = ease((t - s["t0"]) / 0.25)
        cl = s["cardlayer"]
        if k < 1:
            cl = cl.copy(); cl.putalpha(cl.getchannel("A").point(lambda a: int(a * k)))
        cx, cy = ((W - cl.width) // 2, y + 40) if LAND else (LEFT, y + 10)
        frame.paste(cl, (cx, cy + int((1 - k) * 40)), cl)
    else:
        if "vid" in s:
            if "_clip" not in s:
                s["_clip"] = Clip(s)
                if si and "_clip" in shots[si - 1]:
                    shots[si - 1]["_clip"].close()
            pim = s["_clip"].at(int((t - s["t0"]) * FPS + 1e-6))
        else:
            pim = panel_image(s, p)
        # 切镜头时 4 帧轻微“冲”一下
        kk = (t - s["t0"]) * FPS
        if kk < 4 and si > 0:
            z = 1.04 - 0.01 * kk
            pim = pim.resize((int(w * z), int(h * z)), Image.BILINEAR).crop(
                (int(w * (z - 1) / 2), int(h * (z - 1) / 2), int(w * (z - 1) / 2) + w, int(h * (z - 1) / 2) + h))
        frame.paste(pim, (x, y))
    if LAND:
        frame.paste(SHADE, (0, H - SHADE.height), SHADE)    # 底部轻微压暗，字幕才看得清
        it0 = item_start[s["item"]]; age = t - it0
        if not s.get("hook") and age < LABEL_SEC:
            k = min(ease(age / 0.3), min(1, (LABEL_SEC - age) / 0.25))
            hd = headers[s["item"]].copy(); hd.putalpha(hd.getchannel("A").point(lambda a: int(a * k)))
            frame.paste(hd, (80 - int((1 - ease(age / 0.3)) * 60), 830), hd)
    else:
        d = ImageDraw.Draw(frame)
        d.rectangle((0, y + h, W, y + h + 6), fill=ORANGE)
        hd = headers[s["item"]]
        frame.paste(hd, (0, 0), hd)
    if s.get("hooklayer"):
        hk = s["hooklayer"]
        k = ease((t - 0.05) / 0.3)
        sc = 0.7 + 0.3 * k
        hk2 = hk.resize((int(hk.width * sc), int(hk.height * sc)), Image.BILINEAR)
        if k < 1:
            hk2.putalpha(hk2.getchannel("A").point(lambda a: int(a * k)))
        frame.paste(hk2, (W - hk2.width - 80, 800) if LAND else (TEXT_CENTER - hk2.width // 2, y + (h - hk2.height) // 2), hk2)
    hl0 = max(s["t0"], item_start[s["item"]] + LABEL_SEC) if LAND else s["t0"]   # 横屏：小标题消失后才出花字
    if s.get("hllayer") and t >= hl0:
        hl = s["hllayer"]
        k = ease((t - hl0) / 0.22)
        sc = 0.82 + 0.18 * k
        hl2 = hl.resize((max(1, int(hl.width * sc)), max(1, int(hl.height * sc))), Image.BILINEAR) if k < 1 else hl
        if k < 1:
            hl2.putalpha(hl2.getchannel("A").point(lambda a: int(a * k)))
        frame.paste(hl2, (80, 930 - hl2.height) if LAND else (TEXT_CENTER - hl2.width // 2, HIGHLIGHT_CENTER - hl2.height // 2), hl2)
    while sub_i < len(sublayers) - 1 and t >= sublayers[sub_i][1]:
        sub_i += 1
    a, b, sl = sublayers[sub_i]
    # 竖屏开场大标题已经展示栏目名和导语，避免同一句在下方重复。横屏开场只有小角标，字幕照常显示。
    in_hook = not LAND and s.get("hook") and subs[sub_i][2] in (plan["title"], plan.get("tagline", "三分钟带你看完"))
    if a <= t < b + GAP and not in_hook:
        frame.paste(sl, ((W - sl.width) // 2, SUB_Y) if LAND else (TEXT_CENTER - sl.width // 2, SUB_CENTER - sl.height // 2), sl)
    if not LAND:
        pg = progress[s["item"]]
        frame.paste(pg, (0, PROGRESS_Y), pg)
    enc.stdin.write(frame.tobytes())
    if f % 300 == 0:
        print(f"  {t:6.1f}s / {TOTAL:.1f}s", flush=True)
enc.stdin.close(); enc.wait()

# ---------- 音频：配音 + BGM ----------
SR = 44100
voice = np.zeros(int((TOTAL + 1) * SR), dtype=np.float32)
for L in lines:
    if L["start"] >= TOTAL:
        break
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(EP / "voice" / f"{L['id']}.wav"), "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(pcm, np.float32)
    i = int(L["start"] * SR)
    a = a[: len(voice) - i]
    voice[i:i + len(a)] += a
voice = voice[: int(TOTAL * SR)]
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", str(OUT / "voice.wav")],
               input=voice.tobytes(), check=True)
bgm = OUT / "bgm.wav"
if not bgm.exists() or PREVIEW is None:
    subprocess.run([sys.executable, "-I", str(TOOLS / "bgm.py"), str(bgm), f"{TOTAL:.2f}", "120"], check=True)
final = OUT / (f"preview{SFX}.mp4" if PREVIEW else f"final{SFX}.mp4")
# 人声 -16 LUFS 左右，BGM 压到人声下面并在人声出现时自动避让；整体响度 -14 LUFS（短视频平台标准）
fc = ("[1:a]loudnorm=I=-16:TP=-2:LRA=7,asplit=2[v][sc];"
      "[2:a]atrim=0:%.2f,volume=0.22[m];"
      "[m][sc]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=350[md];"
      "[v][md]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[a]") % TOTAL
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT / f"video{SFX}.mp4"), "-i", str(OUT / "voice.wav"), "-i", str(bgm),
                "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-shortest", "-movflags", "+faststart", str(final)], check=True)
json.dump([{k: v for k, v in s.items() if k in ("line", "item", "img", "pair", "vid", "t0", "t1")} for s in shots],
          open(OUT / f"shots{SFX}.json", "w"), ensure_ascii=False, indent=1)
print("✓", final)
