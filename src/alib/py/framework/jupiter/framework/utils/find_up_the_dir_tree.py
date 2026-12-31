"""Find a file in a directory or the nearest of its parents that has it."""

import os
from pathlib import Path


def find_up_the_dir_tree(start: Path, partial_path: str | Path) -> Path:
    """The file at `partial_path` in `start`, or in the nearest parent that has one.

    The path is relative to the current directory, as `start` is taken to be.
    """
    last_here = None
    right_here = Path(os.path.relpath(start))
    while last_here != right_here:
        config_file = right_here / partial_path
        if config_file.exists():
            return config_file
        last_here = right_here
        right_here = right_here.parent
    raise Exception(f"Critical error - missing config file {partial_path}")
