from pathlib import Path

from fhircheck.quick import check_bundle, run_quick_checks

EXAMPLES = Path(__file__).parent.parent / "examples"


def codes(issues):
    return {i.code for i in issues}


def test_valid_example_has_no_issues():
    assert run_quick_checks(EXAMPLES / "valid" / "patient-observation-collection.json") == []


def test_invalid_example_flags_nhs_number_reference_and_request():
    found = codes(run_quick_checks(EXAMPLES / "invalid" / "bad-nhs-number-and-reference.json"))
    assert {"invalid-nhs-number", "unresolved-reference", "missing-request"} <= found


def test_not_a_bundle():
    assert codes(check_bundle({"resourceType": "Patient"})) == {"not-a-bundle"}


def test_invalid_bundle_type():
    assert "invalid-type" in codes(check_bundle({"resourceType": "Bundle", "type": "bag"}))


def test_duplicate_fullurl():
    entry = {"fullUrl": "urn:uuid:1", "resource": {"resourceType": "Patient"}}
    assert "duplicate-fullurl" in codes(check_bundle({"resourceType": "Bundle", "type": "collection",
                                                      "entry": [entry, entry]}))


def test_document_needs_composition_first():
    bundle = {"resourceType": "Bundle", "type": "document", "entry": [{"resource": {"resourceType": "Patient"}}]}
    assert "document-needs-composition" in codes(check_bundle(bundle))


def test_external_absolute_reference_is_allowed():
    bundle = {"resourceType": "Bundle", "type": "collection", "entry": [{"resource": {
        "resourceType": "Observation", "subject": {"reference": "https://example.org/fhir/Patient/1"}}}]}
    assert check_bundle(bundle) == []


def test_invalid_json(tmp_path):
    f = tmp_path / "bad.json"
    f.write_text("{not json")
    assert codes(run_quick_checks(f)) == {"invalid-json"}
