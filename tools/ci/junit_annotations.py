"""Turn failed tests in JUnit XML reports into GitHub Actions error annotations.

GitHub only shows job logs to signed-in users, but annotations are public (run page and API),
so a red build says which tests failed and why without opening the log. Maven Surefire and
pytest (--junitxml) both write this format.

    python3 tools/ci/junit_annotations.py core-api/target/surefire-reports
    python3 tools/ci/junit_annotations.py python-ml-service/pytest-report.xml

Always exits 0: the test step has already failed the job; this only explains it.
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# GitHub shows at most 10 error annotations per step; the rest go to the step summary.
MAX_ANNOTATIONS = 10
MAX_MESSAGE_CHARS = 1500


def report_files(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(path.glob("*.xml")))
        elif path.is_file():
            files.append(path)
    return files


def failures(xml_file: Path) -> list[tuple[str, str]]:
    """(test name, message + start of the stack trace) for each failed or errored test case."""
    try:
        root = ET.parse(xml_file).getroot()
    except ET.ParseError as ex:
        return [(xml_file.name, f"unreadable report: {ex}")]
    found = []
    for case in root.iter("testcase"):
        for kind in ("failure", "error"):
            node = case.find(kind)
            if node is None:
                continue
            name = f"{case.get('classname', '')}.{case.get('name', '')}".strip(".")
            detail = (node.get("message") or "").strip()
            text = (node.text or "").strip()
            if text:
                detail = f"{detail}\n{text}" if detail else text
            found.append((name, detail[:MAX_MESSAGE_CHARS] or kind))
    return found


def escape(value: str, *, prop: bool = False) -> str:
    """Workflow-command escaping (https://github.com/actions/toolkit/blob/main/packages/core/src/command.ts)."""
    value = value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    if prop:
        value = value.replace(":", "%3A").replace(",", "%2C")
    return value


def main(argv: list[str]) -> int:
    files = report_files(argv)
    if not files:
        where = ", ".join(argv) or "(no path given)"
        print(
            f"::warning title=No test reports::none found at {where}"
            " - the build probably failed before any test ran; see the log"
        )
        return 0
    found = [item for xml_file in files for item in failures(xml_file)]
    for name, detail in found[:MAX_ANNOTATIONS]:
        print(f"::error title={escape(name, prop=True)}::{escape(detail)}")
    if len(found) > MAX_ANNOTATIONS:
        rest = found[MAX_ANNOTATIONS:]
        names = escape(", ".join(name for name, _ in rest)[:MAX_MESSAGE_CHARS])
        print(f"::error title={len(rest)} more failed tests::{names}")
    if not found:
        print(
            "::warning title=No failed tests in the reports::the step failed outside a test"
            " (compile, collection or setup error) - see the log"
        )
    print(f"{len(found)} failed test(s) in {len(files)} report(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
