"""各脚本共用：找中文字体、读 MiniMax 配置。环境变量优先，找不到再自动查找。"""
import os, sys, pathlib, subprocess
from functools import lru_cache

SKILL = pathlib.Path(__file__).resolve().parent.parent
_NOTO = {"black": "Black", "bold": "Bold", "regular": "Regular"}
_DIRS = ("/usr/share/fonts/opentype/noto", "/usr/share/fonts/noto-cjk", "/usr/share/fonts/google-noto-cjk")
_OTHER = {   # 没有 Noto 时的系统字体：(路径, ttc 里的序号)
    "bold": [("/System/Library/Fonts/Hiragino Sans GB.ttc", 2), ("/System/Library/Fonts/STHeiti Medium.ttc", 1), ("C:/Windows/Fonts/msyhbd.ttc", 0)],
    "regular": [("/System/Library/Fonts/Hiragino Sans GB.ttc", 0), ("/System/Library/Fonts/STHeiti Light.ttc", 1), ("C:/Windows/Fonts/msyh.ttc", 0)]}


@lru_cache(None)
def font_file(style="bold"):
    """返回 (字体路径, 序号)。可用 WEEKLY_NEWS_FONT_BOLD / _BLACK / _REGULAR 指定，写成 路径 或 路径#序号。"""
    env = os.environ.get(f"WEEKLY_NEWS_FONT_{style.upper()}")
    if env:
        p, _, i = env.partition("#")
        return p, int(i or 0)
    for d in _DIRS:
        p = pathlib.Path(d) / f"NotoSansCJK-{_NOTO[style]}.ttc"
        if p.exists():
            return str(p), 2          # 2 = 简体中文
    if style == "black":
        return font_file("bold")
    for p, i in _OTHER[style]:
        if pathlib.Path(p).exists():
            return p, i
    sys.exit("✗ 找不到中文字体：装 Noto Sans CJK（Ubuntu/Debian：apt install fonts-noto-cjk），或设置 WEEKLY_NEWS_FONT_BOLD 和 WEEKLY_NEWS_FONT_REGULAR")


def setting(name, default=None):
    """先看环境变量，再看 .env：WEEKLY_NEWS_HOME 和当前目录（都包括上级目录）、skill 目录。"""
    if os.environ.get(name):
        return os.environ[name]
    home = os.environ.get("WEEKLY_NEWS_HOME")
    home = pathlib.Path(home).expanduser().resolve() if home else None
    dirs = [home, *home.parents] if home else []
    cwd = pathlib.Path.cwd()
    for d in [*dirs, cwd, *cwd.parents, SKILL]:
        f = d / ".env"
        if f.is_file():
            for l in f.read_text(encoding="utf-8").splitlines():
                k, eq, v = l.strip().removeprefix("export ").partition("=")
                if eq and k.strip() == name and v.strip():
                    return v.strip().strip("\"'")
    return default


def minimax():
    """返回 (key, 接口地址)。国际版账号设 MINIMAX_API_HOST=https://api.minimax.io"""
    key = setting("MINIMAX_API_KEY")
    if not key:
        sys.exit("✗ 没有 MINIMAX_API_KEY：写进项目目录的 .env，或设成环境变量")
    return key, setting("MINIMAX_API_HOST", "https://api.minimaxi.com").rstrip("/") + "/v1/t2a_v2"
