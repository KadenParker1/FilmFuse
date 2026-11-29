import importlib.util
from pathlib import Path

import pytest

Capture = pytest.CaptureFixture[str]

_spec = importlib.util.spec_from_file_location(
    "junit_annotations", Path(__file__).resolve().parents[1] / "junit_annotations.py"
)
ja = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ja)

REPORT = """<?xml version="1.0"?>
<testsuite name="s">
  <testcase classname="com.x.FooTest" name="passes"/>
  <testcase classname="com.x.FooTest" name="breaks">
    <failure message="expected: 1, got: 2">trace line 1
trace line 2</failure>
  </testcase>
  <testcase classname="tests.test_api" name="test_boom"><error message="boom"/></testcase>
  <testcase classname="tests.test_api" name="test_skip"><skipped/></testcase>
</testsuite>
"""


def write(tmp_path: Path, name: str, body: str) -> Path:
    path = tmp_path / name
    path.write_text(body)
    return path


def test_failures_and_errors_are_found_but_not_passes_or_skips(tmp_path: Path) -> None:
    found = ja.failures(write(tmp_path, "r.xml", REPORT))
    assert [name for name, _ in found] == ["com.x.FooTest.breaks", "tests.test_api.test_boom"]
    assert found[0][1] == "expected: 1, got: 2\ntrace line 1\ntrace line 2"
    assert found[1][1] == "boom"


def test_annotations_are_escaped_onto_one_line(tmp_path: Path, capsys: Capture) -> None:
    write(tmp_path, "r.xml", REPORT)
    assert ja.main([str(tmp_path)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == (
        "::error title=com.x.FooTest.breaks::expected: 1, got: 2%0Atrace line 1%0Atrace line 2"
    )
    assert lines[1] == "::error title=tests.test_api.test_boom::boom"
    assert lines[-1] == "2 failed test(s) in 1 report(s)"


def test_title_properties_escape_colons_and_commas() -> None:
    assert ja.escape("a:b,c\nd%", prop=True) == "a%3Ab%2Cc%0Ad%25"


def test_more_than_ten_failures_are_summarised(tmp_path: Path, capsys: Capture) -> None:
    case = '<testcase classname="C" name="t{}"><failure message="m"/></testcase>'
    cases = "".join(case.format(i) for i in range(13))
    write(tmp_path, "r.xml", f"<testsuite>{cases}</testsuite>")
    ja.main([str(tmp_path)])
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith("::error")]
    assert len(lines) == 11
    assert lines[-1] == "::error title=3 more failed tests::C.t10, C.t11, C.t12"


def test_missing_reports_warn_instead_of_failing(tmp_path: Path, capsys: Capture) -> None:
    assert ja.main([str(tmp_path / "nope")]) == 0
    assert capsys.readouterr().out.startswith("::warning title=No test reports::")


def test_reports_without_failures_point_at_the_log(tmp_path: Path, capsys: Capture) -> None:
    write(tmp_path, "r.xml", '<testsuite><testcase classname="C" name="ok"/></testsuite>')
    ja.main([str(tmp_path / "r.xml")])
    assert "::warning title=No failed tests in the reports::" in capsys.readouterr().out


def test_unreadable_report_is_reported(tmp_path: Path) -> None:
    found = ja.failures(write(tmp_path, "bad.xml", "<testsuite"))
    assert found[0][0] == "bad.xml"
    assert found[0][1].startswith("unreadable report:")
