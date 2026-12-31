"""A CRM that keeps what it was asked to do, for tests to read."""

from jupiter.core.apps.crm.crm import CrmDeploymentContext, CrmUpsertResult
from jupiter.core.apps.crm.entity_indexing_record import CRMEntityIndexingRecord
from jupiter.core.apps.crm.impl.noop import NoOpCRM
from jupiter.core.users.root import User


class RecordingCRM(NoOpCRM):
    """Behaves like the no-op CRM, and keeps the users it was given."""

    upserted: list[User]
    removed: list[CRMEntityIndexingRecord]

    def __init__(self, deployment: CrmDeploymentContext) -> None:
        """Constructor."""
        super().__init__(deployment)
        self.upserted = []
        self.removed = []

    async def upsert_as_user(
        self,
        user: User,
        *,
        deployment: CrmDeploymentContext,
        indexing_record: CRMEntityIndexingRecord | None = None,
    ) -> CrmUpsertResult:
        """Keep the user, and answer as the no-op CRM does."""
        self.upserted.append(user)
        return await super().upsert_as_user(
            user, deployment=deployment, indexing_record=indexing_record
        )

    async def remove_user(
        self,
        *,
        indexing_record: CRMEntityIndexingRecord,
    ) -> None:
        """Keep the record of the user removed."""
        self.removed.append(indexing_record)
        await super().remove_user(indexing_record=indexing_record)
