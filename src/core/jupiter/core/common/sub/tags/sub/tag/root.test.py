"""Tests for a tag."""

from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def test_a_new_tag_is_named_in_its_domain() -> None:
    """With its name."""
    tag = Tag.new_tag(make_domain_context(), EntityId("2"), TagName("home"))

    assert tag.tag_domain.ref_id == EntityId("2")
    assert tag.name == TagName("home")
    assert not tag.archived


def test_a_tag_can_be_renamed() -> None:
    """And keeps its name when told to do nothing."""
    tag = Tag.new_tag(make_domain_context(), EntityId("2"), TagName("home"))

    renamed = tag.update(
        make_domain_context(), UpdateAction.change_to(TagName("house"))
    )
    kept = renamed.update(make_domain_context(), UpdateAction.do_nothing())

    assert renamed.name == TagName("house")
    assert kept.name == TagName("house")
