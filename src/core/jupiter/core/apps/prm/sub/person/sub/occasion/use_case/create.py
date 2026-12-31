"""The command for creating an occasion."""

from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.scheduling_params import (
    Schedulability,
    build_scheduling_params,
)
from jupiter.core.common.sub.inbox_tasks.root import OCCASION_TASK_DIFFICULTY
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterCreateCrownEntityArgs,
    JupiterCreateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class OccasionCreateArgs(JupiterCreateCrownEntityArgs):
    """OccasionCreate args."""

    person_ref_id: EntityId
    kind: OccasionKind
    name: OccasionName
    date: Birthday
    schedulability: Schedulability | None
    scheduling_event_duration_mins: int | None
    scheduling_event_count: int | None


@use_case_result
class OccasionCreateResult(UseCaseResultBase):
    """OccasionCreate result."""

    new_occasion: Occasion


@mutation_use_case(WorkspaceFeature.PRM)
class OccasionCreateUseCase(
    JupiterCreateCrownEntityUseCase[OccasionCreateArgs, OccasionCreateResult]
):
    """The command for creating an occasion."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: OccasionCreateArgs,
    ) -> OccasionCreateResult:
        """Execute the command's action."""
        await self.check_entity(uow, context.user.ref_id, Person, args.person_ref_id)

        new_occasion = Occasion.new_occasion(
            ctx=context.domain_context,
            person_ref_id=args.person_ref_id,
            kind=args.kind,
            name=args.name,
            date=args.date,
            scheduling_params=build_scheduling_params(
                args.schedulability,
                args.scheduling_event_duration_mins,
                args.scheduling_event_count,
                OCCASION_TASK_DIFFICULTY,
            ),
        )
        # Through the ACL writer, so the occasion has the access of its person
        # and belongs to the person's owner (ADR 0011).
        new_occasion = await self.create_entity(
            context.domain_context,
            uow,
            progress_reporter,
            context.user.ref_id,
            new_occasion,
        )

        return OccasionCreateResult(new_occasion=new_occasion)
