# Reproduce the synthetic demonstration

This example shows what the audit tool catches before a recognition experiment. It does not run OCR, train a model or measure historical handwriting performance.

From a checkout with Python 3.12 or later:

```shell
python examples/run_demo.py
```

No installation, credentials, model download or archive scans are needed. The script generates solid-color PNG fixtures in a temporary directory, invokes the actual command-line tool, and removes those temporary fixtures afterwards. It can be run repeatedly without changing your checkout or an existing `.demo` directory.

## Expected results

| Scenario | Deliberate input | Expected CLI result |
| --- | --- | --- |
| Valid dataset | Three separate synthetic documents with explicit `reviewed` labels | Exit `0`; `valid: true` |
| Doubtful label | A nominally `reviewed` label containing `[Rolan?]` | Exit `1`; unresolved marker detected under strict policy |
| Leakage | A training document, source hash and identical PNG copied into the test split | Exit `1`; all three cross-split checks detect the duplication |
| Known transcription errors | `Monsieur` → `Monsievr`; `Bonjour` → `Bonjour` | Exit `0`; one character edit out of 15, one word edit out of 2 |

The score is CER `0.06666666666666667` (about 6.67%) and WER `0.5` (50%). These predictions are fabricated strings, not output from a handwriting model. The image fixtures contain no text; their labels only exercise manifest validation.

The JSON output includes `synthetic: true`, `all_expected: true`, four successful checks, and the complete CLI reports. The wrapper exits `0` when all four expected outcomes occur, `1` when an outcome differs, or `2` on an execution/input error. The two deliberately invalid datasets should fail their individual checks; that is the expected successful demonstration.

To save a local report:

```shell
python examples/run_demo.py > synthetic-report.json
```

GitHub Actions runs this same demonstration and the unit tests on Python 3.12 and 3.13 for every push and pull request. Consult the Actions tab for the result of a particular commit.

## From this demo to your own data

Export your lines using [FORMAT.md](FORMAT.md), then run:

```shell
python -m htr_tools validate /path/to/line-dataset --require-reviewed --reject-uncertainty-markers
python -m htr_tools score /path/to/reference-prediction-pairs.jsonl
```

Human review must establish the references first; the validator cannot do that. Keep document splits independent and use the same verified references and scoring convention when comparing models. See [REVIEW_WORKFLOW.md](REVIEW_WORKFLOW.md).

## Feedback that helps

If you try the tool, report your Python version, command, expected result and actual result in a GitHub issue. A small synthetic reproducer is enough. Never upload private scans or transcriptions. Reports from actual users will help establish which checks are useful and what is missing; no external adoption is claimed by this demonstration.
