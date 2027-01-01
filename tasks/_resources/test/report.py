"""The report at the end of `mise run test`: the tests that ran, and the coverage.

It reads what the Python (pytest, coverage.py) and the TypeScript (vitest, v8) runs
left in `.build-cache/test` and prints, for the whole code base:

* the tests that ran, by test file and by package;
* the coverage of each source file, of each package and in total. Files with no
  code (an empty `__init__.py`, a module of types only) are left out;
* how far each package is from one test file per source file (ADR 0027): the
  source files with no `.test` file next to them, and the test files with no
  source file next to them. The full list goes to `one-to-one.txt`.

The Python code is held at full coverage, of lines and of branches (ADR 0027): when
the Python tests ran and a file falls short, the report names it and exits with 1.
The TypeScript code is held to a floor on the share of its lines that ran
(`TS_LINES_FLOOR`): when the TypeScript tests ran and fall below it, the report
exits with 1 too.

Coverage is given for lines, branches and functions. Lines alone flatter Python: a
module's imports and its `def` and `class` lines run as soon as it is imported, and
a test that imports every module (as the licensing gate check does) marks them all
as covered. The share of functions that ran at least once is the fairer number.

Only the standard library is used, so it runs with any Python.
"""

import argparse
import itertools
import json
import os
import re
import subprocess  # nosec B404 - runs git, with fixed arguments
import sys

# nosec B405 - the reports are written by our own test runs
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Self
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[3]

USE_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def _color(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else text


def _bold(text: str) -> str:
    return _color(text, "1")


@dataclass
class Ratio:
    """How many of something were covered, out of how many."""

    covered: int = 0
    total: int = 0

    def __iadd__(self, other: "Ratio") -> Self:
        self.covered += other.covered
        self.total += other.total
        return self

    def render(self) -> str:
        """Render as `covered/total pct%`, colored by how good it is."""
        if self.total == 0:
            return f"{'-':>15}"
        pct = 100.0 * self.covered / self.total
        text = f"{self.covered:>6}/{self.total:<6} {pct:5.1f}%"
        if pct >= 80:
            return _color(text, "32")
        if pct >= 50:
            return _color(text, "33")
        return _color(text, "31")


@dataclass
class Coverage:
    """The coverage of a file, or of a group of files."""

    lines: Ratio = field(default_factory=Ratio)
    branches: Ratio = field(default_factory=Ratio)
    functions: Ratio = field(default_factory=Ratio)

    def __iadd__(self, other: "Coverage") -> Self:
        self.lines += other.lines
        self.branches += other.branches
        self.functions += other.functions
        return self


@dataclass
class TestCounts:
    """How the tests of a file, or of a group of files, went."""

    passed: int = 0
    failed: int = 0
    skipped: int = 0

    @property
    def total(self) -> int:
        """All the tests."""
        return self.passed + self.failed + self.skipped

    def __iadd__(self, other: "TestCounts") -> Self:
        self.passed += other.passed
        self.failed += other.failed
        self.skipped += other.skipped
        return self

    def render(self) -> str:
        """Render as a row of counts."""
        failed = f"{self.failed:>7}"
        if self.failed:
            failed = _color(failed, "31")
        return f"{self.total:>7} {self.passed:>7} {failed} {self.skipped:>7}"


def package_of(path: str) -> str:
    """The package a file belongs to: `src/core`, `src/alib/py/framework`, `src/webui`..."""
    if "/jupiter/" in path:
        return path.split("/jupiter/", 1)[0]
    return "/".join(path.split("/")[:2])


def relative(path: str) -> str:
    """A path relative to the root of the repository."""
    p = Path(path)
    if p.is_absolute():
        try:
            return p.relative_to(ROOT).as_posix()
        except ValueError:
            return p.as_posix()
    return p.as_posix()


def read_junit(path: Path) -> dict[str, TestCounts]:
    """The tests of a JUnit report, by test file."""
    by_file: dict[str, TestCounts] = defaultdict(TestCounts)
    if not path.exists():
        return by_file
    tree = ElementTree.parse(
        path
    )  # nosec B314 - the reports are written by our own test runs
    for suite in tree.iter("testsuite"):
        for case in suite.iter("testcase"):
            # pytest (xunit1) names the file on each test, vitest on each suite.
            test_file = case.get("file") or suite.get("name") or "?"
            counts = by_file[relative(test_file)]
            if case.find("failure") is not None or case.find("error") is not None:
                counts.failed += 1
            elif case.find("skipped") is not None:
                counts.skipped += 1
            else:
                counts.passed += 1
    return by_file


def read_python_coverage(path: Path) -> dict[str, Coverage]:
    """The coverage of each Python file, from coverage.py's JSON report."""
    by_file: dict[str, Coverage] = {}
    if not path.exists():
        return by_file
    data = json.loads(path.read_text())
    for name, info in data["files"].items():
        summary = info["summary"]
        cov = Coverage(
            lines=Ratio(summary["covered_lines"], summary["num_statements"]),
            branches=Ratio(
                summary.get("covered_branches", 0), summary.get("num_branches", 0)
            ),
        )
        for func_name, func in info.get("functions", {}).items():
            # The empty name is the module itself, which is not a function.
            if func_name == "" or func["summary"]["num_statements"] == 0:
                continue
            cov.functions.total += 1
            if func["summary"]["covered_lines"] > 0:
                cov.functions.covered += 1
        if (cov.lines.total or cov.functions.total) and not _is_wiring(relative(name)):
            by_file[relative(name)] = cov
    return by_file


def read_ts_coverage(path: Path) -> dict[str, Coverage]:
    """The coverage of each TypeScript file, from vitest's JSON summary report."""
    by_file: dict[str, Coverage] = {}
    if not path.exists():
        return by_file
    data = json.loads(path.read_text())
    for name, info in data.items():
        if name == "total":
            continue
        cov = Coverage(
            lines=Ratio(info["lines"]["covered"], info["lines"]["total"]),
            branches=Ratio(info["branches"]["covered"], info["branches"]["total"]),
            functions=Ratio(info["functions"]["covered"], info["functions"]["total"]),
        )
        if (cov.lines.total or cov.functions.total) and not _is_wiring(relative(name)):
            by_file[relative(name)] = cov
    return by_file


def header(title: str) -> None:
    """Print the title of a section."""
    print()
    print(_bold(f"=== {title} " + "=" * max(0, 100 - len(title))))


def print_tests(tests: dict[str, dict[str, TestCounts]]) -> TestCounts:
    """Print the tests that ran, by file and by package. Return the totals."""
    header("Tests that ran")
    width = max([len(f) for by_file in tests.values() for f in by_file] + [40])
    columns = f"{'tests':>7} {'passed':>7} {'failed':>7} {'skipped':>7}"
    by_package: dict[tuple[str, str], TestCounts] = defaultdict(TestCounts)
    totals: dict[str, TestCounts] = defaultdict(TestCounts)
    for lang, by_file in tests.items():
        print()
        print(_bold(f"{lang:<{width}} {columns}"))
        if not by_file:
            print("  (did not run)")
        for name in sorted(by_file):
            print(f"{name:<{width}} {by_file[name].render()}")
            by_package[(lang, package_of(name))] += by_file[name]
            totals[lang] += by_file[name]

    header("Tests by package")
    print(_bold(f"{'package':<40} {'lang':<12} {columns}"))
    for (lang, package), counts in sorted(
        by_package.items(), key=lambda kv: kv[0][::-1]
    ):
        print(f"{package:<40} {lang:<12} {counts.render()}")
    total = TestCounts()
    for counts in totals.values():
        total += counts
    print(_bold(f"{'all':<40} {'':<12} ") + total.render())
    return total


def print_coverage(coverage: dict[str, dict[str, Coverage]], show_files: bool) -> None:
    """Print the coverage, by file, by package and in total."""
    columns = f"{'lines':>22} {'branches':>22} {'functions':>22}"

    def row(cov: Coverage) -> str:
        return f"{cov.lines.render():>22} {cov.branches.render():>22} {cov.functions.render():>22}"

    if show_files:
        header("Coverage by file")
        width = max([len(f) for by_file in coverage.values() for f in by_file] + [40])
        for lang, by_file in coverage.items():
            print()
            print(_bold(f"{lang:<{width}} {columns}"))
            if not by_file:
                print("  (did not run)")
            for name in sorted(by_file):
                print(f"{name:<{width}} {row(by_file[name])}")

    header("Coverage by package")
    by_package: dict[tuple[str, str], Coverage] = defaultdict(Coverage)
    by_lang: dict[str, Coverage] = defaultdict(Coverage)
    for lang, by_file in coverage.items():
        for name, cov in by_file.items():
            by_package[(lang, package_of(name))] += cov
            by_lang[lang] += cov
    print(_bold(f"{'package':<26} {'lang':<12} {'files':>6} {columns}"))
    files: dict[tuple[str, str], int] = defaultdict(int)
    for lang, by_file in coverage.items():
        for name in by_file:
            files[(lang, package_of(name))] += 1
    for key, cov in sorted(by_package.items(), key=lambda kv: kv[0][::-1]):
        lang, package = key
        print(f"{package:<26} {lang:<12} {files[key]:>6} {row(cov)}")

    header("Coverage of the code base")
    print(_bold(f"{'':<26} {'':<12} {'files':>6} {columns}"))
    total = Coverage()
    for lang, cov in by_lang.items():
        total += cov
        print(f"{'':<26} {lang:<12} {len(coverage[lang]):>6} {row(cov)}")
    all_files = sum(len(by_file) for by_file in coverage.values())
    print(_bold(f"{'':<26} {'all':<12} {all_files:>6} ") + row(total))


# What has to have a test file next to it (ADR 0027): the code the coverage is
# measured over (`coveragerc`, `vitest.config.ts`), less what holds no logic of
# its own to test.
_ONE_TO_ONE_SOURCES = (
    "src/alib/py/framework/jupiter/**/*.py",
    "src/core/jupiter/**/*.py",
    "src/api/jupiter/**/*.py",
    "src/cli/jupiter/**/*.py",
    "src/mcp/jupiter/**/*.py",
    "src/webhooks/jupiter/**/*.py",
    "src/webapi/srv/jupiter/**/*.py",
    "src/core/jupiter/**/*.ts",
    "src/core/jupiter/**/*.tsx",
    "src/webui/app/**/*.ts",
    "src/webui/app/**/*.tsx",
    "src/webui/public/**/*.js",
    "src/published/app/**/*.ts",
    "src/published/app/**/*.tsx",
    "src/landing/app/**/*.ts",
    "src/landing/app/**/*.tsx",
    "src/shell/lib/**/*.js",
    "src/shell/pages/**/*.js",
    "src/desktop/main.js",
    "src/desktop/src/**/*.js",
    "src/desktop/forge/**/*.js",
    "src/mobile/src/**/*.js",
)
_ONE_TO_ONE_SKIPPED = (
    "**/__init__.py",
    "**/config.py",
    "**/conftest.py",
    "**/*.d.ts",
    "**/*.config.ts",
    "**/testing/**",
)
_TEST_SUFFIXES = (".test.py", ".test.ts", ".test.tsx", ".test.js", ".test.jsx")

# A TypeScript file that declares only types compiles to nothing, and one that
# only passes on what other files export runs nothing of its own, so there is
# nothing for a test to run. It counts as a `.d.ts` does: not at all.
_TS_COMMENTS = re.compile(r"/\*.*?\*/|//[^\n]*", re.DOTALL)
_TS_TYPE_ONLY_STARTS = (
    "import type ",
    "export type ",
    "export interface ",
    "interface ",
    "type ",
    "export {",
    "export * from ",
)


def _is_type_only(path: str) -> bool:
    """Whether a `.ts` file only declares types or passes on other exports."""
    if not path.endswith(".ts"):
        return False
    body = _TS_COMMENTS.sub("", (ROOT / path).read_text(encoding="utf-8"))
    statements = [
        line
        for line in body.splitlines()
        if line.strip() and not line[0].isspace() and line[0] not in "})]|&>,;"
    ]
    return bool(statements) and all(
        line.startswith(_TS_TYPE_ONLY_STARTS) for line in statements
    )


# A file that only wires a service together and starts it (its entry point, the
# client it reaches the WebAPI with) has nothing of its own for a unit test to
# check; the integration tests run it. It says so near its top, in a line such as
# `# Wiring (ADR 0027): builds the API from its config and serves it.`, and then
# counts neither in the one-to-one report nor in the coverage.
_WIRING_MARKER = re.compile(r"^\s*(?:#|//) Wiring \(ADR 0027\): \S", re.MULTILINE)
_WIRING_HEAD_LINES = 20


def _is_wiring(path: str) -> bool:
    try:
        with (ROOT / path).open(encoding="utf-8") as source:
            head = "".join(itertools.islice(source, _WIRING_HEAD_LINES))
    except (OSError, UnicodeDecodeError):
        return False
    return _WIRING_MARKER.search(head) is not None


def _stem(path: str) -> str:
    """A path without its extension, and without `.test` for a test file."""
    for suffix in _TEST_SUFFIXES:
        if path.endswith(suffix):
            return path[: -len(suffix)]
    return path.rsplit(".", 1)[0]


def _family(path: str) -> str:
    """Python, or the JavaScript family: a test covers a source of its own kind."""
    return "py" if path.endswith(".py") else "js"


def _key(path: str) -> tuple[str, str]:
    return _stem(path), _family(path)


def _is_test(path: str) -> bool:
    return path.endswith(_TEST_SUFFIXES)


def _matches(path: str, patterns: tuple[str, ...]) -> bool:
    pure = PurePosixPath(path)
    return any(pure.full_match(pattern) for pattern in patterns)


def read_one_to_one() -> tuple[dict[str, tuple[int, int]], list[str], list[str]]:
    """Per package, the source files and those with a test. Then what lacks one.

    Returns the counts by package, the source files with no test file, and the
    test files with no source file.
    """
    listed = subprocess.run(  # nosec B603 B607 - git, with fixed arguments
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    files = [f for f in listed if (ROOT / f).is_file()]
    # Every unit test, wherever it is, so the ones in a `tests/` folder show.
    tests = {f for f in files if _is_test(f) and f.startswith("src/")}
    tested_keys = {_key(f) for f in tests}
    all_keys = {_key(f) for f in files if not _is_test(f)}
    sources = [
        f
        for f in files
        if not _is_test(f)
        and _matches(f, _ONE_TO_ONE_SOURCES)
        and not _matches(f, _ONE_TO_ONE_SKIPPED)
        and not _is_type_only(f)
        and not _is_wiring(f)
    ]
    counts: dict[str, tuple[int, int]] = {}
    untested = []
    for source in sources:
        total, tested = counts.get(package_of(source), (0, 0))
        has_test = _key(source) in tested_keys
        counts[package_of(source)] = (total + 1, tested + int(has_test))
        if not has_test:
            untested.append(source)
    orphans = sorted(f for f in tests if _key(f) not in all_keys)
    return counts, sorted(untested), orphans


def print_one_to_one(out: Path) -> None:
    """Print how far each package is from a test file per source file."""
    counts, untested, orphans = read_one_to_one()
    header("One test file per source file")
    print(_bold(f"{'package':<40} {'tested/sources':>21} {'missing':>8}"))
    all_total, all_tested = 0, 0
    for package in sorted(counts):
        total, tested = counts[package]
        all_total += total
        all_tested += tested
        print(f"{package:<40} {Ratio(tested, total).render():>21} {total - tested:>8}")
    print(
        _bold(f"{'all':<40} ")
        + f"{Ratio(all_tested, all_total).render():>21} {all_total - all_tested:>8}"
    )
    if orphans:
        print()
        print(_bold("Test files with no source file next to them:"))
        for orphan in orphans:
            print(f"  {orphan}")
    report = out / "one-to-one.txt"
    report.write_text(
        "# Source files with no test file next to them\n"
        + "".join(f"{f}\n" for f in untested)
        + "\n# Test files with no source file next to them\n"
        + "".join(f"{f}\n" for f in orphans)
    )


# The share of the TypeScript lines the tests must run (ADR 0027). It sits a
# little under where the code is, so that a change leaving a few lines out
# passes and one leaving a page or a component untested does not. Raise it as
# the code gets there; never lower it to let a change in.
TS_LINES_FLOOR = 94.5


def typescript_below_floor(by_file: dict[str, Coverage]) -> float | None:
    """The share of the TypeScript lines that ran, when it is below the floor."""
    lines = Ratio()
    for cov in by_file.values():
        lines += cov.lines
    if lines.total == 0:
        # The TypeScript tests did not run.
        return None
    pct = 100.0 * lines.covered / lines.total
    return pct if pct < TS_LINES_FLOOR else None


def python_short_of_full(by_file: dict[str, Coverage]) -> list[str]:
    """The Python files some line or branch of which no test ran."""
    return sorted(
        name
        for name, cov in by_file.items()
        if cov.lines.covered < cov.lines.total
        or cov.branches.covered < cov.branches.total
    )


def main() -> None:
    """Print the report, and exit with 1 if the code is short of its coverage."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", default=".build-cache/test", help="Where the runs left their reports"
    )
    parser.add_argument(
        "--no-files", action="store_true", help="Leave out the coverage of each file"
    )
    args = parser.parse_args()
    out = Path(args.out)

    tests = {
        "python": read_junit(out / "python-junit.xml"),
        "typescript": read_junit(out / "ts-junit.xml"),
    }
    coverage = {
        "python": read_python_coverage(out / "coverage/python/coverage.json"),
        "typescript": read_ts_coverage(out / "coverage/ts/coverage-summary.json"),
    }

    print_tests(tests)
    print_coverage(coverage, show_files=not args.no_files)
    print_one_to_one(out)

    print()
    print("Reports:")
    print(f"  {out}/coverage/python/html/index.html   (Python coverage, line by line)")
    print(
        f"  {out}/coverage/ts/index.html            (TypeScript coverage, line by line)"
    )
    print(f"  {out}/python-junit.xml, {out}/ts-junit.xml")
    print(f"  {out}/one-to-one.txt   (the source files with no test file yet)")

    failed = False
    short = python_short_of_full(coverage["python"])
    if short:
        print()
        print(_bold("Python files short of full coverage (ADR 0027):"))
        for name in short:
            print(f"  {name}")
        failed = True
    below = typescript_below_floor(coverage["typescript"])
    if below is not None:
        print()
        print(
            _bold(
                f"The TypeScript tests ran {below:.1f}% of its lines, "
                f"below the floor of {TS_LINES_FLOOR:.1f}% (ADR 0027)"
            )
        )
        failed = True
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
