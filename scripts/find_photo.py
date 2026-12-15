#!/usr/bin/env python3
"""在 Wikimedia Commons 找人物照片，只列不需要署名的（公有领域 / CC0）。
搜：python -I find_photo.py search 输出目录 "Elon Musk" ["Elon Musk 2025" …]   → sheet.jpg + list.json
取：python -I find_photo.py get 输出目录 编号 封面素材_人名目录 表情名 [x0 y0 x1 y1]   → 存原图并登记 photos.json（框默认取整宽正方形）
要求署名的照片不列出，因为画面上不放来源。遇到 429 就停，别换浏览器标识硬闯。"""
import sys, json, re, time, pathlib, urllib.request, urllib.parse
from io import BytesIO
from PIL import Image, ImageDraw
UA = {"User-Agent": "image-research-script/1.0 (generic client)"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
mode, out = sys.argv[1], pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
if mode == "search":
    seen = {}
    for q in sys.argv[3:]:
        u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(action="query", format="json", generator="search",
            gsrsearch=q + " filetype:bitmap", gsrnamespace=6, gsrlimit=40, prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth=500))
        for p in json.loads(get(u)).get("query", {}).get("pages", {}).values():
            i = p["imageinfo"][0]; lic = i["extmetadata"].get("LicenseShortName", {}).get("value", "")
            if re.search(r"public|CC0|PDM", lic, re.I) and min(i["width"], i["height"]) >= 700:
                seen[p["title"]] = dict(title=p["title"], url=i["url"], thumb=i["thumburl"], w=i["width"], h=i["height"], lic=lic, page=i["descriptionurl"])
        time.sleep(3)
    L = list(seen.values())[:40]; (out / "list.json").write_text(json.dumps(L, ensure_ascii=False, indent=1))
    if not L: sys.exit("没有免署名的照片：换英文名/别名再搜，或从新闻原文页抓图")
    S = Image.new("RGB", (8 * 260, (len(L) + 7) // 8 * 280)); d = ImageDraw.Draw(S)
    for n, v in enumerate(L):
        print(n, v["title"], v["w"], v["h"], v["lic"], v["page"])
        im = Image.open(BytesIO(get(v["thumb"]))).convert("RGB"); im.thumbnail((255, 255)); S.paste(im, (n % 8 * 260, n // 8 * 280))
        d.text((n % 8 * 260 + 5, n // 8 * 280 + 256), str(n), fill="yellow", font_size=20); time.sleep(.5)
    S.save(out / "sheet.jpg"); print("✓", out / "sheet.jpg")
else:
    v = json.loads((out / "list.json").read_text())[int(sys.argv[3])]; lib = pathlib.Path(sys.argv[4]); lib.mkdir(exist_ok=True); name = sys.argv[5]
    im = Image.open(BytesIO(get(v["url"]))).convert("RGB"); im.save(lib / f"{name}.png")
    box = [int(x) for x in sys.argv[6:10]] or ([0, 0, 1, 0] if im.height >= im.width else [(im.width - im.height) // 2, 0, (im.width + im.height) // 2, im.height])
    pj = lib / "photos.json"; M = json.loads(pj.read_text()) if pj.exists() else {}
    M[name] = {"box": box, "credit": v["lic"], "source": v["page"]}; pj.write_text(json.dumps(M, ensure_ascii=False, indent=1)); print("✓", name, im.size, box)
