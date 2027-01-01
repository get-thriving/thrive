"""The command for changing an outcome or an effort of an initiative."""

from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.target.one_of import (
    OneOfInitiativeTarget,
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
class InitiativeMeasureUpdateArgs(JupiterUpdateCrownEntityArgs):
    """Initiative measure update args."""

    ref_id: EntityId
    role: UpdateAction[InitiativeMeasureRole]
    target: UpdateAction[OneOfInitiativeTarget]


@use_case_result
class InitiativeMeasureUpdateResult(UseCaseResultBase):
    """Initiative measure update result."""

    updated_measure: InitiativeMeasure


@mutation_use_case(WorkspaceFeature.INITIATIVES)
class InitiativeMeasureUpdateUseCase(
    JupiterUpdateCrownEntityUseCase[
        InitiativeMeasureUpdateArgs, InitiativeMeasureUpdateResult
    ]
):
    """The command for changing the role or the target of an outcome or an effort."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: InitiativeMeasureUpdateArgs,
    ) -> InitiativeMeasureUpdateResult:
        """Execute the command's action."""
        measure = await uow.get_for(InitiativeMeasure).load_by_id(args.ref_id)
        initiative = await self.load_entity(
            uow, context.user.ref_id, Initiative, measure.initiative.ref_id
        )

        measure = measure.update(
            context.domain_context, role=args.role, target=args.target
        )
        measure.target.check_within(
            initiative.start_date.first_day, initiative.end_date.last_day
        )
        measure = await uow.get_for(InitiativeMeasure).save(measure)
        await progress_reporter.mark_updated(measure)

        return InitiativeMeasureUpdateResult(updated_measure=measure)
