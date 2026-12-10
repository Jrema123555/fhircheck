import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "scripts" / "extract_bundle.py"


def extract(text, tmp_path):
    env = {**os.environ, "PASTED_TEXT": text}
    return subprocess.run([sys.executable, "-I", str(SCRIPT), str(tmp_path / "b.json")],
                          env=env, capture_output=True, text=True)


def test_issue_form_body(tmp_path):
    body = '### Profiles\n\nUK Core\n\n### Bundle\n\n```json\n{"resourceType": "Bundle"}\n```\n'
    r = extract(body, tmp_path)
    assert r.returncode == 0
    assert Path(r.stdout.strip()).read_text().strip() == '{"resourceType": "Bundle"}'


def test_plain_paste_and_xml(tmp_path):
    r = extract('<Bundle xmlns="http://hl7.org/fhir"/>', tmp_path)
    assert r.returncode == 0 and r.stdout.strip().endswith(".xml")


def test_empty(tmp_path):
    assert extract("_No response_", tmp_path).returncode == 2
