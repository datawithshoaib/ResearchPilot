"""Verifies Neon Auth access tokens.

Neon Auth (Managed Better Auth) signs tokens with EdDSA (Ed25519). The public keys are
published at `<NEON_AUTH_BASE_URL>/.well-known/jwks.json`, and `iss` and `aud` are both
the origin of that URL.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from urllib.parse import urlsplit

import jwt
from jwt import PyJWKClient

from app.core.config import Settings

logger = logging.getLogger(__name__)

ALGORITHMS = ["EdDSA"]


class AuthError(Exception):
    """Raised when a token is missing, malformed, expired, or untrusted."""


@dataclass(frozen=True, slots=True)
class AuthUser:
    id: str
    email: str | None = None


class NeonAuthTokenVerifier:
    def __init__(self, settings: Settings) -> None:
        if not settings.neon_auth_base_url:
            raise AuthError("NEON_AUTH_BASE_URL is not configured on the server.")
        parts = urlsplit(settings.neon_auth_base_url)
        self._origin = f"{parts.scheme}://{parts.netloc}"
        # Caches keys and refetches on an unknown `kid` (key rotation).
        self._jwks = PyJWKClient(settings.neon_auth_jwks, cache_keys=True, lifespan=3600)

    def verify(self, token: str) -> AuthUser:
        try:
            key = self._jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                key,
                algorithms=ALGORITHMS,
                audience=self._origin,
                issuer=self._origin,
                # Absorbs clock skew: a fresh token can carry an iat a moment in our future.
                leeway=60,
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError as exc:
            raise AuthError("Your session is invalid or has expired. Please sign in again.") from exc

        return AuthUser(id=str(claims["sub"]), email=claims.get("email"))
