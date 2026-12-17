#!/usr/bin/env python3
"""横屏（B站）分镜：稿子和配音沿用竖屏版，只换镜头。先跑完 episode.py，再复制成 期目录/episode_h.py 来改。
python3 -I episode_h.py → plan_h.json"""
import json, pathlib
EP = pathlib.Path(__file__).resolve().parent; P = json.loads((EP / "plan.json").read_text()); S = {}

def v(ref, crop=None, hl=None, **k):
    """视频镜头，参数同 episode.py。裁剪后最好是 16:9；比 1.6 窄的会完整显示、两边虚化。"""
    return {"vid": ref, **({"crop": crop} if crop else {}), **({"hl": hl} if hl else {}), **k}

def im(ref, crop=None, hl=None, **k):
    return {"img": ref, **({"crop": crop} if crop else {}), **({"hl": hl} if hl else {}), **k}

def pair(*a, hl=None, **k):
    """两张竖图并排：pair(["next/12", [0,0,1,.64]], ["next/00", [0,0,1,.64]])"""
    return {"pair": [list(x) for x in a], **({"hl": hl} if hl else {}), **k}

# ---------- 每句口播的镜头，句子 id 和 episode.py 一样 ----------
# S["mas_0"] = [v("mas/a.mp4@1", [0,.12,1,.44], hook=True), v("cab/b.mp4@40", hook=True)]
# S["mas_1"] = [v("mas/a.mp4@8", hl=["玛莎拉蒂", "牵手华为"]), im("mas/03", w=1.2)]
# S["sum_3"] = [dict(P["shots"]["sum_3"][0], bg="mas/02")]          # 信息卡直接沿用竖屏版

assert set(S) == set(P["shots"]), set(S) ^ set(P["shots"])
(EP / "plan_h.json").write_text(json.dumps(dict(P, shots=S), ensure_ascii=False, indent=1)); print("✓", sum(map(len, S.values())), "个镜头")
