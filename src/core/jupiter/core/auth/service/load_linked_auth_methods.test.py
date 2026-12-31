"""Tests for finding the auth methods a user is linked to."""

import asyncio

from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.auth.service.load_linked_auth_methods import (
    LoadLinkedAuthMethodsService,
)
from jupiter.core.auth.sub.apple.root import AuthApple
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.auth.testing.fake_uow import uow_with_auth_methods
from jupiter.framework.base.entity_id import EntityId


def test_lists_every_method_with_a_record() -> None:
    uow = uow_with_auth_methods({AuthLocal, AuthApple})
    linked = asyncio.run(LoadLinkedAuthMethodsService().do_it(uow, EntityId("1")))
    assert linked == [UserAuthMethod.LOCAL, UserAuthMethod.APPLE]
