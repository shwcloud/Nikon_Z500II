"""Synthetic checks for selection, conversion and separation from the display."""
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from phase15 import (Clip, audio_bounds, check_selection, convert, digest,
                     encode_args, inverse, log3g10, make_cube, verified)


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.clip = Clip(Path('video'), '', None, None, 120, Fraction(30000,1001),
                         3840,2160,True,True,False)

    def test_selection(self):
        check_selection(self.clip,119,120,'source')
        for start,end,profile in [(0,0,'source'),(0,121,'rwg'),(-1,1,'source'),
                                  (False,3,'rwg'),(0,2,'custom')]:
            with self.assertRaises(ValueError):
                check_selection(self.clip,start,end,profile)

    def test_sample_rounding(self):
        a,b = audio_bounds(self.clip.fps,11,41)
        self.assertEqual((a,b), (17618,65666))
        self.assertEqual(b-a,48048)
        self.assertEqual(audio_bounds(self.clip.fps,41,42)[0],b)

    def test_neutral(self):
        for c in [0,451,452,619,1023]:
            result = convert([c/1023]*3)
            for v in result:
                self.assertAlmostEqual(v,log3g10(inverse(c/1023)),places=8)
        self.assertAlmostEqual(log3g10(.18),1/3,places=5)

    def test_cube_order(self):
        with TemporaryDirectory() as d:
            path = Path(d)/'color.cube'
            make_cube(path,3)
            rows=path.read_text().splitlines()
            self.assertEqual(len(rows),28)
            for row,vector in [(3,(1,0,0)),(7,(0,1,0)),(19,(0,0,1))]:
                values = [float(t) for t in rows[row].split()]
                self.assertEqual(values.index(max(values)), vector.index(1))
                for a,b in zip(values,convert(vector)):
                    self.assertAlmostEqual(a,b,places=8)

    def test_clean_path(self):
        for profile in ('source','rwg'):
            args = encode_args(self.clip,11,41,profile,Path('result'))
            filters = args[args.index('-vf')+1]
            self.assertIn('trim=start_frame=11:end_frame=41',filters)
            self.assertEqual('lut3d=' in filters, profile=='rwg')
            self.assertNotIn('overlay',filters)
            self.assertIn('atrim=start_sample=17618:end_sample=65666',args[args.index('-af')+1])
            self.assertIn('-n',args)
            self.assertIn('yuv422p10le',args)

    def test_without_audio(self):
        self.clip.audio=False
        self.assertNotIn('-af',encode_args(self.clip,0,1,'source',Path('result')))

    def test_checksum(self):
        with TemporaryDirectory() as d:
            path=Path(d)/'sample'
            path.write_bytes(b'alpha')
            sig=digest(path)
            verified(path,sig)
            path.write_bytes(b'bravo')
            with self.assertRaises(ValueError):
                verified(path,sig)


if __name__ == '__main__':
    unittest.main()
