"""Generated tests only. No NX Tether, camera, or FFmpeg required."""
from collections import Counter
import unittest

from phase14b_profiles import Summary
from phase14c_compare import MENU, differences, paired
from phase14c_prores import CROP_H, CROP_W, FRAMES, contrast, measure, pattern


class TestComparison(unittest.TestCase):
    def test_difference_is_by_distinct_name(self):
        old = Summary(Counter(['A','A','B']), {}, ())
        new = Summary(Counter(['B','B','C']), {}, ())
        self.assertEqual(differences(old,new), ({'B'},{'C'},{'A'}))

    def test_unpaired_profile(self):
        keys = {(m,'2.0'):None for m in MENU}
        with self.assertRaises(ValueError):
            paired(keys, keys)
        wider = dict(keys)
        wider['Z50_2','1.0'] = None
        with self.assertRaises(ValueError):
            paired(wider,keys)
        self.assertEqual(len(paired(wider, wider)), 7)


class TestChroma(unittest.TestCase):
    @staticmethod
    def sequence(average):
        return b''.join(pattern(i % 2, average, CROP_W, CROP_H) for i in range(FRAMES))

    def test_plane_layout(self):
        frame = pattern(0, False, 8, 4)
        self.assertEqual(len(frame),128)
        self.assertEqual(contrast(frame[64:96], 4, 4),192)
        self.assertEqual(contrast(frame[96:], 4, 4),-192)
        self.assertEqual(frame[:64],pattern(1,True,8,4)[:64])

    def test_both_paths(self):
        for avg, expected in ((True,0), (False,192)):
            self.assertEqual(measure(self.sequence(avg),avg),(expected,expected))

    def test_reject_lost_chroma_and_wrong_order(self):
        with self.assertRaises(ValueError):
            measure(self.sequence(True),False)
        seq = self.sequence(False)
        stride = len(seq)//FRAMES
        with self.assertRaises(ValueError):
            measure(seq[stride:]+seq[:stride],False)

    def test_reject_bad_length(self):
        with self.assertRaises(ValueError):
            measure(self.sequence(False)[:-1],False)
        with self.assertRaises(ValueError):
            pattern(0,False,7,4)


if __name__ == '__main__':
    unittest.main()
