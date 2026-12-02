# ArchivAI HTR Tools

Small, dependency-free tools to audit line-based handwriting recognition datasets and measure transcription error.

Historical handwriting projects need reliable reference data before they can demonstrate a model improvement. This component catches missing files, unreviewed labels and exact cross-split leakage, and calculates character and word error rates for reference/prediction pairs.

**Status:** experimental v0.1.0. No external adoption or recognition accuracy is claimed. See [release notes](CHANGELOG.md).

## Try it

Requires Python 3.12 or later. No cloud account, API key, model download or third-party Python package is required. Run from this repository directory:

```shell
python examples/run_demo.py
```

This repeatable demonstration checks a valid dataset, a doubtful label, deliberate cross-split leakage and known transcription errors. Its JSON report should contain `all_expected: true`. See [the worked example and expected results](docs/DEMO.md).

To create persistent fixtures and try the individual commands:

```shell
python examples/create_demo.py
python -m htr_tools validate .demo
python -m htr_tools score examples/predictions.jsonl
python -m unittest discover -s tests -v
```

The demo generates solid-color PNG fixtures with arbitrary labels. They exercise dataset bookkeeping, not recognition. No historical scans are included. The prediction example contains one deliberately incorrect character: CER is `1 / 15` (about 6.67%) and WER is `1 / 2` (50%). These are synthetic inputs, **not model benchmark results**.

The demo refuses to overwrite an existing `.demo` directory. Run it once in a fresh checkout.

## Validate your own export

```shell
python -m htr_tools validate /path/to/line-dataset
```

For exports that must explicitly declare review and contain no unresolved bracketed doubt markers:

```shell
python -m htr_tools validate /path/to/line-dataset --require-reviewed --reject-uncertainty-markers
```

This catches workflow mistakes such as a `reviewed` label that still contains `[name?]`; it does not prove that the transcription is correct. The default validation policy remains compatible with records that omit `state`. See [the assisted-reading and review workflow](docs/REVIEW_WORKFLOW.md) for conventions, synthetic examples and limits.

The directory must contain `train.jsonl`, `validation.jsonl`, `test.jsonl` and the referenced local images. The validator reports:

- Missing files, invalid records, empty labels, duplicate page/line identifiers and explicitly unreviewed annotations.
- Paths that escape the dataset directory, including resolved symlink escapes.
- Documents, source scan hashes or exact crop bytes shared across experimental splits.
- Empty splits, which cannot support their intended role in a recognition experiment.

The tools only read the supplied data; they do not train a model, correct labels, copy your dataset, or call any network service. Exit status: `0` success, `1` validation failure, `2` command/input error. Reports are JSON on standard output.

Passing validation does not establish historical accuracy, handwriting identity, legal permissions, image decodability, sample sufficiency or generalization. Byte checks do not detect all re-encoded or visually similar duplicates. A `state` field, when present, must equal `reviewed`; its absence is not proof of human review.

See [dataset format](docs/FORMAT.md) and [scope](docs/SCOPE.md).

## Relationship to ArchivAI

ArchivAI's broader local prototype includes a scan catalog and a line annotation editor. This repository contains only the independent dataset-audit and error-measurement component. The archive collection, editorial database, acquisition scripts, full application and any future trained models are not part of this release.

The underlying problem is practical: a model should be evaluated on unseen documents, and doubtful machine readings should not silently become trusted training labels. This tool provides technical checks; human review and a sound experimental design remain necessary.

## Development and contributions

Eleven automated tests cover valid and invalid data, duplicate leakage, safe paths, known error rates, strict review policies and a repeatable demonstration launched outside the checkout. GitHub Actions runs the suite and demonstration on Python 3.12 and 3.13. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Copyright (C) 2026 [mrbalab](https://github.com/mrbalab).

Licensed under the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`). You may use, modify and redistribute this component under that license, including for commercial purposes. Covered distributed derivatives must comply with its source and licensing requirements. The software is provided without warranty.

The license covers the files in this repository. It does not grant rights to separate ArchivAI datasets, unpublished application code or models. No trademark license is granted. See [licensing scope](docs/LICENSING.md).
