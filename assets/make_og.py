#!/usr/bin/env python3
"""一次性生成站点分享卡 assets/og.png（1200×630，需要 Pillow）。

用法：python3 assets/make_og.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
W, H = 1200, 630
BG = "#0b0d13"
FG = "#e6edf6"
DIM = "#8b93a7"
FAINT = "#5b6276"
BLUE = "#7dd3fc"
PURPLE = "#c4b5fd"

BOLD_FONTS = [
    "/mnt/c/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
REGULAR_FONTS = [
    "/mnt/c/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for path in (BOLD_FONTS if bold else REGULAR_FONTS):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _glow(base: Image.Image, ellipses, blur: int) -> Image.Image:
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for box, color in ellipses:
        d.ellipse(box, fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(base, layer)


def make_og(out: Path = HERE / "og.png") -> Path:
    img = Image.new("RGBA", (W, H), BG)
    # 渐变光晕：左上紫、右侧青蓝
    img = _glow(img, [
        ((-220, -260, 460, 420), (124, 58, 237, 155)),
        ((760, -220, 1460, 410), (56, 189, 248, 95)),
        ((420, 400, 1080, 820), (124, 58, 237, 55)),
    ], 130)
    # 细网格（很淡的终端感）
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, W, 40):
        gd.line([(x, 0), (x, H)], fill=(255, 255, 255, 7), width=1)
    for y in range(0, H, 40):
        gd.line([(0, y), (W, y)], fill=(255, 255, 255, 7), width=1)
    img = Image.alpha_composite(img, grid)

    # 左侧 icon：156 圆角底板 + 128 的 cici icon + 光晕
    tile = (84, 237, 240, 393)
    glow2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow2).rounded_rectangle(tile, radius=34, fill=(124, 58, 237, 110))
    glow2 = glow2.filter(ImageFilter.GaussianBlur(28))
    img = Image.alpha_composite(img, glow2)

    d = ImageDraw.Draw(img)
    d.rounded_rectangle(tile, radius=34, fill=(16, 20, 32, 235),
                        outline=(42, 52, 78, 255), width=2)
    icon = Image.open(HERE / "cici-icon-transparent-256.png").convert("RGBA")
    icon = icon.resize((128, 128), Image.LANCZOS)
    img.alpha_composite(icon, (98, 251))

    # 文案
    title = "Cici — 本地运行的 CTF 解题 agent"
    tx = 286
    max_w = W - tx - 86
    size = 58
    title_font = _font(size, bold=True)
    while size > 36:
        title_font = _font(size, bold=True)
        if d.textlength(title, font=title_font) <= max_w:
            break
        size -= 2
    d.text((tx, 246), title, font=title_font, fill=FG)

    sub_font = _font(28)
    d.text((tx, 332), "Python 内核 · CLI · Textual TUI · 多 solver", font=sub_font, fill=DIM)

    meta_font = _font(22)
    d.text((tx, 386), "Cici v0.41.0  ·  cici_agentui v0.14.0", font=meta_font, fill=BLUE)

    foot_font = _font(20)
    foot = "github.com/chicheng2007/cici_agent"
    d.text((tx, 432), foot, font=foot_font, fill=FAINT)

    # 底部细线
    d.line([(84, 540), (W - 84, 540)], fill=(40, 49, 70, 255), width=1)
    d.text((84, 558), "本地运行 · 14 道题 · 技能热载 · 对齐 Pi 的上下文工程",
           font=_font(22), fill=FAINT)

    img.convert("RGB").save(out, "PNG", optimize=True)
    return out


if __name__ == "__main__":
    p = make_og()
    print(f"wrote {p.relative_to(HERE.parent)} ({W}x{H})")
