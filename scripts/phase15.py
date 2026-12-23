"""Loopback file monitor and clean, frame-indexed ProRes export for Phase 15."""
import argparse
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import secrets
import shutil
import signal
import subprocess as sp
import tempfile
import threading
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 768, 432
STEP = WIDTH * HEIGHT * 3  # planar 4:2:0 with 16-bit containers
MATRIX = ((.853263076, .079694697, .067042227),
          (.029375135, .809195135, .161429730),
          (.051575044, .208096470, .740328486))
FF = ['ffmpeg', '-nostdin', '-v', 'error', '-n']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    h = sha256()
    with path.open('rb') as f:
        for data in iter(lambda: f.read(2**20), b''):
            h.update(data)
    return h.hexdigest()


def verified(path, expected):
    require(path.is_file() and digest(path) == expected, 'SHA-256 divergente. Leitura suspensa.')


def inverse(value):
    c = value * 1023
    return (c/650)**3 - .0075 if c < 452 else math.exp((c-619)/150)


def log3g10(x):
    return .224282 * math.log10(1 + 155.975327 * (x + .01)) if x >= -.01 else 15.192688599*(x+.01)


def convert(rgb):
    linear = tuple(inverse(v) for v in rgb)
    return tuple(log3g10(sum(c*x for c,x in zip(row,linear))) for row in MATRIX)


def make_cube(path, n=65):
    levels = [inverse(i/(n-1)) for i in range(n)]
    with path.open('x', encoding='ascii') as f:
        f.write(f'LUT_3D_SIZE {n}\n')
        for b in levels:
            for g in levels:
                for r in levels:
                    values = [log3g10(x*r + y*g + z*b) for x,y,z in MATRIX]
                    f.write('%.9f %.9f %.9f\n' % tuple(values))


def probe(path):
    args = ['ffprobe','-v','error','-protocol_whitelist','file','-show_entries',
            'stream=codec_type,codec_name,codec_tag_string,width,height,pix_fmt,avg_frame_rate,'
            'r_frame_rate,nb_frames,sample_rate,channels,color_range,color_space,start_time',
            '-of','json',path]
    streams = json.loads(sp.check_output(args, timeout=30))['streams']
    video = next(s for s in streams if s['codec_type'] == 'video')
    audio = next((s for s in streams if s['codec_type'] == 'audio'), None)
    return video, audio


def generate(path):
    sp.run(FF + ['-f','lavfi','-i','testsrc2=size=1920x1080:rate=30000/1001',
                 '-f','lavfi','-i','sine=frequency=440:sample_rate=48000',
                 '-t','4.004','-vf','scale=out_range=pc,format=yuv420p10le',
                 '-color_range','pc','-colorspace','bt709','-c:v','prores_ks',
                 '-profile:v','0','-pix_fmt','yuv422p10le','-c:a','pcm_s24le',
                 '-ac','2',path], check=True, timeout=90)


@dataclass
class Clip:
    path: Path
    pin: str
    raw: Path
    sound: Path
    frames: int
    fps: Fraction
    width: int
    height: int
    full: bool
    audio: bool
    demo: bool

    def info(self):
        return dict(name='Padrão de teste' if self.demo else self.path.name,
                    frames=self.frames, fps=float(self.fps), width=self.width, height=self.height,
                    audio=self.audio, demo=self.demo, full=self.full)


def prepare(path, pin, temp, demo=False):
    verified(path, pin)
    video, audio = probe(path)
    w,h = video['width'],video['height']
    fps = Fraction(video['avg_frame_rate'])
    count = int(video['nb_frames'])
    require(16*h == 9*w and 0 < w <= 3840 and 0 < count and 1 <= fps <= 60
            and fps == Fraction(video['r_frame_rate']), 'Use vídeo 16:9 com taxa constante até UHD 60p.')
    require(video['pix_fmt'] in ('yuv420p10le','yuv422p10le') and
            video.get('color_space') == 'bt709' and video.get('color_range') in ('pc','tv'),
            'Entrada esperada em YUV de 10 bits com matriz BT.709 e faixa declarada.')
    if audio:
        require(audio['sample_rate'] == '48000' and audio['channels'] == 2
                and audio.get('start_time') == video.get('start_time'),
                'Use áudio estéreo de 48 kHz com início alinhado ao vídeo.')
    require(shutil.disk_usage(temp).free > STEP*count + 1024**3, 'Espaço insuficiente para a prévia.')
    full = video['color_range'] == 'pc'
    clip = Clip(path,pin,temp/'preview.yuv',temp/'preview.wav',count,fps,w,h,full,bool(audio),demo)
    scale = f'scale={WIDTH}:{HEIGHT}:flags=area:in_range={video["color_range"]}:out_range=pc'
    args = FF + ['-protocol_whitelist','file','-i',path,'-map','0:v:0','-vf',scale,
                 '-pix_fmt','yuv420p10le','-fps_mode','passthrough','-f','rawvideo',clip.raw]
    if audio:
        args += ['-map','0:a:0','-map_metadata','-1','-c:a','pcm_s16le',clip.sound]
    sp.run(args, check=True, timeout=600)
    require(clip.raw.stat().st_size == count*STEP, 'Contagem da prévia divergente.')
    verified(path,pin)
    return clip


def check_selection(clip, start, stop, profile):
    require(type(start) is int and type(stop) is int and 0 <= start < stop <= clip.frames,
            'Intervalo inválido.')
    require(profile in ('source','rwg'), 'Perfil inválido.')


def audio_bounds(fps, start, stop):
    return tuple(round(n*48000/fps) for n in (start,stop))


def encode_args(clip, start, stop, profile, out):
    check_selection(clip,start,stop,profile)
    source = 'pc' if clip.full else 'tv'
    filters = [f'trim=start_frame={start}:end_frame={stop}', 'setpts=PTS-STARTPTS']
    if profile == 'rwg':
        filters += [f'scale=in_range={source}:out_range=pc:in_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int',
                    'format=gbrp16le', 'lut3d=file=transform.cube:interp=tetrahedral']
        source = 'pc'
    filters += [f'scale=in_range={source}:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd',
                'format=yuv422p10le','setparams=range=limited:color_primaries=unknown:color_trc=unknown:colorspace=bt709']
    args = FF + ['-progress','pipe:1','-nostats','-protocol_whitelist','file','-i',clip.path,
                 '-map','0:v:0','-vf',','.join(filters),'-c:v','prores_ks','-profile:v','3',
                 '-pix_fmt','yuv422p10le','-colorspace','bt709','-color_range','tv',
                 '-color_primaries','unknown','-color_trc','unknown','-fps_mode','passthrough']
    if clip.audio:
        first,last = audio_bounds(clip.fps,start,stop)
        args += ['-map','0:a:0','-af',f'atrim=start_sample={first}:end_sample={last},asetpts=PTS-STARTPTS',
                 '-c:a','pcm_s24le']
    return args + ['-map_metadata','-1','-map_chapters','-1','-write_tmcd','0',out]


def validate_output(clip, path, start, stop):
    v,a = probe(path)
    require((v['width'],v['height'],v['codec_tag_string'],v['pix_fmt'],int(v['nb_frames']),
             Fraction(v['avg_frame_rate'])) ==
            (clip.width,clip.height,'apch','yuv422p10le',stop-start,clip.fps),
            'Perfil, dimensão, taxa ou número de quadros divergente.')
    require(bool(a) == clip.audio, 'Trilha de áudio divergente.')
    if a:
        lo,hi = audio_bounds(clip.fps,start,stop)
        require(a['codec_name']=='pcm_s24le' and a['channels']==2 and a['sample_rate']=='48000'
                and abs(int(a['nb_frames'])-(hi-lo)) <= 8, 'Duração PCM divergente.')


class Recorder:
    def __init__(self, folder):
        self.folder = folder
        self.lock = threading.Lock()
        self.state = dict(status='idle')
        self.cancel = threading.Event()
        self.worker = None
        self.proc = None

    def start(self, clip, first, stop, profile):
        check_selection(clip,first,stop,profile)
        with self.lock:
            require(not self.worker or not self.worker.is_alive(), 'Já existe uma exportação ativa.')
            estimate = int(clip.width*clip.height*(stop-first)*.9) + 512*1024**2
            require(shutil.disk_usage(self.folder).free > estimate, 'Pouco espaço livre para exportar.')
            self.cancel.clear()
            self.state = dict(status='running',frame=0,total=stop-first)
            self.worker = threading.Thread(target=self.export,args=(clip,first,stop,profile))
            self.worker.start()

    def abort(self):
        self.cancel.set()
        with self.lock:
            if self.proc and self.proc.poll() is None:
                self.proc.terminate()

    def export(self, clip, first, stop, profile):
        dest = Path(tempfile.mkdtemp(dir=self.folder,prefix='take-'))
        partial = dest/'partial.mov'
        tag = 'RWG_Log3G10' if profile == 'rwg' else 'Source'
        final = dest/f'{tag}_{first:05d}-{stop-1:05d}_ProResHQ.mov'
        try:
            verified(clip.path,clip.pin)
            if profile == 'rwg':
                make_cube(dest/'transform.cube')
            with self.lock:
                require(not self.cancel.is_set(),'Cancelado.')
                self.proc = sp.Popen(encode_args(clip,first,stop,profile,partial),
                                     cwd=dest,stdout=sp.PIPE,text=True)
                proc = self.proc
            with proc:
                for line in proc.stdout:
                    if line.startswith('frame='):
                        with self.lock:
                            self.state['frame'] = int(line.split('=')[1])
            require(proc.returncode == 0,'Falha do FFmpeg. Verifique o espaço disponível.')
            validate_output(clip,partial,first,stop)
            verified(clip.path,clip.pin)
            with self.lock:
                require(not self.cancel.is_set(),'Cancelado.')
                partial.rename(final)
                self.state = dict(status='done', path=str(final), frames=stop-first)
        except Exception as exc:
            partial.unlink(missing_ok=True)
            with self.lock:
                self.state = (dict(status='cancelled') if self.cancel.is_set() else
                              dict(status='error',message=str(exc) if isinstance(exc,ValueError) else 'Erro na exportação.'))
        finally:
            (dest/'transform.cube').unlink(missing_ok=True)


class Monitor(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, data, mime='application/json', code=200):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "media-src blob:; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        host = f'127.0.0.1:{self.server.server_port}'
        return (self.headers.get('Host') == host and
                self.headers.get('Origin','http://'+host) == 'http://'+host)

    def do_GET(self):
        if not self.allowed():
            return self.send({},code=403)
        static = {'/':('index.html','text/html; charset=utf-8'),
                  '/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
        try:
            if self.path in static:
                name,mime = static[self.path]
                data = (ROOT/'studio'/name).read_bytes()
                return self.send(data.replace(b'__LOCAL_SESSION__', self.server.key.encode()),mime)
            if self.headers.get('X-Session') != self.server.key:
                return self.send({},code=403)
            if self.path == '/clips':
                return self.send([c.info() for c in self.server.clips])
            if self.path == '/job':
                with self.server.recorder.lock:
                    state = self.server.recorder.state.copy()
                return self.send(state)
            parts = self.path.split('/')
            clip = self.server.clips[int(parts[2])]
            if parts[1] == 'sound' and clip.audio:
                return self.send(clip.sound.read_bytes(),'audio/wav')
            if parts[1] == 'frames':
                pos = int(parts[3])
                require(0 <= pos < clip.frames, 'Invalid frame')
                with clip.raw.open('rb') as f:
                    f.seek(pos*STEP)
                    return self.send(f.read(STEP*6),'application/octet-stream')
            self.send({},code=404)
        except (ValueError,IndexError):
            self.send({},code=404)
        except (BrokenPipeError,ConnectionResetError):
            pass

    def do_POST(self):
        if not self.allowed() or self.headers.get('X-Session') != self.server.key:
            return self.send({},code=403)
        try:
            n = int(self.headers.get('Content-Length',0))
            require(0 < n <= 512,'Requisição inválida.')
            body = json.loads(self.rfile.read(n))
            if self.path == '/cancel':
                self.server.recorder.abort()
            elif self.path == '/export':
                require(type(body) is dict and set(body)=={'clip','start','stop','profile'},
                        'Parâmetros inválidos.')
                i = body['clip']
                require(type(i) is int and 0 <= i < len(self.server.clips), 'Clipe inválido.')
                self.server.recorder.start(self.server.clips[i],body['start'],body['stop'],body['profile'])
            else:
                return self.send({},code=404)
            self.send({'ok':True})
        except (ValueError,TypeError) as exc:
            self.send({'error':str(exc)},code=400)


def serve(clips, folder, port, launch):
    with ThreadingHTTPServer(('127.0.0.1',port),Monitor) as http:
        http.key = secrets.token_hex(24)
        http.clips = clips
        http.recorder = Recorder(folder)
        url = f'http://127.0.0.1:{http.server_port}/'
        print(f'Monitor disponível em {url}  •  Ctrl+C encerra a sessão.',flush=True)
        if launch:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            print('Encerrando sessão.')
        finally:
            http.recorder.abort()
            if http.recorder.worker:
                http.recorder.worker.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, help='SHA-256 records for local N-Log clips')
    parser.add_argument('--open',action='store_true',help='Open the default browser')
    parser.add_argument('--port',type=int,default=0)
    parser.add_argument('clips',type=Path,nargs='*')
    opt = parser.parse_args()
    if not shutil.which('ffprobe') or not shutil.which('ffmpeg'):
        parser.error('FFmpeg e FFprobe são necessários.')
    if bool(opt.clips) != bool(opt.manifest):
        parser.error('Forneça os clipes e o manifesto juntos.')
    pins = {}
    if opt.manifest:
        for line in opt.manifest.read_text().splitlines():
            if line.strip():
                checksum, name = line.split(maxsplit=1)
                path = Path(name.lstrip('*')).resolve()
                require(pins.setdefault(path,checksum)==checksum, 'Hashes conflitantes.')
    root = ROOT/'extracted'
    root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root,prefix='fase15-preview-') as temp:
        work = Path(temp)
        clips = []
        for number,item in enumerate(opt.clips):
            path = item.resolve()
            require(path in pins and path.suffix.lower() in ('.mov','.mp4'), 'Clipe ausente no manifesto.')
            print(f'Verificando e preparando prévia {number+1}/{len(opt.clips)}…',flush=True)
            d = work/str(number)
            d.mkdir()
            clips.append(prepare(path,pins[path],d))
        if not clips:
            print('Gerando padrão sintético…',flush=True)
            path = work/'sample.mov'
            generate(path)
            clips.append(prepare(path,digest(path),work,True))
        folder = root/'fase15-exports'
        folder.mkdir(exist_ok=True)
        serve(clips,folder,opt.port,opt.open)


if __name__ == '__main__':
    main()
