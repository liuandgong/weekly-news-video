#!/usr/bin/env python3
"""从新闻原文页面抓配图。
用法：python3 -I grab_images.py 素材目录 条目号 URL [URL ...]
图片存到 素材目录/条目号/，过滤掉短边 < 480 像素的小图、图标和广告，
出处记在 素材目录/条目号/manifest.json（每张图 → 来源页面 + 原图地址）。
"""
import sys, re, json, hashlib, pathlib, subprocess, urllib.request, urllib.parse, html

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
SKIP = re.compile(r"logo|icon|avatar|sprite|qrcode|erweima|banner|ad[_-]|/ad/|emoji|blank|loading|placeholder|\.svg|\.gif", re.I)


def get(url, referer=None, timeout=25):
    h = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}
    if referer:
        h["Referer"] = referer
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
        return r.read(), r.headers.get("Content-Type", "")


def image_urls(page_url, text):
    found = []
    og = re.findall(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\']([^"\']+)', text, re.I)
    found += og
    for m in re.finditer(r'<img\b[^>]*>', text, re.I):
        tag = m.group(0)
        for attr in ("data-original", "data-src", "data-lazy-src", "data-actualsrc", "src"):
            a = re.search(attr + r'\s*=\s*["\']([^"\']+)', tag, re.I)
            if a and not a.group(1).startswith("data:"):
                found.append(a.group(1))
                break
        ss = re.search(r'srcset\s*=\s*["\']([^"\']+)', tag, re.I)
        if ss:  # 取 srcset 里最大的那张
            found.append(ss.group(1).split(",")[-1].strip().split(" ")[0])
    out, seen = [], set()
    for u in found:
        u = html.unescape(u.strip())
        if u.startswith("//"):
            u = "https:" + u
        u = urllib.parse.urljoin(page_url, u)
        if SKIP.search(u) or u in seen:
            continue
        seen.add(u)
        out.append(u)
    return out


def size_of(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        w, h = p.stdout.strip().split(",")[:2]
        return int(w), int(h)
    except ValueError:
        return 0, 0


def main():
    root, item, pages = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
    d = root / item
    d.mkdir(parents=True, exist_ok=True)
    mf = d / "manifest.json"
    manifest = json.loads(mf.read_text()) if mf.exists() else {}
    known = {v["image"] for v in manifest.values()}
    for page in pages:
        try:
            raw, _ = get(page)
        except Exception as e:
            print(f"✗ 页面打不开 {page}: {e}")
            continue
        text = raw.decode("utf-8", "replace")
        urls = image_urls(page, text)
        kept = 0
        for u in urls:
            if u in known:
                continue
            try:
                data, ctype = get(u, referer=page)
            except Exception:
                continue
            if len(data) < 30_000:
                continue
            ext = {"image/png": ".png", "image/webp": ".webp", "image/avif": ".avif"}.get(ctype.split(";")[0], ".jpg")
            name = hashlib.md5(data).hexdigest()[:10] + ext
            f = d / name
            if f.exists():
                continue
            f.write_bytes(data)
            w, h = size_of(f)
            if min(w, h) < 480:
                f.unlink()
                continue
            manifest[name] = {"page": page, "image": u, "w": w, "h": h}
            known.add(u)
            kept += 1
        print(f"✓ {item} {page}  候选 {len(urls)}，保留 {kept}")
    mf.write_text(json.dumps(manifest, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
