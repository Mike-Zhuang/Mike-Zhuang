"""绿幕像素精灵批处理脚本：边缘 Flood-Fill 抠图 + 去溢色 + 紧裁居中 + 导出双尺寸 PNG。

输出：
- assets/sprites/{id}.png      (96×96 RGBA，供 squad-parade.gif 使用)
- assets/sprites/{id}-sm.png   (64×64 量化 8-bit 透明 PNG，供 SVG Base64 内联)
- scratch/sprites-v2-check.png (2×3 白底/棋盘格对比校验图)
"""

from __future__ import annotations

import argparse
import json
from collections import deque
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw

ROOT_DIR = Path(__file__).resolve().parent.parent
SPRITES_DIR = ROOT_DIR / "assets" / "sprites"
SCRATCH_CHECK_PATH = Path(
    "/Users/mike/.gemini/antigravity/brain/e3ebb3f0-9d22-4a64-843d-645240664535/scratch/sprites-v2-check.png"
)

ORDERED_IDS = ["clawd", "tuanzi", "gptDragon", "hachimi", "deepseek", "grok"]
LABELS = {
    "clawd": "Clawd (Claude Code)",
    "tuanzi": "Xiao Ke (Tuanzi)",
    "gptDragon": "GPT Dragon",
    "hachimi": "Winter Hachimi",
    "deepseek": "DeepSeek (Fat Fish)",
    "grok": "Grok Rudi",
}


def _is_green_screen(r: int, g: int, b: int) -> bool:
    """判定像素是否属于霓虹亮绿背景（宽松阈值兼容轻微 JPEG/压缩色偏）。"""
    return g >= 145 and g - max(r, b) >= 55


def _is_soft_green_fringe(r: int, g: int, b: int) -> bool:
    """判定紧邻背景的半绿抗锯齿边缘像素。"""
    return g >= 115 and g - max(r, b) >= 32


def remove_green_screen(img: Image.Image) -> Image.Image:
    """基于四边连通域的 BFS Flood-Fill 抠除绿幕，避免误伤角色内部绿色细节。"""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    pixels = rgba.load()

    visited = bytearray(w * h)
    queue: deque[Tuple[int, int]] = deque()

    # 从画布四边入队所有绿色背景种子点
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

    # 清除紧贴透明区的轻微绿边并执行温和去溢色（despill）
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
                # 压制残留绿色反光
                new_g = max(r, b) + 10
                pixels[x, y] = (r, new_g, b, a)

    return rgba


def fit_centered_square(img: Image.Image, target_size: int, margin_ratio: float = 0.06) -> Image.Image:
    """按非透明内容紧密裁切，等比居中放入 target_size×target_size 透明画布。"""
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


def save_quantized_png(img: Image.Image, out_path: Path, colors: int = 96) -> None:
    """保存为带完整透明通道的轻量 8-bit 调色板 PNG（大幅缩减 Base64 SVG 体积）。"""
    rgba = img.convert("RGBA")
    alpha = rgba.getchannel("A")
    # 量化 RGB 并用透明索引 0 保留纯净透明背景
    rgb = rgba.convert("RGB")
    quantized = rgb.quantize(colors=min(255, colors), method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    palette = quantized.getpalette() or []
    # 将所有原透明像素强制映射到索引 255
    mask = Image.eval(alpha, lambda a: 255 if a < 96 else 0)
    quantized.paste(255, mask)
    quantized.info["transparency"] = 255
    quantized.save(out_path, format="PNG", optimize=True)


def build_check_sheet(processed_map: Dict[str, Image.Image]) -> None:
    """生成 2×3 校验拼图（含浅棋盘格 + 深蓝底色小预览），便于检查绿边与暗色表现。"""
    cell_w, cell_h = 260, 270
    cols, rows = 3, 2
    sheet = Image.new("RGBA", (cols * cell_w + 40, rows * cell_h + 64), (242, 246, 253, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 18), "AI Squad v2 Sprites Check (96x96 zoomed x2 on Light + mini Dark preview)", fill=(30, 41, 59, 255))

    for i, sid in enumerate(ORDERED_IDS):
        if sid not in processed_map:
            continue
        col = i % cols
        row = i // cols
        x0 = 20 + col * cell_w
        y0 = 48 + row * cell_h
        draw.rounded_rectangle([x0, y0, x0 + cell_w - 16, y0 + cell_h - 16], radius=12, fill=(255, 255, 255, 255), outline=(203, 213, 225, 255), width=2)

        # 浅棋盘格背景检查透明边缘
        for gy in range(0, 192, 16):
            for gx in range(0, 192, 16):
                if ((gx // 16) + (gy // 16)) % 2 == 0:
                    draw.rectangle([x0 + 14 + gx, y0 + 12 + gy, x0 + 30 + gx, y0 + 28 + gy], fill=(238, 242, 248, 255))

        sp = processed_map[sid].resize((192, 192), Image.Resampling.NEAREST)
        sheet.alpha_composite(sp, (x0 + 14, y0 + 12))

        # 右下角深色模式小预览
        draw.rounded_rectangle([x0 + 178, y0 + 168, x0 + 236, y0 + 226], radius=8, fill=(17, 22, 38, 255))
        mini = processed_map[sid].resize((52, 52), Image.Resampling.LANCZOS)
        sheet.alpha_composite(mini, (x0 + 181, y0 + 171))

        draw.text((x0 + 14, y0 + 216), LABELS[sid], fill=(30, 41, 59, 255))

    SCRATCH_CHECK_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(SCRATCH_CHECK_PATH)
    print(f"Saved check sheet: {SCRATCH_CHECK_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Process green-screen pixel sprites.")
    parser.add_argument("--manifest", required=True, help="Path to JSON mapping sprite_id -> source_image_path")
    args = parser.parse_args()

    mapping: Dict[str, str] = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    SPRITES_DIR.mkdir(parents=True, exist_ok=True)

    processed_map: Dict[str, Image.Image] = {}
    for sid in ORDERED_IDS:
        src = mapping.get(sid)
        if not src:
            print(f"WARN: missing source for {sid}")
            continue
        raw = Image.open(src)
        cut = remove_green_screen(raw)
        hd = fit_centered_square(cut, 96, margin_ratio=0.04)
        sm = fit_centered_square(cut, 64, margin_ratio=0.04)

        hd_path = SPRITES_DIR / f"{sid}.png"
        sm_path = SPRITES_DIR / f"{sid}-sm.png"
        hd.save(hd_path, format="PNG", optimize=True)
        save_quantized_png(sm, sm_path, colors=80)

        processed_map[sid] = hd
        print(
            f"Processed {sid}: hd={hd_path.stat().st_size / 1024:.1f} KB, "
            f"sm={sm_path.stat().st_size / 1024:.1f} KB"
        )

    build_check_sheet(processed_map)


if __name__ == "__main__":
    main()
