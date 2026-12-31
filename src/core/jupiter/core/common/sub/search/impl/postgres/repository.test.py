"""Tests for the Postgres search repository, which searches by trigrams."""

from jupiter.core.common.sub.search.impl.postgres.repository import (
    PostgresSearchRepository,
)
from jupiter.core.common.sub.search.query import SearchQuery
from jupiter.core.common.sub.search.testing import repository_checks
from jupiter.core.testing.world import World


def test_a_snippet_marks_the_query_where_it_is_found() -> None:
    """With some text before it, ignoring case."""
    snippet = PostgresSearchRepository._snippet_highlight(
        "A long time ago, the BOOKS were read", "books"
    )

    assert snippet == "me ago, the [found]BOOKS[/found] were read"


def test_a_snippet_marks_the_first_word_when_the_whole_query_is_not_found() -> None:
    """For as long as the query."""
    snippet = PostgresSearchRepository._snippet_highlight("Old books", "books old")

    assert snippet == "Old [found]books[/found]"


def test_a_snippet_says_when_nothing_is_found() -> None:
    """And is empty for no text."""
    assert PostgresSearchRepository._snippet_highlight("Movies", "books") == "[nomatch]"
    assert PostgresSearchRepository._snippet_highlight("", "books") == ""


def test_a_snippet_of_an_empty_query_is_the_start_of_the_text() -> None:
    """As much as fits."""
    assert PostgresSearchRepository._snippet_highlight("x" * 70, "  ") == "x" * 64


def test_a_query_is_cleaned_of_quotes_and_colons() -> None:
    """Which would confuse the search."""
    assert PostgresSearchRepository._clean_query(SearchQuery("a\"b'c:d")) == "a b c d"


async def test_an_entity_is_indexed_and_found(postgres_world: World) -> None:
    """By a word of its name, with the word marked."""
    await repository_checks.an_entity_is_indexed_and_found(postgres_world)


async def test_nothing_is_found_for_a_word_nowhere(postgres_world: World) -> None:
    """Not even a part of a match."""
    await repository_checks.nothing_is_found_for_a_word_nowhere(postgres_world)


async def test_an_entity_is_found_by_its_note(postgres_world: World) -> None:
    """With the word marked in the note."""
    await repository_checks.an_entity_is_found_by_its_note(postgres_world)


async def test_an_entity_is_found_by_its_location(postgres_world: World) -> None:
    """Its name, as the entity has no word of it."""
    await repository_checks.an_entity_is_found_by_its_location(postgres_world)


async def test_indexing_again_replaces_what_was_indexed(postgres_world: World) -> None:
    """The name, the note, the links and who sees it."""
    await repository_checks.indexing_again_replaces_what_was_indexed(postgres_world)


async def test_only_who_sees_an_entity_finds_it(postgres_world: World) -> None:
    """Until they are changed, without indexing it again."""
    await repository_checks.only_who_sees_an_entity_finds_it(postgres_world)


async def test_an_entity_seen_by_nobody_is_found_by_nobody(
    postgres_world: World,
) -> None:
    """Not even by who it belongs to."""
    await repository_checks.an_entity_seen_by_nobody_is_found_by_nobody(postgres_world)


async def test_a_note_without_the_word_has_no_snippet(postgres_world: World) -> None:
    """When the entity is found by its name."""
    await repository_checks.a_note_without_the_word_has_no_snippet(postgres_world)


async def test_archived_entities_are_found_only_when_asked(
    postgres_world: World,
) -> None:
    """And after the live ones, when they match as well."""
    await repository_checks.archived_entities_are_found_only_when_asked(postgres_world)


async def test_a_search_is_paged(postgres_world: World) -> None:
    """The count is of every match, not of the page."""
    await repository_checks.a_search_is_paged(postgres_world)


async def test_a_search_is_filtered_by_kind(postgres_world: World) -> None:
    """Of entity."""
    await repository_checks.a_search_is_filtered_by_kind(postgres_world)


async def test_a_search_is_filtered_by_every_tag_contact_and_location(
    postgres_world: World,
) -> None:
    """An entity must have all of each that are asked for."""
    await repository_checks.a_search_is_filtered_by_every_tag_contact_and_location(
        postgres_world
    )


async def test_a_search_is_filtered_by_when_things_happened(
    postgres_world: World,
) -> None:
    """Made, changed and archived."""
    await repository_checks.a_search_is_filtered_by_when_things_happened(postgres_world)


async def test_an_entity_is_removed_from_the_index(postgres_world: World) -> None:
    """By itself, or by its kind and id when it is gone."""
    await repository_checks.an_entity_is_removed_from_the_index(postgres_world)


async def test_the_index_of_a_workspace_is_dropped(postgres_world: World) -> None:
    """With every link."""
    await repository_checks.the_index_of_a_workspace_is_dropped(postgres_world)
