"""The command for updating an initiative."""

from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.apps.initiatives.name import InitiativeName
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.status import InitiativeStatus
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.service.load_subjects import (
    LoadInitiativeSubjectsService,
)
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterUpdateCrownEntityArgs,
    JupiterUpdateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError, mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class InitiativeUpdateArgs(JupiterUpdateCrownEntityArgs):
    """Initiative update args."""

    ref_id: EntityId
    name: UpdateAction[InitiativeName]
    status: UpdateAction[InitiativeStatus]
    aspect_ref_id: UpdateAction[EntityId]
    chapter_ref_id: UpdateAction[EntityId | None]
    goal_ref_id: UpdateAction[EntityId | None]
    is_key: UpdateAction[bool]
    start_date: UpdateAction[InitiativeDate]
    end_date: UpdateAction[InitiativeDate]


@use_case_result
class InitiativeUpdateResult(UseCaseResultBase):
    """Initiative update result."""

    updated_initiative: Initiative


@mutation_use_case(WorkspaceFeature.INITIATIVES)
class InitiativeUpdateUseCase(
    JupiterUpdateCrownEntityUseCase[InitiativeUpdateArgs, InitiativeUpdateResult]
):
    """The command for updating an initiative."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: InitiativeUpdateArgs,
    ) -> InitiativeUpdateResult:
        """Execute the command's action."""
        initiative = await self.load_entity(
            uow, context.user.ref_id, Initiative, args.ref_id
        )

        # It can be taken out of a chapter or goal without a life plan, but not
        # moved in one.
        if not context.workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN) and (
            args.aspect_ref_id.should_change
            or args.chapter_ref_id.or_else(None) is not None
            or args.goal_ref_id.or_else(None) is not None
        ):
            raise UnavailableForContextError(WorkspaceFeature.LIFE_PLAN)

        new_aspect_ref_id = args.aspect_ref_id.or_else(initiative.aspect_ref_id)
        new_chapter_ref_id = args.chapter_ref_id.or_else(initiative.chapter_ref_id)
        new_goal_ref_id = args.goal_ref_id.or_else(initiative.goal_ref_id)
        aspect_changing = new_aspect_ref_id != initiative.aspect_ref_id
        # A chapter or goal that is kept must still be of the aspect it moves to.
        check_chapter = new_chapter_ref_id is not None and (
            aspect_changing or new_chapter_ref_id != initiative.chapter_ref_id
        )
        check_goal = new_goal_ref_id is not None and (
            aspect_changing or new_goal_ref_id != initiative.goal_ref_id
        )

        if aspect_changing or check_chapter or check_goal:
            aspect = await self.load_entity(
                uow, context.user.ref_id, Aspect, new_aspect_ref_id
            )
            await self.check_in_same_workspace(uow, initiative, aspect)

            if check_chapter and new_chapter_ref_id is not None:
                chapter = await self.load_entity(
                    uow, context.user.ref_id, Chapter, new_chapter_ref_id
                )
                if chapter.aspect_ref_id != aspect.ref_id:
                    raise InputValidationError(
                        f"Chapter does not belong to aspect '{aspect.name}'"
                    )

            if check_goal and new_goal_ref_id is not None:
                goal = await self.load_entity(
                    uow, context.user.ref_id, Goal, new_goal_ref_id
                )
                if goal.aspect_ref_id != aspect.ref_id:
                    raise InputValidationError(
                        f"Goal does not belong to aspect '{aspect.name}'"
                    )

        initiative = initiative.update(
            context.domain_context,
            name=args.name,
            status=args.status,
            aspect_ref_id=args.aspect_ref_id,
            chapter_ref_id=args.chapter_ref_id,
            goal_ref_id=args.goal_ref_id,
            is_key=args.is_key,
            start_date=args.start_date,
            end_date=args.end_date,
        )
        if args.start_date.should_change or args.end_date.should_change:
            await self._check_targets_still_fit(uow, context.user.ref_id, initiative)
        initiative = await uow.get_for(Initiative).save(initiative)
        await progress_reporter.mark_updated(initiative)

        return InitiativeUpdateResult(updated_initiative=initiative)

    async def _check_targets_still_fit(
        self, uow: DomainUnitOfWork, user_ref_id: EntityId, initiative: Initiative
    ) -> None:
        """Refuse to leave the date of a target outside of the initiative."""
        in_the_way: list[InitiativeMeasure] = []
        for measure in await uow.get_for(InitiativeMeasure).find_all_generic(
            parent_ref_id=initiative.ref_id
        ):
            try:
                measure.target.check_within(
                    initiative.start_date.first_day, initiative.end_date.last_day
                )
            except InputValidationError:
                in_the_way.append(measure)
        if not in_the_way:
            return

        subjects = await LoadInitiativeSubjectsService().do_it(
            uow, user_ref_id, in_the_way
        )
        names = [
            (
                str(subjects[measure.subject].name)
                if measure.subject in subjects
                else "something you can no longer see"
            )
            for measure in in_the_way
        ]
        raise InputValidationError(
            "The dates of these targets would be outside of the initiative, "
            f"so change them first: {', '.join(names)}"
        )
