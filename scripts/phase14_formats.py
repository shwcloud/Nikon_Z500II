"""Small, read-only format checks. A plausible header never authorizes execution."""
from struct import unpack_from

MAGIC = {'ELF': b'\x7fELF', 'MZ': b'MZ', 'PE': b'PE\0\0',
         'FDT': bytes.fromhex('d00dfeed'), 'Image': b'ARM\x64'}


def elf_entry(data, base=0):
    """Return (virtual entry, segment physical address, file offset) for ARM ET_EXEC."""
    size = len(data) - base
    if base < 0 or size < 52 or data[base:base+4] != MAGIC['ELF']:
        return None
    spec = {1: (40, 52, 32, 'I'), 2: (183, 64, 56, 'Q')}.get(data[base+4])
    if not spec or data[base+5:base+7] != b'\1\1':
        return None
    machine, hdr, stride, word = spec
    if size < hdr or unpack_from('<HHI', data, base+16) != (2, machine, 1):
        return None
    entry, ph = unpack_from('<'+word*2, data, base+24)
    eh, ps, count = unpack_from('<HHH', data, base+hdr-12)
    if (eh, ps) != (hdr, stride) or ph < hdr or not 1 <= count <= 256 or ph+ps*count > size:
        return None
    found = []
    for i in range(count):
        off = base + ph + ps*i
        if word == 'Q':
            kind, flags, start, va, pa, filesz, memsz, align = unpack_from('<II6Q', data, off)
        else:
            kind, start, va, pa, filesz, memsz, flags, align = unpack_from('<8I', data, off)
        if kind != 1:
            continue
        if filesz > memsz or start+filesz > size or max(va, pa)+memsz > 1 << (64 if word=='Q' else 32):
            return None
        if align > 1 and (align & (align-1) or (va-start) % align):
            return None
        delta = (entry if word == 'Q' else entry & ~1) - va
        if flags & 1 and 0 <= delta < filesz:
            found.append((entry, pa, base + start + delta))
    return found[0] if len(found) == 1 else None


def pe_header(data, base):
    """Screen little-endian ARM PE files with a DOS stub and file-backed entry."""
    size = len(data)-base
    if base < 0 or size < 64 or data[base:base+2] != b'MZ':
        return False
    pe, = unpack_from('<I', data, base+60)
    if pe < 64 or pe+24 > size or data[base+pe:base+pe+4] != MAGIC['PE']:
        return False
    arch, count, opt, flags = unpack_from('<HH12xHH', data, base+pe+4)
    expected = {0x1c0: 0x10b, 0x1c2: 0x10b, 0x1c4: 0x10b, 0xaa64: 0x20b}.get(arch)
    table = pe + 24 + opt
    if not expected or not 1 <= count <= 96 or not flags & 2 or opt < 20 or table+40*count > size:
        return False
    magic, entry = unpack_from('<H14xI', data, base+pe+24)
    if magic != expected or not entry:
        return False
    hits = 0
    for i in range(count):
        va, length, raw, attr = unpack_from('<III12xI', data, base+table+40*i+12)
        if raw+length > size:
            return False
        if attr & 0x20000000 and va <= entry < va+length:
            hits += 1
    return hits == 1


def fdt_header(data, base=0):
    """Check bounds and first/last structure tokens for the v17 DTB layout."""
    if base < 0 or base+40 > len(data) or data[base:base+4] != MAGIC['FDT']:
        return False
    total, tree, strings, reserve, ver, compat, _, ns, nt = unpack_from('>9I',data,base+4)
    if not (ver == 17 and compat <= ver and 40 <= reserve and reserve % 8 == 0
            and reserve+16 <= tree and tree % 4 == 0 and nt >= 16 and nt % 4 == 0
            and tree+nt <= strings and strings+ns <= total <= len(data)-base):
        return False
    return (unpack_from('>I',data,base+tree)[0] == 1 and
            unpack_from('>I',data,base+tree+nt-4)[0] == 9)


def image_header(data, base):
    if base < 0 or base+64 > len(data) or data[base+56:base+60] != MAGIC['Image']:
        return False
    length, = unpack_from('<Q',data,base+16)
    return 64 <= length <= len(data)-base


def scan(data):
    """Count all markers, including unaligned ones. Retain only screened offsets."""
    counts = {}
    matches = []
    for name, pattern in MAGIC.items():
        start, count = 0, 0
        while (pos := data.find(pattern, start)) >= 0:
            start = pos + 1
            count += 1
            base = pos-56 if name == 'Image' else pos
            if ((name == 'ELF' and elf_entry(data, base) is not None)
                    or (name == 'MZ' and pe_header(data, base))
                    or (name == 'FDT' and fdt_header(data, base))
                    or (name == 'Image' and image_header(data, base))):
                matches.append((name, base))
        counts[name] = count
    return counts, matches
