"""Tests for records, the simpler kind of stored thing."""

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.entity import IsRefId, ParentLink
from jupiter.framework.record import (
    ContainsManyRecords,
    ContainsOneRecord,
    Record,
    RecordLink,
    record,
    update_record_action,
)
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample_context import sample_ctx

_CREATED = Timestamp.from_components(2026, 6, 15, 9, 0)
_LATER = Timestamp.from_components(2026, 6, 16, 9, 0)


def _review() -> Review:
    return Review.new_review(sample_ctx(_CREATED), EntityId("3"), "ana", 4)


def test_a_new_record_is_stamped_with_the_contexts_time() -> None:
    """Records keep when they were made and changed, and nothing else."""
    review = _review()

    assert review.created_time == _CREATED
    assert review.last_modified_time == _CREATED
    assert review.book == ParentLink(EntityId("3"))
    assert not hasattr(review, "events")


def test_a_change_moves_the_modified_time() -> None:
    """A new version of a record is a copy with the change."""
    review = _review()

    restarred = review.restar(sample_ctx(_LATER), 5)

    assert restarred.stars == 5
    assert restarred.created_time == _CREATED
    assert restarred.last_modified_time == _LATER
    assert review.stars == 4


def test_no_change_is_the_same_record() -> None:
    """Asking for what is already there changes nothing."""
    review = _review()

    assert review.restar(sample_ctx(_LATER), 4) is review


def test_the_key_and_parent_are_declared_by_the_record() -> None:
    """A review is kept under its book, by its reader."""
    review = _review()
    assert review.raw_key == (review.book.ref_id, "ana")
    assert Review.parent_type_name() == "Book"


def test_a_record_with_no_key_says_so() -> None:
    """Each record must say what it is found by."""

    @record("Book")
    class _Keyless(Record):
        book: ParentLink

    keyless = _Keyless(created_time=_CREATED, last_modified_time=_CREATED, book=None)  # type: ignore[arg-type]

    with pytest.raises(NotImplementedError):
        _ = keyless.raw_key


def test_record_applies_only_to_records() -> None:
    """`@record` on something else is a mistake."""
    with pytest.raises(TypeError):

        @record("Book")  # type: ignore[type-var]
        class _NotARecord:  # type: ignore[type-var]
            pass


def test_a_record_needs_exactly_one_parent_link() -> None:
    """A record hangs off one parent."""
    with pytest.raises(Exception, match="needs to define a ParentLink"):

        @record("Book")
        class _NoParent(Record):
            pass

    with pytest.raises(Exception, match="more than one ParentLink"):

        @record("Book")
        class _TwoParents(Record):
            book: ParentLink
            other_book: ParentLink


def test_a_record_not_made_by_the_decorator_has_no_parent_type() -> None:
    """The parent type is only known from `@record`."""
    with pytest.raises(AttributeError):
        Record.parent_type_name()


def test_record_links_keep_their_filters() -> None:
    """Links to records name the parent by id."""
    many = ContainsManyRecords(Review, book_ref_id=IsRefId())
    one = ContainsOneRecord(Review, book_ref_id=IsRefId())

    assert many.the_type is Review
    assert many.filters == {"book_ref_id": IsRefId()}
    assert one.filters == {"book_ref_id": IsRefId()}


@pytest.mark.parametrize(
    "filters",
    [{"no_such_field": IsRefId()}, {"book_ref_id": "3"}, {"stars": IsRefId()}],
)
def test_a_record_link_with_a_bad_filter_fails_at_once(
    filters: dict[str, object],
) -> None:
    """A filter on a missing field, or of the wrong kind, is refused."""
    with pytest.raises(
        Exception, match="does not have a field|not correct|not supported"
    ):
        RecordLink(Review, **filters)  # type: ignore[arg-type]


def test_update_record_action_passes_the_call_through() -> None:
    """Records have no events, so the decorator only marks the method."""

    @update_record_action
    def restar(self: Review, ctx: object, stars: int) -> Review:
        return self.restar(ctx, stars)  # type: ignore[arg-type]

    assert restar(_review(), sample_ctx(_LATER), 5).stars == 5
