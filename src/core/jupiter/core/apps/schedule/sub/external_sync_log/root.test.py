"""Tests for the log of the syncs of a schedule with external calendars."""

from jupiter.core.apps.schedule.sub.external_sync_log.root import (
    ScheduleExternalSyncLog,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId


def test_a_log_belongs_to_a_schedule() -> None:
    """One per schedule domain."""
    log = ScheduleExternalSyncLog.new_schedule_external_sync_log(
        make_domain_context(), schedule_domain_ref_id=EntityId("4")
    )

    assert log.schedule_domain.ref_id == EntityId("4")
    assert log.parent_ref_id == EntityId("4")
