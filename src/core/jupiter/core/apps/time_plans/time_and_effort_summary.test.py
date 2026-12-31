"""Tests for the summary of the time and effort a time plan takes."""

from jupiter.core.apps.time_plans.sub.activity.doneness import TimePlanActivityDoneness
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.time_and_effort_summary import TimeAndEffortSummary


def test_an_empty_summary_has_a_zero_for_everything() -> None:
    """Each feasability, each doneness and each of both."""
    summary = TimeAndEffortSummary.empty()

    feasabilities = set(TimePlanActivityFeasability)
    donenesses = set(TimePlanActivityDoneness)
    assert summary.planned.total_activities == 0
    assert summary.planned.total_score == 0
    assert summary.planned.total_hours == 0.0
    assert summary.planned.activities_by_feasability == dict.fromkeys(feasabilities, 0)
    assert summary.planned.score_by_feasability == dict.fromkeys(feasabilities, 0)
    assert summary.planned.hours_by_feasability == dict.fromkeys(feasabilities, 0.0)
    assert summary.achieved.total_activities_by_doneness == dict.fromkeys(donenesses, 0)
    assert summary.achieved.total_score_by_doneness == dict.fromkeys(donenesses, 0)
    assert summary.achieved.activities_by_feasability_by_doneness == {
        d: dict.fromkeys(feasabilities, 0) for d in donenesses
    }
    assert summary.achieved.score_by_feasability_by_doneness == {
        d: dict.fromkeys(feasabilities, 0) for d in donenesses
    }
    assert summary.achieved.total_hours == 0.0
    assert summary.achieved.hours_by_feasability == dict.fromkeys(feasabilities, 0.0)


def test_each_empty_summary_is_its_own() -> None:
    """Two are equal, but changing the maps of one leaves the other alone."""
    first = TimeAndEffortSummary.empty()
    second = TimeAndEffortSummary.empty()

    first.planned.activities_by_feasability[TimePlanActivityFeasability.MUST_DO] = 3

    assert (
        second.planned.activities_by_feasability[TimePlanActivityFeasability.MUST_DO]
        == 0
    )
    assert TimeAndEffortSummary.empty() == second
