"""Local ProRes 422 HQ control. Generates both inputs and never opens a device."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess as sp
import tempfile

W, H = 3840, 2160
RATE = '30000/1001'
FRAMES = 8
CROP_W, CROP_H = 64, 32


def chroma_pair(phase, average):
    if phase not in (0, 1):
        raise ValueError('Expected phase zero or one')
    first = 416 if phase == 0 else 608
    second = 1024 - first
    if average:
        first = second = (first + second) // 2
    return first, second


def pattern(phase, average, width=W, height=H):
    if width < 2 or height < 2 or width % 2 or height % 2:
        raise ValueError('Expected positive even dimensions')
    a, b = chroma_pair(phase, average)
    y = struct.pack(f'<{width}H', *(64 + x % 877 for x in range(width))) * height
    def plane(top, bottom):
        row = width // 2
        return (struct.pack('<H', top)*row + struct.pack('<H', bottom)*row) * (height//2)
    return y + plane(a, b) + plane(b, a)


def contrast(plane, rows=CROP_H, columns=CROP_W//2):
    if rows < 2 or rows % 2 or columns < 1:
        raise ValueError('Invalid plane')
    values = struct.unpack(f'<{rows*columns}H', plane)
    totals = [sum(values[k:k+columns]) for k in range(0, len(values), columns)]
    return (sum(totals[1::2]) - sum(totals[::2])) / (rows*columns//2)


def measure(decoded, average):
    plane = CROP_W*CROP_H
    if len(decoded) != 4*plane*FRAMES:
        raise ValueError('Unexpected decoded length')
    results = []
    for n in range(FRAMES):
        start = 4*plane*n + 2*plane
        cb = contrast(decoded[start:start+plane])
        cr = contrast(decoded[start+plane:start+2*plane])
        sign = 1 if n % 2 == 0 else -1
        results.extend([sign*cb, -sign*cr])
    expected = 0 if average else 192
    if any(abs(v-expected) > 8 for v in results):
        raise ValueError(f'Unexpected signed row differences: {results}')
    return min(results), max(results)


def experiment(directory, average):
    label = 'averaged' if average else 'direct'
    movie = directory/(label+'.mov')
    ff = ['ffmpeg','-v','error','-nostdin']
    args = ff + ['-n','-f','rawvideo','-pixel_format','yuv422p10le',
                 '-video_size', f'{W}x{H}', '-framerate',RATE,'-i','pipe:0',
                 '-vf','loop=loop=3:size=2:start=0','-frames:v',str(FRAMES),
                 '-an','-c:v','prores_ks','-profile:v','3','-pix_fmt','yuv422p10le',movie]
    pair = pattern(0, average) + pattern(1, average)
    print(label, 'generated two-frame input SHA-256', sha256(pair).hexdigest())
    sp.run(args, input=pair, check=True, timeout=90)
    meta = json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0',
            '-show_entries','stream=codec_name,codec_tag_string,width,height,pix_fmt,avg_frame_rate,nb_frames',
            '-of','json',movie], timeout=20))['streams'][0]
    if meta != dict(codec_name='prores', codec_tag_string='apch', width=W, height=H,
                    pix_fmt='yuv422p10le', avg_frame_rate=RATE, nb_frames=str(FRAMES)):
        raise ValueError(f'Unexpected stream: {meta}')
    roi = f'crop={CROP_W}:{CROP_H}:1888:1064'
    decoded = sp.check_output(ff+['-i',movie,'-vf',roi,'-f','rawvideo','-pix_fmt',
                                  'yuv422p10le','pipe:1'], timeout=45)
    lo, hi = measure(decoded, average)
    print(label, meta, 'signed chroma row difference min/max',lo,hi)
    print(label, 'output SHA-256',sha256(movie.read_bytes()).hexdigest())


def run(directory):
    print(sp.check_output(['ffmpeg','-version'],text=True,timeout=10).splitlines()[0])
    for avg in (False, True):
        experiment(directory, avg)
    print('PASS. Synthetic host test only. No HDMI receiver or camera tested.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--keep',type=Path,help='New directory for the two generated clips')
    opt = cli.parse_args()
    if opt.keep:
        opt.keep.mkdir(exist_ok=False)
        run(opt.keep.resolve())
    else:
        with tempfile.TemporaryDirectory() as temp:
            run(Path(temp))
