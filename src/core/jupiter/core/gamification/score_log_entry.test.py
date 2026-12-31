"""Tests for the entries of the score log."""

import pytest
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.gamification.score_log_entry import ScoreLogEntry
from jupiter.core.gamification.score_source import ScoreSource
from jupiter.core.gamification.testing.builders import a_plan, a_task, score_log_of
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityAlreadyExistsError


@pytest.fixture()
def _no_lucky_puppy(monkeypatch: pytest.MonkeyPatch) -> None:
    """The dice never give the bonus."""
    monkeypatch.setattr(
        "jupiter.core.gamification.score_log_entry.random.randint", lambda a, b: 99
    )


@pytest.fixture()
def _lucky_puppy(monkeypatch: pytest.MonkeyPatch) -> None:
    """The dice always give the bonus."""
    monkeypatch.setattr(
        "jupiter.core.gamification.score_log_entry.random.randint", lambda a, b: 0
    )


@pytest.mark.usefixtures("_no_lucky_puppy")
@pytest.mark.parametrize(
    ("status", "difficulty", "is_key", "score"),
    [
        (InboxTaskStatus.DONE, Difficulty.EASY, False, 1),
        (InboxTaskStatus.DONE, Difficulty.MEDIUM, False, 2),
        (InboxTaskStatus.DONE, Difficulty.HARD, False, 5),
        (InboxTaskStatus.DONE, Difficulty.EASY, True, 2),
        (InboxTaskStatus.DONE, Difficulty.HARD, True, 6),
        (InboxTaskStatus.NOT_DONE, Difficulty.EASY, False, -1),
        (InboxTaskStatus.NOT_DONE, Difficulty.MEDIUM, False, -2),
        (InboxTaskStatus.NOT_DONE, Difficulty.HARD, False, -5),
        (InboxTaskStatus.NOT_DONE, Difficulty.HARD, True, -5),
    ],
)
async def test_an_inbox_task_scores_by_how_hard_and_key_it_was(
    world: World,
    status: InboxTaskStatus,
    difficulty: Difficulty,
    is_key: bool,
    score: int,
) -> None:
    """Failing costs as much as it is hard, being key does not make it worse."""
    task = await a_task(world, status, difficulty=difficulty, is_key=is_key)

    entry = ScoreLogEntry.new_from_inbox_task(
        world.domain_context(), EntityId("1"), task
    )

    assert entry.score == score
    assert entry.source == ScoreSource.INBOX_TASK
    assert entry.task_ref_id == task.ref_id
    assert entry.difficulty == difficulty
    assert entry.success == (status == InboxTaskStatus.DONE)
    assert str(entry.name) == f"For InboxTask #{task.ref_id} 'Buy milk'"


@pytest.mark.usefixtures("_lucky_puppy")
async def test_a_lucky_puppy_adds_a_point_to_a_done_task(world: World) -> None:
    """One in ten times."""
    task = await a_task(world, difficulty=Difficulty.MEDIUM, is_key=True)

    entry = ScoreLogEntry.new_from_inbox_task(
        world.domain_context(), EntityId("1"), task
    )

    assert entry.has_lucky_puppy_bonus is True
    assert entry.score == 4


@pytest.mark.usefixtures("_lucky_puppy")
async def test_a_task_not_done_has_no_lucky_puppy(world: World) -> None:
    """It is not even rolled for."""
    task = await a_task(world, InboxTaskStatus.NOT_DONE)

    entry = ScoreLogEntry.new_from_inbox_task(
        world.domain_context(), EntityId("1"), task
    )

    assert entry.has_lucky_puppy_bonus is None
    assert entry.score == -1


@pytest.mark.parametrize(
    "status",
    [InboxTaskStatus.NOT_STARTED, InboxTaskStatus.IN_PROGRESS, InboxTaskStatus.BLOCKED],
)
async def test_an_inbox_task_not_finished_has_no_score(
    world: World, status: InboxTaskStatus
) -> None:
    """It is refused."""
    task = await a_task(world, status)

    with pytest.raises(InputValidationError):
        ScoreLogEntry.new_from_inbox_task(world.domain_context(), EntityId("1"), task)


@pytest.mark.parametrize(
    ("status", "difficulty", "is_key", "score"),
    [
        (BigPlanStatus.DONE, Difficulty.EASY, False, 10),
        (BigPlanStatus.DONE, Difficulty.MEDIUM, False, 25),
        (BigPlanStatus.DONE, Difficulty.HARD, False, 50),
        (BigPlanStatus.DONE, Difficulty.EASY, True, 15),
        (BigPlanStatus.DONE, Difficulty.MEDIUM, True, 35),
        (BigPlanStatus.DONE, Difficulty.HARD, True, 75),
        (BigPlanStatus.NOT_DONE, Difficulty.EASY, False, -10),
        (BigPlanStatus.NOT_DONE, Difficulty.MEDIUM, False, -25),
        (BigPlanStatus.NOT_DONE, Difficulty.HARD, True, -50),
    ],
)
async def test_a_big_plan_scores_by_how_hard_and_key_it_was(
    world: World,
    status: BigPlanStatus,
    difficulty: Difficulty,
    is_key: bool,
    score: int,
) -> None:
    """With no lucky puppy, and no difficulty recorded."""
    big_plan = await a_plan(world, status, difficulty=difficulty, is_key=is_key)

    entry = ScoreLogEntry.new_from_big_plan(
        world.domain_context(), EntityId("1"), big_plan
    )

    assert entry.score == score
    assert entry.source == ScoreSource.BIG_PLAN
    assert entry.task_ref_id == big_plan.ref_id
    assert entry.difficulty is None
    assert entry.has_lucky_puppy_bonus is None
    assert entry.success == (status == BigPlanStatus.DONE)
    assert str(entry.name) == f"For BigPlan #{big_plan.ref_id} 'Move house'"


async def test_a_big_plan_not_finished_has_no_score(world: World) -> None:
    """It is refused."""
    big_plan = await a_plan(world, BigPlanStatus.IN_PROGRESS)

    with pytest.raises(InputValidationError):
        ScoreLogEntry.new_from_big_plan(world.domain_context(), EntityId("1"), big_plan)


@pytest.mark.usefixtures("_no_lucky_puppy")
async def test_a_task_is_scored_once(world: World) -> None:
    """A second entry for it is refused by storage."""
    task = await a_task(world)
    score_log = await score_log_of(world)

    async with world.uow() as uow:
        await uow.get_for(ScoreLogEntry).create(
            ScoreLogEntry.new_from_inbox_task(
                world.domain_context(), score_log.ref_id, task
            )
        )
    with pytest.raises(EntityAlreadyExistsError):
        async with world.uow() as uow:
            await uow.get_for(ScoreLogEntry).create(
                ScoreLogEntry.new_from_inbox_task(
                    world.domain_context(), score_log.ref_id, task
                )
            )


@pytest.mark.usefixtures("_no_lucky_puppy")
async def test_a_task_and_a_big_plan_with_the_same_id_are_scored_apart(
    world: World,
) -> None:
    """The source is part of what makes an entry unique."""
    task = await a_task(world)
    big_plan = await a_plan(world)
    assert task.ref_id == big_plan.ref_id
    score_log = await score_log_of(world)

    async with world.uow() as uow:
        await uow.get_for(ScoreLogEntry).create(
            ScoreLogEntry.new_from_inbox_task(
                world.domain_context(), score_log.ref_id, task
            )
        )
        await uow.get_for(ScoreLogEntry).create(
            ScoreLogEntry.new_from_big_plan(
                world.domain_context(), score_log.ref_id, big_plan
            )
        )
        entries = await uow.get_for(ScoreLogEntry).find_all(score_log.ref_id)

    assert {e.source for e in entries} == {ScoreSource.INBOX_TASK, ScoreSource.BIG_PLAN}
