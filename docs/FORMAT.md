# Line dataset format

Three UTF-8 JSON Lines files: `train.jsonl`, `validation.jsonl`, `test.jsonl`. Each nonempty line must be a JSON object:

```json
{"image":"images/line-1.png","text":"A faithful transcription","document":"document-A","source_sha256":"0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef","page_id":1,"line_id":"line-1","state":"reviewed"}
```

`image` is a relative path inside the dataset directory. `text` is one nonempty line. `document` groups all pages of one source document. `source_sha256` identifies the original scan, not its line crop. `page_id` plus `line_id` must be unique across the dataset. `state` is optional, but if supplied only `reviewed` is accepted. Additional metadata is allowed and ignored by these checks.

The validator does not independently confirm that the original scan hash is truthful. Identical source hashes or identical crop bytes in different splits are errors. A document may contain multiple lines within the same split.

Optional stronger export policy:

```shell
python -m htr_tools validate /path/to/line-dataset --require-reviewed --reject-uncertainty-markers
```

With `--require-reviewed`, missing `state` is an error. With `--reject-uncertainty-markers`, bracketed text containing `?`, `…` or `...` is an error, even if marked `reviewed`. Examples: `[?]`, `[name?]`, `[…]`, `[...]`. A question mark outside the brackets is not rejected by this check. These optional conventions do not certify review or detect every uncertain reading; see [REVIEW_WORKFLOW.md](REVIEW_WORKFLOW.md).

Prediction format for `score`:

```json
{"reference":"Correct text","prediction":"Recognized text"}
```

Every reference must be nonempty and contain at least one word. An empty prediction is accepted and counts as deletions. The reference transcription is assumed to have been independently reviewed; the tool cannot confirm that.

Both sides are normalized to Unicode NFC. Case, punctuation and accents are preserved. Character error rate (CER) is total character edit distance divided by total reference characters, including spaces. Word error rate (WER) uses whitespace-separated words. Rates are micro-averaged over all pairs, can exceed 100% due to insertions, and are not confidence scores. The implementation uses Unicode code points rather than grapheme clusters.
