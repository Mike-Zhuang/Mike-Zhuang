"""新版 5 席 AI 天团精灵数据源与有机微动作 SVG 渲染工具（v4 双人组合版）。

阵容：
1. claude   : Claude & Clawd  （Claude 娘 + 迷你小 Clawd）
2. gpt      : GPT & Xiao Ke   （GPT 白龙娘 + 迷你小克团子）
3. hachimi  : Hachimi         （冬日哈基米）
4. deepseek : DeepSeek        （鲸鱼娘 / 深海蓝鲸女仆）
5. grok     : Grok-chan       （Grok 娘 / 哥特小恶魔）

特性：
- 服务端 SVG 直接内联 32-bit 真透明 RGBA PNG，零 Pillow 依赖，兼容 Python 3.8。
- 移除机械的持续上下晃荡，提供带长停顿间隔的有机待机彩蛋（sparkle / rare_hop / gentle_sway / float_once）。
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List

if TYPE_CHECKING:
    from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
SPRITES_DIR = ROOT_DIR / "assets" / "sprites"

# 旧 ID 兼容别名，避免旧书签/旧链接 404
BUDDY_ALIASES: Dict[str, str] = {
    "clawd": "claude",
    "claudeGirl": "claude",
    "gptDragon": "gpt",
    "tuanzi": "gpt",
}

IDLE_MODES: List[str] = ["sparkle", "rare_hop", "gentle_sway", "float_once"]

SQUAD_ROSTER: List[Dict[str, object]] = [
    {
        "id": "claude",
        "name": "Claude & Clawd",
        "subtitle": "Bookworm & Crab",
        "accent": "#D97757",
        "quotes": [
            "Reading the diff carefully while Clawd checks tests.",
            "Quiet afternoon with a good book and clean code.",
            "Clawd says: ship small, verify everything!",
        ],
    },
    {
        "id": "gpt",
        "name": "GPT & Xiao Ke",
        "subtitle": "Dragon & Tuanzi",
        "accent": "#7C6AC4",
        "quotes": [
            "Hoarding crisp abstractions and tidy prompts.",
            "Xiao Ke is happily rolling beside the dragon wings.",
            "Drafting plans from zero to working prototype.",
        ],
    },
    {
        "id": "hachimi",
        "name": "Hachimi",
        "subtitle": "Winter Cat",
        "accent": "#6E8EE6",
        "quotes": [
            "Floating gently with stardust from winter-hachimi-theme.",
            "Warm coffee, cool winter light, crisp pixels.",
            "Taking a short antigravity nap before the next commit.",
        ],
    },
    {
        "id": "deepseek",
        "name": "DeepSeek",
        "subtitle": "Whale Maid",
        "accent": "#3B66F5",
        "quotes": [
            "Deep-sea reasoning complete. Tea is ready!",
            "Maid headband straight, whale tail swishing slowly.",
            "Thinking through the math—also wouldn't mind a snack.",
        ],
    },
    {
        "id": "grok",
        "name": "Grok-chan",
        "subtitle": "Gothic Imp",
        "accent": "#C89B3C",
        "quotes": [
            "X-axe polished and scanning the live timeline.",
            "Bat-wing bows locked in—what are we debugging?",
            "Bold hypotheses, zero filler, quick sanity checks.",
        ],
    },
]

_DATA_URI_CACHE: Dict[str, str] = {}


def resolve_buddy_id(buddy_id: str) -> str:
    """将旧角色 ID 映射到新版双人席位 ID。"""
    return BUDDY_ALIASES.get(buddy_id, buddy_id)


def get_sprite_data_uri(sprite_id: str, small: bool = True) -> str:
    """读取真 32-bit RGBA PNG 并缓存为 data URI。"""
    cache_key = f"{sprite_id}:{'sm' if small else 'hd'}"
    if cache_key in _DATA_URI_CACHE:
        return _DATA_URI_CACHE[cache_key]

    filename = f"{sprite_id}-sm.png" if small else f"{sprite_id}.png"
    path = SPRITES_DIR / filename
    if not path.exists():
        path = SPRITES_DIR / f"{sprite_id}.png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    uri = f"data:image/png;base64,{encoded}"
    _DATA_URI_CACHE[cache_key] = uri
    return uri


def render_sprite_image(sprite_id: str, target_h: int = 80) -> "Image.Image":
    """延迟导入 Pillow 读取高清 PNG 并按目标高度等比缩放（用于 GIF 合成）。"""
    from PIL import Image

    path = SPRITES_DIR / f"{sprite_id}.png"
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    if h != target_h:
        nw = max(1, int(round(w * (target_h / h))))
        img = img.resize((nw, target_h), Image.Resampling.LANCZOS)
    return img


def render_sprite_svg_image(
    sprite_id: str,
    x: float,
    y: float,
    width: float,
    height: float,
    opacity: float = 1.0,
) -> str:
    """渲染静态内联 SVG <image> 标签（保持等比居中）。"""
    uri = get_sprite_data_uri(sprite_id, small=True)
    op_attr = f' opacity="{opacity:.2f}"' if opacity < 0.999 else ""
    return (
        f'<image x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" '
        f'href="{uri}" preserveAspectRatio="xMidYMax meet"{op_attr}/>'
    )


def render_idle_sprite_svg(
    sprite_id: str,
    x: float,
    y: float,
    width: float,
    height: float,
    mode: str = "sparkle",
    accent: str = "#83ABEB",
) -> str:
    """输出带长停顿间隔的有机待机微动作（绝大部分时间安静站立，不再一直上下晃）。"""
    inner = render_sprite_svg_image(sprite_id, x=0, y=0, width=width, height=height)

    if mode == "rare_hop":
        # 安静站立 80% 时间，偶发一次轻快小跳
        return (
            f'<g transform="translate({x:.1f} {y:.1f})"><g>{inner}'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="0 0; 0 0; 0 -4.5; 0 0; 0 -2; 0 0; 0 0" '
            f'keyTimes="0; 0.72; 0.78; 0.84; 0.88; 0.92; 1" '
            f'dur="7.5s" repeatCount="indefinite"/>'
            f'</g></g>'
        )

    if mode == "gentle_sway":
        # 安静站立 75% 时间，偶发一次极轻微歪头
        cx = width / 2
        cy = height
        return (
            f'<g transform="translate({x:.1f} {y:.1f})"><g>{inner}'
            f'<animateTransform attributeName="transform" type="rotate" '
            f'values="0 {cx:.1f} {cy:.1f}; 0 {cx:.1f} {cy:.1f}; -3 {cx:.1f} {cy:.1f}; 2.5 {cx:.1f} {cy:.1f}; 0 {cx:.1f} {cy:.1f}; 0 {cx:.1f} {cy:.1f}" '
            f'keyTimes="0; 0.70; 0.77; 0.85; 0.92; 1" '
            f'dur="8.5s" repeatCount="indefinite"/>'
            f'</g></g>'
        )

    if mode == "float_once":
        # 安静站立 70% 时间，偶发一次轻柔反重力漂浮
        return (
            f'<g transform="translate({x:.1f} {y:.1f})"><g>{inner}'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="0 0; 0 0; 0 -4; 0 -4.5; 0 0; 0 0" '
            f'keyTimes="0; 0.65; 0.76; 0.84; 0.94; 1" '
            f'dur="8.2s" repeatCount="indefinite"/>'
            f'</g></g>'
        )

    # 默认 sparkle：角色完全静止，右上角偶发一颗轻柔星芒闪烁
    sx = width - 9
    sy = 6
    return (
        f'<g transform="translate({x:.1f} {y:.1f})">{inner}'
        f'<path d="M{sx} {sy - 4}c.4 2.4 1.2 3.2 3.6 3.6-2.4.4-3.2 1.2-3.6 3.6-.4-2.4-1.2-3.2-3.6-3.6 2.4-.4 3.2-1.2 3.6-3.6z" '
        f'fill="{accent}" opacity="0">'
        f'<animate attributeName="opacity" values="0;0;0.9;0.2;0.85;0;0" '
        f'keyTimes="0;0.68;0.74;0.80;0.86;0.92;1" dur="6.8s" repeatCount="indefinite"/>'
        f'</path></g>'
    )
