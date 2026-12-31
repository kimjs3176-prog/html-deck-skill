"""산과 호수(3D)의 소재를 굽는다 → themes/terrain/assets.js (모두 데이터 URI, 인터넷 불필요)
   python3 bake.py 작업폴더      작업폴더: h.f32(erode.c) · ph/src(CC0 소재) · fir_a.png fir_n.png(fir.html)
   소재는 모두 Poly Haven(CC0). 목록은 README.md"""
import base64, io, json, subprocess, sys, zlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, zoom
S, N, SZ = sys.argv[1], 1024, 1200.
OUT = __file__.rsplit('/', 3)[0] + '/plugin/skills/html-deck/themes/terrain/assets.js'
rng = np.random.default_rng(3)
def smooth(a, b, v): v = np.clip((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v)
def noise(cells, n=N):
    """이음매 없는 결 -1~1"""
    g = rng.standard_normal((cells, cells)); g = np.pad(g, 2, mode='wrap'); k = np.linspace(2, cells + 2, n, endpoint=False)
    v = map_coordinates(g, np.meshgrid(k, k, indexing='ij'), order=3); return v / (np.abs(v).max() + 1e-6)
def uri(im, fmt='WEBP', **k):
    b = io.BytesIO(); im.save(b, fmt, **k); d = b.getvalue(); print(f'  {len(d)//1024}KB', im.size); return f'data:image/{fmt.lower()};base64,' + base64.b64encode(d).decode()
h = np.fromfile(S + '/h.f32', 'f4').reshape(N, N).astype('f8') * .42
c = (np.arange(N) + .5) * SZ / N - SZ / 2; X, Z = np.meshgrid(c, c); th = np.arctan2(Z, X); R = np.hypot(X, Z)
lake = h <= 0; lake[R > 200] = False
h[:, :3] = h[:, 3:4]; h[:, -3:] = h[:, -4:-3]; h[:3] = h[3:4]; h[-3:] = h[-4:-3]
# 물가까지의 거리(호수 안은 음수)
from scipy.ndimage import distance_transform_edt as edt
d = (edt(~lake) - edt(lake)) * SZ / N
# 바위결: 높고 가파른 곳에 날선 단
gy, gx = np.gradient(h, SZ / N); slope = np.hypot(gx, gy)
crag = sum(a * (1 - np.abs(noise(k)) * 2.2) for k, a in ((48, 5.), (110, 2.6), (230, 1.2)))
h += crag * smooth(.35, .9, slope) * smooth(25, 80, h)
h += (noise(60) * 1.6 + noise(150) * .7) * smooth(4, 40, d)
# 강과 폭포: 골짜기 → 윗폭포 → 고원 → 아랫폭포 → 호수
ctl = np.array([[30, -62], [31, -84], [36, -104], [47, -128], [44, -156], [60, -184], [84, -210], [92, -245], [112, -285], [128, -335]], float)
t = np.linspace(0, len(ctl) - 1, 900); from scipy.interpolate import CubicSpline
path = CubicSpline(np.arange(len(ctl)), ctl)(t); seg = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
i0 = int(np.argmin(np.abs([np.interp(x, c, d[int(np.clip((z + SZ/2) / SZ * N, 0, N-1))]) for x, z in path[:300]]))); shore = seg[i0]; print('물가', path[i0], '길이', seg[-1])
F1, F2 = shore + 17, shore + 92
def prof(s): s = np.asarray(s, float); return .15 + 1.1 * smooth(shore + 2, F1, s) + 33 * smooth(F1, F1 + 4.5, s) + 9 * smooth(F1 + 4, F2, s) + 32 * smooth(F2, F2 + 5, s) + np.clip(s - F2 - 5, 0, None) * .3
from scipy.spatial import cKDTree
D, I = cKDTree(path).query(np.c_[X.ravel(), Z.ravel()]); D, s = D.reshape(N, N), seg[I].reshape(N, N)
far = smooth(6, 16, D); s2 = s + (noise(12) * 26 * smooth(10, 40, D) + noise(26) * 14 + noise(70) * 5) * far
wob = noise(9) * .5 + .5; w = 1 - smooth(8, 70 + 55 * wob, D); w *= smooth(-6, 6, d) * (1 - smooth(seg[-1] - 60, seg[-1] - 4, s))
bank = np.clip(D - 5.5, 0, None); target = prof(s2) - 1.3 + 1.9 * smooth(4, 8, D) + np.minimum(bank, 16) * .12 + np.clip(bank - 12, 0, None) * (.55 + .5 * noise(14)) + (noise(90) * 2.2 + noise(200) * 1.) * far
h = np.where(lake, h, h * (1 - w) + target * w)
near = (1 - smooth(5, 9, D)) * (1 - smooth(seg[-1] - 60, seg[-1] - 20, s)); h = np.where(~lake & (s > shore), h * (1 - near) + (prof(s) - 1.2) * near, h)      # 물길 바닥
h = np.where(d < 0, -.25 - 10 * np.clip(-d / 60, 0, 1) ** .8, np.minimum(h, 1e9) * smooth(-1, 9, d) + .3 * smooth(0, 3, d))
h = np.where(d > 3, np.maximum(h, .35), h)
wat = np.array([[*path[k], float(prof(seg[k])), seg[k]] for k in range(max(0, i0 - 26), 900 - 170, 2)])
# 높이: 512 격자, 0.01 단위 16비트, 가로 차이로 눌러 담음
G = 513; k = np.linspace(-.5, N - .5, G); low = map_coordinates(gaussian_filter(h, .7), np.meshgrid(k, k, indexing='ij'), order=1, mode='nearest')
q = np.round((low + 20) * 100).astype('u2'); dl = np.diff(q, axis=1, prepend=0).astype('u2'); dl = np.diff(dl, axis=0, prepend=0).astype('u2')
hz = base64.b64encode(zlib.compress(np.r_[(dl & 255).astype('u1').ravel(), (dl >> 8).astype('u1').ravel()].tobytes(), 9)).decode(); print('높이', len(hz) // 1024, 'KB', low.max())
# 결(법선 xz) + 가려짐(움푹한 곳)
H2 = zoom(h, 2, order=3); H2 += (gaussian_filter(rng.standard_normal(H2.shape), 1.3) * 1.1) * zoom(smooth(.4, 1.1, slope) * smooth(20, 60, h), 2, order=1); gy, gx = np.gradient(H2, SZ / N / 2); n = np.dstack([-gx, np.ones_like(gx), -gy]); n /= np.linalg.norm(n, axis=2, keepdims=True)
H2.astype('f4').tofile(S + '/h2.f32'); subprocess.run([S + '/light', S], check=True)      # 하늘빛·산그늘은 C++ 로 계산(light.cpp)
ao = np.clip(zoom(np.fromfile(S + '/sky.f32', 'f4').reshape(1024, 1024), 2, order=1), 0, 1.05) ** 1.2
ao = np.clip(ao * np.clip(1 - sum(np.clip(gaussian_filter(H2, r) - H2, 0, None) / (r * .55) for r in (4, 10, 26)) * .55, .2, 1) / 1.1, 0, 1)      # 바위 틈의 잔 그늘
nm = Image.fromarray((np.dstack([n[..., 0] * .5 + .5, n[..., 2] * .5 + .5, ao]) * 255).clip(0, 255).astype('u1')).resize((1536, 1536), Image.LANCZOS)
A = {'h': hz, 'river': np.round(wat, 2).tolist(), 'falls': [round(F1, 2), round(F2, 2)], 'nor': uri(nm, quality=80), 'hor': uri(Image.fromarray(np.fromfile(S + '/hor.u8', 'u1').reshape(2048, 2048)), quality=55)}
def hdr(p):
    f = open(p, 'rb').read(); i = f.index(b'\n\n') + 2; j = f.index(b'\n', i); H, W = int(f[i:j].split()[1]), int(f[i:j].split()[3]); b = np.frombuffer(f, 'u1')[j + 1:]; o = np.zeros((H, 4, W), 'u1'); k = 0
    for y in range(H):
        k += 4
        for ch in range(4):
            x = 0
            while x < W:
                n = int(b[k]); k += 1
                if n > 128: o[y, ch, x:x + n - 128] = b[k]; k += 1; x += n - 128
                else: o[y, ch, x:x + n] = b[k:k + n]; k += n; x += n
    o = o.transpose(0, 2, 1); return o[..., :3] * np.exp2(o[..., 3:].astype('f8') - 136)
A['sky'] = []
for f in ('belfast_sunset', 'kloofendal_48d_partly_cloudy', 'kloppenheim_06', 'qwantani_dusk_2'):
    a = hdr(f'{S}/ph/src/{f}.hdr'); H = a.shape[0]; l = gaussian_filter(a.sum(2), 3); y, x = np.unravel_index(l[:H // 2 + 20].argmax(), (H // 2 + 20, a.shape[1])); a = a[:H // 2 + 8]
    a = a / np.percentile(a, 90) * .8; a = 1 - np.exp(-a * .9); lit = Image.fromarray(((np.clip(a, 0, 1) ** (1 / 2.2)) * 255).astype('u1')).resize((2048, 520), Image.LANCZOS)
    A['sky'].append({'u': round(x / l.shape[1], 4), 'el': round(90 - y / H * 180, 1), 'img': uri(lit, quality=93)}); print(f, A['sky'][-1]['u'], A['sky'][-1]['el'])
for k, f, g, z in (('rock', 'marble_cliff_01', .8, 1), ('grass', 'rocky_terrain_02', .1, 1), ('snow', 'snow_02', .5, 1)):
    a = np.asarray(Image.open(f'{S}/ph/src/{f}_Diffuse.jpg').convert('RGB').resize((512, 512), Image.LANCZOS), 'f8') / 255; b = np.asarray(Image.open(f'{S}/ph/src/{f}_nor_gl.jpg').convert('RGB').resize((512, 512), Image.LANCZOS), 'f8') / 255
    lum = a.mean(2); lum = np.clip(.5 + (lum - gaussian_filter(lum, 60, mode='wrap')) / (lum.std() * 5), 0, 1)
    A[k] = uri(Image.fromarray((np.dstack([b[..., 0], b[..., 1], lum]) * 255).astype('u1')), quality=82)      # 결 x·y + 밝기. 색은 셰이더가 정한다
for k, bg in (('a', (58, 66, 34)), ('n', (128, 150, 230))):      # 줄이면서 가장자리 색이 검게 물들지 않게 빈 곳을 나무 색으로 채움
    a = np.asarray(Image.open(f'{S}/fir_{k}_raw.png').convert('RGBA'), 'f8'); al = a[..., 3:] / 255; f = lambda v: np.asarray(Image.fromarray(v.astype('f4')).resize((1536, 512), Image.BOX))      # noqa: E731
    w = f(al[..., 0]); rgb = np.dstack([(f(a[..., i] * al[..., 0]) + bg[i] * .02) / (w + .02) for i in range(3)])
    A['fir_' + k] = uri(Image.fromarray(np.dstack([rgb, np.clip(w * 1.25, 0, 1) * 255]).clip(0, 255).astype('u1')) if k == 'a' else Image.fromarray(rgb.clip(0, 255).astype('u1')), quality=80)
js = 'window.TERRAIN_ASSETS=' + json.dumps(A, separators=(',', ':')) + ';\n'; open(OUT, 'w').write(js); print('합계', len(js) // 1024, 'KB')
low.astype('f4').tofile(S + '/low.f32')
