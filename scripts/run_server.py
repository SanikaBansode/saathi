"""Start MindCare with one command: API + built web app on one port.

Usage (from anywhere):
    backend/.venv/Scripts/python.exe scripts/run_server.py      # Windows
    backend/.venv/bin/python scripts/run_server.py              # macOS / Linux

Options:
    --host 127.0.0.1    network address to listen on
    --port 8000         port to listen on

The script:
1. creates mindcare/.env with fresh secrets when it is missing;
2. creates the database tables and the 30 challenges;
3. creates the demo user (nickname `demo`, PIN `123456`) when it is missing;
4. starts uvicorn. Open http://127.0.0.1:8000 to use the app.

The React build in frontend/dist is served by the same server, so Node.js is
not needed at run time. Run `npm run build` in frontend/ after frontend changes.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = Path(__file__).resolve().parent
BACKEND_DIR = REPO_ROOT / "backend"

APP_PARENT = BACKEND_DIR if (BACKEND_DIR / "app").is_dir() else REPO_ROOT
for path in (str(SCRIPTS_DIR), str(APP_PARENT)):
    if path not in sys.path:
        sys.path.insert(0, path)

import generate_env  # noqa: E402
import uvicorn  # noqa: E402
from seed_data import DEMO_NICKNAME, DEMO_PIN, seed_demo  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import User  # noqa: E402
from app.services.seed_service import seed_challenges  # noqa: E402


def ensure_env() -> None:
    env_path = REPO_ROOT / ".env"
    if env_path.exists():
        return
    env_path.write_text(generate_env.build_env_text(), encoding="utf-8")
    print(f"Created {env_path} with a new JWT_SECRET and FERNET_KEY.")


def prepare_database() -> None:
    init_db()
    with SessionLocal() as db:
        count = seed_challenges(db)
        demo = db.scalar(select(User).where(User.nickname == DEMO_NICKNAME))
        if demo is None:
            seed_demo(db)
            print(f"Demo user created: nickname={DEMO_NICKNAME} pin={DEMO_PIN}")
        else:
            print("Demo user already exists. Run scripts/seed_data.py to reset it.")
        print(f"Challenges available: {count}")
    dist_index = REPO_ROOT / "frontend" / "dist" / "index.html"
    if dist_index.is_file():
        print("Web app: served by this server from frontend/dist.")
    else:
        print(
            "Warning: frontend/dist is missing. The API works, but the web app is not served. "
            "Run `npm run build` in frontend/ first."
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    ensure_env()
    prepare_database()
    print(f"Starting MindCare on http://{args.host}:{args.port}")
    print(f"API docs: http://{args.host}:{args.port}/docs")
    uvicorn.run("app.main:app", host=args.host, port=args.port, app_dir=str(BACKEND_DIR))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
