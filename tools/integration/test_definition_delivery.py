import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from PIL import Image
import definition_delivery as d


class DefinitionDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.source = self.root / 'source.zip'
        self.runtime = self.root / 'runtime.zip'
        with ZipFile(self.runtime, 'w') as z:
            z.writestr('synthetic-fixture.txt', 'test only, not a city package')
        self.ref = 'world/child/reference.png'
        self.rules = 'world/child/RULES.md'
        self.frame = 'frame.png'
        self.data = {self.ref: self.image('navy'), self.rules: b'# Rules\n'}
        (self.root / self.frame).write_bytes(self.image('orange'))
        self.index = dict(schema=1, project='example', revision='r1', package_sha256=d.file_sha(self.runtime),
                          nodes=[dict(path='world', title='Root', status='BLOCKED_REFERENCE', references=[]),
                                 dict(path='world/child', title='Child', status='CANDIDATE', rules=self.rules,
                                      references=[dict(path=self.ref, role='concept', status='CONDITIONAL')])],
                          files={k: d.sha(v) for k, v in self.data.items()})
        self.evidence = self.root / 'evidence.json'
        self.receipt = dict(schema=1, project='example', runtime_sha256=d.file_sha(self.runtime), frames=[dict(node='world/child', reference_path=self.ref, path=self.frame, sha256=d.file_sha(self.root / self.frame), variant='v1', view='front', condition='day')])

    @staticmethod
    def image(color):
        b = io.BytesIO()
        Image.new('RGB', (1200, 800), color).save(b, 'PNG')
        return b.getvalue()

    def write(self, extra=None):
        with ZipFile(self.source, 'w') as z:
            z.writestr('definition-index.json', d.canonical(self.index))
            for k, v in self.data.items():
                z.writestr(k, v)
            if extra:
                z.writestr(*extra)
        self.evidence.write_bytes(d.canonical(self.receipt))

    def run_pack(self, name='out', compare=False, **kw):
        self.write()
        args = dict(source=self.source, expected_sha=d.file_sha(self.source), version='v_1.2.3', output=self.root / name)
        if compare:
            args.update(evidence=self.evidence, evidence_sha=d.file_sha(self.evidence), runtime=self.runtime)
        args.update(kw)
        return d.pack(**args)

    def index_from(self, name='out'):
        with ZipFile(self.root / name / 'definition-example-v_1.2.3.zip') as z:
            self.assertIsNone(z.testzip())
            index = json.loads(z.read('definition-index.json'))
            self.assertEqual(set(z.namelist()), {'definition-index.json'} | set(index['files']))
            for k, v in index['files'].items():
                self.assertEqual(d.sha(z.read(k)), v)
            self.assertEqual(z.read(self.rules), self.data[self.rules])
            return index

    def test_preview_source_identity_status_and_no_original(self):
        r = self.run_pack()
        idx = self.index_from(); ref = idx['nodes'][1]['references'][0]
        self.assertEqual(idx['schema'], 2); self.assertEqual(idx['preview_profile'], d.PROFILE)
        self.assertEqual(ref['status'], 'CONDITIONAL'); self.assertEqual(idx['nodes'][1]['status'], 'CANDIDATE')
        self.assertEqual(ref['source_sha256'], d.sha(self.data[self.ref]))
        self.assertNotEqual(ref['source_sha256'], idx['files'][ref['path']]); self.assertNotIn(self.ref, idx['files'])
        self.assertEqual(r['comparisons'], 0); self.assertFalse(r['runtime_bytes_verified'])
        self.assertEqual(r['art_acceptance'], 'NOT_RUN')

    def test_deterministic_and_no_overwrite(self):
        first = self.run_pack(); second = self.run_pack('second')
        self.assertEqual(first['definition_sha256'], second['definition_sha256'])
        with self.assertRaises(ValueError):
            self.run_pack()

    def test_explicit_pair_with_exact_runtime(self):
        r = self.run_pack(compare=True); idx = self.index_from()
        pair, = idx['nodes'][1]['comparisons']
        self.assertEqual(pair['runtime_sha256'], d.file_sha(self.runtime)); self.assertEqual(pair['frame_sha256'], self.receipt['frames'][0]['sha256'])
        self.assertEqual(pair['reference_path'], idx['nodes'][1]['references'][0]['path'])
        self.assertNotEqual(idx['files'][pair['render_path']], pair['frame_sha256'])
        self.assertEqual(r['comparisons'], 1); self.assertTrue(r['runtime_bytes_verified'])

    def test_bad_source_digest(self):
        with self.assertRaises(ValueError): self.run_pack(expected_sha='0' * 64)
        self.assertFalse((self.root / 'out').exists())

    def test_bad_member_digest(self):
        self.index['files'][self.ref] = '0' * 64
        with self.assertRaises(ValueError): self.run_pack()

    def test_missing_parent(self):
        self.index['nodes'][1]['path'] = 'world/missing/child'
        with self.assertRaises(ValueError): self.run_pack()

    def test_unknown_payload(self):
        self.data['world/hidden.png'] = self.image('green')
        self.index['files']['world/hidden.png'] = d.sha(self.data['world/hidden.png'])
        with self.assertRaises(ValueError): self.run_pack()

    def test_wrong_runtime_or_evidence(self):
        self.receipt['runtime_sha256'] = 'a' * 64
        with self.assertRaises(ValueError): self.run_pack(compare=True)
        with self.assertRaises(ValueError): self.run_pack(compare=True, evidence_sha='b' * 64)
        with self.assertRaises(ValueError): self.run_pack(compare=True, runtime=self.source)

    def test_frame_integrity_and_path(self):
        self.receipt['frames'][0]['sha256'] = 'c' * 64
        with self.assertRaises(ValueError): self.run_pack(compare=True)
        self.receipt['frames'][0]['path'] = '../frame.png'
        with self.assertRaises(ValueError): self.run_pack(compare=True)

    def test_budget_fails_closed(self):
        with patch.object(d, 'MAX_IMAGES', 1):
            with self.assertRaises(ValueError): self.run_pack()
        self.assertFalse((self.root / 'out').exists())

    def test_reject_identical_reference_and_frame(self):
        (self.root / self.frame).write_bytes(self.data[self.ref])
        self.receipt['frames'][0]['sha256'] = d.sha(self.data[self.ref])
        with self.assertRaises(ValueError): self.run_pack(compare=True)

    def test_reject_duplicate_comparison(self):
        self.receipt['frames'].append(self.receipt['frames'][0].copy())
        with self.assertRaises(ValueError): self.run_pack(compare=True)


if __name__ == '__main__':
    unittest.main()
