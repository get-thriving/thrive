"""A nudge, as it is sent to a device."""

from jupiter.core.common.url_path import UrlPath
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class Notification(CompositeValue):
    """A nudge, as it is sent to a device."""

    title: str
    text: str
    # The page a click on it opens: a path within Thrive, and never a URL.
    path: UrlPath
    # Past this, a device that was off or offline doesn't get it anymore.
    expires_at: Timestamp
