"""Tests for the Algolia search repository, with a fake Algolia client."""

import hashlib
from types import SimpleNamespace
from typing import Any, cast

import pytest
from algoliasearch.search.client import SearchClient
from algoliasearch.search.models.hit import Hit
from jupiter.core.common.sub.locations.sub.location.gps import GpsCoordinates
from jupiter.core.common.sub.locations.sub.location.name import LocationName
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.search.impl.algolia.repository import (
    AlgoliaSearchRepository,
)
from jupiter.core.common.sub.search.limit import SearchLimit
from jupiter.core.common.sub.search.offset import SearchOffset
from jupiter.core.common.sub.search.query import SearchQuery
from jupiter.core.common.sub.search.testing.builders import a_list, a_note_on, archived
from jupiter.core.instance import Instance
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import realm_codec_registry
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp

_INDEX = "thrive-local-entities"
_WORKSPACE = EntityId("2")
_DOMAIN = EntityId("3")
_ANN = EntityId("201")


class _FakeAlgolia:
    """Keeps the objects saved, and answers a search with all of them."""

    def __init__(self) -> None:
        self.objects: dict[str, dict[str, Any]] = {}
        self.calls: list[tuple[str, Any]] = []
        self.nb_hits: int | None = None

    async def save_objects(
        self, index: str, objects: list[dict[str, Any]], wait_for_tasks: bool
    ) -> None:
        assert (index, wait_for_tasks) == (_INDEX, True)
        for obj in objects:
            self.objects[obj["objectID"]] = obj

    async def partial_update_objects(
        self, index: str, objects: list[dict[str, Any]], wait_for_tasks: bool
    ) -> None:
        assert (index, wait_for_tasks) == (_INDEX, True)
        for obj in objects:
            self.objects[obj["objectID"]].update(obj)

    async def delete_objects(
        self, index: str, object_ids: list[str], wait_for_tasks: bool
    ) -> None:
        assert (index, wait_for_tasks) == (_INDEX, True)
        for object_id in object_ids:
            del self.objects[object_id]

    async def delete_by(self, index: str, params: dict[str, Any]) -> SimpleNamespace:
        self.calls.append(("delete_by", params))
        return SimpleNamespace(task_id=17)

    async def wait_for_task(self, index: str, task_id: int) -> None:
        self.calls.append(("wait_for_task", task_id))

    async def search_single_index(
        self, index: str, params: dict[str, Any]
    ) -> SimpleNamespace:
        assert index == _INDEX
        self.calls.append(("search", params))
        hits = [
            Hit.from_dict(
                {
                    **obj,
                    "_snippetResult": {
                        "name": {
                            "value": f"<em>{obj['name']}</em>",
                            "matchLevel": "full",
                        },
                        "note": {"value": obj["note"], "matchLevel": "none"},
                    },
                }
            )
            for obj in self.objects.values()
        ]
        return SimpleNamespace(hits=hits, nb_hits=self.nb_hits)


def _repository(fake: _FakeAlgolia) -> AlgoliaSearchRepository:
    return AlgoliaSearchRepository(
        realm_codec_registry(), cast(SearchClient, fake), _INDEX, Instance("test")
    )


def _object_id(entity_tag: str, ref_id: int) -> str:
    raw = f"test\0{_DOMAIN.as_int()}\0{_WORKSPACE.as_int()}\0{entity_tag}\0{ref_id}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


async def _search(
    repository: AlgoliaSearchRepository,
    *,
    offset: int = 0,
    include_archived: bool = False,
    entity_tags: list[NamedEntityTag] | None = None,
    tag_ref_ids: list[EntityId] | None = None,
    contact_ref_ids: list[EntityId] | None = None,
    location_ref_ids: list[EntityId] | None = None,
    after: ADate | None = None,
    before: ADate | None = None,
) -> Any:
    return await repository.search(
        _ANN,
        _WORKSPACE,
        SearchQuery('the "Books": old'),
        SearchLimit(10),
        SearchOffset(offset),
        include_archived,
        entity_tags,
        tag_ref_ids,
        contact_ref_ids,
        location_ref_ids,
        after,
        before,
        after,
        before,
        after,
        before,
    )


def _filters(fake: _FakeAlgolia) -> str:
    name, params = fake.calls[-1]
    assert name == "search"
    return cast(str, params["filters"])


async def test_an_entity_is_saved_with_all_it_is_searched_and_filtered_by() -> None:
    """Under an id of its own for the instance, domain and workspace."""
    fake = _FakeAlgolia()
    books = a_list("Books", "5")
    location = Location.new_location(
        make_domain_context(),
        EntityId("1"),
        LocationName("Big Ben"),
        False,
        None,
        None,
        GpsCoordinates(latitude=51.5, longitude=-0.12),
    ).assign_ref_id(EntityId("8"))

    object_id = await _repository(fake).upsert(
        _WORKSPACE,
        _DOMAIN,
        books,
        a_note_on(books, "Herbert"),
        [EntityId("301")],
        [EntityId("401")],
        [location],
        [],
        [_ANN],
    )

    assert object_id == _object_id("SmartList", 5)
    saved = fake.objects[object_id]
    assert {
        key: saved[key]
        for key in (
            "instance",
            "workspace_ref_id",
            "search_domain_ref_id",
            "entity_tag",
            "ref_id",
            "name",
            "note",
            "location_name",
            "tag_ref_ids",
            "contact_ref_ids",
            "location_ref_ids",
            "visible_to",
            "archived",
        )
    } == {
        "instance": "test",
        "workspace_ref_id": 2,
        "search_domain_ref_id": 3,
        "entity_tag": "SmartList",
        "ref_id": 5,
        "name": "Books",
        "note": "Herbert",
        "location_name": "Big Ben",
        "tag_ref_ids": [301],
        "contact_ref_ids": [401],
        "location_ref_ids": [8],
        "visible_to": [201],
        "archived": False,
    }
    assert saved["created_time"] == books.created_time.the_ts.timestamp()
    assert "archived_time" not in saved


async def test_a_match_is_read_back_from_what_was_saved() -> None:
    """Its times from seconds, its snippets without Algolia's marks."""
    fake = _FakeAlgolia()
    fake.nb_hits = 12
    books = archived(a_list("Books", "5"), Timestamp.from_components(2026, 7, 1, 9, 0))
    await _repository(fake).upsert(
        _WORKSPACE, _DOMAIN, books, None, [], [], [], [], [_ANN]
    )

    page = await _search(_repository(fake), offset=4, include_archived=True)

    (match,) = page.matches
    assert page.total_match_count == 12
    assert (
        match.summary.entity_tag,
        match.summary.ref_id,
        match.summary.parent_ref_id,
        str(match.summary.name),
        match.summary.archived,
        match.summary.created_time,
        match.summary.last_modified_time,
        match.summary.archived_time,
    ) == (
        NamedEntityTag.SMART_LIST,
        EntityId("5"),
        EntityId("1"),
        "Books",
        True,
        books.created_time,
        books.last_modified_time,
        books.archived_time,
    )
    assert (match.search_rank, match.name_snippet, match.note_snippet) == (
        4.0,
        "Books",
        "",
    )


async def test_a_search_with_no_count_counts_nothing() -> None:
    """And no hits are no matches."""
    fake = _FakeAlgolia()

    page = await _search(_repository(fake))

    assert (page.matches, page.total_match_count) == ([], 0)


async def test_a_search_is_of_what_the_user_sees_in_the_workspace_and_instance() -> (
    None
):
    """Live entities only, unless asked, and paged."""
    fake = _FakeAlgolia()

    await _search(_repository(fake), offset=20)

    _, params = fake.calls[-1]
    assert params["query"] == "the  Books   old"
    assert (params["offset"], params["length"]) == (20, 10)
    assert params["filters"] == (
        'workspace_ref_id:2 AND visible_to:201 AND instance:"test" AND archived:false'
    )


async def test_a_search_is_filtered_by_kind_tags_contacts_and_locations() -> None:
    """Any of the kinds, all of each of the rest, none for an empty list."""
    fake = _FakeAlgolia()
    repository = _repository(fake)

    await _search(
        repository,
        include_archived=True,
        entity_tags=[NamedEntityTag.SMART_LIST, NamedEntityTag.CHORE],
        tag_ref_ids=[EntityId("301"), EntityId("302")],
        contact_ref_ids=[EntityId("401")],
        location_ref_ids=[],
    )
    many = _filters(fake)
    await _search(
        repository,
        include_archived=True,
        entity_tags=[NamedEntityTag.SMART_LIST],
        tag_ref_ids=[],
        contact_ref_ids=[EntityId("401"), EntityId("402")],
        location_ref_ids=[EntityId("8")],
    )
    other = _filters(fake)
    await _search(
        repository,
        include_archived=True,
        entity_tags=[],
        contact_ref_ids=[],
        location_ref_ids=[EntityId("8"), EntityId("9")],
    )
    rest = _filters(fake)

    base = 'workspace_ref_id:2 AND visible_to:201 AND instance:"test"'
    assert many == (
        f'{base} AND (entity_tag:"SmartList" OR entity_tag:"Chore")'
        " AND tag_ref_ids:301 AND tag_ref_ids:302 AND contact_ref_ids:401"
        " AND location_ref_ids:-1"
    )
    assert other == (
        f'{base} AND entity_tag:"SmartList" AND tag_ref_ids:-1'
        " AND contact_ref_ids:401 AND contact_ref_ids:402 AND location_ref_ids:8"
    )
    assert rest == (
        f"{base} AND entity_tag:__none__ AND contact_ref_ids:-1"
        " AND location_ref_ids:8 AND location_ref_ids:9"
    )


async def test_a_search_is_filtered_by_whole_days() -> None:
    """From the start of the first to the end of the last."""
    fake = _FakeAlgolia()

    await _search(
        _repository(fake),
        include_archived=True,
        after=ADate.from_str("2026-07-01"),
        before=ADate.from_str("2026-07-31"),
    )

    start = Timestamp.from_components(2026, 7, 1, 0, 0).the_ts.timestamp()
    filters = _filters(fake)
    for field in ("created_time", "last_modified_time", "archived_time"):
        assert f"{field}>={start}" in filters
        (upper,) = [
            float(part.split("<=")[1])
            for part in filters.split(" AND ")
            if part.startswith(f"{field}<=")
        ]
        assert upper >= Timestamp.from_components(2026, 7, 31, 0, 0).the_ts.timestamp()
        assert upper < Timestamp.from_components(2026, 8, 1, 0, 0).the_ts.timestamp()


async def test_who_sees_an_entity_is_changed_alone() -> None:
    """Without saving the entity again."""
    fake = _FakeAlgolia()
    repository = _repository(fake)
    books = a_list("Books", "5")
    object_id = await repository.upsert(
        _WORKSPACE, _DOMAIN, books, None, [], [], [], [], [_ANN]
    )

    await repository.update_visible_to(
        _WORKSPACE, _DOMAIN, "SmartList", books.ref_id, object_id, [EntityId("202")]
    )

    assert fake.objects[object_id]["visible_to"] == [202]
    assert fake.objects[object_id]["name"] == "Books"


async def test_an_entity_is_removed_by_itself_or_by_its_id() -> None:
    """The same object either way."""
    fake = _FakeAlgolia()
    repository = _repository(fake)
    books = a_list("Books", "5")
    movies = a_list("Movies", "6")
    await repository.upsert(_WORKSPACE, _DOMAIN, books, None, [], [], [], [], [])
    movies_id = await repository.upsert(
        _WORKSPACE, _DOMAIN, movies, None, [], [], [], [], []
    )

    await repository.remove(_WORKSPACE, _DOMAIN, books)
    await repository.remove_by_object_id(
        _WORKSPACE, _DOMAIN, "SmartList", movies.ref_id, movies_id
    )

    assert fake.objects == {}


async def test_the_index_of_a_workspace_is_dropped_for_the_instance() -> None:
    """And waited for."""
    fake = _FakeAlgolia()

    await _repository(fake).drop(_WORKSPACE)

    assert fake.calls == [
        ("delete_by", {"filters": 'workspace_ref_id:2 AND instance:"test"'}),
        ("wait_for_task", 17),
    ]


def test_a_filter_value_is_quoted() -> None:
    """With its quotes and backslashes escaped."""
    assert AlgoliaSearchRepository._quote_filter_value('a"b\\c') == '"a\\"b\\\\c"'


@pytest.mark.parametrize(
    "hit",
    [
        {},
        {"_snippetResult": "name"},
        {"_snippetResult": {"name": ["a", "b"]}},
        {"_snippetResult": {"name": {"value": 3}}},
    ],
)
def test_a_snippet_of_another_shape_is_blank(hit: dict[str, Any]) -> None:
    """Algolia gives a list for a list, and nothing for what it did not snip."""
    assert _repository(_FakeAlgolia())._snippet_text(hit, "name") == ""
