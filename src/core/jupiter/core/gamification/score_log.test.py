"""Tests for the score log of a user."""

import pytest
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityAlreadyExistsError


def test_a_new_log_belongs_to_its_user() -> None:
    """And to no one else."""
    log = ScoreLog.new_score_log(make_domain_context(), EntityId("3"))

    assert log.user.ref_id == EntityId("3")


async def test_every_user_has_one_of_their_own(world: World) -> None:
    """From when they sign up."""
    bob = await another_user(world, "Bob")
    async with world.uow() as uow:
        ada_log = await uow.get_for(ScoreLog).load_by_parent(world.user_ref_id)
        bob_log = await uow.get_for(ScoreLog).load_by_parent(bob)

    assert ada_log.parent_ref_id == world.user_ref_id
    assert bob_log.parent_ref_id == bob
    assert ada_log.ref_id != bob_log.ref_id


async def test_a_user_has_only_one(world: World) -> None:
    """A second is refused."""
    with pytest.raises(EntityAlreadyExistsError):
        async with world.uow() as uow:
            await uow.get_for(ScoreLog).create(
                ScoreLog.new_score_log(world.domain_context(), world.user_ref_id)
            )
