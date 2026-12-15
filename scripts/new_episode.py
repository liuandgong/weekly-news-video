#!/usr/bin/env python3
"""新建一期。用法：python3 -I new_episode.py 项目目录 期目录名 栏目名 [北京日期]
例：new_episode.py /…/weekly-news ep02_ai_1220 一周AI大事"""
import sys, json, pathlib, subprocess, shutil
S = pathlib.Path(__file__).resolve().parent
root, name, title = pathlib.Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]
wk = json.loads(subprocess.run([sys.executable, "-I", str(S / "week.py"), *sys.argv[4:5]], capture_output=True, text=True, check=True).stdout)
ep = root / name
if ep.exists(): sys.exit(f"已存在，不覆盖：{ep}")
for d in ("assets", "videos", "voice", "review", "review_v", "out", "封面"): (ep / d).mkdir(parents=True)
(ep / "news.json").write_text(json.dumps({"week": [wk["monday"], wk["sunday"]], "hook_item": "", "items": []}, ensure_ascii=False, indent=1))
t = (S.parent / "assets" / "episode_template.py").read_text()
(ep / "episode.py").write_text(t.replace("__TITLE__", title).replace("__RANGE__", wk["label"]))
(ep / "封面" / "cover.json").write_text(json.dumps({"series": title, "date": wk["label"], "hook": ["", ""], "person": "", "photo": ""}, ensure_ascii=False))
print("✓", ep, wk)
