import io
import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import verify_oci as v

class OCIValidationTests(unittest.TestCase):
    def test_digest_known_value(self):
        self.assertEqual(v.digest(b'abc'),'sha256:ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
    def test_tar_hashes(self):
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode='w:gz') as t:
            f=tarfile.TarInfo('./deployment.yaml'); f.size=3
            t.addfile(f,io.BytesIO(b'abc'))
        self.assertEqual(v.tar_hashes(buf.getvalue()),{'deployment.yaml':v.digest(b'abc')})
    @patch('verify_oci.urlopen')
    def test_corrupt_blob_rejected(self, mock):
        mock.return_value.__enter__.return_value.read.return_value=b'changed'
        with self.assertRaisesRegex(ValueError,'Digest o tamaño'):
            v.read_blob('tape-packed','blobs',{'digest':v.digest(b'original')})
    def test_nonlocal_ref_rejected(self):
        with self.assertRaises(ValueError):
            v.check('https://example.org',Path('out'),Path('att'))
