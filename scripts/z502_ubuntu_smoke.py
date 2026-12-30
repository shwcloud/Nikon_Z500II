"""Offline tests inside the Ubuntu ARM64 lab. No camera or Nikon payloads."""
import hashlib
import json
import platform
from pathlib import Path
import subprocess as sp
import tempfile
import time

from z502_m2_settings import create

BIN = Path.home() / 'm7/bin'
QEMU = BIN / 'qemu-system-aarch64'
OPTS = ['-cpu', 'cortex-a53', '-accel', 'tcg,thread=single', '-nodefaults',
        '-no-user-config', '-nic', 'none', '-display', 'none', '-S']


def require(value, message):
    if not value:
        raise RuntimeError(message)


def test_parent(work):
    image, digest = create(work)
    require(digest == '7175a25b700036bcb42b5829ece00967976e3c6cf47d4c6b1050aa6f39b62907',
            'Synthetic input mismatch')
    # This tiny open program reads the first marker and parks the A53.
    code = '.text\nldr x1, =0x45a3fffc\nldr w2, [x1]\nmov w0, #0x2626\n1: wfi\nb 1b\n'
    sp.run(['as', '-o', 'probe.o'], input=code, text=True, cwd=work, check=True)
    sp.run(['objcopy', '-O', 'binary', '-j', '.text', 'probe.o', 'probe.bin'], cwd=work, check=True)
    model = 'nikon-z63,mcu-peer=off,snor-user=' + image.name
    with sp.Popen([QEMU, '-M', model, *OPTS, '-smp', '4', '-bios', 'probe.bin', '-qmp', 'stdio'],
                  cwd=work, text=True, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.DEVNULL) as proc:
        def request(name, **args):
            proc.stdin.write(json.dumps(dict(execute=name, arguments=args))+'\n')
            proc.stdin.flush()
            while True:
                response = json.loads(proc.stdout.readline())
                if 'event' not in response:
                    return response['return']
        try:
            require('QMP' in json.loads(proc.stdout.readline()), 'Missing QMP')
            request('qmp_capabilities')
            request('cont')
            time.sleep(.5)
            request('stop')
            regs = request('human-monitor-command', **{'command-line':'info registers','cpu-index':0}).lower()
            require('x00=0000000000002626' in regs and 'x02=000000004d444e45' in regs,
                    'A53 did not read the generated ENDM marker')
            request('quit')
            require(proc.wait(timeout=6) == 0, 'QEMU exit')
        finally:
            if proc.poll() is None:
                proc.kill()
    require(hashlib.sha256(image.read_bytes()).hexdigest() == digest, 'Settings changed')
    print('PASS generic M7 parent under TCG. A53 executed and read the generated ENDM marker.')


def main():
    print(platform.freedesktop_os_release()['PRETTY_NAME'], platform.machine())
    for tool in (QEMU, BIN/'qemu-img'):
        version = sp.check_output([tool,'--version'],text=True).splitlines()[0]
        require('10.2.4' in version, 'Wrong version')
        print(version)
    for key in ('matrix','shutter_lens','touch'):
        sp.run([BIN/('test-'+key)],check=True,stdout=sp.DEVNULL)
        print('PASS', key)
    with tempfile.TemporaryDirectory() as tmp:
        test_parent(Path(tmp))
    strict = sp.run([QEMU,'-M','nikon-z502-c103',*OPTS,'-smp','4,maxcpus=5'],
                    text=True,capture_output=True,timeout=10)
    require(strict.returncode == 1 and 'requires mcu-image (524288 bytes)' in strict.stderr,
            'Unexpected C1.03 initialization result')
    print('BLOCKED strict Z50 II C1.03 at missing EX. No original menu or stock guest.')


if __name__ == '__main__':
    main()
