"""Tests that Thrive's own log lines hold no personal content (ADR 0026).

Sentry Logs gets the log lines of Thrive's code, and a message is free text that
no scrubber can clean. What keeps it clean is what the code puts in it: ids,
counts and names of use cases, never an email, or the name of a workspace or of an
entity, which a person typed. These read the source and fail at a log call that
formats one, so a line added later cannot send it.

This is a net for the mistakes that were made, not a proof: a title can reach a
message by a path it cannot see. A line that must print content belongs to a
logger in ``LOGGERS_WITHOUT_SENTRY_LOGS`` (in ``jupiter_sentry_telemetry.py``).
"""

import ast
from pathlib import Path
from typing import Final

from jupiter.core.infra.telemetry.sentry.jupiter_sentry_telemetry import (
    LOGGERS_WITHOUT_SENTRY_LOGS,
)
from jupiter.framework.telemetry.sentry.sentry import (
    FRAMEWORK_LOGGERS_WITHOUT_SENTRY_LOGS,
)

# The framework's loggers and Thrive's, which are the ones Sentry Logs skips.
_QUIET_LOGGERS: Final[tuple[str, ...]] = (
    *FRAMEWORK_LOGGERS_WITHOUT_SENTRY_LOGS,
    *LOGGERS_WITHOUT_SENTRY_LOGS,
)
_ROOT: Final[Path] = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "render.yaml").exists()
)
_LEVELS: Final[frozenset[str]] = frozenset(
    {"debug", "info", "warning", "error", "critical", "exception"}
)
_LOGGER_NAMES: Final[frozenset[str]] = frozenset({"logger", "_logger", "log"})
# What a person typed, as it is called on the objects that hold it.
_EMAIL_NAMES: Final[frozenset[str]] = frozenset({"email_address", "from_email"})
_CONTENT_OWNERS: Final[frozenset[str]] = frozenset({"workspace", "user", "entity"})


def _sources() -> list[tuple[str, Path]]:
    """The module name and the path of every non-test module of Thrive."""
    found: list[tuple[str, Path]] = []
    for path in (_ROOT / "src").rglob("*.py"):
        parts = path.relative_to(_ROOT).parts
        if (
            "jupiter" not in parts
            or path.name.endswith(".test.py")
            or any(part in {"node_modules", ".venv", "gen"} for part in parts)
        ):
            continue
        module = ".".join(parts[parts.index("jupiter") :]).removesuffix(".py")
        found.append((module, path))
    return found


def _is_log_call(node: ast.AST) -> ast.Call | None:
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in _LEVELS
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id.lower() in _LOGGER_NAMES
    ):
        return node
    return None


def _content_in(argument: ast.expr) -> str | None:
    """What an argument of a log call formats that is a person's, if it does."""
    for node in ast.walk(argument):
        if isinstance(node, ast.Attribute):
            if node.attr in _EMAIL_NAMES:
                return ast.unparse(node)
            if (
                node.attr == "name"
                and isinstance(node.value, ast.Name)
                and node.value.id in _CONTENT_OWNERS
            ):
                return ast.unparse(node)
        if isinstance(node, ast.Name) and node.id in _EMAIL_NAMES:
            return node.id
    return None


def test_no_log_line_formats_an_email_or_the_name_of_what_a_person_made() -> None:
    offences: list[str] = []
    for module, path in _sources():
        if module.startswith(_QUIET_LOGGERS):
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            call = _is_log_call(node)
            if call is None:
                continue
            for argument in call.args[1:]:
                content = _content_in(argument)
                if content is not None:
                    offences.append(
                        f"{path.relative_to(_ROOT)}:{call.lineno}: {content}"
                    )

    assert offences == [], (
        "These log lines hold what a person typed, and reach Sentry Logs; log the "
        "ref id instead:\n" + "\n".join(offences)
    )


def test_every_logger_kept_out_of_sentry_logs_is_a_logger_that_exists() -> None:
    """A renamed module would quietly put its lines back in."""
    modules = [module for module, _ in _sources()]

    for prefix in _QUIET_LOGGERS:
        assert any(module.startswith(prefix) for module in modules), prefix
