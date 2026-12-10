"""Command-line entry point: fhircheck validate <files or folders>."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import click

from . import __version__
from .issues import Issue, Severity
from .quick import run_quick_checks
from .report import counts, render
from .validator import UK_CORE_PACKAGE, ValidatorUnavailable, run_validator

EXIT_VALID, EXIT_INVALID, EXIT_TOOL_ERROR = 0, 1, 2


def collect_files(paths: tuple[str, ...]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if raw == "-":
            files.append(_stdin_to_file())
        elif p.is_dir():
            files += sorted(f for f in p.rglob("*") if f.suffix.lower() in (".json", ".xml"))
        elif p.is_file():
            files.append(p)
        else:
            raise click.BadParameter(f"No such file or folder: {raw}", param_hint="PATHS")
    return files


def _stdin_to_file() -> Path:
    """Save a Bundle piped or pasted on stdin to a temp file so both tiers can read it."""
    text = sys.stdin.read()
    suffix = ".xml" if text.lstrip().startswith("<") else ".json"
    path = Path(tempfile.mkdtemp(prefix="fhircheck-")) / f"stdin{suffix}"
    path.write_text(text, encoding="utf-8")
    return path


@click.group()
@click.version_option(__version__, prog_name="fhircheck")
def main() -> None:
    """Check FHIR R4 Bundles against the base standard and UK Core profiles."""


@main.command()
@click.argument("paths", nargs=-1, required=True)
@click.option("--uk-core", is_flag=True, help=f"Also validate against UK Core ({UK_CORE_PACKAGE}).")
@click.option("--ig", "igs", multiple=True, metavar="ID#VERSION", help="Add another FHIR package. Repeatable.")
@click.option("--quick", is_flag=True, help="Run only the built-in Python checks (no Java needed).")
@click.option("--offline", is_flag=True, help="Skip terminology server lookups.")
@click.option("--tx", metavar="URL", help="Terminology server to use.")
@click.option("--jar", type=click.Path(dir_okay=False), help="Path to an existing validator_cli.jar.")
@click.option("--format", "fmt", type=click.Choice(["text", "json", "sarif", "junit", "markdown"]), default="text",
              show_default=True, help="Report format.")
@click.option("--fail-on", type=click.Choice(["error", "warning"]), default="error", show_default=True,
              help="Lowest severity that makes the run fail.")
def validate(paths, uk_core, igs, quick, offline, tx, jar, fmt, fail_on):
    """Validate FHIR Bundle files, every .json/.xml file in a folder, or - for stdin."""
    try:
        files = collect_files(paths)
    except click.BadParameter as exc:
        click.echo(f"Error: {exc.message}", err=True)
        sys.exit(EXIT_TOOL_ERROR)
    if not files:
        click.echo("Error: no .json or .xml files found", err=True)
        sys.exit(EXIT_TOOL_ERROR)

    results: dict[Path, list[Issue]] = {f: run_quick_checks(f) for f in files}

    if not quick:
        packages = ([UK_CORE_PACKAGE] if uk_core else []) + list(igs)
        to_validate = [f for f in files if not any(i.code in ("invalid-json", "not-a-resource") for i in results[f])]
        if to_validate:
            try:
                for f, issues in run_validator(to_validate, packages, tx=tx, offline=offline, jar=jar).items():
                    results[f].extend(issues)
            except ValidatorUnavailable as exc:
                click.echo(f"Error: {exc}", err=True)
                sys.exit(EXIT_TOOL_ERROR)

    click.echo(render(results, fmt))

    all_issues = [i for v in results.values() for i in v]
    c = counts(all_issues)
    failed = c["error"] > 0 or (fail_on == "warning" and c["warning"] > 0)
    sys.exit(EXIT_INVALID if failed else EXIT_VALID)


if __name__ == "__main__":
    main()
