# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 mrbalab
"""Run isolated synthetic CLI examples. No models, network or archive data."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from create_demo import create_demo

REPOSITORY = Path(__file__).resolve().parents[1]


def command(*args):
    result = subprocess.run([sys.executable, '-m', 'htr_tools', *map(str, args)],
                            cwd=REPOSITORY, capture_output=True, text=True, encoding='utf-8')
    if result.returncode not in (0, 1):
        raise RuntimeError(f'CLI error ({result.returncode}): {result.stdout} {result.stderr}')
    return {'exit_code': result.returncode, 'report': json.loads(result.stdout)}


def change(dataset, split, **updates):
    manifest = dataset / f'{split}.jsonl'
    row = json.loads(manifest.read_text(encoding='utf-8'))
    row.update(updates)
    manifest.write_text(json.dumps(row) + '\n', encoding='utf-8')


def run_demo():
    strict = ('--require-reviewed', '--reject-uncertainty-markers')
    with tempfile.TemporaryDirectory(prefix='archivai-synthetic-') as temporary:
        root = Path(temporary)
        for name in ('valid', 'uncertain', 'leakage'):
            create_demo(root / name)

        valid = command('validate', root / 'valid', *strict)

        change(root / 'uncertain', 'train', text='Mr [Rolan?] arrives')
        uncertain = command('validate', root / 'uncertain', *strict)

        dataset = root / 'leakage'
        train = json.loads((dataset / 'train.jsonl').read_text(encoding='utf-8'))
        change(dataset, 'test', document=train['document'], source_sha256=train['source_sha256'])
        (dataset / 'images/test.png').write_bytes((dataset / 'images/train.png').read_bytes())
        leakage = command('validate', dataset, *strict)

        score = command('score', REPOSITORY / 'examples/predictions.jsonl')

    checks = {
        'valid_dataset_accepted': valid['exit_code'] == 0 and valid['report']['valid'],
        'uncertain_label_rejected': uncertain['exit_code'] == 1 and any(
            'unresolved bracketed' in error for error in uncertain['report']['errors']),
        'cross_split_leakage_rejected': leakage['exit_code'] == 1 and all(
            any(label in error for error in leakage['report']['errors']) for label in (
                'document occurs', 'source scan hash occurs', 'identical crop bytes occurs')),
        'known_error_rates_match': score['exit_code'] == 0 and all(
            score['report'][key] == value for key, value in {
                'lines': 2, 'reference_characters': 15, 'reference_words': 2,
                'character_edits': 1, 'word_edits': 1, 'cer': 1 / 15, 'wer': 1 / 2}.items()),
    }
    return {
        'synthetic': True,
        'note': 'Bookkeeping and metric demonstration only. No handwriting recognition is run.',
        'all_expected': all(checks.values()),
        'checks': checks,
        'scenarios': {'valid': valid, 'uncertain': uncertain, 'leakage': leakage, 'score': score},
    }


def main():
    try:
        report = run_demo()
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({'error': str(exc)}, ensure_ascii=True))
        return 2
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0 if report['all_expected'] else 1


if __name__ == '__main__':
    sys.exit(main())
