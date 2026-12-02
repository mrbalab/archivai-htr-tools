# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 mrbalab
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import htr_tools

spec=importlib.util.spec_from_file_location('demo',Path(__file__).resolve().parents[1]/'examples'/'create_demo.py')
demo=importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


class ToolsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.dataset=self.root/'dataset'
        demo.create_demo(self.dataset)

    def tearDown(self):
        self.tmp.cleanup()

    def change(self,split,**updates):
        path=self.dataset/f'{split}.jsonl'
        row=json.loads(path.read_text(encoding='utf-8'))
        row.update(updates)
        path.write_text(json.dumps(row)+'\n',encoding='utf-8')

    def test_valid_dataset_and_cli(self):
        self.assertTrue(htr_tools.validate_dataset(self.dataset)['valid'])
        result=subprocess.run([sys.executable,'-m','htr_tools','validate',str(self.dataset)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0)
        self.assertEqual(json.loads(result.stdout)['lines'],dict(train=1,validation=1,test=1))

    def test_demo_runs_twice_outside_checkout_without_leaving_fixtures(self):
        script=Path(__file__).resolve().parents[1]/'examples'/'run_demo.py'
        reports=[]
        for _ in range(2):
            result=subprocess.run([sys.executable,str(script)],cwd=self.root,
                                  capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            reports.append(json.loads(result.stdout))
        self.assertEqual(reports[0],reports[1])
        self.assertTrue(reports[0]['all_expected'])
        self.assertTrue(reports[0]['synthetic'])
        self.assertEqual(set(self.root.iterdir()),{self.dataset})

    def test_leakage_document_source_and_crop_are_detected(self):
        train=json.loads((self.dataset/'train.jsonl').read_text())
        self.change('test',document=train['document'],source_sha256=train['source_sha256'])
        (self.dataset/'images'/'test.png').write_bytes((self.dataset/'images'/'train.png').read_bytes())
        report=htr_tools.validate_dataset(self.dataset)
        self.assertFalse(report['valid'])
        for label in ('document occurs','source scan hash occurs','identical crop bytes occurs'):
            self.assertTrue(any(label in error for error in report['errors']))

    def test_invalid_missing_file_and_draft(self):
        self.change('validation',image='images/missing.png',state='draft')
        report=htr_tools.validate_dataset(self.dataset)
        self.assertFalse(report['valid'])
        self.assertEqual(len(report['errors']),2)

    def test_path_escape_and_malformed_json(self):
        self.change('test',image='../private.png')
        report=htr_tools.validate_dataset(self.dataset)
        self.assertTrue(any('escapes' in e for e in report['errors']))
        (self.dataset/'train.jsonl').write_text('{bad json}\n')
        self.assertFalse(htr_tools.validate_dataset(self.dataset)['valid'])

    def test_known_error_rates_unicode_and_insertions(self):
        path=self.root/'pairs.jsonl'
        path.write_text(json.dumps({'reference':'chat','prediction':'chats'})+'\n',encoding='utf-8')
        report=htr_tools.score_predictions(path)
        self.assertEqual(report['cer'],.25)
        self.assertEqual(report['wer'],1)
        path.write_text(json.dumps({'reference':'é','prediction':'e\u0301'})+'\n',encoding='utf-8')
        self.assertEqual(htr_tools.score_predictions(path)['cer'],0)
        path.write_text(json.dumps({'reference':'a','prediction':'aaaa'})+'\n',encoding='utf-8')
        self.assertEqual(htr_tools.score_predictions(path)['cer'],3)

    def test_empty_predictions_and_duplicate_ids_rejected(self):
        path=self.root/'pairs.jsonl'
        path.write_text('')
        with self.assertRaises(ValueError):
            htr_tools.score_predictions(path)
        path.write_text('{"reference":"a","prediction":""}\n')
        self.assertEqual(htr_tools.score_predictions(path)['cer'],1)
        row=json.loads((self.dataset/'train.jsonl').read_text())
        with (self.dataset/'train.jsonl').open('a') as stream:
            stream.write(json.dumps(row)+'\n')
        self.assertTrue(any('duplicate page/line' in e for e in htr_tools.validate_dataset(self.dataset)['errors']))

    def test_strict_review_requires_explicit_state_but_default_remains_compatible(self):
        path=self.dataset/'train.jsonl'
        row=json.loads(path.read_text(encoding='utf-8'))
        del row['state']
        path.write_text(json.dumps(row)+'\n',encoding='utf-8')
        self.assertTrue(htr_tools.validate_dataset(self.dataset)['valid'])
        report=htr_tools.validate_dataset(self.dataset,require_reviewed=True)
        self.assertFalse(report['valid'])
        self.assertTrue(any('explicit state=reviewed is required' in e for e in report['errors']))

    def test_reviewed_label_cannot_hide_bracketed_uncertainty_under_strict_policy(self):
        for text in ['Mr [Rolan?] arrives','A missing word [?]','Omitted [...] text','Omitted […] text']:
            with self.subTest(text=text):
                self.change('train',state='reviewed',text=text)
                self.assertTrue(htr_tools.validate_dataset(self.dataset)['valid'])
                report=htr_tools.validate_dataset(self.dataset,require_reviewed=True,reject_uncertainty_markers=True)
                self.assertFalse(report['valid'])
                self.assertTrue(any('unresolved bracketed' in e for e in report['errors']))

    def test_ordinary_questions_and_editorial_brackets_are_not_automatically_rejected(self):
        self.change('train',text='Where is [Paris]?')
        report=htr_tools.validate_dataset(self.dataset,require_reviewed=True,reject_uncertainty_markers=True)
        self.assertTrue(report['valid'])
        self.assertEqual(report['policy'],dict(require_reviewed=True,reject_uncertainty_markers=True))

    def test_strict_cli_fails_on_uncertainty_and_succeeds_after_reviewed_correction(self):
        self.change('train',state='reviewed',text='Mr [Rolan?] arrives')
        command=[sys.executable,'-m','htr_tools','validate',str(self.dataset),
                 '--require-reviewed','--reject-uncertainty-markers']
        before=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(before.returncode,1)
        self.assertFalse(json.loads(before.stdout)['valid'])
        self.change('train',text='A synthetic reviewed sentence')
        after=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(after.returncode,0)
        self.assertTrue(json.loads(after.stdout)['valid'])


if __name__ == '__main__':
    unittest.main()
