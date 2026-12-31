"""UseCase for generating reports of progress."""

from collections.abc import Iterable

import inflection
from jupiter.cli.command.rendering import (
    entity_id_to_rich_text,
    entity_name_to_rich_text,
    inbox_task_status_to_rich_text,
    period_to_rich_text,
    user_score_overview_to_rich,
)
from jupiter.cli.config import JupiterLoggedInReadonlyCommand
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.features import WorkspaceFeature
from jupiter.core.report.breakdown import ReportBreakdown
from jupiter.core.report.period_result import (
    BigPlanWorkSummary,
    InboxTasksSummary,
    NestedResult,
    RecurringTaskWorkSummary,
    WorkableBigPlan,
    WorkableSummary,
)
from jupiter.core.report.use_case.report import (
    ReportResult,
    ReportUseCase,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich.tree import Tree


class Report(JupiterLoggedInReadonlyCommand[ReportUseCase, ReportResult]):
    """UseCase class for reporting progress."""

    def _render_result(
        self,
        console: Console,
        context: JupiterLoggedInReadonlyContext,
        result: ReportResult,
    ) -> None:
        period_result = result.period_result
        breakdowns = period_result.breakdowns
        sources = period_result.sources
        has_big_plans = context.workspace.is_feature_available(
            WorkspaceFeature.BIG_PLANS
        )
        has_life_plan = context.workspace.is_feature_available(
            WorkspaceFeature.LIFE_PLAN
        )

        rich_text = Text("🚀 ")
        rich_text.append(period_to_rich_text(period_result.period))
        rich_text.append(f" as of {period_result.today}:")
        rich_tree = Tree(rich_text, guide_style="bold bright_blue")

        if period_result.user_score_overview is not None:
            rich_tree.add(
                user_score_overview_to_rich(period_result.user_score_overview)
            )

        if ReportBreakdown.GLOBAL in breakdowns:
            global_tree = rich_tree.add(Text("🌍 Global:"))
            global_tree.add(
                _inbox_tasks_table(period_result.global_inbox_tasks_summary, sources)
            )
            if has_big_plans:
                global_tree.add(_big_plans_tree(period_result.global_big_plans_summary))

        for breakdown, title, items in (
            (
                ReportBreakdown.ASPECTS,
                "💡 By Aspects:",
                period_result.per_aspect_breakdown,
            ),
            (ReportBreakdown.GOALS, "🎯 By Goals:", period_result.per_goal_breakdown),
        ):
            if not has_life_plan or breakdown not in breakdowns:
                continue
            by_tree = rich_tree.add(Text(title))
            # An aspect or a goal is in the report for its big plans alone.
            for item in items:
                item_tree = by_tree.add(_id_and_name(item.ref_id, item.name))
                item_tree.add(_big_plans_tree(item.big_plans_summary))

        if ReportBreakdown.PERIODS in breakdowns:
            periods_tree = rich_tree.add(Text("⌛ By Periods:"))
            for period_item in period_result.per_period_breakdown:
                period_tree = periods_tree.add(
                    entity_name_to_rich_text(period_item.name)
                )
                period_tree.add(
                    _inbox_tasks_table(period_item.inbox_tasks_summary, sources)
                )
                if has_big_plans:
                    period_tree.add(_big_plans_tree(period_item.big_plans_summary))

        for feature, breakdown, title, recurring_items in (
            (
                WorkspaceFeature.HABITS,
                ReportBreakdown.HABITS,
                "💪 By Habits:",
                period_result.per_habit_breakdown,
            ),
            (
                WorkspaceFeature.CHORES,
                ReportBreakdown.CHORES,
                "♻️ By Chores:",
                period_result.per_chore_breakdown,
            ),
        ):
            if (
                not context.workspace.is_feature_available(feature)
                or breakdown not in breakdowns
            ):
                continue
            by_tree = rich_tree.add(Text(title))
            for print_period in RecurringTaskPeriod:
                by_tree.add(
                    _work_table(
                        Text("").append(period_to_rich_text(print_period)),
                        [
                            (item.ref_id, item.name, item.summary)
                            for item in recurring_items
                            if not item.archived and item.period == print_period
                        ],
                    )
                )

        if has_big_plans and ReportBreakdown.BIG_PLANS in breakdowns:
            rich_tree.add(
                _work_table(
                    Text("🌍 By Big Plan:"),
                    [
                        (item.ref_id, item.name, item.summary)
                        for item in sorted(
                            period_result.per_big_plan_breakdown,
                            key=lambda bp: _actionable_order(bp.actionable_date),
                        )
                    ],
                )
            )

        console.print(rich_tree)


def _status_label(status: InboxTaskStatus, label: str) -> Text:
    """The mark of a status, and what it is called."""
    return inbox_task_status_to_rich_text(status).append(Text(label))


def _id_and_name(ref_id: EntityId, name: EntityName) -> Text:
    """An entity as a line: its id, then its name."""
    return (
        Text("")
        .append(entity_id_to_rich_text(ref_id))
        .append(" ")
        .append(entity_name_to_rich_text(name))
    )


def _actionable_order(actionable_date: ADate | None) -> ADate:
    """What to sort by: the date to start, with the plans that have none last."""
    return actionable_date if actionable_date else ADate.from_str("2100-01-01")


def _count(count: int, ratio: float | None = None) -> Text:
    """A count, with its share when it has one, dim when it is none."""
    text = Text(f"{count}" if ratio is None else f"{count} ({ratio * 100:.0f}%)")
    if count == 0:
        text.stylize("dim")
    return text


def _work_table(
    title: Text,
    rows: Iterable[
        tuple[EntityId, EntityName, RecurringTaskWorkSummary | BigPlanWorkSummary]
    ],
) -> Table:
    """How many tasks of each habit, chore or big plan were in each state."""
    table = Table(title=title, title_justify="left", title_style="")
    table.add_column("Id")
    table.add_column("Name", width=64, no_wrap=True)
    table.add_column(Text("🧭 Created"), width=12, justify="right")
    for status, label in (
        (InboxTaskStatus.NOT_STARTED, " Not Started"),
        (InboxTaskStatus.IN_PROGRESS, " Working"),
        (InboxTaskStatus.NOT_DONE, " Not Done"),
        (InboxTaskStatus.DONE, " Done"),
    ):
        table.add_column(_status_label(status, label), width=12, justify="right")

    for ref_id, name, summary in rows:
        table.add_row(
            Text("").append(entity_id_to_rich_text(ref_id)),
            Text("").append(entity_name_to_rich_text(name)),
            _count(summary.created_cnt),
            _count(summary.not_started_cnt),
            _count(summary.working_cnt),
            _count(summary.not_done_cnt, summary.not_done_ratio),
            _count(summary.done_cnt, summary.done_ratio),
        )
    return table


def _inbox_tasks_table(summary: InboxTasksSummary, sources: list[str]) -> Table:
    """How many inbox tasks were in each state, in all and for each source."""
    table = Table(title="📥 Inbox Tasks:", title_justify="left", title_style="")
    table.add_column("State", width=16)
    table.add_column("Total", width=8, justify="right")
    for source in sources:
        table.add_column(_source_label(source), width=10, justify="right")

    states: list[tuple[Text, NestedResult]] = [
        (Text("📥 Created"), summary.created),
        (
            _status_label(InboxTaskStatus.NOT_STARTED, " Not Started"),
            summary.not_started,
        ),
        (_status_label(InboxTaskStatus.IN_PROGRESS, " Working"), summary.working),
        (_status_label(InboxTaskStatus.NOT_DONE, " Not Done"), summary.not_done),
        (_status_label(InboxTaskStatus.DONE, " Done"), summary.done),
    ]
    for label, nested in states:
        per_source = {i.source: i.count for i in nested.per_source_cnt}
        table.add_row(
            label,
            Text(f"{nested.total_cnt}"),
            *(Text(f"{per_source.get(source, 0)}") for source in sources),
        )
    return table


def _big_plans_tree(summary: WorkableSummary) -> Tree:
    """How many big plans were in each state, and which were done or not done."""
    tree = Tree(Text("🌍 Big Plans:"))
    tree.add(Text(f"🧭 Created: {summary.created_cnt}"))
    tree.add(
        _status_label(
            InboxTaskStatus.NOT_STARTED, f" Not Started: {summary.not_started_cnt}"
        )
    )
    tree.add(
        _status_label(InboxTaskStatus.IN_PROGRESS, f" Working: {summary.working_cnt}")
    )
    for status, label, big_plans in (
        (
            InboxTaskStatus.NOT_DONE,
            f" Not Done: {summary.not_done_cnt}",
            summary.not_done_big_plans,
        ),
        (InboxTaskStatus.DONE, f" Done: {summary.done_cnt}", summary.done_big_plans),
    ):
        status_tree = tree.add(_status_label(status, label))
        for big_plan in _by_actionable_date(big_plans):
            status_tree.add(_id_and_name(big_plan.ref_id, big_plan.name))
    return tree


def _by_actionable_date(big_plans: list[WorkableBigPlan]) -> list[WorkableBigPlan]:
    """The big plans, the first to start first."""
    return sorted(big_plans, key=lambda bp: _actionable_order(bp.actionable_date))


def _source_label(source: str) -> str:
    """The kind of entity a source is, in words: `TodoTask:std` is "Todo Task"."""
    return str(inflection.titleize(source.split(":", 1)[0]))
