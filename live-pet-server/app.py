"""Plan B 赛博养宠 Live 服务（FastAPI + SQLite）。

特性：
1. 复用 scripts/sprites_data.py 与 scripts/pet_card_svg.py，保证动态 SVG 与本地静态预览 100% 一致。
2. 所有 SVG 接口强制返回 Cache-Control: no-store，确保 GitHub Camo 代理每次访问都实时回源。
3. 动作接口原子更新 SQLite，默认 302 跳回 GitHub 主页；携带 ?format=json 时返回最新状态 JSON 供本地调试。
4. 内置轻量内存速率限制（按客户端 IP），防止异常刷请求。
"""

from __future__ import annotations

import os
import random
import sqlite3
import sys
import threading
import time
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Tuple

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from pet_card_svg import BUTTON_META, compute_level_progress, render_live_pet_card_svg, render_pet_button_svg
from sprites_data import IDLE_MODES, SQUAD_ROSTER, resolve_buddy_id

DB_PATH = Path(os.getenv("PET_DB_PATH", str(Path(__file__).resolve().parent / "pet_state.db")))
REDIRECT_URL = os.getenv("PET_REDIRECT_URL", "https://github.com/Mike-Zhuang")
RATE_LIMIT_WINDOW_SEC = 10.0
RATE_LIMIT_MAX_ACTIONS = 20

SNAKE_SOURCES = {
    "light": "https://raw.githubusercontent.com/Mike-Zhuang/Mike-Zhuang/output/github-snake.svg",
    "dark": "https://raw.githubusercontent.com/Mike-Zhuang/Mike-Zhuang/output/github-snake-dark.svg",
}
SNAKE_CACHE_TTL_SEC = 600.0
_snake_lock = threading.Lock()
_snake_cache: Dict[str, Tuple[float, str]] = {}

NO_STORE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
    "Expires": "0",
}
SNAKE_CACHE_HEADERS = {
    "Cache-Control": "public, max-age=600",
}

_db_lock = threading.Lock()
_rate_lock = threading.Lock()
_action_timestamps: Dict[str, List[float]] = {}

app = FastAPI(title="Mike AI Squad Live Pet Server", version="1.0.0")


def _init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pet_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                xp INTEGER NOT NULL,
                tokens_fed INTEGER NOT NULL,
                head_pats INTEGER NOT NULL,
                fish_tossed INTEGER NOT NULL,
                active_buddy_idx INTEGER NOT NULL,
                last_action TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO pet_state
            (id, xp, tokens_fed, head_pats, fish_tossed, active_buddy_idx, last_action, updated_at)
            VALUES (1, 286, 142, 98, 64, 3, 'Stardust boost from @visitor', ?)
            """,
            (datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),),
        )
        conn.commit()


@contextmanager
def _get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def _read_state() -> Dict[str, object]:
    with _db_lock, _get_conn() as conn:
        row = conn.execute("SELECT * FROM pet_state WHERE id = 1").fetchone()
        if row is None:
            _init_db()
            row = conn.execute("SELECT * FROM pet_state WHERE id = 1").fetchone()
        return dict(row)


def _apply_action(action: str, buddy_id: str = "") -> Dict[str, object]:
    """根据互动类型原子更新宠物状态并返回最新记录。"""
    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    with _db_lock, _get_conn() as conn:
        row = conn.execute("SELECT * FROM pet_state WHERE id = 1").fetchone()
        if row is None:
            raise HTTPException(status_code=500, detail="Pet state not initialized")

        xp = int(row["xp"])
        tokens_fed = int(row["tokens_fed"])
        head_pats = int(row["head_pats"])
        fish_tossed = int(row["fish_tossed"])
        active_idx = int(row["active_buddy_idx"]) % len(SQUAD_ROSTER)

        if action == "token":
            xp += 5
            tokens_fed += 1
            last_action = "Fed +5 bright tokens"
        elif action == "pat":
            xp += 4
            head_pats += 1
            last_action = f"Patted {SQUAD_ROSTER[active_idx]['name']}'s head"
        elif action == "fish":
            xp += 5
            fish_tossed += 1
            last_action = "Tossed a crispy fish to DeepSeek"
        elif action == "switch":
            xp += 2
            active_idx = (active_idx + 1) % len(SQUAD_ROSTER)
            last_action = f"Switched duty to {SQUAD_ROSTER[active_idx]['name']}"
        elif action == "select":
            resolved = resolve_buddy_id(buddy_id)
            matched = [i for i, m in enumerate(SQUAD_ROSTER) if m["id"] == resolved]
            if not matched:
                raise HTTPException(status_code=404, detail="Unknown buddy id")
            xp += 2
            active_idx = matched[0]
            last_action = f"Switched duty to {SQUAD_ROSTER[active_idx]['name']}"
        else:
            raise HTTPException(status_code=404, detail="Unknown action")

        conn.execute(
            """
            UPDATE pet_state
            SET xp = ?, tokens_fed = ?, head_pats = ?, fish_tossed = ?,
                active_buddy_idx = ?, last_action = ?, updated_at = ?
            WHERE id = 1
            """,
            (xp, tokens_fed, head_pats, fish_tossed, active_idx, last_action, now_iso),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM pet_state WHERE id = 1").fetchone()
        return dict(updated)


def _check_rate_limit(client_ip: str) -> None:
    """简单的滑动窗口限流，避免高频重复刷请求。"""
    now = time.monotonic()
    with _rate_lock:
        history = _action_timestamps.get(client_ip, [])
        cutoff = now - RATE_LIMIT_WINDOW_SEC
        recent = [ts for ts in history if ts >= cutoff]
        if len(recent) >= RATE_LIMIT_MAX_ACTIONS:
            raise HTTPException(status_code=429, detail="Too many interactions, slow down a bit.")
        recent.append(now)
        _action_timestamps[client_ip] = recent


_init_db()


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/snake/{theme}.svg")
async def get_snake_svg(theme: str) -> Response:
    """美西服务器缓存代理 Contribution Snake SVG，减少访客对 raw.githubusercontent.com 的直接依赖。"""
    source_url = SNAKE_SOURCES.get(theme)
    if not source_url:
        raise HTTPException(status_code=404, detail="Unknown snake theme")

    now = time.monotonic()
    with _snake_lock:
        cached = _snake_cache.get(theme)
        if cached and (now - cached[0]) < SNAKE_CACHE_TTL_SEC:
            return Response(content=cached[1], media_type="image/svg+xml; charset=utf-8", headers=SNAKE_CACHE_HEADERS)

    try:
        req = urllib.request.Request(source_url, headers={"User-Agent": "mike-github-pet-snake-proxy/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            svg_text = resp.read().decode("utf-8")
        with _snake_lock:
            _snake_cache[theme] = (now, svg_text)
        return Response(content=svg_text, media_type="image/svg+xml; charset=utf-8", headers=SNAKE_CACHE_HEADERS)
    except Exception:
        # 上游短暂波动时优先返回旧缓存，避免主页出现裂图
        with _snake_lock:
            stale = _snake_cache.get(theme)
        if stale:
            return Response(content=stale[1], media_type="image/svg+xml; charset=utf-8", headers=SNAKE_CACHE_HEADERS)
        raise HTTPException(status_code=502, detail="Failed to fetch snake SVG")


@app.get("/pet/state")
async def get_state() -> JSONResponse:
    state = _read_state()
    level, current_xp, _ = compute_level_progress(int(state["xp"]))
    active_idx = int(state["active_buddy_idx"]) % len(SQUAD_ROSTER)
    payload = {
        **state,
        "level": level,
        "levelXp": current_xp,
        "activeBuddy": SQUAD_ROSTER[active_idx],
    }
    return JSONResponse(content=payload, headers=NO_STORE_HEADERS)


@app.get("/pet/card.svg")
async def get_pet_card(theme: str = Query("light", pattern="^(light|dark)$")) -> Response:
    state = _read_state()
    active_idx = int(state["active_buddy_idx"]) % len(SQUAD_ROSTER)
    quotes = list(SQUAD_ROSTER[active_idx]["quotes"])  # type: ignore[arg-type]
    svg = render_live_pet_card_svg(
        state=state,
        theme=theme,
        mode_label="LIVE · NO-STORE",
        quote_override=random.choice(quotes),
        idle_mode=random.choice(IDLE_MODES),
    )
    return Response(content=svg, media_type="image/svg+xml; charset=utf-8", headers=NO_STORE_HEADERS)


@app.get("/pet/btn/{action}.svg")
async def get_pet_button(
    action: str,
    theme: str = Query("light", pattern="^(light|dark)$"),
) -> Response:
    if action not in BUTTON_META:
        raise HTTPException(status_code=404, detail="Unknown button action")
    svg = render_pet_button_svg(action=action, theme=theme)
    return Response(content=svg, media_type="image/svg+xml; charset=utf-8", headers=NO_STORE_HEADERS)


@app.get("/pet/act/select/{buddy_id}")
async def select_buddy(
    buddy_id: str,
    request: Request,
    response_format: str = Query("", alias="format"),
) -> Response:
    real_ip = request.headers.get("x-real-ip", "").strip()
    client_ip = real_ip or (request.client.host if request.client else "unknown")
    _check_rate_limit(client_ip)
    state = _apply_action("select", buddy_id=buddy_id)
    if response_format == "json":
        level, current_xp, _ = compute_level_progress(int(state["xp"]))
        active_idx = int(state["active_buddy_idx"]) % len(SQUAD_ROSTER)
        return JSONResponse(
            content={
                **state,
                "level": level,
                "levelXp": current_xp,
                "activeBuddy": SQUAD_ROSTER[active_idx],
            },
            headers=NO_STORE_HEADERS,
        )
    return RedirectResponse(url=REDIRECT_URL, status_code=302, headers=NO_STORE_HEADERS)


@app.get("/pet/act/{action}")
async def interact(
    action: str,
    request: Request,
    response_format: str = Query("", alias="format"),
) -> Response:
    if action not in BUTTON_META:
        raise HTTPException(status_code=404, detail="Unknown action")
    # 优先读取 Nginx 透传的真实客户端 IP，避免所有访客共享 127.0.0.1 限流桶
    real_ip = request.headers.get("x-real-ip", "").strip()
    client_ip = real_ip or (request.client.host if request.client else "unknown")
    _check_rate_limit(client_ip)
    state = _apply_action(action)
    if response_format == "json":
        level, current_xp, _ = compute_level_progress(int(state["xp"]))
        active_idx = int(state["active_buddy_idx"]) % len(SQUAD_ROSTER)
        return JSONResponse(
            content={
                **state,
                "level": level,
                "levelXp": current_xp,
                "activeBuddy": SQUAD_ROSTER[active_idx],
            },
            headers=NO_STORE_HEADERS,
        )
    return RedirectResponse(url=REDIRECT_URL, status_code=302, headers=NO_STORE_HEADERS)
