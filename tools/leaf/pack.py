"""잎 스캔(Leaf001 4K, CC0)에서 잎맥이 고른 가운데만 잘라 themes/leaf/assets.js 로 묶는다.
쓰는 법: python3 -I pack.py <압축을 푼 폴더>   (Color.jpg · NormalGL.jpg)"""
import base64, glob, io, json, os, sys
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'plugin', 'skills', 'html-deck', 'themes', 'leaf', 'assets.js')
A = {}
for k, q in (('Color', 80), ('NormalGL', 78)):
    m = Image.open(glob.glob(os.path.join(sys.argv[1], f'*_{k}.jpg'))[0]).convert('RGB'); w, h = m.size
    b = io.BytesIO(); m.crop((int(w * .125), int(h * .40), int(w * .395), int(h * .74))).save(b, 'WEBP', quality=q, method=6)
    A[k[:5].lower()] = 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
open(OUT, 'w').write('window.LEAF_ASSETS=' + json.dumps(A) + ';\n'); print({k: len(v) // 1024 for k, v in A.items()}, 'KB')
