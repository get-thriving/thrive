"""Tests for the subjects the docs help links to."""

import pytest
from jupiter.core.docs_help import DocsHelpSubject
from jupiter.core.testing.codecs import stored_and_read_back


@pytest.mark.parametrize("subject", list(DocsHelpSubject))
def test_goes_to_the_database_and_back(subject: DocsHelpSubject) -> None:
    """Each subject is read back as itself."""
    assert stored_and_read_back(subject) is subject


def test_the_parts_of_a_concept_are_under_it() -> None:
    """The goals of the life plan are `life-plan/goals`, a person `prm/persons`."""
    assert DocsHelpSubject.GOALS.value == "life-plan/goals"
    assert DocsHelpSubject.PERSONS.value == "prm/persons"
    nested = [s for s in DocsHelpSubject if "/" in s.value]
    parents = {s.value.split("/")[0] for s in nested}
    assert parents == {"life-plan", "prm"}
    assert parents <= {s.value for s in DocsHelpSubject}
