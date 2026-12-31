"""What the storage of search does, on each backend. See ADR 0027.

SQLite and Postgres store the same things but with their own SQL: SQLite
searches with FTS5 and Postgres with trigrams. Their tests share these checks,
each on a `World` of its own backend, so they search for whole words, which
both find.
"""

import dataclasses

import pytest
from jupiter.core.apps.chores.testing.builders import new_chore
from jupiter.core.common.sub.locations.testing.builders import create_location
from jupiter.core.common.sub.search.impl.postgres.indexing_storage_engine import (
    PostgresSearchIndexingStorageEngine,
)
from jupiter.core.common.sub.search.impl.postgres.storage_engine import (
    PostgresSearchStorageEngine,
)
from jupiter.core.common.sub.search.impl.sqlite.indexing_storage_engine import (
    SqliteSearchIndexingStorageEngine,
)
from jupiter.core.common.sub.search.impl.sqlite.storage_engine import (
    SqliteSearchStorageEngine,
)
from jupiter.core.common.sub.search.indexing_storage_engine import (
    SearchIndexingStorageEngine,
)
from jupiter.core.common.sub.search.mutation_log_status import SearchMutationLogStatus
from jupiter.core.common.sub.search.storage_engine import SearchStorageEngine
from jupiter.core.common.sub.search.testing.builders import (
    a_list,
    a_note_on,
    a_queued_mutation,
    an_indexing_record,
    archived,
    index,
    names_in,
    search_domain_ref_id,
    search_for,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)

_ANN = EntityId("201")
_BOB = EntityId("202")


def _at(day: int, month: int = 1) -> Timestamp:
    return Timestamp.from_components(2026, month, day, 9, 0)


async def the_search_engine_is(
    world: World, engine: type[SearchStorageEngine], repository: type
) -> None:
    """The world's ports hand out the search engine of its backend."""
    assert isinstance(world.ports.search_storage_engine, engine)
    async with world.ports.search_storage_engine.get_unit_of_work() as uow:
        assert isinstance(uow.search_repository, repository)


async def the_indexing_engine_is(
    world: World,
    engine: type[SearchIndexingStorageEngine],
    entity_indexing_record_repository: type,
    mutation_log_record_repository: type,
) -> None:
    """The world's ports hand out the indexing engine of its backend."""
    assert isinstance(world.ports.search_indexing_storage_engine, engine)
    async with world.ports.search_indexing_storage_engine.get_unit_of_work() as uow:
        assert isinstance(
            uow.search_entity_indexing_record_repository,
            entity_indexing_record_repository,
        )
        assert isinstance(
            uow.search_mutation_log_record_repository, mutation_log_record_repository
        )


async def the_search_engine_works_after_reading_the_schema(world: World) -> None:
    """Which it does when the program starts."""
    engine = world.ports.search_storage_engine
    assert isinstance(engine, SqliteSearchStorageEngine | PostgresSearchStorageEngine)
    await engine.initialize()
    await index(world, a_list("Books"))

    assert names_in(await search_for(world, "Books")) == ["Books"]


async def the_indexing_engine_works_after_reading_the_schema(world: World) -> None:
    """Which it does when the program starts."""
    indexing = world.ports.search_indexing_storage_engine
    assert isinstance(
        indexing,
        SqliteSearchIndexingStorageEngine | PostgresSearchIndexingStorageEngine,
    )
    await indexing.initialize()
    domain_ref_id = await search_domain_ref_id(world)
    record = an_indexing_record(domain_ref_id)
    async with world.ports.search_indexing_storage_engine.get_unit_of_work() as uow:
        await uow.search_entity_indexing_record_repository.upsert(record)

    async with world.ports.search_indexing_storage_engine.get_unit_of_work() as uow:
        loaded = await uow.search_entity_indexing_record_repository.load_optional(
            domain_ref_id, "SmartList", EntityId("5")
        )
    assert loaded == record


async def closing_the_search_engine_leaves_the_database_open(world: World) -> None:
    """The connection is the program's, which closes it."""
    await world.ports.search_storage_engine.close()
    await index(world, a_list("Books"))

    assert names_in(await search_for(world, "Books")) == ["Books"]


# The index.


async def an_entity_is_indexed_and_found(world: World) -> None:
    """By a word of its name, with the word marked."""
    object_id = await index(world, a_list("Books", "5", at=_at(2)))
    await index(world, a_list("Movies", "6"))

    page = await search_for(world, "Books")

    assert object_id == "SmartList:5"
    assert page.total_match_count == 1
    (match,) = page.matches
    assert (
        match.summary.entity_tag,
        match.summary.ref_id,
        match.summary.parent_ref_id,
        match.summary.archived,
        match.summary.created_time,
        match.summary.last_modified_time,
        match.summary.archived_time,
    ) == (
        NamedEntityTag.SMART_LIST,
        EntityId("5"),
        EntityId("1"),
        False,
        _at(2),
        _at(2),
        None,
    )
    assert "[found]" in match.name_snippet
    assert match.note_snippet == ""


async def nothing_is_found_for_a_word_nowhere(world: World) -> None:
    """Not even a part of a match."""
    await index(world, a_list("Books"))

    page = await search_for(world, "Tractor")
    only_punctuation = await search_for(world, "\":'")

    assert (page.matches, page.total_match_count) == ([], 0)
    assert (only_punctuation.matches, only_punctuation.total_match_count) == ([], 0)


async def an_entity_is_found_by_its_note(world: World) -> None:
    """With the word marked in the note."""
    books = a_list("Books")
    await index(world, books, note=a_note_on(books, "Herbert"))

    (match,) = (await search_for(world, "Herbert")).matches

    assert str(match.summary.name) == "Books"
    assert match.name_snippet == "Books"
    assert "[found]" in match.note_snippet


async def a_note_without_the_word_has_no_snippet(world: World) -> None:
    """When the entity is found by its name."""
    books = a_list("Books")
    await index(world, books, note=a_note_on(books, "Herbert"))

    (match,) = (await search_for(world, "Books")).matches

    assert "[found]" in match.name_snippet
    assert "[found]" not in match.note_snippet


async def an_entity_is_found_by_its_location(world: World) -> None:
    """Its name, as the entity has no word of it."""
    location = await create_location(world, "Big Ben")
    await index(world, a_list("Books"), locations=[location])

    assert names_in(await search_for(world, "Big Ben")) == ["Books"]


async def indexing_again_replaces_what_was_indexed(world: World) -> None:
    """The name, the note, the links and who sees it."""
    books = a_list("Books")
    await index(world, books, tag_ref_ids=[EntityId("301")], visible_to=[_ANN])
    renamed = dataclasses.replace(books, name=a_list("Movies").name)

    await index(world, renamed, tag_ref_ids=[EntityId("302")], visible_to=[_BOB])

    assert names_in(await search_for(world, "Books", user_ref_id=_BOB)) == []
    assert names_in(await search_for(world, "Movies", user_ref_id=_ANN)) == []
    assert names_in(
        await search_for(
            world, "Movies", user_ref_id=_BOB, tag_ref_ids=[EntityId("302")]
        )
    ) == ["Movies"]
    assert (
        names_in(
            await search_for(
                world, "Movies", user_ref_id=_BOB, tag_ref_ids=[EntityId("301")]
            )
        )
        == []
    )


async def only_who_sees_an_entity_finds_it(world: World) -> None:
    """Until they are changed, without indexing it again."""
    books = a_list("Books")
    object_id = await index(world, books, visible_to=[_ANN])
    domain_ref_id = await search_domain_ref_id(world)

    assert names_in(await search_for(world, "Books", user_ref_id=_ANN)) == ["Books"]
    assert names_in(await search_for(world, "Books", user_ref_id=_BOB)) == []

    async with world.ports.search_storage_engine.get_unit_of_work() as uow:
        await uow.search_repository.update_visible_to(
            world.workspace_ref_id,
            domain_ref_id,
            "SmartList",
            books.ref_id,
            object_id,
            [_BOB, _BOB],
        )

    assert names_in(await search_for(world, "Books", user_ref_id=_ANN)) == []
    assert names_in(await search_for(world, "Books", user_ref_id=_BOB)) == ["Books"]

    async with world.ports.search_storage_engine.get_unit_of_work() as uow:
        await uow.search_repository.update_visible_to(
            world.workspace_ref_id,
            domain_ref_id,
            "SmartList",
            books.ref_id,
            object_id,
            [],
        )

    assert names_in(await search_for(world, "Books", user_ref_id=_BOB)) == []


async def an_entity_seen_by_nobody_is_found_by_nobody(world: World) -> None:
    """Not even by who it belongs to."""
    await index(world, a_list("Books"), visible_to=[])

    assert names_in(await search_for(world, "Books")) == []


async def archived_entities_are_found_only_when_asked(world: World) -> None:
    """And after the live ones, when they match as well."""
    await index(world, archived(a_list("Books one", "5"), _at(3)))
    await index(world, a_list("Books two", "6"))

    live = await search_for(world, "Books")
    every = await search_for(world, "Books", include_archived=True)

    assert names_in(live) == ["Books two"]
    assert sorted(names_in(every)) == ["Books one", "Books two"]
    (archived_match,) = [m for m in every.matches if m.summary.archived]
    assert archived_match.summary.archived_time == _at(3)


async def a_search_is_paged(world: World) -> None:
    """The count is of every match, not of the page."""
    for ref_id, name in (("5", "Books one"), ("6", "Books two"), ("7", "Books six")):
        await index(world, a_list(name, ref_id))

    first = await search_for(world, "Books", limit=2)
    rest = await search_for(world, "Books", limit=2, offset=2)

    assert (len(first.matches), first.total_match_count) == (2, 3)
    assert (len(rest.matches), rest.total_match_count) == (1, 3)
    assert sorted(names_in(first) + names_in(rest)) == [
        "Books one",
        "Books six",
        "Books two",
    ]


async def a_search_is_filtered_by_kind(world: World) -> None:
    """Of entity."""
    await index(world, a_list("Books"))
    chore = new_chore(name=a_list("Books").name).assign_ref_id(EntityId("6"))
    await index(world, chore)

    lists = await search_for(world, "Books", entity_tags=[NamedEntityTag.SMART_LIST])
    chores = await search_for(world, "Books", entity_tags=[NamedEntityTag.CHORE])

    assert [m.summary.entity_tag for m in lists.matches] == [NamedEntityTag.SMART_LIST]
    assert [m.summary.entity_tag for m in chores.matches] == [NamedEntityTag.CHORE]


async def a_search_is_filtered_by_every_tag_contact_and_location(
    world: World,
) -> None:
    """An entity must have all of each that are asked for."""
    big_ben = await create_location(world, "Big Ben")
    await index(
        world,
        a_list("Books one", "5"),
        tag_ref_ids=[EntityId("301"), EntityId("302")],
        contact_ref_ids=[EntityId("401"), EntityId("402")],
        locations=[big_ben],
    )
    await index(
        world,
        a_list("Books two", "6"),
        tag_ref_ids=[EntityId("301")],
        contact_ref_ids=[EntityId("401")],
    )

    async def found(
        tag_ref_ids: list[EntityId] | None = None,
        contact_ref_ids: list[EntityId] | None = None,
        location_ref_ids: list[EntityId] | None = None,
    ) -> list[str]:
        page = await search_for(
            world,
            "Books",
            tag_ref_ids=tag_ref_ids,
            contact_ref_ids=contact_ref_ids,
            location_ref_ids=location_ref_ids,
        )
        return sorted(names_in(page))

    assert await found(tag_ref_ids=[EntityId("301")]) == ["Books one", "Books two"]
    assert await found(tag_ref_ids=[EntityId("301"), EntityId("302")]) == ["Books one"]
    assert await found(contact_ref_ids=[EntityId("401")]) == [
        "Books one",
        "Books two",
    ]
    assert await found(contact_ref_ids=[EntityId("402")]) == ["Books one"]
    assert await found(location_ref_ids=[big_ben.ref_id]) == ["Books one"]
    assert await found(tag_ref_ids=[EntityId("303")]) == []


async def a_search_is_filtered_by_when_things_happened(world: World) -> None:
    """Made, changed and archived."""
    await index(world, archived(a_list("Books one", "5", at=_at(1)), _at(20)))
    await index(world, archived(a_list("Books two", "6", at=_at(1, 3)), _at(1, 4)))

    async def found(
        created_after: ADate | None = None,
        created_before: ADate | None = None,
        modified_after: ADate | None = None,
        modified_before: ADate | None = None,
        archived_after: ADate | None = None,
        archived_before: ADate | None = None,
    ) -> list[str]:
        page = await search_for(
            world,
            "Books",
            include_archived=True,
            created_after=created_after,
            created_before=created_before,
            modified_after=modified_after,
            modified_before=modified_before,
            archived_after=archived_after,
            archived_before=archived_before,
        )
        return sorted(names_in(page))

    feb = ADate.from_str("2026-02-01")
    assert await found(created_after=feb) == ["Books two"]
    assert await found(created_before=feb) == ["Books one"]
    assert await found(modified_after=feb) == ["Books two"]
    assert await found(modified_before=feb) == ["Books one"]
    assert await found(archived_after=feb) == ["Books two"]
    assert await found(archived_before=feb) == ["Books one"]


async def an_entity_is_removed_from_the_index(world: World) -> None:
    """By itself, or by its kind and id when it is gone."""
    books = a_list("Books", "5")
    movies = a_list("Movies", "6")
    await index(world, books, tag_ref_ids=[EntityId("301")])
    object_id = await index(world, movies)
    domain_ref_id = await search_domain_ref_id(world)

    async with world.ports.search_storage_engine.get_unit_of_work() as uow:
        await uow.search_repository.remove(world.workspace_ref_id, domain_ref_id, books)
        await uow.search_repository.remove_by_object_id(
            world.workspace_ref_id, domain_ref_id, "SmartList", movies.ref_id, object_id
        )

    assert names_in(await search_for(world, "Books")) == []
    assert names_in(await search_for(world, "Movies")) == []
    # Indexing it anew does not bring back its old links.
    await index(world, books)
    assert names_in(await search_for(world, "Books")) == ["Books"]
    assert (
        names_in(await search_for(world, "Books", tag_ref_ids=[EntityId("301")])) == []
    )


async def the_index_of_a_workspace_is_dropped(world: World) -> None:
    """With every link."""
    big_ben = await create_location(world, "Big Ben")
    await index(
        world,
        a_list("Books"),
        tag_ref_ids=[EntityId("301")],
        contact_ref_ids=[EntityId("401")],
        locations=[big_ben],
    )

    async with world.ports.search_storage_engine.get_unit_of_work() as uow:
        await uow.search_repository.drop(world.workspace_ref_id)

    assert names_in(await search_for(world, "Books")) == []
    await index(world, a_list("Books"))
    assert (
        names_in(await search_for(world, "Books", tag_ref_ids=[EntityId("301")])) == []
    )


# The records of where entities are in the index.


async def an_indexing_record_is_created_loaded_saved_and_removed(
    world: World,
) -> None:
    """Once for each entity."""
    domain_ref_id = await search_domain_ref_id(world)
    record = an_indexing_record(domain_ref_id)
    key = (domain_ref_id, "SmartList", EntityId("5"))
    engine = world.ports.search_indexing_storage_engine

    async with engine.get_unit_of_work() as uow:
        repo = uow.search_entity_indexing_record_repository
        await repo.create(record)
        assert await repo.load_by_key_optional(key) == record
    # On its own, as Postgres gives up on the rest of a transaction after it.
    async with engine.get_unit_of_work() as uow:
        with pytest.raises(RecordAlreadyExistsError):
            await uow.search_entity_indexing_record_repository.create(record)

    moved = dataclasses.replace(
        record,
        object_id="SmartList:5b",
        index_method_version=7,
        last_modified_time=_at(9),
    )
    async with engine.get_unit_of_work() as uow:
        repo = uow.search_entity_indexing_record_repository
        await repo.save(moved)
        assert await repo.find_all(domain_ref_id) == [moved]
        assert await repo.find_all([domain_ref_id]) == [moved]
        await repo.remove(key)
        assert await repo.find_all(domain_ref_id) == []
        with pytest.raises(RecordNotFoundError):
            await repo.remove(key)
        with pytest.raises(RecordNotFoundError):
            await repo.save(moved)


async def indexing_records_are_found_by_kind_and_upserted(world: World) -> None:
    """An upsert keeps when the record was made."""
    domain_ref_id = await search_domain_ref_id(world)
    first = an_indexing_record(domain_ref_id, "5")
    other = an_indexing_record(domain_ref_id, "6")
    chore = an_indexing_record(domain_ref_id, "5", "Chore", object_id="Chore:5")
    engine = world.ports.search_indexing_storage_engine

    async with engine.get_unit_of_work() as uow:
        repo = uow.search_entity_indexing_record_repository
        for record in (first, other, chore):
            await repo.upsert(record)
        await repo.upsert(
            dataclasses.replace(
                first,
                created_time=_at(9),
                last_modified_time=_at(9),
                object_id="SmartList:5b",
                index_method_version=7,
            )
        )

    async with engine.get_unit_of_work() as uow:
        repo = uow.search_entity_indexing_record_repository
        lists = await repo.find_all_for_search_domain_entity_type(
            domain_ref_id, "SmartList"
        )
        loaded = await repo.load_optional(domain_ref_id, "SmartList", EntityId("5"))
        missing = await repo.load_optional(domain_ref_id, "SmartList", EntityId("7"))

    assert sorted(record.entity_ref_id.as_int() for record in lists) == [5, 6]
    assert loaded == dataclasses.replace(
        first,
        last_modified_time=_at(9),
        object_id="SmartList:5b",
        index_method_version=7,
    )
    assert missing is None


async def the_indexing_records_of_a_domain_are_removed(world: World) -> None:
    """All of them."""
    domain_ref_id = await search_domain_ref_id(world)
    engine = world.ports.search_indexing_storage_engine
    async with engine.get_unit_of_work() as uow:
        repo = uow.search_entity_indexing_record_repository
        await repo.upsert(an_indexing_record(domain_ref_id, "5"))
        await repo.upsert(an_indexing_record(domain_ref_id, "6"))

    async with engine.get_unit_of_work() as uow:
        repo = uow.search_entity_indexing_record_repository
        await repo.remove_all_for_search_domain(domain_ref_id)
        assert await repo.find_all(domain_ref_id) == []


# The queue of mutations to index.


async def _an_empty_queue(world: World) -> EntityId:
    """The world's own mutations are queued too: they are out of the way."""
    domain_ref_id = await search_domain_ref_id(world)
    engine = world.ports.search_indexing_storage_engine
    async with engine.get_unit_of_work() as uow:
        await uow.search_mutation_log_record_repository.remove_all_for_search_domain(
            domain_ref_id
        )
    return domain_ref_id


async def a_queued_mutation_is_created_loaded_saved_and_removed(
    world: World,
) -> None:
    """Once for each mutation."""
    domain_ref_id = await _an_empty_queue(world)
    record = a_queued_mutation(domain_ref_id)
    engine = world.ports.search_indexing_storage_engine

    async with engine.get_unit_of_work() as uow:
        repo = uow.search_mutation_log_record_repository
        await repo.create(record)
        assert await repo.load_by_key_optional(record.mutation_id) == record
    # On its own, as Postgres gives up on the rest of a transaction after it.
    async with engine.get_unit_of_work() as uow:
        with pytest.raises(RecordAlreadyExistsError):
            await uow.search_mutation_log_record_repository.create(record)

    done = dataclasses.replace(
        record, status=SearchMutationLogStatus.INDEXED, last_modified_time=_at(9)
    )
    async with engine.get_unit_of_work() as uow:
        repo = uow.search_mutation_log_record_repository
        await repo.save(done)
        assert await repo.find_all(domain_ref_id) == [done]
        assert await repo.find_all([domain_ref_id]) == [done]
        await repo.remove(record.mutation_id)
        assert await repo.load_by_key_optional(record.mutation_id) is None
        with pytest.raises(RecordNotFoundError):
            await repo.remove(record.mutation_id)
        with pytest.raises(RecordNotFoundError):
            await repo.save(done)


async def a_mutation_is_queued_once(world: World) -> None:
    """Queueing it again changes nothing."""
    domain_ref_id = await _an_empty_queue(world)
    record = a_queued_mutation(domain_ref_id)
    engine = world.ports.search_indexing_storage_engine

    async with engine.get_unit_of_work() as uow:
        repo = uow.search_mutation_log_record_repository
        await repo.append_unindexed(record)
        await repo.append_unindexed(dataclasses.replace(record, created_time=_at(9)))

    async with engine.get_unit_of_work() as uow:
        assert await uow.search_mutation_log_record_repository.find_all(
            domain_ref_id
        ) == [record]


async def the_oldest_queued_mutations_are_claimed(world: World) -> None:
    """As many as asked, each once, while being processed."""
    domain_ref_id = await _an_empty_queue(world)
    newest = a_queued_mutation(domain_ref_id, at=_at(3))
    oldest = a_queued_mutation(domain_ref_id, at=_at(1))
    middle = a_queued_mutation(domain_ref_id, at=_at(2))
    engine = world.ports.search_indexing_storage_engine
    async with engine.get_unit_of_work() as uow:
        for record in (newest, oldest, middle):
            await uow.search_mutation_log_record_repository.append_unindexed(record)

    async with engine.get_unit_of_work() as uow:
        repo = uow.search_mutation_log_record_repository
        first = await repo.find_all_unindexed_ordered_by_created_time(2, _at(9))
        second = await repo.find_all_unindexed_ordered_by_created_time(2, _at(10))
        third = await repo.find_all_unindexed_ordered_by_created_time(2, _at(11))

    assert {record.mutation_id for record in first} == {
        oldest.mutation_id,
        middle.mutation_id,
    }
    assert {
        (record.status, record.last_modified_time) for record in first + second
    } == {
        (SearchMutationLogStatus.PROCESSING, _at(9)),
        (SearchMutationLogStatus.PROCESSING, _at(10)),
    }
    assert [record.mutation_id for record in second] == [newest.mutation_id]
    assert third == []


async def a_queued_mutation_changes_status_and_is_put_back(world: World) -> None:
    """Those left processing go back to wait, the others stay."""
    domain_ref_id = await _an_empty_queue(world)
    stuck = a_queued_mutation(domain_ref_id, at=_at(1))
    done = a_queued_mutation(domain_ref_id, at=_at(2))
    engine = world.ports.search_indexing_storage_engine
    async with engine.get_unit_of_work() as uow:
        repo = uow.search_mutation_log_record_repository
        for record in (stuck, done):
            await repo.append_unindexed(record)
        await repo.find_all_unindexed_ordered_by_created_time(2, _at(9))
        await repo.update_status(
            done.mutation_id,
            SearchMutationLogStatus.INDEXED,
            last_modified_time=_at(10),
        )

    async with engine.get_unit_of_work() as uow:
        repo = uow.search_mutation_log_record_repository
        reset = await repo.reset_all_processing_to_unindexed(_at(11))
        stuck_now = await repo.load_by_key_optional(stuck.mutation_id)
        done_now = await repo.load_by_key_optional(done.mutation_id)

    assert reset == 1
    assert stuck_now is not None
    assert done_now is not None
    assert (stuck_now.status, stuck_now.last_modified_time) == (
        SearchMutationLogStatus.UNINDEXED,
        _at(11),
    )
    assert (done_now.status, done_now.last_modified_time) == (
        SearchMutationLogStatus.INDEXED,
        _at(10),
    )
