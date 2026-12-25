# Live Pet Server (Plan B)

A tiny FastAPI + SQLite service that powers the interactive **AI Squad Desk** inside the GitHub Profile README.

## Endpoints

| Route | Purpose |
| :--- | :--- |
| `GET /pet/card.svg?theme=light\|dark` | Dynamic SVG card (`Cache-Control: no-store`) with real-time Shanghai clock, XP/level, active buddy, and interaction counters. |
| `GET /pet/btn/{action}.svg?theme=light\|dark` | Crisp pixel SVG buttons for `token`, `pat`, `fish`, and `switch`. |
| `GET /pet/act/{action}` | Increments SQLite counter / swaps the active buddy and returns `302` back to `https://github.com/Mike-Zhuang` (or JSON with `?format=json`). |
| `GET /pet/state` | Current state as JSON. |
| `GET /health` | Health check. |

## Local Run

```bash
cd live-pet-server
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 8787
```

## Nginx Reverse Proxy Snippet (for `mikezhuang.cn`)

```nginx
location /github-pet/ {
    proxy_pass http://127.0.0.1:8787/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_buffering off;
}
```

Once deployed, switch the root `README.md` to live mode with one command:

```bash
python3 ../scripts/toggle_live_pet.py --live https://mikezhuang.cn/github-pet
```

To revert back to the local static fallback SVGs:

```bash
python3 ../scripts/toggle_live_pet.py --static
```
