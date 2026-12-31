"""Tests for the link between an entity and its contacts."""

import pytest
from jupiter.core.common.sub.contacts.sub.link.root import (
    ALLOWED_CONTACT_LINK_OWNER_TYPES,
    ContactLink,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_CHORE = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("5"))


def test_a_link_holds_the_contacts_of_its_owner() -> None:
    """By their ids."""
    link = ContactLink.new_contact_link(
        make_domain_context(), EntityId("2"), _CHORE, [EntityId("10"), EntityId("11")]
    )

    assert link.owner == _CHORE
    assert link.contacts_ref_ids == [EntityId("10"), EntityId("11")]
    assert link.contact_domain.ref_id == EntityId("2")


@pytest.mark.parametrize(
    "contact",
    [NamedEntityTag.EMAIL_TASK, NamedEntityTag.WORKING_MEM, NamedEntityTag.HOME_TAB],
)
def test_only_some_entities_can_be_contactged(contact: NamedEntityTag) -> None:
    """Those the contacts make sense for."""
    with pytest.raises(InputValidationError, match="Invalid contact link owner"):
        ContactLink.new_contact_link(
            make_domain_context(),
            EntityId("2"),
            EntityLink.std(contact.value, EntityId("5")),
            [],
        )


def test_the_entities_that_can_be_contactged_are_contacts() -> None:
    """Each is the name of an entity."""
    assert all(
        NamedEntityTag.is_valid(owner) for owner in ALLOWED_CONTACT_LINK_OWNER_TYPES
    )


def test_the_owner_must_be_a_standard_link() -> None:
    """Not a link for some other purpose."""
    with pytest.raises(InputValidationError, match="purpose must be 'std'"):
        ContactLink.new_contact_link(
            make_domain_context(),
            EntityId("2"),
            EntityLink(NamedEntityTag.CHORE.value, EntityId("5"), "other"),
            [],
        )


def test_the_contacts_can_be_changed() -> None:
    """Or kept."""
    link = ContactLink.new_contact_link(
        make_domain_context(), EntityId("2"), _CHORE, []
    )

    changed = link.update(
        make_domain_context(), UpdateAction.change_to([EntityId("12")])
    )
    kept = changed.update(make_domain_context(), UpdateAction.do_nothing())

    assert changed.contacts_ref_ids == [EntityId("12")]
    assert kept.contacts_ref_ids == [EntityId("12")]
