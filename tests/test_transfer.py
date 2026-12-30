import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import transfer
import common
import workflow


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'private'
        self.source.mkdir()
        (self.source / 'model.stl').write_bytes(bytes(range(256)))
        (self.source / 'code.py').write_text('print("local utility")', encoding='utf-8')
        self.archive = self.root / 'backup.zip'

    def crafted(self, names, manifest=None):
        with zipfile.ZipFile(self.archive, 'w') as archive:
            for name in names:
                archive.writestr(name, b'data')
            archive.writestr('manifest.json', json.dumps(manifest or {'schema': 1, 'files': []}))

    def test_roundtrip_hashes_and_exclusions(self):
        (self.source / '__pycache__').mkdir()
        (self.source / '__pycache__' / 'cached.pyc').write_bytes(b'cache')
        transfer.pack(self.source, self.archive)
        self.assertEqual(transfer.verify(self.archive)['file_count'], 2)
        destination = self.root / 'restored'
        transfer.restore(self.archive, destination)
        for name in ('model.stl', 'code.py'):
            self.assertEqual(hashlib.sha256((self.source / name).read_bytes()).digest(),
                             hashlib.sha256((destination / name).read_bytes()).digest())
        self.assertFalse((destination / '__pycache__').exists())

    def test_modified_payload_rejected_without_destination(self):
        transfer.pack(self.source, self.archive)
        with zipfile.ZipFile(self.archive) as archive:
            entries = {info.filename: archive.read(info) for info in archive.infolist()}
        entries['payload/model.stl'] = b'changed'
        with zipfile.ZipFile(self.archive, 'w') as archive:
            for name, data in entries.items():
                archive.writestr(name, data)
        with self.assertRaises(transfer.TransferError):
            transfer.restore(self.archive, self.root / 'restored')
        self.assertFalse((self.root / 'restored').exists())

    def test_unsafe_zip_names_rejected(self):
        for name in ('../escape', '/absolute', 'payload/../escape', 'payload\\evil',
                     'C:/escape', 'payload/file:stream', 'payload/CON', 'payload/file.',
                     'payload/./file', 'payload//file'):
            with self.subTest(name=name):
                self.crafted([name])
                with self.assertRaises(transfer.TransferError):
                    transfer.verify(self.archive)

    def test_duplicate_and_symlink_entries_rejected(self):
        self.crafted(['payload/name', 'payload/NAME'])
        with self.assertRaises(transfer.TransferError):
            transfer.verify(self.archive)
        with zipfile.ZipFile(self.archive, 'w') as archive:
            info = zipfile.ZipInfo('payload/link')
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(info, 'target')
            archive.writestr('manifest.json', '{}')
        with self.assertRaises(transfer.TransferError):
            transfer.verify(self.archive)

    def test_never_overwrites(self):
        transfer.pack(self.source, self.archive)
        before = self.archive.read_bytes()
        with self.assertRaises(transfer.TransferError):
            transfer.pack(self.source, self.archive)
        self.assertEqual(self.archive.read_bytes(), before)
        destination = self.root / 'restored'
        destination.mkdir()
        with self.assertRaises(transfer.TransferError):
            transfer.restore(self.archive, destination)

    def test_credentials_and_lock_rejected(self):
        for name, content in (('.env', 'secret'), ('private.pem', 'secret'),
                              ('private.key', 'secret'), ('.workflow.lock', ''),
                              ('notes.txt', 'sk-' + 'x' * 40)):
            with self.subTest(name=name):
                path = self.source / name
                path.write_text(content, encoding='utf-8')
                with self.assertRaises(transfer.TransferError):
                    transfer.pack(self.source, self.archive)
                self.assertFalse(self.archive.exists())
                path.unlink()

    def test_checkout_and_nested_output_rejected(self):
        with self.assertRaises(transfer.TransferError):
            transfer.pack(transfer.CHECKOUT, self.archive)
        with self.assertRaises(transfer.TransferError):
            transfer.pack(self.source, self.source / 'backup.zip')

    def test_source_symlink_rejected(self):
        link = self.source / 'linked'
        try:
            link.symlink_to(self.root / 'missing')
        except OSError:
            self.skipTest('Symlink privilege unavailable')
        with self.assertRaises(transfer.TransferError):
            transfer.pack(self.source, self.archive)

    def test_atomic_directory_publish_never_replaces_empty_destination(self):
        staging = self.root / 'staging'
        staging.mkdir()
        (staging / 'content').write_bytes(b'private')
        destination = self.root / 'destination'
        destination.mkdir()
        with self.assertRaises((OSError, transfer.TransferError)):
            transfer.publish_directory(staging, destination)
        self.assertTrue((staging / 'content').exists())
        self.assertEqual(list(destination.iterdir()), [])

    def test_unlisted_member_and_manifest_hash_tampering_rejected(self):
        self.crafted(['payload/unlisted'])
        with self.assertRaises(transfer.TransferError):
            transfer.verify(self.archive)
        self.crafted(['payload/data'], {'schema': 1, 'files': [
            {'path': 'data', 'size': 4, 'sha256': '0' * 64}]})
        with self.assertRaises(transfer.TransferError):
            transfer.verify(self.archive)

    def test_real_workflow_roundtrip_preserves_state_and_empty_folders(self):
        for relative in ('.', 'collection/nested-project'):
            project = self.source / relative
            workflow.init(project)
        before = {str(path.relative_to(self.source)): path.read_bytes()
                  for path in self.source.rglob('project.json')}
        transfer.pack(self.source, self.archive)
        destination = self.root / 'restored'
        transfer.restore(self.archive, destination)
        for relative in ('.', 'collection/nested-project'):
            project = destination / relative
            for folder in common.FOLDERS:
                self.assertTrue((project / folder).is_dir(), folder)
            state = common.load(project)
            self.assertEqual(workflow.next_step(state), 'generate-review-approve-images')
            self.assertEqual((project / 'project.json').read_bytes(),
                             before[str((project / 'project.json').relative_to(destination))])
            for command in ('status', 'report'):
                result = subprocess.run([sys.executable, str(transfer.CHECKOUT / 'scripts' / 'workflow.py'),
                                         command, str(project)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)


if __name__ == '__main__':
    unittest.main()
