"""The command for loading the current user."""

from jupiter.core.common.sub.images.sub.image.image_url import ImageUrl
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.core.features import UserFeature
from jupiter.core.gamification.service.score_history import (
    ScoreHistoryService,
)
from jupiter.core.gamification.service.score_overview import (
    ScoreOverviewService,
)
from jupiter.core.gamification.service.streak_history import StreakHistoryService
from jupiter.core.gamification.service.streak_overview import StreakOverviewService
from jupiter.core.gamification.user_score_history import (
    UserScoreHistory,
)
from jupiter.core.gamification.user_score_overview import (
    UserScoreOverview,
)
from jupiter.core.gamification.user_streak_history import UserStreakHistory
from jupiter.core.gamification.user_streak_overview import UserStreakOverview
from jupiter.core.users.root import User
from jupiter.core.users.service.load_user_avatar_url import LoadUserAvatarUrlService
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import (
    readonly_use_case,
)
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class UserLoadArgs(UseCaseArgsBase):
    """User find args."""


@use_case_result
class UserLoadResult(UseCaseResultBase):
    """User find result."""

    user: User
    user_avatar_url: ImageUrl
    user_score_overview: UserScoreOverview | None
    user_score_history: UserScoreHistory | None
    user_streak_overview: UserStreakOverview | None
    user_streak_history: UserStreakHistory | None


@readonly_use_case()
class UserLoadUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[UserLoadArgs, UserLoadResult]
):
    """The command for loading the current user."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: UserLoadArgs,
    ) -> UserLoadResult:
        """Execute the command's action."""
        score_overview = None
        score_history = None
        streak_overview = None
        streak_history = None
        if context.user.is_feature_available(UserFeature.GAMIFICATION):
            score_overview = await ScoreOverviewService().do_it(
                uow, context.user, self._time_provider.get_current_time()
            )
            score_history = await ScoreHistoryService().do_it(
                uow, context.user, self._time_provider.get_current_time()
            )
            streak_overview = await StreakOverviewService().do_it(
                uow,
                context.user,
                context.workspace,
                self._time_provider.get_current_time(),
            )
            streak_history = await StreakHistoryService().do_it(
                uow,
                context.user,
                context.workspace,
                self._time_provider.get_current_time(),
            )
        user_avatar_url = await LoadUserAvatarUrlService(self._ports.image_store).do_it(
            uow, context.user
        )
        return UserLoadResult(
            user=context.user,
            user_avatar_url=user_avatar_url,
            user_score_overview=score_overview,
            user_score_history=score_history,
            user_streak_overview=streak_overview,
            user_streak_history=streak_history,
        )
