"""How the cron app form answers a jammed shelf: the default, logging it."""

from jupiter.framework.appform.cron.exception import CronExceptionHandler
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.testing.sample_app.shelf_jammed_error import ShelfJammedError


class ShelfJammedCronHandler(
    CronExceptionHandler[GlobalProperties, ServiceProperties, ShelfJammedError]
):
    """Log a jammed shelf."""
