"""먹과 물(ink)의 종이·먹 결 그림을 덱에 싣는 파일로 묶는다 → themes/ink/assets.js
   python3 pack.py 작업폴더      작업폴더: wash 가 만든 wash.ppm (Pillow)"""
import base64
import io
import json
import sys
from PIL import Image
OUT = __file__.rsplit('/', 3)[0] + '/plugin/skills/html-deck/themes/ink/assets.js'
im = Image.open(sys.argv[1] + '/wash.ppm').convert('RGB'); buf = io.BytesIO(); im.save(buf, 'WEBP', method=6, quality=82)
js = 'window.INK_ASSETS=' + json.dumps({'wash': 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode(), 'size': im.size[0]}, separators=(',', ':')) + ';\n'
open(OUT, 'w').write(js); print('결 그림', im.size, len(js) // 1024, 'KB')
