"""Tests for the summaries the fast info repository gives."""

from typing import Any

from jupiter.core.application.fast_info_repository import FastInfoRepository
from jupiter.core.application.use_case.get_summaries import (
    GetSummariesArgs,
    GetSummariesUseCase,
)
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.journals.testing.builders import a_journal
from jupiter.core.apps.life_plan.testing.builders import a_chapter, a_goal, an_aspect
from jupiter.core.apps.metrics.testing.builders import a_metric
from jupiter.core.apps.prm.testing.builders import a_person
from jupiter.core.apps.smart_lists.testing.builders import a_smart_list
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.core.testing.world import World
from jupiter.framework.realm.realm import WebRealm
from jupiter.framework.storage.repository import Repository
from pydantic_core import to_jsonable_python

_LISTS = (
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


def test_is_a_repository() -> None:
    """One each backend gives."""
    assert issubclass(FastInfoRepository, Repository)
    assert FastInfoRepository.__abstractmethods__


async def test_every_summary_goes_to_the_web_and_back(world: World) -> None:
    """As JSON, as the summaries the WebUI asks for do."""
    aspect = await an_aspect(world, "Health")
    await a_chapter(world, aspect)
    await a_goal(world, aspect)
    await a_vacation(world)
    await a_todo(world)
    await a_journal(world)
    await a_habit(world)
    await a_chore(world)
    await a_big_plan(world)
    await an_initiative(world)
    await a_smart_list(world)
    await a_metric(world)
    await a_person(world)
    flags: dict[str, Any] = {
        name: True
        for name in GetSummariesArgs.__dataclass_fields__
        if name.startswith("include_")
    }
    result = await world.execute(
        GetSummariesUseCase, GetSummariesArgs(allow_archived=False, **flags)
    )

    summaries: list[Any] = [result.root_aspect, result.root_dir]
    for name in _LISTS:
        found = getattr(result, name)
        assert found, name
        summaries.extend(found)

    for summary in summaries:
        raw = to_jsonable_python(encoded_in(summary, WebRealm))
        back = decoded_in(type(summary), raw, WebRealm)
        assert back == summary, (summary, back, raw)
