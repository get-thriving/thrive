"""What it takes to send nudges, from the environment."""

import os
from dataclasses import dataclass, field

from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.env import Env
from jupiter.core.notifications.impl.apple_push_key import ApplePushKey
from jupiter.core.notifications.impl.firebase_account import FirebaseAccount


@dataclass(frozen=True)
class NotificationSenderProperties:
    """What it takes to send nudges: nothing at all where they are off.

    Browsers are always sent to. The phones are once their keys are there, so that a
    channel can be added when it is ready.
    """

    # Empty where they are off. A secret, so kept out of reprs and logs.
    web_push_private_key: str = field(repr=False)
    # Where a push service can find us, when something is wrong with what we send.
    web_push_contact: str
    apple_push_key: ApplePushKey | None = None
    # The app that Apple is to hand the nudge to.
    apple_bundle_id: str = ""
    # Whether to use the service of Apple that knows the apps we build ourselves.
    apple_is_sandbox: bool = False
    firebase_account: FirebaseAccount | None = None

    @staticmethod
    def from_env(
        notifications_backend: JupiterNotificationsBackend, env: Env
    ) -> "NotificationSenderProperties":
        """Read them, and refuse to start without the key where notifications are on."""
        contact = os.getenv("HOSTED_GLOBAL_LANDING_URL", "").strip()
        if notifications_backend == JupiterNotificationsBackend.NOOP:
            return NotificationSenderProperties("", contact)
        raw_key = os.getenv("WEB_PUSH_PRIVATE_KEY", "").strip()
        if raw_key == "":
            raise Exception("WEB_PUSH_PRIVATE_KEY is required when NOTIFICATIONS=push")
        raw_firebase_account = os.getenv("FIREBASE_SERVICE_ACCOUNT", "").strip()
        return NotificationSenderProperties(
            web_push_private_key=raw_key,
            web_push_contact=contact,
            apple_push_key=NotificationSenderProperties._apple_push_key_from_env(),
            apple_bundle_id=os.getenv("BUNDLE_ID", "").strip(),
            apple_is_sandbox=env == Env.LOCAL,
            firebase_account=(
                FirebaseAccount.from_json(raw_firebase_account)
                if raw_firebase_account
                else None
            ),
        )

    @staticmethod
    def _apple_push_key_from_env() -> ApplePushKey | None:
        key_id = os.getenv("APPLE_PUSH_KEY_ID", "").strip()
        raw_pem = os.getenv("APPLE_PUSH_PRIVATE_KEY", "").strip()
        if key_id == "" and raw_pem == "":
            return None
        team_id = os.getenv("APPLE_TEAM_ID", "").strip()
        if "" in (key_id, raw_pem, team_id):
            raise Exception(
                "APPLE_PUSH_KEY_ID, APPLE_PUSH_PRIVATE_KEY and APPLE_TEAM_ID go together"
            )
        return ApplePushKey.from_pem(team_id, key_id, raw_pem)
