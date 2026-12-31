"""Tests for a user changing their name and timezone."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.timezone import Timezone
from jupiter.core.testing.world import World
from jupiter.core.users.name import UserName
from jupiter.core.users.use_case.update import UserUpdateArgs, UserUpdateUseCase
from jupiter.framework.update_action import UpdateAction


async def test_changes_and_saves_what_is_asked(world: World) -> None:
    """A new name, the same timezone."""
    before = await world.user()

    result = await world.execute(
        UserUpdateUseCase,
        UserUpdateArgs(
            name=UpdateAction.change_to(UserName("Ada L.")),
            timezone=UpdateAction.do_nothing(),
        ),
    )

    assert str(result.updated_user.name) == "Ada L."
    assert result.updated_user.timezone == before.timezone
    assert await world.user() == result.updated_user


async def test_moves_the_user_to_another_timezone(world: World) -> None:
    """The timezone sticks."""
    await world.execute(
        UserUpdateUseCase,
        UserUpdateArgs(
            name=UpdateAction.do_nothing(),
            timezone=UpdateAction.change_to(Timezone("Asia/Tokyo")),
        ),
    )

    assert str((await world.user()).timezone) == "Asia/Tokyo"


async def test_changes_only_the_user_signed_in(world: World) -> None:
    """A rename by Grace leaves Ada's name alone."""
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))

    await world.execute(
        UserUpdateUseCase,
        UserUpdateArgs(
            name=UpdateAction.change_to(UserName("Grace H.")),
            timezone=UpdateAction.do_nothing(),
        ),
        as_user=grace_ref_id,
    )

    assert str((await world.user()).name) == "Ada"
