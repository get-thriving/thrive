"""Tests for the link between an entity and its tags."""

import pytest
from jupiter.core.common.sub.tags.sub.link.root import (
    ALLOWED_TAG_LINK_OWNER_TYPES,
    TagLink,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_CHORE = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("5"))


def test_a_link_holds_the_tags_of_its_owner() -> None:
    """By their ids."""
    link = TagLink.new_tag_link(
        make_domain_context(), EntityId("2"), _CHORE, [EntityId("10"), EntityId("11")]
    )

    assert link.owner == _CHORE
    assert link.ref_ids == [EntityId("10"), EntityId("11")]
    assert link.tag_domain.ref_id == EntityId("2")


@pytest.mark.parametrize(
    "tag",
    [NamedEntityTag.EMAIL_TASK, NamedEntityTag.WORKING_MEM, NamedEntityTag.HOME_TAB],
)
def test_only_some_entities_can_be_tagged(tag: NamedEntityTag) -> None:
    """Those the tags make sense for."""
    with pytest.raises(InputValidationError, match="Invalid tag link owner"):
        TagLink.new_tag_link(
            make_domain_context(),
            EntityId("2"),
            EntityLink.std(tag.value, EntityId("5")),
            [],
        )


def test_the_entities_that_can_be_tagged_are_tags() -> None:
    """Each is the name of an entity."""
    assert all(NamedEntityTag.is_valid(owner) for owner in ALLOWED_TAG_LINK_OWNER_TYPES)


def test_the_owner_must_be_a_standard_link() -> None:
    """Not a link for some other purpose."""
    with pytest.raises(InputValidationError, match="purpose must be 'std'"):
        TagLink.new_tag_link(
            make_domain_context(),
            EntityId("2"),
            EntityLink(NamedEntityTag.CHORE.value, EntityId("5"), "other"),
            [],
        )


def test_the_tags_can_be_changed() -> None:
    """Or kept."""
    link = TagLink.new_tag_link(make_domain_context(), EntityId("2"), _CHORE, [])

    changed = link.update(
        make_domain_context(), UpdateAction.change_to([EntityId("12")])
    )
    kept = changed.update(make_domain_context(), UpdateAction.do_nothing())

    assert changed.ref_ids == [EntityId("12")]
    assert kept.ref_ids == [EntityId("12")]
