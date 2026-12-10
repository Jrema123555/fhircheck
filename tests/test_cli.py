import json
from pathlib import Path

from click.testing import CliRunner

from fhircheck.cli import main
from fhircheck.validator import parse_output

EXAMPLES = Path(__file__).parent.parent / "examples"


def run(*args):
    return CliRunner().invoke(main, ["validate", *args])


def test_quick_valid_exits_zero():
    result = run(str(EXAMPLES / "valid"), "--quick")
    assert result.exit_code == 0, result.output
    assert "PASS" in result.output


def test_quick_invalid_exits_one():
    result = run(str(EXAMPLES / "invalid"), "--quick")
    assert result.exit_code == 1
    assert "invalid-nhs-number" in result.output


def test_missing_path_exits_two():
    assert run("does-not-exist.json", "--quick").exit_code == 2


def test_json_report():
    result = run(str(EXAMPLES), "--quick", "--format", "json")
    report = json.loads(result.output)
    assert {f["valid"] for f in report["files"]} == {True, False}


def test_junit_report():
    result = run(str(EXAMPLES), "--quick", "--format", "junit")
    assert 'failures="1"' in result.output


def test_parse_validator_output_maps_issues():
    f = Path("bundle.json")
    oo = {"resourceType": "OperationOutcome", "issue": [
        {"severity": "error", "code": "code-invalid", "details": {"text": "Bad gender"},
         "expression": ["Bundle.entry[0].resource/*Patient/p1*/.gender"]},
        {"severity": "information", "code": "informational", "details": {"text": "All OK"}}]}
    issues = parse_output(oo, [f])[f]
    assert len(issues) == 1 and issues[0].location == "Bundle.entry[0].resource.gender"


def test_markdown_report():
    result = run(str(EXAMPLES / "invalid"), "--quick", "--format", "markdown")
    assert "❌ Not valid" in result.output and "| error |" in result.output


def test_stdin():
    result = CliRunner().invoke(main, ["validate", "-", "--quick"], input='{"resourceType":"Bundle","type":"bag"}')
    assert result.exit_code == 1 and "invalid-type" in result.output
