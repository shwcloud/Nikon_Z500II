"""Read only geometry and timing from local Z50II hvc1 recordings. No uploads."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import re
import struct
import subprocess

UNITS = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 8: 2, 9: 4, 10: 8}
# Nikon NCTG tags. The model is checked locally and never printed.
TAGS = {2: (2, None), 0x16: (5, 1), 0x22: (3, 1), 0x23: (3, 1),
        0x1013: (3, 1), 0x0200001B: (3, 7)}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def boxes(data):
    while data:
        require(len(data) >= 8, "Truncated atom")
        size, kind = struct.unpack_from(">I4s", data)
        require(8 <= size <= len(data), "Unsupported atom size")
        yield kind, data[8:size]
        data = data[size:]


def child(data, key):
    items = [value for kind, value in boxes(data) if kind == key]
    require(len(items) == 1, "Expected one " + key.decode() + " atom")
    return items[0]


def read_moov(path):
    with path.open("rb") as f:
        for kind, limit in ((b"ftyp", 4096), (b"moov", 64 * 1024 * 1024)):
            size, found = struct.unpack(">I4s", f.read(8))
            require(found == kind and 8 <= size <= limit, "Unsupported recording layout")
            data = f.read(size - 8)
            require(len(data) == size - 8, "Short atom")
    return memoryview(data)


def metadata(data):
    values = {}
    while data:
        require(len(data) >= 8, "Short Nikon field")
        tag, kind, count = struct.unpack_from(">IHH", data)
        require(kind in UNITS, "Unknown Nikon field type")
        end = 8 + count * UNITS[kind]
        require(end <= len(data), "Truncated Nikon field")
        if tag in TAGS:
            t, n = TAGS[tag]
            require(tag not in values and t == kind and n in (None, count), "Invalid Nikon tag")
            raw = data[8:end]
            if tag == 2:
                require(bytes(raw).rstrip(b"\0 ") == b"NIKON Z50_2", "Expected Z50II")
                values[tag] = True
            elif tag == 0x16:
                values[tag] = Fraction(*struct.unpack(">II", raw))
            else:
                values[tag] = struct.unpack(">" + "H" * count, raw)
        data = data[end:]
    require(values.keys() == TAGS.keys(), "Missing required geometry tags")
    return values


def container(moov):
    tracks = []
    for kind, track in boxes(moov):
        if kind != b"trak":
            continue
        media = child(track, b"mdia")
        if child(media, b"hdlr")[8:12] == b"vide":
            tracks.append((track, media))
    require(len(tracks) == 1, "Expected one video track")
    track, media = tracks[0]
    tkhd = child(track, b"tkhd")
    require(len(tkhd) in (84, 96), "Unsupported track header")
    track_size = struct.unpack(">II", tkhd[-8:])
    stsd = child(child(child(media, b"minf"), b"stbl"), b"stsd")
    require(struct.unpack_from(">I", stsd, 4)[0] == 1, "Multiple sample descriptions")
    sample = child(stsd[8:], b"hvc1")
    dimensions = struct.unpack_from(">HH", sample, 24)
    require(track_size == tuple(x << 16 for x in dimensions), "Track display size differs")
    children = {k for k, _ in boxes(sample[78:])}
    require(b"hvcC" in children, "Missing HEVC configuration")
    return dimensions, {"clap": b"clap" in children, "pasp": b"pasp" in children,
                        "tapt": any(k == b"tapt" for k, _ in boxes(track))}


def check_video(path, size):
    # Limit the inputs to local files and do not forward raw tool logs.
    frames = subprocess.run([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", "mov",
        "-select_streams", "v:0", "-show_entries", "frame=width,height,pix_fmt",
        "-of", "json", str(path.resolve())], capture_output=True)
    require(frames.returncode == 0 and not frames.stderr, "Frame verification failed")
    items = json.loads(frames.stdout)["frames"]
    require(items and all((f["width"], f["height"]) == size for f in items),
            "Frame dimensions vary or differ from sample description")
    names = ("pic_width_in_luma_samples", "pic_height_in_luma_samples",
             "conformance_window_flag", "default_display_window_flag",
             "aspect_ratio_info_present_flag")
    pattern = re.compile(rb"\s(" + b"|".join(s.encode() for s in names) +
                         rb")\s+[01]+\s+=\s+(\d+)")
    hits = {s: Counter() for s in names}
    with subprocess.Popen([
        "ffmpeg", "-nostdin", "-v", "verbose", "-protocol_whitelist", "file",
        "-f", "mov", "-i", str(path.resolve()), "-map", "0:v:0", "-c:v", "copy",
        "-bsf:v", "trace_headers", "-f", "null", "-"],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) as proc:
        for line in proc.stderr:
            m = pattern.search(line)
            if m:
                hits[m[1].decode()][int(m[2])] += 1
        require(proc.wait() == 0, "Header check failed")
    for key, value in zip(names, size):
        require(set(hits[key]) == {value}, "SPS size mismatch")
    print("Decoded", len(items), "frames", sorted({f["pix_fmt"] for f in items}))
    for key in names:
        print(key, dict(hits[key]) if hits[key] else "not signalled")


def examine(path, full):
    moov = read_moov(path)
    tags = metadata(child(child(child(moov, b"udta"), b"NCDT"), b"NCTG"))
    size, extra = container(moov)
    require(size == (tags[0x22][0], tags[0x23][0]), "Nikon and track dimensions differ")
    mode, width, height, w, h, x, y = tags[0x0200001B]
    require(w > 0 and h > 0 and x+w <= width and y+h <= height, "Invalid crop rectangle")
    print("Crop code", mode, "reference", width, height, "crop", w, h, "origin", x, y)
    print("Margins L T R B", x, y, width-x-w, height-y-h)
    print("NCTG, tkhd and hvc1 agree", *size, "NCTG rate", tags[0x16])
    print("Electronic VR tag", tags[0x1013][0], "optional atoms", extra)
    print("Nominal pixels", w*h, "aspect", Fraction(w, h), "output", Fraction(*size))
    if full:
        check_video(path, size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Decode frames and inspect HEVC headers")
    parser.add_argument("clips", nargs="+", type=Path)
    args = parser.parse_args()
    for i, clip in enumerate(args.clips, 1):
        print("Clip", i, flush=True)
        try:
            examine(clip, args.full)
        except (OSError, ValueError, struct.error, KeyError, ZeroDivisionError) as exc:
            raise SystemExit("Local inspection failed" if isinstance(exc, OSError) else str(exc))
