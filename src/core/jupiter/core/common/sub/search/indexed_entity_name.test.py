"""Tests for the name stored in the search index."""

import pytest
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.apps.prm.sub.circle.name import CircleName
from jupiter.core.apps.prm.sub.circle.root import Circle
from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.working_mem.root import WorkingMem
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.search.indexed_entity_name import indexed_entity_name
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext


def _ctx() -> DomainContext:
    return DomainContext(
        trace_id=TraceId.new(),
        mutation_id=MutationId.new(),
        event_source="test",
        action_timestamp=Timestamp.from_components(2024, 1, 1, 0, 0),
        _context_str="test",
    )


def _person() -> Person:
    return Person.new_person(
        ctx=_ctx(),
        prm_ref_id=EntityId("1"),
        contact_name=ContactName("Grace Hopper"),
        catch_up_params=None,
        scheduling_params=SchedulingParams.default(),
    )


def _contact(name: str) -> Contact:
    return Contact.new_contact(
        ctx=_ctx(),
        contact_domain_ref_id=EntityId("1"),
        name=ContactName(name),
    )


def test_person_is_indexed_under_its_contact_name() -> None:
    name = indexed_entity_name(_person(), [_contact("Alice Smith")])
    assert name.the_name == "Alice Smith"


def test_person_without_contacts_falls_back_to_its_own_name() -> None:
    person = _person()
    assert indexed_entity_name(person, []) == person.name


def test_other_crown_entities_ignore_contacts() -> None:
    circle = Circle.new_circle(
        ctx=_ctx(),
        prm_ref_id=EntityId("1"),
        name=CircleName("Family"),
    )
    assert indexed_entity_name(circle, [_contact("Alice Smith")]) == circle.name


def test_a_stub_entity_is_indexed_under_its_kind() -> None:
    """It has no name of its own."""
    working_mem = WorkingMem.new_working_mem(_ctx(), EntityId("1"))

    assert indexed_entity_name(working_mem) == EntityName("WorkingMem")


def test_a_trunk_entity_is_not_indexed() -> None:
    """Only crowns and stubs are."""
    domain = AdminDomain.new_admin_domain(_ctx(), EntityId("1"))

    with pytest.raises(TypeError, match="got AdminDomain"):
        indexed_entity_name(domain)
