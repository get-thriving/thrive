"""A Google OAuth client that answers from what the test told it. See ADR 0027."""

from jupiter.core.auth.sub.google.oauth_client import (
    GoogleOauthClient,
    GoogleRefreshTokenRevokedError,
)
from jupiter.core.auth.sub.google.refresh_token_encrypted import (
    GoogleRefreshTokenEncrypted,
)
from jupiter.core.auth.sub.google.user_info import GoogleUserInfo
from jupiter.core.auth.testing.oauth_keys import FAKE_CLIENT_SECRET, REFRESH_TOKEN_KEY
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.testing.world import realm_codec_registry


class FakeGoogleOauthClient(GoogleOauthClient):
    """Exchanges codes for the user info it was given, without asking Google.

    The authorisation URL is the real one: it is built without a request. A
    refresh token is looked up by its plain text in `profiles`, and one in
    `revoked` is turned down as Google would.
    """

    user_info: GoogleUserInfo | None
    profiles: dict[str, GoogleUserInfo]
    revoked: set[str]
    codes: list[tuple[str, SystemUrl | None]]
    synced: list[str]

    def __init__(self, user_info: GoogleUserInfo | None = None) -> None:
        """Constructor."""
        super().__init__(
            client_id="client-id.apps.googleusercontent.com",
            client_secret=FAKE_CLIENT_SECRET,
            refresh_token_encryption_key=REFRESH_TOKEN_KEY,
            realm_codec_registry=realm_codec_registry(),
        )
        self.user_info = user_info
        self.profiles = {}
        self.revoked = set()
        self.codes = []
        self.synced = []

    async def get_user_info(self, code: str, callback_uri: SystemUrl) -> GoogleUserInfo:
        """The user info the test set, for any code."""
        self.codes.append((code, callback_uri))
        return self._the_user_info()

    async def get_user_info_from_native_code(self, code: str) -> GoogleUserInfo:
        """The user info the test set, for any code from the app."""
        self.codes.append((code, None))
        return self._the_user_info()

    async def sync_user_info_from_refresh_token(
        self, refresh_token: GoogleRefreshTokenEncrypted
    ) -> GoogleUserInfo:
        """The profile for the token, unless the user revoked it."""
        plain = refresh_token.to_plain(REFRESH_TOKEN_KEY).token_raw
        self.synced.append(plain)
        if plain in self.revoked:
            raise GoogleRefreshTokenRevokedError("The token was revoked")
        return self.profiles[plain]

    def _the_user_info(self) -> GoogleUserInfo:
        if self.user_info is None:
            raise Exception("The test did not say who signs in with Google")
        return self.user_info
