"""A nudge, as it is sent to a device."""

from dataclasses import dataclass

from jupiter.core.common.url_path import UrlPath
from jupiter.framework.base.timestamp import Timestamp


@dataclass(frozen=True)
class Notification:
    """A nudge, as it is sent to a device."""

    title: str
    text: str
    # The page a click on it opens: a path within Thrive, and never a URL.
    path: UrlPath
    # Past this, a device that was off or offline doesn't get it anymore.
    expires_at: Timestamp
