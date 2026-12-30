#!/bin/bash
# Run in a dedicated Ubuntu ARM64 account after reviewing the local sources.
set -euo pipefail
cd "$(dirname "$0")/../emulator/ubuntu-m2"
sha256sum -c sources.sha256
work=$(mktemp -d "${TMPDIR:-/tmp}/z502-build.XXXXXXXX")
echo "Build directory: $work"
tar -xzf sources.tar.gz --no-same-owner -C "$work"
cd "$work"
mkdir obj
cd obj
export PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1
mapfile -t flags < ../options
../qemu/configure "${flags[@]}"
# Keep GCC 13's vector insertion diagnostic visible in nikon-he-forward.inc.
pyvenv/bin/meson configure -Dcpp_args=-Wno-error=stringop-overflow .
ninja -j"${JOBS:-4}" qemu-system-aarch64 qemu-img tests/tcg/plugins/libinsn.so
cd ..
for name in matrix shutter_lens touch; do
    gcc -O2 -Wall -Werror "tests/${name}_z502_contract.c" -o "test-$name"
done
mkdir -p "$HOME/m7"
mkdir "$HOME/m7/bin"
install -m 755 obj/qemu-system-aarch64 obj/qemu-img obj/tests/tcg/plugins/libinsn.so test-* "$HOME/m7/bin/"
