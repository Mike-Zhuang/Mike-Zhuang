"""一键生成 GitHub 主页 Demo 全套像素动图 GIF 与亮/暗双模式 SVG 资产。

输出目录：
- /Users/mike/Mike-Zhuang/assets/（全部 README 直接引用的 GIF 与 SVG）
- /Users/mike/.gemini/antigravity/brain/e3ebb3f0-9d22-4a64-843d-645240664535/scratch/sprites-sheet.png（视觉校验拼图）
"""

from __future__ import annotations

import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List

from PIL import Image, ImageDraw

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
SCRATCH_DIR = Path(
    "/Users/mike/.gemini/antigravity/brain/e3ebb3f0-9d22-4a64-843d-645240664535/scratch"
)

# 确保可导入同目录模块
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pet_card_svg import BUTTON_META, render_live_pet_card_svg, render_pet_button_svg
from sprites_data import (
    SPRITE_SIZE,
    SQUAD_ROSTER,
    render_animated_sprite_svg,
    render_sprite_image,
    render_sprite_svg_group,
)


def _save_transparent_gif(frames: List[Image.Image], output_path: Path, duration_ms: int) -> None:
    """将 RGBA 帧序列保存为干净无残影的透明 GIF（disposal=2）。"""
    palette_frames: List[Image.Image] = []
    for frame in frames:
        rgba = frame.convert("RGBA")
        alpha = rgba.getchannel("A")
        # 量化 RGB 并为索引 255 预留透明槽位，避免透明边缘出现黑边或残影
        rgb = rgba.convert("RGB")
        quantized = rgb.quantize(colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        mask = Image.eval(alpha, lambda a: 255 if a <= 128 else 0)
        quantized.paste(255, mask)
        quantized.info["transparency"] = 255
        palette_frames.append(quantized)

    palette_frames[0].save(
        output_path,
        save_all=True,
        append_images=palette_frames[1:],
        duration=duration_ms,
        loop=0,
        disposal=2,
        transparency=255,
        optimize=False,
    )


def _draw_pixel_sparkle(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: tuple, size: int = 2) -> None:
    """绘制十字星芒小像素粒子。"""
    draw.rectangle([cx - size, cy, cx + size, cy], fill=color)
    draw.rectangle([cx, cy - size, cx, cy + size], fill=color)


def _generate_inspection_sheet() -> None:
    """输出 6×3 放大精灵校验拼图，便于肉眼检查每只 AI 萌宠/娘化角色细节。"""
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    scale = 6
    cell_w = SPRITE_SIZE * scale + 36
    cell_h = SPRITE_SIZE * scale + 48
    cols = 3
    rows = len(SQUAD_ROSTER)
    sheet = Image.new("RGBA", (cols * cell_w + 40, rows * cell_h + 60), (245, 247, 252, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 18), "Mike's AI Squad - 20x20 Original Pixel Sprites (x6 zoom)", fill=(30, 41, 59, 255))

    for row_idx, member in enumerate(SQUAD_ROSTER):
        sid = member["id"]
        for col_idx in range(cols):
            x0 = 20 + col_idx * cell_w
            y0 = 46 + row_idx * cell_h
            # 浅棋盘格底板方便检查透明边缘
            draw.rounded_rectangle(
                [x0, y0, x0 + cell_w - 16, y0 + cell_h - 16],
                radius=10,
                fill=(255, 255, 255, 255),
                outline=(203, 213, 225, 255),
                width=2,
            )
            sprite = render_sprite_image(sid, frame_idx=col_idx, scale=scale)
            sheet.alpha_composite(sprite, (x0 + 10, y0 + 8))
            draw.text(
                (x0 + 12, y0 + SPRITE_SIZE * scale + 12),
                f"{member['name']} · f{col_idx}",
                fill=(51, 65, 85, 255),
            )

    out = SCRATCH_DIR / "sprites-sheet.png"
    sheet.save(out)
    print(f"Generated inspection sheet: {out}")


def _generate_squad_parade_gif() -> None:
    """生成 540×96 px、16 帧的 6 人像素天团列队动态 GIF。"""
    width, height = 540, 96
    scale = 3
    sprite_px = SPRITE_SIZE * scale
    spacing = 86
    base_x = 18
    base_y = 22
    total_frames = 16
    frames: List[Image.Image] = []

    for f in range(total_frames):
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        for idx, member in enumerate(SQUAD_ROSTER):
            phase = (f + idx * 2) % total_frames
            # 温和弹性律动（Hachimi 反重力幅度略大）
            bob = round(math.sin((phase / total_frames) * math.tau) * (4.0 if member["id"] == "hachimi" else 2.2))
            if phase in (4, 5, 12, 13):
                sprite_frame = 1
            elif phase in (7, 15):
                sprite_frame = 2
            else:
                sprite_frame = 0

            sx = base_x + idx * spacing
            sy = base_y + bob

            # 脚底柔和像素投影，随着起跳微微缩小
            shadow_w = 18 - max(0, -bob)
            shadow_cx = sx + sprite_px // 2
            draw.rounded_rectangle(
                [shadow_cx - shadow_w, 81, shadow_cx + shadow_w, 86],
                radius=3,
                fill=(130, 148, 185, 95),
            )

            sprite = render_sprite_image(member["id"], frame_idx=sprite_frame, scale=scale)
            canvas.alpha_composite(sprite, (sx, sy))

            # 错峰小星尘/气泡彩蛋
            if member["id"] == "hachimi" and f % 4 < 2:
                _draw_pixel_sparkle(draw, sx + 54, sy + 4, (131, 171, 235, 255), 3)
            elif member["id"] == "gptDragon" and f % 8 < 4:
                _draw_pixel_sparkle(draw, sx + 52, sy + 2, (167, 139, 250, 255), 2)
            elif member["id"] == "deepseek" and f % 6 < 3:
                draw.ellipse([sx + 50, sy - 2, sx + 57, sy + 5], outline=(91, 160, 242, 235), width=2)
            elif member["id"] == "doubao" and f % 5 < 2:
                _draw_pixel_sparkle(draw, sx + 54, sy + 8, (251, 191, 36, 255), 2)

        frames.append(canvas)

    out = ASSETS_DIR / "squad-parade.gif"
    _save_transparent_gif(frames, out, duration_ms=140)
    print(f"Generated {out.name} ({out.stat().st_size / 1024:.1f} KB)")


def _write_svg(filename: str, content: str) -> None:
    """写出 UTF-8 SVG 并进行严格的 XML 语法校验。"""
    path = ASSETS_DIR / filename
    ET.fromstring(content.encode("utf-8"))
    path.write_text(content, encoding="utf-8")


def _generate_typing_svgs() -> None:
    """生成亮暗双模式 SMIL 轮播标语 SVG（无脚本，兼容 GitHub Camo）。"""
    lines = [
        "Robotics &amp; Embodied AI @ Tongji Guohao College",
        "Multimodal 3D Semantics · Fluid &amp; Traffic Simulation",
        "Building inspectable systems with my AI pixel squad",
    ]
    for theme in ("light", "dark"):
        text_color = "#3B4A6B" if theme == "light" else "#C2D2F2"
        cursor_color = "#6E8EE6" if theme == "light" else "#83ABEB"
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="600" height="34" viewBox="0 0 600 34" role="img" aria-label="Profile tagline">
  <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="14" font-weight="500" fill="{text_color}">
    <text x="300" y="22" text-anchor="middle" opacity="0">
      {lines[0]}
      <animate attributeName="opacity" values="0;1;1;0;0;0;0;0;0" keyTimes="0;0.04;0.29;0.33;0.34;0.66;0.67;0.99;1" dur="10.5s" repeatCount="indefinite"/>
    </text>
    <text x="300" y="22" text-anchor="middle" opacity="0">
      {lines[1]}
      <animate attributeName="opacity" values="0;0;0;0;1;1;0;0;0" keyTimes="0;0.33;0.34;0.38;0.42;0.62;0.66;0.99;1" dur="10.5s" repeatCount="indefinite"/>
    </text>
    <text x="300" y="22" text-anchor="middle" opacity="0">
      {lines[2]}
      <animate attributeName="opacity" values="0;0;0;0;0;0;1;1;0" keyTimes="0;0.33;0.66;0.67;0.71;0.75;0.79;0.96;1" dur="10.5s" repeatCount="indefinite"/>
    </text>
  </g>
  <rect x="582" y="10" width="2.5" height="15" rx="1" fill="{cursor_color}">
    <animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/>
  </rect>
</svg>'''
        _write_svg(f"typing-{theme}.svg", svg)


def _generate_pill_buttons() -> None:
    """仿 lizzij 柔和马卡龙色胶囊按钮（亮暗双模式）。"""
    buttons = [
        (
            "website",
            "mikezhuang.cn",
            136,
            {"light": ("#DCE8FF", "#2D4A9A"), "dark": ("#24355C", "#CFE0FF")},
            '<circle cx="8" cy="8" r="5.5" fill="none" stroke="currentColor" stroke-width="1.5"/>'
            '<path d="M2.8 8h10.4M8 2.5c1.8 1.6 1.8 9.4 0 11M8 2.5c-1.8 1.6-1.8 9.4 0 11" fill="none" stroke="currentColor" stroke-width="1.2"/>',
        ),
        (
            "email",
            "Email",
            96,
            {"light": ("#FBE0E9", "#8E2D52"), "dark": ("#472739", "#FBD0DF")},
            '<rect x="2.2" y="4" width="11.6" height="8" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.5"/>'
            '<path d="M2.8 4.8 8 8.8l5.2-4" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>',
        ),
        (
            "linkedin",
            "LinkedIn",
            108,
            {"light": ("#DFF1EE", "#245E5A"), "dark": ("#1E3B3E", "#C1ECE6")},
            '<rect x="2.5" y="2.5" width="11" height="11" rx="2" fill="none" stroke="currentColor" stroke-width="1.4"/>'
            '<circle cx="5.6" cy="5.8" r="0.9" fill="currentColor"/>'
            '<path d="M5.6 7.8v3.1M8.2 10.9V8.5a1.3 1.3 0 0 1 2.6 0v2.4" fill="none" stroke="currentColor" stroke-width="1.35" stroke-linecap="round"/>',
        ),
        (
            "hachimi",
            "Winter Hachimi",
            144,
            {"light": ("#EAE2FC", "#533A99"), "dark": ("#2D254D", "#E1D6FF")},
            '<path d="M8 2.2c.4 3 1.8 4.4 4.8 4.8-3 .4-4.4 1.8-4.8 4.8-.4-3-1.8-4.4-4.8-4.8 3-.4 4.4-1.8 4.8-4.8z" fill="currentColor"/>',
        ),
    ]

    for slug, label, width, colors, icon_svg in buttons:
        for theme in ("light", "dark"):
            bg, fg = colors[theme]
            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="30" viewBox="0 0 {width} 30" role="img" aria-label="{label}">
  <rect width="{width}" height="30" rx="15" fill="{bg}"/>
  <g transform="translate(12 7)" color="{fg}" style="color:{fg}">{icon_svg.replace("currentColor", fg)}</g>
  <text x="{34 + (width - 42) / 2}" y="19.5" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12" font-weight="600" fill="{fg}">{label}</text>
</svg>'''
            _write_svg(f"btn-{slug}-{theme}.svg", svg)


def _generate_profile_cards() -> None:
    """仿 aw-snap 的 Fastfetch 风格像素终端名片（亮暗双模式）。"""
    rows = [
        ("edu", "Tongji Univ. · Guohao College (Robotics) · GPA 4.67/5.00"),
        ("global", "UC Berkeley Summer '26 (3.871) · Oxford Winter '26 (A+)"),
        ("focus", "Embodied AI · Semantic 3D (3DGS→BIM) · CFD &amp; Traffic Sim"),
        ("stack", "Python · C++ · TypeScript · PyTorch · Unity · FastAPI · Docker"),
        ("honors", "Shanghai AI Agent 1st Prize · National Rail Silver · 2 Copyrights"),
        ("langs", "Chinese (Native) · English (IELTS 8.0 / CEFR C1)"),
    ]

    for theme in ("light", "dark"):
        if theme == "light":
            bg, border, card_bg, title, key_col, val_col, rule_col, badge_bg, badge_fg = (
                "#F7F9FE",
                "#D5DFF2",
                "#FFFFFF",
                "#1E293B",
                "#4E5FBB",
                "#334155",
                "#CBD5E1",
                "#E6EEFD",
                "#3B55A8",
            )
        else:
            bg, border, card_bg, title, key_col, val_col, rule_col, badge_bg, badge_fg = (
                "#111626",
                "#28334E",
                "#171E32",
                "#E8EEFC",
                "#83ABEB",
                "#CBD5E1",
                "#334155",
                "#222E4D",
                "#A8C7FA",
            )

        rows_svg = []
        for idx, (key, value) in enumerate(rows):
            ry = 76 + idx * 21
            rows_svg.append(
                f'<text x="236" y="{ry}" font-size="11.5" font-weight="700" fill="{key_col}">{key}</text>'
                f'<line x1="286" y1="{ry - 3.5}" x2="314" y2="{ry - 3.5}" stroke="{rule_col}" stroke-dasharray="2 3" stroke-width="1"/>'
                f'<text x="322" y="{ry}" font-size="11.5" fill="{val_col}">{value}</text>'
            )

        hachimi_badge = render_animated_sprite_svg("hachimi", x=66, y=42, scale=4.2, duration_sec=2.1, bob_px=3.0)
        clawd_mini = render_sprite_svg_group("clawd", frame_idx=0, x=146, y=118, scale=1.8)
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="214" viewBox="0 0 820 214" role="img" aria-label="Mike profile card">
  <rect x="0.75" y="0.75" width="818.5" height="212.5" rx="16" fill="{bg}" stroke="{border}" stroke-width="1.5"/>
  <!-- 左侧冬日像素徽章 -->
  <rect x="20" y="20" width="190" height="174" rx="14" fill="{card_bg}" stroke="{border}" stroke-width="1"/>
  <circle cx="115" cy="96" r="56" fill="{badge_bg}" opacity="0.75"/>
  {hachimi_badge}
  {clawd_mini}
  <text x="115" y="168" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" font-weight="700" fill="{badge_fg}">TONGJI · GUOHAO</text>
  <text x="115" y="182" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="9.5" fill="{val_col}">Shanghai, China</text>

  <!-- 右侧终端信息 -->
  <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace">
    <text x="236" y="42" font-size="16" font-weight="700" fill="{title}">mike<tspan fill="{key_col}">@</tspan>tongji</text>
    <rect x="372" y="27" width="112" height="20" rx="10" fill="{badge_bg}"/>
    <text x="428" y="41" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="10.5" font-weight="600" fill="{badge_fg}">Project Lead</text>
    <line x1="236" y1="54" x2="792" y2="54" stroke="{rule_col}" stroke-width="1"/>
    {"".join(rows_svg)}
    <!-- 底部像素配色色块 -->
    <g transform="translate(236 190)">
      <rect x="0" y="0" width="18" height="8" rx="4" fill="#E07A5F"/>
      <rect x="24" y="0" width="18" height="8" rx="4" fill="#64748B"/>
      <rect x="48" y="0" width="18" height="8" rx="4" fill="#B9B0EE"/>
      <rect x="72" y="0" width="18" height="8" rx="4" fill="#83ABEB"/>
      <rect x="96" y="0" width="18" height="8" rx="4" fill="#3B5BDB"/>
      <rect x="120" y="0" width="18" height="8" rx="4" fill="#4CC6D8"/>
      <text x="150" y="7.5" font-size="9.5" fill="{key_col}">palette: ai-pixel-squad</text>
    </g>
  </g>
</svg>'''
        _write_svg(f"profile-card-{theme}.svg", svg)


def _generate_project_cards() -> None:
    """仿 Jesseovo 的 6 张精致像素微缩项目卡片（266×68，亮暗双模式）。"""
    projects = [
        (
            "lbm",
            "LBM Fluid Simulator",
            "D2Q9 CFD · Vortex &amp; Airfoil",
            "#3B82F6",
            # 像素蓝青涡街图标
            '<path d="M2 5h4v1H2zM7 4h5v1H7zM1 8h5v1H1zM10 8h5v1h-5zM2 11h4v1H2zM7 12h5v1H7z" fill="#60A5FA"/>'
            '<path d="M6 6h4v4H6z" fill="#2563EB"/>'
            '<path d="M7 7h2v2H7z" fill="#BFDBFE"/>',
        ),
        (
            "twin",
            "Southwest Bldg No.1",
            "iS3 Digital Twin · MCP &amp; IoT",
            "#4E5FBB",
            # 像素历史建筑与传感器信号波
            '<path d="M8 1h1v2h2v1H5V3h2V1z" fill="#6366F1"/>'
            '<path d="M3 5h10v2H3z" fill="#4E5FBB"/>'
            '<path d="M4 7h8v7H4z" fill="#93A8E8"/>'
            '<path d="M6 9h1.5v2H6zM8.5 9H10v2H8.5zM7 12h2v2H7z" fill="#1E293B"/>',
        ),
        (
            "bim",
            "3DGS-to-BIM Pipeline",
            "Multimodal Semantic 3D",
            "#8B5CF6",
            # 像素点云变为 3D 立方体
            '<path d="M8 2l5 3v6l-5 3-5-3V5z" fill="#C4B5FD"/>'
            '<path d="M8 2l5 3-5 3-5-3z" fill="#8B5CF6"/>'
            '<path d="M8 8l5-3v6l-5 3z" fill="#6D28D9"/>'
            '<path d="M1 3h1v1H1zM2 12h1v1H2zM14 2h1v1h-1zM14 13h1v1h-1z" fill="#38BDF8"/>',
        ),
        (
            "ceac",
            "CEACStatusBot Web",
            "FastAPI · React · Visa Alerts",
            "#0EA5E9",
            # 像素护照与提醒小铃铛
            '<path d="M3 2h8v12H3z" fill="#0284C7"/>'
            '<path d="M4 3h6v10H4z" fill="#38BDF8"/>'
            '<circle cx="7" cy="7.5" r="2" fill="#E0F2FE"/>'
            '<path d="M12 9h3v4h-3z" fill="#FBBF24"/>'
            '<path d="M13 8h1v1h-1z" fill="#F59E0B"/>',
        ),
        (
            "hachimi",
            "Winter Hachimi Theme",
            "Antigravity Native Plugin",
            "#7C96E6",
            # 像素猫耳星芒小徽章
            '<path d="M3 2h2v2h6V2h2v9l-2 2H5l-2-2z" fill="#8EB2FA"/>'
            '<path d="M4 4h1v2H4zM11 4h1v2h-1z" fill="#F5B8CD"/>'
            '<path d="M5 7h6v4H5z" fill="#182038"/>'
            '<path d="M8 7.5v3M6.5 9h3" fill="none" stroke="#E8F1FF" stroke-width="1"/>',
        ),
        (
            "eventshock",
            "EventShock",
            "Multi-Agent Market Sim",
            "#E07A5F",
            # 像素折线与波动箭头
            '<path d="M2 13h12v1H2z" fill="#94A3B8"/>'
            '<path d="M2 10h2V8h2v2h2V6h2V4h2v2h2v1h-1V6h-2v2H9v3H7V9H5v2H2z" fill="#E07A5F"/>'
            '<path d="M11 3h3v3h-1V4h-2z" fill="#F2A68D"/>',
        ),
    ]

    for slug, title, desc, accent, icon in projects:
        for theme in ("light", "dark"):
            if theme == "light":
                bg, border, title_col, desc_col, icon_bg = "#FFFFFF", "#D8E1F0", "#1E293B", "#5B6B85", "#F1F5FC"
            else:
                bg, border, title_col, desc_col, icon_bg = "#161C2E", "#2B3652", "#E8EEFC", "#97A6C4", "#1F2842"

            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="266" height="68" viewBox="0 0 266 68" role="img" aria-label="{title}">
  <rect x="0.75" y="0.75" width="264.5" height="66.5" rx="12" fill="{bg}" stroke="{border}" stroke-width="1.3"/>
  <rect x="12" y="13" width="42" height="42" rx="9" fill="{icon_bg}"/>
  <g transform="translate(17 18) scale(2)" shape-rendering="crispEdges">
    {icon}
  </g>
  <rect x="12" y="59" width="42" height="2.5" rx="1.25" fill="{accent}" opacity="0.6"/>
  <g font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif">
    <text x="66" y="29" font-size="13" font-weight="650" fill="{title_col}">{title}</text>
    <text x="66" y="47" font-size="11" fill="{desc_col}">{desc}</text>
  </g>
</svg>'''
            _write_svg(f"card-{slug}-{theme}.svg", svg)


def _generate_live_pet_static_assets() -> None:
    """生成 Plan B 的静态降级预览卡片与 4 枚像素按钮（亮暗双模式）。"""
    preview_state: Dict[str, object] = {
        "xp": 286,
        "tokens_fed": 142,
        "head_pats": 98,
        "fish_tossed": 64,
        "active_buddy_idx": 3,
        "last_action": "Stardust boost from @visitor",
    }
    for theme in ("light", "dark"):
        _write_svg(
            f"live-pet-preview-{theme}.svg",
            render_live_pet_card_svg(preview_state, theme=theme, mode_label="AI SQUAD · READY"),
        )
        for action in BUTTON_META:
            _write_svg(f"pet-btn-{action}-{theme}.svg", render_pet_button_svg(action, theme=theme))


def _generate_lab_corner_svgs() -> None:
    """仿 Jesseovo little-corner，绘制 880×164 px 像素机器人与 AI 娘工位全景（亮暗双模式）。"""
    for theme in ("light", "dark"):
        is_dark = theme == "dark"
        sky = "#121B35" if is_dark else "#CDE4FC"
        sky_bottom = "#1E2A4D" if is_dark else "#EAF4FF"
        wall = "#101627" if is_dark else "#F6F8FD"
        border = "#28334E" if is_dark else "#D6E0F0"
        desk_top = "#283047" if is_dark else "#E7D5C2"
        desk_front = "#1D2436" if is_dark else "#CFAF90"
        win_frame = "#2E3A5C" if is_dark else "#B7C9E6"
        screen_bg = "#0F172A"
        lamp_glow = '<circle cx="808" cy="56" r="46" fill="#FBBF24" opacity="0.16"/>' if is_dark else ""
        sky_deco = (
            # 深夜弯月与闪烁星点
            '<circle cx="718" cy="36" r="11" fill="#FDE68A"/>'
            '<circle cx="723" cy="32" r="9" fill="#121B35"/>'
            '<rect x="646" y="24" width="3" height="3" fill="#E8EEFC"><animate attributeName="opacity" values="1;0.3;1" dur="2.1s" repeatCount="indefinite"/></rect>'
            '<rect x="678" y="42" width="2" height="2" fill="#A8C7FA"><animate attributeName="opacity" values="0.3;1;0.3" dur="2.8s" repeatCount="indefinite"/></rect>'
            '<rect x="698" y="20" width="2" height="2" fill="#FDE68A"><animate attributeName="opacity" values="1;0.4;1" dur="1.8s" repeatCount="indefinite"/></rect>'
            if is_dark
            else
            # 晴朗白云
            '<rect x="634" y="26" width="34" height="10" rx="5" fill="#FFFFFF" opacity="0.9"/>'
            '<rect x="644" y="20" width="18" height="10" rx="5" fill="#FFFFFF" opacity="0.9"/>'
            '<rect x="692" y="34" width="40" height="10" rx="5" fill="#FFFFFF" opacity="0.82"/>'
        )
        text_col = "#96A8CC" if is_dark else "#5B6B85"

        # 6 位 AI 小伙伴全部自然融入工位场景
        clawd_svg = render_animated_sprite_svg("clawd", x=228, y=76, scale=2.2, duration_sec=1.5, bob_px=1.5)
        tuanzi_svg = render_animated_sprite_svg("tuanzi", x=106, y=58, scale=2.2, duration_sec=2.1, bob_px=1.2)
        dragon_svg = render_animated_sprite_svg("gptDragon", x=374, y=24, scale=2.2, duration_sec=1.9, bob_px=2.0)
        hachimi_svg = render_animated_sprite_svg("hachimi", x=626, y=38, scale=2.4, duration_sec=2.2, bob_px=4.5)
        deepseek_svg = render_animated_sprite_svg("deepseek", x=482, y=68, scale=2.3, duration_sec=2.0, bob_px=1.8)
        doubao_svg = render_animated_sprite_svg("doubao", x=734, y=72, scale=2.3, duration_sec=1.7, bob_px=1.6)

        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="164" viewBox="0 0 880 164" role="img" aria-label="Mike's pixel robotics desk corner">
  <defs>
    <linearGradient id="skyGrad-{theme}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{sky}"/>
      <stop offset="100%" stop-color="{sky_bottom}"/>
    </linearGradient>
  </defs>
  <rect x="0.75" y="0.75" width="878.5" height="162.5" rx="16" fill="{wall}" stroke="{border}" stroke-width="1.5"/>

  <!-- 窗户 -->
  <rect x="606" y="14" width="150" height="82" rx="6" fill="url(#skyGrad-{theme})" stroke="{win_frame}" stroke-width="3"/>
  <line x1="681" y1="14" x2="681" y2="96" stroke="{win_frame}" stroke-width="2.5"/>
  <line x1="606" y1="55" x2="756" y2="55" stroke="{win_frame}" stroke-width="2.5"/>
  {sky_deco}

  <!-- 桌面 -->
  <rect x="18" y="114" width="844" height="14" rx="4" fill="{desk_top}"/>
  <rect x="18" y="128" width="844" height="22" rx="4" fill="{desk_front}"/>

  <!-- 左侧书堆与绿植 -->
  <rect x="34" y="88" width="40" height="26" rx="3" fill="#4F8F69"/>
  <rect x="38" y="70" width="12" height="18" rx="4" fill="#6BAE85"/>
  <rect x="52" y="64" width="14" height="24" rx="4" fill="#5A9F76"/>
  <rect x="92" y="96" width="66" height="10" rx="2" fill="#7C96E6"/>
  <rect x="98" y="106" width="60" height="8" rx="2" fill="#E07A5F"/>

  <!-- 机械臂小摆件 -->
  <g transform="translate(178 70)" shape-rendering="crispEdges">
    <rect x="6" y="38" width="24" height="6" fill="#64748B"/>
    <rect x="14" y="20" width="6" height="18" fill="#94A3B8"/>
    <rect x="16" y="12" width="18" height="6" fill="#6E8EE6"/>
    <rect x="32" y="10" width="6" height="10" fill="#CBD5E1"/>
  </g>

  <!-- 显示器（展示 LBM 蓝色涡街） -->
  <rect x="316" y="42" width="150" height="60" rx="6" fill="#334155" stroke="#475569" stroke-width="2"/>
  <rect x="324" y="49" width="134" height="46" rx="3" fill="{screen_bg}"/>
  <path d="M332 72 Q358 54 388 72 T448 72" fill="none" stroke="#60A5FA" stroke-width="2.5">
    <animate attributeName="opacity" values="0.65;1;0.65" dur="2.4s" repeatCount="indefinite"/>
  </path>
  <circle cx="370" cy="70" r="8" fill="#38BDF8" opacity="0.35"/>
  <circle cx="408" cy="74" r="7" fill="#818CF8" opacity="0.35"/>
  <rect x="378" y="102" width="26" height="12" fill="#475569"/>
  <rect x="364" y="110" width="54" height="4" rx="2" fill="#64748B"/>

  <!-- 玻璃小鱼缸 / 气泡装饰（给大肥鱼） -->
  <rect x="540" y="84" width="38" height="30" rx="4" fill="#93C5FD" opacity="0.35" stroke="#60A5FA" stroke-width="1.5"/>
  <circle cx="554" cy="96" r="2.2" fill="#E0F2FE">
    <animate attributeName="cy" values="102;88;102" dur="2.8s" repeatCount="indefinite"/>
  </circle>
  <circle cx="566" cy="100" r="1.6" fill="#E0F2FE">
    <animate attributeName="cy" values="106;90;106" dur="2.2s" repeatCount="indefinite"/>
  </circle>

  <!-- 咖啡杯与热气 -->
  <rect x="786" y="96" width="20" height="18" rx="3" fill="#FFFFFF" stroke="{border}" stroke-width="1.4"/>
  <rect x="806" y="100" width="5" height="9" rx="2" fill="none" stroke="{border}" stroke-width="1.4"/>
  <path d="M792 92 Q795 86 792 80" fill="none" stroke="{text_col}" stroke-width="1.5" opacity="0.6">
    <animate attributeName="opacity" values="0.2;0.75;0.2" dur="2.6s" repeatCount="indefinite"/>
  </path>
  <path d="M800 92 Q803 85 800 79" fill="none" stroke="{text_col}" stroke-width="1.5" opacity="0.5">
    <animate attributeName="opacity" values="0.7;0.2;0.7" dur="2.6s" repeatCount="indefinite"/>
  </path>

  <!-- 台灯 -->
  {lamp_glow}
  <rect x="818" y="108" width="24" height="6" rx="2" fill="#475569"/>
  <line x1="830" y1="108" x2="824" y2="54" stroke="#64748B" stroke-width="3"/>
  <polygon points="804,54 838,54 830,40 812,40" fill="#F59E0B"/>

  <!-- 6 位像素 AI 小伙伴 -->
  {tuanzi_svg}
  {clawd_svg}
  {dragon_svg}
  {deepseek_svg}
  {hachimi_svg}
  {doubao_svg}

  <!-- 场景签名 -->
  <text x="440" y="143" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10.5" fill="{text_col}">mike's quiet pixel lab · clawd · xiao ke · gpt dragon · hachimi · deepseek · doubao</text>
</svg>'''
        _write_svg(f"lab-corner-{theme}.svg", svg)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    _generate_inspection_sheet()
    _generate_squad_parade_gif()
    _generate_typing_svgs()
    _generate_pill_buttons()
    _generate_profile_cards()
    _generate_project_cards()
    _generate_live_pet_static_assets()
    _generate_lab_corner_svgs()
    print(f"All assets generated successfully in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
