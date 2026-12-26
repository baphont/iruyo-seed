"""Unit tests using only a disposable synthetic disk. No QEMU, Codex or remote service."""
import hashlib
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from system.disk import Disk, decode, encode, offset

class Partitions(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.disk=Disk(self.temp.name)
        self.disk.create(b'linux',b'root',{'init':'factory'})
        self.factory=self.disk.read('FACTORY')

    def test_rotation(self):
        for step in ('a','b'):
            before=self.disk.read('SYSTEM')
            self.disk.install(encode(b'linux',b'root',{'init':step}))
            self.assertEqual(self.disk.read('BACKUP'),before)
        self.disk.restore('BACKUP')
        self.assertEqual(decode(self.disk.read('SYSTEM'))[2]['init'],'a')
        self.disk.restore('FACTORY')
        self.assertEqual(self.disk.read('SYSTEM'),self.factory)

    def test_corruption(self):
        with self.disk.path.open('r+b') as f:
            for name in ('SYSTEM','BACKUP'):
                f.seek(offset(name));f.write(bytes(512))
        for name in ('SYSTEM','BACKUP'):
            with self.assertRaises(ValueError):self.disk.read(name)
        self.disk.restore('FACTORY')
        self.assertEqual(self.disk.read('SYSTEM'),self.factory)

    def test_no_factory_overwrite(self):
        with self.assertRaises(ValueError):self.disk.write('FACTORY',self.factory)
        with self.assertRaises(FileExistsError):self.disk.create(b'',b'',{})
        with self.assertRaises(ValueError):self.disk.install(self.factory[:-1])
        self.assertEqual(self.disk.read('FACTORY'),self.factory)

if __name__=='__main__':unittest.main()
