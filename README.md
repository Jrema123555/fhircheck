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

## Check a Bundle without installing anything

**Use the website.** [jrema123555.github.io/fhircheck](https://jrema123555.github.io/fhircheck/) runs the quick checks in your browser (nothing is uploaded) and links to the full check below.

**Paste it into an issue.** Open a [new issue](../../issues/new?template=validate-bundle.yml) with the *Validate a FHIR Bundle* form, paste the Bundle and submit. A bot replies within a few minutes with the report. Edit the issue to check again. Do not paste real patient data.

**Paste it into a workflow run.** In the Actions tab choose *Validate pasted Bundle (manual run)*, click *Run workflow*, paste the Bundle and run it. The report appears on the run's summary page.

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

Pass `-` to read a Bundle from stdin: `pbpaste | fhircheck validate -`. Formats also include `markdown`.

UK Core rules apply to resources that declare a UK Core profile in `meta.profile`, as the HL7 validator does. Other resources are checked against base R4.

Exit codes: `0` valid, `1` validation errors found, `2` the tool itself failed.

## Docker

```
docker build -t fhircheck .
docker run --rm -v "$PWD:/data" fhircheck validate bundle.json --uk-core
```

The image includes Java and the HL7 validator. Releases publish it to `ghcr.io/jrema123555/fhircheck`.

## GitHub Action

```yaml
- uses: Jrema123555/fhircheck@v0.1.0
  with:
    paths: fhir/bundles
    uk-core: "true"
```

The report is written to the job summary; the step fails when errors are found.

## Releasing

Publishing a GitHub release (e.g. tag `v0.1.0`) runs `.github/workflows/release.yml`, which uploads the package to PyPI and the image to GHCR. PyPI needs a one-time [trusted publisher](https://docs.pypi.org/trusted-publishers/adding-a-publisher/) set up for this repo, workflow `release.yml` and environment `pypi`.

## Development

```
python -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest
```

Example Bundles live in `examples/valid` and `examples/invalid`.

## Licence

Apache 2.0. FHIR is a registered trademark of HL7 and is used with permission; this project is not endorsed by HL7 or NHS England.
