import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.identity import session_store as store
from app.identity.credentials import InvalidCredentials
from app.identity.schemas import Bootstrap, Grant, Login, Member, Preferences, PreferencesPatch
from app.identity.service import IdentityService

ACCESS_SECONDS = 600
FAMILY_SECONDS = 14 * 86400
ISSUER = "career-navigator-api"
AUDIENCE = "career-navigator-web"


class InvalidSession(Exception):
    pass


class InvalidCSRF(Exception):
    pass


class StaleSettings(Exception):
    pass


@dataclass(frozen=True)
class Issued:
    grant: Grant
    refresh: str = field(repr=False)
    max_age: int


def digest(value: str) -> bytes:
    return hashlib.sha256(value.encode()).digest()


class SessionService:
    def __init__(self, sessions: async_sessionmaker[AsyncSession], access_key: str, csrf_key: str):
        if access_key == csrf_key or min(len(access_key), len(csrf_key)) < 32:
            raise ValueError("Configure independent signing keys")
        self.sessions = sessions
        self.access_key = access_key
        self.csrf_key = csrf_key.encode()

    def csrf(self, sid: UUID, nonce: bytes) -> str:
        return hmac.new(self.csrf_key, sid.bytes + nonce, "sha256").hexdigest()

    def issue(self, sid: UUID, owner: UUID, nonce: bytes, raw: str, ttl: int) -> Issued:
        import jwt

        now = int(datetime.now(UTC).timestamp())
        lifetime = min(ACCESS_SECONDS, ttl)
        access = jwt.encode(
            {
                "iss": ISSUER,
                "aud": AUDIENCE,
                "sub": str(owner),
                "sid": str(sid),
                "iat": now,
                "exp": now + lifetime,
                "jti": str(uuid4()),
            },
            self.access_key,
            algorithm="HS256",
        )
        grant = Grant(access_token=access, expires_in=lifetime, csrf_token=self.csrf(sid, nonce))
        return Issued(grant, raw, ttl)

    async def create(self, owner: UUID) -> Issued:
        sid, nonce, raw = uuid4(), secrets.token_bytes(32), secrets.token_urlsafe(32)
        async with self.sessions.begin() as db:
            if not await store.start(db, sid, owner, nonce, digest(raw)):
                raise InvalidCredentials
            return self.issue(sid, owner, nonce, raw, FAMILY_SECONDS)

    async def use_cookie(
        self, action: Literal["csrf", "refresh", "logout"], raw: str, csrf: str = ""
    ) -> Issued | Bootstrap | None:
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", raw):
            raise InvalidSession
        old = digest(raw)
        async with self.sessions.begin() as db:
            row = await store.lock(db, old)
            if row is None:
                raise InvalidSession
            ttl = int((row.expires - datetime.now(UTC)).total_seconds())
            if ttl < 1:
                raise InvalidSession
            expected = self.csrf(row.sid, row.nonce)
            if action != "csrf" and not hmac.compare_digest(csrf.encode(), expected.encode()):
                raise InvalidCSRF
            if row.used or action == "logout":
                await store.revoke(db, row.sid, old)
            elif action == "csrf":
                return Bootstrap(csrf_token=expected)
            elif action == "refresh":
                new = secrets.token_urlsafe(32)
                if not await store.rotate(db, row.sid, old, digest(new)):
                    raise InvalidSession
                return self.issue(row.sid, row.member_id, row.nonce, new, ttl)
        # Raising inside the transaction would roll back replay revocation.
        if row.used:
            raise InvalidSession
        return None

    def principal(self, token: str) -> tuple[UUID, UUID]:
        """Verify claims. Each operation must also check the live session in PostgreSQL."""
        import jwt

        try:
            claims = jwt.decode(
                token,
                self.access_key,
                algorithms=["HS256"],
                audience=AUDIENCE,
                issuer=ISSUER,
                options={"require": ["sub", "sid", "iat", "exp", "iss", "aud", "jti"]},
            )
            owner, sid = UUID(claims["sub"]), UUID(claims["sid"])
        except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError):
            raise InvalidSession from None
        return sid, owner

    async def reauthenticate(
        self, token: str, password: SecretStr, identity: IdentityService
    ) -> tuple[UUID, UUID]:
        member = await self.member(token)
        verified = await identity.authenticate(Login(email=member.email, password=password))
        sid, owner = self.principal(token)
        if verified != owner:
            raise InvalidCredentials
        return sid, owner

    async def delete_account(
        self, token: str, password: SecretStr, revision: int, identity: IdentityService
    ) -> None:
        sid, owner = await self.reauthenticate(token, password, identity)
        async with self.sessions.begin() as db:
            result = await store.request_erasure(db, sid, owner, revision)
            if result is None:
                raise InvalidSession
            if not result:
                raise StaleSettings

    async def member(self, token: str, patch: PreferencesPatch | None = None) -> Member:
        sid, owner = self.principal(token)
        async with self.sessions.begin() as db:
            if patch is not None:
                changed = await store.save_preferences(db, sid, owner, patch)
                if changed is None:
                    raise InvalidSession
                if not changed:
                    raise StaleSettings
            row = await store.preferences(db, sid, owner)
            if row is None:
                raise InvalidSession
            return Member(
                id=owner,
                email=row.email,
                revision=row.revision,
                settings=Preferences(theme=row.theme, locale=row.locale),
            )
