简体中文 | [English](./README.en.md)

# weekly-news-video · 一周XX大事

> 版本：`v1.4.0` ｜ [更新日志](./CHANGELOG.md)

给一个主题（如体育、AI、汽车、科技、财经等），让 AI Agent 自动完成 **新闻检索 → 日期核实 → 热度排序 → 真实图文/视频抓取 → 配音 → 竖屏成片渲染 → 抽帧与语音校验 → 四尺寸封面输出**，交付一条约三分钟的 1080×1920 竖屏新闻盘点视频，也可以另出 1920×1080 的 B站横屏版。

---

## 核心特性

- **严格时间窗口**：按**北京时间上周一至周日**（`week.py`）自动锁定范围，核对每条新闻首次发生日期，避免旧闻混入。
- **纯真实素材**：从新闻原文页与公开媒体抓取真实图片和视频（要求真实视频时长占比 ≥ 40%），不使用 AI 生成图。
- **口播与分镜一体化**：单文件 `episode.py` 同时定义口播文案、读音微调（`say`）、字幕断句（`sub`）与镜头编排。
- **抖音竖屏版式**：素材区垂直居中，标题避开返回按钮，字幕避开右侧互动栏和底部评论。发布前用目标机型预览。
- **专业成片标准**：1080×1920 @ 30fps、分段进度条、信息卡、原创 BGM（120 BPM 自动闪避）、响度归一化（`-16 ~ -14 LUFS`，峰值 `< -1 dBFS`）。
- **全流程质量门禁**：渲染前检查（`check.py pre`）、渲染后抽帧审查（`check.py post`）与 Whisper 语音识别核对（`transcribe.py`）。
- **四尺寸封面一键出图**：同步生成 **竖版 9:16**、**横版 16:9**、**3:4**、**4:3（B站）** 封面。
- **B站横屏版**：`render.py --landscape` 用单独的横屏分镜输出全屏画面，稿子和配音沿用竖屏版。

---

## 工作流程

1. **建期目录**：`week.py` 计算上周日期 → `new_episode.py` 创建项目期目录。
2. **选题与核实**：检索 20 条左右候选新闻，按中国观众视角的热度从大到小筛选 10–12 条写入 `news.json`。
3. **抓素材与审片**：`grab_images.py` / `sniff_grab.py` 抓取图文视频，通过 `contact.py` / `vsheet.py` 生成缩略图逐张筛选。
4. **写稿与分镜**：编辑 `episode.py`（900–1000 字），运行生成 `lines.json`、`plan.json`、`口播稿.md`。
5. **配音**：`tts.py` 调用 MiniMax（`speech-2.8-hd`，`male-qn-jingying`，`1.35` 倍速）逐句生成音频并自动裁剪首尾静音。
6. **预检、渲染与校验**：`check.py pre` → `render.py` → `check.py post`（逐帧看图）→ `transcribe.py`（ASR 核对）。
7. **封面制作**：`find_photo.py` 检索或使用新闻实拍人像，运行 `cover.py` 输出四张封面并逐张检查。
8. **成片交付**：整理输出到 `$WEEKLY_NEWS_HOME/成片/`。

---

## 目录结构

```text
weekly-news-video/
├── SKILL.md                  # Agent 核心流程与规则规范
├── README.md                 # 中文说明文档
├── README.en.md              # 英文说明文档
├── CHANGELOG.md              # 版本更新记录
├── package.json              # Node.js 依赖（puppeteer-core）
├── requirements.txt          # Python 依赖（numpy, pillow, faster-whisper）
├── .env.example              # 环境变量模板（MINIMAX_API_KEY 等）
├── assets/
│   ├── episode_template.py   # 分镜与口播脚本模板
│   └── episode_h_template.py # B站横屏分镜模板
├── references/               # 详细规范文档
│   ├── 选题和文案.md
│   ├── 素材.md
│   ├── 分镜和版式.md
│   └── 封面.md
└── scripts/                  # 自动化脚本工具集（doctor.py / tts.py / render.py 等）
```

---

## 1. 安装到 AI Agent

| Agent | 安装方式 |
|---|---|
| 支持公共总线（Antigravity / Codex / Cursor / Gemini CLI 等） | 放到 `~/.agents/skills/weekly-news-video`（或软链接过去） |
| Claude Code | 放到 `~/.claude/skills/weekly-news-video` |
| CLI 一键安装（支持 `skills` CLI 的环境） | `npx skills add liuandgong/weekly-news-video` |
| 其他不支持 `SKILL.md` 自动发现的 Agent | 放在任意目录，对它说：“先读 `<路径>/weekly-news-video/SKILL.md`，按里面的流程做一期一周AI大事” |

> **前提条件**：Agent 必须具备命令行执行、文件读写和联网搜索能力（最好支持视觉看图）。仅支持聊天的网页版对话无法运行本地渲染脚本。

---

## 2. 运行环境配置（macOS / Linux / WSL）

先安装 **Python 3.10+**、**Node.js**、**ffmpeg / ffprobe** 和中文字体（Ubuntu / Debian 示例）：

```bash
sudo apt install ffmpeg fonts-noto-cjk python3-venv
```

然后在 Skill 目录与项目目录完成初始化：

```bash
cd weekly-news-video
npm install
npx playwright install chromium-headless-shell   # 本机已有 Chrome 可按需跳过

export WEEKLY_NEWS_HOME=~/weekly-news          # 建议写入 ~/.zshrc 或 ~/.bashrc
mkdir -p "$WEEKLY_NEWS_HOME"
python3 -m venv "$WEEKLY_NEWS_HOME/.venv"
"$WEEKLY_NEWS_HOME/.venv/bin/pip" install -r requirements.txt
cp .env.example "$WEEKLY_NEWS_HOME/.env"       # 打开填入你的 MINIMAX_API_KEY
```

运行环境自检，全部显示 `✓` 即可开始做片：

```bash
"$WEEKLY_NEWS_HOME/.venv/bin/python" -I scripts/doctor.py
```

---

## 3. 可选环境变量

| 名称 | 用途 |
|---|---|
| `WEEKLY_NEWS_HOME` | 指定每周视频项目与 `.venv`、`.env` 的存放根目录（默认 `~/weekly-news`） |
| `CHROME_PATH` | 手动指定用于网页视频嗅探的 Chrome/Chromium 路径 |
| `WEEKLY_NEWS_FONT_BOLD` / `_REGULAR` / `_BLACK` | 自定义中文字体，格式为 `路径` 或 `路径#序号` |
| `MINIMAX_API_HOST` | 国际版 MiniMax 账号设为 `https://api.minimax.io`（也可写在 `.env`） |

---

## 注意事项

- **计费说明**：配音会调用你的 MiniMax API 账号并按量计费。
- **语音模型**：首次运行 `transcribe.py` 检查字幕时，`faster-whisper` 会自动下载语音识别模型。
- **版权与肖像权**：本仓库不包含任何 API 密钥、新闻素材或人物照片；抓取的媒体图片、视频片段及封面人物肖像在公开发布前请自行确认授权与合规性。
