"""Update an occasion."""

from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.scheduling_params import (
    Schedulability,
    build_scheduling_params_update,
)
from jupiter.core.common.sub.inbox_tasks.root import (
    OCCASION_TASK_DIFFICULTY,
)
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterUpdateCrownEntityArgs,
    JupiterUpdateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class OccasionUpdateArgs(JupiterUpdateCrownEntityArgs):
    """OccasionUpdate args."""

    ref_id: EntityId
    name: UpdateAction[OccasionName]
    kind: UpdateAction[OccasionKind]
    date: UpdateAction[Birthday]
    schedulability: UpdateAction[Schedulability]
    scheduling_event_duration_mins: UpdateAction[int | None]
    scheduling_event_count: UpdateAction[int | None]


@use_case_result
class OccasionUpdateResult(UseCaseResultBase):
    """OccasionUpdate result."""

    updated_occasion: Occasion


@mutation_use_case(WorkspaceFeature.PRM)
class OccasionUpdateUseCase(
    JupiterUpdateCrownEntityUseCase[OccasionUpdateArgs, OccasionUpdateResult]
):
    """The command for updating an occasion."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: OccasionUpdateArgs,
    ) -> OccasionUpdateResult:
        """Execute the command's action."""
        occasion = await uow.get_for(Occasion).load_by_id(args.ref_id)
        # Changing an occasion takes writing its person.
        await self.load_entity(uow, context.user.ref_id, Person, occasion.person.ref_id)

        occasion_scheduling_params = build_scheduling_params_update(
            occasion.scheduling_params,
            args.schedulability,
            args.scheduling_event_duration_mins,
            args.scheduling_event_count,
            OCCASION_TASK_DIFFICULTY,
        )

        occasion = occasion.update(
            ctx=context.domain_context,
            name=args.name,
            kind=args.kind,
            date=args.date,
            scheduling_params=occasion_scheduling_params,
        )

        occasion = await uow.get_for(Occasion).save(occasion)
        await progress_reporter.mark_updated(occasion)

        # Only the occasion changes: its tasks and blocks catch up when it is
        # synced (ADR 0029).
        return OccasionUpdateResult(updated_occasion=occasion)
