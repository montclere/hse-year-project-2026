"""Заполнить пустые настройки сервиса в .env без вывода секретов."""

from getpass import getpass
from pathlib import Path
from secrets import token_hex

from argon2 import PasswordHasher
from dotenv import dotenv_values, set_key


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    path = root / ".env"
    current = dotenv_values(path)
    defaults = dotenv_values(root / ".env.example")
    if not current.get("ADMIN_PASSWORD_HASH"):
        password = getpass("Придумайте пароль администратора (12–256 символов): ")
        if not 12 <= len(password) <= 256 or password != getpass("Повторите пароль: "):
            raise SystemExit("Проверьте длину и совпадение паролей. Настройки не изменены.")
        defaults["ADMIN_PASSWORD_HASH"] = PasswordHasher().hash(password)
    defaults["JWT_SECRET"] = token_hex(32)
    defaults["POSTGRES_PASSWORD"] = token_hex(24)
    for name, value in defaults.items():
        if value and not current.get(name):
            set_key(path, name, value)
    (root / "runs").mkdir(exist_ok=True)
    if not current.get("AITUNNEL_API_KEY"):
        print("Укажите AITUNNEL_API_KEY в .env.")


if __name__ == "__main__":
    main()
