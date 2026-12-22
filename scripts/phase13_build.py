"""Show a proposed change on stdout. The input file is never modified."""
import sys
from pathlib import Path
from phase13_boot import require


def corrected(text):
    call = '    arm_emulate_firmware_reset(cs, 1);'
    include = '#include "target/arm/cpu.h"'
    require(text.count(call)==text.count(include)==1 and 'arm_rebuild_hflags(&cpu->env)' not in text,
            'Fonte não reconhecida ou já corrigida')
    return text.replace(include,include+'\n#include "system/tcg.h"').replace(call,call+'''
    if (tcg_enabled()) {
        arm_rebuild_hflags(&cpu->env);
    }''')


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: python3 scripts/phase13_build.py path/to/nikon-z63.c')
    sys.stdout.write(corrected(Path(sys.argv[1]).read_text()))
