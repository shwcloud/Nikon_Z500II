"""In-memory fixtures only. No firmware, QEMU process, or external packages."""
from struct import pack, pack_into
import unittest

from phase14_formats import elf_entry, fdt_header, image_header, pe_header, scan
from phase14_virt import sample, wait_for_marker


class TestStartup(unittest.TestCase):
    def setUp(self):
        self.base = 0x40200000
        self.elf = sample(self.base,0x9000000,65)

    def test_entry_is_not_file_offset(self):
        self.assertEqual(elf_entry(b'abc'+self.elf,3), (self.base+4,self.base,4103))
        self.assertEqual(scan(b'abc'+self.elf)[1], [('ELF',3)])

    def test_thumb_entry(self):
        header = pack('<16sHHI4I6H', b'\x7fELF\1\1\1',2,40,1,0x1001,52,0,0,52,32,1,0,0,0)
        segment = pack('<8I',1,84,0x1000,0x2000,4,4,5,4)
        self.assertEqual(elf_entry(header+segment+bytes(4)), (0x1001,0x2000,84))

    def test_elf_rejections(self):
        for pos, fmt, value in [(18,'H',62),(24,'Q',self.base+28),(32,'Q',5000),
                                (68,'I',4),(104,'Q',27),(112,'Q',3)]:
            data = bytearray(self.elf)
            pack_into('<'+fmt,data,pos,value)
            with self.subTest(offset=pos):
                self.assertIsNone(elf_entry(data))
        self.assertIsNone(elf_entry(self.elf[:-1]))

    def test_pe_linkage(self):
        data = bytearray(516)
        data[:2] = b'MZ'
        pack_into('<I',data,60,64)
        pack_into('<4sHH12xHH',data,64,b'PE\0\0',0xaa64,1,240,2)
        pack_into('<H14xI',data,88,0x20b,4096)
        pack_into('<III12xI',data,88+240+12,4096,4,512,0x20000000)
        self.assertEqual(scan(b'123'+data)[1],[('MZ',3)])
        self.assertFalse(pe_header(data[:-1],0))
        pack_into('<I',data,60,65)
        self.assertFalse(pe_header(data,0))

    def test_fdt_bounds(self):
        data = (pack('>10I',0xd00dfeed,72,56,72,40,17,16,0,0,16)
                + bytes(16) + pack('>4I',1,0,2,9))
        self.assertTrue(fdt_header(data))
        self.assertEqual(scan(b'!'+data)[1],[('FDT',1)])
        self.assertFalse(fdt_header(data[:-1]))
        self.assertFalse(fdt_header(data[:-1]+b'\xff'))

    def test_image_size(self):
        data = bytearray(80)
        data[56:60] = b'ARM\x64'
        pack_into('<Q',data,16,80)
        self.assertTrue(image_header(data,0))
        self.assertFalse(image_header(data[:-1],0))
        self.assertEqual(scan(b'!'+data)[1],[('Image',1)])

    def test_incomplete_and_decoy(self):
        for end in range(121):
            self.assertIsNone(elf_entry(self.elf[:end]))
        counts, matches = scan(b'MZ'*1730 + b'PE\0\0ARM\x64\x7fELF\xd0\x0d\xfe\xed')
        self.assertEqual(counts,dict(MZ=1730,PE=1,Image=1,ELF=1,FDT=1))
        self.assertEqual(matches,[])

    def test_immediate_marker(self):
        self.assertEqual(wait_for_marker(lambda: {'X06':14}), {'X06':14})

    def test_delayed_marker(self):
        states = iter([{}, {'X06':0}, {'X06':14}])
        self.assertEqual(wait_for_marker(lambda:next(states),pause=lambda _:None), {'X06':14})

    def test_bounded_wait(self):
        times = iter([0,0,0.5,1])
        with self.assertRaisesRegex(TimeoutError,'marker'):
            wait_for_marker(lambda:{'X06':13},timeout=1,now=lambda:next(times),pause=lambda _:None)


if __name__ == '__main__':
    unittest.main()
