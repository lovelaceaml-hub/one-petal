"""Recovery tests using fictitious data, with no production media."""
import os
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

os.environ.setdefault('ONE_PETAL_WORK', '.')
from .packs import archive, content, examine


class Packs(unittest.TestCase):
    def test_schedule(self):
        batches = list(content())
        self.assertEqual(len(batches), 11)
        frames = [int(Path(p).stem[1:]) for _,paths,_ in batches[2:8] for p in paths]
        self.assertEqual(frames, list(range(3535,3888)))
        self.assertEqual(len(batches[1][1]), 14)
        self.assertEqual(len(set(p for _,files,_ in batches for p in files)),
                         sum(len(files) for _,files,_ in batches))

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'asset').write_bytes(b'cloth')
            p = root/'set.zip'
            archive(p,['asset'],root,True)
            examine(p,['asset'],compare=root,restore=root/'new')
            self.assertEqual((root/'new/asset').read_bytes(),b'cloth')
            with self.assertRaises(FileExistsError):
                examine(p,['asset'],restore=root/'new')
            with self.assertRaises(FileExistsError):
                archive(p,['asset'],root,True)
            (root/'asset').write_bytes(b'other')
            with self.assertRaisesRegex(ValueError,'Source mismatch'):
                examine(p,['asset'],compare=root)

    def test_damage_and_unknown_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root/'set.zip'
            with ZipFile(p,'w') as z:
                z.writestr('asset',b'cloth')
                z.writestr('SHA256.txt','0'*64+'  asset\n')
            with self.assertRaisesRegex(ValueError,'Content mismatch'):
                examine(p,['asset'],restore=root/'out')
            self.assertFalse((root/'out').exists())
            with ZipFile(p,'a') as z:
                z.writestr('extra',b'example')
            with self.assertRaisesRegex(ValueError,'Unexpected'):
                examine(p,['asset'])


if __name__ == '__main__':
    unittest.main()
