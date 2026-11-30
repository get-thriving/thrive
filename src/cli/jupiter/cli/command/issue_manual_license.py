"""Command for making a license file by hand, to try uploading it."""

from jupiter.cli.config import JupiterLoggedInReadonlyCommand
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.test_helper.use_case.issue_manual_license import (
    IssueManualLicenseResult,
    IssueManualLicenseUseCase,
)
from rich.console import Console


class IssueManualLicense(
    JupiterLoggedInReadonlyCommand[IssueManualLicenseUseCase, IssueManualLicenseResult]
):
    """Command for making a license file by hand, to try uploading it."""

    def _render_result(
        self,
        console: Console,
        context: JupiterLoggedInReadonlyContext,
        result: IssueManualLicenseResult,
    ) -> None:
        # Just the file's content on one line, so that it can go to a file as it is.
        console.print(str(result.token), soft_wrap=True, markup=False, highlight=False)
