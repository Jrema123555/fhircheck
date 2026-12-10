"""Fast checks that need only Python: structure, Bundle rules and references."""

from __future__ import annotations

import json
from pathlib import Path

from .issues import Issue, Severity
from .nhs_number import NHS_NUMBER_SYSTEM, is_valid_nhs_number

BUNDLE_TYPES = {
    "document", "message", "transaction", "transaction-response", "batch",
    "batch-response", "history", "searchset", "collection",
}
REQUEST_METHODS = {"GET", "HEAD", "POST", "PUT", "DELETE", "PATCH"}


def load_resource(path: Path) -> tuple[dict | None, list[Issue]]:
    """Parse a JSON file. XML is left to the full validator."""
    if path.suffix.lower() == ".xml":
        return None, [Issue(Severity.INFORMATION, "xml-not-quick-checked",
                            "XML files are checked only by the full validator", str(path))]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return None, [Issue(Severity.ERROR, "invalid-json", f"Not valid JSON: {exc}", str(path))]
    if not isinstance(data, dict):
        return None, [Issue(Severity.ERROR, "not-a-resource", "Top level must be a JSON object", str(path))]
    return data, []


def check_bundle(bundle: dict) -> list[Issue]:
    issues: list[Issue] = []
    if bundle.get("resourceType") != "Bundle":
        return [Issue(Severity.ERROR, "not-a-bundle",
                      f"resourceType is {bundle.get('resourceType')!r}, expected 'Bundle'", "resourceType")]

    btype = bundle.get("type")
    if btype is None:
        issues.append(Issue(Severity.ERROR, "missing-type", "Bundle.type is required", "Bundle.type"))
    elif btype not in BUNDLE_TYPES:
        issues.append(Issue(Severity.ERROR, "invalid-type", f"Bundle.type {btype!r} is not an R4 Bundle type", "Bundle.type"))

    entries = bundle.get("entry", [])
    if not isinstance(entries, list):
        return issues + [Issue(Severity.ERROR, "invalid-entry", "Bundle.entry must be an array", "Bundle.entry")]

    full_urls: dict[str, int] = {}
    local_ids: set[str] = set()
    for i, entry in enumerate(entries):
        loc = f"Bundle.entry[{i}]"
        resource = entry.get("resource")
        full_url = entry.get("fullUrl")

        if full_url:
            if full_url in full_urls:
                issues.append(Issue(Severity.ERROR, "duplicate-fullurl",
                                    f"fullUrl {full_url!r} also used by entry[{full_urls[full_url]}]", f"{loc}.fullUrl"))
            full_urls[full_url] = i

        if isinstance(resource, dict):
            rtype, rid = resource.get("resourceType"), resource.get("id")
            if not rtype:
                issues.append(Issue(Severity.ERROR, "missing-resourcetype", "Resource has no resourceType", f"{loc}.resource"))
            if rtype and rid:
                local_ids.add(f"{rtype}/{rid}")
            issues.extend(_check_nhs_numbers(resource, f"{loc}.resource"))
        elif _needs_resource(entry, btype):
            issues.append(Issue(Severity.ERROR, "missing-resource", "Entry has no resource", loc))

        if btype in ("transaction", "batch"):
            req = entry.get("request")
            if not isinstance(req, dict):
                issues.append(Issue(Severity.ERROR, "missing-request", f"{btype} entries need request", f"{loc}.request"))
            else:
                if req.get("method") not in REQUEST_METHODS:
                    issues.append(Issue(Severity.ERROR, "invalid-request-method",
                                        f"request.method {req.get('method')!r} is not valid", f"{loc}.request.method"))
                if not req.get("url"):
                    issues.append(Issue(Severity.ERROR, "missing-request-url", "request.url is required", f"{loc}.request.url"))

    if btype == "document":
        first = entries[0].get("resource", {}) if entries else {}
        if first.get("resourceType") != "Composition":
            issues.append(Issue(Severity.ERROR, "document-needs-composition",
                                "The first entry of a document Bundle must be a Composition", "Bundle.entry[0]"))

    issues.extend(_check_references(entries, set(full_urls), local_ids, btype))
    return issues


def _needs_resource(entry: dict, btype: str | None) -> bool:
    """Response Bundles and GET/DELETE/HEAD requests may omit the resource."""
    if btype in ("batch-response", "transaction-response"):
        return False
    request = entry.get("request")
    if btype in ("transaction", "batch") and isinstance(request, dict):
        return request.get("method") not in ("GET", "DELETE", "HEAD")
    return True


def _check_references(entries: list, full_urls: set[str], local_ids: set[str], btype: str | None) -> list[Issue]:
    """Flag urn: and relative references that point to nothing inside the Bundle.

    Absolute http(s) references not in the Bundle are treated as external and allowed.
    """
    issues: list[Issue] = []
    if btype in ("searchset", "history", "batch", "batch-response", "transaction-response"):
        return issues
    for i, entry in enumerate(entries):
        for path, ref in _find_references(entry.get("resource", {}), f"Bundle.entry[{i}].resource"):
            if ref.startswith("#") or ref.startswith(("http://", "https://")):
                continue
            if ref.startswith("urn:"):
                if ref not in full_urls:
                    issues.append(Issue(Severity.ERROR, "unresolved-reference",
                                        f"Reference {ref!r} does not match any fullUrl in the Bundle", path))
            elif ref not in local_ids and not any(u.endswith("/" + ref) for u in full_urls):
                issues.append(Issue(Severity.WARNING, "unresolved-reference",
                                    f"Reference {ref!r} is not in the Bundle", path))
    return issues


def _find_references(node, path: str):
    if isinstance(node, dict):
        ref = node.get("reference")
        if isinstance(ref, str):
            yield f"{path}.reference", ref
        for key, value in node.items():
            if key != "contained":
                yield from _find_references(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, item in enumerate(node):
            yield from _find_references(item, f"{path}[{i}]")


def _check_nhs_numbers(resource: dict, path: str) -> list[Issue]:
    issues = []
    for j, ident in enumerate(resource.get("identifier", []) or []):
        if isinstance(ident, dict) and ident.get("system") == NHS_NUMBER_SYSTEM:
            value = str(ident.get("value", ""))
            if not is_valid_nhs_number(value):
                issues.append(Issue(Severity.ERROR, "invalid-nhs-number",
                                    f"NHS Number {value!r} fails the Modulus 11 check", f"{path}.identifier[{j}].value"))
    return issues


def run_quick_checks(path: Path) -> list[Issue]:
    data, issues = load_resource(path)
    if data is not None:
        issues.extend(check_bundle(data))
    return issues
