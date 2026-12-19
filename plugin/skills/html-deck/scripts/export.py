#!/usr/bin/env python3
"""HTML 발표자료 → 장마다 그림(PNG) · PDF · 미리보기 한 장.

    python3 scripts/export.py out/deck.html --pdf out/deck.pdf
    python3 scripts/export.py out/deck.html --png out/slides --sheet out/미리보기.jpg

3D 배경까지 그대로 찍기 위해 브라우저(Playwright)로 장마다 완성 화면을 찍어 모읍니다.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('html')
    ap.add_argument('--pdf')
    ap.add_argument('--png', help='장 그림을 둘 폴더')
    ap.add_argument('--sheet', help='16장을 한 장에 모은 미리보기(jpg)')
    a = ap.parse_args()
    if not (a.pdf or a.png or a.sheet):
        sys.exit('--pdf · --png · --sheet 중 하나 이상을 주세요')
    from PIL import Image
    shots = a.png or tempfile.mkdtemp(prefix='deckshots_')
    r = subprocess.run(['node', os.path.join(HERE, 'check.js'), a.html, '--shots', shots], text=True, capture_output=True)
    print(r.stdout.strip())
    if r.returncode == 2:
        sys.exit(r.stderr)
    fs = sorted(os.path.join(shots, f) for f in os.listdir(shots) if f.endswith('.png'))
    if not fs:
        sys.exit('그림을 찍지 못했습니다')
    if a.pdf:
        ims = [Image.open(f).convert('RGB') for f in fs]
        ims[0].save(a.pdf, save_all=True, append_images=ims[1:], resolution=144)
        print('PDF:', a.pdf)
    if a.sheet:
        subprocess.run([sys.executable, os.path.join(HERE, 'sheet.py'), shots, a.sheet], check=True)
    if not a.png:
        shutil.rmtree(shots, ignore_errors=True)


if __name__ == '__main__':
    main()
