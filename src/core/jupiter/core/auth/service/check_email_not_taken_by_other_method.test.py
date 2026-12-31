"""Tests for refusing an email that an account with another way of signing in has."""

import asyncio
from unittest.mock import MagicMock

import pytest
from jupiter.core.auth.service.check_email_not_taken_by_other_method import (
    AccountExistsWithOtherAuthMethodError,
    CheckEmailNotTakenByOtherMethodService,
)
from jupiter.core.auth.sub.google.root import AuthGoogle
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.auth.testing.fake_uow import uow_with_auth_methods
from jupiter.core.common.email_address import EmailAddress
from jupiter.framework.base.entity_id import EntityId


def test_free_email_passes() -> None:
    uow = uow_with_auth_methods(set())
    asyncio.run(
        CheckEmailNotTakenByOtherMethodService().do_it(uow, EmailAddress("a@b.co"))
    )


def test_taken_email_points_at_existing_methods() -> None:
    user = MagicMock(archived=False, ref_id=EntityId("1"))
    uow = uow_with_auth_methods({AuthLocal, AuthGoogle}, existing_user=user)
    with pytest.raises(AccountExistsWithOtherAuthMethodError) as err:
        asyncio.run(
            CheckEmailNotTakenByOtherMethodService().do_it(uow, EmailAddress("a@b.co"))
        )
    assert "your email and password or Google" in str(err.value)


def test_archived_user_does_not_block() -> None:
    user = MagicMock(archived=True, ref_id=EntityId("1"))
    uow = uow_with_auth_methods({AuthLocal}, existing_user=user)
    asyncio.run(
        CheckEmailNotTakenByOtherMethodService().do_it(uow, EmailAddress("a@b.co"))
    )
