"""Compare three local Z50 II clips without printing filenames or camera IDs."""
import argparse
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import struct
import subprocess
import tempfile

from phase19 import child, container, metadata, read_moov, require, UNITS


def settings(path):
    moov = read_moov(path)
    data = child(child(child(moov, b"udta"), b"NCDT"), b"NCTG")
    tags = metadata(data)
    size, _ = container(moov)
    require(size == (3840, 2160) == (tags[0x22][0], tags[0x23][0]), "Expected UHD")
    allowed = {0x0200001F: (7, 9), 0x0110920A: (5, 1), 0x0110829A: (5, 1),
               0x0110829D: (5, 1), 0x25: (3, 1), 0x02000023: (7, 108)}
    fields = {}
    # phase19.metadata has already checked type and record bounds.
    while data:
        tag, kind, count = struct.unpack_from(">IHH", data)
        end = 8 + count*UNITS[kind]
        if tag in allowed:
            require(tag not in fields and (kind, count) == allowed[tag], "Unrecognized field")
            fields[tag] = bytes(data[8:end])
        data = data[end:]
    require(fields.keys() == allowed.keys(), "Required Nikon fields missing")
    info = fields[0x0200001F]
    require(info[:4] == b"0200", "Unsupported VRInfo version")
    exposure, aperture, focal = [Fraction(*struct.unpack(">II", fields[tag]))
                                 for tag in (0x0110829A, 0x0110829D, 0x0110920A)]
    electronic = tags[0x1013][0]
    depth = int.from_bytes(fields[0x25], "big")
    control = fields[0x02000023][8:28].rstrip(b"\0 ")
    known = {b"VIVID": "Vivid", b"N-LOG": "N-Log", b"STANDARD": "Standard"}
    print("ElectronicVR", electronic, "VRInfo[4]", info[4], "VRInfo[6]", info[6])
    print("CropHiSpeed", *tags[0x0200001B])
    print("Rate", tags[0x16], "focal_mm", focal, "f_number", aperture,
          "exposure_s", exposure, "depth_tag", depth, "profile", known.get(control, "other"))
    return (electronic, info[4], info[6]), (tags[0x16], focal, exposure, aperture, depth, control)


def decode(path, dest):
    import numpy as np
    from phase20_scale import WIDTH, HEIGHT

    vf = f"scale={WIDTH}:{HEIGHT}:flags=area:in_range=full:out_range=full,format=gray"
    result = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
                             "-protocol_whitelist", "file", "-f", "mov", "-threads", "6",
                             "-i", str(path.resolve()), "-map", "0:v:0", "-an", "-vf", vf,
                             "-fps_mode", "passthrough", "-f", "rawvideo", "-n", str(dest)],
                            stderr=subprocess.PIPE)
    require(result.returncode == 0 and not result.stderr, "Local video decode failed")
    require(dest.stat().st_size >= 3*HEIGHT*WIDTH, "Clip too short")
    return np.memmap(dest, mode="r", dtype=np.uint8).reshape((-1, HEIGHT, WIDTH))


def movement(movie):
    import numpy as np
    from phase20_scale import spectrum, peak

    prev = spectrum(movie[0])
    delta = []
    for frame in movie[1:]:
        nxt = spectrum(frame)
        confidence, shift = peak(prev, nxt)
        delta.append(shift[0] if confidence[0] >= .10 else complex(float("nan"), 0))
        prev = nxt
    for label, series in [("step", delta), ("step_change", np.diff(delta))]:
        magnitudes = np.abs(series)
        valid = magnitudes[np.isfinite(magnitudes)]
        require(len(valid) > len(series)/2, "Insufficient inter-frame detail")
        print(f"{label} accepted={len(valid)}/{len(series)} "
              f"median_px={np.median(valid):.3f} p90_px={np.percentile(valid, 90):.3f}")


def measure(paths):
    from statistics import median
    from phase20_scale import compare

    Path("extracted").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="extracted") as folder:
        clips = [decode(path, Path(folder)/f"clip-{i}.gray") for i, path in enumerate(paths)]
        for i, movie in enumerate(clips, 1):
            print("Clip", i, "frames", len(movie), flush=True)
            movement(movie)
        pooled = {(i, j): [] for i, j in combinations(range(3), 2)}
        for offset in (10, 5):
            print("Start percent", offset)
            for i, j in combinations(range(3), 2):
                print("Pair", i+1, j+1, flush=True)
                pooled[i, j].extend(compare(clips[i], clips[j], offset))
        for (i, j), values in pooled.items():
            if len(values) >= 10:
                print(f"Pooled {i+1}/{j+1} accepted={len(values)}/19 median={median(values):.5f}")
            else:
                print(f"Pooled {i+1}/{j+1} insufficient accepted comparisons")
        del movie, clips


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true", help="Use FFmpeg, NumPy and Pillow")
    parser.add_argument("clips", type=Path, nargs=3,
                        help="Both off, electronic only, electronic plus normal optical VR")
    args = parser.parse_args()
    records = []
    for i, path in enumerate(args.clips, 1):
        print("Clip", i, flush=True)
        records.append(settings(path))
    if args.measure:
        require([x[0] for x in records] == [(0, 2, 0), (1, 2, 0), (1, 1, 1)],
                "Expected off, electronic only, then electronic plus normal optical VR")
        require(len({x[1] for x in records}) == 1, "Mismatched shooting settings")
        measure(args.clips)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, struct.error, ZeroDivisionError) as exc:
        raise SystemExit("Local inspection failed" if isinstance(exc, OSError) else str(exc))
