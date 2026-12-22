#!/usr/bin/env python3
"""HTML 발표자료 → 장마다 그림(PNG) · PDF · 파워포인트(PPTX) · 미리보기 한 장.

    python3 scripts/export.py out/deck.html --pdf out/deck.pdf
    python3 scripts/export.py out/deck.html --pptx out/deck.pptx     # 장마다 완성 화면 + 발표자 노트
    python3 scripts/export.py out/deck.html --pptx-edit out/deck-고침용.pptx   # 글은 글상자라 파워포인트에서 고칠 수 있음
    python3 scripts/export.py out/deck.html --png out/slides --sheet out/미리보기.jpg

--pptx 는 장마다 완성 화면(16:9 전체)을 한 장씩 넣고, 원고의 notes 를 발표자 노트로 옮깁니다(보이는 그대로).
--pptx-edit 는 글만 글상자로 옮겨 파워포인트에서 고칠 수 있습니다. 카드·차트·그림은 배경 그림 안에 있고, 글꼴은 맑은 고딕으로 바뀝니다.
PDF 에는 보이지 않는 글이 함께 들어가 찾기·복사가 되고, 장 제목이 책갈피가 됩니다.

3D 배경까지 그대로 찍기 위해 브라우저(Playwright)로 장마다 완성 화면을 찍어 모읍니다.
"""
import argparse
from contextlib import ExitStack
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pdftext  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('html')
    ap.add_argument('--pdf')
    ap.add_argument('--png', help='장 그림을 둘 폴더')
    ap.add_argument('--sheet', help='16장을 한 장에 모은 미리보기(jpg)')
    ap.add_argument('--pptx', help='파워포인트 파일(장마다 완성 화면 + 발표자 노트)')
    ap.add_argument('--pptx-edit', help='글을 고칠 수 있는 파워포인트(글은 글상자, 나머지는 배경 그림)')
    a = ap.parse_args()
    if not (a.pdf or a.png or a.sheet or a.pptx or a.pptx_edit):
        sys.exit('--pdf · --pptx · --pptx-edit · --png · --sheet 중 하나 이상을 주세요')
    try:
        run_export(a)
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        sys.exit(f'내보내기 실패: {e}')


def capture(html, shots, report, texts=None, bare=None):
    from PIL import Image

    r = subprocess.run(
        ['node', os.path.join(HERE, 'check.js'), html, '--shots', str(shots),
         '--no-contrast', '--capture-report', str(report)]
        + (['--texts', str(texts)] if texts else []) + (['--bare', str(bare)] if bare else []), text=True, capture_output=True,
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


def slide_meta(html_path):
    """장마다 (제목, 발표자 노트), 그리고 문서 제목"""
    import html as H
    import re
    with open(html_path, encoding='utf-8') as f:
        src = f.read()
    meta = []
    for t, n in re.findall(r'<section class="slide[^"]*"[^>]*?data-title="([^"]*)" data-notes="([^"]*)"', src):
        n = re.sub(r'<br\s*/?>', '\n', H.unescape(n))
        meta.append((re.sub(r'<[^>]+>|==|\*\*', '', H.unescape(t)).strip(), re.sub(r'<[^>]+>', '', n).strip()))
    doc = re.search(r'<title>(.*?)</title>', src, re.S)
    return meta, H.unescape(doc.group(1)).strip() if doc else ''


def run_export(a):
    with ExitStack() as stack:
        tmp = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='deckshots_')))
        shots = tmp / 'shots'
        edit = getattr(a, 'pptx_edit', None)
        words, bare = tmp / 'texts.json', tmp / 'bare'
        files = capture(a.html, shots, tmp / 'report.json', words if a.pdf or edit else None, bare if edit else None)
        texts = json.loads(words.read_text(encoding='utf-8')) if words.is_file() else []
        if edit and (len(texts) != len(files) or any(not (bare / f.name).is_file() for f in files)):
            raise RuntimeError('글의 자리를 읽지 못했습니다')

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
            meta, doc = slide_meta(a.html)
            pdftext.write(files, stage(a.pdf), texts, [t for t, _ in meta], doc)
        if a.pptx:
            to_pptx(a.html, files, stage(a.pptx))
        if edit:
            to_pptx_edit(a.html, [bare / f.name for f in files], texts, stage(edit))
        if a.sheet:
            subprocess.run([sys.executable, os.path.join(HERE, 'sheet.py'), str(shots), str(stage(a.sheet))],
                           check=True, capture_output=True, text=True)
        if a.png:
            folder = Path(a.png)
            for f in files:
                shutil.copyfile(f, stage(folder / f.name))
        for candidate, dest in destinations.values():
            os.replace(candidate, dest)
        for label, output in [('PDF', a.pdf), ('PPTX', a.pptx), ('글을 고칠 수 있는 PPTX', edit), ('미리보기', a.sheet), ('PNG', a.png)]:
            if output:
                print(f'{label}: {output}')


def open_pptx():
    try:
        from pptx import Presentation
        from pptx.util import Emu
    except ImportError:
        sys.exit('PPTX 로 내보내려면 python-pptx 가 필요합니다: pip install python-pptx')
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    return prs


def to_pptx(html_path, pngs, out):
    """장 그림을 16:9 파워포인트로. 제목은 장 이름(개요 보기)으로, notes 는 발표자 노트로."""
    prs, (meta, _) = open_pptx(), slide_meta(html_path)
    blank = prs.slide_layouts[6]
    for i, png in enumerate(pngs):
        sl = prs.slides.add_slide(blank)
        pic = sl.shapes.add_picture(os.fspath(png), 0, 0, prs.slide_width, prs.slide_height)
        t, n = meta[i] if i < len(meta) else ('', '')
        pic.name = (t or f'{i + 1}장')[:60]
        if n:
            sl.notes_slide.notes_text_frame.text = n
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    prs.save(os.fspath(out))


SERIF = ('SerifEmb', 'Noto Serif', 'Nanum Myeongjo', 'Gowun Batang', 'serif')


def to_pptx_edit(html_path, bare, texts, out):
    """글을 고칠 수 있는 파워포인트: 글을 지운 장 그림을 슬라이드 배경으로 깔고, 글은 같은 자리의 글상자로 옮긴다.
    제목은 제목 개체라 개요 보기에도 나온다. 차트·그림·카드 모양은 배경 그림 안에 있다."""
    from lxml import etree
    prs, (meta, _) = open_pptx(), slide_meta(html_path)
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Emu, Pt
    px = 6350                                                     # 1920px = 12192000 EMU
    A, P, R = (qn(x + ':x')[1:-2] for x in 'apr')
    for i, png in enumerate(bare):
        sl = prs.slides.add_slide(prs.slide_layouts[5])           # 제목만
        rid = sl.part.get_or_add_image_part(os.fspath(png))[1]
        sl._element.cSld.insert(0, etree.fromstring(
            f'<p:bg xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}"><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="{rid}"/><a:srcRect/>'
            '<a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>'))
        title = sl.shapes.title
        for box in texts[i] if i < len(texts) else []:
            one = len(box['lines']) == 1
            lh, n = max(box['lh'], box['h'] if one else 0), len(box['lines'])
            mid = box['lines'][0]['y'] + box['lines'][0]['h'] / 2      # 첫 줄 가운데
            y, h = mid - lh / 2, lh * n
            slack = box['w'] * .22 + 16                           # 글꼴이 바뀌어 조금 넓어져도 줄이 바뀌지 않게
            left = box['x'] - {'left': 0, 'center': slack / 2, 'right': slack}[box['align']]
            if box['title'] and title is not None:
                sh, title = title, None
            else:
                sh = sl.shapes.add_textbox(0, 0, 0, 0)
            sh.left, sh.top, sh.width, sh.height = (Emu(round(v * px)) for v in (left, y, box['w'] + slack, h))
            tf = sh.text_frame
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.word_wrap = True
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE if one else MSO_ANCHOR.TOP
            para = tf.paragraphs[0]
            para.alignment = {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}[box['align']]
            if not one:
                para.line_spacing = Pt(round(lh / 2, 1))
            for j, ln in enumerate(box['lines']):
                if j:
                    para.add_line_break()
                for run in ln['runs']:
                    r = para.add_run()
                    r.text = run['t']
                    f = r.font
                    f.size, f.bold = Pt(max(1, round(run['size'] / 2, 1))), run['bold']
                    f.color.rgb = RGBColor(*(max(0, min(255, c)) for c in run['color']))
                    pr = r._r.get_or_add_rPr()
                    if run['a'] < .98:
                        clr = pr.find('.//' + qn('a:srgbClr'))
                        etree.SubElement(clr, qn('a:alpha')).set('val', str(round(run['a'] * 100000)))
                    # 한글은 맑은 고딕이 더 넓어 조금 더 좁힌다. 숫자는 폭이 비슷하므로 그대로(더 좁히면 서로 겹친다)
                    ko, big = len(re.findall('[가-힣]', run['t'])), run['size'] >= 48
                    pull = (.06 if big else .03) if ko * 2 > len(run['t'].strip()) else .02 if ko else 0
                    pr.set('spc', str(round((run['gap'] - run['size'] * pull) * 50)))
                    pr.set('lang', 'ko-KR')
                    face = '바탕' if run['font'].startswith(SERIF) else '맑은 고딕'
                    for tag in ('a:latin', 'a:ea', 'a:cs'):
                        etree.SubElement(pr, qn(tag)).set('typeface', face)
            sh.name = ('제목' if box['title'] else '글') + ' · ' + ''.join(r['t'] for r in box['lines'][0]['runs'])[:20]
        t, note = meta[i] if i < len(meta) else ('', '')
        if title is not None:                                     # 제목 칸이 없는 장: 화면 밖 제목으로 개요에만 보이게
            title.left, title.top, title.width, title.height = Emu(0), Emu(-1200000), Emu(9000000), Emu(500000)
            title.text_frame.text = t or f'{i + 1}장'
            title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
        if note:
            sl.notes_slide.notes_text_frame.text = note
    prs.save(os.fspath(out))


if __name__ == '__main__':
    main()
