"""Tests for checking what the properties of a widget point at."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.big_plans.use_case.archive import (
    BigPlanArchiveArgs,
    BigPlanArchiveUseCase,
)
from jupiter.core.apps.habits.testing.builders import a_habit, habit_link
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.initiatives.use_case.archive import (
    InitiativeArchiveArgs,
    InitiativeArchiveUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.home.sub.widget.properties.empty import EmptyHomeWidgetProperties
from jupiter.core.home.sub.widget.properties.initiative import (
    InitiativeHomeWidgetProperties,
)
from jupiter.core.home.sub.widget.properties.key_big_plans_progress import (
    KeyBigPlansProgressHomeWidgetProperties,
)
from jupiter.core.home.sub.widget.properties.key_habits_streaks import (
    KeyHabitsStreaksHomeWidgetProperties,
)
from jupiter.core.home.sub.widget.properties.one_of import OneOfHomeWidgetProperties
from jupiter.core.home.sub.widget.service.check_properties_references import (
    CheckHomeWidgetPropertiesReferencesService,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _check(
    world: World, properties: OneOfHomeWidgetProperties, user_ref_id: EntityId
) -> None:
    async with world.uow() as uow:
        await CheckHomeWidgetPropertiesReferencesService().do_it(
            uow, user_ref_id, properties
        )


async def test_what_the_user_can_read_is_fine(world: World) -> None:
    """Their own, or shared with them to read only."""
    bob = await another_user(world, "Bob")
    habit = await a_habit(world)
    shared = await a_habit(world, "Swim")
    await invite(world, habit_link(shared), bob, level=AccessLevel.READER)
    big_plan = await a_big_plan(world)

    await _check(world, EmptyHomeWidgetProperties.new(), world.user_ref_id)
    await _check(world, KeyHabitsStreaksHomeWidgetProperties.new([]), bob)
    await _check(
        world,
        KeyHabitsStreaksHomeWidgetProperties.new([habit.ref_id, shared.ref_id]),
        world.user_ref_id,
    )
    await _check(world, KeyHabitsStreaksHomeWidgetProperties.new([shared.ref_id]), bob)
    await _check(
        world,
        KeyBigPlansProgressHomeWidgetProperties.new([big_plan.ref_id]),
        world.user_ref_id,
    )


async def test_an_initiative_is_checked_when_one_is_chosen(world: World) -> None:
    """It is one that the user can read, and is not archived."""
    bob = await another_user(world, "Bob")
    initiative = await an_initiative(world)
    properties = InitiativeHomeWidgetProperties.new(initiative.ref_id)

    await _check(world, InitiativeHomeWidgetProperties.new(None), bob)
    await _check(world, properties, world.user_ref_id)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _check(world, properties, bob)

    await world.execute(
        InitiativeArchiveUseCase, InitiativeArchiveArgs(ref_id=initiative.ref_id)
    )
    with pytest.raises(InputValidationError, match="is archived"):
        await _check(world, properties, world.user_ref_id)


async def test_what_the_user_cannot_read_is_refused(world: World) -> None:
    """The habits and big plans of another user."""
    bob = await another_user(world, "Bob")
    habit = await a_habit(world)
    big_plan = await a_big_plan(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _check(
            world, KeyHabitsStreaksHomeWidgetProperties.new([habit.ref_id]), bob
        )
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _check(
            world, KeyBigPlansProgressHomeWidgetProperties.new([big_plan.ref_id]), bob
        )


async def test_what_is_archived_is_refused(world: World) -> None:
    """It never shows on the home page."""
    big_plan = await a_big_plan(world)
    await world.execute(
        BigPlanArchiveUseCase, BigPlanArchiveArgs(ref_id=big_plan.ref_id)
    )

    with pytest.raises(InputValidationError, match="is archived"):
        await _check(
            world,
            KeyBigPlansProgressHomeWidgetProperties.new([big_plan.ref_id]),
            world.user_ref_id,
        )
