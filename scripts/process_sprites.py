"""v4 真 32-bit RGBA 像素精灵批处理脚本（支持双人组合合成）。

输出：
- 单人高清：assets/sprites/{claudeGirl,clawd,gptDragon,tuanzi,hachimi,deepseek,grok}.png
- 5 席组合高清（GIF 用）：assets/sprites/{claude,gpt,hachimi,deepseek,grok}.png
- 5 席轻量真透明 RGBA（SVG 内联用）：assets/sprites/{claude,gpt,hachimi,deepseek,grok}-sm.png
- 肉眼校验图：scratch/sprites-v4-check.png
"""

from __future__ import annotations

import argparse
import json
from collections import deque
from pathlib import Path
from typing import Dict, Tuple

from PIL import Image, ImageDraw

ROOT_DIR = Path(__file__).resolve().parent.parent
SPRITES_DIR = ROOT_DIR / "assets" / "sprites"
SCRATCH_CHECK_PATH = Path(
    "/Users/mike/.gemini/antigravity/brain/e3ebb3f0-9d22-4a64-843d-645240664535/scratch/sprites-v4-check.png"
)

SOLO_IDS = ["claudeGirl", "clawd", "gptDragon", "tuanzi", "hachimi", "deepseek", "grok"]
SEAT_IDS = ["claude", "gpt", "hachimi", "deepseek", "grok"]
SEAT_LABELS = {
    "claude": "Claude & Clawd",
    "gpt": "GPT & Xiao Ke",
    "hachimi": "Winter Hachimi",
    "deepseek": "DeepSeek (Whale Maid)",
    "grok": "Grok-chan",
}


def _is_green_screen(r: int, g: int, b: int) -> bool:
    return g >= 145 and g - max(r, b) >= 55


def _is_soft_green_fringe(r: int, g: int, b: int) -> bool:
    return g >= 115 and g - max(r, b) >= 32


def remove_green_screen(img: Image.Image) -> Image.Image:
    rgba = img.convert("RGBA")
    w, h = rgba.size
    pixels = rgba.load()

    visited = bytearray(w * h)
    queue: deque[Tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            idx = y * w + x
            r, g, b, _ = pixels[x, y]
            if not visited[idx] and _is_green_screen(r, g, b):
                visited[idx] = 1
                queue.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            idx = y * w + x
            r, g, b, _ = pixels[x, y]
            if not visited[idx] and _is_green_screen(r, g, b):
                visited[idx] = 1
                queue.append((x, y))

    while queue:
        cx, cy = queue.popleft()
        pixels[cx, cy] = (0, 0, 0, 0)
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                nidx = ny * w + nx
                if not visited[nidx]:
                    nr, ng, nb, _ = pixels[nx, ny]
                    if _is_green_screen(nr, ng, nb):
                        visited[nidx] = 1
                        queue.append((nx, ny))

    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if a == 0:
                continue
            near_transparent = False
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < w and 0 <= ny < h and pixels[nx, ny][3] == 0:
                    near_transparent = True
                    break
            if near_transparent and _is_soft_green_fringe(r, g, b):
                pixels[x, y] = (0, 0, 0, 0)
            elif g > max(r, b) + 18:
                pixels[x, y] = (r, max(r, b) + 10, b, a)

    return rgba


def fit_centered_canvas(
    img: Image.Image, target_w: int, target_h: int, margin_px: int = 3
) -> Image.Image:
    alpha = img.getchannel("A")
    bbox = alpha.getbbox()
    if not bbox:
        return Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    cropped = img.crop(bbox)
    cw, ch = cropped.size
    inner_w = max(1, target_w - margin_px * 2)
    inner_h = max(1, target_h - margin_px * 2)
    scale = min(inner_w / cw, inner_h / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    ox = (target_w - nw) // 2
    oy = target_h - nh - margin_px
    canvas.alpha_composite(resized, (ox, oy))
    return canvas


def compose_duo(main_img: Image.Image, pet_img: Image.Image, pet_scale_h: int = 44) -> Image.Image:
    """将主角色与迷你萌宠自然合成为 120×96 真透明双人席位（贴底对齐，不重叠遮脸）。"""
    canvas = Image.new("RGBA", (120, 96), (0, 0, 0, 0))
    main_fit = fit_centered_canvas(main_img, 84, 94, margin_px=2)
    pet_fit = fit_centered_canvas(pet_img, 48, pet_scale_h, margin_px=1)
    canvas.alpha_composite(main_fit, (4, 2))
    canvas.alpha_composite(pet_fit, (68, 94 - pet_scale_h))
    return canvas


def assert_transparent_corners(path: Path) -> None:
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    for cx, cy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        px = im.getpixel((cx, cy))
        assert px[3] == 0, f"{path.name} corner {(cx, cy)} NOT transparent: {px}"


def build_check_sheet() -> None:
    cell_w, cell_h = 260, 270
    cols = 3
    rows = 2
    sheet = Image.new("RGBA", (cols * cell_w + 40, rows * cell_h + 64), (242, 246, 253, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 18), "AI Squad v4 Check (ACTUAL -sm.png 5 seats, RGBA verified)", fill=(30, 41, 59, 255))

    for i, sid in enumerate(SEAT_IDS):
        sm_path = SPRITES_DIR / f"{sid}-sm.png"
        if not sm_path.exists():
            continue
        col = i % cols
        row = i // cols
        x0 = 20 + col * cell_w
        y0 = 48 + row * cell_h
        draw.rounded_rectangle([x0, y0, x0 + cell_w - 16, y0 + cell_h - 16], radius=12, fill=(255, 255, 255, 255), outline=(203, 213, 225, 255), width=2)
        for gy in range(0, 192, 16):
            for gx in range(0, 192, 16):
                if ((gx // 16) + (gy // 16)) % 2 == 0:
                    draw.rectangle([x0 + 14 + gx, y0 + 12 + gy, x0 + 30 + gx, y0 + 28 + gy], fill=(232, 238, 246, 255))

        sp = Image.open(sm_path).convert("RGBA")
        # 等比放大至宽<=192 高<=192
        scale = min(192 / sp.width, 192 / sp.height)
        nw, nh = int(sp.width * scale), int(sp.height * scale)
        sp_big = sp.resize((nw, nh), Image.Resampling.NEAREST)
        sheet.alpha_composite(sp_big, (x0 + 14 + (192 - nw) // 2, y0 + 12 + (192 - nh) // 2))

        draw.rounded_rectangle([x0 + 170, y0 + 166, x0 + 236, y0 + 226], radius=8, fill=(17, 22, 38, 255))
        d_scale = min(58 / sp.width, 54 / sp.height)
        dw, dh = int(sp.width * d_scale), int(sp.height * d_scale)
        sheet.alpha_composite(sp.resize((dw, dh), Image.Resampling.LANCZOS), (x0 + 170 + (66 - dw) // 2, y0 + 166 + (60 - dh) // 2))

        draw.text((x0 + 14, y0 + 216), SEAT_LABELS[sid], fill=(30, 41, 59, 255))

    SCRATCH_CHECK_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(SCRATCH_CHECK_PATH)
    print(f"Saved check sheet: {SCRATCH_CHECK_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Process v4 green-screen sprites and compose duos.")
    parser.add_argument("--manifest", required=True)
    args = parser.parse_args()

    mapping: Dict[str, str] = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    SPRITES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. 处理新增或指定更新的单人精灵
    for sid in SOLO_IDS:
        src = mapping.get(sid)
        if not src:
            continue
        raw = Image.open(src)
        cut = remove_green_screen(raw)
        hd = fit_centered_canvas(cut, 96, 96, margin_px=3)
        hd_path = SPRITES_DIR / f"{sid}.png"
        hd.save(hd_path, format="PNG", optimize=True)
        assert_transparent_corners(hd_path)
        if sid in ("hachimi", "deepseek", "grok"):
            sm = fit_centered_canvas(cut, 64, 64, margin_px=2)
            sm_path = SPRITES_DIR / f"{sid}-sm.png"
            sm.save(sm_path, format="PNG", optimize=True)
            assert_transparent_corners(sm_path)
        print(f"Processed solo {sid}: {hd_path.stat().st_size / 1024:.1f} KB")

    # 2. 合成双人席位：Claude & Clawd、GPT & Xiao Ke
    duo_specs = [
        ("claude", "claudeGirl", "clawd", 42),
        ("gpt", "gptDragon", "tuanzi", 46),
    ]
    for seat_id, main_id, pet_id, pet_h in duo_specs:
        main_im = Image.open(SPRITES_DIR / f"{main_id}.png").convert("RGBA")
        pet_im = Image.open(SPRITES_DIR / f"{pet_id}.png").convert("RGBA")
        duo_hd = compose_duo(main_im, pet_im, pet_scale_h=pet_h)
        duo_hd_path = SPRITES_DIR / f"{seat_id}.png"
        duo_hd.save(duo_hd_path, format="PNG", optimize=True)
        assert_transparent_corners(duo_hd_path)

        duo_sm = duo_hd.resize((80, 64), Image.Resampling.LANCZOS)
        duo_sm_path = SPRITES_DIR / f"{seat_id}-sm.png"
        duo_sm.save(duo_sm_path, format="PNG", optimize=True)
        assert_transparent_corners(duo_sm_path)
        print(
            f"Composed duo {seat_id}: hd={duo_hd_path.stat().st_size / 1024:.1f} KB, "
            f"sm={duo_sm_path.stat().st_size / 1024:.1f} KB"
        )

    build_check_sheet()


if __name__ == "__main__":
    main()
