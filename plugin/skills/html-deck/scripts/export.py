#!/usr/bin/env python3
"""HTML 발표자료 → 장마다 그림(PNG) · PDF · 파워포인트(PPTX) · 미리보기 한 장.

    python3 scripts/export.py out/deck.html --pdf out/deck.pdf
    python3 scripts/export.py out/deck.html --pptx out/deck.pptx     # 장마다 완성 화면 + 발표자 노트
    python3 scripts/export.py out/deck.html --png out/slides --sheet out/미리보기.jpg

PPTX 는 장마다 완성 화면(16:9 전체)을 한 장씩 넣고, 원고의 notes 를 발표자 노트로 옮깁니다.
글자를 고칠 땐 원고(YAML)를 고쳐 다시 만드세요(그림이라 PPT 안에서 글자 편집은 안 됨).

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
    ap.add_argument('--pptx', help='파워포인트 파일(장마다 완성 화면 + 발표자 노트)')
    a = ap.parse_args()
    if not (a.pdf or a.png or a.sheet or a.pptx):
        sys.exit('--pdf · --pptx · --png · --sheet 중 하나 이상을 주세요')
    from PIL import Image
    shots = a.png or tempfile.mkdtemp(prefix='deckshots_')
    r = subprocess.run(['node', os.path.join(HERE, 'check.js'), a.html, '--shots', shots, '--no-contrast'], text=True, capture_output=True)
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
    if a.pptx:
        to_pptx(a.html, fs, a.pptx)
        print('PPTX:', a.pptx)
    if a.sheet:
        subprocess.run([sys.executable, os.path.join(HERE, 'sheet.py'), shots, a.sheet], check=True)
    if not a.png:
        shutil.rmtree(shots, ignore_errors=True)


def to_pptx(html_path, pngs, out):
    """장 그림을 16:9 파워포인트로. 제목은 장 이름(개요 보기)으로, notes 는 발표자 노트로."""
    import html as H
    import re
    try:
        from pptx import Presentation
        from pptx.util import Emu
    except ImportError:
        sys.exit('PPTX 로 내보내려면 python-pptx 가 필요합니다: pip install python-pptx')
    src = open(html_path, encoding='utf-8').read()
    meta = [(H.unescape(t), H.unescape(n)) for t, n in re.findall(r'<section class="slide[^"]*"[^>]*?data-title="([^"]*)" data-notes="([^"]*)"', src)]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    blank = prs.slide_layouts[6]
    for i, png in enumerate(pngs):
        sl = prs.slides.add_slide(blank)
        pic = sl.shapes.add_picture(png, 0, 0, prs.slide_width, prs.slide_height)
        t, n = meta[i] if i < len(meta) else ('', '')
        pic.name = (t or f'{i + 1}장')[:60]
        n = re.sub(r'<br\s*/?>', '\n', n)
        n = re.sub(r'<[^>]+>', '', n).strip()
        if n:
            sl.notes_slide.notes_text_frame.text = n
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    prs.save(out)


if __name__ == '__main__':
    main()
