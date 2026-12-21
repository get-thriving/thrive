"""Tests for storing the lifetime period of scores in a key column."""

from typing import cast

from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.gamification.impl.score_period_pk_storage import (
    db_encode_score_period_best_row,
    db_encode_score_stats_row,
    mapping_for_decode_score_period_best,
    mapping_for_decode_score_stats,
    optional_period_pk_match,
)
from jupiter.core.gamification.score_period_best import ScorePeriodBest
from jupiter.core.gamification.score_stats import (
    SCORE_PERIOD_NONE_DB_VALUE,
    ScoreStats,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import realm_codec_registry
from jupiter.framework.base.entity_id import EntityId
from sqlalchemy import Column, MetaData, String, Table
from sqlalchemy.dialects import sqlite
from sqlalchemy.engine import RowMapping

_TABLE = Table("t", MetaData(), Column("period", String))


def _sql(period: RecurringTaskPeriod | None) -> str:
    clause = optional_period_pk_match(_TABLE.c.period, period)
    return str(
        clause.compile(dialect=sqlite.dialect(), compile_kwargs={"literal_binds": True})
    )


def test_a_period_matches_its_value() -> None:
    """And nothing else."""
    assert _sql(RecurringTaskPeriod.WEEKLY) == "t.period = 'weekly'"


def test_the_lifetime_matches_null_or_its_stand_in() -> None:
    """Rows from before the stand-in kept a null."""
    assert (
        _sql(None) == f"t.period IS NULL OR t.period = '{SCORE_PERIOD_NONE_DB_VALUE}'"
    )


def _stats(period: RecurringTaskPeriod | None) -> ScoreStats:
    return ScoreStats.new_score_stats(make_domain_context(), EntityId("2"), period, "x")


def _best(period: RecurringTaskPeriod | None) -> ScorePeriodBest:
    return ScorePeriodBest.new_score_period_best(
        make_domain_context(), EntityId("2"), period, "x", RecurringTaskPeriod.DAILY
    )


def test_lifetime_stats_are_stored_with_the_stand_in() -> None:
    """Other periods with their value."""
    registry = realm_codec_registry()

    assert db_encode_score_stats_row(registry, _stats(None))["period"] == "lifetime"
    assert (
        db_encode_score_stats_row(registry, _stats(RecurringTaskPeriod.DAILY))["period"]
        == "daily"
    )


def test_lifetime_bests_are_stored_with_the_stand_in() -> None:
    """Other periods with their value."""
    registry = realm_codec_registry()

    row = db_encode_score_period_best_row(registry, _best(None))
    assert row["period"] == "lifetime"
    assert row["sub_period"] == "daily"
    assert (
        db_encode_score_period_best_row(registry, _best(RecurringTaskPeriod.YEARLY))[
            "period"
        ]
        == "yearly"
    )


def test_the_stand_in_and_null_are_read_as_lifetime() -> None:
    """For stats and for bests alike."""
    for decode in (
        mapping_for_decode_score_stats,
        mapping_for_decode_score_period_best,
    ):
        for stored in (None, "lifetime"):
            row = cast(RowMapping, {"period": stored, "timeline": "x"})
            assert decode(row) == {"period": None, "timeline": "x"}
        row = cast(RowMapping, {"period": "daily"})
        assert decode(row) == {"period": "daily"}
