"""The command for updating a person and bringing its tasks in line with it."""

from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.use_case.update import (
    PersonUpdateArgs,
    PersonUpdateResult,
    PersonUpdateUseCase,
)
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gen.service.gen import GenService
from jupiter.core.sync_target import SyncTarget
from jupiter.core.user_workspace_link.service.load_workspace_today import (
    LoadWorkspaceTodayService,
)
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.use_case import mutation_use_case


@mutation_use_case(WorkspaceFeature.PRM)
class PersonUpdateAndSyncUseCase(PersonUpdateUseCase):
    """The command for updating a person and syncing its tasks, in one call.

    The same change to the person as its update makes, then its tasks, and
    those of its occasions, are made again from it, so it is no longer waiting
    to be synced. This is the update the API and MCP use: a caller there wants
    it done, not fast (ADR 0029).
    """

    async def _perform_mutation(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: PersonUpdateArgs,
    ) -> PersonUpdateResult:
        """Update the person, then sync it once the transaction is done.

        The tasks are made in the workspace the person sits in, which for a
        shared one is its owner's and not that of the one asking.
        """
        result = await super()._perform_mutation(progress_reporter, context, args)

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            person = await uow.get_for(Person).load_by_id(args.ref_id)
            workspace = await self.load_entity_workspace(uow, context.workspace, person)
            today = await LoadWorkspaceTodayService().do_it(
                uow, workspace.ref_id, context.domain_context.action_timestamp
            )

        await GenService(
            self._ports.domain_storage_engine,
            self._concept_registry,
        ).do_it(
            ctx=context.domain_context,
            progress_reporter=progress_reporter,
            user=context.user,
            workspace=workspace,
            gen_even_if_not_modified=True,
            today=today,
            gen_targets=[SyncTarget.PERSONS],
            period=None,
            filter_person_ref_ids=[args.ref_id],
        )

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            synced = await uow.get_for(Person).load_by_id(args.ref_id)
        return PersonUpdateResult(
            updated_person=synced, updated_contact=result.updated_contact
        )
