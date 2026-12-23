"""Compare bare and ELF-directed startup on QEMU virt with a generated program only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
from struct import pack
import subprocess as sp
import tempfile
import threading
from time import monotonic, sleep

from phase14_formats import elf_entry, fdt_header
from test_qemu_trace import command


def check(ok, description):
    if not ok:
        raise ValueError(description)


def sample(address, uart, letter):
    """ELF64 with a single segment and an entry four bytes beyond its base."""
    check(address % 4096 == 0 and uart == 0x9000000 and letter in (65, 66), 'Invalid fixture')
    # Guard loop, MRS X4,CurrentEL, MOV UART, MOV byte, STR byte, MOV X6,#14, B .
    code = pack('<7I', 0x14000000, 0xd5384244, 0xd2a12000,
                0x52800001 | letter << 5, 0xb9000001, 0xd28001c6, 0x14000000)
    ident = b'\x7fELF\2\1\1'.ljust(16, b'\0')
    header = pack('<16sHHI3QI6H', ident, 2, 183, 1, address+4, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    load = pack('<II6Q', 1, 5, 4096, address, address, len(code), len(code), 4096)
    return (header+load).ljust(4096, b'\0') + code


def layout(tree, mib):
    check(fdt_header(tree.read_bytes()), 'Unexpected DTB layout')

    def prop(node, key, fmt='s'):
        return sp.check_output(['fdtget', '-t'+fmt, tree, node, key], text=True, timeout=5).strip()

    def reg(node):
        words = [int(x,16) for x in prop(node,'reg','x').split()]
        check(len(words) >= 4 and len(words) % 4 == 0, 'Incomplete reg tuple')
        return tuple((a << 32) + b for a,b in zip(words[::2], words[1::2]))

    check(prop('/', 'compatible') == 'linux,dummy-virt', 'Expected virt')
    check(prop('/cpus/cpu@0', 'compatible') == 'arm,cortex-a53', 'Unexpected CPU')
    check('arm,pl011' in prop('/pl011@9000000','compatible').split(), 'Expected PL011')
    check('arm,gic-v3' in prop('/intc@8000000','compatible').split(), 'Expected GICv3')
    start, size = reg('/memory@40000000')
    uart, span = reg('/pl011@9000000')
    gic = reg('/intc@8000000')
    check((start,size) == (0x40000000,mib << 20), 'RAM differs from configuration')
    check((uart,span) == (0x9000000,4096) and gic[0] == 0x8000000, 'Unexpected devices')
    print(f'virt DTB RAM={start:#x}+{size:#x} PL011={uart:#x} GICv3={gic[0]:#x}')
    return start, size, uart


def wait_for_marker(read, timeout=2, now=monotonic, pause=sleep):
    end = now() + timeout
    while now() < end:
        state = read()
        if state.get('X06') == 14:
            return state
        pause(0.005)
    raise TimeoutError('Synthetic completion marker absent')


def exercise(args, expected_el, base=None, serial=None, letter=None, direct=False):
    with sp.Popen(args + ['-S','-qmp','stdio'], stdin=sp.PIPE, stdout=sp.PIPE,
                  text=True) as proc:
        guard = threading.Timer(15, proc.kill)
        guard.start()
        try:
            check('QMP' in json.loads(proc.stdout.readline()), 'No greeting')
            command(proc,'qmp_capabilities')
            check(not command(proc,'query-block') and not command(proc,'query-status')['running'],
                  'Unexpected disk or running processor')

            def state():
                text = command(proc,'human-monitor-command', **{'command-line':'info registers'})
                regs = {k:int(v,16) for k,v in re.findall(r'(PC|X\d\d)=([0-9a-fA-F]+)',text)}
                check(f'EL{expected_el}h' in text, 'Unexpected PSTATE')
                return regs

            initial = state()
            if base is None:
                print(f'Paused without loader PC={initial["PC"]:#x} EL{expected_el}')
                check(initial['PC'] == 0, 'Unexpected bare PC')
            elif not direct:
                check(initial['PC'] == 0, 'Loading alone changed PC')
                ram = serial.parent/'loaded.bin'
                command(proc,'pmemsave',val=base,size=28,filename=str(ram))
                check(ram.read_bytes() == sample(base,0x9000000,letter)[4096:], 'Wrong RAM bytes')
                print(f'Paused with ELF, no CPU selected PC=0x0 RAM={base:#x} matched 28 bytes')
            else:
                for cycle in (1, 2):
                    if cycle == 2:
                        command(proc,'system_reset')
                    check(state()['PC'] == base+4, 'Unexpected loader PC')
                    ram = serial.parent/f'cycle-{cycle}.bin'
                    command(proc,'pmemsave',val=base,size=28,filename=str(ram))
                    check(ram.read_bytes() == sample(base,0x9000000,letter)[4096:], 'Wrong RAM bytes')
                    command(proc,'cont')
                    wait_for_marker(state)
                    command(proc,'stop')
                    final = state()
                    check(final['PC'] == base+24 and final['X04'] == expected_el << 2 and
                          final['X06'] == 14, 'Unexpected terminal state')
                    check(serial.read_bytes() == bytes([letter])*cycle, 'Unexpected UART transcript')
                    print(f'Cycle={cycle} initial={base+4:#x} terminal={final["PC"]:#x} '
                          f'CurrentEL={final["X04"]:#x} marker=14 UART={chr(letter)*cycle}')
            command(proc,'quit')
            check(proc.wait(timeout=3) == 0, 'QEMU exit')
        finally:
            guard.cancel()
            if proc.poll() is None:
                proc.kill()
            guard.join()


def run(binary, folder):
    binary = Path(binary).resolve()
    before = sha256(binary.read_bytes()).hexdigest()
    print(sp.check_output([binary,'--version'],text=True,timeout=5).splitlines()[0],before)
    for secure, mib, el, letter in [('off',128,1,65),('on',128,3,65),('on',256,3,66)]:
        work = folder / (secure+str(mib))
        work.mkdir()
        tree, guest, serial = work/'virt.dtb', work/'sample.elf', work/'uart.txt'
        flags = ['-nodefaults','-display','none','-nic','none','-accel','tcg',
                 '-cpu','cortex-a53','-m',str(mib)]
        model = 'virt,gic-version=3,virtualization=off,secure='+secure
        args = [binary,*flags,'-machine',model]
        print(model, 'MiB', mib)
        sp.run([binary,*flags,'-machine',model+',dumpdtb='+str(tree),'-serial','null'],
               check=True,timeout=10)
        start, size, uart = layout(tree, mib)
        exercise(args+['-serial','null'],el)
        base = start + (2 if mib == 128 else 4)*1024*1024
        data = sample(base, uart, letter)
        check(elf_entry(data) == (base+4,base,4100) and base+28 <= start+size,
              'Unexpected ELF layout')
        guest.write_bytes(data)
        print('Generated ELF SHA-256',sha256(data).hexdigest())
        exercise(args+['-serial','null','-device',f'loader,file={guest}'],
                 el,base,serial,letter)
        exercise(args+['-serial','file:'+str(serial),'-device',f'loader,file={guest},cpu-num=0'],
                 el,base,serial,letter,direct=True)
        check(guest.read_bytes() == data,'Fixture changed')
    check(sha256(binary.read_bytes()).hexdigest() == before, 'QEMU changed')
    print('PASS. Generated ELF only. No physical target, vendor firmware or disks.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--qemu', default=shutil.which('qemu-system-aarch64'))
    options = cli.parse_args()
    if not options.qemu:
        cli.error('qemu-system-aarch64 required')
    with tempfile.TemporaryDirectory(prefix='virt14-') as directory:
        run(options.qemu, Path(directory))
