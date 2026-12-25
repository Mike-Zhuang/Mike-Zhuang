"""新版 AI 天团精灵数据源与渲染工具（基于 assets/sprites/*.png 高清像素精灵）。

特性：
1. 6 位高辨识度角色：Clawd (Claude Code)、Xiao Ke (Codex 团子)、GPT Dragon (白龙娘)、
   Hachimi (冬日哈基米)、DeepSeek (蓝色大肥鱼)、Grok Rudi (红小熊猫)。
2. 服务端渲染 SVG 时直接读取 assets/sprites/{id}-sm.png 做 Base64 内联，零 Pillow 依赖，兼容 Python 3.8。
3. 本地生成 GIF 时按需延迟导入 Pillow，输出无锯齿透明动图。
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List

if TYPE_CHECKING:
    from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
SPRITES_DIR = ROOT_DIR / "assets" / "sprites"

# 公共角色元信息（供静态资产生成与 FastAPI 实时卡片共用）
SQUAD_ROSTER: List[Dict[str, str]] = [
    {
        "id": "clawd",
        "name": "Clawd",
        "subtitle": "Code Crab",
        "accent": "#D97757",
        "quote": "Clack-clack! Shipping clean code and tests.",
    },
    {
        "id": "tuanzi",
        "name": "Xiao Ke",
        "subtitle": "Codex Tuanzi",
        "accent": "#475569",
        "quote": "Rolling beside your terminal with a clean knot.",
    },
    {
        "id": "gptDragon",
        "name": "GPT Dragon",
        "subtitle": "White Dragon",
        "accent": "#7C6AC4",
        "quote": "Hoarding bright tokens and sharp abstractions.",
    },
    {
        "id": "hachimi",
        "name": "Hachimi",
        "subtitle": "Winter Cat",
        "accent": "#6E8EE6",
        "quote": "Floating with stardust from winter-hachimi-theme!",
    },
    {
        "id": "deepseek",
        "name": "DeepSeek",
        "subtitle": "Big Fat Fish",
        "accent": "#3B66F5",
        "quote": "Thinking deeply... also waiting for a snack fish.",
    },
    {
        "id": "grok",
        "name": "Grok-chan",
        "subtitle": "Gothic Imp",
        "accent": "#C89B3C",
        "quote": "X-axe ready! Searching the timeline at light speed.",
    },
]

_DATA_URI_CACHE: Dict[str, str] = {}


def get_sprite_data_uri(sprite_id: str, small: bool = True) -> str:
    """读取透明 PNG 并缓存为 data URI，供 SVG <image> 零外链内联使用。"""
    cache_key = f"{sprite_id}:{'sm' if small else 'hd'}"
    if cache_key in _DATA_URI_CACHE:
        return _DATA_URI_CACHE[cache_key]

    filename = f"{sprite_id}-sm.png" if small else f"{sprite_id}.png"
    path = SPRITES_DIR / filename
    if not path.exists():
        # 若小图不存在则尝试回退到高清版
        fallback = SPRITES_DIR / f"{sprite_id}.png"
        path = fallback
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    uri = f"data:image/png;base64,{encoded}"
    _DATA_URI_CACHE[cache_key] = uri
    return uri


def render_sprite_image(sprite_id: str, size: int = 96) -> "Image.Image":
    """延迟导入 Pillow 读取高清 PNG 精灵并按需缩放（用于 GIF 合成）。"""
    from PIL import Image

    path = SPRITES_DIR / f"{sprite_id}.png"
    img = Image.open(path).convert("RGBA")
    if img.size != (size, size):
        img = img.resize((size, size), Image.Resampling.LANCZOS)
    return img


def render_sprite_svg_image(
    sprite_id: str,
    x: float,
    y: float,
    size: float,
    opacity: float = 1.0,
) -> str:
    """将指定精灵渲染为静态内联 SVG <image> 标签。"""
    uri = get_sprite_data_uri(sprite_id, small=True)
    op_attr = f' opacity="{opacity:.2f}"' if opacity < 0.999 else ""
    return (
        f'<image x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" '
        f'href="{uri}" image-rendering="auto"{op_attr}/>'
    )


def render_animated_sprite_svg(
    sprite_id: str,
    x: float,
    y: float,
    size: float,
    duration_sec: float = 1.6,
    bob_px: float = 2.5,
) -> str:
    """输出带轻柔 SMIL 上下漂浮/弹跳动画的 SVG 内联像素精灵（兼容 GitHub Camo）。"""
    inner = render_sprite_svg_image(sprite_id, x=0, y=0, size=size)
    if bob_px <= 0:
        return f'<g transform="translate({x:.1f} {y:.1f})">{inner}</g>'
    return (
        f'<g transform="translate({x:.1f} {y:.1f})">'
        f'<g>{inner}'
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="0 0; 0 {-bob_px:.1f}; 0 0" dur="{duration_sec:.2f}s" repeatCount="indefinite"/>'
        f'</g></g>'
    )
