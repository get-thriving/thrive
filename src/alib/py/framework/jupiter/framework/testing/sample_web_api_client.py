"""An imitation of a generated web API client, for the API gateway's tests.

The API gateway forwards each call to a client that openapi-python-client
generates: attrs classes with `to_dict` and `from_dict`, an `Unset` marker for
what was not given, a `Response` that holds the status and the parsed body, and
one function per operation. This is a small one of those, about the sample
domain's books, whose calls go to a backend the test sets.
"""

from collections.abc import Awaitable, Callable, Mapping
from enum import Enum
from http import HTTPStatus
from typing import Any, Generic, Literal, TypeVar, cast

from attrs import define, field

T = TypeVar("T")


class Unset:
    """What was not given."""

    def __bool__(self) -> Literal[False]:
        """Never true."""
        return False


UNSET: Unset = Unset()


class Genre(str, Enum):
    """The genre of a book."""

    FICTION = "fiction"
    HISTORY = "history"


@define
class Response(Generic[T]):
    """A response from an operation."""

    status_code: HTTPStatus
    parsed: T | None
    content: bytes = b""


@define
class ErrorResponse:
    """What the API says when it fails."""

    reason: str
    detail: str

    def to_dict(self) -> dict[str, object]:
        """As JSON."""
        return {"reason": self.reason, "detail": self.detail}

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, object]) -> "ErrorResponse":
        """From JSON."""
        return cls(reason=str(src_dict["reason"]), detail=str(src_dict["detail"]))


@define
class Dimensions:
    """The size of a book."""

    width_mm: int
    height_mm: int

    def to_dict(self) -> dict[str, object]:
        """As JSON."""
        return {"width_mm": self.width_mm, "height_mm": self.height_mm}


@define
class ShelfCounts:
    """How many books each shelf has: only additional properties."""

    additional_properties: dict[str, int] = field(factory=dict)

    def to_dict(self) -> dict[str, object]:
        """As JSON."""
        return dict(self.additional_properties)


@define
class Opaque:
    """Something with no properties at all."""


@define
class BookCard:
    """A book, as a list shows it."""

    ref_id: str
    name: str
    genre: Genre
    dimensions: Dimensions
    sequel: "BookCard | None | Unset" = UNSET
    see_also: "list[BookCard] | Unset" = UNSET

    def to_dict(self) -> dict[str, object]:
        """As JSON."""
        result: dict[str, object] = {
            "ref_id": self.ref_id,
            "name": self.name,
            "genre": self.genre.value,
            "dimensions": self.dimensions.to_dict(),
        }
        return result


@define
class FindBooksArgs:
    """The arguments of finding books."""

    ref_id: str
    genre: Genre
    limit: int | Unset = UNSET
    title: str | None | Unset = UNSET
    archived: bool | Unset = UNSET
    min_rating: float | Unset = UNSET
    keywords: list[str] | Unset = UNSET
    any_genre: list[Genre] | Unset = UNSET
    pages_or_name: int | str | Unset = UNSET
    nothing: None | Unset = UNSET
    whatever: Opaque | Unset = UNSET
    additional_properties: dict[str, object] = field(factory=dict)

    def to_dict(self) -> dict[str, object]:
        """As JSON."""
        return {"ref_id": self.ref_id, "genre": self.genre.value}

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, object]) -> "FindBooksArgs":
        """From JSON, as a generated client reads it: no conversions but enums."""
        d = dict(src_dict)
        return cls(
            ref_id=cast(str, d.pop("ref_id")),
            genre=Genre(d.pop("genre")),
            limit=cast(int | Unset, d.pop("limit", UNSET)),
            title=cast(str | None | Unset, d.pop("title", UNSET)),
            keywords=cast(list[str] | Unset, d.pop("keywords", UNSET)),
        )


@define
class FindBooksResult:
    """The books found."""

    books: list[BookCard]
    counts: ShelfCounts
    by_genre: dict[str, list[BookCard]] | Unset = UNSET
    extra: dict[str, int] | Unset = UNSET

    def to_dict(self) -> dict[str, object]:
        """As JSON."""
        return {
            "books": [b.to_dict() for b in self.books],
            "counts": self.counts.to_dict(),
        }


@define
class RemoveBookArgs:
    """The arguments of removing a book: only which one."""

    ref_id: str

    def to_dict(self) -> dict[str, object]:
        """As JSON."""
        return {"ref_id": self.ref_id}

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, object]) -> "RemoveBookArgs":
        """From JSON."""
        return cls(ref_id=cast(str, src_dict["ref_id"]))


@define
class BookNameUpdate:
    """Whether to change a book's name, and to what."""

    should_change: bool
    value: str | Unset = UNSET

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, object]) -> "BookNameUpdate":
        """From JSON."""
        return cls(
            should_change=bool(src_dict["should_change"]),
            value=cast(str | Unset, src_dict.get("value", UNSET)),
        )


@define
class BookIsbnUpdate:
    """Whether to change a book's ISBN, and to what, or to none."""

    should_change: bool
    value: str | None | Unset = UNSET

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, object]) -> "BookIsbnUpdate":
        """From JSON."""
        return cls(
            should_change=bool(src_dict["should_change"]),
            value=cast(str | None | Unset, src_dict.get("value", UNSET)),
        )


@define
class RenameBookArgs:
    """The arguments of renaming a book."""

    ref_id: str
    name: BookNameUpdate
    isbn: BookIsbnUpdate
    genre: Genre | Unset = UNSET
    note: str | None = None
    additional_properties: dict[str, object] = field(factory=dict)

    def to_dict(self) -> dict[str, object]:
        """As JSON."""
        return {"ref_id": self.ref_id}

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, object]) -> "RenameBookArgs":
        """From JSON."""
        d = dict(src_dict)
        genre = d.pop("genre", None)
        return cls(
            ref_id=cast(str, d.pop("ref_id")),
            name=BookNameUpdate.from_dict(cast(Mapping[str, object], d.pop("name"))),
            isbn=BookIsbnUpdate.from_dict(cast(Mapping[str, object], d.pop("isbn"))),
            genre=UNSET if genre is None else Genre(genre),
            note=cast(str | None, d.pop("note", None)),
        )


Backend = Callable[[str, object], Awaitable[Response[object]]]


@define
class SampleClient:
    """An authenticated client, whose calls go to a backend."""

    token: str
    backend: Backend


async def find_books(
    *, client: SampleClient, body: FindBooksArgs | Unset
) -> Response[ErrorResponse | FindBooksResult]:
    """Find books on a shelf.

    It finds them by genre.

    Args:
        client: The client.
        body: The arguments.
    """
    return cast(
        Response[ErrorResponse | FindBooksResult],
        await client.backend("find_books", body),
    )


async def remove_book(  # type: ignore[explicit-any]
    *, client: SampleClient, body: RemoveBookArgs | Unset
) -> Response[Any]:
    """Remove a book."""
    return await client.backend("remove_book", body)


async def count_books(
    *, client: SampleClient, body: Unset
) -> Response[ErrorResponse | ShelfCounts]:
    """Count the books on each shelf."""
    return cast(
        Response[ErrorResponse | ShelfCounts], await client.backend("count", body)
    )


async def rename_book(
    *, client: SampleClient, body: RenameBookArgs | Unset
) -> Response[ErrorResponse | BookCard]:
    """Rename a book."""
    return cast(
        Response[ErrorResponse | BookCard], await client.backend("rename_book", body)
    )


@define
class ScriptedApi:
    """The API behind the clients: answers set by the test, and the calls made."""

    answers: dict[str, Response[object] | Exception] = field(factory=dict)
    calls: list[tuple[str, object, str]] = field(factory=list)

    def client(self, token: str) -> SampleClient:
        """A client that calls this API with a token."""

        async def backend(name: str, body: object) -> Response[object]:
            self.calls.append((name, body, token))
            answer = self.answers[name]
            if isinstance(answer, Exception):
                raise answer
            return answer

        return SampleClient(token=token, backend=backend)
