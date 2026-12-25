"""绿幕像素精灵批处理脚本（v3 真 32-bit RGBA 透明修复版）。

修复说明：
v2 中 save_quantized_png() 错误地将 80 色 P 模式图像透明索引设为 255 但未传入
save(transparency=255)，导致所有 -sm.png 四角变为不透明纯黑 (0, 0, 0, 255)。
本版本直接以标准 32-bit RGBA PNG 保存，并强制断言四角 alpha 必须为 0。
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
    "/Users/mike/.gemini/antigravity/brain/e3ebb3f0-9d22-4a64-843d-645240664535/scratch/sprites-v3-check.png"
)

ORDERED_IDS = ["clawd", "tuanzi", "gptDragon", "hachimi", "deepseek", "grok"]
LABELS = {
    "clawd": "Clawd (Claude Code)",
    "tuanzi": "Xiao Ke (Tuanzi)",
    "gptDragon": "GPT Dragon",
    "hachimi": "Winter Hachimi",
    "deepseek": "DeepSeek (Fat Fish)",
    "grok": "Grok-chan",
}


def _is_green_screen(r: int, g: int, b: int) -> bool:
    return g >= 145 and g - max(r, b) >= 55


def _is_soft_green_fringe(r: int, g: int, b: int) -> bool:
    return g >= 115 and g - max(r, b) >= 32


def remove_green_screen(img: Image.Image) -> Image.Image:
    """基于四边连通域 BFS Flood-Fill 抠除绿幕，避免误伤角色内部细节。"""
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


def fit_centered_square(img: Image.Image, target_size: int, margin_ratio: float = 0.04) -> Image.Image:
    """按非透明内容紧密裁切，等比居中贴底放入 target_size×target_size 透明 RGBA 画布。"""
    alpha = img.getchannel("A")
    bbox = alpha.getbbox()
    if not bbox:
        return Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    cropped = img.crop(bbox)
    cw, ch = cropped.size
    inner = max(1, int(round(target_size * (1.0 - margin_ratio * 2))))
    scale = min(inner / cw, inner / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    ox = (target_size - nw) // 2
    oy = target_size - nh - max(1, int(round(target_size * margin_ratio)))
    canvas.alpha_composite(resized, (ox, oy))
    return canvas


def _assert_transparent_corners(path: Path) -> None:
    """硬性断言 PNG 四角 alpha 为 0，彻底杜绝黑框回潮。"""
    check = Image.open(path).convert("RGBA")
    w, h = check.size
    for cx, cy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        px = check.getpixel((cx, cy))
        assert px[3] == 0, f"{path.name} corner {(cx, cy)} is NOT transparent: {px}"


def build_check_sheet(sm_paths: Dict[str, Path]) -> None:
    """直接用实际内联的 -sm.png 在白底和深底上生成校验拼图。"""
    cell_w, cell_h = 260, 270
    cols = 3
    rows = (len(sm_paths) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell_w + 40, rows * cell_h + 64), (242, 246, 253, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 18), "AI Squad v3 Check (ACTUAL -sm.png RGBA alpha verified)", fill=(30, 41, 59, 255))

    i = 0
    for sid in ORDERED_IDS:
        if sid not in sm_paths:
            continue
        col = i % cols
        row = i // cols
        i += 1
        x0 = 20 + col * cell_w
        y0 = 48 + row * cell_h
        draw.rounded_rectangle([x0, y0, x0 + cell_w - 16, y0 + cell_h - 16], radius=12, fill=(255, 255, 255, 255), outline=(203, 213, 225, 255), width=2)
        for gy in range(0, 192, 16):
            for gx in range(0, 192, 16):
                if ((gx // 16) + (gy // 16)) % 2 == 0:
                    draw.rectangle([x0 + 14 + gx, y0 + 12 + gy, x0 + 30 + gx, y0 + 28 + gy], fill=(232, 238, 246, 255))

        sp = Image.open(sm_paths[sid]).convert("RGBA").resize((192, 192), Image.Resampling.NEAREST)
        sheet.alpha_composite(sp, (x0 + 14, y0 + 12))

        draw.rounded_rectangle([x0 + 176, y0 + 166, x0 + 236, y0 + 226], radius=8, fill=(17, 22, 38, 255))
        mini = Image.open(sm_paths[sid]).convert("RGBA").resize((52, 52), Image.Resampling.LANCZOS)
        sheet.alpha_composite(mini, (x0 + 180, y0 + 170))

        draw.text((x0 + 14, y0 + 216), LABELS[sid], fill=(30, 41, 59, 255))

    SCRATCH_CHECK_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(SCRATCH_CHECK_PATH)
    print(f"Saved check sheet: {SCRATCH_CHECK_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Process green-screen pixel sprites (true RGBA).")
    parser.add_argument("--manifest", required=True, help="Path to JSON mapping sprite_id -> source_image_path")
    args = parser.parse_args()

    mapping: Dict[str, str] = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    SPRITES_DIR.mkdir(parents=True, exist_ok=True)

    sm_paths: Dict[str, Path] = {}
    for sid in ORDERED_IDS:
        src = mapping.get(sid)
        if not src:
            print(f"SKIP: no source for {sid}")
            continue
        raw = Image.open(src)
        cut = remove_green_screen(raw)
        hd = fit_centered_square(cut, 96, margin_ratio=0.04)
        sm = fit_centered_square(cut, 64, margin_ratio=0.04)

        hd_path = SPRITES_DIR / f"{sid}.png"
        sm_path = SPRITES_DIR / f"{sid}-sm.png"
        # 直接保存标准 32-bit RGBA PNG，绝不破坏 alpha 通道
        hd.save(hd_path, format="PNG", optimize=True)
        sm.save(sm_path, format="PNG", optimize=True)
        _assert_transparent_corners(hd_path)
        _assert_transparent_corners(sm_path)

        sm_paths[sid] = sm_path
        print(
            f"OK {sid}: hd={hd_path.stat().st_size / 1024:.1f} KB, "
            f"sm={sm_path.stat().st_size / 1024:.1f} KB (RGBA verified)"
        )

    build_check_sheet(sm_paths)


if __name__ == "__main__":
    main()
