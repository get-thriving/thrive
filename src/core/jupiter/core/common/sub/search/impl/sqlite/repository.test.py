"""Tests for the SQLite search repository, which searches with FTS5."""

from jupiter.core.common.sub.search.impl.sqlite.repository import SqliteSearchRepository
from jupiter.core.common.sub.search.query import SearchQuery
from jupiter.core.common.sub.search.testing import repository_checks
from jupiter.core.testing.world import World


def test_fts5_match_query_covers_location_columns() -> None:
    query = SqliteSearchRepository._fts5_match_query("cafe")
    assert query == (
        'name:"cafe" OR note:"cafe" OR location_name:"cafe" OR '
        'location_address:"cafe" OR location_country:"cafe" OR location_gps:"cafe"'
    )


def test_a_query_is_cleaned_of_quotes_and_colons() -> None:
    """Which FTS5 reads as commands."""
    assert SqliteSearchRepository._clean_query(SearchQuery("a\"b'c:d")) == "a b c d"


async def test_an_entity_is_indexed_and_found(sqlite_world: World) -> None:
    """By a word of its name, with the word marked."""
    await repository_checks.an_entity_is_indexed_and_found(sqlite_world)


async def test_nothing_is_found_for_a_word_nowhere(sqlite_world: World) -> None:
    """Not even a part of a match."""
    await repository_checks.nothing_is_found_for_a_word_nowhere(sqlite_world)


async def test_an_entity_is_found_by_its_note(sqlite_world: World) -> None:
    """With the word marked in the note."""
    await repository_checks.an_entity_is_found_by_its_note(sqlite_world)


async def test_an_entity_is_found_by_its_location(sqlite_world: World) -> None:
    """Its name, as the entity has no word of it."""
    await repository_checks.an_entity_is_found_by_its_location(sqlite_world)


async def test_indexing_again_replaces_what_was_indexed(sqlite_world: World) -> None:
    """The name, the note, the links and who sees it."""
    await repository_checks.indexing_again_replaces_what_was_indexed(sqlite_world)


async def test_only_who_sees_an_entity_finds_it(sqlite_world: World) -> None:
    """Until they are changed, without indexing it again."""
    await repository_checks.only_who_sees_an_entity_finds_it(sqlite_world)


async def test_an_entity_seen_by_nobody_is_found_by_nobody(sqlite_world: World) -> None:
    """Not even by who it belongs to."""
    await repository_checks.an_entity_seen_by_nobody_is_found_by_nobody(sqlite_world)


async def test_a_note_without_the_word_has_no_snippet(sqlite_world: World) -> None:
    """When the entity is found by its name."""
    await repository_checks.a_note_without_the_word_has_no_snippet(sqlite_world)


async def test_archived_entities_are_found_only_when_asked(sqlite_world: World) -> None:
    """And after the live ones, when they match as well."""
    await repository_checks.archived_entities_are_found_only_when_asked(sqlite_world)


async def test_a_search_is_paged(sqlite_world: World) -> None:
    """The count is of every match, not of the page."""
    await repository_checks.a_search_is_paged(sqlite_world)


async def test_a_search_is_filtered_by_kind(sqlite_world: World) -> None:
    """Of entity."""
    await repository_checks.a_search_is_filtered_by_kind(sqlite_world)


async def test_a_search_is_filtered_by_every_tag_contact_and_location(
    sqlite_world: World,
) -> None:
    """An entity must have all of each that are asked for."""
    await repository_checks.a_search_is_filtered_by_every_tag_contact_and_location(
        sqlite_world
    )


async def test_a_search_is_filtered_by_when_things_happened(
    sqlite_world: World,
) -> None:
    """Made, changed and archived."""
    await repository_checks.a_search_is_filtered_by_when_things_happened(sqlite_world)


async def test_an_entity_is_removed_from_the_index(sqlite_world: World) -> None:
    """By itself, or by its kind and id when it is gone."""
    await repository_checks.an_entity_is_removed_from_the_index(sqlite_world)


async def test_the_index_of_a_workspace_is_dropped(sqlite_world: World) -> None:
    """With every link."""
    await repository_checks.the_index_of_a_workspace_is_dropped(sqlite_world)
