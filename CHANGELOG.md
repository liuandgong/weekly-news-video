# Changelog

All notable changes to `weekly-news-video` will be documented in this file.

## [v1.4.0] - 2026-12-17

### Added
- **跨条目素材审计**（`scripts/check.py`、`SKILL.md`）：`check.py pre` 强制拦截跨条目串用视频/图片/背景素材（开场 `hook` 与 `nonum` 总结条除外），防止画面与字幕不符。
- **竖屏发布文案规范**（`SKILL.md`）：竖屏交付统一输出 20 字以内标题（含标点与数字）及简洁版带话题简介（1–2 句概括 + 互动 + 3–5 个 `#话题` 标签）。
- **独立垂直主题信源机制**（`references/选题和文案.md`、`references/小篮球信源.md`）：支持按垂直主题维护独立信源表，新增小篮球信源表作为参考，不影响其他选题流程。

## [v1.3.0] - 2026-12-17

### Added
- **B站横屏版**：`render.py --landscape` 输出 1920×1080 的 `final_h.mp4`，素材铺满全屏。分镜写在 `episode_h.py`（新模板 `assets/episode_h_template.py`），支持 `pair` 双竖图并排。
- **4:3 封面**：`cover.py` 多出一张 `封面_横版4x3.jpg`，可用 `box_43` 单独指定裁剪框。
- 图片镜头也支持 `crop`，避免竖图切掉头。
- 补充字幕断句、艺人名读音和娱乐类素材的经验。

### Changed
- `sniff_grab.py` 逐页抓取，某页超时不影响其他页，并过滤更多广告视频。
- 手动字幕 `sub` 里的逗号、句号等会自动去掉。
- 查找 `.env` 时，也会看 `WEEKLY_NEWS_HOME` 的上级目录。
- 去掉“接下来看什么”段落，`check.py pre` 会拦下这类预告；全片字数改为约 900–1000 字。
- 16:9 封面的钩子文字收窄，避免压到照片。

## [v1.2.0] - 2026-12-16

### Changed
- 调整抖音竖屏版式。栏目名下移 154 像素，素材区下移 135 像素并垂直居中。
- 进度条和单行花字移至素材区上方，字幕移入画面下沿并加深色底，避开底部评论区。
- 标题、花字、字幕和信息卡按可用宽度排版，给右侧操作栏留出空间。五行总结卡与字幕分区显示。

## [v1.1.0] - 2026-12-15

### Added
- **TTS 断词规则**（`SKILL.md`）：新增「逗号前后避免能拼成高频词的字」规则（例如“马刺，队史”在 1.35 倍速下易连读成“马刺队 / 史”），建议用动词隔开、拆成两句，或在 `say` 中加 `<#0.25#>` 停顿。
- **双语文档**：补充完善中文 `README.md` 与英文 `README.en.md`，增加多语言切换入口、目录结构、多端安装方式、版本信息与使用流程说明。
- **版本与仓库规范**：新增 `.gitignore`、`CHANGELOG.md`，并将 `package.json` 版本号更新至 `1.1.0`。

## [v1.0.0] - 2026-12-15

### Added
- 初始发布 `weekly-news-video` 完整工作流：
  - 按北京时间计算上周日期范围（`week.py`）与期目录初始化（`new_episode.py`）
  - 真实新闻图片与网页视频抓取（`grab_images.py`、`sniff_grab.py`）及缩略图/抽帧表审查（`contact.py`、`vsheet.py`）
  - MiniMax 语音合成（`tts.py`）与试听（`voice_trial.py`）
  - 1080×1920 30fps 竖屏成片渲染与原创配乐（`render.py`、`bgm.py`）
  - 渲染前/后质量检查与响度校验（`check.py`）、Whisper ASR 校验（`transcribe.py`）
  - 竖版 9:16、横版 16:9、3:4 三尺寸封面生成（`find_photo.py`、`cover.py`）
