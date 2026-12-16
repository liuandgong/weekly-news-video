# Changelog

All notable changes to `weekly-news-video` will be documented in this file.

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
