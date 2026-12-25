"""Tests for the messages of the day."""

from jupiter.core.apps.motd.root import MOTDs


def test_there_are_messages_and_none_repeats() -> None:
    """Each quote is there once, with who said it and where to read more."""
    quotes = [motd.quote for motd in MOTDs]

    assert len(quotes) > 30
    assert len(set(quotes)) == len(quotes)
    for motd in MOTDs:
        assert motd.quote.strip() == motd.quote
        assert motd.author != ""
        assert str(motd.wikiquote_link).startswith("https://en.wikiquote.org/wiki/")
