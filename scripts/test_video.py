"""Independent arithmetic checks for the published video experiments.

These examples use only the standard library. They do not run the ARM guests,
read clips or simulate sensor timing.
"""
from fractions import Fraction
import unittest


def scale(value, source_max, target_max):
    return (value * target_max + source_max // 2) // source_max


def peak_luma(cells, bits):
    """Maximum of nine RGGB cells in one synthetic 6 x 6 block."""
    if bits not in (12, 14) or len(cells) != 9:
        raise ValueError("Expected nine 12-bit or 14-bit RGGB cells")
    limit = (1 << bits) - 1
    levels = []
    for red, g1, g2, blue in cells:
        if not all(0 <= v <= limit for v in (red, g1, g2, blue)):
            raise ValueError("Sample outside the selected bit depth")
        rgb = (red, (g1 + g2 + 1) // 2, blue)
        r, g, b = (scale(v, limit, 1023) for v in rgb)
        levels.append((218 * r + 732 * g + 74 * b + 512) // 1024)
    return max(levels)


def pcm_count(frames):
    """Phase 10 hypothesis for one group, in stereo sample frames."""
    if not 1 <= frames <= 15:
        raise ValueError("Expected one group of 1 to 15 video frames")
    ideal = Fraction(frames * 48000 * 1001, 30000)
    return 8 * (ideal // 8)


def layout(sizes):
    """Offsets relative to the start of the mdat payload. Excludes the box header."""
    if not 1 <= len(sizes) <= 4096 or any(n <= 0 for n in sizes):
        raise ValueError("Expected 1 to 4096 positive packet lengths")
    cursor = 8
    for i in range(0, len(sizes), 15):
        group = sizes[i:i+15]
        audio = cursor + sum(group)
        count = pcm_count(len(group))
        end = audio + 6 * count
        yield cursor, audio, count, end
        cursor = end


class VideoChecks(unittest.TestCase):
    def test_thresholds(self):
        # Quantize both the input and the threshold, as in the Phase 3 control.
        for threshold, first in ((921, 921), (1003, 1001)):
            cutoff = scale(threshold, 1023, 255)
            self.assertEqual(next(i for i in range(1024)
                                  if scale(i, 1023, 255) >= cutoff), first)

    def test_neutral_ramps(self):
        for bits, differences in ((12, 3072), (14, 12288)):
            limit = (1 << bits) - 1
            direct = [scale(i, limit, 1023) for i in range(limit + 1)]
            via8 = [scale(scale(i, limit, 255), 255, 1023) for i in range(limit + 1)]
            self.assertEqual((len(set(direct)), len(set(via8))), (1024, 256))
            self.assertEqual(sum(a != b for a, b in zip(direct, via8)), differences)

    def test_peak(self):
        for bits in (12, 14):
            limit = (1 << bits) - 1
            for position in range(9):
                cells = [(0, 0, 0, 0)] * 9
                cells[position] = (limit,) * 4
                self.assertEqual(peak_luma(cells, bits), 1023)
            for channel, expected in enumerate((218, 731, 74)):
                rgb = [0, 0, 0]
                rgb[channel] = limit
                r, g, b = rgb
                self.assertEqual(peak_luma([(r, g, g, b)] * 9, bits), expected)

    def test_buffer_size(self):
        # Three padded UHD mosaics and two independent 640 x 360 RGB24 surfaces.
        for bits, expected in ((12, 38810880), (14, 45031680)):
            stride = 3840 * bits // 8 + 16
            self.assertEqual(3 * stride * 2160 + 2 * 640 * 360 * 3, expected)

    def test_pcm_tail(self):
        # Three and nine are the two observed short groups. Others are predictions.
        for n, expected in ((3, 4800), (9, 14408), (15, 24024)):
            self.assertEqual(pcm_count(n), expected)
        for n in range(1, 16):
            self.assertEqual(pcm_count(n), 8 * ((n * 1001) // 5))

    def test_packet_layout(self):
        groups = list(layout([10] * 15 + [7, 11, 13]))
        self.assertEqual(groups, [(8, 158, 24024, 144302),
                                  (144302, 144333, 4800, 173133)])
        for bad in ([], [0], [1, -2], [1] * 4097):
            with self.assertRaises(ValueError):
                list(layout(bad))

    def test_av_duration(self):
        for frames, samples, gap_us in ((52, 83280, Fraction(200, 3)),
                                        (56, 89688, Fraction(100, 3))):
            total = sum(group[2] for group in layout([1] * frames))
            self.assertEqual(total, samples)
            gap = Fraction(frames * 1001, 30000) - Fraction(total, 48000)
            self.assertEqual(gap * 1_000_000, gap_us)


if __name__ == "__main__":
    unittest.main()
