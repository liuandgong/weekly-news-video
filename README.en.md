[简体中文](./README.md) | English

# weekly-news-video

> Version: `v1.3.0` ｜ [Changelog](./CHANGELOG.md)

An end-to-end AI Agent skill for producing **~3-minute vertical weekly news recap videos (1080×1920)** and **4 cover variants** on any topic (Sports, AI, Auto, Tech, Finance, etc.) in Chinese.

Given a topic, the agent automates: **Beijing-time week calculation → news search & date verification → heat-based ranking → real image/video scraping → MiniMax TTS voiceover → storyboarding & vertical video rendering → frame-by-frame & ASR verification → 4-size cover generation**.

---

## Key Features

- **Strict Beijing-Time Window**: Locks the exact Monday–Sunday range of the previous week (`week.py`) and verifies first-occurrence dates to filter out stale news.
- **Real Media Only**: Scrapes authentic photos and HTML5 videos from original news articles and public media (enforcing ≥ 40% real video duration; no AI-generated visuals).
- **Unified Script & Storyboard**: `episode.py` defines narration, pronunciation overrides (`say`), manual subtitle breaks (`sub`), and shot timing in one place.
- **Douyin layout** keeps the footage vertically centered and reserves room for navigation, reactions and comments. Check the preview on your target device.
- **Broadcast-Ready Output**: 1080×1920 @ 30fps, segmented progress bar, summary info cards, original 120 BPM ducked BGM, and loudness normalization (`-16 to -14 LUFS`, true peak `< -1 dBFS`).
- **Quality Gates**: Pre-render validation (`check.py pre`), post-render frame sheet review (`check.py post`), and Whisper ASR verification (`transcribe.py`).
- **Multi-Format Covers**: Generates **9:16 Vertical**, **16:9 Horizontal**, **3:4**, and **4:3 (Bilibili)** covers in one command.
- **Bilibili Landscape Cut**: `render.py --landscape` renders a full-bleed 1920×1080 version from a separate storyboard, reusing the same script and voiceover.

---

## Workflow Overview

1. **Initialize Episode**: Run `week.py` and `new_episode.py` to scaffold the episode directory.
2. **Research & Rank**: Gather ~20 candidates, verify dates, and rank the top 10–12 stories in `news.json`.
3. **Collect & Review Media**: Run `grab_images.py` and `sniff_grab.py`, then inspect `contact.py` / `vsheet.py` sheets visually.
4. **Script & Storyboard**: Write `episode.py` (~900–1,000 Chinese characters) to generate `lines.json`, `plan.json`, and `口播稿.md`.
5. **Voiceover**: Run `tts.py` (MiniMax `speech-2.8-hd`, `male-qn-jingying`, `1.35x` speed, auto-trimmed silence).
6. **Check, Render & Verify**: `check.py pre` → `render.py` → `check.py post` → `transcribe.py`.
7. **Covers**: Run `find_photo.py` (or stage verified news portraits) and `cover.py`, then inspect all 4 outputs.
8. **Deliver**: Export final MP4 and covers to `$WEEKLY_NEWS_HOME/成片/`.

---

## Repository Structure

```text
weekly-news-video/
├── SKILL.md                  # Core agent instructions & production rules
├── README.md                 # Chinese documentation
├── README.en.md              # English documentation
├── CHANGELOG.md              # Version history
├── package.json              # Node.js dependency (puppeteer-core)
├── requirements.txt          # Python dependencies (numpy, pillow, faster-whisper)
├── .env.example              # Environment template (MINIMAX_API_KEY, etc.)
├── assets/
│   ├── episode_template.py   # Script & storyboard template
│   └── episode_h_template.py # Bilibili landscape storyboard template
├── references/               # Detailed guidelines (in Chinese)
│   ├── 选题和文案.md
│   ├── 素材.md
│   ├── 分镜和版式.md
│   └── 封面.md
└── scripts/                  # Pipeline CLI scripts (doctor.py, tts.py, render.py, etc.)
```

---

## 1. Install for AI Agents

| Agent | Setup |
|---|---|
| Shared Agent Bus (Antigravity / Codex / Cursor / Gemini CLI, etc.) | Place or symlink into `~/.agents/skills/weekly-news-video` |
| Claude Code | Place or symlink into `~/.claude/skills/weekly-news-video` |
| `skills` CLI | `npx skills add liuandgong/weekly-news-video` |
| Other Agents | Place anywhere and instruct: *"Read `<path>/weekly-news-video/SKILL.md` and follow it to produce an episode."* |

> **Requirements**: The agent must be able to execute shell commands, read/write files, and search the web (image-viewing capability is strongly recommended).

---

## 2. Environment Setup (macOS / Linux / WSL)

Install **Python 3.10+**, **Node.js**, **ffmpeg / ffprobe**, and CJK fonts (Ubuntu / Debian example):

```bash
sudo apt install ffmpeg fonts-noto-cjk python3-venv
```

Then install skill & project dependencies:

```bash
cd weekly-news-video
npm install
npx playwright install chromium-headless-shell   # Optional if Chrome is already installed

export WEEKLY_NEWS_HOME=~/weekly-news          # Recommended to add to your shell profile
mkdir -p "$WEEKLY_NEWS_HOME"
python3 -m venv "$WEEKLY_NEWS_HOME/.venv"
"$WEEKLY_NEWS_HOME/.venv/bin/pip" install -r requirements.txt
cp .env.example "$WEEKLY_NEWS_HOME/.env"       # Fill in your MINIMAX_API_KEY
```

Verify the environment with `doctor.py`:

```bash
"$WEEKLY_NEWS_HOME/.venv/bin/python" -I scripts/doctor.py
```

---

## 3. Optional Environment Variables

| Variable | Purpose |
|---|---|
| `WEEKLY_NEWS_HOME` | Root directory for episode workspaces, `.venv`, and `.env` (default: `~/weekly-news`) |
| `CHROME_PATH` | Custom Chrome/Chromium executable path for video sniffing |
| `WEEKLY_NEWS_FONT_BOLD` / `_REGULAR` / `_BLACK` | Custom font path (`path` or `path#index`) |
| `MINIMAX_API_HOST` | Set to `https://api.minimax.io` for international MiniMax accounts |

---

## Notes

- **API Billing**: Voiceover generation uses your MiniMax API key and incurs usage charges.
- **ASR Model**: `transcribe.py` downloads the `faster-whisper` model on its first run.
- **Copyright & Portrait Rights**: This repository contains no API keys, news media, or portraits. Always verify licensing and portrait rights before publishing generated videos publicly.
