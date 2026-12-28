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
# Preserve existing database credentials when upgrading a Phase 1 installation.
content = path.read_text(encoding="ascii")
configured = {line.partition("=")[0].strip() for line in content.splitlines()}
missing = [
    key
    for key in ("ACCESS_KEY", "CSRF_KEY", "WORKER_PASSWORD")
    if key not in configured
]
if missing:
    with path.open("a", encoding="ascii") as file:
        if content and not content.endswith("\n"):
            print(file=file)
        for key in missing:
            print(f"{key}={secrets.token_hex(32)}", file=file)
print(path)
