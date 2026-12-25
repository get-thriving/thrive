"""Support for loading, finding, creating, updating, archiving, and removing crown entities."""

from typing import Generic, TypeVar

from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import AccessStatusRepository
from jupiter.core.common.sub.access.sub.status.service.check_for_acl import (
    CheckForAclService,
)
from jupiter.core.common.sub.access.sub.status.service.find_workspace_for_entity import (
    FindWorkspaceForEntityService,
)
from jupiter.core.common.sub.access.sub.status.service.load_for_acl import (
    LoadForAclService,
)
from jupiter.core.config import (
    JupiterTransactionalLoggedInMutationUseCase,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.crown_entity_reader import AclCrownEntityReader
from jupiter.core.crown_entity_writer import AclCrownEntityWriter
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    AboveGroundEntity,
    CrownEntity,
    EntityLinkFilterCompiled,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case_io import UseCaseArgsBase, UseCaseResultBase

_CrownEntityT = TypeVar("_CrownEntityT", bound=CrownEntity)


class JupiterLoadCrownEntityArgs(UseCaseArgsBase):
    """Args for loading a crown entity."""

    ref_id: EntityId
    allow_archived: bool | None


_JupiterLoadCrownEntityArgsT = TypeVar(
    "_JupiterLoadCrownEntityArgsT", bound=JupiterLoadCrownEntityArgs
)
_JupiterLoadCrownEntityResultT = TypeVar(
    "_JupiterLoadCrownEntityResultT", bound=UseCaseResultBase | None
)


class JupiterLoadCrownEntityUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[
        _JupiterLoadCrownEntityArgsT, _JupiterLoadCrownEntityResultT
    ],
    Generic[_JupiterLoadCrownEntityArgsT, _JupiterLoadCrownEntityResultT],
):
    """A Jupiter command base that loads a crown entity."""

    async def load_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
    ) -> _CrownEntityT:
        """Load a crown entity for the current user, enforcing reader access."""
        return await LoadForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.READER,
            allow_archived=allow_archived,
        )

    async def check_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
    ) -> None:
        """Check that the user has reader access to a crown entity without loading it."""
        await CheckForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.READER,
            allow_archived=allow_archived,
        )

    def crown_entity_reader(
        self, uow: DomainUnitOfWork, user_id: EntityId
    ) -> AclCrownEntityReader:
        """Build a crown entity reader for this use case's user."""
        return AclCrownEntityReader(uow, user_id)


class JupiterFindCrownEntityArgs(UseCaseArgsBase):
    """Args for finding crown entities."""


_JupiterFindCrownEntityArgsT = TypeVar(
    "_JupiterFindCrownEntityArgsT", bound=JupiterFindCrownEntityArgs
)
_JupiterFindCrownEntityResultT = TypeVar(
    "_JupiterFindCrownEntityResultT", bound=UseCaseResultBase | None
)


class JupiterFindCrownEntityUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[
        _JupiterFindCrownEntityArgsT, _JupiterFindCrownEntityResultT
    ],
    Generic[_JupiterFindCrownEntityArgsT, _JupiterFindCrownEntityResultT],
):
    """A Jupiter command base that finds crown entities."""

    async def load_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
    ) -> _CrownEntityT:
        """Load a crown entity for the current user, enforcing reader access."""
        return await LoadForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.READER,
            allow_archived=allow_archived,
        )

    async def check_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
    ) -> None:
        """Check that the user has reader access to a crown entity without loading it."""
        await CheckForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.READER,
            allow_archived=allow_archived,
        )

    async def check_entities(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_ids: list[EntityId],
        allow_archived: bool = False,
    ) -> None:
        """Check that the user has reader access to crown entities without loading them."""
        await CheckForAclService().do_it_for_many(
            uow,
            entity_type,
            ref_ids,
            user_id,
            AccessLevel.READER,
            allow_archived=allow_archived,
        )

    async def find_accessible_ref_ids(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        allow_archived: bool = False,
    ) -> list[EntityId]:
        """Return ref ids of crown entities the user can read."""
        statuses = await uow.get(AccessStatusRepository).find_all_for_user(
            entity_type.__name__,
            user_id,
        )
        return [
            status.entity.ref_id
            for status in statuses
            if status.access_level.allows(AccessLevel.READER)
        ]

    async def find_all_entities(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        allow_archived: bool = False,
        filter_ref_ids: list[EntityId] | None = None,
    ) -> list[_CrownEntityT]:
        """Find crown entities for the current user, enforcing reader access."""
        accessible_ref_ids = await self.find_accessible_ref_ids(
            uow, user_id, entity_type, allow_archived
        )
        if filter_ref_ids is not None:
            accessible_set = set(accessible_ref_ids)
            accessible_ref_ids = [
                ref_id for ref_id in filter_ref_ids if ref_id in accessible_set
            ]
        if not accessible_ref_ids:
            return []
        return await uow.get_for(entity_type).find_all_generic(
            parent_ref_id=None,
            allow_archived=allow_archived,
            ref_id=accessible_ref_ids,
        )


class JupiterCreateCrownEntityArgs(UseCaseArgsBase):
    """Args for creating a crown entity."""


_JupiterCreateCrownEntityArgsT = TypeVar(
    "_JupiterCreateCrownEntityArgsT", bound=JupiterCreateCrownEntityArgs
)
_JupiterCreateCrownEntityResultT = TypeVar(
    "_JupiterCreateCrownEntityResultT", bound=UseCaseResultBase | None
)


class JupiterCreateCrownEntityUseCase(
    JupiterTransactionalLoggedInMutationUseCase[
        _JupiterCreateCrownEntityArgsT, _JupiterCreateCrownEntityResultT
    ],
    Generic[_JupiterCreateCrownEntityArgsT, _JupiterCreateCrownEntityResultT],
):
    """A Jupiter command base that creates a crown entity."""

    # Making and changing what a user keeps is what a license is for.
    requires_license = True

    async def load_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
        minimum_access_level: AccessLevel = AccessLevel.WRITER,
    ) -> _CrownEntityT:
        """Load a crown entity for the current user, enforcing access."""
        return await LoadForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            minimum_access_level,
            allow_archived=allow_archived,
        )

    async def find_entity_workspace(
        self,
        uow: DomainUnitOfWork,
        entity: AboveGroundEntity,
    ) -> EntityId:
        """Find the workspace an entity sits in by walking its parents."""
        return await FindWorkspaceForEntityService(self._concept_registry).do_it(
            uow, entity
        )

    async def check_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
    ) -> None:
        """Check that the user has writer access to a crown entity without loading it."""
        await CheckForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.WRITER,
            allow_archived=allow_archived,
        )

    async def check_entities(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_ids: list[EntityId],
        allow_archived: bool = False,
    ) -> None:
        """Check that the user has writer access to crown entities without loading them."""
        await CheckForAclService().do_it_for_many(
            uow,
            entity_type,
            ref_ids,
            user_id,
            AccessLevel.WRITER,
            allow_archived=allow_archived,
        )

    async def check_can_share(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
    ) -> None:
        """Check that the user owns a crown entity and can share it with others."""
        await CheckForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.OWNER,
            allow_archived=allow_archived,
        )

    async def find_writable_ref_ids(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        allow_archived: bool = False,
    ) -> list[EntityId]:
        """Return ref ids of crown entities the user can write."""
        statuses = await uow.get(AccessStatusRepository).find_all_for_user(
            entity_type.__name__,
            user_id,
        )
        return [
            status.entity.ref_id
            for status in statuses
            if status.access_level.allows(AccessLevel.WRITER)
        ]

    async def find_accessible_ref_ids(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        allow_archived: bool = False,
    ) -> list[EntityId]:
        """Return ref ids of crown entities the user can read."""
        statuses = await uow.get(AccessStatusRepository).find_all_for_user(
            entity_type.__name__,
            user_id,
        )
        return [
            status.entity.ref_id
            for status in statuses
            if status.access_level.allows(AccessLevel.READER)
        ]

    async def find_all_entities(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_ids: list[EntityId],
        allow_archived: bool = False,
    ) -> list[_CrownEntityT]:
        """Find crown entities for the current user, enforcing writer access."""
        await CheckForAclService().do_it_for_many(
            uow,
            entity_type,
            ref_ids,
            user_id,
            AccessLevel.WRITER,
            allow_archived=allow_archived,
        )
        return await uow.get_for(entity_type).find_all_generic(
            parent_ref_id=None,
            allow_archived=allow_archived,
            ref_id=ref_ids,
        )

    async def create_entity(
        self,
        domain_context: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        user_id: EntityId,
        entity: _CrownEntityT,
        access_level: AccessLevel = AccessLevel.OWNER,
    ) -> _CrownEntityT:
        """Create a crown entity for the current user, granting them access."""
        return await AclCrownEntityWriter(self._concept_registry).create_entity(
            domain_context,
            uow,
            progress_reporter,
            user_id,
            entity,
            access_level,
        )

    async def grant_access_after_create(
        self,
        domain_context: DomainContext,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity: _CrownEntityT,
        access_level: AccessLevel = AccessLevel.OWNER,
    ) -> None:
        """Grant the user access to a crown entity that was created outside the writer."""
        await AclCrownEntityWriter(self._concept_registry).grant_access_after_create(
            domain_context,
            uow,
            user_id,
            entity,
            access_level,
        )


class JupiterUpdateCrownEntityArgs(UseCaseArgsBase):
    """Args for updating a crown entity."""

    ref_id: EntityId


_JupiterUpdateCrownEntityArgsT = TypeVar(
    "_JupiterUpdateCrownEntityArgsT", bound=JupiterUpdateCrownEntityArgs
)
_JupiterUpdateCrownEntityResultT = TypeVar(
    "_JupiterUpdateCrownEntityResultT", bound=UseCaseResultBase | None
)


class JupiterUpdateCrownEntityUseCase(
    JupiterTransactionalLoggedInMutationUseCase[
        _JupiterUpdateCrownEntityArgsT, _JupiterUpdateCrownEntityResultT
    ],
    Generic[_JupiterUpdateCrownEntityArgsT, _JupiterUpdateCrownEntityResultT],
):
    """A Jupiter command base that updates a crown entity."""

    # Making and changing what a user keeps is what a license is for.
    requires_license = True

    async def load_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
        minimum_access_level: AccessLevel = AccessLevel.WRITER,
    ) -> _CrownEntityT:
        """Load a crown entity for the current user, enforcing access."""
        return await LoadForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            minimum_access_level,
            allow_archived=allow_archived,
        )

    async def check_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
    ) -> None:
        """Check that the user has writer access to a crown entity without loading it."""
        await CheckForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.WRITER,
            allow_archived=allow_archived,
        )

    async def check_entities(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_ids: list[EntityId],
        allow_archived: bool = False,
    ) -> None:
        """Check that the user has writer access to crown entities without loading them."""
        await CheckForAclService().do_it_for_many(
            uow,
            entity_type,
            ref_ids,
            user_id,
            AccessLevel.WRITER,
            allow_archived=allow_archived,
        )

    async def find_all_entities(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_ids: list[EntityId],
        allow_archived: bool = False,
        minimum_access_level: AccessLevel = AccessLevel.WRITER,
    ) -> list[_CrownEntityT]:
        """Find crown entities for the current user, enforcing access."""
        await CheckForAclService().do_it_for_many(
            uow,
            entity_type,
            ref_ids,
            user_id,
            minimum_access_level,
            allow_archived=allow_archived,
        )
        return await uow.get_for(entity_type).find_all_generic(
            parent_ref_id=None,
            allow_archived=allow_archived,
            ref_id=ref_ids,
        )

    async def find_all_generic(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        *,
        allow_archived: bool = False,
        parent_ref_id: EntityId | None = None,
        minimum_access_level: AccessLevel = AccessLevel.WRITER,
        **kwargs: EntityLinkFilterCompiled,
    ) -> list[_CrownEntityT]:
        """Find crown entities matching repository filters, enforcing access."""
        entities = await uow.get_for(entity_type).find_all_generic(
            parent_ref_id=parent_ref_id,
            allow_archived=allow_archived,
            **kwargs,
        )
        if not entities:
            return []
        await CheckForAclService().do_it_for_many(
            uow,
            entity_type,
            [entity.ref_id for entity in entities],
            user_id,
            minimum_access_level,
            allow_archived=allow_archived,
        )
        return entities

    async def create_entity(
        self,
        domain_context: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        user_id: EntityId,
        entity: _CrownEntityT,
        access_level: AccessLevel = AccessLevel.OWNER,
    ) -> _CrownEntityT:
        """Create a crown entity for the current user, granting them access."""
        return await AclCrownEntityWriter(self._concept_registry).create_entity(
            domain_context,
            uow,
            progress_reporter,
            user_id,
            entity,
            access_level,
        )

    async def find_entity_workspace(
        self,
        uow: DomainUnitOfWork,
        entity: AboveGroundEntity,
    ) -> EntityId:
        """Find the workspace an entity sits in by walking its parents."""
        return await FindWorkspaceForEntityService(self._concept_registry).do_it(
            uow, entity
        )

    async def load_entity_workspace(
        self,
        uow: DomainUnitOfWork,
        own_workspace: Workspace,
        entity: AboveGroundEntity,
    ) -> Workspace:
        """Load the workspace an entity sits in, which is where what is made for it goes.

        That of the one asking when the entity is theirs, its owner's when it is
        shared with them.
        """
        workspace_ref_id = await self.find_entity_workspace(uow, entity)
        if workspace_ref_id == own_workspace.ref_id:
            return own_workspace
        return await uow.get_for(Workspace).load_by_id(workspace_ref_id)

    async def check_in_same_workspace(
        self,
        uow: DomainUnitOfWork,
        entity: AboveGroundEntity,
        target: AboveGroundEntity,
    ) -> None:
        """Check an entity is linked only to a target in its own workspace.

        A writer on a shared entity can reach entities of their own too, but
        the shared one must not be linked into them.
        """
        if await self.find_entity_workspace(
            uow, entity
        ) != await self.find_entity_workspace(uow, target):
            raise InputValidationError(
                f"The {target.__class__.__name__} is not in the workspace of the "
                f"{entity.__class__.__name__}"
            )


class JupiterArchiveCrownEntityArgs(UseCaseArgsBase):
    """Args for archiving a crown entity."""

    ref_id: EntityId


_JupiterArchiveCrownEntityArgsT = TypeVar(
    "_JupiterArchiveCrownEntityArgsT", bound=JupiterArchiveCrownEntityArgs
)
_JupiterArchiveCrownEntityResultT = TypeVar(
    "_JupiterArchiveCrownEntityResultT", bound=UseCaseResultBase | None
)


class JupiterArchiveCrownEntityUseCase(
    JupiterTransactionalLoggedInMutationUseCase[
        _JupiterArchiveCrownEntityArgsT, _JupiterArchiveCrownEntityResultT
    ],
    Generic[_JupiterArchiveCrownEntityArgsT, _JupiterArchiveCrownEntityResultT],
):
    """A Jupiter command base that archives a crown entity."""

    async def load_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
    ) -> _CrownEntityT:
        """Load a crown entity for the current user, enforcing writer access."""
        return await LoadForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.WRITER,
            allow_archived=allow_archived,
        )

    async def check_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
        allow_archived: bool = False,
    ) -> None:
        """Check that the user has writer access to a crown entity without loading it."""
        await CheckForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.WRITER,
            allow_archived=allow_archived,
        )

    async def find_all_generic(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        *,
        allow_archived: bool = False,
        parent_ref_id: EntityId | None = None,
        minimum_access_level: AccessLevel = AccessLevel.WRITER,
        **kwargs: EntityLinkFilterCompiled,
    ) -> list[_CrownEntityT]:
        """Find crown entities matching repository filters, enforcing access."""
        entities = await uow.get_for(entity_type).find_all_generic(
            parent_ref_id=parent_ref_id,
            allow_archived=allow_archived,
            **kwargs,
        )
        if not entities:
            return []
        await CheckForAclService().do_it_for_many(
            uow,
            entity_type,
            [entity.ref_id for entity in entities],
            user_id,
            minimum_access_level,
            allow_archived=allow_archived,
        )
        return entities


class JupiterRemoveCrownEntityArgs(UseCaseArgsBase):
    """Args for removing a crown entity."""

    ref_id: EntityId


_JupiterRemoveCrownEntityArgsT = TypeVar(
    "_JupiterRemoveCrownEntityArgsT", bound=JupiterRemoveCrownEntityArgs
)
_JupiterRemoveCrownEntityResultT = TypeVar(
    "_JupiterRemoveCrownEntityResultT", bound=UseCaseResultBase | None
)


class JupiterRemoveCrownEntityUseCase(
    JupiterTransactionalLoggedInMutationUseCase[
        _JupiterRemoveCrownEntityArgsT, _JupiterRemoveCrownEntityResultT
    ],
    Generic[_JupiterRemoveCrownEntityArgsT, _JupiterRemoveCrownEntityResultT],
):
    """A Jupiter command base that removes a crown entity."""

    async def load_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
    ) -> _CrownEntityT:
        """Load a crown entity for the current user, enforcing writer access."""
        return await LoadForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.WRITER,
            allow_archived=True,
        )

    async def check_entity(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        ref_id: EntityId,
    ) -> None:
        """Check that the user has writer access to a crown entity without loading it."""
        await CheckForAclService().do_it(
            uow,
            entity_type,
            ref_id,
            user_id,
            AccessLevel.WRITER,
            allow_archived=True,
        )

    async def find_all_generic(
        self,
        uow: DomainUnitOfWork,
        user_id: EntityId,
        entity_type: type[_CrownEntityT],
        *,
        allow_archived: bool = True,
        parent_ref_id: EntityId | None = None,
        minimum_access_level: AccessLevel = AccessLevel.WRITER,
        **kwargs: EntityLinkFilterCompiled,
    ) -> list[_CrownEntityT]:
        """Find crown entities matching repository filters, enforcing access."""
        entities = await uow.get_for(entity_type).find_all_generic(
            parent_ref_id=parent_ref_id,
            allow_archived=allow_archived,
            **kwargs,
        )
        if not entities:
            return []
        await CheckForAclService().do_it_for_many(
            uow,
            entity_type,
            [entity.ref_id for entity in entities],
            user_id,
            minimum_access_level,
            allow_archived=allow_archived,
        )
        return entities
