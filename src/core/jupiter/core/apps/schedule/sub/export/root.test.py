"""Tests for a schedule export, a public calendar of some streams."""

from jupiter.core.apps.schedule.sub.export.name import ScheduleExportName
from jupiter.core.apps.schedule.sub.export.root import ScheduleExport
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _export() -> ScheduleExport:
    return ScheduleExport.new_schedule_export(
        make_domain_context(),
        schedule_domain_ref_id=EntityId("1"),
        name=ScheduleExportName("Shared calendar"),
        schedule_stream_ref_ids=[EntityId("2"), EntityId("3")],
    )


def test_an_export_bundles_its_streams_under_an_id_of_its_own() -> None:
    """A fresh one, hard to guess, for its public link."""
    first = _export()
    second = _export()

    assert first.schedule_domain.ref_id == EntityId("1")
    assert first.schedule_stream_ref_ids == [EntityId("2"), EntityId("3")]
    assert len(first.external_id) == 36
    assert first.external_id != second.external_id


def test_an_update_changes_what_it_is_told_to() -> None:
    """The link stays the same."""
    export = _export()

    renamed = export.update(
        make_domain_context(),
        name=UpdateAction.change_to(ScheduleExportName("Family")),
        schedule_stream_ref_ids=UpdateAction.do_nothing(),
    )
    narrowed = export.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        schedule_stream_ref_ids=UpdateAction.change_to([EntityId("3")]),
    )

    assert str(renamed.name) == "Family"
    assert renamed.schedule_stream_ref_ids == export.schedule_stream_ref_ids
    assert narrowed.schedule_stream_ref_ids == [EntityId("3")]
    assert str(narrowed.name) == "Shared calendar"
    assert narrowed.external_id == export.external_id
