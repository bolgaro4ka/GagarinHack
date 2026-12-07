"""Generate private local credentials exactly once."""

from pathlib import Path
import os
import secrets

path = Path(__file__).resolve().parents[1]
template = (path / ".env.example").read_text()
for key in ("DJANGO_SECRET", "DB_PASSWORD", "DEMO_PASSWORD", "DB_ROOT_PASSWORD"):
    template = template.replace(f"{key}=GENERATE", f"{key}={secrets.token_urlsafe(36)}")
try:
    with os.fdopen(
        os.open(path / ".env", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as out:
        out.write(template)
except FileExistsError:
    print("Существующий .env сохранён.")
