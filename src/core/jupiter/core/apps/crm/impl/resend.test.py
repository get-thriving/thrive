"""Tests for the CRM backed by Resend contacts.

Resend is not called: `respx` answers the HTTP client's requests, and each test
says what Resend answers and checks what was sent.
"""

import asyncio
import json
from collections.abc import AsyncIterator
from typing import cast

import httpx
import pytest
import respx
from jupiter.core.apps.crm.crm import CrmDeploymentContext, CrmUserRejectedError
from jupiter.core.apps.crm.entity_indexing_record import CRMEntityIndexingRecord
from jupiter.core.apps.crm.impl.resend import (
    ResendCRM,
    ResendEmailRejectedError,
    ResendRequestError,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.env import Env
from jupiter.core.instance import Instance
from jupiter.core.testing.world import World
from jupiter.core.universe import Universe
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import ParentLink
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME

_CONTACTS = "https://api.resend.com/contacts"
_PROPERTIES = "https://api.resend.com/contact-properties"
_DEPLOYMENT = CrmDeploymentContext(
    universe=Universe("dev"), env=Env.LOCAL, instance=Instance("unit-tests")
)


@pytest.fixture()
async def resend_api() -> AsyncIterator[respx.MockRouter]:
    """Resend, as far as the CRM can tell. Unmatched requests fail the test."""
    with respx.mock(assert_all_called=False) as router:
        router.post(_PROPERTIES).respond(201, json={"object": "contact_property"})
        yield router


@pytest.fixture()
async def crm() -> AsyncIterator[ResendCRM]:
    """A CRM with its own HTTP client, which `respx` intercepts."""
    the_crm = ResendCRM("re_test_key", _DEPLOYMENT, client=httpx.AsyncClient())
    yield the_crm
    await the_crm.close()


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Rate limit waits are recorded, not slept through."""
    waits: list[float] = []

    async def _sleep(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", _sleep)
    return waits


def _indexing_record(object_id: str, revision: int = 3) -> CRMEntityIndexingRecord:
    return CRMEntityIndexingRecord(
        created_time=DEFAULT_TEST_TIME,
        last_modified_time=DEFAULT_TEST_TIME,
        crm_domain=ParentLink(EntityId("1")),
        entity_type="User",
        entity_ref_id=EntityId("1"),
        object_id=object_id,
        revision=revision,
        index_method_version=1,
    )


def _sent(call: respx.models.Call) -> dict[str, object]:
    return cast(dict[str, object], json.loads(call.request.content))


async def test_updates_an_existing_contact_by_email(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """A user Resend knows by address is updated, with the deployment."""
    user = await world.user()
    patch = resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(
        200, json={"object": "contact", "id": "c-1"}
    )

    result = await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    assert (result.object_id, result.revision) == ("c-1", 1)
    assert patch.calls.last.request.headers["Authorization"] == "Bearer re_test_key"
    assert _sent(patch.calls.last) == {
        "first_name": "Ada",
        "last_name": "",
        "properties": {
            "thrive_universe": "dev",
            "thrive_env": "local",
            "thrive_instance": "unit-tests",
        },
    }


async def test_creates_a_contact_resend_does_not_know(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """No contact for the address, so one is made, never sent `unsubscribed`."""
    user = await world.user()
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(404)
    create = resend_api.post(_CONTACTS).respond(201, json={"id": "c-2"})

    result = await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    assert result.object_id == "c-2"
    sent = _sent(create.calls.last)
    assert sent["email"] == "ada@example.com"
    assert "unsubscribed" not in sent


async def test_updates_the_contact_the_indexing_record_points_at(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """A known contact id is used as it is, and the revision moves on."""
    user = await world.user()
    resend_api.get(f"{_CONTACTS}/c-1").respond(
        200, json={"id": "c-1", "email": "ADA@example.com"}
    )
    patch = resend_api.patch(f"{_CONTACTS}/c-1").respond(200, json={"id": "c-1"})

    result = await crm.upsert_as_user(
        user, deployment=_DEPLOYMENT, indexing_record=_indexing_record("c-1")
    )

    assert (result.object_id, result.revision) == ("c-1", 4)
    assert patch.called


async def test_recreates_the_contact_when_the_email_changed(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """Resend cannot change a contact's address, so the old one goes."""
    user = await world.user()
    resend_api.get(f"{_CONTACTS}/c-1").respond(
        200, json={"id": "c-1", "email": "old@example.com"}
    )
    delete = resend_api.delete(f"{_CONTACTS}/c-1").respond(200)
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(404)
    resend_api.post(_CONTACTS).respond(201, json={"id": "c-9"})

    result = await crm.upsert_as_user(
        user, deployment=_DEPLOYMENT, indexing_record=_indexing_record("c-1")
    )

    assert delete.called
    assert result.object_id == "c-9"


async def test_turns_a_refused_email_into_a_crm_error(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """Callers learn the CRM refused the user, not that Resend did."""
    user = await world.user()
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(
        422,
        json={
            "name": "validation_error",
            "message": "The `email` must be a valid email.",
        },
    )

    with pytest.raises(CrmUserRejectedError) as err:
        await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    assert "ada@example.com" not in str(err.value)


async def test_falls_back_to_email_when_the_record_holds_a_foreign_id(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """Rows written by the old Wix CRM carry ids Resend does not know."""
    user = await world.user()
    resend_api.get(f"{_CONTACTS}/wix-id").respond(404, json={})
    by_email = resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(
        200, json={"id": "c-9"}
    )

    result = await crm.upsert_as_user(
        user, deployment=_DEPLOYMENT, indexing_record=_indexing_record("wix-id")
    )

    assert result.object_id == "c-9"
    assert by_email.called


async def test_a_refused_email_keeps_the_properties_for_the_next_user(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """One bad address does not make the CRM drop the deployment properties."""
    user = await world.user()
    grace_ref_id, _ = await world.sign_up(
        EmailAddress("grace@example.com"), name="Grace"
    )
    async with world.uow() as uow:
        grace = await uow.get_for(User).load_by_id(grace_ref_id)
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(
        422,
        json={
            "name": "validation_error",
            "message": "The `email` must be a valid email.",
        },
    )
    grace_patch = resend_api.patch(f"{_CONTACTS}/grace@example.com").respond(
        200, json={"id": "c-2"}
    )

    with pytest.raises(CrmUserRejectedError) as err:
        await crm.upsert_as_user(user, deployment=_DEPLOYMENT)
    await crm.upsert_as_user(grace, deployment=_DEPLOYMENT)

    assert f"User:{user.ref_id}" in str(err.value)
    assert isinstance(err.value.__cause__, ResendEmailRejectedError)
    assert "ada@example.com" not in str(err.value.__cause__)
    assert "properties" in _sent(grace_patch.calls.last)


async def test_drops_the_properties_when_resend_refuses_them(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """A team without the properties still gets its contacts synced."""
    user = await world.user()
    patch = resend_api.patch(f"{_CONTACTS}/ada@example.com")
    patch.side_effect = [
        httpx.Response(422, json={"name": "validation_error", "message": "nope"}),
        httpx.Response(200, json={"id": "c-1"}),
    ]

    await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    assert "properties" not in _sent(patch.calls.last)


async def test_waits_out_the_rate_limit(
    world: World,
    resend_api: respx.MockRouter,
    crm: ResendCRM,
    no_waiting: list[float],
) -> None:
    """A 429 is retried after what `retry-after` says, within bounds."""
    user = await world.user()
    patch = resend_api.patch(f"{_CONTACTS}/ada@example.com")
    patch.side_effect = [
        httpx.Response(429, headers={"retry-after": "2"}),
        httpx.Response(429, headers={"retry-after": "600"}),
        httpx.Response(429, headers={"retry-after": "soon"}),
        httpx.Response(200, json={"id": "c-1"}),
    ]

    await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    assert no_waiting == [2.0, 30.0, 1.0]


async def test_errors_never_carry_the_url(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """The URL holds the address, which must not reach Sentry (ADR 0026)."""
    user = await world.user()
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(500)

    with pytest.raises(ResendRequestError) as err:
        await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    assert "ada@example.com" not in str(err.value)


async def test_ensures_the_deployment_properties_once(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """The three properties are made on the first write only."""
    user = await world.user()
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(200, json={"id": "c-1"})

    await crm.upsert_as_user(user, deployment=_DEPLOYMENT)
    await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    properties = resend_api.routes[0]
    assert [_sent(call)["key"] for call in properties.calls] == [
        "thrive_universe",
        "thrive_env",
        "thrive_instance",
    ]


@pytest.mark.parametrize("status", [200, 404])
async def test_removes_a_contact_even_if_already_gone(
    resend_api: respx.MockRouter, crm: ResendCRM, status: int
) -> None:
    """Removing what is not there is not an error."""
    delete = resend_api.delete(f"{_CONTACTS}/c-1").respond(status)

    await crm.remove_user(indexing_record=_indexing_record("c-1"))

    assert delete.called


async def test_a_failed_removal_is_an_error(
    resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """Anything but gone or removed is raised."""
    resend_api.delete(f"{_CONTACTS}/c-1").respond(500)

    with pytest.raises(httpx.HTTPStatusError):
        await crm.remove_user(indexing_record=_indexing_record("c-1"))


async def test_an_old_contact_already_gone_is_not_an_error(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """The email changed and the old contact was removed by someone else."""
    user = await world.user()
    resend_api.get(f"{_CONTACTS}/c-1").respond(
        200, json={"id": "c-1", "email": "old@example.com"}
    )
    resend_api.delete(f"{_CONTACTS}/c-1").respond(404)
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(200, json={"id": "c-9"})

    result = await crm.upsert_as_user(
        user, deployment=_DEPLOYMENT, indexing_record=_indexing_record("c-1")
    )

    assert result.object_id == "c-9"


async def test_a_contact_gone_between_its_load_and_its_update_is_made_again(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """The update by id finds nothing, so the email is used."""
    user = await world.user()
    resend_api.get(f"{_CONTACTS}/c-1").respond(
        200, json={"id": "c-1", "email": "ada@example.com"}
    )
    resend_api.patch(f"{_CONTACTS}/c-1").respond(404)
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(200, json={"id": "c-9"})

    result = await crm.upsert_as_user(
        user, deployment=_DEPLOYMENT, indexing_record=_indexing_record("c-1")
    )

    assert result.object_id == "c-9"


async def test_a_contact_made_by_another_writer_meanwhile_is_updated(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """The create lost a race, so the update is tried once more."""
    user = await world.user()
    patch = resend_api.patch(f"{_CONTACTS}/ada@example.com")
    patch.side_effect = [
        httpx.Response(404),
        httpx.Response(200, json={"id": "c-3"}),
    ]
    resend_api.post(_CONTACTS).respond(409)

    result = await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    assert result.object_id == "c-3"


async def test_a_create_that_fails_twice_is_an_error(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """Neither the create nor the update after it worked."""
    user = await world.user()
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(404)
    resend_api.post(_CONTACTS).respond(409)

    with pytest.raises(ResendRequestError, match="create failed with status 409"):
        await crm.upsert_as_user(user, deployment=_DEPLOYMENT)


async def test_a_create_that_refuses_the_properties_is_made_without_them(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """As an update would be."""
    user = await world.user()
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(404)
    create = resend_api.post(_CONTACTS)
    create.side_effect = [
        httpx.Response(422, json={"name": "validation_error", "message": "nope"}),
        httpx.Response(201, json={"id": "c-2"}),
    ]

    result = await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    assert result.object_id == "c-2"
    assert "properties" not in _sent(create.calls.last)


@pytest.mark.parametrize(
    "refusal",
    [httpx.Response(422, text="not json"), httpx.Response(422, json=["a list"])],
    ids=["text", "a-list"],
)
async def test_a_refusal_that_says_nothing_of_the_email_is_over_the_properties(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM, refusal: httpx.Response
) -> None:
    """Only Resend's own word on the email makes it the email's fault."""
    user = await world.user()
    patch = resend_api.patch(f"{_CONTACTS}/ada@example.com")
    patch.side_effect = [refusal, httpx.Response(200, json={"id": "c-1"})]

    result = await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    assert result.object_id == "c-1"
    assert "properties" not in _sent(patch.calls.last)


async def test_a_property_that_is_there_already_is_not_an_error(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """Resend refuses to make it again, and the contact is written all the same."""
    user = await world.user()
    resend_api.routes[0].return_value = httpx.Response(409)
    resend_api.patch(f"{_CONTACTS}/ada@example.com").respond(200, json={"id": "c-1"})

    result = await crm.upsert_as_user(user, deployment=_DEPLOYMENT)

    assert result.object_id == "c-1"


async def test_a_property_resend_cannot_make_is_an_error(
    world: World, resend_api: respx.MockRouter, crm: ResendCRM
) -> None:
    """Anything but a refusal to make it again."""
    user = await world.user()
    resend_api.routes[0].return_value = httpx.Response(500)

    with pytest.raises(ResendRequestError, match="create property failed"):
        await crm.upsert_as_user(user, deployment=_DEPLOYMENT)
