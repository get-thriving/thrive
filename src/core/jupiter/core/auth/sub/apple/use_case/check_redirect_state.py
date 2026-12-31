"""Use case for checking the state a Apple sign in came back to the ready route with."""

from jupiter.core.backend_blend import JupiterAuthProvider
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.config import (
    JupiterGuestReadonlyContext,
    JupiterGuestReadonlyUseCase,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.secure import secure_class
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class AuthAppleCheckRedirectStateArgs(UseCaseArgsBase):
    """Arguments for checking a Apple sign in state."""

    state: str


@use_case_result
class AuthAppleCheckRedirectStateResult(UseCaseResultBase):
    """Where the ready route may send the user on to."""

    callback_success_url: SystemUrl
    callback_failure_url: SystemUrl


@secure_class
class AuthAppleCheckRedirectStateUseCase(
    JupiterGuestReadonlyUseCase[
        AuthAppleCheckRedirectStateArgs, AuthAppleCheckRedirectStateResult
    ],
):
    """Check that a Apple sign in state was signed here, and read its callbacks.

    The ready route sends the user's code on to the callback in the state, so
    it follows only a state this deployment's Apple client signed. ADR 0028.
    """

    async def _execute(
        self,
        context: JupiterGuestReadonlyContext,
        args: AuthAppleCheckRedirectStateArgs,
    ) -> AuthAppleCheckRedirectStateResult:
        """Execute the command."""
        if (
            self._global_properties.auth_provider
            != JupiterAuthProvider.LOCAL_GOOGLE_APPLE
        ):
            raise InputValidationError("Apple OAuth client is not configured")
        if self._ports.apple_oauth_client is None:
            raise RuntimeError("Apple OAuth client is not configured")
        redirect_state = self._ports.apple_oauth_client.check_redirect_state(args.state)
        return AuthAppleCheckRedirectStateResult(
            callback_success_url=redirect_state.callback_success_url,
            callback_failure_url=redirect_state.callback_failure_url,
        )
