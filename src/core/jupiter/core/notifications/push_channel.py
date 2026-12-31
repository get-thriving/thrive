"""The way a push reaches a device."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class PushChannel(EnumValue):
    """The way a push reaches a device."""

    # The push service of the browser, for a browser or an installed web app.
    WEB_PUSH = "web-push"
    # Apple's own (APNs), for our iPhone and iPad app.
    APPLE = "apple"
    # Google's (FCM), for our Android app.
    FIREBASE = "firebase"
