"""Render findings as text, JSON, SARIF or JUnit XML."""

from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import click

from . import __version__
from .issues import Issue, Severity

COLOURS = {Severity.ERROR: "red", Severity.WARNING: "yellow", Severity.INFORMATION: "blue"}


def render(results: dict[Path, list[Issue]], fmt: str) -> str:
    return {"text": _text, "json": _json, "sarif": _sarif, "junit": _junit, "markdown": _markdown}[fmt](results)


def counts(issues: list[Issue]) -> dict[str, int]:
    return {s.value: sum(1 for i in issues if i.severity == s) for s in Severity}


def _text(results):
    lines = []
    for path, issues in results.items():
        c = counts(issues)
        status = click.style("FAIL", fg="red", bold=True) if c["error"] else click.style("PASS", fg="green", bold=True)
        lines.append(f"{status} {path}  ({c['error']} errors, {c['warning']} warnings)")
        for i in issues:
            sev = click.style(i.severity.value.upper().ljust(7), fg=COLOURS[i.severity])
            where = f" at {i.location}" if i.location else ""
            lines.append(f"  {sev} {i.message}{where}  [{i.code}]")
    return "\n".join(lines)


def _markdown(results):
    def cell(text: str) -> str:
        return text.replace("|", "\\|").replace("\n", " ")

    lines = []
    for path, issues in results.items():
        c = counts(issues)
        verdict = "❌ Not valid" if c["error"] else "✅ Valid"
        lines += [f"### {verdict}: `{path.name}`", "",
                  f"{c['error']} errors, {c['warning']} warnings, {c['information']} information", ""]
        if issues:
            lines += ["| Severity | Message | Location | Code |", "| --- | --- | --- | --- |"]
            lines += [f"| {i.severity.value} | {cell(i.message)} | `{cell(i.location)}` | {i.code} |" for i in issues]
            lines.append("")
    return "\n".join(lines)


def _json(results):
    return json.dumps({
        "tool": "fhircheck", "version": __version__,
        "files": [{"path": str(p), "valid": counts(v)["error"] == 0, "summary": counts(v),
                   "issues": [i.to_dict() for i in v]} for p, v in results.items()],
    }, indent=2)


def _sarif(results):
    level = {Severity.ERROR: "error", Severity.WARNING: "warning", Severity.INFORMATION: "note"}
    sarif_results = [{
        "ruleId": i.code, "level": level[i.severity],
        "message": {"text": f"{i.message} ({i.location})" if i.location else i.message},
        "locations": [{"physicalLocation": {"artifactLocation": {"uri": p.as_posix()}}}],
    } for p, v in results.items() for i in v]
    return json.dumps({
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
        "runs": [{"tool": {"driver": {"name": "fhircheck", "version": __version__,
                                      "informationUri": "https://github.com/Jrema123555/fhircheck"}},
                  "results": sarif_results}],
    }, indent=2)


def _junit(results):
    cases, failures = [], 0
    for p, v in results.items():
        errors = [i for i in v if i.severity == Severity.ERROR]
        body = ""
        if errors:
            failures += 1
            msg = "\n".join(f"{i.message} at {i.location}" for i in errors)
            body = f"<failure message={quoteattr(f'{len(errors)} errors')}>{escape(msg)}</failure>"
        cases.append(f"  <testcase classname=\"fhircheck\" name={quoteattr(str(p))}>{body}</testcase>")
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<testsuite name="fhircheck" tests="{len(results)}" '
            f'failures="{failures}">\n' + "\n".join(cases) + "\n</testsuite>")
