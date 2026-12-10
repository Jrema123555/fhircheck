"""Run the official HL7 FHIR Validator (validator_cli.jar) and parse its findings."""

from __future__ import annotations

import json
import re
import os
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from .issues import Issue, Severity

VALIDATOR_URL = "https://github.com/hapifhir/org.hl7.fhir.core/releases/latest/download/validator_cli.jar"
FHIR_VERSION = "4.0.1"
UK_CORE_PACKAGE = "fhir.r4.ukcore.stu2#2.0.1"


class ValidatorUnavailable(RuntimeError):
    """Java or the validator jar could not be found or started."""


def cache_dir() -> Path:
    root = os.environ.get("FHIRCHECK_CACHE") or Path.home() / ".fhircheck-cache"
    path = Path(root)
    path.mkdir(parents=True, exist_ok=True)
    return path


def ensure_jar(jar: str | None = None) -> Path:
    """Return a path to validator_cli.jar, downloading it once into the cache."""
    if jar:
        path = Path(jar)
        if not path.is_file():
            raise ValidatorUnavailable(f"Validator jar not found: {path}")
        return path
    path = cache_dir() / "validator_cli.jar"
    if not path.is_file():
        tmp = path.with_suffix(".part")
        try:
            with urllib.request.urlopen(VALIDATOR_URL, timeout=120) as resp, open(tmp, "wb") as out:
                shutil.copyfileobj(resp, out)
        except OSError as exc:
            tmp.unlink(missing_ok=True)
            raise ValidatorUnavailable(f"Could not download the HL7 validator: {exc}") from exc
        tmp.replace(path)
    return path


def build_command(java: str, jar: Path, files: list[Path], igs: list[str], tx: str | None,
                  offline: bool, output: Path) -> list[str]:
    cmd = [java, "-jar", str(jar), *map(str, files), "-version", FHIR_VERSION, "-output", str(output)]
    for ig in igs:
        cmd += ["-ig", ig]
    if offline:
        cmd += ["-tx", "n/a"]
    elif tx:
        cmd += ["-tx", tx]
    return cmd


def run_validator(files: list[Path], igs: list[str], tx: str | None = None, offline: bool = False,
                  jar: str | None = None) -> dict[Path, list[Issue]]:
    java = shutil.which("java")
    if not java:
        raise ValidatorUnavailable("Java is not installed. Install Java 17+ or use --quick.")
    jar_path = ensure_jar(jar)
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "outcome.json"
        cmd = build_command(java, jar_path, files, igs, tx, offline, output)
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if not output.is_file():
            raise ValidatorUnavailable("The HL7 validator did not produce a report:\n" + summarise_failure(proc.stdout + proc.stderr))
        return parse_output(json.loads(output.read_text(encoding="utf-8")), files)


def parse_output(data: dict, files: list[Path]) -> dict[Path, list[Issue]]:
    """Map the validator's OperationOutcome (or Bundle of them) back to input files."""
    outcomes = [e["resource"] for e in data.get("entry", [])] if data.get("resourceType") == "Bundle" else [data]
    results: dict[Path, list[Issue]] = {f: [] for f in files}
    for oo in outcomes:
        target = _file_for(oo, files)
        for raw in oo.get("issue", []):
            sev = raw.get("severity", "error")
            if sev == "fatal":
                sev = "error"
            location = re.sub(r"/\*.*?\*/", "", ", ".join(raw.get("expression", []) or raw.get("location", [])))
            text = raw.get("details", {}).get("text") or raw.get("diagnostics", "")
            if sev == "information" and text.startswith("All OK"):
                continue
            results.setdefault(target, []).append(
                Issue(Severity(sev), raw.get("code", "invalid"), text, location, source="hl7-validator"))
    return results


def _file_for(oo: dict, files: list[Path]) -> Path:
    for ext in oo.get("extension", []):
        if ext.get("url", "").endswith("operationoutcome-file"):
            name = ext.get("valueString", "")
            for f in files:
                if name and (name == str(f) or Path(name).resolve() == f.resolve()):
                    return f
    return files[0]


def summarise_failure(log: str) -> str:
    """Pick the lines of a validator log that explain a failure, not the Java stack trace."""
    lines = [l for l in log.splitlines() if l.strip() and not l.lstrip().startswith("at ")
             and not l.startswith(("Picked up", "  "))]
    key = [l for l in lines if any(w in l for w in ("Error", "Exception", "Unable", "Failed", "not found"))]
    picked = (key or lines)[-8:]
    hint = ""
    if "packages.fhir.org" in log or "Unable to" in log:
        hint = "\nThe validator downloads FHIR packages from packages.fhir.org; check your network or proxy."
    return "\n".join(picked) + hint
