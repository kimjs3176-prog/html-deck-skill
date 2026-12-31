"""행성 항해(voyage)의 계산 결과를 덱에 싣는 파일로 묶는다 → themes/voyage/planets.js
   python3 bake.py 작업폴더      작업폴더: planets(planets.cpp) 가 만든 k0.u8 k1.u8 k2.u8 galaxy.f32"""
import base64
import io
import json
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
S = sys.argv[1]
OUT = __file__.rsplit('/', 3)[0] + '/plugin/skills/html-deck/themes/voyage/planets.js'


def uri(im, **k):
    b = io.BytesIO(); im.save(b, 'WEBP', method=6, **k); d = b.getvalue(); print(f'  {len(d) // 1024}KB', im.size)
    return 'data:image/webp;base64,' + base64.b64encode(d).decode()


A = {'k': []}
for k in range(3):
    a = np.fromfile(f'{S}/k{k}.u8', 'u1').reshape(4096, 2048)
    A['k'].append(uri(Image.fromarray(a[:2048] if k == 0 else a), quality=(42, 34, 26)[k]))      # 가스 행성은 기울기가 없다
g = np.fromfile(S + '/galaxy.f32', 'f4').reshape(1600, 1600, 3)
g = np.dstack([gaussian_filter(g[..., c], .9) for c in range(3)])
g = np.clip(1 - np.exp(-g * .30), 0, 1) ** (1 / 2.2); al = g.max(2, keepdims=True)      # 검은 바탕 대신 투명하게
im = Image.fromarray((np.dstack([g / np.maximum(al, 1e-3), np.clip(al * 1.08 - .08, 0, 1)]) * 255).clip(0, 255).astype('u1')).resize((1024, 1024), Image.LANCZOS)
A['galaxy'] = uri(im, quality=60, alpha_quality=92)
js = 'window.VOYAGE_ASSETS=' + json.dumps(A, separators=(',', ':')) + ';\n'
open(OUT, 'w').write(js); print('합계', len(js) // 1024, 'KB')
