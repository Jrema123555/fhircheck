"""Pull a pasted Bundle out of a GitHub issue body or workflow input.

Reads the text from the PASTED_TEXT environment variable (never from the
command line, so pasted content is never parsed by a shell) and writes it to
the path given as the first argument. Exits 2 with a message if nothing that
looks like a Bundle was found.
"""

import os
import re
import sys
from pathlib import Path

MAX_BYTES = 2_000_000

text = os.environ.get("PASTED_TEXT", "")
fenced = re.search(r"```(?:json|xml)?\s*\n(.*?)\n```", text, re.DOTALL)
bundle = (fenced.group(1) if fenced else text).strip()

if not bundle or bundle == "_No response_":
    print("No Bundle was found. Paste the Bundle JSON or XML into the form.")
    sys.exit(2)
if len(bundle.encode()) > MAX_BYTES:
    print(f"The Bundle is larger than {MAX_BYTES // 1_000_000} MB. Run fhircheck locally instead.")
    sys.exit(2)

out = Path(sys.argv[1])
if bundle.startswith("<"):
    out = out.with_suffix(".xml")
out.write_text(bundle + "\n", encoding="utf-8")
print(out)
