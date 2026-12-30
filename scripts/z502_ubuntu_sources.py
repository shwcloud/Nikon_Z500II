"""Prepare the unmodified M7 board on the pinned QEMU 10.2.4 and Zf exports."""
from pathlib import Path
import hashlib
import os
import runpy
import shutil
import subprocess
import tempfile
from build_z502_mac import SUBPROJECTS, tree_digest

ROOT = Path(__file__).resolve().parents[1]
EMU = ROOT / 'emulator'
M7 = EMU / 'z502-m7-src'
VM = EMU / 'ubuntu-m2'
QEMU = EMU / 'qemu-10.2.4'
REV = '784ca8b570028558398794c575c9869258a76d17'


def main():
    def git(*args):
        return subprocess.check_output(['git', '-C', M7, *args]).strip()
    if git('rev-parse', 'HEAD').decode() != REV or git('status', '--porcelain'):
        raise RuntimeError("Expected the clean M7 checkout")
    builder = M7 / 'tools/build.py'
    if hashlib.sha256(builder.read_bytes()).hexdigest() != '8f8097a2d5e787d354c026714dd0be54f9c3ad267351356a934589abed558cdb':
        raise RuntimeError('Unexpected M7 builder')
    for name, expected in SUBPROJECTS.items():
        if tree_digest(QEMU / 'subprojects' / name) != expected:
            raise RuntimeError('Expected QEMU release subproject ' + name)
    VM.mkdir(parents=True, exist_ok=True)
    tools = runpy.run_path(str(builder))
    with tempfile.TemporaryDirectory(dir=VM) as tmp:
        work = Path(tmp)
        src = work / 'qemu'
        os.environ['GIT_CEILING_DIRECTORIES'] = str(work)
        tools['prepare_sources'](QEMU, ROOT / 'research/zf-qemu', src)
        tools['sync_board'](src)
        for name in ('keycodemapdb', 'berkeley-softfloat-3', 'berkeley-testfloat-3'):
            shutil.copytree(QEMU / 'subprojects' / name, src / 'subprojects' / name,
                            ignore=shutil.ignore_patterns('.git', '.DS_Store'))
        tests = work / 'tests'
        tests.mkdir()
        for name in ('matrix', 'shutter_lens', 'touch'):
            file = name + '_z502_contract.c'
            shutil.copyfile(M7 / 'tests' / file, tests / file)
        (work / 'options').write_text('\n'.join(tools['OPTIONS']) + '\n')
        bundle = VM / 'sources.tar.gz'
        with bundle.open('xb') as out:
            subprocess.run(['tar','-czf','-', 'qemu','tests','options'], cwd=work,
                           stdout=out, env=dict(os.environ, COPYFILE_DISABLE='1'), check=True)
        print(len(tools['PATCHES']), 'M7 patches', REV)
        print(hashlib.sha256(bundle.read_bytes()).hexdigest(), bundle.name)


if __name__ == '__main__':
    main()
