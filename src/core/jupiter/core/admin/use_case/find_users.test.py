"""Tests for the admin's list of users."""

import asyncio

from jupiter.core.admin.use_case.find_users import (
    AdminFindUsersArgs,
    AdminFindUsersUseCase,
)
from jupiter.core.testing.bare_use_case import bare_use_case
from jupiter.core.testing.logged_in_context import make_readonly_context
from jupiter.core.users.role import UserRole
from jupiter.core.users.testing.builders import local_user
from jupiter.core.users.testing.fakes import fake_user_uow


def test_find_users_gives_summaries_sorted_by_name() -> None:
    """Users who are still around come back as summaries, by name."""
    admin = local_user("1", UserRole.ADMIN, "Zed")
    users = [
        admin,
        local_user("2", UserRole.STANDARD, "bea"),
        local_user("3", UserRole.STANDARD, "Al"),
    ]
    use_case = bare_use_case(AdminFindUsersUseCase)

    result = asyncio.run(
        use_case._perform_transactional_read(
            fake_user_uow(users, archived={"3"}),
            make_readonly_context(admin),
            AdminFindUsersArgs(),
        )
    )

    assert [str(s.name) for s in result.users] == ["bea", "Zed"]
    assert [s.role for s in result.users] == [UserRole.STANDARD, UserRole.ADMIN]
