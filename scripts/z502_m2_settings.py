"""Generate a disposable settings-only SNOR_USER for a Z50 II C1.03 QEMU experiment.

No source images, camera data, Linux payload or network are used. Never flash this file.
Layout reference: BCLWC/z50ii-qemu 3a2568f, z50ii-tools/snor_user_build_z50ii.py.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import tempfile

SIZE = 0x2680000
# All positions here are offsets in the generated file.
ENDS = (0xbfffc, 0xdfffc, 0x2d8000, 0x3b7300, 0x43fff8, 0x45fff8,
        0x47fff8, 0x95fffc, 0x97fffc, 0xa1fffc)
CAPSEQ = 0x96bd20


def create(folder):
    data = bytearray(SIZE)
    for offset in ENDS:
        data[offset:offset+4] = b"ENDM"
    data[CAPSEQ] = 1
    path = folder / "settings-only.bin"
    with path.open("xb") as out:
        out.write(data)
    if path.read_bytes() != data:
        raise ValueError("Generated settings readback mismatch")
    return path, sha256(data).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="Existing local scratch directory")
    args = parser.parse_args()
    folder = Path(tempfile.mkdtemp(prefix="z502-settings-", dir=args.workspace))
    image, digest = create(folder)
    print("Synthetic QEMU settings only", image, SIZE, digest)
