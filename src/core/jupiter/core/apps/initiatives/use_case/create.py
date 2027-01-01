"""The command for creating an initiative."""

from jupiter.core.apps.initiatives.collection import InitiativeCollection
from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.apps.initiatives.name import InitiativeName
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect, AspectRepository
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterCreateCrownEntityArgs,
    JupiterCreateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_id import EntityId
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
class InitiativeCreateArgs(JupiterCreateCrownEntityArgs):
    """Initiative create args."""

    name: InitiativeName
    is_key: bool
    start_date: InitiativeDate
    end_date: InitiativeDate
    aspect_ref_id: EntityId | None
    chapter_ref_id: EntityId | None
    goal_ref_id: EntityId | None


@use_case_result
class InitiativeCreateResult(UseCaseResultBase):
    """Initiative create result."""

    new_initiative: Initiative


@mutation_use_case(WorkspaceFeature.INITIATIVES)
class InitiativeCreateUseCase(
    JupiterCreateCrownEntityUseCase[InitiativeCreateArgs, InitiativeCreateResult]
):
    """The command for creating an initiative."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: InitiativeCreateArgs,
    ) -> InitiativeCreateResult:
        """Execute the command's action."""
        workspace = context.workspace

        if not workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN) and (
            args.aspect_ref_id is not None
            or args.chapter_ref_id is not None
            or args.goal_ref_id is not None
        ):
            raise UnavailableForContextError(WorkspaceFeature.LIFE_PLAN)

        if args.aspect_ref_id is None:
            life_plan = await uow.get_for(LifePlan).load_by_parent(workspace.ref_id)
            aspect = await uow.get(AspectRepository).load_root_aspect(life_plan.ref_id)
        else:
            aspect = await self.load_entity(
                uow, context.user.ref_id, Aspect, args.aspect_ref_id
            )

        if args.chapter_ref_id is not None:
            chapter = await self.load_entity(
                uow, context.user.ref_id, Chapter, args.chapter_ref_id
            )
            if chapter.aspect_ref_id != aspect.ref_id:
                raise InputValidationError(
                    f"Chapter does not belong to aspect '{aspect.name}'"
                )

        if args.goal_ref_id is not None:
            goal = await self.load_entity(
                uow, context.user.ref_id, Goal, args.goal_ref_id
            )
            if goal.aspect_ref_id != aspect.ref_id:
                raise InputValidationError(
                    f"Goal does not belong to aspect '{aspect.name}'"
                )

        initiative_collection = await uow.get_for(InitiativeCollection).load_by_parent(
            workspace.ref_id
        )

        new_initiative = await self.create_entity(
            context.domain_context,
            uow,
            progress_reporter,
            context.user.ref_id,
            Initiative.new_initiative(
                context.domain_context,
                initiative_collection_ref_id=initiative_collection.ref_id,
                aspect_ref_id=aspect.ref_id,
                chapter_ref_id=args.chapter_ref_id,
                goal_ref_id=args.goal_ref_id,
                name=args.name,
                is_key=args.is_key,
                start_date=args.start_date,
                end_date=args.end_date,
            ),
        )

        return InitiativeCreateResult(new_initiative=new_initiative)
