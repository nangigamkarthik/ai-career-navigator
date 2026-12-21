"""Write local Compose credentials outside the repository without overwriting them."""

import os
import secrets
from pathlib import Path

base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".config")
path = base / "career-navigator" / "local.env"
path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
if not path.exists():
    with open(
        path, "x", encoding="ascii", opener=lambda p, flags: os.open(p, flags, 0o600)
    ) as file:
        for key in ("POSTGRES_PASSWORD", "MIGRATION_PASSWORD", "APP_PASSWORD"):
            print(f"{key}={secrets.token_hex(32)}", file=file)
print(path)
