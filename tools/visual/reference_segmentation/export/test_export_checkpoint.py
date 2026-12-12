import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

MODULE_PATH = Path(__file__).with_name('export_checkpoint.py')
spec = importlib.util.spec_from_file_location('sam_export_adapter', MODULE_PATH)
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        for path in (adapter.CONFIG, Path('coreml/export.py'), Path('notebooks/images/truck.jpg')):
            file = self.root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(str(path).encode())
        subprocess.run(['git', '-C', str(self.root), 'add', '.'], check=True)
        subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=Test', '-c', 'user.email=test@example.com', 'commit', '-qm', 'fixture'], check=True)
        self.commit = subprocess.check_output(['git', '-C', str(self.root), 'rev-parse', 'HEAD'], text=True).strip()

    def tearDown(self):
        self.temp.cleanup()

    def test_hash_rejects_mismatch(self):
        path = self.root / adapter.CONFIG
        self.assertEqual(adapter.checked_file(path, adapter.digest(path), 'config'), path)
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            adapter.checked_file(path, '0' * 64, 'config')

    def test_fork_pinning_and_dirty_tree(self):
        with mock.patch.object(adapter, 'SUPPORTED_COMMIT', self.commit):
            self.assertEqual(adapter.checked_upstream(self.root, self.commit), self.root)
            with self.assertRaisesRegex(ValueError, 'unsupported upstream'):
                adapter.checked_upstream(self.root, '0' * 40)
            (self.root / adapter.CONFIG).write_text('modified')
            with self.assertRaisesRegex(ValueError, 'working tree must be clean'):
                adapter.checked_upstream(self.root, self.commit)

    def test_exclusive_publication_never_replaces(self):
        first = self.root / 'first'
        second = self.root / 'second'
        result = self.root / 'output'
        first.mkdir()
        second.mkdir()
        (first / 'value').write_text('first')
        adapter.publish_exclusive(first, result)
        with self.assertRaises(OSError):
            adapter.publish_exclusive(second, result)
        self.assertEqual((result / 'value').read_text(), 'first')
        self.assertTrue(second.is_dir())

    def test_stage_identifies_empty_assertion(self):
        def fail():
            raise AssertionError()
        with self.assertRaisesRegex(RuntimeError, 'prompt encoder export: AssertionError'):
            adapter.run_stage('prompt encoder export', fail)

    def test_safe_strict_checkpoint_loading(self):
        torch = mock.Mock()
        torch.load.return_value = {'model': {'weight': 123}}
        model = mock.Mock()
        path = self.root / 'weights.pt'
        adapter.load_checkpoint(model, path, torch)
        torch.load.assert_called_once_with(str(path), map_location='cpu', weights_only=True)
        model.load_state_dict.assert_called_once_with({'weight': 123}, strict=True)
        torch.load.return_value = {'wrong': {}}
        with self.assertRaisesRegex(ValueError, 'model state dictionary'):
            adapter.load_checkpoint(model, path, torch)

    def test_cli_fails_before_heavy_import_on_hash_mismatch(self):
        with mock.patch.object(adapter, 'checked_upstream', return_value=self.root):
            args = ['--upstream', str(self.root), '--upstream-commit', self.commit,
                    '--config', str(self.root / adapter.CONFIG), '--config-sha256', '0'*64,
                    '--checkpoint', str(self.root / adapter.CONFIG), '--checkpoint-sha256', '0'*64,
                    '--out', str(self.root / 'out')]
            with self.assertRaises(SystemExit) as exc:
                adapter.main(args)
            self.assertEqual(exc.exception.code, 1)
            self.assertFalse((self.root / 'out').exists())


if __name__ == '__main__':
    unittest.main()
