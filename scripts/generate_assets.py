"""一键生成 GitHub 主页全套像素动图 GIF 与亮/暗双模式 SVG 资产（v2 高清精灵版）。

依赖：assets/sprites/{id}.png 与 {id}-sm.png（由 scripts/process_sprites.py 生成）。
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

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pet_card_svg import BUTTON_META, render_live_pet_card_svg, render_pet_button_svg
from sprites_data import (
    SQUAD_ROSTER,
    render_animated_sprite_svg,
    render_sprite_image,
    render_sprite_svg_image,
)


def _save_transparent_gif(frames: List[Image.Image], output_path: Path, duration_ms: int) -> None:
    """将 RGBA 帧序列保存为干净无残影的透明 GIF（disposal=2）。"""
    palette_frames: List[Image.Image] = []
    for frame in frames:
        rgba = frame.convert("RGBA")
        alpha = rgba.getchannel("A")
        rgb = rgba.convert("RGB")
        quantized = rgb.quantize(colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        mask = Image.eval(alpha, lambda a: 255 if a <= 112 else 0)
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


def _draw_sparkle(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: tuple, size: int = 3) -> None:
    draw.rectangle([cx - size, cy, cx + size, cy], fill=color)
    draw.rectangle([cx, cy - size, cx, cy + size], fill=color)


def _write_svg(filename: str, content: str) -> None:
    path = ASSETS_DIR / filename
    ET.fromstring(content.encode("utf-8"))
    path.write_text(content, encoding="utf-8")


def _generate_squad_parade_gif() -> None:
    """生成 6 人（自适应）高清像素天团列队动态 GIF。"""
    count = len(SQUAD_ROSTER)
    sprite_px = 76
    spacing = 92
    base_x = 18
    width = base_x * 2 + (count - 1) * spacing + sprite_px
    height = 96
    base_y = 8
    total_frames = 16
    frames: List[Image.Image] = []

    cached_sprites = {m["id"]: render_sprite_image(m["id"], size=sprite_px) for m in SQUAD_ROSTER}

    for f in range(total_frames):
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        for idx, member in enumerate(SQUAD_ROSTER):
            sid = member["id"]
            phase = (f + idx * 2) % total_frames
            amp = 4.2 if sid == "hachimi" else 2.5
            bob = round(math.sin((phase / total_frames) * math.tau) * amp)
            sx = base_x + idx * spacing
            sy = base_y + bob

            shadow_w = 22 - max(0, -bob)
            cx = sx + sprite_px // 2
            draw.rounded_rectangle(
                [cx - shadow_w, 84, cx + shadow_w, 89],
                radius=3,
                fill=(130, 148, 185, 85),
            )
            canvas.alpha_composite(cached_sprites[sid], (sx, sy))

            if sid == "hachimi" and f % 4 < 2:
                _draw_sparkle(draw, sx + 68, sy + 6, (131, 171, 235, 255), 3)
            elif sid == "gptDragon" and f % 6 < 3:
                _draw_sparkle(draw, sx + 66, sy + 4, (167, 139, 250, 255), 2)
            elif sid == "deepseek" and f % 6 < 3:
                draw.ellipse([sx + 60, sy + 2, sx + 67, sy + 9], outline=(91, 160, 242, 240), width=2)

        frames.append(canvas)

    out = ASSETS_DIR / "squad-parade.gif"
    _save_transparent_gif(frames, out, duration_ms=130)
    print(f"Generated {out.name} ({width}x{height}, {out.stat().st_size / 1024:.1f} KB)")


def _generate_typing_svgs() -> None:
    """紧凑版标语 SVG（540×24 px，移除远端孤立光标，对称星标装饰，高可读占比）。"""
    lines = [
        "Robotics &amp; Embodied AI @ Tongji Guohao College",
        "Multimodal 3D Semantics · Fluid &amp; Traffic Simulation",
        "Building inspectable systems with my AI pixel squad",
    ]
    for theme in ("light", "dark"):
        text_color = "#334155" if theme == "light" else "#C9D7F5"
        star_color = "#6E8EE6" if theme == "light" else "#83ABEB"
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="540" height="24" viewBox="0 0 540 24" role="img" aria-label="Profile tagline">
  <g fill="{star_color}">
    <path d="M22 7c.5 3 1.5 4 4.5 4.5-3 .5-4 1.5-4.5 4.5-.5-3-1.5-4-4.5-4.5 3-.5 4-1.5 4.5-4.5z">
      <animate attributeName="opacity" values="0.95;0.45;0.95" dur="2.6s" repeatCount="indefinite"/>
    </path>
    <path d="M518 7c.5 3 1.5 4 4.5 4.5-3 .5-4 1.5-4.5 4.5-.5-3-1.5-4-4.5-4.5 3-.5 4-1.5 4.5-4.5z">
      <animate attributeName="opacity" values="0.45;0.95;0.45" dur="2.6s" repeatCount="indefinite"/>
    </path>
  </g>
  <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="13.5" font-weight="600" fill="{text_color}">
    <text x="270" y="16.5" text-anchor="middle" opacity="1">
      {lines[0]}
      <animate attributeName="opacity" values="1;1;0;0;0;0;0;0;1" keyTimes="0;0.30;0.33;0.34;0.66;0.67;0.96;0.99;1" dur="10.5s" repeatCount="indefinite"/>
    </text>
    <text x="270" y="16.5" text-anchor="middle" opacity="0">
      {lines[1]}
      <animate attributeName="opacity" values="0;0;1;1;0;0;0;0;0" keyTimes="0;0.33;0.36;0.63;0.66;0.67;0.96;0.99;1" dur="10.5s" repeatCount="indefinite"/>
    </text>
    <text x="270" y="16.5" text-anchor="middle" opacity="0">
      {lines[2]}
      <animate attributeName="opacity" values="0;0;0;0;0;1;1;0;0" keyTimes="0;0.33;0.63;0.66;0.67;0.70;0.96;0.99;1" dur="10.5s" repeatCount="indefinite"/>
    </text>
  </g>
</svg>'''
        _write_svg(f"typing-{theme}.svg", svg)


def _generate_pill_buttons() -> None:
    """顶部简洁个人导航胶囊按钮（移除 Winter Hachimi，保留 3 枚）。"""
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
    ]

    for slug, label, width, colors, icon_svg in buttons:
        for theme in ("light", "dark"):
            bg, fg = colors[theme]
            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="30" viewBox="0 0 {width} 30" role="img" aria-label="{label}">
  <rect width="{width}" height="30" rx="15" fill="{bg}"/>
  <g transform="translate(12 7)">{icon_svg.replace("currentColor", fg)}</g>
  <text x="{34 + (width - 42) / 2}" y="19.5" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12" font-weight="600" fill="{fg}">{label}</text>
</svg>'''
            _write_svg(f"btn-{slug}-{theme}.svg", svg)


def _generate_expand_buttons() -> None:
    """生成醒目清晰的折叠展开按钮 SVG，解决 GitHub 原生 ▶ 小三角不明显问题。"""
    for theme in ("light", "dark"):
        if theme == "light":
            bg, border, pill_bg, text_col, badge_col = "#F3F6FC", "#C9D6EE", "#E3EBFA", "#233454", "#3E5BB0"
        else:
            bg, border, pill_bg, text_col, badge_col = "#161D30", "#334266", "#222E4D", "#E2EBFF", "#9AC0FF"

        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="490" height="38" viewBox="0 0 490 38" role="img" aria-label="Click to expand copyrights, honors and more work">
  <rect x="0.75" y="0.75" width="488.5" height="36.5" rx="11" fill="{bg}" stroke="{border}" stroke-width="1.4"/>
  <rect x="10" y="7" width="84" height="24" rx="8" fill="{pill_bg}"/>
  <text x="52" y="23" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="11" font-weight="700" fill="{badge_col}">EXPAND</text>
  <text x="278" y="23.5" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12.5" font-weight="600" fill="{text_col}">Software Copyrights, Honors &amp; More Work</text>
  <path d="M460 16l6 6 6-6" fill="none" stroke="{badge_col}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>'''
        _write_svg(f"btn-expand-{theme}.svg", svg)


def _generate_profile_cards() -> None:
    """Fastfetch 风格像素终端名片（左侧换装新版 Hachimi + Clawd）。"""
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
                "#F7F9FE", "#D5DFF2", "#FFFFFF", "#1E293B", "#4E5FBB", "#334155", "#CBD5E1", "#E6EEFD", "#3B55A8",
            )
        else:
            bg, border, card_bg, title, key_col, val_col, rule_col, badge_bg, badge_fg = (
                "#111626", "#28334E", "#171E32", "#E8EEFC", "#83ABEB", "#CBD5E1", "#334155", "#222E4D", "#A8C7FA",
            )

        rows_svg = []
        for idx, (key, value) in enumerate(rows):
            ry = 76 + idx * 21
            rows_svg.append(
                f'<text x="236" y="{ry}" font-size="11.5" font-weight="700" fill="{key_col}">{key}</text>'
                f'<line x1="286" y1="{ry - 3.5}" x2="314" y2="{ry - 3.5}" stroke="{rule_col}" stroke-dasharray="2 3" stroke-width="1"/>'
                f'<text x="322" y="{ry}" font-size="11.5" fill="{val_col}">{value}</text>'
            )

        hachimi_badge = render_animated_sprite_svg("hachimi", x=62, y=38, size=100, duration_sec=2.1, bob_px=3.0)
        clawd_mini = render_sprite_svg_image("clawd", x=142, y=104, size=44)
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="214" viewBox="0 0 820 214" role="img" aria-label="Mike profile card">
  <rect x="0.75" y="0.75" width="818.5" height="212.5" rx="16" fill="{bg}" stroke="{border}" stroke-width="1.5"/>
  <rect x="20" y="20" width="190" height="174" rx="14" fill="{card_bg}" stroke="{border}" stroke-width="1"/>
  <circle cx="115" cy="92" r="56" fill="{badge_bg}" opacity="0.78"/>
  {hachimi_badge}
  {clawd_mini}
  <text x="115" y="168" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" font-weight="700" fill="{badge_fg}">TONGJI · GUOHAO</text>
  <text x="115" y="182" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="9.5" fill="{val_col}">Shanghai, China</text>

  <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace">
    <text x="236" y="42" font-size="16" font-weight="700" fill="{title}">mike<tspan fill="{key_col}">@</tspan>tongji</text>
    <rect x="372" y="27" width="112" height="20" rx="10" fill="{badge_bg}"/>
    <text x="428" y="41" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="10.5" font-weight="600" fill="{badge_fg}">Project Lead</text>
    <line x1="236" y1="54" x2="792" y2="54" stroke="{rule_col}" stroke-width="1"/>
    {"".join(rows_svg)}
    <g transform="translate(236 190)">
      <rect x="0" y="0" width="18" height="8" rx="4" fill="#D97757"/>
      <rect x="24" y="0" width="18" height="8" rx="4" fill="#475569"/>
      <rect x="48" y="0" width="18" height="8" rx="4" fill="#7C6AC4"/>
      <rect x="72" y="0" width="18" height="8" rx="4" fill="#6E8EE6"/>
      <rect x="96" y="0" width="18" height="8" rx="4" fill="#3B66F5"/>
      <rect x="120" y="0" width="18" height="8" rx="4" fill="#C89B3C"/>
      <text x="150" y="7.5" font-size="9.5" fill="{key_col}">palette: ai-pixel-squad</text>
    </g>
  </g>
</svg>'''
        _write_svg(f"profile-card-{theme}.svg", svg)


def _generate_project_cards() -> None:
    """6 张精选像素微缩项目卡片（用 Stochastic Traffic Sim 替换签证项目）。"""
    projects = [
        (
            "lbm",
            "LBM Fluid Simulator",
            "D2Q9 CFD · Vortex &amp; Airfoil",
            "#3B82F6",
            '<path d="M2 5h4v1H2zM7 4h5v1H7zM1 8h5v1H1zM10 8h5v1h-5zM2 11h4v1H2zM7 12h5v1H7z" fill="#60A5FA"/>'
            '<path d="M6 6h4v4H6z" fill="#2563EB"/>'
            '<path d="M7 7h2v2H7z" fill="#BFDBFE"/>',
        ),
        (
            "twin",
            "Southwest Bldg No.1",
            "iS3 Digital Twin · MCP &amp; IoT",
            "#4E5FBB",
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
            '<path d="M8 2l5 3v6l-5 3-5-3V5z" fill="#C4B5FD"/>'
            '<path d="M8 2l5 3-5 3-5-3z" fill="#8B5CF6"/>'
            '<path d="M8 8l5-3v6l-5 3z" fill="#6D28D9"/>'
            '<path d="M1 3h1v1H1zM2 12h1v1H2zM14 2h1v1h-1zM14 13h1v1h-1z" fill="#38BDF8"/>',
        ),
        (
            "traffic",
            "Stochastic Traffic Sim",
            "C++ · EasyX · Copyright #2",
            "#0EA5E9",
            '<rect x="1" y="3" width="14" height="10" rx="1" fill="#475569"/>'
            '<rect x="2" y="7.5" width="3" height="1" fill="#F8FAFC"/>'
            '<rect x="6.5" y="7.5" width="3" height="1" fill="#F8FAFC"/>'
            '<rect x="11" y="7.5" width="3" height="1" fill="#F8FAFC"/>'
            '<rect x="2.5" y="4.2" width="4" height="2.4" rx="0.6" fill="#38BDF8"/>'
            '<rect x="9" y="9.4" width="4.5" height="2.4" rx="0.6" fill="#F59E0B"/>',
        ),
        (
            "eventshock",
            "EventShock",
            "Multi-Agent Market Sim",
            "#E07A5F",
            '<path d="M2 13h12v1H2z" fill="#94A3B8"/>'
            '<path d="M2 10h2V8h2v2h2V6h2V4h2v2h2v1h-1V6h-2v2H9v3H7V9H5v2H2z" fill="#E07A5F"/>'
            '<path d="M11 3h3v3h-1V4h-2z" fill="#F2A68D"/>',
        ),
        (
            "hachimi",
            "Winter Hachimi Theme",
            "Antigravity Native Plugin",
            "#7C96E6",
            '<path d="M3 2h2v2h6V2h2v9l-2 2H5l-2-2z" fill="#8EB2FA"/>'
            '<path d="M4 4h1v2H4zM11 4h1v2h-1z" fill="#F5B8CD"/>'
            '<path d="M5 7h6v4H5z" fill="#182038"/>'
            '<path d="M8 7.5v3M6.5 9h3" fill="none" stroke="#E8F1FF" stroke-width="1"/>',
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
  <rect x="12" y="59" width="42" height="2.5" rx="1.25" fill="{accent}" opacity="0.65"/>
  <g font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif">
    <text x="66" y="29" font-size="13" font-weight="650" fill="{title_col}">{title}</text>
    <text x="66" y="47" font-size="11" fill="{desc_col}">{desc}</text>
  </g>
</svg>'''
            _write_svg(f"card-{slug}-{theme}.svg", svg)


def _generate_live_pet_static_assets() -> None:
    """生成 Plan B 静态降级预览卡片与 4 枚按钮（亮暗双模式）。"""
    preview_state: Dict[str, object] = {
        "xp": 315,
        "tokens_fed": 143,
        "head_pats": 103,
        "fish_tossed": 64,
        "active_buddy_idx": 3,
        "last_action": "Switched duty to Hachimi",
    }
    for theme in ("light", "dark"):
        _write_svg(
            f"live-pet-preview-{theme}.svg",
            render_live_pet_card_svg(preview_state, theme=theme, mode_label="AI SQUAD · READY"),
        )
        for action in BUTTON_META:
            _write_svg(f"pet-btn-{action}-{theme}.svg", render_pet_button_svg(action, theme=theme))


def _generate_lab_corner_svgs() -> None:
    """底部 880×168 px 像素机器人实验室与 6 位新 AI 伙伴全景（亮暗双模式）。"""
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
            '<circle cx="718" cy="36" r="11" fill="#FDE68A"/>'
            '<circle cx="723" cy="32" r="9" fill="#121B35"/>'
            '<rect x="646" y="24" width="3" height="3" fill="#E8EEFC"><animate attributeName="opacity" values="1;0.3;1" dur="2.1s" repeatCount="indefinite"/></rect>'
            '<rect x="678" y="42" width="2" height="2" fill="#A8C7FA"><animate attributeName="opacity" values="0.3;1;0.3" dur="2.8s" repeatCount="indefinite"/></rect>'
            '<rect x="698" y="20" width="2" height="2" fill="#FDE68A"><animate attributeName="opacity" values="1;0.4;1" dur="1.8s" repeatCount="indefinite"/></rect>'
            if is_dark
            else
            '<rect x="634" y="26" width="34" height="10" rx="5" fill="#FFFFFF" opacity="0.9"/>'
            '<rect x="644" y="20" width="18" height="10" rx="5" fill="#FFFFFF" opacity="0.9"/>'
            '<rect x="692" y="34" width="40" height="10" rx="5" fill="#FFFFFF" opacity="0.82"/>'
        )
        text_col = "#96A8CC" if is_dark else "#5B6B85"

        tuanzi_svg = render_animated_sprite_svg("tuanzi", x=96, y=42, size=58, duration_sec=2.1, bob_px=1.6)
        clawd_svg = render_animated_sprite_svg("clawd", x=224, y=64, size=54, duration_sec=1.5, bob_px=1.8)
        deepseek_svg = render_animated_sprite_svg("deepseek", x=478, y=58, size=58, duration_sec=2.0, bob_px=2.0)
        hachimi_svg = render_animated_sprite_svg("hachimi", x=612, y=26, size=68, duration_sec=2.2, bob_px=4.8)
        grok_svg = render_animated_sprite_svg("grok", x=712, y=54, size=64, duration_sec=1.7, bob_px=2.0)

        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="168" viewBox="0 0 880 168" role="img" aria-label="Mike's pixel robotics desk corner">
  <defs>
    <linearGradient id="skyGrad-{theme}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{sky}"/>
      <stop offset="100%" stop-color="{sky_bottom}"/>
    </linearGradient>
  </defs>
  <rect x="0.75" y="0.75" width="878.5" height="166.5" rx="16" fill="{wall}" stroke="{border}" stroke-width="1.5"/>

  <rect x="606" y="14" width="150" height="82" rx="6" fill="url(#skyGrad-{theme})" stroke="{win_frame}" stroke-width="3"/>
  <line x1="681" y1="14" x2="681" y2="96" stroke="{win_frame}" stroke-width="2.5"/>
  <line x1="606" y1="55" x2="756" y2="55" stroke="{win_frame}" stroke-width="2.5"/>
  {sky_deco}

  <rect x="18" y="116" width="844" height="14" rx="4" fill="{desk_top}"/>
  <rect x="18" y="130" width="844" height="24" rx="4" fill="{desk_front}"/>

  <rect x="34" y="90" width="40" height="26" rx="3" fill="#4F8F69"/>
  <rect x="38" y="72" width="12" height="18" rx="4" fill="#6BAE85"/>
  <rect x="52" y="66" width="14" height="24" rx="4" fill="#5A9F76"/>
  <rect x="92" y="98" width="66" height="10" rx="2" fill="#7C96E6"/>
  <rect x="98" y="108" width="60" height="8" rx="2" fill="#E07A5F"/>

  <g transform="translate(178 72)" shape-rendering="crispEdges">
    <rect x="6" y="38" width="24" height="6" fill="#64748B"/>
    <rect x="14" y="20" width="6" height="18" fill="#94A3B8"/>
    <rect x="16" y="12" width="18" height="6" fill="#6E8EE6"/>
    <rect x="32" y="10" width="6" height="10" fill="#CBD5E1"/>
  </g>

  <rect x="316" y="44" width="150" height="60" rx="6" fill="#334155" stroke="#475569" stroke-width="2"/>
  <rect x="324" y="51" width="134" height="46" rx="3" fill="{screen_bg}"/>
  <path d="M332 74 Q358 56 388 74 T448 74" fill="none" stroke="#60A5FA" stroke-width="2.5">
    <animate attributeName="opacity" values="0.65;1;0.65" dur="2.4s" repeatCount="indefinite"/>
  </path>
  <circle cx="370" cy="72" r="8" fill="#38BDF8" opacity="0.35"/>
  <circle cx="408" cy="76" r="7" fill="#818CF8" opacity="0.35"/>
  <rect x="378" y="104" width="26" height="12" fill="#475569"/>
  <rect x="364" y="112" width="54" height="4" rx="2" fill="#64748B"/>

  <rect x="546" y="86" width="38" height="30" rx="4" fill="#93C5FD" opacity="0.35" stroke="#60A5FA" stroke-width="1.5"/>
  <circle cx="560" cy="98" r="2.2" fill="#E0F2FE">
    <animate attributeName="cy" values="104;90;104" dur="2.8s" repeatCount="indefinite"/>
  </circle>
  <circle cx="572" cy="102" r="1.6" fill="#E0F2FE">
    <animate attributeName="cy" values="108;92;108" dur="2.2s" repeatCount="indefinite"/>
  </circle>

  <rect x="786" y="98" width="20" height="18" rx="3" fill="#FFFFFF" stroke="{border}" stroke-width="1.4"/>
  <rect x="806" y="102" width="5" height="9" rx="2" fill="none" stroke="{border}" stroke-width="1.4"/>
  <path d="M792 94 Q795 88 792 82" fill="none" stroke="{text_col}" stroke-width="1.5" opacity="0.6">
    <animate attributeName="opacity" values="0.2;0.75;0.2" dur="2.6s" repeatCount="indefinite"/>
  </path>

  {lamp_glow}
  <rect x="818" y="110" width="24" height="6" rx="2" fill="#475569"/>
  <line x1="830" y1="110" x2="824" y2="56" stroke="#64748B" stroke-width="3"/>
  <polygon points="804,56 838,56 830,42 812,42" fill="#F59E0B"/>

  {tuanzi_svg}
  {clawd_svg}
  {deepseek_svg}
  {hachimi_svg}
  {grok_svg}

  <text x="440" y="146" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="10.5" fill="{text_col}">mike's quiet pixel lab · clawd · xiao ke · hachimi · deepseek · grok rudi</text>
</svg>'''
        _write_svg(f"lab-corner-{theme}.svg", svg)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    _generate_squad_parade_gif()
    _generate_typing_svgs()
    _generate_pill_buttons()
    _generate_profile_cards()
    _generate_project_cards()
    _generate_live_pet_static_assets()
    print(f"All v3 assets generated successfully in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
