#!/usr/bin/env python3
"""出片检查。
渲染前：python -I check.py pre 期目录     （配音生成之后跑；✗ 必须改，! 看一眼再决定）
渲染后：python -I check.py post 期目录    （时长、响度 + review/final_*.jpg 抽帧表，要打开看）"""
import sys, json, re, pathlib, subprocess, statistics
from datetime import date
mode, EP = sys.argv[1], pathlib.Path(sys.argv[2]).resolve(); bad = 0
def X(m): global bad; bad += 1; print("✗", m)
def W(m): print("!", m)
def probe(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout or 0)
norm = lambda t: re.sub(r"[^\w.%+]", "", t).lower()
if mode == "pre":
    L, P, N = (json.loads((EP / f).read_text()) for f in ("lines.json", "plan.json", "news.json"))
    D = json.loads((EP / "voice/dur.json").read_text()); a, b = map(date.fromisoformat, N["week"])
    if a.weekday() != 0 or (b - a).days != 6: X(f"日期范围不是周一到周日：{a}–{b}")
    if P["range"] != f"{a.month}.{a.day}–{b.month}.{b.day}": X(f"画面日期 {P['range']} 和 news.json 的周不一致")
    news = {n["id"]: n for n in N["items"]}
    for it in P["items"]:
        if it in P.get("nonum", []): continue
        n = news.get(it)
        if not n: X(f"{it} 没登记在 news.json"); continue
        if not a <= date.fromisoformat(n["date"]) <= b: X(f"{it} 发生在 {n['date']}，不在本周（北京时间）")
        if not n.get("sources"): X(f"{it} 没有来源链接")
    if N["hook_item"] not in news: X("news.json 没写 hook_item（封面钩子对应哪条新闻）")
    elif N["hook_item"] != list(P["items"])[0]: W("封面钩子不是第一条新闻，确认是不是故意的")
    if "next" in P["items"] or any(w in t for t in P["items"].values() for w in ("接下来看什么", "下期预告", "下周看点")): X("不要“接下来看什么”或下期预告")
    if "sum" not in P["items"]: X("结尾没有“本周总结”")
    txt = json.dumps([P, [l["text"] for l in L]], ensure_ascii=False)
    for w in ("图源", "来源：", "资料图", "资料视频", "上热搜"):
        if w in txt: X(f"出现禁用字样“{w}”")
    ids = [l["id"] for l in L]
    if len(set(ids)) != len(ids): X("lines.json 有重复 id")
    vid = tot = 0; lens = []; used = {}
    for l in L:
        i = l["id"]
        if i not in D or not (EP / "voice" / f"{i}.wav").exists(): X(f"{i} 没有配音"); continue
        if l.get("sub") and norm(l["sub"]) != norm(l["text"]): X(f"{i} 字幕和口播文字不一致：{l['sub']}")
        sh = P["shots"].get(i)
        if not sh: X(f"{i} 没有镜头"); continue
        tw = sum(s.get("w", 1) for s in sh)
        cur_it = l["item"]
        for s in sh:
            allow_cross = (cur_it in P.get("nonum", [])) or bool(s.get("hook"))
            d = D[i] * s.get("w", 1) / tw; tot += d; lens.append(d)
            if d > 5.5: W(f"{i} 有个镜头 {d:.1f} 秒，偏长")
            if d < .7: W(f"{i} 有个镜头 {d:.1f} 秒，太短看不清")
            if s.get("hl") and len(s["hl"][1]) > 11: W(f"{i} 花字太长：{s['hl'][1]}")
            if "vid" in s:
                vid += d; f, _, ss = s["vid"].partition("@"); p = EP / "videos" / f; used[s["vid"]] = used.get(s["vid"], 0) + 1
                ref_it = f.split("/")[0]
                if not allow_cross and ref_it != cur_it: X(f"{i} 串用了别的条目素材：{s['vid']}（当前条目是 {cur_it}）")
                if not p.exists(): X(f"{i} 找不到视频 {f}")
                elif float(ss or 0) + d + .4 > probe(p): X(f"{i} 视频不够长：{s['vid']} 需要 {d:.1f} 秒")
            for k in ("img", "bg"):
                if k in s:
                    it, idx = s[k].split("/"); t = EP / "review" / f"{it}.txt"
                    if not allow_cross and it != cur_it: X(f"{i} 串用了别的条目素材：{s[k]}（当前条目是 {cur_it}）")
                    if not t.exists() or not re.search(rf"^{idx} ", t.read_text(), re.M): X(f"{i} 找不到图片 {s[k]}（先跑 contact.py）")
    for k, c in used.items():
        if c > 1: W(f"同一段视频用了 {c} 次：{k}")
    V = sum(D[i] for i in ids if i in D); C = sum(len(re.findall(r"[一-鿿A-Za-z0-9]", l["text"])) for l in L)
    print(f"\n{len(L)} 句 {C} 字 | 配音 {V:.0f} 秒 | {C / max(V, 1) * 60:.0f} 字/分 | 镜头 {len(lens)} 个，中位 {statistics.median(lens or [0]):.1f} 秒 | 视频占 {vid / max(tot, 1):.0%}")
    if not 130 <= V <= 175: W("配音总长不在 130–175 秒，成片可能不到或超过三分钟")
    if vid / max(tot, 1) < .4: W("视频占比低于 40%，不能全是图片")
    print("✗ %d 处要改" % bad if bad else "✓ 可以渲染"); sys.exit(bool(bad))
else:
    f = EP / "out/final.mp4"; print(f"时长 {probe(f):.1f} 秒")
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    print(re.sub(r"\s+", " ", e[e.rindex("Summary:"):]), "\n（目标约 -16 到 -14 LUFS，峰值低于 -1 dBFS）")
    for p in (EP / "review").glob("final_*.jpg"): p.unlink()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vf", "fps=1/1.2,scale=216:-1,tile=10x4", str(EP / "review/final_%02d.jpg")], check=True)
    print("逐张打开看：", *sorted(str(p) for p in (EP / "review").glob("final_*.jpg")), sep="\n  ")
