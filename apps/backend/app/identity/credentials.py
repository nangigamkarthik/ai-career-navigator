"""Credential decisions shared by the identity service and its tests."""

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from uuid import UUID


class IdentityBusy(Exception):
    pass


class InvalidCredentials(Exception):
    pass


class AttemptBudget:
    """One sliding window per local process, shared by registration and login."""

    def __init__(self):
        self.attempts: deque[float] = deque()

    def reserve(self, now: float) -> None:
        while self.attempts and now - self.attempts[0] >= 60:
            self.attempts.popleft()
        if len(self.attempts) >= 12:
            raise IdentityBusy
        self.attempts.append(now)


@dataclass(frozen=True)
class Credential:
    user_id: UUID
    encoded: str = field(repr=False)


def check_password(
    credential: Credential | None,
    password: str,
    dummy_hash: str,
    matches: Callable[[str, str], bool],
) -> UUID:
    """Missing and inactive users still pay for one password verification."""
    encoded = credential.encoded if credential else dummy_hash
    verified = matches(encoded, password)
    if credential is None or not verified:
        raise InvalidCredentials
    return credential.user_id
