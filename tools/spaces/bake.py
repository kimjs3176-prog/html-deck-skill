"""방 여섯 개짜리 테마의 소재를 덱에 싣는 파일로 묶는다 → themes/<테마>/assets.js
   python3 bake.py 작업폴더 [spaces | smartfarm]      작업폴더: rooms.py(또는 farm.py)와 sim.cpp 의 결과"""
import base64
import io
import json
import os
import sys
import zlib
import numpy as np
from PIL import Image
S, NAME = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'spaces'
OUT = __file__.rsplit('/', 3)[0] + '/plugin/skills/html-deck/themes/' + NAME + '/assets.js'
b64 = lambda b: base64.b64encode(b).decode()


def uri(im, q):
    b = io.BytesIO(); im.save(b, 'WEBP', method=6, quality=q); print(f'  {len(b.getvalue()) // 1024}KB', im.size); return 'data:image/webp;base64,' + b64(b.getvalue())


TRUE = {'spaces': [.25, .15, .35, .6, .15, .6, 0], 'smartfarm': [.35, .25, .3, .6, .3, .6, 0]}[NAME]      # 방 색이 되비치며 짙어진 만큼 빛의 색을 덜어 냄(노랑이 주황으로, 보라가 파랑으로 기울지 않게)

def pack(f):
    """모양: 자리·펼친 자리(작물은 가려진 정도와 흔들림)·색·방향을 정수로, 앞 값과의 차이로"""
    z = np.load(f); p = z['p'][:, [0, 2, 1]] * [1, 1, -1]; n = z['n'][:, [0, 2, 1]] * [1, 1, -1]      # 블렌더(z 위) → three(y 위)
    lo, hi = p.min(0), p.max(0); q = np.round((p - lo) / (hi - lo) * 65535).astype('u2'); u = np.round(z['uv'].clip(0, 1) * 65535).astype('u2'); c = np.round(np.sqrt(z['c'].clip(0, 1)) * 255).astype('u2'); m = (np.round(n * 127) + 128).astype('u2')
    v, inv = np.unique(np.hstack([q, u, c, m]), axis=0, return_inverse=True); t = inv.reshape(-1)[z['t']].reshape(-1, 3); a, b, d = (v[t[:, k], :3].astype('i8') for k in range(3)); t = t[np.abs(np.cross((b - a) * (hi - lo), (d - a) * (hi - lo))).sum(1) > 0]
    d = np.diff(v[:, :5].astype('i4'), axis=0, prepend=0).astype('u2'); raw = b''.join([(d & 255).astype('u1').T.tobytes(), (d >> 8).astype('u1').T.tobytes(), v[:, 5:].astype('u1').T.tobytes(), t.astype('<u4' if len(v) > 65535 else '<u2').T.tobytes()])
    return {'n': len(v), 't': len(t), 'lo': lo.round(4).tolist(), 'hi': hi.round(4).tolist(), 'g': b64(zlib.compress(raw, 9))}


A = {'rooms': []}
for i in range(7):
    q = pack(f'{S}/room{i}.npz')
    R = 1024 if i < 6 else 512; L = np.fromfile(f'{S}/clean{i}.f32', 'f4').reshape(R, R, 4)[..., :3]; g = L.mean(2, keepdims=True); w = TRUE[i]; L = L * (1 - w) + g * w; k = float(np.percentile(L, 99.7)); im = Image.fromarray((np.sqrt((L / k).clip(0, 1)) * 255 + .5).astype('u1'))
    A['rooms'].append({**q, 'k': round(k, 3), 'l': uri(im, 82)}); print('방', i, q['n'], q['t'], len(q['g']) // 1024, 'KB')
b = np.fromfile(S + '/balls.i16', '<i2'); N = 130; F = (len(b) - N) // N // 3; q = b[N:].reshape(F, N, 3); d = np.diff(q, axis=0, prepend=q[:1] * 0).astype('<i2').transpose(2, 1, 0)
A['balls'] = {'n': N, 'f': F, 'r': b[:N].tolist(), 'g': b64(zlib.compress(d.tobytes(), 9))}; print('공', len(A['balls']['g']) // 1024, 'KB')
A['caustics'] = uri(Image.fromarray(np.fromfile(S + '/caustics.u8', 'u1').reshape(1024, 1024)), 60)
if os.path.exists(S + '/farm.json'):      # 작물 모형과 심은 자리, 불빛
    J = json.load(open(S + '/farm.json')); K = ['lettuce', 'berry', 'tomato', 'tree', 'sprout', 'crop']; A['kinds'] = {k: pack(f'{S}/kind_{k}.npz') for k in K}; A['lamp'] = [[q[0], *[round(v, 3) for v in q[1:7]], q[7]] for q in J['lamp']]
    A['plants'] = [[K.index(q[0]), q[1], *[round(v, 2) for v in q[2:5]], round(q[5], 1), round(q[6], 2), int(q[7]), *q[8]] for q in J['inst']]; print('작물', sum(len(v['g']) for v in A['kinds'].values()) // 1024, 'KB', len(A['plants']))
js = f'window.{NAME.upper()}_ASSETS=' + json.dumps(A, separators=(',', ':')) + ';\n'; open(OUT, 'w').write(js); print('합계', len(js) // 1024, 'KB')
