"""Stand-ins for the user storage and the account closing, with no database.

These serve the older tests, which build use cases by hand. New tests run on a
real database through the ``world`` fixture instead (ADR 0027).
"""

from types import SimpleNamespace
from typing import Any, ClassVar

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


class FakeUserRepository:
    """A user repository over a few users, which remembers what it saved."""

    def __init__(self, users: list[User], archived: set[str] | None = None) -> None:
        """A repository with ``users``, of which those in ``archived`` are archived."""
        self._users = users
        self._archived = archived or set()
        self.saved: list[User] = []

    async def find_all(self) -> list[User]:
        """The users who are not archived."""
        return [u for u in self._users if str(u.ref_id) not in self._archived]

    async def load_by_id(self, ref_id: EntityId, allow_archived: bool = False) -> User:
        """The user with ``ref_id``, if there is one, archived only if allowed."""
        for user in self._users:
            if user.ref_id == ref_id and (
                allow_archived or str(ref_id) not in self._archived
            ):
                return user
        raise EntityNotFoundError(f"No user {ref_id}")

    async def save(self, user: User) -> User:
        """Remember ``user`` as saved."""
        self.saved.append(user)
        return user


def fake_user_uow(users: list[User], archived: set[str] | None = None) -> Any:  # type: ignore[explicit-any]
    """A unit of work whose every repository is a ``FakeUserRepository``."""
    repo = FakeUserRepository(users, archived)
    return SimpleNamespace(get_for=lambda _entity: repo, get=lambda _repo: repo)


class RecordingCloseUserAccountService:
    """Stands in for the close service, and remembers what it was asked.

    The calls are kept on the class: call ``reset`` before each test.
    """

    calls: ClassVar[list[tuple[str, Any]]] = []  # type: ignore[explicit-any]

    def __init__(self, ports: Any) -> None:  # type: ignore[explicit-any]
        """Build it, ignoring the ports."""

    @classmethod
    def reset(cls) -> None:
        """Forget the calls so far."""
        cls.calls = []

    async def archive_in_transaction(  # type: ignore[explicit-any]
        self, ctx: Any, uow: Any, user: User, reason: JupiterArchivalReason
    ) -> EntityId:
        """Remember the archive, and give the user's workspace."""
        self.calls.append(("archive", (user.ref_id, reason)))
        return EntityId("900")

    async def clean_up_after_commit(self, *args: Any) -> None:  # type: ignore[explicit-any]
        """Remember the clean-up."""
        self.calls.append(("clean_up", args))
