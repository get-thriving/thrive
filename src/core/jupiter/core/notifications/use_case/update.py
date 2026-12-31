"""Use case for changing which nudges the user gets, and when."""

from jupiter.core.app import AppCore
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterTransactionalLoggedInMutationUseCase,
)
from jupiter.core.notifications.notification_settings import NotificationSettings
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class NotificationSettingsUpdateArgs(UseCaseArgsBase):
    """NotificationSettingsUpdate args."""

    wants_habits_of_the_day: UpdateAction[bool]
    wants_streak_last_call: UpdateAction[bool]
    habits_of_the_day_time: UpdateAction[TimeInDay]
    streak_last_call_time: UpdateAction[TimeInDay]


@mutation_use_case(
    only_for_component=[AppCore.WEBUI],
    only_for_globally=[JupiterNotificationsBackend.PUSH],
)
class NotificationSettingsUpdateUseCase(
    JupiterTransactionalLoggedInMutationUseCase[NotificationSettingsUpdateArgs, None]
):
    """Use case for changing which nudges the user gets and when, on all their devices."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: NotificationSettingsUpdateArgs,
    ) -> None:
        """Execute the command's action."""
        settings = await uow.get_for(NotificationSettings).load_by_parent(
            context.user.ref_id
        )
        await uow.get_for(NotificationSettings).save(
            settings.update(
                context.domain_context,
                wants_habits_of_the_day=args.wants_habits_of_the_day,
                wants_streak_last_call=args.wants_streak_last_call,
                habits_of_the_day_time=args.habits_of_the_day_time,
                streak_last_call_time=args.streak_last_call_time,
            )
        )
