"""How the Web API answers a jammed shelf."""

from jupiter.framework.appform.webapi.exception import (
    WebApiError,
    WebApiExceptionHandler,
)
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.testing.sample_app.shelf_jammed_error import ShelfJammedError


class ShelfJammedWebApiHandler(
    WebApiExceptionHandler[GlobalProperties, ServiceProperties, ShelfJammedError]
):
    """A jammed shelf is a conflict."""

    @staticmethod
    def get_status_code() -> int:
        """Conflict."""
        return 409

    def get_detail(self, exception: ShelfJammedError) -> WebApiError:
        """Say which shelf."""
        return WebApiError.simple("The shelf is jammed", str(exception))
