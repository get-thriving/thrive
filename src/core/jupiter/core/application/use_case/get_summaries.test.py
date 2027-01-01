"""Tests for getting summaries of everything a user can see in their workspace."""

from typing import Any

from jupiter.core.application.use_case.get_summaries import (
    GetSummariesArgs,
    GetSummariesResult,
    GetSummariesUseCase,
)
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.journals.testing.builders import a_journal
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_active_vision,
    an_aspect,
)
from jupiter.core.apps.metrics.testing.builders import a_metric
from jupiter.core.apps.prm.testing.builders import a_person
from jupiter.core.apps.smart_lists.testing.builders import a_smart_list
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.utils.feature_flag_controls import infer_feature_flag_controls
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId

_KINDS = (
    "vacations",
    "schedule_streams",
    "aspects",
    "chapters",
    "goals",
    "milestones",
    "todo_tasks",
    "journals_last_year",
    "habits",
    "chores",
    "big_plans",
    "initiatives",
    "smart_lists",
    "metrics",
    "persons",
)


def _args(include: bool = True, **overrides: Any) -> GetSummariesArgs:
    fields: dict[str, Any] = {
        "allow_archived": False,
        "include_user": include,
        "include_workspace": include,
        "include_life_plan": include,
        "include_active_visions": include,
        "include_schedule_streams": include,
        "include_vacations": include,
        "include_aspects": include,
        "include_chapters": include,
        "include_goals": include,
        "include_milestones": include,
        "include_todo_tasks": include,
        "include_journals_last_year": include,
        "include_habits": include,
        "include_chores": include,
        "include_big_plans": include,
        "include_initiatives": include,
        "include_smart_lists": include,
        "include_metrics": include,
        "include_persons": include,
    }
    fields.update(overrides)
    return GetSummariesArgs(**fields)


async def _summaries(
    world: World, args: GetSummariesArgs | None = None, as_user: EntityId | None = None
) -> GetSummariesResult:
    return await world.execute(GetSummariesUseCase, args or _args(), as_user=as_user)


async def _one_of_each(world: World, as_user: EntityId | None = None) -> None:
    aspect = await an_aspect(world, "Health", as_user=as_user)
    await a_chapter(world, aspect, as_user=as_user)
    await a_goal(world, aspect, as_user=as_user)
    await a_vacation(world, as_user=as_user)
    await a_todo(world, as_user=as_user)
    await a_journal(world, as_user=as_user)
    await a_habit(world, as_user=as_user)
    await a_chore(world, as_user=as_user)
    await a_big_plan(world, as_user=as_user)
    await an_initiative(world, as_user=as_user)
    await a_smart_list(world, as_user=as_user)
    await a_metric(world, as_user=as_user)
    await a_person(world, as_user=as_user)


def _counts(result: GetSummariesResult) -> dict[str, int | None]:
    counts: dict[str, int | None] = {}
    for kind in _KINDS:
        found = getattr(result, kind)
        counts[kind] = None if found is None else len(found)
    return counts


async def test_everything_asked_for_comes(world: World) -> None:
    """With the root aspect and dir always."""
    await _one_of_each(world)

    result = await _summaries(world)

    assert result.user == await world.user()
    assert result.workspace == await world.workspace()
    assert result.life_plan is not None
    assert result.root_aspect is not None
    assert result.root_aspect.parent_aspect_ref_id is None
    assert result.root_dir is not None
    counts = _counts(result)
    assert all(count is not None and count >= 1 for count in counts.values()), counts
    assert result.access_invites == []
    assert result.access_requests == []


async def test_nothing_comes_that_was_not_asked_for(world: World) -> None:
    """But the root aspect and dir."""
    await _one_of_each(world)

    result = await _summaries(world, _args(include=False))

    assert result.user is None
    assert result.workspace is None
    assert result.life_plan is None
    assert result.active_vision is None
    assert all(count is None for count in _counts(result).values())
    assert result.root_aspect is not None
    assert result.root_dir is not None


async def test_a_feature_that_is_off_gives_nothing(world: World) -> None:
    """Even when asked for."""
    await a_habit(world)
    await world.set_workspace_feature(WorkspaceFeature.HABITS, False)

    result = await _summaries(world)

    assert result.habits is None


async def test_each_user_sees_their_own(world: World) -> None:
    """Even when the ids of a workspace and of its collections differ.

    A workspace made without its collections, as when signing up fails part
    way, takes an id the collections of the next one don't.
    """
    controls = infer_feature_flag_controls(world.global_properties)[1]
    async with world.uow() as uow:
        await uow.get_for(Workspace).create(
            Workspace.new_workspace(
                world.domain_context(),
                WorkspaceName("Half made"),
                controls,
                {feature: False for feature in WorkspaceFeature},
            )
        )
    bob = await another_user(world, "Bob")
    assert await workspace_of(world, bob) != EntityId("2")
    await _one_of_each(world, as_user=bob)
    await _one_of_each(world)

    bobs = _counts(await _summaries(world, as_user=bob))
    adas = _counts(await _summaries(world))

    assert bobs == adas, (bobs, adas)


async def test_the_active_vision_comes(world: World) -> None:
    """When there is one."""
    vision = await an_active_vision(world)

    result = await _summaries(world)

    assert result.active_vision is not None
    assert result.active_vision.ref_id == vision.ref_id
