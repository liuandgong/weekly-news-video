#!/usr/bin/env python3
"""本期稿子 + 分镜。改完在期目录里运行：python3 -I episode.py → lines.json + plan.json + 口播稿.md
顺序就是播出顺序；条目 id 用短英文（不带下划线），每句 id = 条目_序号。"""
import json, pathlib
EP = pathlib.Path(__file__).resolve().parent
TITLE, RANGE = "__TITLE__", "__RANGE__"
TAGLINE = "三分钟带你看完"
ITEMS = [                       # (id, 画面标题：不超过 9 字最好)
    # ("mas", "玛莎拉蒂牵手华为"),
    ("next", "接下来看什么"),
    ("sum", "本周总结"),          # 不编号
]
LINES, SHOTS = [], {}

def add(id, text, shots, say=None, sub=None):
    """text 口播文字；say 只在读音要调整时写（如 F S D）；sub 用 | 手动断字幕，文字必须和 text 一样。"""
    it = id.split("_")[0]
    l = {"id": id, "item": it, "title": dict(ITEMS)[it], "text": text, "say": say or text}
    if sub: l["sub"] = sub
    LINES.append(l); SHOTS[id] = shots

def v(ref, hl=None, crop=None, **k):
    """视频镜头。ref='条目/文件.mp4@起始秒'；hl=[小字, 大字]；crop=[x0,y0,x1,y1] 裁掉台标和原字幕；w=时长权重；fit=True 完整显示；hook=True 开场大标题。"""
    return {"vid": ref, **({"hl": hl} if hl else {}), **({"crop": crop} if crop else {}), **k}

def im(ref, hl=None, **k):
    """图片镜头。ref='条目/缩略图编号'；pan=True 长图从上往下滑；fit=True 完整显示。"""
    return {"img": ref, **({"hl": hl} if hl else {}), **k}

def card(title, rows, bg, **k):
    """信息卡：rows=[[左, 右], …] 最多 5 行；bg='条目/编号' 当模糊背景。"""
    return {"card": {"title": title, "rows": rows}, "bg": bg, **k}

# ---------- 稿子和分镜（开场固定用 3 个最有冲击力的视频镜头，挂 hook=True） ----------
# add("mas_0", f"{TITLE}，三分钟带你看完。", [v("mas/a.mp4@2", hook=True), v("cab/b.mp4@40", hook=True), v("exp/c.mp4@8", hook=True)])
# add("mas_1", "……", [v("mas/a.mp4@6", ["玛莎拉蒂", "牵手华为"]), im("mas/00")])
# add("sum_4", f"这就是{TITLE}，我们下周见。", [v("mas/a.mp4@20")])

(EP / "lines.json").write_text(json.dumps(LINES, ensure_ascii=False, indent=1))
(EP / "plan.json").write_text(json.dumps({"title": TITLE, "range": RANGE, "tagline": TAGLINE, "items": dict(ITEMS), "nonum": ["sum"], "shots": SHOTS}, ensure_ascii=False, indent=1))
news = {n["id"]: n for n in json.loads((EP / "news.json").read_text())["items"]}
md = [f"# {TITLE}（{RANGE}）｜口播稿\n"]
for k, (it, t) in enumerate(ITEMS, 1):
    md.append(f"**{k:02d} {t}**\n" + "".join(l["text"] for l in LINES if l["item"] == it) + "\n")
md.append("\n## 来源（只留在本地核对，不上画面）\n" + "\n".join(f"- {n['title']}（{n['date']}）：" + " ".join(n["sources"]) for n in news.values()))
(EP / "口播稿.md").write_text("\n".join(md))
print(f"✓ {len(LINES)} 句，{len(ITEMS)} 条")
