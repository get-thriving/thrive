"""Tests for the admin's view of one invite."""

import asyncio
from types import SimpleNamespace

from jupiter.core.admin.testing.fakes import (
    DaysTimeProvider,
    FakeInvitesUow,
    new_invite,
)
from jupiter.core.admin.use_case.load_invite import (
    AdminLoadInviteArgs,
    AdminLoadInviteUseCase,
)
from jupiter.core.common.url_path import UrlPath
from jupiter.core.testing.bare_use_case import bare_use_case
from jupiter.core.testing.logged_in_context import make_readonly_context
from jupiter.core.users.role import UserRole
from jupiter.core.users.testing.builders import local_user


# Loading an invite.
def test_load_gives_the_invite_and_the_path_to_take_it_up_at() -> None:
    """The path is the global one, and the link is the web UI's to build."""
    admin = local_user("1", UserRole.ADMIN)
    invite = new_invite("10")
    uow = FakeInvitesUow([admin], [invite])
    use_case = bare_use_case(
        AdminLoadInviteUseCase,
        _time_provider=DaysTimeProvider(0),
        _global_properties=SimpleNamespace(
            webui_invite_path=UrlPath("/app/lifecycle/init/local/create-user-invite")
        ),
    )

    result = asyncio.run(
        use_case._perform_transactional_read(
            uow, make_readonly_context(admin), AdminLoadInviteArgs(ref_id=invite.ref_id)
        )
    )

    assert result.invite.external_id == invite.external_id
    assert str(result.invite_path) == "/app/lifecycle/init/local/create-user-invite"
