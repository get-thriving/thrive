"""The command for updating a habit and bringing its inbox tasks in line with it."""

from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.use_case.update import (
    HabitUpdateArgs,
    HabitUpdateResult,
    HabitUpdateUseCase,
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


@mutation_use_case(WorkspaceFeature.HABITS)
class HabitUpdateAndSyncUseCase(HabitUpdateUseCase):
    """The command for updating a habit and syncing its inbox tasks, in one call.

    The same change to the habit as its update makes, then its tasks are made
    again from it, so it is no longer waiting to be synced. This is the update
    the API and MCP use: a caller there wants it done, not fast (ADR 0029).
    """

    async def _perform_mutation(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: HabitUpdateArgs,
    ) -> HabitUpdateResult:
        """Update the habit, then sync it once the transaction is done.

        The tasks are made in the workspace the habit sits in, which for a shared
        one is its owner's and not that of the one asking.
        """
        await super()._perform_mutation(progress_reporter, context, args)

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            habit = await uow.get_for(Habit).load_by_id(args.ref_id)
            workspace = await self.load_entity_workspace(uow, context.workspace, habit)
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
            gen_targets=[SyncTarget.HABITS],
            period=None,
            filter_habit_ref_ids=[args.ref_id],
        )

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            synced = await uow.get_for(Habit).load_by_id(args.ref_id)
        return HabitUpdateResult(updated_habit=synced)
