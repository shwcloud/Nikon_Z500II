"""Estimate relative framing from corresponding scene detail. Uses no camera API."""
from pathlib import Path
import argparse
from itertools import combinations
import numpy as np
from PIL import Image

WIDTH, HEIGHT = 960, 540
CENTER = (WIDTH-1)/2 + 1j*(HEIGHT-1)/2


def spectrum(a):
    y, x = a.shape[-2:]
    win = np.outer(np.hanning(y), np.hanning(x))**0.35
    a = a.astype(float)
    hp = 4*a - sum(np.roll(a, d, axis) for d in (-1, 1) for axis in (-1, -2))
    return np.fft.rfft2(win*hp)


def peak(a, b):
    cross = b * a.conj()
    score = np.fft.irfft2(cross / np.maximum(abs(cross), 1e-7))
    y, x = score.shape[-2:]
    score = score.reshape(-1, y, x)
    k = np.arange(len(score))
    v, u = np.unravel_index(score.reshape(len(score), -1).argmax(axis=1), (y, x))
    top = score[k, v, u]

    def offset(before, after):
        return (after-before) / np.maximum(2*(2*top-before-after), 1e-10)

    dx = offset(score[k, v, u-1], score[k, v, (u+1) % x])
    dy = offset(score[k, v-1, u], score[k, (v+1) % y, u])
    delta = (u+x//2) % x - x//2 + dx + 1j*((v+y//2) % y - y//2 + dy)
    return top, delta


def seeds(source, target):
    small = Image.Resampling.BILINEAR
    b = spectrum(np.asarray(Image.fromarray(target).resize((320, 180), small)))
    image = Image.fromarray(source)
    ranked = []
    for step in range(90, 141):
        w, h = round(3.2*step), round(1.8*step)
        x, y = (w-320)//2, (h-180)//2
        a = np.asarray(image.resize((w, h), small).crop((x, y, x+320, y+180)))
        strength, displacement = peak(spectrum(a), b)
        corr = ((w-320)/2 - x) + 1j*((h-180)/2 - y)
        ranked.append((strength[0], step, 3*(displacement[0]+corr)))
    for _, step, d in sorted(ranked, reverse=True)[:3]:
        yield step/100, d
        if abs(d.imag) > HEIGHT*.28:
            yield step/100, d - 1j*np.sign(d.imag)*HEIGHT
        if abs(d.real) > WIDTH*.28:
            yield step/100, d - np.sign(d.real)*WIDTH


def sample(frame, coords):
    x, y = coords.real, coords.imag
    i, j = x.astype(int), y.astype(int)
    dx, dy = x-i, y-j
    return ((1-dy)*((1-dx)*frame[j, i]+dx*frame[j, i+1]) +
            dy*((1-dx)*frame[j+1, i]+dx*frame[j+1, i+1]))


def refine(source, target, scale, translation, n):
    # Complex numbers represent 2-D coordinates and similarity transforms.
    side = 64
    y, x = np.mgrid[52:HEIGHT-50:n, 52:WIDTH-50:n]
    original = (x + 1j*y).ravel()
    predicted = scale*(original-CENTER) + CENTER + translation
    pad = 34*(abs(scale.real)+abs(scale.imag))+2
    valid = ((predicted.real > pad) & (predicted.real < WIDTH-pad) &
             (predicted.imag > pad) & (predicted.imag < HEIGHT-pad))
    if valid.sum() < 8:
        return None
    z = original[valid]
    w = predicted[valid]
    dy, dx = np.mgrid[-32:32, -32:32]
    a = source[z.imag.astype(int)[:, None, None]+dy, z.real.astype(int)[:, None, None]+dx]
    b = sample(target, w[:, None, None]+scale*(dx+1j*dy))
    score, shift = peak(spectrum(a), spectrum(b))
    good = (score > .085) & (abs(shift) < side/3) & (a.std(axis=(1, 2)) > 2)
    z = z[good]-CENTER
    w = w[good]-CENTER + scale*shift[good]
    if len(z) < 8:
        return None
    # Fit independent two-point hypotheses and refit the largest consensus.
    i, j = np.triu_indices(len(z), 1)
    ok = abs(z[i]-z[j]) > 160
    i, j = i[ok], j[ok]
    if not len(i):
        return None
    if len(i) > 800:
        pick = np.linspace(0, len(i)-1, 800, dtype=int)
        i, j = i[pick], j[pick]
    p = (w[j]-w[i])/(z[j]-z[i])
    t = w[i]-p*z[i]
    errors = abs(p[:, None]*z+t[:, None]-w)
    mask = errors[(errors < 2).sum(axis=1).argmax()] < 2
    for tol in (1.8, 1.3, 1.3):
        if mask.sum() < 8:
            return None
        u, v = z[mask], w[mask]
        s = np.vdot(u-u.mean(), v-v.mean()) / np.vdot(u-u.mean(), u-u.mean())
        d = v.mean()-s*u.mean()
        residual = abs(s*z+d-w)
        mask = residual < tol
    if mask.sum() < 8 or np.ptp(z.real[mask]) < 200 or np.ptp(z.imag[mask]) < 100:
        return None
    return s, d, int(mask.sum()), float(np.median(residual[mask]))


def register(a, b):
    best = None
    for scale, translation in seeds(a, b):
        trial = refine(a, b, scale, translation, 74)
        if trial and (best is None or trial[2] > best[2]):
            best = trial
    if best:
        return refine(a, b, best[0], best[1], 52)


def compare(a, b, start=10):
    ratios = []
    positions = range(start, 100, 10)
    for percent in positions:
        first, second = [m[round((len(m)-1)*percent/100)] for m in (a, b)]
        result = register(first, second)
        if not result:
            print(percent, "insufficient agreement")
            continue
        scale, d, n, err = result
        reverse = refine(second, first, 1/scale, -d/scale, 55)
        if not reverse or abs(1-abs(reverse[0]*scale)) > .005:
            print(percent, "reverse check failed")
            continue
        ratios.append(abs(scale))
        print(f"{percent}% ratio={abs(scale):.5f} reverse={1/abs(reverse[0]):.5f} "
              f"patches={n} median_error_px={err:.3f}")
    if len(ratios) <= len(positions)//2:
        print("Insufficient accepted comparisons")
    else:
        print(f"accepted={len(ratios)}/{len(positions)} median={np.median(ratios):.5f} "
              f"range={min(ratios):.5f}..{max(ratios):.5f}")
    return ratios


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs=3, help="960x540 gray8 luma streams")
    parser.add_argument("--interleaved", action="store_true", help="Use 5, 15, ... 95 percent")
    args = parser.parse_args()
    clips = [np.memmap(p, dtype=np.uint8, mode="r").reshape(-1, HEIGHT, WIDTH)
             for p in args.files]
    for i, j in combinations(range(3), 2):
        print("Pair", i+1, j+1, flush=True)
        compare(clips[i], clips[j], 5 if args.interleaved else 10)
