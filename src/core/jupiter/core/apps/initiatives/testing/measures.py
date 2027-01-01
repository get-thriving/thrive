"""Builders for the outcomes and efforts of initiatives, and for their progress."""

from jupiter.core.apps.big_plans.testing.builders import a_big_plan, big_plan_link
from jupiter.core.apps.chores.testing.builders import a_chore, chore_link
from jupiter.core.apps.habits.testing.builders import a_habit, habit_link
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.sub.measure.checkpoint import InitiativeCheckpoint
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.moment import InitiativeMoment
from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.one_of import (
    OneOfInitiativeTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.sub.measure.target.smart_list import (
    InitiativeSmartListTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.times import InitiativeTimesTarget
from jupiter.core.apps.initiatives.sub.measure.use_case.create import (
    InitiativeMeasureCreateArgs,
    InitiativeMeasureCreateUseCase,
)
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    smart_list_link,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


def checkpoints(*values: tuple[float, str | None]) -> list[InitiativeCheckpoint]:
    """Checkpoints, each from its value and its day."""
    return [
        InitiativeCheckpoint(value, ADate.from_str(date) if date else None)
        for value, date in values
    ]


async def a_measure(
    world: World,
    initiative: Initiative,
    subject: EntityLink,
    target: OneOfInitiativeTarget,
    role: InitiativeMeasureRole | None = None,
    *,
    as_user: EntityId | None = None,
) -> InitiativeMeasure:
    """Put something in an initiative."""
    result = await world.execute(
        InitiativeMeasureCreateUseCase,
        InitiativeMeasureCreateArgs(
            initiative_ref_id=initiative.ref_id,
            role=role,
            subject=subject,
            target=target,
        ),
        as_user=as_user,
    )
    return result.new_measure


def a_moment(
    today: str,
    *,
    start: str = "2026-01-01",
    end: str = "2026-12-31",
    is_finished: bool = False,
) -> InitiativeMoment:
    """A day in an initiative that runs for all of 2026 unless asked."""
    open_day, last_day = ADate.from_str(today), ADate.from_str(end)
    return InitiativeMoment(
        start=ADate.from_str(start),
        end=last_day,
        open_day=min(open_day, last_day.next_day()),
        is_settled=is_finished or open_day > last_day,
        done_by=None,
    )


def how_checkpoints_went(
    progress: InitiativeMeasureProgress,
) -> list[tuple[str, float | None]]:
    """The state of each checkpoint, and what there was at the time."""
    return [(str(c.state.value), c.actual) for c in progress.checkpoints]


async def one_measure_of_each_kind(world: World) -> list[InitiativeMeasure]:
    """An initiative with a metric, a smart list, a big plan, a habit and a chore."""
    initiative = await an_initiative(world)
    by_the_end = checkpoints((50, None))
    return [
        await a_measure(world, initiative, subject, target)
        for subject, target in (
            (
                metric_link(await a_metric(world)),
                InitiativeMetricTarget.new(InitiativeTargetSide.AT_LEAST, by_the_end),
            ),
            (
                smart_list_link(await a_smart_list(world)),
                InitiativeSmartListTarget.new(by_the_end),
            ),
            (
                big_plan_link(await a_big_plan(world)),
                InitiativeBigPlanTarget.new(None),
            ),
            (habit_link(await a_habit(world)), InitiativeShareTarget.new(by_the_end)),
            (chore_link(await a_chore(world)), InitiativeTimesTarget.new(by_the_end)),
        )
    ]
