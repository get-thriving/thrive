"""Tests for a contact."""

from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def test_a_new_contact_is_named_in_its_domain() -> None:
    """With its name."""
    contact = Contact.new_contact(
        make_domain_context(), EntityId("2"), ContactName("home")
    )

    assert contact.contact_domain.ref_id == EntityId("2")
    assert contact.name == ContactName("home")
    assert not contact.archived


def test_a_contact_can_be_renamed() -> None:
    """And keeps its name when told to do nothing."""
    contact = Contact.new_contact(
        make_domain_context(), EntityId("2"), ContactName("home")
    )

    renamed = contact.update(
        make_domain_context(), UpdateAction.change_to(ContactName("house"))
    )
    kept = renamed.update(make_domain_context(), UpdateAction.do_nothing())

    assert renamed.name == ContactName("house")
    assert kept.name == ContactName("house")
