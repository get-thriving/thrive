"""Tests for a chapter of a life plan."""

import pytest
from jupiter.core.apps.life_plan.partial_date import PartialDate
from jupiter.core.apps.life_plan.sub.chapters.name import ChapterName
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_BIRTHDAY = ADate.from_str("1990-06-15")
_GRADUATION = EntityId("9")
_MILESTONES = {_GRADUATION: ADate.from_str("2012-06-30")}


def _university() -> Chapter:
    return Chapter.new_chapter(
        make_domain_context(),
        life_plan_ref_id=EntityId("1"),
        birthday=_BIRTHDAY,
        milestone_dates_by_ref_id=_MILESTONES,
        name=ChapterName("University"),
        aspect_ref_id=EntityId("2"),
        start_date=PartialDate.from_absolute_y(2008),
        end_date=PartialDate.from_milestone(_GRADUATION),
    )


def test_a_new_chapter_is_what_it_was_made_of() -> None:
    """In its life plan, for its aspect, between its dates."""
    chapter = _university()

    assert chapter.life_plan.ref_id == EntityId("1")
    assert chapter.name == ChapterName("University")
    assert chapter.aspect_ref_id == EntityId("2")
    assert chapter.start_date == PartialDate.from_absolute_y(2008)
    assert chapter.end_date == PartialDate.from_milestone(_GRADUATION)


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (PartialDate.from_absolute_y(2013), PartialDate.from_milestone(_GRADUATION)),
        (PartialDate.from_present(), PartialDate.from_absolute_y(2020)),
        (PartialDate.from_start(), PartialDate.from_start()),
        (PartialDate.from_milestone(EntityId("99")), PartialDate.from_end()),
    ],
)
def test_a_chapter_must_start_before_it_ends(
    start: PartialDate, end: PartialDate
) -> None:
    """And on dates that can be worked out."""
    with pytest.raises(InputValidationError):
        Chapter.new_chapter(
            make_domain_context(),
            life_plan_ref_id=EntityId("1"),
            birthday=_BIRTHDAY,
            milestone_dates_by_ref_id=_MILESTONES,
            name=ChapterName("Backwards"),
            aspect_ref_id=EntityId("2"),
            start_date=start,
            end_date=end,
        )


def test_an_update_changes_only_what_it_names() -> None:
    """And is checked like a new one."""
    chapter = _university()

    renamed = chapter.update(
        make_domain_context(),
        birthday=_BIRTHDAY,
        milestone_dates_by_ref_id=_MILESTONES,
        aspect_ref_id=UpdateAction.change_to(EntityId("3")),
        name=UpdateAction.change_to(ChapterName("College")),
        start_date=UpdateAction.do_nothing(),
        end_date=UpdateAction.do_nothing(),
    )

    assert renamed.name == ChapterName("College")
    assert renamed.aspect_ref_id == EntityId("3")
    assert renamed.start_date == chapter.start_date
    assert renamed.end_date == chapter.end_date
    with pytest.raises(InputValidationError):
        chapter.update(
            make_domain_context(),
            birthday=_BIRTHDAY,
            milestone_dates_by_ref_id=_MILESTONES,
            aspect_ref_id=UpdateAction.do_nothing(),
            name=UpdateAction.do_nothing(),
            start_date=UpdateAction.change_to(PartialDate.from_absolute_y(2030)),
            end_date=UpdateAction.do_nothing(),
        )
