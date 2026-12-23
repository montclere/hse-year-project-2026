"""Одна учётная запись для владельца сервиса."""

import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from argon2 import PasswordHasher, extract_parameters
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .schemas import Login, Token

bearer = HTTPBearer(auto_error=False, description="Вставьте access_token из POST /auth/token.")


@dataclass(frozen=True, repr=False)
class Auth:
    username: str
    password_hash: str
    secret: str
    lifetime: timedelta

    @classmethod
    def load(cls) -> "Auth":
        username = os.environ["ADMIN_USERNAME"]
        password_hash = os.environ["ADMIN_PASSWORD_HASH"]
        secret = os.environ["JWT_SECRET"]
        minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
        if not username or len(secret) < 32 or minutes < 1:
            raise ValueError("Проверьте ADMIN_USERNAME, JWT_SECRET и время жизни токена")
        extract_parameters(password_hash)
        return cls(username, password_hash, secret, timedelta(minutes=minutes))

    def issue(self, login: Login) -> Token:
        try:
            PasswordHasher().verify(self.password_hash, login.password.get_secret_value())
        except VerificationError:
            raise unauthorized() from None
        if login.username != self.username:
            raise unauthorized()
        claims = {"sub": self.username, "exp": datetime.now(UTC) + self.lifetime}
        return Token(access_token=jwt.encode(claims, self.secret, algorithm="HS256"))


def unauthorized() -> HTTPException:
    return HTTPException(401, "Требуется авторизация", headers={"WWW-Authenticate": "Bearer"})


def require_admin(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> None:
    auth: Auth = request.app.state.auth
    if not credentials:
        raise unauthorized()
    try:
        claims = jwt.decode(
            credentials.credentials,
            auth.secret,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        raise unauthorized() from None
    if claims["sub"] != auth.username:
        raise HTTPException(403, "Недостаточно прав")
