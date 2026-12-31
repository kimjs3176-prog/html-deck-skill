"""미니어처 도시(city)의 소재를 덱에 싣는 파일로 묶는다 → themes/city/assets.js
   python3 bake.py 작업폴더      작업폴더: town.py 와 tools/stage/air.cpp denoise 의 결과 (numpy·Pillow)"""
import base64
import io
import json
import sys
import zlib
import numpy as np
from PIL import Image
S = sys.argv[1]
OUT = __file__.rsplit('/', 3)[0] + '/plugin/skills/html-deck/themes/city/assets.js'
b64 = lambda b: base64.b64encode(b).decode()
R = 2048

z = np.load(f'{S}/town.npz'); p = z['p'][:, [0, 2, 1]] * [1, 1, -1]; n = z['n'][:, [0, 2, 1]] * [1, 1, -1]      # 블렌더(z 위) → three(y 위)
lo, hi = p.min(0), p.max(0); q = np.round((p - lo) / (hi - lo) * 65535).astype('u2'); u = np.round(z['uv'].clip(0, 1) * 65535).astype('u2'); c = np.round(np.sqrt(z['c'].clip(0, 1)) * 255).astype('u2'); m = (np.round(n * 127) + 128).astype('u2')
v, inv = np.unique(np.hstack([q, u, c, m]), axis=0, return_inverse=True); t = inv.reshape(-1)[z['t']].reshape(-1, 3); a, b, d = (v[t[:, k], :3].astype('i8') for k in range(3)); t = t[np.abs(np.cross((b - a) * (hi - lo), (d - a) * (hi - lo))).sum(1) > 0]
d = np.diff(v[:, :5].astype('i4'), axis=0, prepend=0).astype('u2'); raw = b''.join([(d & 255).astype('u1').T.tobytes(), (d >> 8).astype('u1').T.tobytes(), v[:, 5:].astype('u1').T.tobytes(), t.astype('<u4' if len(v) > 65535 else '<u2').T.tobytes()])
L = np.fromfile(f'{S}/clean.f32', 'f4').reshape(R, R, 4)[..., :3]; M = np.fromfile(f'{S}/light.f32', 'f4').reshape(R, R, 4)[..., 3] > .5
k = float(np.percentile(L.max(2)[M], 98))      # 해가 드는 땅과 지붕이 1 가까이 되게: 맑은 낮
im = Image.fromarray((np.sqrt((L / k).clip(0, 1)) * 255 + .5).astype('u1'))
buf = io.BytesIO(); im.save(buf, 'WEBP', method=6, quality=86)
A = {'town': {'n': len(v), 't': len(t), 'lo': lo.round(4).tolist(), 'hi': hi.round(4).tolist(), 'g': b64(zlib.compress(raw, 9)), 'k': round(k, 4), 'l': 'data:image/webp;base64,' + b64(buf.getvalue())}}
print('도시', len(v), len(t), len(A['town']['g']) // 1024, 'KB · 빛 그림', len(buf.getvalue()) // 1024, 'KB')
js = 'window.CITY_ASSETS=' + json.dumps(A, separators=(',', ':')) + ';\n'; open(OUT, 'w').write(js); print('합계', len(js) // 1024, 'KB')
