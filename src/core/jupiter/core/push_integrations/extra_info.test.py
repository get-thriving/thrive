"""Tests for the extra information on how to generate an inbox task."""

import pytest
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.timezone import UTC
from jupiter.core.push_integrations.extra_info import PushGenerationExtraInfo
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.base.adate import ADate
from jupiter.framework.realm.realm import RealmDecodingError


def _info(name: str | None = None, **changes: object) -> PushGenerationExtraInfo:
    fields: dict[str, object] = {
        "timezone": UTC,
        "name": InboxTaskName(name) if name is not None else None,
        "status": None,
        "eisen": Eisen.REGULAR,
        "difficulty": Difficulty.EASY,
        "actionable_date": None,
        "due_date": None,
    }
    fields.update(changes)
    return PushGenerationExtraInfo(**fields)  # type: ignore[arg-type]


def test_it_is_stored_as_the_options_of_a_message() -> None:
    """Only those that are set, in order."""
    info = _info(
        "Book flights",
        status=InboxTaskStatus.IN_PROGRESS,
        eisen=Eisen.URGENT,
        difficulty=Difficulty.HARD,
        actionable_date=ADate.from_str("2026-06-16"),
        due_date=ADate.from_str("2026-06-20"),
    )

    assert stored(info) == (
        '--name="Book flights" --status=in-progress --eisen=urgent '
        "--difficulty=hard --actionable-date=2026-06-16 --due-date=2026-06-20"
    )
    assert stored_and_read_back(info) == info


@pytest.mark.parametrize(
    "name",
    [
        'Say "hi" to Bob',
        "Bob's party",
        "Q3 — plan",
        "Back\\slash",
        "Cost is $5 and `code`",
    ],
)
def test_a_name_comes_back_as_it_was(name: str) -> None:
    """Whatever quotes, dashes or slashes are in it."""
    assert stored_and_read_back(_info(name)).name == InboxTaskName(name)


def test_what_is_not_given_has_its_default() -> None:
    """A regular, easy task, with nothing else."""
    assert read(PushGenerationExtraInfo, "") == _info()
    assert stored(_info()) == "--eisen=regular --difficulty=easy"
    assert stored_and_read_back(_info()) == _info()


def test_what_a_browser_did_to_a_message_is_undone() -> None:
    """Long dashes before options, curly apostrophes, the old accepted status."""
    info = read(
        PushGenerationExtraInfo,
        "—eisen=important --status=accepted --name=\u2019Call mum\u2019",
    )

    assert info.eisen == Eisen.IMPORTANT
    assert info.status == InboxTaskStatus.NOT_STARTED
    assert info.name == InboxTaskName("Call mum")


@pytest.mark.parametrize(
    "raw",
    ["--unknown=1", '--name="never closed', "--eisen=sometimes", "--due-date=soon", 3],
)
def test_a_message_that_does_not_parse_is_refused(raw: str | int) -> None:
    """As a decoding error."""
    with pytest.raises(RealmDecodingError):
        read(PushGenerationExtraInfo, raw)
