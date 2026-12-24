"""Create local credentials without overwriting an existing .env."""
import secrets
from pathlib import Path

path = Path(__file__).resolve().parent.parent / ".env"
if path.exists():
    print("Keeping existing .env.")
    raise SystemExit(0)
with path.open("x", encoding="utf-8") as file:
    file.write(f"JWT_SECRET={secrets.token_urlsafe(48)}\n")
    file.write("API_USERNAME=operator\n")
    file.write(f"API_PASSWORD={secrets.token_urlsafe(24)}\n")
    file.write(f"POSTGRES_PASSWORD={secrets.token_hex(24)}\n")
    file.write("DATABASE_URL=sqlite:///./voice.db\n")
print("Created .env. Read API_PASSWORD locally to sign in.")
