"""Tests for the progress reporter that pushes to a websocket."""

import asyncio

import pytest
from jupiter.framework.progress_reporter.reporters.websocket import (
    WebsocketProgressReporter,
    WebsocketProgressReporterFactory,
)
from jupiter.framework.realm.realm import RealmThing
from jupiter.framework.testing.sample_builders import a_book
from starlette.websockets import WebSocket
from websockets.exceptions import ConnectionClosedError
from websockets.frames import Close


class _FakeWebSocket:
    """A websocket that keeps what it was sent."""

    def __init__(self, fail: bool = False) -> None:
        self.sent: list[RealmThing] = []
        self.closed = False
        self._fail = fail

    async def send_json(self, data: RealmThing) -> None:
        if self._fail:
            raise ConnectionClosedError(Close(1006, "gone"), None)
        self.sent.append(data)

    async def close(self) -> None:
        self.closed = True


async def _flush() -> None:
    # Sends run as tasks of their own.
    for _ in range(3):
        await asyncio.sleep(0)


def _socket(fake: _FakeWebSocket) -> WebSocket:
    return fake  # type: ignore[return-value]


async def test_sections_and_changes_are_pushed_to_the_users_socket() -> None:
    """Each message says what kind it is."""
    factory = WebsocketProgressReporterFactory()
    socket = _FakeWebSocket()
    await factory.register_socket(_socket(socket), "token")
    reporter = factory.new_reporter("token")

    async with reporter.section("Books"):
        async with reporter.section("Shelving"):
            await reporter.mark_created(a_book("1", "Dune"))
        await reporter.mark_updated(a_book("2", "Emma"))
        await reporter.mark_removed(a_book("3", "Ulysses"))
    await _flush()

    assert socket.sent == [
        {"type": "section", "section-name": "Books"},
        {"type": "section", "section-name": "Books // Shelving"},
        {
            "type": "entity-line",
            "message": "✅ Done with creating Book 1 Dune",
            "entity_type": "Book",
            "entity_id": "1",
            "entity_name": "Dune",
        },
        {
            "type": "entity-line",
            "message": "✅ Done with updating Book 2 Emma",
            "entity_type": "Book",
            "entity_id": "2",
            "entity_name": "Emma",
        },
        {
            "type": "entity-line",
            "message": "✅ Done with removing Book 3 Ulysses",
            "entity_type": "Book",
            "entity_id": "3",
            "entity_name": "Ulysses",
        },
    ]
    assert isinstance(reporter, WebsocketProgressReporter)
    assert [b.ref_id.the_id for b in reporter.created_entities] == ["1"]
    assert [b.ref_id.the_id for b in reporter.updated_entities] == ["2"]
    assert [b.ref_id.the_id for b in reporter.removed_entities] == ["3"]


async def test_a_reporter_with_no_socket_sends_nothing() -> None:
    """Work done before a client connects is not pushed anywhere."""
    reporter = WebsocketProgressReporterFactory().new_reporter("token")

    await reporter.mark_created(a_book())
    await _flush()

    assert len(list(reporter.created_entities)) == 1


async def test_a_new_socket_replaces_the_old_one() -> None:
    """A client that reconnects gets the updates on its new socket."""
    factory = WebsocketProgressReporterFactory()
    old, new = _FakeWebSocket(), _FakeWebSocket()
    await factory.register_socket(_socket(old), "token")
    reporter = factory.new_reporter("token")

    await factory.register_socket(_socket(new), "token")
    await reporter.mark_created(a_book())
    await _flush()

    assert old.closed
    assert old.sent == []
    assert len(new.sent) == 1


async def test_a_socket_registered_after_the_reporter_gets_its_updates() -> None:
    """The reporter holds the user's handle, not the socket."""
    factory = WebsocketProgressReporterFactory()
    reporter = factory.new_reporter("token")
    socket = _FakeWebSocket()

    await factory.register_socket(_socket(socket), "token")
    await reporter.mark_created(a_book())
    await _flush()

    assert len(socket.sent) == 1


async def test_unregistering_closes_the_socket() -> None:
    """Nothing is sent after a client goes, and going twice is fine."""
    factory = WebsocketProgressReporterFactory()
    socket = _FakeWebSocket()
    await factory.register_socket(_socket(socket), "token")
    reporter = factory.new_reporter("token")

    await factory.unregister_websocket("token")
    await factory.unregister_websocket("token")
    await factory.unregister_websocket("someone-else")
    await reporter.mark_created(a_book())
    await _flush()

    assert socket.closed
    assert socket.sent == []


async def test_unregistering_all_closes_every_socket() -> None:
    """At shutdown every client is let go."""
    factory = WebsocketProgressReporterFactory()
    first, second = _FakeWebSocket(), _FakeWebSocket()
    await factory.register_socket(_socket(first), "a")
    await factory.register_socket(_socket(second), "b")

    await factory.unregister_all_websockets()

    assert first.closed
    assert second.closed


async def test_a_socket_closed_by_the_client_is_dropped(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A client that went away is warned about once, then forgotten."""
    factory = WebsocketProgressReporterFactory()
    socket = _FakeWebSocket(fail=True)
    await factory.register_socket(_socket(socket), "token")
    reporter = factory.new_reporter("token")

    await reporter.mark_created(a_book("1"))
    await _flush()
    await reporter.mark_created(a_book("2"))
    await _flush()

    warnings = [r for r in caplog.records if "closed unexpectedly" in r.getMessage()]
    assert len(warnings) == 1


async def test_a_section_ends_even_when_its_work_fails() -> None:
    """The next section does not nest under a failed one."""
    factory = WebsocketProgressReporterFactory()
    socket = _FakeWebSocket()
    await factory.register_socket(_socket(socket), "token")
    reporter = factory.new_reporter("token")

    with pytest.raises(RuntimeError):
        async with reporter.section("Failing"):
            raise RuntimeError("boom")
    async with reporter.section("Next"):
        pass
    await _flush()

    assert socket.sent[-1] == {"type": "section", "section-name": "Next"}


def test_the_envelope_does_nothing() -> None:
    """The web shows its own prologue."""
    with WebsocketProgressReporterFactory().envelope("x", True):
        pass


class _SlowWebSocket(_FakeWebSocket):
    """A websocket whose sends wait until they are let through."""

    def __init__(self) -> None:
        super().__init__()
        self.let_through = asyncio.Event()
        self.cancelled = 0

    async def send_json(self, data: RealmThing) -> None:
        try:
            await self.let_through.wait()
        except asyncio.CancelledError:
            self.cancelled += 1
            raise
        await super().send_json(data)


async def test_a_new_socket_cancels_what_was_still_being_sent_to_the_old() -> None:
    """A client that reconnects does not get the old socket's backlog."""
    factory = WebsocketProgressReporterFactory()
    slow = _SlowWebSocket()
    await factory.register_socket(_socket(slow), "token")
    reporter = factory.new_reporter("token")
    await reporter.mark_created(a_book())
    await _flush()

    await factory.register_socket(_socket(_FakeWebSocket()), "token")
    await _flush()

    assert slow.cancelled == 1
    assert slow.sent == []
