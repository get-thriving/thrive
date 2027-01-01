"""Tests about initiatives.

They go through the two examples of RFC 0002: health as a focus for a while, and
reading the famous plays.
"""

import re
from collections.abc import Callable, Iterator
from datetime import UTC, datetime

import pytest
from jupiter_webapi_client.api.application.get_summaries import (
    sync_detailed as get_summaries_sync,
)
from jupiter_webapi_client.api.habits.habit_create import (
    sync_detailed as habit_create_sync,
)
from jupiter_webapi_client.api.home.home_tab_create import (
    sync_detailed as home_tab_create_sync,
)
from jupiter_webapi_client.api.home.home_widget_create import (
    sync_detailed as home_widget_create_sync,
)
from jupiter_webapi_client.api.initiatives.initiative_create import (
    sync_detailed as initiative_create_sync,
)
from jupiter_webapi_client.api.life_plan.goal_create import (
    sync_detailed as goal_create_sync,
)
from jupiter_webapi_client.api.metrics.metric_create import (
    sync_detailed as metric_create_sync,
)
from jupiter_webapi_client.api.metrics.metric_entry_create import (
    sync_detailed as metric_entry_create_sync,
)
from jupiter_webapi_client.api.test_helper.workspace_set_feature import (
    sync_detailed as workspace_set_feature_sync,
)
from jupiter_webapi_client.api.time_plans.time_plan_create import (
    sync_detailed as time_plan_create_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.difficulty import Difficulty
from jupiter_webapi_client.models.eisen import Eisen
from jupiter_webapi_client.models.get_summaries_args import GetSummariesArgs
from jupiter_webapi_client.models.get_summaries_result import GetSummariesResult
from jupiter_webapi_client.models.goal import Goal
from jupiter_webapi_client.models.goal_create_args import GoalCreateArgs
from jupiter_webapi_client.models.goal_create_result import GoalCreateResult
from jupiter_webapi_client.models.habit import Habit
from jupiter_webapi_client.models.habit_create_args import HabitCreateArgs
from jupiter_webapi_client.models.habit_create_result import HabitCreateResult
from jupiter_webapi_client.models.home_tab_create_args import HomeTabCreateArgs
from jupiter_webapi_client.models.home_tab_create_result import HomeTabCreateResult
from jupiter_webapi_client.models.home_tab_target import HomeTabTarget
from jupiter_webapi_client.models.home_widget import HomeWidget
from jupiter_webapi_client.models.home_widget_create_args import HomeWidgetCreateArgs
from jupiter_webapi_client.models.home_widget_create_result import (
    HomeWidgetCreateResult,
)
from jupiter_webapi_client.models.initiative import Initiative
from jupiter_webapi_client.models.initiative_create_args import InitiativeCreateArgs
from jupiter_webapi_client.models.initiative_create_result import (
    InitiativeCreateResult,
)
from jupiter_webapi_client.models.metric import Metric
from jupiter_webapi_client.models.metric_create_args import MetricCreateArgs
from jupiter_webapi_client.models.metric_create_result import MetricCreateResult
from jupiter_webapi_client.models.metric_direction import MetricDirection
from jupiter_webapi_client.models.metric_entry_create_args import (
    MetricEntryCreateArgs,
)
from jupiter_webapi_client.models.recurring_task_period import RecurringTaskPeriod
from jupiter_webapi_client.models.time_plan_create_args import TimePlanCreateArgs
from jupiter_webapi_client.models.time_plan_create_result import TimePlanCreateResult
from jupiter_webapi_client.models.widget_dimension import WidgetDimension
from jupiter_webapi_client.models.widget_type import WidgetType
from jupiter_webapi_client.models.workspace_feature import WorkspaceFeature
from jupiter_webapi_client.models.workspace_set_feature_args import (
    WorkspaceSetFeatureArgs,
)
from playwright.sync_api import Locator, Page, expect

from itests.helpers import (
    click_entity_archive,
    edit_inline_row_and_wait_for_save,
    fill_after_hydration,
    fill_and_enter,
    get_parsed_from_response,
    inline_row,
    wait_for_hydration,
)

_FEATURES = [
    WorkspaceFeature.INITIATIVES,
    WorkspaceFeature.LIFE_PLAN,
    WorkspaceFeature.METRICS,
    WorkspaceFeature.SMART_LISTS,
    WorkspaceFeature.TIME_PLANS,
]

_INITIATIVES = "/app/workspace/apps/initiatives"

# The initiative of the first example goes from the beginning of this year to the end
# of the next, so that today is always in it and its checkpoints are still to come.
_THIS_YEAR = datetime.now(UTC).year
_NEXT_YEAR = _THIS_YEAR + 1


@pytest.fixture(autouse=True, scope="module")
def _enable_initiatives_feature(
    logged_in_client: AuthenticatedClient,
) -> Iterator[None]:
    def set_features(value: bool) -> None:
        for feature in _FEATURES:
            workspace_set_feature_sync(
                client=logged_in_client,
                body=WorkspaceSetFeatureArgs(feature=feature, value=value),
            )

    try:
        set_features(True)
        yield
    finally:
        set_features(False)


@pytest.fixture()
def create_initiative(
    logged_in_client: AuthenticatedClient,
) -> Callable[[str], Initiative]:
    def _create_initiative(name: str) -> Initiative:
        result = initiative_create_sync(
            client=logged_in_client,
            body=InitiativeCreateArgs(
                name=name,
                is_key=False,
                start_date=f"{_THIS_YEAR}-01",
                end_date=f"{_NEXT_YEAR}-Q4",
            ),
        )
        return get_parsed_from_response(InitiativeCreateResult, result).new_initiative

    return _create_initiative


@pytest.fixture()
def weight(logged_in_client: AuthenticatedClient) -> Metric:
    """A metric that should go down, and has one entry."""
    result = metric_create_sync(
        client=logged_in_client,
        body=MetricCreateArgs(
            name="Weight",
            is_key=False,
            metric_direction=MetricDirection.DOWN_IS_GOOD,
        ),
    )
    metric = get_parsed_from_response(MetricCreateResult, result).new_metric
    metric_entry_create_sync(
        client=logged_in_client,
        body=MetricEntryCreateArgs(metric_ref_id=metric.ref_id, value=95),
    )
    return metric


@pytest.fixture()
def gym(logged_in_client: AuthenticatedClient) -> Habit:
    """A weekly habit."""
    result = habit_create_sync(
        client=logged_in_client,
        body=HabitCreateArgs(
            name="Go to the gym",
            period=RecurringTaskPeriod.WEEKLY,
            is_key=False,
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.MEDIUM,
        ),
    )
    return get_parsed_from_response(HabitCreateResult, result).new_habit


@pytest.fixture()
def goal(logged_in_client: AuthenticatedClient) -> Goal:
    """A goal of the aspect at the root of the life plan."""
    summaries = get_parsed_from_response(
        GetSummariesResult,
        get_summaries_sync(
            client=logged_in_client, body=GetSummariesArgs(include_aspects=True)
        ),
    )
    assert summaries.root_aspect
    result = goal_create_sync(
        client=logged_in_client,
        body=GoalCreateArgs(
            name="Get in great shape", aspect_ref_id=summaries.root_aspect.ref_id
        ),
    )
    return get_parsed_from_response(GoalCreateResult, result).new_goal


def _pick_date(page: Page, which: str, year: int, name: str) -> None:
    """Pick the month or quarter an initiative starts or ends in."""
    page.get_by_role("button", name=f"{which}:").click()
    picker = page.get_by_role("dialog", name=which)
    while picker.get_by_role("button", name=f"{name} {year}", exact=True).count() == 0:
        picker.get_by_role("button", name="The year after").click()
    picker.get_by_role("button", name=f"{name} {year}", exact=True).click()
    expect(picker).to_be_hidden()


def test_webui_initiative_view_nothing(page: Page) -> None:
    page.goto(_INITIATIVES)

    expect(page.locator("#trunk-panel")).to_contain_text(
        "There are no initiatives to show"
    )


def test_webui_initiative_create(page: Page) -> None:
    page.goto(f"{_INITIATIVES}/new")
    fill_after_hydration(page.locator('input[name="name"]'), "Famous plays")
    # The end goes first: it can't be before the start.
    _pick_date(page, "Ends", _NEXT_YEAR, "Jun")
    _pick_date(page, "Starts", _NEXT_YEAR, "Q1")
    page.locator("#initiative-create").get_by_role(
        "button", name="Create", exact=True
    ).click()

    page.wait_for_url(re.compile(rf"{_INITIATIVES}/\d+$"))
    expect(page.locator('input[name="name"]')).to_have_value("Famous plays")
    expect(page.locator('input[name="startDate"]')).to_have_value(f"{_NEXT_YEAR}-Q1")
    expect(page.locator('input[name="endDate"]')).to_have_value(f"{_NEXT_YEAR}-06")
    expect(page.locator("#trunk-panel")).to_contain_text("Famous plays")


def test_webui_initiative_update_in_place(page: Page, create_initiative) -> None:
    initiative = create_initiative("Health")
    page.goto(f"{_INITIATIVES}/{initiative.ref_id}")

    # It should have started by now, and the page only offers to say so.
    edit_inline_row_and_wait_for_save(
        page,
        "status",
        lambda _: page.get_by_role("button", name="Start it").click(),
    )
    expect(
        inline_row(page, "status").get_by_role("button", name="In progress")
    ).to_have_attribute("aria-pressed", "true")
    expect(page.get_by_role("button", name="Start it")).to_have_count(0)

    edit_inline_row_and_wait_for_save(
        page,
        "name",
        lambda row: fill_and_enter(
            row.locator('input[name="name"]'), "Health as a focus"
        ),
    )
    edit_inline_row_and_wait_for_save(
        page, "dates", lambda _: _pick_date(page, "Ends", _NEXT_YEAR, "Nov")
    )

    page.reload()
    expect(page.locator('input[name="name"]')).to_have_value("Health as a focus")
    expect(page.locator('input[name="endDate"]')).to_have_value(f"{_NEXT_YEAR}-11")
    expect(page.locator(f"#initiative-{initiative.ref_id}")).to_contain_text(
        "Health as a focus"
    )


def test_webui_initiative_health_as_a_focus(
    page: Page, create_initiative, weight: Metric, gym: Habit
) -> None:
    initiative = create_initiative("Health as a focus")
    page.goto(f"{_INITIATIVES}/{initiative.ref_id}")
    wait_for_hydration(page)

    # Weight is an outcome: at most 85, through 90 on the way there.
    page.get_by_role("link", name="Add outcome").click()
    page.get_by_label("Find by name").fill("wei")
    page.get_by_role("link", name="Weight").click()
    expect(page.get_by_role("button", name="At most")).to_have_attribute(
        "aria-pressed", "true"
    )
    page.get_by_label("Value 1").fill("85")
    page.get_by_role("button", name="Add checkpoint").click()
    page.get_by_label("Value 1").fill("90")
    page.get_by_role("button", name="Add outcome").click()

    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}")
    outcomes = page.locator("#initiative-outcomes")
    expect(outcomes).to_contain_text("Weight")
    expect(outcomes.get_by_label("Checkpoints").get_by_role("listitem")).to_have_count(
        2
    )
    expect(outcomes).to_contain_text("90 by")
    expect(outcomes).to_contain_text(f"85 by 31 Dec {_NEXT_YEAR}")

    # Going to the gym is an effort, counted in times.
    page.get_by_role("link", name="Add effort").click()
    page.get_by_role("link", name="Go to the gym").click()
    page.get_by_role("button", name="Number of times").click()
    page.get_by_label("Value 1").fill("20")
    page.get_by_role("button", name="Add effort").click()

    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}")
    expect(page.locator("#initiative-efforts")).to_contain_text("Weekly, 20 times by")

    # What is in it already can't be added again.
    page.get_by_role("link", name="Add effort").click()
    expect(
        page.get_by_label("Found").get_by_role("listitem").filter(has_text="gym")
    ).to_contain_text("Already an effort here")


def test_webui_initiative_measure_update_in_place(
    page: Page, create_initiative, gym: Habit
) -> None:
    initiative = create_initiative("Health as a focus")
    page.goto(
        f"{_INITIATIVES}/{initiative.ref_id}/measures/new?subject=Habit:std:{gym.ref_id}"
    )
    wait_for_hydration(page)
    page.get_by_role("button", name="Add effort").click()
    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}")
    page.locator("#initiative-efforts").get_by_role(
        "link", name="Go to the gym"
    ).click()
    page.wait_for_url(re.compile(r"/measures/\d+$"))

    edit_inline_row_and_wait_for_save(
        page, "target", lambda row: row.get_by_label("Value 1").fill("75")
    )
    expect(page.locator("#initiative-efforts")).to_contain_text("Weekly, 75% by")

    edit_inline_row_and_wait_for_save(
        page, "role", lambda row: row.get_by_role("button", name="Outcome").click()
    )
    expect(page.locator("#initiative-outcomes")).to_contain_text("Go to the gym")

    page.reload()
    expect(page.get_by_label("Value 1")).to_have_value("75")


def test_webui_initiative_famous_plays_with_a_new_list(
    page: Page, create_initiative
) -> None:
    initiative = create_initiative("Read the famous plays")
    page.goto(f"{_INITIATIVES}/{initiative.ref_id}")
    wait_for_hydration(page)

    # There is no list of them yet: it is made on its own page, which comes back.
    page.get_by_role("link", name="Add outcome").click()
    page.get_by_role("link", name="New smart list").click()
    page.wait_for_url("**/smart-lists/new?*")
    fill_after_hydration(page.locator('input[name="name"]'), "Plays")
    page.get_by_role("button", name="Create", exact=True).click()

    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}/measures/new?*")
    expect(page.get_by_label("Value 1")).to_have_value("100")
    page.get_by_role("button", name="Add outcome").click()

    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}")
    outcomes = page.locator("#initiative-outcomes")
    expect(outcomes).to_contain_text("Plays")
    expect(outcomes).to_contain_text("100% by")


def test_webui_initiative_of_a_habit_from_its_page(
    page: Page, create_initiative, gym: Habit
) -> None:
    initiative = create_initiative("Health as a focus")
    page.goto(f"/app/workspace/apps/habits/habits/{gym.ref_id}")
    wait_for_hydration(page)

    page.locator("#habit-initiatives").get_by_role(
        "link", name="Add To Initiative"
    ).click()
    page.wait_for_url(f"**{_INITIATIVES}/add?*")
    picker = page.locator("#leaf-panel")
    expect(picker).to_contain_text("Go to the gym")
    picker.get_by_role("link", name="Health as a focus").click()

    # A habit is an effort unless said otherwise.
    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}/measures/new?*")
    page.get_by_role("button", name="Add effort").click()
    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}")
    expect(page.locator("#initiative-efforts")).to_contain_text("Go to the gym")

    page.goto(f"/app/workspace/apps/habits/habits/{gym.ref_id}")
    wait_for_hydration(page)
    row = page.locator(f"#in-initiative-{initiative.ref_id}")
    expect(row).to_contain_text("Health as a focus")
    expect(row).to_contain_text("Effort: Weekly")
    row.get_by_role("link").click()
    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}")


def test_webui_initiative_of_a_goal_in_the_life_plan(page: Page, goal: Goal) -> None:
    page.goto(f"/app/workspace/apps/life-plan/goals/{goal.ref_id}")
    wait_for_hydration(page)

    # It goes under the goal it was made from.
    page.locator("#goal-initiatives").get_by_role("link", name="New Initiative").click()
    page.wait_for_url(f"**{_INITIATIVES}/new?*")
    fill_after_hydration(page.locator('input[name="name"]'), "Health as a focus")
    page.locator("#initiative-create").get_by_role(
        "button", name="Create", exact=True
    ).click()
    page.wait_for_url(re.compile(rf"{_INITIATIVES}/\d+$"))

    page.goto(f"/app/workspace/apps/life-plan/goals/{goal.ref_id}")
    expect(page.locator("#goal-initiatives")).to_contain_text("Health as a focus")
    expect(page.locator("#trunk-panel")).to_contain_text("🧭 Health as a focus")

    page.goto("/app/workspace/apps/life-plan/history-of-work")
    history = page.locator("#branch-panel-content")
    expect(history).to_contain_text("🎯 Get in great shape")
    expect(history).to_contain_text("Health as a focus")


def test_webui_initiative_to_a_time_plan(
    page: Page, logged_in_client: AuthenticatedClient, create_initiative, gym: Habit
) -> None:
    initiative = create_initiative("Health as a focus")
    page.goto(
        f"{_INITIATIVES}/{initiative.ref_id}/measures/new?subject=Habit:std:{gym.ref_id}"
    )
    wait_for_hydration(page)
    page.get_by_role("button", name="Add effort").click()
    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}")
    time_plan = get_parsed_from_response(
        TimePlanCreateResult,
        time_plan_create_sync(
            client=logged_in_client,
            body=TimePlanCreateArgs(
                right_now=datetime.now(UTC).date().isoformat(),
                period=RecurringTaskPeriod.WEEKLY,
            ),
        ),
    ).new_time_plan

    page.goto(f"/app/workspace/apps/time-plans/{time_plan.ref_id}")
    wait_for_hydration(page)
    page.locator("#section-action-nav-multiple-compact-button").click()
    page.get_by_role("menuitem", name="From Initiatives").click()
    page.wait_for_url(
        re.compile(rf"/time-plans/{time_plan.ref_id}/add-from-initiatives")
    )
    health = page.get_by_role("region", name="Health as a focus")
    health.get_by_text("Go to the gym").click()
    page.get_by_role("button", name="Add 1").click()

    page.wait_for_url(re.compile(rf"/time-plans/{time_plan.ref_id}(\?.*)?$"))
    expect(page.locator("#time-plan-activities")).to_contain_text("Go to the gym")

    # What is in the plan is not offered again.
    page.goto(f"/app/workspace/apps/time-plans/{time_plan.ref_id}/add-from-initiatives")
    expect(page.get_by_role("region", name="Health as a focus")).to_contain_text(
        "In this plan already: Go to the gym."
    )


def test_webui_initiative_on_the_home_page(
    page: Page,
    create_initiative,
    gym: Habit,
    logged_in_client: AuthenticatedClient,
) -> None:
    initiative = create_initiative("Health as a focus")
    tab = get_parsed_from_response(
        HomeTabCreateResult,
        home_tab_create_sync(
            client=logged_in_client,
            body=HomeTabCreateArgs(
                target=HomeTabTarget.BIG_SCREEN, name="Initiatives Tab"
            ),
        ),
    ).new_home_tab

    def create_widget(the_type: WidgetType, col: int) -> HomeWidget:
        result = home_widget_create_sync(
            client=logged_in_client,
            body=HomeWidgetCreateArgs(
                home_tab_ref_id=tab.ref_id,
                the_type=the_type,
                row=0,
                col=col,
                dimension=WidgetDimension.DIM_3X1,
                properties=None,
            ),
        )
        return get_parsed_from_response(HomeWidgetCreateResult, result).new_widget

    create_widget(WidgetType.INITIATIVES_IN_PROGRESS, 0)
    one = create_widget(WidgetType.INITIATIVE, 1)

    # It is not started yet, and no initiative was picked.
    page.goto(f"/app/workspace?tabRefId={tab.ref_id}")
    expect(page.get_by_text("No Initiatives In Progress", exact=True)).to_be_visible()
    expect(page.get_by_text("No Initiative To Show", exact=True)).to_be_visible()

    # Start it, with an effort.
    page.goto(f"{_INITIATIVES}/{initiative.ref_id}")
    wait_for_hydration(page)
    page.get_by_role("button", name="Start it").click()
    expect(page.get_by_role("button", name="Start it")).to_have_count(0)
    page.get_by_role("link", name="Add effort").click()
    page.get_by_role("link", name="Go to the gym").click()
    page.get_by_role("button", name="Number of times").click()
    page.get_by_label("Value 1").fill("20")
    page.get_by_role("button", name="Add effort").click()
    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}")

    # Picking it in the widget's settings saves it at once.
    page.goto(f"/app/workspace/home/settings/tabs/{tab.ref_id}/widgets/{one.ref_id}")

    def pick(_row: Locator) -> None:
        page.get_by_label("Initiative to show").click()
        page.get_by_role("option", name=initiative.name).click()

    edit_inline_row_and_wait_for_save(page, "properties", pick)

    page.goto(f"/app/workspace?tabRefId={tab.ref_id}")
    expect(page.get_by_role("link", name="Health as a focus")).to_have_count(2)
    expect(page.get_by_role("img", name=re.compile("^Efforts: "))).to_be_visible()
    page.get_by_role("region", name="Efforts").get_by_role(
        "link", name="Go to the gym"
    ).click()
    page.wait_for_url(f"**{_INITIATIVES}/{initiative.ref_id}/measures/*")


def test_webui_initiative_archive(page: Page, create_initiative) -> None:
    initiative = create_initiative("Health as a focus")
    page.goto(f"{_INITIATIVES}/{initiative.ref_id}")
    wait_for_hydration(page)

    click_entity_archive(page, "leaf")
    page.locator("#leaf-entity-archive-confirm").click()
    page.wait_for_url(f"**{_INITIATIVES}")
    expect(page.locator(f"#initiative-{initiative.ref_id}")).to_have_count(0)
