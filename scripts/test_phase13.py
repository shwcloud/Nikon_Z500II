"""Regression tests for the synthetic boot controls. No camera files or QEMU."""
import struct
import unittest

from phase13_boot import (MARK, BLOCK, SIGNATURES, container, markers, nisi_layout,
                          stage0, stage3, start_image)
from phase13_build import corrected
from phase13_boot import offsets


class TestBoot(unittest.TestCase):
    def test_signatures(self):
        for name,(offset,sig) in SIGNATURES.items():
            self.assertIn((name,offset+3,3),list(markers(bytes(offset+3)+sig)))
        self.assertIn(('arm64 Image',0,None),list(markers(b'ARM\x64')))
        self.assertEqual(list(offsets(b'xxxx',b'xx')),[0,1,2])

    def test_directory(self):
        parts = [stage3(),bytes(BLOCK+1),b'end']
        data = container(parts)
        rows = nisi_layout(data,0,len(data))
        self.assertEqual([data[a:b] for a,b in rows],parts)
        self.assertEqual(len(data),5*BLOCK)
        self.assertIn(('arm64 Image',BLOCK+56,BLOCK),list(markers(data)))
        self.assertIsNone(nisi_layout(data,0,len(data)-1))

    def test_bad_parts(self):
        for parts in ([], [b''], [b'Z']*9):
            with self.assertRaises(ValueError):
                container(parts)

    def test_signal(self):
        self.assertEqual(len(stage0(MARK)),48)
        self.assertNotEqual(stage0(MARK),stage0(b'MASTER!\0'))
        self.assertEqual(stage0(MARK),start_image(MARK,'nikon-z63','partida'))

    def test_table(self):
        data = start_image(MARK,'nikon-zf','partida')
        self.assertEqual(data[:48],stage0(MARK))
        self.assertEqual(struct.unpack('<4Q',data[0x4000:]),
                         (0xd080014,0xd0a0014,0xd0c0014,0xd0e0014))
        self.assertEqual(start_image(MARK,'nikon-zf','sem-tabela'),stage0(MARK))

    def test_source_change_is_scoped(self):
        unit = '#include "target/arm/cpu.h"\n    arm_emulate_firmware_reset(cs, 1);'
        self.assertEqual(corrected(unit).count('arm_rebuild_hflags('),1)
        for bad in ('',unit+unit,corrected(unit)):
            with self.assertRaises(ValueError):
                corrected(bad)
