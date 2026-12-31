"""Tests for renaming a circle."""

import pytest
from jupiter.core.apps.prm.sub.circle.name import CircleName
from jupiter.core.apps.prm.sub.circle.use_case.update import (
    CircleUpdateArgs,
    CircleUpdateUseCase,
)
from jupiter.core.apps.prm.testing.builders import a_circle
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World
from jupiter.framework.update_action import UpdateAction


async def test_a_circle_is_renamed_by_its_owner(world: World) -> None:
    """Not by a stranger."""
    bob = await another_user(world)
    friends = await a_circle(world)

    result = await world.execute(
        CircleUpdateUseCase,
        CircleUpdateArgs(
            ref_id=friends.ref_id, name=UpdateAction.change_to(CircleName("Pals"))
        ),
    )

    assert str(result.updated_circle.name) == "Pals"
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            CircleUpdateUseCase,
            CircleUpdateArgs(
                ref_id=friends.ref_id, name=UpdateAction.change_to(CircleName("X"))
            ),
            as_user=bob,
        )
