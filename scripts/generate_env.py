"""Create `mindcare/.env` with fresh random secrets, or copy from `.env.example`.

Usage (from anywhere):
    python scripts/generate_env.py           # create .env from .env.example + secrets
    python scripts/generate_env.py --force   # overwrite an existing .env
"""

from __future__ import annotations

import argparse
import secrets
import sys
from pathlib import Path

try:
    from cryptography.fernet import Fernet
except ImportError:  # pragma: no cover - helpful message when deps are missing
    print("Install backend requirements first: pip install -r backend/requirements.txt")
    sys.exit(1)

REPO_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = REPO_ROOT / ".env"
EXAMPLE_PATH = REPO_ROOT / ".env.example"


def build_env_text() -> str:
    template = EXAMPLE_PATH.read_text(encoding="utf-8") if EXAMPLE_PATH.exists() else ""
    jwt_secret = secrets.token_urlsafe(48)
    fernet_key = Fernet.generate_key().decode()
    lines: list[str] = []
    seen_jwt = False
    seen_fernet = False
    for line in template.splitlines():
        if line.startswith("JWT_SECRET="):
            lines.append(f"JWT_SECRET={jwt_secret}")
            seen_jwt = True
        elif line.startswith("FERNET_KEY="):
            lines.append(f"FERNET_KEY={fernet_key}")
            seen_fernet = True
        else:
            lines.append(line)
    if not seen_jwt:
        lines.append(f"JWT_SECRET={jwt_secret}")
    if not seen_fernet:
        lines.append(f"FERNET_KEY={fernet_key}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="overwrite an existing .env")
    args = parser.parse_args()
    if ENV_PATH.exists() and not args.force:
        print(f"{ENV_PATH} already exists. Use --force to overwrite it.")
        return 0
    ENV_PATH.write_text(build_env_text(), encoding="utf-8")
    print(f"Wrote {ENV_PATH} with a new JWT_SECRET and FERNET_KEY.")
    print("Keep this file private. It is listed in .gitignore.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
