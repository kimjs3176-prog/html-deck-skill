"""종이 조형(paper)의 소재를 덱에 싣는 파일로 묶는다 → themes/paper/assets.js
   python3 bake.py 작업폴더      작업폴더: relief.py · fibre.cpp 의 결과 (numpy·Pillow)"""
import base64
import io
import json
import sys
import zlib
import numpy as np
from PIL import Image
S = sys.argv[1]
OUT = __file__.rsplit('/', 3)[0] + '/plugin/skills/html-deck/themes/paper/assets.js'
b64 = lambda b: base64.b64encode(b).decode()
R = 2048


def uri(im, q):
    b = io.BytesIO(); im.save(b, 'WEBP', method=6, quality=q); print(f'  {len(b.getvalue()) // 1024}KB', im.size); return 'data:image/webp;base64,' + b64(b.getvalue())


z = np.load(f'{S}/paper.npz'); p = z['p'][:, [0, 2, 1]] * [1, 1, -1]; n = z['n'][:, [0, 2, 1]] * [1, 1, -1]      # 블렌더(z 위) → three(y 위)
lo, hi = p.min(0), p.max(0); q = np.round((p - lo) / (hi - lo) * 65535).astype('u2'); u = np.round(z['uv'].clip(0, 1) * 65535).astype('u2'); c = np.round(np.sqrt(z['c'].clip(0, 1)) * 255).astype('u2'); m = (np.round(n * 127) + 128).astype('u2')
v, inv = np.unique(np.hstack([q, u, c, m]), axis=0, return_inverse=True); t = inv.reshape(-1)[z['t']].reshape(-1, 3); a, b, d = (v[t[:, k], :3].astype('i8') for k in range(3)); t = t[np.abs(np.cross((b - a) * (hi - lo), (d - a) * (hi - lo))).sum(1) > 0]
d = np.diff(v[:, :5].astype('i4'), axis=0, prepend=0).astype('u2'); raw = b''.join([(d & 255).astype('u1').T.tobytes(), (d >> 8).astype('u1').T.tobytes(), v[:, 5:].astype('u1').T.tobytes(), t.astype('<u4' if len(v) > 65535 else '<u2').T.tobytes()])
raw4 = np.fromfile(f'{S}/light.f32', 'f4').reshape(R, R, 4); M = (raw4[..., 3] > .5).astype('f4')
# 잡티 지우기: 종이는 모두 한 평면이라 넓게 고르면 앞 종이에 가려진 어두운 자리가 번져 나온다. 그래서 좁게(2.2점)만 고르고, 빈 칸은 가까운 값으로 메운다
def blur(a, r):
    x = np.arange(-int(r * 3), int(r * 3) + 1); w = np.exp(-x * x / (2 * r * r)); w /= w.sum(); a = a.astype('f4')
    for ax in (0, 1): a = sum(wk * np.roll(a, int(d), ax) for wk, d in zip(w, x))
    return a


soft = lambda r: np.dstack([blur(raw4[..., c] * M, r) for c in range(3)]) / np.maximum(blur(M, r), 1e-4)[..., None]
L = soft(2.2); far = soft(14); L = np.where(M[..., None] > .5, L, np.where(blur(M, 2.2)[..., None] > .02, L, far))
lit = L.max(2)[M > .5]; k = float(np.median(lit[lit > .6 * np.percentile(lit, 99)]))      # 그늘 없이 빛을 받는 종이 면이 1 (앞 종이에 가려진 어두운 자리는 빼고 센다)
L[:7, :7] = k * .9      # 옆면·뒷면이 모인 구석: 고른 밝기로
A = {'paper': {'n': len(v), 't': len(t), 'lo': lo.round(4).tolist(), 'hi': hi.round(4).tolist(), 'g': b64(zlib.compress(raw, 9)), 'k': round(k, 4), 'l': uri(Image.fromarray((np.sqrt((L / k).clip(0, 1)) * 255 + .5).astype('u1')), 88)}}
print('종이', len(v), len(t), len(A['paper']['g']) // 1024, 'KB')
A['fibre'] = uri(Image.fromarray(np.fromfile(f'{S}/fibre.u8', 'u1').reshape(512, 512)), 70)
js = 'window.PAPER_ASSETS=' + json.dumps(A, separators=(',', ':')) + ';\n'; open(OUT, 'w').write(js); print('합계', len(js) // 1024, 'KB')
