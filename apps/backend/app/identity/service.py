import asyncio
from collections import deque
from time import monotonic
from uuid import uuid4

from argon2 import PasswordHasher, Type
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.identity.repository import insert_member
from app.identity.schemas import Account, Registration


class RegistrationBusy(Exception):
    pass


class DuplicateAccount(Exception):
    pass


class RegistrationService:
    """Single-process budget for the loopback-only application."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]):
        self.sessions = sessions
        self.hasher = PasswordHasher(type=Type.ID, memory_cost=65536, time_cost=3, parallelism=1)
        self.hash_slots = asyncio.Semaphore(2)
        self.attempts: deque[float] = deque()

    def reserve(self, now: float) -> None:
        while self.attempts and now - self.attempts[0] >= 60:
            self.attempts.popleft()
        if len(self.attempts) >= 12:
            raise RegistrationBusy
        self.attempts.append(now)

    async def register(self, data: Registration) -> Account:
        self.reserve(monotonic())
        # Keep expensive work off the event loop and outside the database transaction.
        async with self.hash_slots:
            hashed = await asyncio.to_thread(self.hasher.hash, data.password.get_secret_value())
        user = Account(id=uuid4(), email=data.email)
        async with self.sessions.begin() as session:
            if not await insert_member(session, user.id, user.email, hashed):
                raise DuplicateAccount
        return user
