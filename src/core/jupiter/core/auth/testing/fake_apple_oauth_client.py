"""An Apple OAuth client that answers from what the test told it. See ADR 0027."""

from jupiter.core.auth.sub.apple.oauth_client import (
    AppleOauthClient,
    AppleRefreshTokenRevokedError,
)
from jupiter.core.auth.sub.apple.refresh_token_encrypted import (
    AppleRefreshTokenEncrypted,
)
from jupiter.core.auth.sub.apple.refresh_token_plain import AppleRefreshTokenPlain
from jupiter.core.auth.sub.apple.user_info import AppleUserInfo
from jupiter.core.auth.testing.oauth_keys import (
    FAKE_APPLE_PRIVATE_KEY,
    REFRESH_TOKEN_KEY,
)
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.testing.world import realm_codec_registry


class FakeAppleOauthClient(AppleOauthClient):
    """Exchanges codes for the user info it was given, without asking Apple.

    The authorisation URL is the real one: it is built without a request. A
    refresh token is checked by its plain text: one in `rotations` comes back
    as the token named there (or none, when Apple keeps it), one in `revoked`
    is turned down as Apple would, and one in `broken` fails as when Apple
    can't be reached (to check it, or to revoke it). A revoked token is noted
    in `revoked_at_apple`.
    """

    user_info: AppleUserInfo | None
    rotations: dict[str, str | None]
    revoked: set[str]
    broken: set[str]
    codes: list[tuple[str, SystemUrl | None, str | None]]
    validated: list[str]
    revoked_at_apple: list[str]

    def __init__(self, user_info: AppleUserInfo | None = None) -> None:
        """Constructor."""
        super().__init__(
            team_id="TEAM123456",
            key_id="KEY1234567",
            services_id="com.example.thrive.web",
            private_key_pem=FAKE_APPLE_PRIVATE_KEY,
            refresh_token_encryption_key=REFRESH_TOKEN_KEY,
            realm_codec_registry=realm_codec_registry(),
            native_client_id="com.example.thrive",
        )
        self.user_info = user_info
        self.rotations = {}
        self.revoked = set()
        self.broken = set()
        self.codes = []
        self.validated = []
        self.revoked_at_apple = []

    async def get_user_info(
        self, code: str, callback_uri: SystemUrl, user_json: str | None
    ) -> AppleUserInfo:
        """The user info the test set, for any code."""
        self.codes.append((code, callback_uri, user_json))
        return self._the_user_info()

    async def get_user_info_from_native_code(
        self, code: str, user_json: str | None
    ) -> AppleUserInfo:
        """The user info the test set, for any code from the app."""
        self.codes.append((code, None, user_json))
        return self._the_user_info()

    async def validate_refresh_token(
        self, refresh_token: AppleRefreshTokenEncrypted
    ) -> AppleRefreshTokenEncrypted | None:
        """The rotated token, if any, unless the user revoked it."""
        plain = refresh_token.to_plain(REFRESH_TOKEN_KEY).token_raw
        self.validated.append(plain)
        if plain in self.revoked:
            raise AppleRefreshTokenRevokedError("The token was revoked")
        if plain in self.broken:
            raise ConnectionError("Apple could not be reached")
        rotated = self.rotations.get(plain)
        if rotated is None:
            return None
        return AppleRefreshTokenEncrypted.from_plain(
            AppleRefreshTokenPlain(rotated), REFRESH_TOKEN_KEY
        )

    async def revoke_refresh_token(
        self, refresh_token: AppleRefreshTokenEncrypted
    ) -> None:
        """Note the token as revoked, unless Apple can't be reached for it."""
        plain = refresh_token.to_plain(REFRESH_TOKEN_KEY).token_raw
        if plain in self.broken:
            raise ConnectionError("Apple could not be reached")
        self.revoked_at_apple.append(plain)

    def _the_user_info(self) -> AppleUserInfo:
        if self.user_info is None:
            raise Exception("The test did not say who signs in with Apple")
        return self.user_info
