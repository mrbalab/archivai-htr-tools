# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 mrbalab
"""Small, dependency-free checks for line-based handwriting recognition datasets."""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

SPLITS = ('train', 'validation', 'test')


def read_jsonl(path):
    with Path(path).open(encoding='utf-8-sig') as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f'{Path(path).name}:{number}: invalid JSON: {exc.msg}') from exc
            if not isinstance(record, dict):
                raise ValueError(f'{Path(path).name}:{number}: expected a JSON object')
            yield number, record


def uncertainty_markers(text):
    """Return bracketed doubt/omission markers, without flagging ordinary question marks."""
    return [match.group(0) for match in re.finditer(r'\[[^\[\]\r\n]*\]', text)
            if any(marker in match.group(0) for marker in ('?', '…', '...'))]


def validate_dataset(directory, require_reviewed=False, reject_uncertainty_markers=False):
    root = Path(directory).resolve()
    errors, warnings = [], []
    counts = dict.fromkeys(SPLITS, 0)
    documents, source_hashes, image_hashes, identifiers = {}, {}, {}, {}

    def track(mapping, key, split, label, location):
        if key in mapping and mapping[key] != split:
            errors.append(f'{location}: {label} occurs in both {mapping[key]} and {split}')
        mapping[key] = split

    for split in SPLITS:
        manifest = root / f'{split}.jsonl'
        if not manifest.is_file():
            errors.append(f'Missing {split}.jsonl')
            continue
        try:
            for number, row in read_jsonl(manifest):
                counts[split] += 1
                location = f'{split}.jsonl:{number}'
                required = ('image', 'text', 'document', 'source_sha256', 'line_id', 'page_id')
                missing = [key for key in required if key not in row]
                if missing:
                    errors.append(f'{location}: missing {", ".join(missing)}')
                    continue
                strings = ('image', 'text', 'document', 'source_sha256', 'line_id')
                if any(not isinstance(row[key], str) or not row[key].strip() for key in strings):
                    errors.append(f'{location}: image, text, document, source_sha256 and line_id must be nonempty strings')
                    continue
                if type(row['page_id']) not in (str, int):
                    errors.append(f'{location}: page_id must be a string or integer')
                    continue
                if '\n' in row['text'] or '\r' in row['text']:
                    errors.append(f'{location}: expected one text line per image')
                if 'state' in row and row['state'] != 'reviewed':
                    errors.append(f'{location}: explicit annotation state is not reviewed')
                elif require_reviewed and 'state' not in row:
                    errors.append(f'{location}: explicit state=reviewed is required by this policy')
                if reject_uncertainty_markers and uncertainty_markers(row['text']):
                    errors.append(f'{location}: unresolved bracketed uncertainty/omission marker in text')
                sha = row['source_sha256'].lower()
                if len(sha) != 64 or any(c not in '0123456789abcdef' for c in sha):
                    errors.append(f'{location}: invalid source_sha256')
                key = (str(row['page_id']), row['line_id'])
                if key in identifiers:
                    errors.append(f'{location}: duplicate page/line identifier (first in {identifiers[key]})')
                identifiers[key] = location
                track(documents, row['document'], split, 'document', location)
                track(source_hashes, sha, split, 'source scan hash', location)
                path = (root / row['image']).resolve()
                if Path(row['image']).is_absolute() or not path.is_relative_to(root):
                    errors.append(f'{location}: image path escapes the dataset directory')
                    continue
                if not path.is_file():
                    errors.append(f'{location}: missing image {row["image"]}')
                    continue
                if not path.stat().st_size:
                    errors.append(f'{location}: empty image file')
                with path.open('rb') as stream:
                    crop_sha = hashlib.file_digest(stream, 'sha256').hexdigest()
                track(image_hashes, crop_sha, split, 'identical crop bytes', location)
        except (ValueError, OSError) as exc:
            errors.append(str(exc))
        if counts[split] == 0:
            warnings.append(f'{split} is empty; it cannot support its intended experiment role')
    return dict(valid=not errors, lines=counts, documents=len(documents), errors=errors,
                warnings=warnings, policy=dict(require_reviewed=require_reviewed,
                    reject_uncertainty_markers=reject_uncertainty_markers), limits=[
                    'Does not verify transcription accuracy, handwriting identity or dataset rights.',
                    'Checks exact byte duplicates; visually similar or re-encoded copies may be missed.',
                    'Does not decode image content or verify the source hash against an original scan.',
                    'A passing report does not establish that the dataset is large or representative enough.'
                ])


def distance(reference, prediction):
    # O(min(n,m)) memory; works on both Unicode character and word sequences.
    if len(reference) < len(prediction):
        reference, prediction = prediction, reference
    previous = list(range(len(prediction) + 1))
    for i, a in enumerate(reference, 1):
        current = [i]
        for j, b in enumerate(prediction, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j-1] + (a != b)))
        previous = current
    return previous[-1]


def score_predictions(path):
    char_errors = word_errors = chars = words = count = 0
    for number, row in read_jsonl(path):
        reference, prediction = row.get('reference'), row.get('prediction')
        if not isinstance(reference, str) or not isinstance(prediction, str) or not reference:
            raise ValueError(f'Line {number}: reference must be nonempty text; prediction must be text')
        reference = unicodedata.normalize('NFC', reference)
        prediction = unicodedata.normalize('NFC', prediction)
        ref_words, pred_words = reference.split(), prediction.split()
        if not ref_words:
            raise ValueError(f'Line {number}: reference cannot contain only whitespace')
        char_errors += distance(reference, prediction)
        word_errors += distance(ref_words, pred_words)
        chars += len(reference)
        words += len(ref_words)
        count += 1
    if not count:
        raise ValueError('No prediction pairs to score')
    return dict(lines=count, reference_characters=chars, reference_words=words,
                character_edits=char_errors, word_edits=word_errors,
                cer=char_errors/chars, wer=word_errors/words,
                normalization='Unicode NFC; case, punctuation and accents preserved; CER includes spaces; WER splits whitespace',
                note='Micro-averaged error rates, not accuracy or confidence scores. Rates may exceed 1.0.')


def main(argv=None):
    parser = argparse.ArgumentParser(description='ArchivAI HTR Tools: audit line datasets and measure recognition error')
    commands = parser.add_subparsers(dest='command', required=True)
    validate = commands.add_parser('validate', help='Check manifests, files and cross-split leakage')
    validate.add_argument('directory')
    validate.add_argument('--require-reviewed', action='store_true',
                          help='Require an explicit state=reviewed on every record')
    validate.add_argument('--reject-uncertainty-markers', action='store_true',
                          help='Reject bracketed ? or ellipsis markers such as [name?] or [...]')
    score = commands.add_parser('score', help='Compute CER and WER for reference/prediction pairs')
    score.add_argument('predictions')
    args = parser.parse_args(argv)
    try:
        result = validate_dataset(args.directory, args.require_reviewed, args.reject_uncertainty_markers) if args.command == 'validate' else score_predictions(args.predictions)
    except (ValueError, OSError) as exc:
        print(json.dumps({'error':str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get('valid') is False else 0


if __name__ == '__main__':
    sys.exit(main())
