"""Synthetic CPU hand-off checks for the two research machines. No camera inputs."""
from hashlib import sha256
import gzip
import json
import argparse
from pathlib import Path
import re
import struct
import subprocess as sp
import tempfile
import threading
import time

from test_qemu_trace import command


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open('rb') as stream:
        digest = sha256()
        for buf in iter(lambda:stream.read(1048576),b''):
            digest.update(buf)
        return digest.hexdigest()


def verify(files):
    for path,digest in files.items():
        require(sha(path)==digest,'SHA-256 divergente. Execução suspensa.')


# Addresses from the two reference machines only. Never used for Nikon bytes.
KERNEL = 0xA07800000
TREE = 0xA08000000
RAMDISK = 0xA09000000
SHARED = 0xA14C00008
MARK = b'MASTER\0\0'
BLOCK = 2048
SIGNATURES = {
    'NISI': (0,b'NISI'), 'arm64 Image': (56,b'ARM\x64'),
    'ARM zImage': (36,bytes.fromhex('18286f01')), 'FDT': (0,bytes.fromhex('d00dfeed')),
    'ELF': (0,b'\x7fELF'), 'uImage': (0,bytes.fromhex('27051956')),
    'Android boot': (0,b'ANDROID!'), 'UEFI FV': (40,b'_FVH'),
    'CPIO newc': (0,b'070701'), 'CPIO crc': (0,b'070702'),
    'Linux banner': (0,b'Linux version '), 'shared tag': (8,MARK[:7])
}


def markers(data):
    """All offsets including unaligned and overlapping matches. No code inference."""
    for name,(delta,pattern) in SIGNATURES.items():
        pos = data.find(pattern)
        while pos != -1:
            yield name, pos, pos-delta if pos>=delta else None
            pos = data.find(pattern,pos+1)


def nisi_layout(data, start, end):
    """Screen for a literal Z6 III-style directory. Never boot or unpack a member."""
    if not (0 <= start <= end <= len(data)) or end-start < BLOCK:
        return None
    if bytes(data[start:start+4]) != b"NISI":
        return None
    count, = struct.unpack_from("<I", data, start+16)
    if not 1 <= count <= (BLOCK-32)//16:
        return None
    rows = []
    last = 1
    for i in range(count):
        first, blocks, length = struct.unpack_from("<IIQ", data, start+32+16*i)
        if first < last or not length or blocks != (length+BLOCK-1)//BLOCK:
            return None
        last = first + blocks
        if last*BLOCK > end-start:
            return None
        pos = start+first*BLOCK
        rows.append((pos, pos+length))
    return rows


def offsets(data,pattern):
    pos = data.find(pattern)
    while pos>=0:
        yield pos
        pos = data.find(pattern,pos+1)


def container(parts):
    header = bytearray(BLOCK)
    header[:4] = b'NISI'
    require(1<=len(parts)<=8,'Quantidade de membros inválida')
    struct.pack_into('<I',header,16,len(parts))
    for i,part in enumerate(parts):
        require(len(part)>0,'Membro vazio')
        n = (len(part)+BLOCK-1)//BLOCK
        struct.pack_into('<IIQ',header,32+16*i,len(header)//BLOCK,n,len(part))
        header.extend(part.ljust(n*BLOCK,b'\0'))
    return bytes(header)


def immediate(reg,value):
    # MOVZ then MOVK, little-endian A64. Used only for two fixture literals.
    return [(0xd2800000 if i==0 else 0xf2800000) | (i<<21) |
            (((value>>(16*i))&65535)<<5) | reg for i in range(4)]


def instructions(*words):
    return struct.pack('<'+'I'*len(words),*words)


def stage0(signal):
    # str x10,[x9] ; dsb sy ; wfi ; b .-4
    return instructions(*immediate(9,SHARED), *immediate(10,int.from_bytes(signal,'little')),
                        0xf900012a,0xd5033f9f,0xd503207f,0x17ffffff)


def start_image(signal,model,case):
    code = stage0(signal)
    if model=='nikon-zf' and case!='sem-tabela':
        # Synthetic CPU table required by the Zf board, outside the test code.
        slots = struct.pack('<4Q',*(0xd080014+0x20000*i for i in range(4)))
        return code.ljust(0x4000,b'\0')+slots
    return code


def stage3():
    # Branch past the 64-byte test header. Record CurrentEL in X4, DTB word in W5
    # and completion in X6. X0..X3 remain intact for independent inspection.
    body = instructions(0xd5384244,0xb9400005,0xd2800006|(0x13<<5),0xd503207f,0x17ffffff)
    header = bytearray(64)
    struct.pack_into('<IIQQ',header,0,0x14000010,0xd503201f,0,64+len(body))
    header[56:60] = b'ARM\x64'
    return bytes(header)+body


def tree(size):
    dts = '''/dts-v1/;
    / {
      #address-cells = <2>;
      #size-cells = <2>;
      compatible = "laboratory,phase13";
      chosen {};
      memory@a07800000 { device_type = "memory"; reg = <0xa 0x07800000 0 SIZE>; };
      serial { compatible = "nikon,nkj-uart"; console; };
    };'''.replace('SIZE',hex(size))
    return sp.check_output(['dtc','-I','dts','-O','dtb','-'],input=dts.encode())


def placeholder(board):
    # Only for the Zf machine. Static header defined by that build, no loader code.
    source = board.read_text()
    fields = source.split('z63_boot_header[0x40] = {',1)[1].split('};',1)[0]
    header = bytes(int(x,16) for x in re.findall(r'0x[0-9a-fA-F]{2}',fields))
    require(len(header)==64,'Cabeçalho inesperado')
    return header.ljust(0x160000,b'\0')


def arguments(exe,model,bios,li,fixture):
    machine = f'{model},li-image={li},cpu3-entry={KERNEL:#x},li-wait-ipc=on'
    if fixture:
        machine += f',loader={fixture}'
    return [exe,'-no-user-config','-machine',machine,'-cpu','cortex-a53',
            '-smp','4','-accel','tcg','-nodefaults','-nic','none','-display','none',
            '-serial','none','-monitor','none','-S','-qmp','stdio','-bios',bios]


def dump(proc,folder,address,length):
    path = folder/f'{address:x}.ram'
    command(proc,'pmemsave',val=address,size=length,filename=str(path))
    data = path.read_bytes()
    require(len(data)==length,'Leitura virtual incompleta')
    return data


def check_tree(path,rd):
    def get(*args):
        return sp.check_output(['fdtget',*args],text=True).strip().split()
    for key,expected in [('linux,initrd-start',RAMDISK),('linux,initrd-end',RAMDISK+len(rd))]:
        hi,lo = get('-t','x',path,'/chosen',key)
        require((int(hi,16)<<32 | int(lo,16))==expected,'Intervalo do ramdisk divergente')
    require('console' not in get('-p',path,'/serial') and
            get(path,'/serial','compatible')==['nikon,nkj-uart'],'UART inesperada')


def regs(proc):
    report = command(proc,'human-monitor-command',**{'command-line':'info registers -a'})
    groups = re.split(r'CPU#\d+\s+',report)[1:]
    require(len(groups)==4,'Topologia inesperada')
    return [{k:int(v,16) for k,v in re.findall(r'(PC|X\d\d)=([0-9a-fA-F]+)',g)} for g in groups]


def exercise(proc,folder,signal,rd,expected_el):
    version = json.loads(proc.stdout.readline())['QMP']['version']['qemu']
    command(proc,'qmp_capabilities')
    require(not command(proc,'query-block') and not command(proc,'query-status')['running'],
            'Disco ou execução inesperada')
    before = regs(proc)
    print('QEMU',version,'PC inicial CPU0/CPU3',hex(before[0]['PC']),hex(before[3]['PC']))
    require(before[0]['PC']==0x40160000 and before[3]['PC']!=KERNEL,'PC inicial inesperado')
    require(dump(proc,folder,KERNEL,len(stage3()))==stage3() and
            dump(proc,folder,RAMDISK,len(rd))==rd,'Carga incorreta')
    tree_data = dump(proc,folder,TREE,4096)
    require(tree_data[:4]==bytes.fromhex('d00dfeed'),'FDT ausente')
    check_tree(folder/f'{TREE:x}.ram',rd)
    print('Carga conferida | Image, gzip e árvore /chosen + UART | DTB 4 KiB',
          sha256(tree_data).hexdigest())
    command(proc,'cont')
    time.sleep(.25)
    command(proc,'stop')
    after = regs(proc)
    text = command(proc,'human-monitor-command',**{'command-line':'info registers -a'})
    pstate = next(line.strip() for line in text.split('CPU#3')[-1].splitlines() if 'PSTATE=' in line)
    print('CPU3 QMP',pstate)
    require(('NS EL1h' if signal==MARK else 'EL3h') in pstate,'PSTATE inesperado')
    require(dump(proc,folder,SHARED,8)==signal,'CPU0 não publicou o controle')
    r = after[3]
    print('Sinal sintético',signal.hex(),'| PC CPU0',hex(after[0]['PC']),'| CPU3',
          ' '.join(f'{k}={r[k]:#x}' for k in ['PC']+[f'X{i:02}' for i in range(7)]))
    if signal==MARK:
        require(r['PC']==KERNEL+80 and [r[f'X{i:02}'] for i in range(7)]==
                [TREE,0,0,0,expected_el<<2,0xedfe0dd0,0x13], 'Segundo estágio não confirmado')
    else:
        require(r==before[3], 'CPU3 mudou sem o sinal esperado')
    command(proc,'quit')
    require(proc.wait(timeout=3)==0,'Saída QEMU inesperada')


def bench(folder,exe,model,expected_el,board):
    rd = gzip.compress(b'Phase 13 synthetic ramdisk marker',mtime=0)
    good = tree(0xd400000)
    other = tree(0xd200000)
    image = stage3()
    li = container([image,rd,other,good])
    valid = nisi_layout(li,0,len(li))
    require(valid and [li[a:b] for a,b in valid]==[image,rd,other,good],'Diretório de controle')
    print('Controle positivo sintético | marcas',list(markers(li)))
    extra = [('sem-loader',li,MARK,'ZF: loader='),
             ('sem-tabela',li,MARK,'CPU table disagrees')] if model=='nikon-zf' else []
    for case,payload,signal,reason in extra + [
        ('sem-NISI',b'LAB!'+li[4:],MARK,'does not start with a NISI header'),
        ('sem-janela',container([rd,other,image]),MARK,'none of the'),
        ('ambígua',container([good,rd,image,good]),MARK,'two device trees'),
        ('espera',li,b'MASTER!\0',None),
        ('partida',li,MARK,None)
    ]:
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            work = Path(tmp)
            bios, package = work/'cpu0.bin',work/'li.test'
            cpu0 = start_image(signal,model,case)
            bios.write_bytes(cpu0)
            package.write_bytes(payload)
            hashes = {bios:sha256(cpu0).hexdigest(),package:sha256(payload).hexdigest()}
            print(case,'SHA-256 CPU0 e LI',*hashes.values())
            fixture = None
            if model=='nikon-zf' and case!='sem-loader':
                fixture = work/'empty-band.test'
                synthetic = placeholder(board)
                fixture.write_bytes(synthetic)
                hashes[fixture] = sha256(synthetic).hexdigest()
                print('Zf | faixa de teste inerte',hashes[fixture])
            verify(hashes)
            args = arguments(exe,model,bios,package,fixture)
            try:
                if reason:
                    result = sp.run(args,input='',capture_output=True,text=True,timeout=12)
                    require(result.returncode==1 and reason in result.stderr,result.stderr[-500:])
                    print('Recusa confirmada',reason)
                    continue
                with sp.Popen(args,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,text=True) as proc:
                    timer = threading.Timer(12,proc.kill)
                    timer.start()
                    try:
                        exercise(proc,work,signal,rd,expected_el)
                    except Exception:
                        proc.kill()
                        print(proc.stderr.read()[-850:])
                        raise
                    finally:
                        timer.cancel()
                        if proc.poll() is None:
                            proc.kill()
            finally:
                verify(hashes)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu',type=Path,required=True,help='Trusted AArch64 QEMU executable')
    parser.add_argument('--sha256',required=True,help='Expected digest of your trusted build')
    parser.add_argument('--model',choices=['nikon-z63','nikon-zf'],required=True)
    parser.add_argument('--zf-board',type=Path,help='Zf checkout, hw/arm/nikon-z63.c')
    parser.add_argument('--expect-el',type=int,choices=[1,3],default=1)
    args = parser.parse_args()
    exe = args.qemu.resolve(strict=True)
    files = {exe:args.sha256.lower()}
    if args.model=='nikon-zf':
        if not args.zf_board:
            parser.error('--zf-board required for nikon-zf')
        files[args.zf_board] = 'dc9e31576e316996c4ff2c61292c899d8b8fb51dc6d113a1358174f73ce1e3f3'
    verify(files)
    try:
        with tempfile.TemporaryDirectory(prefix='cpu-test-') as tmp:
            bench(Path(tmp),exe,args.model,args.expect_el,args.zf_board)
    finally:
        verify(files)
    print('OK. Synthetic CPU3 observation matched EL',args.expect_el)


if __name__=='__main__':
    main()
