# From uncertain reading to usable reference data

This guide documents a lesson from ArchivAI's local assisted-transcription work: a proposed reading, even when plausible or agreed on in conversation, is not automatically a verified training label.

The examples below are **synthetic**. Historical images, actual transcriptions, candidate identities and the full local application remain outside this repository.

## Keep three states separate

| State | What it means | Training export |
| --- | --- | --- |
| `draft` | A person or model has proposed a reading. | Exclude. |
| `uncertain` | At least one word, abbreviation, cancellation or line boundary is unresolved. | Exclude the whole line under this workflow. |
| `reviewed` | A reviewer has checked the actual crop, its text and the chosen transcription conventions. | Eligible for export, subject to other dataset checks. |

For example, `Mr [Rolan?] arrives` contains a doubtful name. Repeating the suggestion, choosing the most fluent spelling or finding a plausible historical person does not establish what is written in the image. Keep the candidate and the alternatives in editorial notes until the reading is resolved. See [the synthetic state illustrations](../examples/review-stages.jsonl).

The tools do not certify a review. `state=reviewed` is a declaration supplied by the dataset author, not an independent check of human work. A marker-free label can still be wrong.

## Use explicit export checks

```shell
python -m htr_tools validate /path/to/line-dataset --require-reviewed --reject-uncertainty-markers
```

- `--require-reviewed` rejects records that omit an explicit `state=reviewed`. Explicit states other than `reviewed` are already rejected by the default validator.
- `--reject-uncertainty-markers` also rejects bracketed question or omission markers, such as `[?]`, `[Rolan?]`, `[...]` and `[…]`, even if the record is marked `reviewed`.
- Ordinary question marks remain valid: `Where is the letter?` is not automatically uncertain. Plain editorial brackets such as `[Paris]` are not rejected by this particular check.

Marker checking is an **optional convention check**, not a universal rule for historical editions. A literal bracketed question mark might genuinely occur in a source. Another project may use different notation, partial labels or ignore regions. Establish that policy explicitly; do not strip doubt markers merely to make validation pass. This implementation excludes unresolved whole-line labels under the selected strict policy and does not implement partial-label training.

The default command remains compatible with existing manifests that omit `state`. Strict flags must be selected when that stronger policy is intended.

## Review the crop as well as the words

Before approving a line:

1. Match the transcription to the physical line in the image, rather than a reflowed paragraph.
2. Check that ascenders, descenders and punctuation are present, and that neighboring lines have not been mistaken for target text.
3. Keep the original spelling, abbreviations and cancellations according to a documented convention. Store any modernized reading separately.
4. Record the reviewer, date, conventions and image/crop version in your editorial system. Extra manifest fields are allowed, but this validator does not independently verify them.
5. Return the line to review after relevant text or crop changes. The command-line tool cannot enforce a revision workflow or detect an incorrectly retained approval state.

## Compare recognition experiments without overstating progress

In a local exploratory exercise, ArchivAI compared recognition on one page before and after revising its line crops. The model weights, generation settings and proposed reference text were kept the same. Predictions changed, but the available reference text had not been independently reviewed. Therefore the exercise did **not** establish a validated character error rate, a global accuracy gain or a successful fine-tuning result.

For a reproducible comparison, retain both sets of crops, their hashes, the original source identifier, model revision, generation and preprocessing settings, software versions and every prediction. Inspect all lines, including failures; one corrected date or name is not a representative benchmark.

When verified references exist, use CER/WER with explicit normalization, and evaluate on appropriate held-out documents. A page already used to adjust preprocessing is development material; it should not be presented as an untouched final test. Also consider writing style and language variation: a shared folder or correspondent name does not prove a shared handwriting identity.

## Current public scope

The public deliverable is this documented workflow, strict validation options and tests with fabricated examples. The repository does not include an independently reviewed historical corpus, a new trained handwriting model, an annotation-editor implementation or a claim that the current recognition problem is solved.
