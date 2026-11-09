import io
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable_source as p


class PortableSourceTests(unittest.TestCase):
    def test_reproducible_exact_allowlist_and_fresh_extract(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            a, b = root / 'a.tar.gz', root / 'b.tar.gz'
            first, second = p.build(p.MODULE, a), p.build(p.MODULE, b)
            self.assertEqual(first['sha256'], second['sha256'])
            files, manifest = p.verify(a, first['sha256'])
            self.assertEqual(set(files), set(p.ALLOWLIST) | {p.MANIFEST})
            self.assertNotIn('db_url', json.dumps(manifest))
            self.assertTrue(all(not x.startswith('.') and not x.startswith('test_') for x in files))
            dest = root / 'new'
            p.extract(a, first['sha256'], dest)
            for name in p.ALLOWLIST:
                self.assertEqual((dest / name).read_bytes(), (p.MODULE / name).read_bytes())
            with self.assertRaises(FileExistsError):
                p.extract(a, first['sha256'], dest)
            with self.assertRaises(ValueError):
                p.verify(a, '0' * 64)

    def test_traversal_and_links_never_extract(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for name, kind in [('../escape', tarfile.REGTYPE), ('config.py', tarfile.SYMTYPE)]:
                archive = root / ('bad' + str(kind) + '.tar.gz')
                with tarfile.open(archive, 'w:gz') as tar:
                    info = tarfile.TarInfo(name)
                    info.type = kind
                    info.linkname = '/etc/passwd' if kind == tarfile.SYMTYPE else ''
                    info.size = 0
                    tar.addfile(info, io.BytesIO(b''))
                with self.assertRaises(ValueError):
                    p.extract(archive, p.digest(archive.read_bytes()), root / 'destination')
                self.assertFalse((root / 'destination').exists())

    def test_source_symlink_denied(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / p.ALLOWLIST[0]).symlink_to(p.MODULE / p.ALLOWLIST[0])
            with self.assertRaises(ValueError):
                p.inventory(root)

    def test_relocated_extension_uses_its_own_cli(self):
        source = (p.MODULE / 'pi-extension/knowledge.ts').read_text()
        self.assertIn('new URL("../knowledge_cli.py", import.meta.url)', source)
        self.assertNotIn('/home/lazydino/', source)


if __name__ == '__main__':
    unittest.main()
