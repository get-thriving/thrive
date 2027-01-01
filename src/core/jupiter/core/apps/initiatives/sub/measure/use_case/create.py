"""The command for putting something in an initiative."""

from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.service.load_subjects import (
    INITIATIVE_SUBJECT_TYPES,
)
from jupiter.core.apps.initiatives.sub.measure.subject import (
    INITIATIVE_SUBJECT_KINDS,
    check_subject,
)
from jupiter.core.apps.initiatives.sub.measure.target.one_of import (
    OneOfInitiativeTarget,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterCreateCrownEntityArgs,
    JupiterCreateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import UnavailableForContextError, mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class InitiativeMeasureCreateArgs(JupiterCreateCrownEntityArgs):
    """Initiative measure create args.

    Without a role it gets the one its kind has a bias for.
    """

    initiative_ref_id: EntityId
    role: InitiativeMeasureRole | None
    subject: EntityLink
    target: OneOfInitiativeTarget


@use_case_result
class InitiativeMeasureCreateResult(UseCaseResultBase):
    """Initiative measure create result."""

    new_measure: InitiativeMeasure


@mutation_use_case(WorkspaceFeature.INITIATIVES)
class InitiativeMeasureCreateUseCase(
    JupiterCreateCrownEntityUseCase[
        InitiativeMeasureCreateArgs, InitiativeMeasureCreateResult
    ]
):
    """The command for putting something in an initiative.

    It can be anything the user can read, as the initiative only looks at it.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: InitiativeMeasureCreateArgs,
    ) -> InitiativeMeasureCreateResult:
        """Execute the command's action."""
        initiative = await self.load_entity(
            uow, context.user.ref_id, Initiative, args.initiative_ref_id
        )
        check_subject(args.subject, args.target)
        kind = INITIATIVE_SUBJECT_KINDS[args.subject.the_type]
        if not context.workspace.is_feature_available(kind.feature):
            raise UnavailableForContextError(kind.feature)
        subject = await self.load_entity(
            uow,
            context.user.ref_id,
            INITIATIVE_SUBJECT_TYPES[args.subject.the_type],
            args.subject.ref_id,
            minimum_access_level=AccessLevel.READER,
        )
        args.target.check_within(
            initiative.start_date.first_day, initiative.end_date.last_day
        )
        if await uow.get_for(InitiativeMeasure).find_all_generic(
            parent_ref_id=initiative.ref_id, subject=args.subject
        ):
            raise InputValidationError(f"{subject.name} is already in the initiative")

        new_measure = await self.create_entity(
            context.domain_context,
            uow,
            progress_reporter,
            context.user.ref_id,
            InitiativeMeasure.new_measure(
                context.domain_context,
                initiative_ref_id=initiative.ref_id,
                role=args.role or kind.bias,
                subject=args.subject,
                target=args.target,
            ),
        )
        return InitiativeMeasureCreateResult(new_measure=new_measure)
