# fhircheck

Check whether a FHIR R4 Bundle conforms to the HL7 FHIR standard and to [UK Core](https://simplifier.net/guide/ukcoreversionhistory) profiles, in one command.

```
pip install fhircheck            # not on PyPI yet: pip install git+https://github.com/Jrema123555/fhircheck
fhircheck validate bundle.json --uk-core
```

```
FAIL examples/invalid/bad-nhs-number-and-reference.json  (3 errors, 0 warnings)
  ERROR   NHS Number '1234567890' fails the Modulus 11 check at Bundle.entry[0].resource.identifier[0].value  [invalid-nhs-number]
  ERROR   transaction entries need request at Bundle.entry[1].request  [missing-request]
  ERROR   Reference 'urn:uuid:does-not-exist' does not match any fullUrl in the Bundle at Bundle.entry[1].resource.subject.reference  [unresolved-reference]
```

## How it works

fhircheck runs in two tiers:

1. **Quick checks** in pure Python, no Java needed: JSON structure, Bundle type rules, transaction `request` fields, duplicate `fullUrl`s, references that do not resolve inside the Bundle, and NHS Number check digits.
2. **Full checks** with the official [HL7 FHIR Validator](https://confluence.hl7.org/display/FHIR/Using+the+FHIR+Validator): R4 structure, data types, cardinality, invariants, profiles and terminology. fhircheck downloads `validator_cli.jar` once into `~/.fhircheck-cache` (override with `FHIRCHECK_CACHE`). This tier needs Java 17 or later.

## Usage

```
fhircheck validate PATHS... [options]
```

| Option | Effect |
| --- | --- |
| `--uk-core` | Also validate against UK Core (`fhir.r4.ukcore.stu2#2.0.1`) |
| `--ig ID#VERSION` | Add another FHIR package, e.g. `fhir.r4.nhsengland.stu1#1.0.0`. Repeatable |
| `--quick` | Run only the Python checks |
| `--offline` | Skip terminology server lookups |
| `--tx URL` | Use a specific terminology server |
| `--jar PATH` | Use an existing `validator_cli.jar` |
| `--format text\|json\|sarif\|junit` | Report format |
| `--fail-on error\|warning` | Lowest severity that fails the run |

Exit codes: `0` valid, `1` validation errors found, `2` the tool itself failed.

## Development

```
python -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest
```

Example Bundles live in `examples/valid` and `examples/invalid`.

## Licence

Apache 2.0. FHIR is a registered trademark of HL7 and is used with permission; this project is not endorsed by HL7 or NHS England.
