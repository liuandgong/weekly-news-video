#!/usr/bin/env python3
"""无头浏览器打开新闻页 → 记录页面加载的视频地址 → 立即下载（签名地址会过期）。
用法：python3 -I sniff_grab.py 视频目录 条目号 URL [URL ...]
存到 视频目录/条目号/v_xxx.mp4，出处记在 videos.json；skip_common.txt 里的通用视频跳过。
"""
import sys, json, hashlib, pathlib, subprocess, re

HERE = pathlib.Path(__file__).resolve().parent
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
MAX_SEC = 90
JUNK = re.compile(r"taboola|gvt1\.com|amagi\.tv|gliastudios\.com/ad|black-millisecond|auto_common_event|/ad[s]?/|advert|preroll|logo|loading", re.I)


def probe(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True)
    try:
        d = json.loads(p.stdout); s = d["streams"][0]
        return s["width"], s["height"], float(d["format"]["duration"])
    except Exception:
        return 0, 0, 0


root, item, pages = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
d = root / item; d.mkdir(parents=True, exist_ok=True)
mf = d / "videos.json"
manifest = json.loads(mf.read_text()) if mf.exists() else {}
common = set((HERE / "skip_common.txt").read_text().split()) if (HERE / "skip_common.txt").exists() else set()
have = {v["video"].split("?")[0] for v in manifest.values()}
out = ""
for pg in pages:                     # 一页一页来：某页卡住不影响其他页
    try:
        r = subprocess.run(["node", str(HERE / "sniff_videos.cjs"), pg], capture_output=True, text=True, timeout=150); out += r.stdout
        if r.returncode: print("✗ 浏览器出错：", r.stderr.strip()[:500], flush=True)
    except subprocess.TimeoutExpired:
        print("✗ 超时", pg, flush=True)
for line in out.splitlines():
    parts = line.split("\t")
    if len(parts) < 2 or parts[1].startswith(("ERROR", "blob:")):
        if len(parts) > 1 and parts[1].startswith("ERROR"):
            print("✗", parts[0], parts[1])
        continue
    page, url = parts[0], parts[1]
    key = url.split("?")[0]
    if JUNK.search(url) or url in common or key in common or key in have:
        continue
    if "/out/v1/" in url and ".m3u8" not in url and ".mp4" not in url:
        continue  # HLS 分片
    name = "v_" + hashlib.md5(key.encode()).hexdigest()[:10] + ".mp4"
    f = d / name
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-user_agent", UA, "-headers", f"Referer: {page}\r\n", "-t", str(MAX_SEC),
           "-i", url, "-map", "0:v:0", "-map", "0:a:0?", "-vf", "scale='min(1920,iw)':-2", "-c:v", "libx264",
           "-preset", "veryfast", "-crf", "20", "-c:a", "aac", str(f)]
    try:
        subprocess.run(cmd, check=True, timeout=600)
    except Exception as e:
        print("  ✗ 下载失败", url[:100]); f.unlink(missing_ok=True); continue
    w, h, dur = probe(f)
    if dur < 2 or min(w, h) < 360:
        f.unlink(missing_ok=True); continue
    manifest[name] = {"page": page, "video": url, "w": w, "h": h, "dur": round(dur, 1)}
    have.add(key)
    print(f"  ✓ {item} {name} {w}x{h} {dur:.0f}s  {url[:90]}", flush=True)
mf.write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
