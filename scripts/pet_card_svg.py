"""共享的 Plan B 赛博养宠 SVG 卡片与互动按钮渲染器（v4 双人组合 + 有机待机版）。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

from sprites_data import SQUAD_ROSTER, render_idle_sprite_svg, render_sprite_svg_image

SHANGHAI_TZ = timezone(timedelta(hours=8))
XP_PER_LEVEL = 25

CARD_THEMES: Dict[str, Dict[str, str]] = {
    "light": {
        "bg": "#F7F9FE",
        "border": "#D5DFF2",
        "panel": "#FFFFFF",
        "panelBorder": "#E3EAF7",
        "title": "#1E293B",
        "sub": "#5B6B85",
        "muted": "#7C8BA3",
        "barBg": "#E4ECFA",
        "bubbleBg": "#FFFFFF",
        "bubbleBorder": "#C9D7F0",
        "badgeBg": "#EAF0FC",
        "badgeText": "#3E5BB0",
        "activeBg": "#ECF2FF",
        "dotDay": "#F59E0B",
        "dotNight": "#6366F1",
    },
    "dark": {
        "bg": "#111626",
        "border": "#28334E",
        "panel": "#182035",
        "panelBorder": "#2C395A",
        "title": "#E8EEFC",
        "sub": "#A6B5D1",
        "muted": "#7E8EAF",
        "barBg": "#242F4A",
        "bubbleBg": "#1F2842",
        "bubbleBorder": "#3B4B75",
        "badgeBg": "#202C4A",
        "badgeText": "#A8C7FA",
        "activeBg": "#223054",
        "dotDay": "#FBBF24",
        "dotNight": "#A5B4FC",
    },
}

BUTTON_META: Dict[str, Dict[str, str]] = {
    "token": {
        "label": "Feed Token",
        "lightBg": "#EEF2FF",
        "lightBorder": "#C7D2FE",
        "lightText": "#3730A3",
        "darkBg": "#232B4A",
        "darkBorder": "#435184",
        "darkText": "#C7D2FE",
        "icon": (
            '<path d="M5 2h2v2h2v2H7v2H5V6H3V4h2z" fill="#7C6AC4"/>'
            '<path d="M5 4h2v2H5z" fill="#FFFFFF"/>'
        ),
    },
    "pat": {
        "label": "Pat Head",
        "lightBg": "#FDF2F8",
        "lightBorder": "#FBCFE8",
        "lightText": "#9D174D",
        "darkBg": "#342038",
        "darkBorder": "#6B3F6E",
        "darkText": "#F9A8D4",
        "icon": (
            '<path d="M2 3h2v1h2V3h2v3H7v1H6v1H4V7H3V6H2z" fill="#EC4899"/>'
            '<path d="M3 4h1v1H3z" fill="#FCE7F3"/>'
        ),
    },
    "fish": {
        "label": "Toss Fish",
        "lightBg": "#EFF6FF",
        "lightBorder": "#BFDBFE",
        "lightText": "#1D4ED8",
        "darkBg": "#1A2945",
        "darkBorder": "#355389",
        "darkText": "#93C5FD",
        "icon": (
            '<path d="M3 4h5v1h1v2H8v1H3V7H2V5h1zM9 5h2V4h1v4h-1V7H9z" fill="#3B82F6"/>'
            '<path d="M4 5h1v1H4z" fill="#FFFFFF"/>'
        ),
    },
    "switch": {
        "label": "Switch On-Duty",
        "lightBg": "#F3F0FF",
        "lightBorder": "#DDD6FE",
        "lightText": "#5B21B6",
        "darkBg": "#282245",
        "darkBorder": "#54488A",
        "darkText": "#DDD6FE",
        "icon": (
            '<path d="M2 4h6V3l2 2-2 2V6H2zM10 8H4v1L2 7l2-2v1h6z" fill="#8B5CF6"/>'
        ),
    },
}


def compute_level_progress(xp: int) -> Tuple[int, int, float]:
    safe_xp = max(0, int(xp))
    level = (safe_xp // XP_PER_LEVEL) + 1
    current_xp = safe_xp % XP_PER_LEVEL
    return level, current_xp, current_xp / XP_PER_LEVEL


def _truncate_text(text: str, max_len: int) -> str:
    return text if len(text) <= max_len else text[: max_len - 1] + "…"


def render_live_pet_card_svg(
    state: Dict[str, object],
    theme: str = "light",
    now: Optional[datetime] = None,
    mode_label: str = "STATIC PREVIEW",
    quote_override: Optional[str] = None,
    idle_mode: str = "sparkle",
) -> str:
    """渲染 820×190 px 的 5 席舒展排版互动卡片 SVG。"""
    palette = CARD_THEMES["dark" if theme == "dark" else "light"]
    current_time = now.astimezone(SHANGHAI_TZ) if now else datetime.now(SHANGHAI_TZ)
    is_day = 6 <= current_time.hour < 19
    time_str = current_time.strftime("%H:%M CST")
    phase_label = "DAY" if is_day else "NIGHT"
    phase_color = palette["dotDay"] if is_day else palette["dotNight"]

    xp = int(state.get("xp", 0))
    tokens_fed = int(state.get("tokens_fed", 0))
    head_pats = int(state.get("head_pats", 0))
    fish_tossed = int(state.get("fish_tossed", 0))
    active_idx = int(state.get("active_buddy_idx", 2)) % len(SQUAD_ROSTER)
    last_action = str(state.get("last_action", "Chilling at Mike's desk"))

    level, current_xp, ratio = compute_level_progress(xp)
    bar_width = 216
    fill_width = max(8, int(bar_width * ratio))

    active_buddy = SQUAD_ROSTER[active_idx]
    buddy_name = str(active_buddy["name"])
    buddy_sub = str(active_buddy["subtitle"])
    quotes: List[str] = list(active_buddy["quotes"])  # type: ignore[arg-type]
    chosen_quote = quote_override if quote_override else quotes[0]
    buddy_quote = escape(_truncate_text(chosen_quote, 58))
    action_text = escape(_truncate_text(last_action, 44))
    buddy_accent = str(active_buddy["accent"])

    # 右侧 5 个宽敞槽位（非值班角色完全静止，避免画面乱晃）
    roster_parts = []
    start_x = 294
    slot_w = 101
    card_w = 92
    for idx, member in enumerate(SQUAD_ROSTER):
        sx = start_x + idx * slot_w
        is_active = idx == active_idx
        mid = str(member["id"])
        mname = str(member["name"])
        maccent = str(member["accent"])
        is_duo = mid in ("claude", "gpt")
        sprite_w = 78 if is_duo else 58
        sprite_h = 58

        if is_active:
            roster_parts.append(
                f'<rect x="{sx}" y="70" width="{card_w}" height="86" rx="12" '
                f'fill="{palette["activeBg"]}" stroke="{maccent}" stroke-width="1.8"/>'
            )
            roster_parts.append(
                render_idle_sprite_svg(
                    mid,
                    x=sx + (card_w - sprite_w) / 2,
                    y=74,
                    width=sprite_w,
                    height=sprite_h,
                    mode=idle_mode,
                    accent=maccent,
                )
            )
            name_fill = palette["title"]
            name_weight = "700"
        else:
            roster_parts.append(
                f'<rect x="{sx + 1}" y="74" width="{card_w - 2}" height="80" rx="10" '
                f'fill="{palette["panel"]}" stroke="{palette["panelBorder"]}" stroke-width="1"/>'
            )
            roster_parts.append(
                render_sprite_svg_image(
                    mid,
                    x=sx + (card_w - sprite_w) / 2,
                    y=78,
                    width=sprite_w,
                    height=sprite_h,
                    opacity=0.98,
                )
            )
            name_fill = palette["sub"]
            name_weight = "500"

        roster_parts.append(
            f'<text x="{sx + card_w / 2:.1f}" y="148" text-anchor="middle" font-size="9.5" '
            f'font-weight="{name_weight}" fill="{name_fill}">{escape(mname)}</text>'
        )

    # 左侧值班主角放大展示（安静停顿式微动作）
    spot_is_duo = str(active_buddy["id"]) in ("claude", "gpt")
    spot_w = 82 if spot_is_duo else 72
    spot_h = 72
    spotlight_sprite = render_idle_sprite_svg(
        str(active_buddy["id"]),
        x=26 + (86 - spot_w) / 2,
        y=62,
        width=spot_w,
        height=spot_h,
        mode=idle_mode,
        accent=buddy_accent,
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="190" viewBox="0 0 820 190" role="img" aria-label="AI Squad Live Desk">
  <rect x="0.75" y="0.75" width="818.5" height="188.5" rx="16" fill="{palette["bg"]}" stroke="{palette["border"]}" stroke-width="1.5"/>

  <g font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif">
    <circle cx="24" cy="24" r="4.5" fill="{phase_color}">
      <animate attributeName="opacity" values="1;0.5;1" dur="3.6s" repeatCount="indefinite"/>
    </circle>
    <text x="36" y="28" font-size="13" font-weight="700" fill="{palette["title"]}">AI Squad Desk</text>
    <text x="142" y="28" font-size="11.5" fill="{palette["muted"]}">·  Shanghai {escape(time_str)} ({phase_label})</text>

    <rect x="650" y="13" width="150" height="22" rx="11" fill="{palette["badgeBg"]}"/>
    <text x="725" y="28" text-anchor="middle" font-size="10" font-weight="700" letter-spacing="0.4" fill="{palette["badgeText"]}">{escape(mode_label)}</text>

    <rect x="18" y="44" width="260" height="128" rx="12" fill="{palette["panel"]}" stroke="{palette["panelBorder"]}" stroke-width="1"/>
    <rect x="26" y="54" width="86" height="86" rx="10" fill="{palette["activeBg"]}" stroke="{buddy_accent}" stroke-width="1.2" opacity="0.95"/>
    {spotlight_sprite}

    <text x="122" y="69" font-size="10" font-weight="700" fill="{buddy_accent}">ON DUTY</text>
    <text x="122" y="88" font-size="14" font-weight="700" fill="{palette["title"]}">{escape(buddy_name)}</text>
    <text x="122" y="105" font-size="10.5" fill="{palette["sub"]}">{escape(buddy_sub)}</text>

    <rect x="122" y="116" width="68" height="20" rx="10" fill="{palette["badgeBg"]}"/>
    <text x="156" y="130" text-anchor="middle" font-size="10.5" font-weight="700" fill="{palette["badgeText"]}">Lv. {level}</text>
    <text x="198" y="130" font-size="10.5" fill="{palette["muted"]}">{current_xp}/{XP_PER_LEVEL} XP</text>

    <rect x="28" y="154" width="{bar_width}" height="7" rx="3.5" fill="{palette["barBg"]}"/>
    <rect x="28" y="154" width="{fill_width}" height="7" rx="3.5" fill="{buddy_accent}"/>

    <rect x="292" y="42" width="508" height="22" rx="8" fill="{palette["bubbleBg"]}" stroke="{palette["bubbleBorder"]}" stroke-width="1"/>
    <text x="304" y="57" font-size="11" fill="{palette["title"]}">“{buddy_quote}”</text>

    {"".join(roster_parts)}

    <text x="294" y="174" font-size="10.5" fill="{palette["muted"]}">Tokens: {tokens_fed}  ·  Pats: {head_pats}  ·  Fish: {fish_tossed}  ·  Last: {action_text}</text>
  </g>
</svg>'''


def render_pet_button_svg(action: str, theme: str = "light") -> str:
    meta = BUTTON_META[action]
    is_dark = theme == "dark"
    bg = meta["darkBg"] if is_dark else meta["lightBg"]
    border = meta["darkBorder"] if is_dark else meta["lightBorder"]
    text_color = meta["darkText"] if is_dark else meta["lightText"]
    label = escape(meta["label"])
    icon_x = 18 if len(meta["label"]) > 11 else 26
    text_x = 109 if len(meta["label"]) > 11 else 108

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="194" height="38" viewBox="0 0 194 38" role="img" aria-label="{label}">
  <rect x="0.75" y="0.75" width="192.5" height="36.5" rx="11" fill="{bg}" stroke="{border}" stroke-width="1.4"/>
  <g transform="translate({icon_x} 9) scale(1.75)" shape-rendering="crispEdges">
    {meta["icon"]}
  </g>
  <text x="{text_x}" y="23.5" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12.5" font-weight="600" fill="{text_color}">{label}</text>
</svg>'''
