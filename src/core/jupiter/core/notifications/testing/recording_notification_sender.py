"""A notification sender that keeps what it was asked to send, for tests to read."""

from dataclasses import dataclass, field

from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.notification_sender import NotificationSender
from jupiter.core.notifications.push_address import PushAddress
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.push_channel import PushChannel

A_WEB_PUSH_PUBLIC_KEY = "the-public-key-of-the-tests"


@dataclass
class RecordingNotificationSender(NotificationSender):
    """Sends nothing, keeps everything, and answers what it is told to."""

    sent: list[tuple[PushAddress, Notification]] = field(default_factory=list)
    # What to answer to the next pushes, in order. After those, all are sent. An
    # exception is raised rather than answered.
    answers: list[PushAnswer | Exception] = field(default_factory=list)

    @property
    def channels(self) -> list[PushChannel]:
        """All of them."""
        return list(PushChannel)

    @property
    def web_push_public_key(self) -> str | None:
        """A key that nobody has the private half of."""
        return A_WEB_PUSH_PUBLIC_KEY

    @property
    def titles(self) -> list[str]:
        """The titles of what was sent, oldest first."""
        return [notification.title for _, notification in self.sent]

    async def send(
        self, address: PushAddress, notification: Notification
    ) -> PushAnswer:
        """Keep the nudge."""
        self.sent.append((address, notification))
        answer = self.answers.pop(0) if self.answers else PushAnswer.SENT
        if isinstance(answer, Exception):
            raise answer
        return answer
