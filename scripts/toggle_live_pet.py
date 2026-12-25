"""一键在「静态无裂图模式」与「Live Pet 实时服务端模式」之间切换 README.md。

用法：
  # 部署 live-pet-server 后切换到实时互动模式
  python3 scripts/toggle_live_pet.py --live https://mikezhuang.cn/github-pet

  # 回退为仓库内静态 SVG 降级模式
  python3 scripts/toggle_live_pet.py --static
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
README_PATH = ROOT_DIR / "README.md"

START_MARKER = "<!-- LIVE_PET_START -->"
END_MARKER = "<!-- LIVE_PET_END -->"

STATIC_BLOCK = """<!-- LIVE_PET_START -->
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/live-pet-preview-dark.svg" /><img src="assets/live-pet-preview-light.svg" width="820" alt="AI Squad Desk pet card" /></picture><br />
  <a href="live-pet-server/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/pet-btn-token-dark.svg" /><img src="assets/pet-btn-token-light.svg" width="194" height="38" alt="Feed Token" /></picture></a>&nbsp;&nbsp;<a href="live-pet-server/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/pet-btn-pat-dark.svg" /><img src="assets/pet-btn-pat-light.svg" width="194" height="38" alt="Pat Head" /></picture></a>&nbsp;&nbsp;<a href="live-pet-server/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/pet-btn-fish-dark.svg" /><img src="assets/pet-btn-fish-light.svg" width="194" height="38" alt="Toss Fish" /></picture></a>&nbsp;&nbsp;<a href="live-pet-server/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/pet-btn-switch-dark.svg" /><img src="assets/pet-btn-switch-light.svg" width="194" height="38" alt="Switch On-Duty" /></picture></a>
</p>
<!-- LIVE_PET_END -->"""


def build_live_block(base_url: str) -> str:
    base = base_url.rstrip("/")
    return f"""<!-- LIVE_PET_START -->
<p align="center">
  <a href="{base}/pet/act/pat"><picture><source media="(prefers-color-scheme: dark)" srcset="{base}/pet/card.svg?theme=dark" /><img src="{base}/pet/card.svg?theme=light" width="820" alt="AI Squad Desk live pet card" /></picture></a><br />
  <a href="{base}/pet/act/token"><picture><source media="(prefers-color-scheme: dark)" srcset="{base}/pet/btn/token.svg?theme=dark" /><img src="{base}/pet/btn/token.svg?theme=light" width="194" height="38" alt="Feed Token" /></picture></a>&nbsp;&nbsp;<a href="{base}/pet/act/pat"><picture><source media="(prefers-color-scheme: dark)" srcset="{base}/pet/btn/pat.svg?theme=dark" /><img src="{base}/pet/btn/pat.svg?theme=light" width="194" height="38" alt="Pat Head" /></picture></a>&nbsp;&nbsp;<a href="{base}/pet/act/fish"><picture><source media="(prefers-color-scheme: dark)" srcset="{base}/pet/btn/fish.svg?theme=dark" /><img src="{base}/pet/btn/fish.svg?theme=light" width="194" height="38" alt="Toss Fish" /></picture></a>&nbsp;&nbsp;<a href="{base}/pet/act/switch"><picture><source media="(prefers-color-scheme: dark)" srcset="{base}/pet/btn/switch.svg?theme=dark" /><img src="{base}/pet/btn/switch.svg?theme=light" width="194" height="38" alt="Switch On-Duty" /></picture></a><br />
  <sub>Pick On-Duty directly: <a href="{base}/pet/act/select/clawd">Clawd</a> · <a href="{base}/pet/act/select/tuanzi">Xiao Ke</a> · <a href="{base}/pet/act/select/gptDragon">GPT Dragon</a> · <a href="{base}/pet/act/select/hachimi">Hachimi</a> · <a href="{base}/pet/act/select/deepseek">DeepSeek</a> · <a href="{base}/pet/act/select/grok">Grok-chan</a></sub>
</p>
<!-- LIVE_PET_END -->"""


def replace_block(readme_text: str, new_block: str) -> str:
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        flags=re.DOTALL,
    )
    if not pattern.search(readme_text):
        raise ValueError(f"Markers {START_MARKER} ... {END_MARKER} not found in {README_PATH}")
    return pattern.sub(new_block, readme_text, count=1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Toggle README.md AI Squad Desk between static and live mode.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--live", metavar="BASE_URL", help="Switch to live server URL, e.g. https://mikezhuang.cn/github-pet")
    group.add_argument("--static", action="store_true", help="Switch back to local static SVG assets")
    args = parser.parse_args()

    text = README_PATH.read_text(encoding="utf-8")
    if args.static:
        updated = replace_block(text, STATIC_BLOCK)
        mode_desc = "static"
    else:
        updated = replace_block(text, build_live_block(args.live))
        mode_desc = f"live ({args.live.rstrip('/')})"

    README_PATH.write_text(updated, encoding="utf-8")
    print(f"Updated {README_PATH} -> {mode_desc}")


if __name__ == "__main__":
    main()
