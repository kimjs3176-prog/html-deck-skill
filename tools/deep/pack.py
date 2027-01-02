"""sea 가 만든 그림을 webp 로 눌러 themes/deep/assets.js 로 묶는다.  python3 tools/deep/pack.py 나온폴더"""
import base64, io, json, os, sys
from PIL import Image
TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def webp(name, q, gray=False):
    im = Image.open(os.path.join(sys.argv[1], name + '.ppm')); b = io.BytesIO()
    (im.convert('L').convert('RGB') if gray else im).save(b, 'WEBP', quality=q, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()


A = {'caustic': webp('caustic', 82, True), 'rock': webp('rock', 84), 'coral': webp('coral', 80), 'fan': webp('fan', 82)}
p = os.path.join(TOP, 'plugin', 'skills', 'html-deck', 'themes', 'deep', 'assets.js'); os.makedirs(os.path.dirname(p), exist_ok=True)
open(p, 'w', encoding='utf-8').write('window.DEEP_ASSETS = ' + json.dumps(A) + ';\n'); print({k: len(v) // 1024 for k, v in A.items()}, 'KB')
