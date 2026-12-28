import asyncio
import secrets
from time import monotonic
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.identity.credentials import AttemptBudget, check_password
from app.identity.repository import find_active_credential, insert_member
from app.identity.schemas import Account, Login, Registration


class DuplicateAccount(Exception):
    pass


class IdentityService:
    """Single-process budget for the loopback-only application."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]):
        from argon2 import PasswordHasher, Type

        self.sessions = sessions
        self.hasher = PasswordHasher(type=Type.ID, memory_cost=65536, time_cost=3, parallelism=1)
        self.hash_slots = asyncio.Semaphore(2)
        self.budget = AttemptBudget()
        self.dummy_hash = self.hasher.hash(secrets.token_urlsafe(32))

    def _matches(self, encoded: str, password: str) -> bool:
        from argon2.exceptions import InvalidHashError, VerificationError

        try:
            return self.hasher.verify(encoded, password)
        except (InvalidHashError, VerificationError):
            return False

    async def authenticate(self, data: Login) -> UUID:
        """Verify credentials only. Session issuance must recheck active state."""
        self.budget.reserve(monotonic())
        async with self.sessions() as session:
            credential = await find_active_credential(session, data.email)
        async with self.hash_slots:
            return await asyncio.to_thread(
                check_password,
                credential,
                data.password.get_secret_value(),
                self.dummy_hash,
                self._matches,
            )

    async def register(self, data: Registration) -> Account:
        self.budget.reserve(monotonic())
        # Keep expensive work off the event loop and outside the database transaction.
        async with self.hash_slots:
            hashed = await asyncio.to_thread(self.hasher.hash, data.password.get_secret_value())
        user = Account(id=uuid4(), email=data.email)
        async with self.sessions.begin() as session:
            if not await insert_member(session, user.id, user.email, hashed):
                raise DuplicateAccount
        return user
