"""一键生成 GitHub 主页全套资产（v4 双人组合 + 有机随机停顿微动作版）。"""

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
    render_idle_sprite_svg,
    render_sprite_image,
    render_sprite_svg_image,
)


def _save_transparent_gif(frames: List[Image.Image], output_path: Path, duration_ms: int) -> None:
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
    """生成 548×96 px、48 帧（~6.2s）异步错峰休闲动画：绝大多数时间安静站立，各自轮流偶发小动作。"""
    width, height = 548, 96
    total_frames = 48
    base_y = 10

    # 独立加载单人精灵，使双人席位中的小萌宠可以独立做小动作
    claude_girl = render_sprite_image("claudeGirl", target_h=76)
    clawd = render_sprite_image("clawd", target_h=34)
    gpt_dragon = render_sprite_image("gptDragon", target_h=76)
    tuanzi = render_sprite_image("tuanzi", target_h=38)
    hachimi = render_sprite_image("hachimi", target_h=76)
    deepseek = render_sprite_image("deepseek", target_h=76)
    grok = render_sprite_image("grok", target_h=76)

    frames: List[Image.Image] = []
    # 5 个席位中心线坐标（宽敞呼吸感）
    for f in range(total_frames):
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        # ── 席位 1：Claude 娘 + 迷你小 Clawd（第 3~9 帧 Clawd 独立双连小跳）──
        cg_y = base_y
        cl_hop = 0
        if f in (4, 8):
            cl_hop = -5
        elif f in (5, 7):
            cl_hop = -8
        elif f == 6:
            cl_hop = -2
        draw.rounded_rectangle([24, 85, 86, 89], radius=2, fill=(130, 148, 185, 80))
        draw.rounded_rectangle([88, 85, 118, 89], radius=2, fill=(130, 148, 185, 70))
        canvas.alpha_composite(claude_girl, (18, cg_y))
        canvas.alpha_composite(clawd, (84, 52 + cl_hop))

        # ── 席位 2：GPT 白龙娘 + 迷你团子（第 14~20 帧团子轻微左右歪头）──
        gd_y = base_y
        tz_dx = 0
        tz_hop = 0
        if f in (15, 16):
            tz_dx, tz_hop = -2, -2
        elif f in (18, 19):
            tz_dx, tz_hop = 2, -2
        draw.rounded_rectangle([144, 85, 204, 89], radius=2, fill=(130, 148, 185, 80))
        draw.rounded_rectangle([206, 85, 236, 89], radius=2, fill=(130, 148, 185, 70))
        canvas.alpha_composite(gpt_dragon, (136, gd_y))
        canvas.alpha_composite(tuanzi, (202 + tz_dx, 48 + tz_hop))
        if f in (16, 17, 18):
            _draw_sparkle(draw, 200, 16, (167, 139, 250, 255), 3)

        # ── 席位 3：冬日哈基米（第 23~30 帧偶发一次反重力轻浮配星尘）──
        h_bob = 0
        if 23 <= f <= 30:
            t = (f - 23) / 7.0
            h_bob = -round(math.sin(t * math.pi) * 7.0)
        hw = 22 - (2 if h_bob < -3 else 0)
        draw.rounded_rectangle([294 - hw, 85, 294 + hw, 89], radius=2, fill=(130, 148, 185, 85))
        canvas.alpha_composite(hachimi, (256, base_y + h_bob))
        if f in (25, 26, 27, 28):
            _draw_sparkle(draw, 326, base_y + 8 + h_bob, (131, 171, 235, 255), 3)
            _draw_sparkle(draw, 260, base_y + 18 + h_bob, (246, 200, 95, 255), 2)

        # ── 席位 4：DeepSeek 鲸鱼娘（第 33~38 帧轻晃吐小水泡）──
        ds_hop = -2 if f in (34, 35) else 0
        draw.rounded_rectangle([376, 85, 424, 89], radius=2, fill=(130, 148, 185, 85))
        canvas.alpha_composite(deepseek, (362, base_y + ds_hop))
        if 33 <= f <= 38:
            by = 20 - (f - 33) * 2
            draw.ellipse([424, by, 431, by + 7], outline=(91, 160, 242, 235), width=2)
            if f >= 35:
                draw.ellipse([434, by + 5, 439, by + 10], outline=(147, 197, 253, 220), width=1)

        # ── 席位 5：Grok 娘（第 41~46 帧俏皮小跳配金色 X 闪光）──
        g_hop = 0
        if f in (42, 45):
            g_hop = -4
        elif f in (43, 44):
            g_hop = -6
        draw.rounded_rectangle([476, 85, 524, 89], radius=2, fill=(130, 148, 185, 85))
        canvas.alpha_composite(grok, (462, base_y + g_hop))
        if f in (43, 44, 45):
            _draw_sparkle(draw, 528, 16 + g_hop, (217, 171, 78, 255), 3)

        frames.append(canvas)

    out = ASSETS_DIR / "squad-parade.gif"
    _save_transparent_gif(frames, out, duration_ms=130)
    print(f"Generated {out.name} ({width}x{height}, {len(frames)}f, {out.stat().st_size / 1024:.1f} KB)")


def _generate_typing_svgs() -> None:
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
      <animate attributeName="opacity" values="0.9;0.45;0.9" dur="3.6s" repeatCount="indefinite"/>
    </path>
    <path d="M518 7c.5 3 1.5 4 4.5 4.5-3 .5-4 1.5-4.5 4.5-.5-3-1.5-4-4.5-4.5 3-.5 4-1.5 4.5-4.5z">
      <animate attributeName="opacity" values="0.45;0.9;0.45" dur="3.6s" repeatCount="indefinite"/>
    </path>
  </g>
  <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="13.5" font-weight="600" fill="{text_color}">
    <text x="270" y="16.5" text-anchor="middle" opacity="1">
      {lines[0]}
      <animate attributeName="opacity" values="1;1;0;0;0;0;0;0;1" keyTimes="0;0.30;0.33;0.34;0.66;0.67;0.96;0.99;1" dur="12s" repeatCount="indefinite"/>
    </text>
    <text x="270" y="16.5" text-anchor="middle" opacity="0">
      {lines[1]}
      <animate attributeName="opacity" values="0;0;1;1;0;0;0;0;0" keyTimes="0;0.33;0.36;0.63;0.66;0.67;0.96;0.99;1" dur="12s" repeatCount="indefinite"/>
    </text>
    <text x="270" y="16.5" text-anchor="middle" opacity="0">
      {lines[2]}
      <animate attributeName="opacity" values="0;0;0;0;0;1;1;0;0" keyTimes="0;0.33;0.63;0.66;0.67;0.70;0.96;0.99;1" dur="12s" repeatCount="indefinite"/>
    </text>
  </g>
</svg>'''
        _write_svg(f"typing-{theme}.svg", svg)


def _generate_pill_buttons() -> None:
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


def _generate_profile_cards() -> None:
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

        # 左侧徽章改为小螃蟹（Clawd）与团子（Xiao Ke）在一起玩，中间偶发一颗淡粉小爱心闪烁
        clawd_svg = render_idle_sprite_svg("clawd", x=62, y=72, width=56, height=56, mode="rare_hop", accent="#D97757")
        tuanzi_svg = render_sprite_svg_image("tuanzi", x=114, y=64, width=58, height=58)
        heart_svg = (
            '<path d="M115 62c-1.5-2.6-5.5-2.6-6.5 0.5-1 3.1 2.8 5.8 6.5 8.5 '
            '3.7-2.7 7.5-5.4 6.5-8.5-1-3.1-5-3.1-6.5-0.5z" fill="#F48FB1" opacity="0">'
            '<animate attributeName="opacity" values="0;0;0.95;0.35;0.9;0;0" '
            'keyTimes="0;0.62;0.70;0.78;0.84;0.92;1" dur="7.2s" repeatCount="indefinite"/>'
            '</path>'
        )
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="214" viewBox="0 0 820 214" role="img" aria-label="Mike profile card">
  <rect x="0.75" y="0.75" width="818.5" height="212.5" rx="16" fill="{bg}" stroke="{border}" stroke-width="1.5"/>
  <rect x="20" y="20" width="190" height="174" rx="14" fill="{card_bg}" stroke="{border}" stroke-width="1"/>
  <circle cx="115" cy="92" r="56" fill="{badge_bg}" opacity="0.82"/>
  {tuanzi_svg}
  {clawd_svg}
  {heart_svg}
  <text x="115" y="168" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" font-weight="700" fill="{badge_fg}">TONGJI · GUOHAO</text>
  <text x="115" y="182" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="9.5" fill="{val_col}">Shanghai, China</text>

  <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace">
    <text x="236" y="42" font-size="16" font-weight="700" fill="{title}">mike<tspan fill="{key_col}">@</tspan>tongji</text>
    <rect x="372" y="27" width="112" height="20" rx="10" fill="{badge_bg}"/>
    <text x="428" y="41" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="10.5" font-weight="600" fill="{badge_fg}">Project Lead</text>
    <line x1="236" y1="54" x2="792" y2="54" stroke="{rule_col}" stroke-width="1"/>
    {"".join(rows_svg)}
    <g transform="translate(236 190)">
      <rect x="0" y="0" width="20" height="8" rx="4" fill="#D97757"/>
      <rect x="26" y="0" width="20" height="8" rx="4" fill="#7C6AC4"/>
      <rect x="52" y="0" width="20" height="8" rx="4" fill="#6E8EE6"/>
      <rect x="78" y="0" width="20" height="8" rx="4" fill="#3B66F5"/>
      <rect x="104" y="0" width="20" height="8" rx="4" fill="#C89B3C"/>
      <text x="136" y="7.5" font-size="9.5" fill="{key_col}">palette: ai-pixel-squad</text>
    </g>
  </g>
</svg>'''
        _write_svg(f"profile-card-{theme}.svg", svg)


def _generate_project_cards() -> None:
    projects = [
        (
            "lbm", "LBM Fluid Simulator", "D2Q9 CFD · Vortex &amp; Airfoil", "#3B82F6",
            '<path d="M2 5h4v1H2zM7 4h5v1H7zM1 8h5v1H1zM10 8h5v1h-5zM2 11h4v1H2zM7 12h5v1H7z" fill="#60A5FA"/>'
            '<path d="M6 6h4v4H6z" fill="#2563EB"/><path d="M7 7h2v2H7z" fill="#BFDBFE"/>',
        ),
        (
            "twin", "Southwest Bldg No.1", "iS3 Digital Twin · MCP &amp; IoT", "#4E5FBB",
            '<path d="M8 1h1v2h2v1H5V3h2V1z" fill="#6366F1"/><path d="M3 5h10v2H3z" fill="#4E5FBB"/>'
            '<path d="M4 7h8v7H4z" fill="#93A8E8"/><path d="M6 9h1.5v2H6zM8.5 9H10v2H8.5zM7 12h2v2H7z" fill="#1E293B"/>',
        ),
        (
            "bim", "3DGS-to-BIM Pipeline", "Multimodal Semantic 3D", "#8B5CF6",
            '<path d="M8 2l5 3v6l-5 3-5-3V5z" fill="#C4B5FD"/><path d="M8 2l5 3-5 3-5-3z" fill="#8B5CF6"/>'
            '<path d="M8 8l5-3v6l-5 3z" fill="#6D28D9"/><path d="M1 3h1v1H1zM2 12h1v1H2zM14 2h1v1h-1zM14 13h1v1h-1z" fill="#38BDF8"/>',
        ),
        (
            "traffic", "Stochastic Traffic Sim", "C++ · EasyX · Copyright #2", "#0EA5E9",
            '<rect x="1" y="3" width="14" height="10" rx="1" fill="#475569"/>'
            '<rect x="2" y="7.5" width="3" height="1" fill="#F8FAFC"/><rect x="6.5" y="7.5" width="3" height="1" fill="#F8FAFC"/>'
            '<rect x="11" y="7.5" width="3" height="1" fill="#F8FAFC"/><rect x="2.5" y="4.2" width="4" height="2.4" rx="0.6" fill="#38BDF8"/>'
            '<rect x="9" y="9.4" width="4.5" height="2.4" rx="0.6" fill="#F59E0B"/>',
        ),
        (
            "eventshock", "EventShock", "Multi-Agent Market Sim", "#E07A5F",
            '<path d="M2 13h12v1H2z" fill="#94A3B8"/><path d="M2 10h2V8h2v2h2V6h2V4h2v2h2v1h-1V6h-2v2H9v3H7V9H5v2H2z" fill="#E07A5F"/>'
            '<path d="M11 3h3v3h-1V4h-2z" fill="#F2A68D"/>',
        ),
        (
            "hachimi", "Winter Hachimi Theme", "Antigravity Native Plugin", "#7C96E6",
            '<path d="M3 2h2v2h6V2h2v9l-2 2H5l-2-2z" fill="#8EB2FA"/><path d="M4 4h1v2H4zM11 4h1v2h-1z" fill="#F5B8CD"/>'
            '<path d="M5 7h6v4H5z" fill="#182038"/><path d="M8 7.5v3M6.5 9h3" fill="none" stroke="#E8F1FF" stroke-width="1"/>',
        ),
    ]
    for slug, title, desc, accent, icon in projects:
        for theme in ("light", "dark"):
            bg, border, title_col, desc_col, icon_bg = (
                ("#FFFFFF", "#D8E1F0", "#1E293B", "#5B6B85", "#F1F5FC")
                if theme == "light"
                else ("#161C2E", "#2B3652", "#E8EEFC", "#97A6C4", "#1F2842")
            )
            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="266" height="68" viewBox="0 0 266 68" role="img" aria-label="{title}">
  <rect x="0.75" y="0.75" width="264.5" height="66.5" rx="12" fill="{bg}" stroke="{border}" stroke-width="1.3"/>
  <rect x="12" y="13" width="42" height="42" rx="9" fill="{icon_bg}"/>
  <g transform="translate(17 18) scale(2)" shape-rendering="crispEdges">{icon}</g>
  <rect x="12" y="59" width="42" height="2.5" rx="1.25" fill="{accent}" opacity="0.65"/>
  <g font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif">
    <text x="66" y="29" font-size="13" font-weight="650" fill="{title_col}">{title}</text>
    <text x="66" y="47" font-size="11" fill="{desc_col}">{desc}</text>
  </g>
</svg>'''
            _write_svg(f"card-{slug}-{theme}.svg", svg)


def _generate_live_pet_static_assets() -> None:
    preview_state: Dict[str, object] = {
        "xp": 325,
        "tokens_fed": 143,
        "head_pats": 103,
        "fish_tossed": 64,
        "active_buddy_idx": 2,
        "last_action": "Switched duty to Hachimi",
    }
    for theme in ("light", "dark"):
        _write_svg(
            f"live-pet-preview-{theme}.svg",
            render_live_pet_card_svg(preview_state, theme=theme, mode_label="AI SQUAD · READY", idle_mode="sparkle"),
        )
        for action in BUTTON_META:
            _write_svg(f"pet-btn-{action}-{theme}.svg", render_pet_button_svg(action, theme=theme))


def _generate_github_account_avatar() -> None:
    """导出 512×512 的小螃蟹与团子一起玩高清头像 PNG，方便在 GitHub 账号设置中手动上传替换。"""
    size = 512
    canvas = Image.new("RGBA", (size, size), (233, 240, 253, 255))
    draw = ImageDraw.Draw(canvas)
    # 柔和同心圆背景与地面阴影
    draw.ellipse([28, 28, size - 28, size - 28], fill=(221, 232, 251, 255))
    draw.ellipse([78, 352, 260, 386], fill=(176, 194, 224, 120))
    draw.ellipse([258, 352, 434, 386], fill=(176, 194, 224, 120))

    clawd = render_sprite_image("clawd", target_h=205)
    tuanzi = render_sprite_image("tuanzi", target_h=228)
    canvas.alpha_composite(clawd, (54, 174))
    canvas.alpha_composite(tuanzi, (242, 146))

    # 中间上方可爱小粉心装饰
    hx, hy = 248, 134
    draw.ellipse([hx - 20, hy - 14, hx + 4, hy + 10], fill=(244, 143, 177, 255))
    draw.ellipse([hx - 4, hy - 14, hx + 20, hy + 10], fill=(244, 143, 177, 255))
    draw.polygon([(hx - 18, hy + 2), (hx + 18, hy + 2), (hx, hy + 26)], fill=(244, 143, 177, 255))

    out = ASSETS_DIR / "avatar-clawd-tuanzi.png"
    canvas.convert("RGB").save(out, format="PNG", optimize=True)
    print(f"Generated {out.name} ({out.stat().st_size / 1024:.1f} KB)")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    _generate_squad_parade_gif()
    _generate_typing_svgs()
    _generate_pill_buttons()
    _generate_profile_cards()
    _generate_project_cards()
    _generate_live_pet_static_assets()
    _generate_github_account_avatar()
    print(f"All v4 assets generated successfully in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
