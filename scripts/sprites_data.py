"""原创 20×20 像素 AI 萌宠与 AI 娘精灵数据源及 SVG/Pillow 渲染工具。

设计原则：
1. 全部 6 位角色均为 100% 原创像素绘制，严格遵守第三方仓库授权边界（绝不复制原图）。
2. 考据中文社区主流 AI 拟人/娘化设定：
   - clawd: Claude Code 经典陶土橙方块小螃蟹
   - tuanzi: Xiao Ke（原创黑白圆滚滚糯米团子，致敬 Codex 桌宠治愈感）
   - gptDragon: GPT 白龙娘（银白长发、对称莹白淡紫龙角、淡紫水晶瞳、纯白长裙、小龙翼与鳞尾）
   - hachimi: Hachimi（致敬 Mike-Zhuang/winter-hachimi-theme 的冰蓝薰衣草猫耳星芒伴侣，融合异色星光眼）
   - deepseek: DeepSeek 蓝色大肥鱼（深海蓝长卷发、鲸鳍耳饰、藏青白荷叶边女仆裙、蓝鲸尾与水泡）
   - doubao: 豆包 Seed 娘（紫蓝渐变侧马尾+双色发环、元气上衣+SEED 小工牌、托起闪亮小黄星）
3. 每位角色提供 3 帧 20×20 动画，既支持 Pillow 导出透明 GIF，也支持 SVG <rect> crispEdges 矢量内联。
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

if TYPE_CHECKING:
    from PIL import Image

SPRITE_SIZE = 20

# 公共角色元信息（供静态资产生成、FastAPI 实时卡片与前端预览共用）
SQUAD_ROSTER: List[Dict[str, str]] = [
    {
        "id": "clawd",
        "name": "Clawd",
        "subtitle": "Code Crab",
        "accent": "#E07A5F",
        "quote": "Clack-clack! Shipping clean code and tests.",
    },
    {
        "id": "tuanzi",
        "name": "Xiao Ke",
        "subtitle": "Codex Mochi",
        "accent": "#64748B",
        "quote": "Sitting quietly beside your terminal. </>",
    },
    {
        "id": "gptDragon",
        "name": "GPT Dragon",
        "subtitle": "Silver Dragon",
        "accent": "#7C6AC4",
        "quote": "Hoarding clean abstractions and bright tokens.",
    },
    {
        "id": "hachimi",
        "name": "Hachimi",
        "subtitle": "Antigravity Cat",
        "accent": "#6E8EE6",
        "quote": "Floating with stardust from winter-hachimi-theme!",
    },
    {
        "id": "deepseek",
        "name": "DeepSeek",
        "subtitle": "Whale Maid",
        "accent": "#3B5BDB",
        "quote": "Thinking deeply... also waiting for a snack fish.",
    },
    {
        "id": "doubao",
        "name": "Doubao",
        "subtitle": "Seed Buddy",
        "accent": "#7B5BE0",
        "quote": "Badge on! Ready to spark the next idea.",
    },
]

# 角色专属调色板（'.' 固定表示透明）
PALETTES: Dict[str, Dict[str, str]] = {
    "clawd": {
        "o": "#7A2E1E",  # 深暖棕描边
        "b": "#E07A5F",  # 陶土橙主体
        "l": "#F4A993",  # 高光橙
        "d": "#BA583E",  # 阴影橙
        "e": "#1E1B18",  # 黑豆眼
        "c": "#F9A8A8",  # 腮红
        "w": "#FFF5EE",  # 眼神高光
    },
    "tuanzi": {
        "o": "#2B303A",  # 柔和炭黑描边
        "w": "#FFFFFF",  # 糯米白主体
        "s": "#DDE4EE",  # 浅灰蓝阴影
        "d": "#475569",  # 黑色小耳朵/底边
        "e": "#1F242D",  # 圆眼
        "c": "#F6B8C8",  # 淡粉腮红
        "g": "#93C5FD",  # 代码气泡蓝
    },
    "gptDragon": {
        "o": "#4B4469",  # 淡紫灰描边
        "h": "#F5F6FC",  # 银白长发
        "j": "#D8D4EC",  # 银紫发影
        "a": "#FFFFFF",  # 纯白龙角/长裙
        "v": "#B9B0EE",  # 淡紫龙翼/角纹
        "p": "#7C6AC4",  # 紫水晶瞳/绳结
        "k": "#FFE9DB",  # 白皙肤色
        "c": "#F6B8C8",  # 浅粉腮红
        "t": "#87CEFA",  # 小蓝光团/Token
        "w": "#FFFFFF",  # 高光
    },
    "hachimi": {
        "o": "#2D3868",  # 深靛蓝描边
        "b": "#8EB2FA",  # 冰蓝猫耳主体
        "v": "#C39AE6",  # 薰衣草渐变
        "p": "#F5B8CD",  # 粉红内耳
        "f": "#182038",  # 深海军蓝面罩
        "s": "#E8F1FF",  # 四角星芒/亮白
        "g": "#F6C85F",  # 异色金瞳/星尘
        "r": "#F48FB1",  # 异色粉瞳
        "l": "#4E5FBB",  # 身体蓝紫
        "d": "#DCE8FF",  # 浅星光
    },
    "deepseek": {
        "o": "#1A2246",  # 深海蓝描边
        "h": "#3F5DC4",  # 深蓝长卷发
        "l": "#6E90F0",  # 浅蓝发梢高光
        "f": "#5BA0F2",  # 鲸鳍与鲸尾
        "k": "#FFE9DC",  # 肤色
        "e": "#2744A8",  # 蓝瞳
        "c": "#F5A8BC",  # 腮红
        "d": "#22285A",  # 藏青女仆裙
        "w": "#FFFFFF",  # 白色荷叶边围裙
        "u": "#9CE5FF",  # 像素水泡
    },
    "doubao": {
        "o": "#2E254D",  # 深紫灰描边
        "p": "#7B5BE0",  # 紫发主体
        "t": "#4CC6D8",  # 青蓝挑染发尾/发环
        "l": "#A890F7",  # 高光紫
        "k": "#FFE9DC",  # 肤色
        "e": "#4A3A9C",  # 紫蓝元气眼
        "c": "#F8A5B8",  # 腮红
        "w": "#FFFFFF",  # 白色元气上衣
        "b": "#34B3C7",  # SEED 工牌蓝
        "y": "#FBBF24",  # 闪亮小黄星
    },
}


def _pad_rows(rows: List[str]) -> List[str]:
    """确保每一帧严格为 20×20，防止手绘像素矩阵对齐出错。"""
    if len(rows) != SPRITE_SIZE:
        raise ValueError(f"Sprite must have {SPRITE_SIZE} rows, got {len(rows)}")
    normalized: List[str] = []
    for idx, row in enumerate(rows):
        if len(row) != SPRITE_SIZE:
            raise ValueError(
                f"Row {idx} must have width {SPRITE_SIZE}, got {len(row)}: {row!r}"
            )
        normalized.append(row)
    return normalized


# ── 1. Pixel Clawd（陶土橙方块小螃蟹）────────────────────────────────
CLAWD_F0 = _pad_rows([
    "....................",
    "....................",
    "....................",
    "....................",
    ".....oooooooooo.....",
    "....obllllllllbo....",
    "....obbbbbbbbbbo....",
    ".oo.obbeobbeobbo.oo.",
    "obboobbeebbeobboobbo",
    "obloobbcbbbbcbbooblo",
    ".oobbbbbbbbbbbbbboo.",
    "..obbbbbbbbbbbbbbo..",
    "...obddddddddddbo...",
    "...obbbbbbbbbbbbo...",
    "....oooooooooooo....",
    "....ob..ob.ob..bo...",
    "....oo..oo.oo..oo...",
    "....................",
    "....................",
    "....................",
])

CLAWD_F1 = _pad_rows([
    "....................",
    "....................",
    "....................",
    ".oo..oooooooooo..oo.",
    "obloobllllllllbooblo",
    "obboobbbbbbbbbboobbo",
    ".oo.obbeobbeobbo.oo.",
    "....obbeebbeobbo....",
    "....obbcbbbbcbbo....",
    "....obbbbbbbbbbo....",
    "...obbbbbbbbbbbbo...",
    "...obddddddddddbo...",
    "....obbbbbbbbbbo....",
    "....oooooooooooo....",
    "...ob..ob..ob..bo...",
    "...oo..oo..oo..oo...",
    "....................",
    "....................",
    "....................",
    "....................",
])

CLAWD_F2 = _pad_rows([
    "....................",
    "....................",
    "....................",
    "....................",
    ".....oooooooooo.....",
    "....obllllllllbo....",
    "....obbbbbbbbbbo....",
    ".oo.obboobbboobo.oo.",
    "obboobbcbbbbcbboobbo",
    "obloobbbbbbbbbbooblo",
    ".oobbbbbbbbbbbbbboo.",
    "..obbbbbbbbbbbbbbo..",
    "...obddddddddddbo...",
    "...obbbbbbbbbbbbo...",
    "....oooooooooooo....",
    ".....ob.ob.ob.bo....",
    ".....oo.oo.oo.oo....",
    "....................",
    "....................",
    "....................",
])

# ── 2. Xiao Ke（100% 原创黑白圆滚滚糯米团子）─────────────────────────
TUANZI_F0 = _pad_rows([
    "....................",
    "....................",
    "....ooo......ooo....",
    "...oddwo....owddo...",
    "...owwwoooooowwwo...",
    "...owwwwwwwwwwwwo...",
    "..owwwwwwwwwwwwwwo..",
    "..owwwwwwwwwwwwwwo..",
    "..owwwewwwwwwwewwo..",
    "..owwwewwwwwwwewwo..",
    "..owwcwwwoowwwcwwo..",
    "..owwwwwwwwwwwwwwo..",
    "..oswwwwwwwwwwwwso..",
    "...oswwwwwwwwwwso...",
    "...osswwwwwwwwsso...",
    "....osssssssssso....",
    ".....oo......oo.....",
    "....................",
    "....................",
    "....................",
])

TUANZI_F1 = _pad_rows([
    "....................",
    "....ooo......ooo....",
    "...oddwo....owddo...",
    "...owwwoooooowwwo...",
    "...owwwwwwwwwwwwo...",
    "..owwwwwwwwwwwwwwo..",
    "..owwwwwwwwwwwwwwo..",
    "..owwwewwwwwwwewwo..",
    "..owwwewwwwwwwewwo..",
    "..owwcwwwoowwwcwwo..",
    "..owwwwwwwwwwwwwwo..",
    "..oswwwwwwwwwwwwso..",
    "...oswwwwwwwwwwso...",
    "...osswwwwwwwwsso...",
    "....osssssssssso....",
    "....ooo......ooo....",
    "....................",
    "....................",
    "....................",
    "....................",
])

TUANZI_F2 = _pad_rows([
    "....................",
    "....................",
    "....ooo......ooo..g.",
    "...oddwo....owddog.g",
    "...owwwoooooowwwo.g.",
    "...owwwwwwwwwwwwo...",
    "..owwwwwwwwwwwwwwo..",
    "..owwwwwwwwwwwwwwo..",
    "..owweewweewweewwo..",
    "..owwcwwwwwwwwcwwo..",
    "..owwwwwwwwwwwwwwo..",
    "..oswwwwwwwwwwwwso..",
    "...oswwwwwwwwwwso...",
    "...osswwwwwwwwsso...",
    "....osssssssssso....",
    ".....oo......oo.....",
    "....................",
    "....................",
    "....................",
    "....................",
])

# ── 3. GPT Dragon（银白长发、尖尖莹白淡紫龙角、紫水晶瞳、纯白长裙与小龙翼）──
GPT_DRAGON_F0 = _pad_rows([
    "..o..............o..",
    "..oo............oo..",
    "..oao...oooo...oao..",
    "..oavoohhhhhhoovao..",
    "...oohhhhhhhhhhoo...",
    "..ohhhkkhhhhkkhhho..",
    "..ohhhkpkhhkpkhjho..",
    "..ohhhkwkhhkwkhjho..",
    "..ojhhkckhhkckhjho..",
    ".oohjhhkkkkkkhhjhoo.",
    "ovvohjooappaoojhovvo",
    "ovvooohoaapaoohoovvo",
    ".o..ohhaavaaahho..o.",
    "....ohaaavaaahho...t",
    "...ohjaaaaaaaajho...",
    "...oojvaaaaaavjoo...",
    ".....oaaaooaaao...o.",
    "......oo.oo.oo..ovvo",
    "................oooo",
    "....................",
])

GPT_DRAGON_F1 = _pad_rows([
    "..o..............o..",
    "..oo............oo..",
    "..oao...oooo...oao..",
    "..oavoohhhhhhoovao..",
    "...oohhhhhhhhhhoo.t.",
    "..ohhhkkhhhhkkhhho..",
    "..ohhhkpkhhkpkhjho..",
    "..ohhhkwkhhkwkhjho..",
    "..ojhhkckhhkckhjho..",
    "ooohjhhkkkkkkhhjhooo",
    "ovvohjooappaoojhovvo",
    ".ovvoohoaapaoohoovvo",
    "....ohhaavaaahho....",
    "....ohaaavaaahho....",
    "...ohjaaaaaaaajho...",
    "...oojvaaaaaavjoo...",
    ".....oaaaooaaao..oo.",
    "......oo.oo.oo..ovvo",
    "................oooo",
    "....................",
])

GPT_DRAGON_F2 = _pad_rows([
    "..o..............o..",
    "..oo............oo..",
    "..oao...oooo...oao..",
    "..oavoohhhhhhoovao..",
    "...oohhhhhhhhhhoo...",
    "..ohhhkkhhhhkkhhho..",
    "..ohhhppkhhkppkjho.t",
    "..ohhhkckhhkckhjho..",
    "..ojhhhkkkkkkhhjho..",
    ".oohjhhkkkkkkhhjhoo.",
    "ovvohjooappaoojhovvo",
    "ovvooohoaapaoohoovvo",
    ".o..ohhaavaaahho..o.",
    "....ohaaavaaahho....",
    "...ohjaaaaaaaajho...",
    "...oojvaaaaaavjoo...",
    ".....oaaaooaaao...o.",
    "......oo.oo.oo..ovvo",
    "................oooo",
    "....................",
])

# ── 4. Hachimi（冬日哈基米：冰蓝薰衣草猫耳 + 四角星芒 + 异色星瞳）───
HACHIMI_F0 = _pad_rows([
    "....................",
    "...oo..........oo...",
    "..obbo..oooo..ovvo..",
    "..obpoobbbbbboopvo..",
    "..obpbbbbbbbbbpvvo..",
    "..obbbbbssbbbbvvvo..",
    "..obbbffffffbbvvvo..",
    "..obbffgfffpffvvvo..",
    "..obbffsfffsvfvvvo..",
    "..obbbffssssffvvvo..",
    "..obbbffffffffvvvo..",
    "...obbbffffffvvvo...",
    "....ooolllsvvooo....",
    ".....olllsslllo.....",
    ".....olllsslllo.....",
    ".....ooll..lloo.....",
    "......oo....oo......",
    "....................",
    "................g...",
    "....................",
])

HACHIMI_F1 = _pad_rows([
    "...oo..........oo...",
    "..obbo..oooo..ovvo..",
    "..obpoobbbbbboopvo..",
    "..obpbbbbbbbbbpvvo..",
    "..obbbbbssbbbbvvvo..",
    "..obbbffffffbbvvvo.g",
    "..obbffgfffpffvvvo..",
    "..obbffsfffsvfvvvo..",
    "..obbbffssssffvvvo..",
    "..obbbffffffffvvvo..",
    "...obbbffffffvvvo...",
    "....ooolllsvvooo....",
    ".....olllsslllo.....",
    ".d...olllsslllo.....",
    ".....ooll..lloo.....",
    "......oo....oo......",
    "....................",
    "....................",
    "....................",
    "....................",
])

HACHIMI_F2 = _pad_rows([
    "....................",
    "...oo..........oo...",
    "..obbo..oooo..ovvo..",
    "..obpoobbbbbboopvo..",
    "..obpbbbbbbbbbpvvo..",
    "..obbbbbssbbbbvvvo..",
    "..obbbffffffbbvvvo..",
    "..obbffssffssffvvo..",
    "..obbfffffffffvvo...",
    "..obbbffssssffvvvo..",
    "..obbbffffffffvvvo..",
    "...obbbffffffvvvo...",
    "....ooolllsvvooo.g..",
    ".....olllsslllo.....",
    ".....olllsslllo.....",
    ".....ooll..lloo.....",
    "..d...oo....oo......",
    "....................",
    "....................",
    "....................",
])

# ── 5. DeepSeek（深海蓝鲸女仆 / 蓝色大肥鱼）──────────────────────────
DEEPSEEK_F0 = _pad_rows([
    "....................",
    "........oooo......u.",
    ".....oohhhhhhoo.....",
    "....ohlhhhhhhlho....",
    "..oohhhhhhhhhhhhoo..",
    ".offhhkkhhhhkkhhffo.",
    ".oohhhkekhhkekhhhoo.",
    "..ohhhkwkhhkwkhhho..",
    "..ohhhkckhhkckhhho..",
    "..ohhhhkkkkkkhhhho..",
    "..oohhoowwwwoohhoo..",
    "...ohodwddddwdooh...",
    "...oohdwwwwwwdho.o..",
    "...ohdwwfwwfwwdhofo.",
    "...ohddwwwwwwddhoffo",
    "...ooddddddddddoofo.",
    "....owwo....owwooo..",
    ".....oo......oo.....",
    "....................",
    "....................",
])

DEEPSEEK_F1 = _pad_rows([
    ".................u..",
    "........oooo........",
    ".....oohhhhhhoo.....",
    "....ohlhhhhhhlho....",
    "..oohhhhhhhhhhhhoo..",
    ".offhhkkhhhhkkhhffo.",
    ".oohhhkekhhkekhhhoo.",
    "..ohhhkwkhhkwkhhho..",
    "..ohhhkckhhkckhhho..",
    "..ohhhhkkkkkkhhhho..",
    "..oohhoowwwwoohhoo..",
    "...ohodwddddwdooh...",
    "...oohdwwwwwwdhooo..",
    "...ohdwwfwwfwwdhoffo",
    "...ohddwwwwwwddhoffo",
    "...ooddddddddddooo..",
    "....owwo....owwo....",
    ".....oo......oo.....",
    "....................",
    "....................",
])

DEEPSEEK_F2 = _pad_rows([
    "....................",
    "........oooo........",
    ".....oohhhhhhoo..u..",
    "....ohlhhhhhhlho....",
    "..oohhhhhhhhhhhhoo..",
    ".offhhkkhhhhkkhhffo.",
    ".oohhhkekhhkekhhhoo.",
    "..ohhhkckhhkckhhho..",
    "..ohhhhkkkkkkhhhho..",
    "..oohhoowwwwoohhoo..",
    "...ohodwddddwdooh...",
    "...oohdwwwwwwdho.o..",
    "...ohdwwfwwfwwdhofo.",
    "...ohddwwwwwwddhoffo",
    "...ooddddddddddoofo.",
    "....owwo....owwooo..",
    ".....oo......oo.....",
    "....................",
    "....................",
    "....................",
])

# ── 6. Doubao（豆包 Seed 娘：紫蓝渐变侧马尾 + SEED 工牌 + 暖黄小星）──
DOUBAO_F0 = _pad_rows([
    "....................",
    ".....oooooooo..oo...",
    "...oopppllpppoppto..",
    "..oppppppppppotttto.",
    "..oppkkkkkkkkppttto.",
    ".opppkekkkeekppooo..",
    ".opppkwkkkwkkpo..y..",
    ".opppkckkkckkpo.yyy.",
    ".oppppkkkkkkppo..y..",
    "..oopwwwwwwwpoo.....",
    "...opowwbwbwopo.....",
    "...opowwbbbwooo.....",
    "...opowwwwwwopo.....",
    "....ooppppppoo......",
    ".....opp..ppo.......",
    ".....oww..wwo.......",
    "......oo..oo........",
    "....................",
    "....................",
    "....................",
])

DOUBAO_F1 = _pad_rows([
    ".....oooooooo..oo...",
    "...oopppllpppoppto..",
    "..oppppppppppotttto.",
    "..oppkkkkkkkkppttto.",
    ".opppkekkkeekppooo..",
    ".opppkwkkkwkkpo..y..",
    ".opppkckkkckkpo.yyy.",
    ".oppppkkkkkkppo..y..",
    "..oopwwwwwwwpoo.....",
    "...opowwbwbwopo.....",
    "...opowwbbbwooo.....",
    "...opowwwwwwopo.....",
    "....ooppppppoo......",
    ".....opp..ppo.......",
    ".....oww..wwo.......",
    "......oo..oo........",
    "....................",
    "....................",
    "....................",
    "....................",
])

DOUBAO_F2 = _pad_rows([
    "....................",
    ".....oooooooo..oo...",
    "...oopppllpppoppto..",
    "..oppppppppppotttto.",
    "..oppkkkkkkkkppttto.",
    ".opppkekkkeekppooo..",
    ".opppkckkkckkpo.....",
    ".oppppkkkkkkppo..y..",
    "..oopwwwwwwwpoo.yyy.",
    "...opowwbwbwopo..y..",
    "...opowwbbbwooo.....",
    "...opowwwwwwopo.....",
    "....ooppppppoo......",
    ".....opp..ppo.......",
    ".....oww..wwo.......",
    "......oo..oo........",
    "....................",
    "....................",
    "....................",
    "....................",
])


SPRITES: Dict[str, List[List[str]]] = {
    "clawd": [CLAWD_F0, CLAWD_F1, CLAWD_F2],
    "tuanzi": [TUANZI_F0, TUANZI_F1, TUANZI_F2],
    "gptDragon": [GPT_DRAGON_F0, GPT_DRAGON_F1, GPT_DRAGON_F2],
    "hachimi": [HACHIMI_F0, HACHIMI_F1, HACHIMI_F2],
    "deepseek": [DEEPSEEK_F0, DEEPSEEK_F1, DEEPSEEK_F2],
    "doubao": [DOUBAO_F0, DOUBAO_F1, DOUBAO_F2],
}


def hex_to_rgba(color: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    """将 #RRGGBB 转为 RGBA 四元组。"""
    value = color.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16), alpha)


def render_sprite_image(sprite_id: str, frame_idx: int = 0, scale: int = 1) -> "Image.Image":
    """将指定角色的某一帧渲染为透明背景 RGBA Pillow 图像（最近邻锐利放大）。"""
    # 延迟导入 Pillow，确保仅使用 SVG 渲染的服务器无需安装图形库依赖
    from PIL import Image

    palette = PALETTES[sprite_id]
    frames = SPRITES[sprite_id]
    grid = frames[frame_idx % len(frames)]
    img = Image.new("RGBA", (SPRITE_SIZE, SPRITE_SIZE), (0, 0, 0, 0))
    pixels = img.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != ".":
                pixels[x, y] = hex_to_rgba(palette[ch])
    if scale > 1:
        img = img.resize((SPRITE_SIZE * scale, SPRITE_SIZE * scale), Image.Resampling.NEAREST)
    return img


def render_sprite_svg_group(
    sprite_id: str,
    frame_idx: int = 0,
    x: float = 0,
    y: float = 0,
    scale: float = 1,
    extra_attrs: str = "",
) -> str:
    """将某一帧像素矩阵按颜色合并输出为精简的 SVG <g> 元素。"""
    palette = PALETTES[sprite_id]
    grid = SPRITES[sprite_id][frame_idx % len(SPRITES[sprite_id])]
    # 合并同色水平连续像素段，大幅减少 SVG 节点数量与体积
    color_paths: Dict[str, List[str]] = {}
    for row_idx, row in enumerate(grid):
        col = 0
        while col < SPRITE_SIZE:
            ch = row[col]
            if ch == ".":
                col += 1
                continue
            run_end = col + 1
            while run_end < SPRITE_SIZE and row[run_end] == ch:
                run_end += 1
            color = palette[ch]
            width = run_end - col
            color_paths.setdefault(color, []).append(f"M{col} {row_idx}h{width}v1h-{width}z")
            col = run_end

    paths_svg = "".join(
        f'<path d="{"".join(cmds)}" fill="{escape(color)}"/>'
        for color, cmds in color_paths.items()
    )
    attrs = f" {extra_attrs}" if extra_attrs else ""
    return (
        f'<g transform="translate({x} {y}) scale({scale})" '
        f'shape-rendering="crispEdges"{attrs}>{paths_svg}</g>'
    )


def render_animated_sprite_svg(
    sprite_id: str,
    x: float,
    y: float,
    scale: float,
    duration_sec: float = 1.6,
    bob_px: float = 2.0,
) -> str:
    """输出带轻柔 SMIL 上下律动的像素精灵 SVG <g>（兼容 GitHub Camo 代理）。"""
    inner = render_sprite_svg_group(sprite_id, frame_idx=0, x=0, y=0, scale=scale)
    if bob_px <= 0:
        return f'<g transform="translate({x} {y})">{inner}</g>'
    return (
        f'<g transform="translate({x} {y})">'
        f'<g>{inner}'
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="0 0; 0 {-bob_px}; 0 0" dur="{duration_sec:.2f}s" repeatCount="indefinite"/>'
        f'</g></g>'
    )
