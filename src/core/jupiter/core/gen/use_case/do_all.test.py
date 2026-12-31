"""Tests for generating what users have planned, across workspaces."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any

import pytest
from jupiter.core.apps.habits.testing.builders import a_habit, tasks_of
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.gen.use_case.do_all import GenDoAllArgs, GenDoAllUseCase
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.testing.sqlite_world import (
    NOW,
    LicensingWorld,
    context_at,
    licensing_use_case,
    run_in_licensing_world,
)
from jupiter.core.testing.workspace_failures import FailsForOneWorkspace
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.core.users.testing.timezones import (
    NEW_YORK,
    NEW_YORK_EVENING,
    SYDNEY,
    move_to,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp


# Jobs that make things for users leave the read-only ones alone.
def test_gen_skips_a_workspace_whose_access_is_read_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only the workspace of the user with a license in force is generated.

    On hosted, each user's own license counts.
    """
    import jupiter.core.gen.use_case.do_all as gen_do_all
    from jupiter.core.gen.use_case.do_all import (
        GenDoAllArgs,
        GenDoAllUseCase,
    )
    from jupiter.core.user_workspace_link.user_workspace_link import (
        UserWorkspaceLink,
    )
    from jupiter.core.workspaces.root import Workspace

    generated: list[Any] = []

    class FakeGenService:
        def __init__(self, **_: Any) -> None:
            pass

        async def do_it(self, workspace: Any, **_: Any) -> None:
            generated.append(workspace.name)

    monkeypatch.setattr(gen_do_all, "GenService", FakeGenService)
    monkeypatch.setattr(
        gen_do_all,
        "infer_sync_targets_for_enabled_features",
        lambda *_args, **_kwargs: [],
    )

    @asynccontextmanager
    async def unit_of_work(uow: Any) -> AsyncIterator[Any]:
        yield uow

    def finds(value: Any) -> Any:
        async def find_all(**_: Any) -> Any:
            return value

        return SimpleNamespace(find_all=find_all)

    async def scenario(world_: LicensingWorld) -> None:
        paying = await world_.user(60)
        await world_.license(
            paying,
            holder_kind=LicenseHolderKind.USER,
            starts_days=-1,
            ends_days=300,
        )
        lapsed = await world_.user(90)
        await world_.license(
            lapsed,
            holder_kind=LicenseHolderKind.USER,
            starts_days=-200,
            ends_days=-100,
            grace_days=30,
        )
        workspaces = [
            SimpleNamespace(ref_id=EntityId("100"), name="paying"),
            SimpleNamespace(ref_id=EntityId("101"), name="lapsed"),
        ]
        links = [
            SimpleNamespace(
                workspace_ref_id=workspaces[0].ref_id, user_ref_id=paying.ref_id
            ),
            SimpleNamespace(
                workspace_ref_id=workspaces[1].ref_id, user_ref_id=lapsed.ref_id
            ),
        ]
        fakes: dict[Any, Any] = {
            Workspace: finds(workspaces),
            UserWorkspaceLink: finds(links),
            User: finds([paying, lapsed]),
        }
        uow = SimpleNamespace(
            get=world_.uow.get,
            get_for=lambda entity_type: fakes.get(entity_type)
            or world_.uow.get_for(entity_type),
        )
        use_case = licensing_use_case(GenDoAllUseCase, hosting=Hosting.HOSTED_GLOBAL)
        use_case._ports = SimpleNamespace(
            domain_storage_engine=SimpleNamespace(
                get_unit_of_work=lambda: unit_of_work(uow)
            )
        )
        use_case._concept_registry = SimpleNamespace()
        use_case._time_provider = SimpleNamespace(get_current_time=lambda: NOW)
        use_case._progress_reporter_factory = SimpleNamespace(
            new_reporter=lambda _: SimpleNamespace()
        )
        await use_case._execute(
            SimpleNamespace(domain_context=context_at(NOW)), GenDoAllArgs()
        )

    run_in_licensing_world(scenario)

    assert generated == ["paying"]


async def test_a_workspace_that_fails_is_skipped_and_the_others_go_on(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its error is logged, and the next workspace is still generated."""
    _, bobs = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    service = FailsForOneWorkspace(failing=world.workspace_ref_id)
    monkeypatch.setattr("jupiter.core.gen.use_case.do_all.GenService", service)

    await world.execute(GenDoAllUseCase, GenDoAllArgs())

    assert service.done == [bobs]


async def test_each_workspace_is_generated_for_the_day_of_its_user(
    world: World,
) -> None:
    """At the same moment it is one day in New York and the next in Sydney."""
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    adas = await a_habit(world, period=RecurringTaskPeriod.DAILY)
    bobs = await a_habit(world, period=RecurringTaskPeriod.DAILY, as_user=bob)
    await move_to(world, NEW_YORK)
    await move_to(world, SYDNEY, as_user=bob)
    world.time.set(NEW_YORK_EVENING)

    await world.execute(GenDoAllUseCase, GenDoAllArgs())
    await world.execute(GenDoAllUseCase, GenDoAllArgs())

    assert [str(task.due_date) for task in await tasks_of(world, adas)] == [
        "2026-06-30",
        "2026-06-15",
    ]
    assert [str(task.due_date) for task in await tasks_of(world, bobs)] == [
        "2026-07-01",
        "2026-06-15",
    ]


async def test_the_day_turns_when_it_does_for_the_user(world: World) -> None:
    """Not at midnight UTC, and only once."""
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)
    await move_to(world, NEW_YORK)
    world.time.set(Timestamp.from_components(2026, 6, 15, 20, 0))

    for _ in range(12):
        await world.execute(GenDoAllUseCase, GenDoAllArgs())
        world.time.advance(hours=1)

    [today, yesterday] = await tasks_of(world, habit)
    assert str(yesterday.due_date) == "2026-06-15"
    assert str(today.due_date) == "2026-06-16"
    assert today.created_time == Timestamp.from_components(2026, 6, 16, 4, 0)
