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
from contextlib import ExitStack
import json
import os
from pathlib import Path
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
    try:
        run_export(a)
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        sys.exit(f'내보내기 실패: {e}')


def capture(html, shots, report):
    from PIL import Image

    r = subprocess.run(
        ['node', os.path.join(HERE, 'check.js'), html, '--shots', str(shots),
         '--no-contrast', '--capture-report', str(report)], text=True, capture_output=True,
    )
    if r.stdout.strip():
        print(r.stdout.strip())
    if r.returncode not in (0, 1) or not report.is_file():
        raise RuntimeError(r.stderr.strip() or f'브라우저가 캡처를 마치지 못했습니다 (종료 코드 {r.returncode})')
    try:
        info = json.loads(report.read_text(encoding='utf-8'))
        n, errors, warnings = info['slides'], info['errors'], info['warnings']
        if (type(n) is not int or n < 1 or not isinstance(errors, list)
                or not isinstance(warnings, list) or r.returncode != bool(errors or warnings)):
            raise ValueError('unexpected capture report')
    except (ValueError, TypeError, KeyError) as e:
        raise RuntimeError('캡처 결과 보고서가 올바르지 않습니다') from e
    if errors:
        raise RuntimeError(f'브라우저 오류로 결과를 저장하지 않았습니다: {errors[0]}')

    names = [f'{i:02d}.png' for i in range(1, n + 1)]
    if set(names) != {p.name for p in shots.iterdir() if p.suffix == '.png'}:
        raise RuntimeError(f'캡처가 불완전합니다: {n}장 모두 필요합니다')
    files = [shots / name for name in names]
    for f in files:
        with Image.open(f) as im:
            if im.format != 'PNG' or im.size != (1920, 1080):
                raise RuntimeError(f'슬라이드 그림 형식 또는 크기 오류: {f.name}')
            im.load()
    return files


def save_pdf(files, out):
    from PIL import Image
    pages = []
    try:
        for f in files:
            with Image.open(f) as im:
                pages.append(im.convert('RGB'))
        pages[0].save(out, format='PDF', save_all=True, append_images=pages[1:], resolution=144)
    finally:
        for im in pages:
            im.close()


def run_export(a):
    with ExitStack() as stack:
        tmp = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='deckshots_')))
        shots = tmp / 'shots'
        files = capture(a.html, shots, tmp / 'report.json')

        # Build every requested output first; replace final files individually
        # only after all formats succeeded. Existing/unrelated PNGs are not inputs.
        destinations = {}

        def stage(out):
            dest = Path(out).absolute()
            key = os.path.normcase(os.path.realpath(dest))
            if key == os.path.normcase(os.path.realpath(a.html)) or key in destinations or dest.is_dir():
                raise RuntimeError(f'출력 경로가 겹치거나 파일 경로가 아닙니다: {out}')
            dest.parent.mkdir(parents=True, exist_ok=True)
            folder = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='.deck-', dir=dest.parent)))
            candidate = folder / dest.name
            destinations[key] = candidate, dest
            return candidate

        if a.pdf:
            save_pdf(files, stage(a.pdf))
        if a.pptx:
            to_pptx(a.html, files, stage(a.pptx))
        if a.sheet:
            subprocess.run([sys.executable, os.path.join(HERE, 'sheet.py'), str(shots), str(stage(a.sheet))],
                           check=True, capture_output=True, text=True)
        if a.png:
            folder = Path(a.png)
            for f in files:
                shutil.copyfile(f, stage(folder / f.name))
        for candidate, dest in destinations.values():
            os.replace(candidate, dest)
        for label, output in [('PDF', a.pdf), ('PPTX', a.pptx), ('미리보기', a.sheet), ('PNG', a.png)]:
            if output:
                print(f'{label}: {output}')


def to_pptx(html_path, pngs, out):
    """장 그림을 16:9 파워포인트로. 제목은 장 이름(개요 보기)으로, notes 는 발표자 노트로."""
    import html as H
    import re
    try:
        from pptx import Presentation
        from pptx.util import Emu
    except ImportError:
        sys.exit('PPTX 로 내보내려면 python-pptx 가 필요합니다: pip install python-pptx')
    with open(html_path, encoding='utf-8') as f:
        src = f.read()
    meta = [(H.unescape(t), H.unescape(n)) for t, n in re.findall(r'<section class="slide[^"]*"[^>]*?data-title="([^"]*)" data-notes="([^"]*)"', src)]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    blank = prs.slide_layouts[6]
    for i, png in enumerate(pngs):
        sl = prs.slides.add_slide(blank)
        pic = sl.shapes.add_picture(os.fspath(png), 0, 0, prs.slide_width, prs.slide_height)
        t, n = meta[i] if i < len(meta) else ('', '')
        pic.name = (t or f'{i + 1}장')[:60]
        n = re.sub(r'<br\s*/?>', '\n', n)
        n = re.sub(r'<[^>]+>', '', n).strip()
        if n:
            sl.notes_slide.notes_text_frame.text = n
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    prs.save(os.fspath(out))


if __name__ == '__main__':
    main()
