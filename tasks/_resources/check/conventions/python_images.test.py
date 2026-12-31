"""Tests that the Python images run the code they were built from.

uv caches the wheel it builds of a workspace package by its ``pyproject.toml``
and not by its code, and the image builds keep that cache from one to the next.
Left alone, an image got the entrypoint of one version and the core of an older
one, and either did not start or, worse, did. These read the Dockerfiles and
check that the packages whose code is copied in are always built again.
"""

import re
from pathlib import Path
from typing import Final

_ROOT: Final[Path] = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "render.yaml").exists()
)
_PACKAGE_BY_SOURCE: Final[dict[str, str]] = {
    "src/alib/py/framework/jupiter": "jupiter-framework",
    "src/core/jupiter": "jupiter-core",
    "gen/py/webapi-client/jupiter_webapi_client": "jupiter-webapi-client",
}


def _dockerfiles() -> list[Path]:
    """The Dockerfiles of the services and the one of the local images."""
    return sorted(
        [
            *(_ROOT / "src").glob("*/Dockerfile"),
            *(_ROOT / "src" / "webapi").glob("*/Dockerfile"),
            *(_ROOT / "infra" / "docker").glob("*Dockerfile"),
        ]
    )


def _stale_packages(dockerfile: str) -> tuple[int, set[str]]:
    """How many package sources are copied, and which are installed without a rebuild."""
    copied = 0
    pending: set[str] = set()
    stale: set[str] = set()
    for instruction in dockerfile.replace("\\\n", " ").splitlines():
        copy = re.match(r"COPY (\S+) ", instruction)
        if copy is not None and copy.group(1) in _PACKAGE_BY_SOURCE:
            copied += 1
            pending.add(_PACKAGE_BY_SOURCE[copy.group(1)])
        elif instruction.startswith("RUN ") and "uv sync" in instruction:
            rebuilt = set(re.findall(r"--reinstall-package (\S+)", instruction))
            stale |= pending - rebuilt
            pending = set()
    return copied, stale | pending


def test_every_copied_package_is_built_again() -> None:
    """The install after a package's code is copied never takes a cached wheel."""
    checked = 0
    for path in _dockerfiles():
        copied, stale = _stale_packages(path.read_text())
        name = path.relative_to(_ROOT)
        assert not stale, f"{name} may install an old build of {sorted(stale)}"
        checked += 1 if copied else 0

    # A guard against passing for want of anything to look at: the WebAPI, its
    # crons, the API, the MCP, the webhooks, the CLI and the local images.
    assert checked >= 19


def test_an_install_without_a_rebuild_is_found() -> None:
    """The check above does fail on what went wrong."""
    dockerfile = (
        "COPY src/core/jupiter src/core/jupiter\n"
        "RUN --mount=type=cache,id=uv \\\n"
        "    uv sync --frozen --no-editable --package jupiter-api\n"
    )

    assert _stale_packages(dockerfile) == (1, {"jupiter-core"})
