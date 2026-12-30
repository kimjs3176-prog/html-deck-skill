#!/usr/bin/env python3
"""HTML 발표자료 → 장마다 그림(PNG) · PDF · 파워포인트(PPTX) · 미리보기 한 장.

    python3 scripts/export.py out/deck.html --pdf out/deck.pdf
    python3 scripts/export.py out/deck.html --pptx out/deck.pptx     # 장마다 완성 화면 + 발표자 노트
    python3 scripts/export.py out/deck.html --pptx-edit out/deck-고침용.pptx   # 글은 글상자라 파워포인트에서 고칠 수 있음
    python3 scripts/export.py out/deck.html --pptx-video out/deck-영상.pptx   # 장마다 움직임을 영상으로 넣음(ffmpeg 필요)
    python3 scripts/export.py out/deck.html --png out/slides --sheet out/미리보기.jpg

--pptx 는 장마다 완성 화면(16:9 전체)을 한 장씩 넣고, 원고의 notes 를 발표자 노트로 옮깁니다(보이는 그대로).
--pptx-edit 는 글을 글상자로, 차트·표를 파워포인트의 차트·표로 옮겨 고칠 수 있습니다. 카드·그림은 배경 그림 안에 있고, 글꼴은 맑은 고딕으로 바뀝니다.
--pptx-video 는 장 바꿈과 등장 연출을 장마다 MP4 로 녹화해 넣습니다. 슬라이드쇼에서 장을 넘기면 저절로 재생되고, 끝나면 완성 화면이 남습니다.
  편집 화면·인쇄에서는 완성 화면이 보입니다. 누를 때마다 나오는 장(steps: click)은 한 영상으로 이어집니다.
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
    ap.add_argument('--pptx-edit', help='글을 고칠 수 있는 파워포인트(글은 글상자, 차트·표는 파워포인트 것, 나머지는 배경 그림)')
    ap.add_argument('--pptx-video', help='장마다 움직임을 영상으로 넣은 파워포인트(ffmpeg 필요, 장마다 몇 초~몇십 초 걸림)')
    ap.add_argument('--pptx-live', help='배경은 장마다 영상, 글은 고칠 수 있는 글상자, 카드·글은 파워포인트 애니메이션으로 등장(ffmpeg 필요, 오래 걸림)')
    ap.add_argument('--seconds', type=float, default=4.5, help='--pptx-live 에서 장이 열릴 때 영상의 최소 길이(초, 기본 4.5). 그 뒤로 5초 영상이 끊김 없이 되풀이됨')
    ap.add_argument('--fps', type=int, default=24, help='--pptx-video 의 초당 장면 수(기본 24)')
    ap.add_argument('--light', action='store_true', help='--pptx-video 를 가벼운 화질로(흐림 효과·입자를 줄임). 그래픽카드 없는 PC 에서 몇 배 빠름')
    a = ap.parse_args()
    if not (a.pdf or a.png or a.sheet or a.pptx or a.pptx_edit or a.pptx_video or a.pptx_live):
        sys.exit('--pdf · --pptx · --pptx-edit · --pptx-video · --png · --sheet 중 하나 이상을 주세요')
    try:
        run_export(a)
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        sys.exit(f'내보내기 실패: {e}')


def capture(html, shots, report, texts=None, bare=None, parts=None):
    from PIL import Image

    r = subprocess.run(
        ['node', os.path.join(HERE, 'check.js'), html, '--shots', str(shots),
         '--no-contrast', '--capture-report', str(report)]
        + (['--texts', str(texts)] if texts else []) + (['--bare', str(bare)] if bare else []) + (['--parts', str(parts)] if parts else []), text=True, capture_output=True,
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
        video, live = getattr(a, 'pptx_video', None), getattr(a, 'pptx_live', None)
        words, bare, parts = tmp / 'texts.json', tmp / 'bare', tmp / 'parts'
        files = [] if video and not (a.pdf or a.png or a.sheet or a.pptx or edit or live) else capture(a.html, shots, tmp / 'report.json', words if a.pdf or edit or live else None, bare if edit or live else None, parts if live else None)
        texts = json.loads(words.read_text(encoding='utf-8')) if words.is_file() else []
        if (edit or live) and (len(texts) != len(files) or any(not (bare / f.name).is_file() for f in files)):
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
        if video:
            to_pptx_video(a.html, tmp / 'video', stage(video), getattr(a, 'fps', 24), getattr(a, 'light', False))
        if live:
            rows = record(a.html, tmp / 'live', getattr(a, 'fps', 24), getattr(a, 'light', False), ['--bg', '--min', str(getattr(a, 'seconds', 4.5)), '--loop', '5', '--scale', '.6667', '--jobs', str(os.cpu_count() or 2)])
            to_pptx_edit(a.html, [bare / f.name for f in files], texts, stage(live), (tmp / 'live', parts, rows))
        if a.sheet:
            subprocess.run([sys.executable, os.path.join(HERE, 'sheet.py'), str(shots), str(stage(a.sheet))],
                           check=True, capture_output=True, text=True)
        if a.png:
            folder = Path(a.png)
            for f in files:
                shutil.copyfile(f, stage(folder / f.name))
        for candidate, dest in destinations.values():
            os.replace(candidate, dest)
        for label, output in [('PDF', a.pdf), ('PPTX', a.pptx), ('글을 고칠 수 있는 PPTX', edit), ('영상이 든 PPTX', video), ('배경이 움직이고 글을 고칠 수 있는 PPTX', live), ('미리보기', a.sheet), ('PNG', a.png)]:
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


def video_timing(video_id, last_id, ms):
    """장이 열리면 영상을 바로 틀고, 끝나면 완성 화면 그림을 나타나게 하는 파워포인트 연출"""
    def effect(n, preset, node, body, delay=0):
        return (f'<p:par><p:cTn id="{n}" fill="hold"><p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
                f'<p:par><p:cTn id="{n + 1}" {preset} nodeType="{node}"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
                f'<p:childTnLst>{body}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
    play = effect(5, 'presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold"', 'afterEffect',
                  f'<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="7" dur="{ms}" fill="hold"/>'
                  f'<p:tgtEl><p:spTgt spid="{video_id}"/></p:tgtEl></p:cBhvr></p:cmd>')
    show = effect(8, 'presetID="1" presetClass="entr" presetSubtype="0" fill="hold"', 'afterEffect',
                  f'<p:set><p:cBhvr><p:cTn id="10" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                  f'<p:tgtEl><p:spTgt spid="{last_id}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
                  f'<p:to><p:strVal val="visible"/></p:to></p:set>', ms)
    return ('<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par>'
            '<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
            '<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
            '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
            f'{play}{show}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
            '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
            '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
            f'<p:video><p:cMediaNode vol="80000"><p:cTn id="11" fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>'
            f'<p:tgtEl><p:spTgt spid="{video_id}"/></p:tgtEl></p:cMediaNode></p:video>'
            '</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')


def record(html_path, folder, fps=24, light=False, extra=()):
    """record.js 로 장마다 MP4 를 만들고 장별 기록을 돌려준다"""
    print('장마다 연출을 녹화하는 중 — 몇 분 걸릴 수 있습니다', flush=True)
    r = subprocess.run(['node', os.path.join(HERE, 'record.js'), os.fspath(html_path), os.fspath(folder), '--fps', str(fps), *extra] + (['--light'] if light else []),
                       stderr=subprocess.PIPE, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or '연출을 녹화하지 못했습니다')
    info = json.loads((folder / 'record.json').read_text(encoding='utf-8'))
    if [x['slide'] for x in info['rows']] != list(range(1, info['slides'] + 1)):
        raise RuntimeError('녹화가 불완전합니다')
    return info['rows']


def live_timing(video_id, last_id, ms, moves, loop=0):
    """장이 열리면 배경 영상을 틀고, 그 위로 moves 의 개체를 HTML 에서 잰 때에 맞춰 나타나게 한다.
    moves: [(개체 번호, 시작 ms, 길이 ms, dx, dy(화면 크기에 대한 비율), 'fade' | 'wipe')]"""
    ids = iter(range(5, 100000))
    n = lambda: next(ids)   # noqa: E731
    tgt = lambda sid: f'<p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl>'   # noqa: E731

    def show(sid):
        return (f'<p:set><p:cBhvr><p:cTn id="{n()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>{tgt(sid)}'
                '<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>')

    def slide(sid, axis, off, dur):
        return (f'<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{n()}" dur="{dur}" decel="100000" fill="hold"/>{tgt(sid)}'
                f'<p:attrNameLst><p:attrName>ppt_{axis}</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst><p:tav tm="0"><p:val><p:strVal val="#ppt_{axis}{off:+.4f}"/></p:val></p:tav>'
                f'<p:tav tm="100000"><p:val><p:strVal val="#ppt_{axis}"/></p:val></p:tav></p:tavLst></p:anim>')

    def effect(preset, delay, body, node='withEffect'):
        return (f'<p:par><p:cTn id="{n()}" {preset} fill="hold" nodeType="{node}"><p:stCondLst><p:cond delay="{delay}"/></p:stCondLst>'
                f'<p:childTnLst>{body}</p:childTnLst></p:cTn></p:par>')
    out = [effect('presetID="1" presetClass="mediacall" presetSubtype="0"', 0,
                  f'<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="{n()}" dur="{ms}" fill="hold"/>{tgt(video_id)}</p:cBhvr></p:cmd>', 'afterEffect')]
    for sid, start, dur, dx, dy, how in moves:
        body = show(sid) + (f'<p:animEffect transition="in" filter="{"wipe(left)" if how == "wipe" else "fade"}"><p:cBhvr><p:cTn id="{n()}" dur="{dur}"/>{tgt(sid)}</p:cBhvr></p:animEffect>')
        body += ''.join(slide(sid, ax, v, dur) for ax, v in (('x', dx), ('y', dy)) if abs(v) > .002)
        out.append(effect('presetID="%s" presetClass="entr" presetSubtype="%s"' % (('22', '8') if how == 'wipe' else ('10', '0')), start, body))
    if loop:                                                     # 되풀이 영상: 본 영상이 끝나기 직전에 겹쳐 켠다
        out.append(effect('presetID="1" presetClass="mediacall" presetSubtype="0"', max(0, ms - 60),
                          f'<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="{n()}" dur="{loop}" fill="hold"/>{tgt(last_id)}</p:cBhvr></p:cmd>'))
    out.append(effect('presetID="1" presetClass="entr" presetSubtype="0"', ms, show(last_id)))
    media = lambda sid, rep: (f'<p:video><p:cMediaNode vol="80000"><p:cTn id="{n()}"{rep} fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>'   # noqa: E731
                              f'{tgt(sid)}</p:cMediaNode></p:video>')
    return ('<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par>'
            '<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
            '<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
            '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
            f'<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{"".join(out)}</p:childTnLst></p:cTn></p:par>'
            '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
            '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
            '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
            + media(video_id, '') + (media(last_id, ' repeatCount="indefinite"') if loop else '')
            + '</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')


def to_pptx_video(html_path, folder, out, fps=24, light=False):
    """장마다 연출 영상(아래) + 완성 화면 그림(위). 슬라이드쇼에서는 그림이 숨었다가 영상이 끝나면 나타난다."""
    from lxml import etree
    prs, (meta, _) = open_pptx(), slide_meta(html_path)
    rows = record(html_path, folder, fps, light)
    blank, w, h = prs.slide_layouts[6], prs.slide_width, prs.slide_height
    for i, row in enumerate(rows):
        base = os.fspath(folder / f'{i + 1:02d}')
        sl, (t, n) = prs.slides.add_slide(blank), meta[i] if i < len(meta) else ('', '')
        name = (t or f'{i + 1}장')[:60]
        mov = sl.shapes.add_movie(base + '.mp4', 0, 0, w, h, poster_frame_image=base + '-first.jpg', mime_type='video/mp4')
        mov.name = f'{name} — 움직임'
        pic = sl.shapes.add_picture(base + '-last.jpg', 0, 0, w, h)
        pic.name = name
        for old in sl._element.findall('{http://schemas.openxmlformats.org/presentationml/2006/main}timing'):
            sl._element.remove(old)
        sl._element.append(etree.fromstring(video_timing(mov.shape_id, pic.shape_id, round(row['seconds'] * 1000))))
        if n:
            sl.notes_slide.notes_text_frame.text = n
    prs.save(os.fspath(out))


def trim(png):
    """투명 PNG 의 빈 둘레를 잘라 (파일, (x, y, w, h)). 아무것도 없으면 None"""
    import io

    from PIL import Image
    with Image.open(png) as im:
        im = im.convert('RGBA')
        box = im.getchannel('A').point(lambda v: 255 if v > 3 else 0).getbbox()
        if not box:
            return None
        buf = io.BytesIO()
        im.crop(box).save(buf, 'PNG')
    buf.seek(0)
    return buf, (box[0], box[1], box[2] - box[0], box[3] - box[1])


SERIF = ('SerifEmb', 'Noto Serif', 'Nanum Myeongjo', 'Gowun Batang', 'serif')


def native_table(sl, box, words, style_run):
    """표 한 개를 파워포인트 표로: 줄과 칸을 더하거나 뺄 수 있다. 바탕·줄·정렬은 화면과 같게."""
    from lxml import etree
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Emu
    px, rows, cols = 6350, box['rows'], box['cols']
    fr = sl.shapes.add_table(len(rows), len(cols), *(Emu(round(v * px)) for v in (box['x'], box['y'], sum(cols), sum(rows))))
    fr.name, t = '표', fr.table
    t.horz_banding = False
    for part, sizes in ((t.columns, cols), (t.rows, rows)):
        for k, v in enumerate(sizes):
            setattr(part[k], 'width' if part is t.columns else 'height', Emu(round(v * px)))

    def paint(up, c, a):
        clr = etree.SubElement(etree.SubElement(up, qn('a:solidFill')), qn('a:srgbClr'))
        clr.set('val', '%02X%02X%02X' % tuple(max(0, min(255, v)) for v in c))
        if a < .995:
            etree.SubElement(clr, qn('a:alpha')).set('val', str(round(a * 100000)))
    for r, row in enumerate(box['cells']):
        for c, look in enumerate(row):
            cell = t.cell(r, c)
            cell.margin_left, cell.margin_right = Emu(round(look['l'] * px)), Emu(round(look['r'] * (.25 if look['align'] == 'left' else .8) * px))      # 글이 조금 넓어져도 줄이 바뀌지 않게
            cell.margin_top = cell.margin_bottom = Emu(6 * px)       # 글꼴 높이가 달라도 줄이 늘어나지 않게 작게
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            para = cell.text_frame.paragraphs[0]
            para.alignment = {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}[look['align']]
            runs = [run for b in words if b['cell'][1:] == [r, c] for j, ln in enumerate(b['lines']) for run in (ln['runs'] if not j else [dict(ln['runs'][0], t=' ' + ln['runs'][0]['t']), *ln['runs'][1:]])]
            if look['ok'] and not runs:
                runs = [{'t': '✓', 'size': 34, 'bold': True, 'color': look['ok'], 'a': 1, 'gap': 0, 'font': ''}]
            for run in runs:
                style_run(para.add_run(), run)
            pr = cell._tc.get_or_add_tcPr()
            for side in 'LRTB':
                ln = etree.SubElement(pr, qn('a:ln' + side))
                if box['line'] and (side == 'T' and r or side == 'B' and r < len(rows) - 1):
                    ln.set('w', '9525')
                    paint(ln, box['line'], 1)
                else:
                    ln.set('w', '0')
                    etree.SubElement(ln, qn('a:noFill'))
            if look['fill']['a'] > .01:
                paint(pr, look['fill']['rgb'], look['fill']['a'])
            else:
                etree.SubElement(pr, qn('a:noFill'))


def native_chart(sl, box):
    """차트 한 개를 파워포인트 차트로(마우스 오른쪽 단추 → 데이터 편집). 색·강조·값 표시는 화면과 같게."""
    from lxml import etree
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION
    from pptx.oxml.ns import qn
    from pptx.util import Emu, Pt
    sp, kind = box['chart'], box['chart']['type']
    pie, line, hbar = kind in ('donut', 'pie'), kind == 'line', kind == 'hbar'
    rgb = lambda c: RGBColor(*(int(max(0, min(255, v))) for v in c))   # noqa: E731
    faint = lambda c, a: [v * a + b * (1 - a) for v, b in zip(c, box['bg'])]   # noqa: E731
    stack = bool(sp.get('stack')) and kind in ('bar', 'hbar') and len(sp['series']) > 1
    vals, hi, unit = [v for s in sp['series'] for v in s['data'] if v is not None], sp.get('highlight'), str(sp.get('unit') or '')
    dec = max((len(f'{v:.6f}'.rstrip('0').split('.')[1]) for v in vals), default=0)
    fmt = ('#,##0' if not dec else 'General' if max(map(abs, vals)) < 1000 else '#,##0.' + '0' * min(dec, 3)) + ('"' + unit.replace('"', '') + '"' if unit and not box['unitApart'] else '')
    if box['unitApart'] and len(sp['series']) == 1:      # 위에 놓을 '단위' 줄의 자리
        box = dict(box, y=box['y'] + 36, h=box['h'] - 36, top=box['y'])
    data = CategoryChartData(number_format=fmt)
    sums = [sum(s['data'][k] or 0 for s in sp['series']) for k in range(len(sp['labels']))] if stack else []
    whole = unit == '%' and all(abs(v - 100) < 1.5 for v in sums)
    tot = 'Total' if box['say'].startswith('Chart') else '합계'
    data.categories = [str(x) + (f'\n{tot} {round(sums[k], 3):,}' if stack and not whole else '') for k, x in enumerate(sp['labels'])]
    for j, s in enumerate(sp['series']):
        data.add_series(str(s.get('name') or f'값{j + 1 if j else ""}'), s['data'])
    t = {'bar': XL_CHART_TYPE.COLUMN_CLUSTERED, 'hbar': XL_CHART_TYPE.BAR_CLUSTERED, 'line': XL_CHART_TYPE.LINE_MARKERS, 'donut': XL_CHART_TYPE.DOUGHNUT, 'pie': XL_CHART_TYPE.PIE}[kind]
    t = {'bar': XL_CHART_TYPE.COLUMN_STACKED, 'hbar': XL_CHART_TYPE.BAR_STACKED}[kind] if stack else t
    px, many = 6350, len(sp['series']) > 1
    fr = sl.shapes.add_chart(t, *(Emu(round(box[k] * px)) for k in 'xywh'), data)
    fr.name = '차트 · ' + ', '.join(str(x) for x in sp['labels'])[:24]
    fr._element.nvGraphicFramePr.cNvPr.set('descr', box['say'])
    ch = fr.chart

    def look(font, color, size, bold=True):
        font.size, font.bold = Pt(round(size / 2, 1)), bold
        font.color.rgb = rgb(color)
        pr = font._element
        for tag in ('a:latin', 'a:ea'):
            for old in pr.findall(qn(tag)):
                pr.remove(old)
            etree.SubElement(pr, qn(tag)).set('typeface', '맑은 고딕')

    def label(point, color, size, cat=False, ser=False, pos=None, down=0):
        """점 하나의 값 이름표를 따로 꾸민다"""
        d = point.data_label
        look(d.font, color, size)
        e = d._get_or_add_dLbl()
        for tag, v in (('showLegendKey', 0), ('showVal', 1), ('showCatName', cat), ('showSerName', ser), ('showPercent', 0), ('showBubbleSize', 0)):
            x = e.find(qn('c:' + tag))
            if x is not None:
                x.set('val', str(int(v)))
        old = e.find(qn('c:numFmt'))
        if old is None:                           # 순서: idx · layout · tx · numFmt · spPr · txPr …
            old = etree.Element(qn('c:numFmt'))
            at = next(x for x in e if x.tag in (qn('c:spPr'), qn('c:txPr'), qn('c:dLblPos'), qn('c:showLegendKey')))
            at.addprevious(old)
        old.set('formatCode', fmt)
        old.set('sourceLinked', '0')
        if cat or ser:
            sep = e.find(qn('c:separator'))
            if sep is None:
                sep = etree.SubElement(e, qn('c:separator'))
            sep.text = '\n' if cat else '  '
        if ser:                                   # 이름과 값이 두 줄로 꺾이지 않게
            for x in e.iter(qn('a:bodyPr')):
                x.set('wrap', 'none')
        if pos is not None:
            d.position = pos
        if down > .002:                           # 제자리에서 아래로 (순서: idx 다음이 layout)
            for x in e.findall(qn('c:layout')):
                e.remove(x)
            e.find(qn('c:idx')).addnext(etree.fromstring(f'<c:layout xmlns:c="{qn("c:x")[1:-2]}"><c:manualLayout><c:x val="0"/><c:y val="{down:.4f}"/></c:manualLayout></c:layout>'))
    look(ch.font, box['ink'], box['font'])
    ch.has_title = False
    ch.has_legend = many and not pie and not (line and sp.get('focus') is not None)
    if ch.has_legend:
        ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.TOP, False
        look(ch.legend.font, box['ink'], 25)
        ch.legend._element.insert(1, etree.fromstring(f'<c:layout xmlns:c="{qn("c:x")[1:-2]}"><c:manualLayout><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/></c:manualLayout></c:layout>'))
    plot = ch.plots[0]
    if pie:
        plot.vary_by_categories, plot.has_data_labels = True, True
        dl = plot.data_labels
        dl.show_category_name, dl.show_value, dl.show_percentage, dl.number_format, dl.number_format_is_linked = True, True, False, fmt, False
        look(dl.font, box['ink'], box['font'])
        dark = lambda c: (.299 * c[0] + .587 * c[1] + .114 * c[2]) < 150   # noqa: E731
        for k in range(len(sp['labels'])):
            c = box['colors'][k] if hi is None else box['colors'][0] if k == hi else faint(box['dim'], .3 + .12 * (k % 3))
            pt = plot.series[0].points[k]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = rgb(c)
            pt.format.line.color.rgb, pt.format.line.width = rgb(box['bg']), Pt(2)
            if kind == 'donut':                   # 도넛의 이름표는 조각 위에 놓인다
                label(pt, [255] * 3 if dark(c) else [20] * 3, min(box['font'], 24), cat=True)
        if kind == 'pie':
            dl.position = XL_LABEL_POSITION.OUTSIDE_END
        else:
            hole = plot._element.find(qn('c:holeSize'))
            if hole is not None:
                hole.set('val', '58')
        return
    shown = any(any(r) for r in box['values'])
    every = stack or all(all(r) for r in box['values'])
    ca, va = ch.category_axis, ch.value_axis
    look(ca.tick_labels.font, box['ink'], box['font'])
    ca.format.line.color.rgb, ca.has_major_gridlines = rgb(box['line']), False
    ca.major_tick_mark = va.major_tick_mark = -4142               # 눈금 없음
    va.has_major_gridlines, va.visible = not every, not every
    va.format.line.fill.background()
    if min(vals) >= 0:
        va.minimum_scale = 0
    else:                                                         # 음수 막대가 항목 이름을 덮지 않게 이름은 맨 아래(왼쪽)에
        ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    if not every:
        va.major_gridlines.format.line.color.rgb = rgb(faint(box['line'], .7))
        look(va.tick_labels.font, box['mute'], 22, False)
        va.tick_labels.number_format, va.tick_labels.number_format_is_linked = '#,##0' + ('.0' if max(vals) < 5 else ''), False
    if hbar:
        ca.reverse_order = True
    if not line:
        n = len(sp['labels'])
        plot.gap_width, plot.overlap = {1: 300, 2: 220, 3: 190}.get(n, 90 if hbar else 110), 100 if stack else -8 if many else 0
    if stack:
        plot.gap_width = {1: 220, 2: 150, 3: 120}.get(len(sp['labels']), 60)
        if whole:
            va.maximum_scale = 100
    # 선이 여럿이면 이름과 끝값을 선 오른쪽에 놓는다: 그 자리를 비우고, 겹치는 것은 화면처럼 글자 높이만큼 내린다
    fo, drop = sp.get('focus') if many else None, {}
    if line and many:
        size = box['font'] + (6 if fo is not None else 0)
        em = lambda t: sum(.95 if x > '\u1100' else .32 if x in ' .,' else .62 for x in t)   # noqa: E731
        last = [next((v for v in reversed(q['data']) if v is not None), 0) for q in sp['series']]
        need = max(em(f"{q.get('name') or ''}  {v:,g}" + ('' if box['unitApart'] else unit)) for q, v in zip(sp['series'], last)) * size + 34
        x0, y0, h0 = 90 / box['w'], (30 if fo is not None else 74) / box['h'], 1 - (100 if fo is not None else 144) / box['h']
        n = len(sp['labels'])
        w0 = max(.5, min(1 - x0 - .01, (1 - x0 - need / box['w']) / (1 - .5 / n)))      # 마지막 점 오른쪽의 반 칸도 이름 자리
        ns = qn('c:x')[1:-2]
        area = ch._chartSpace.chart.plotArea
        for old in area.findall(qn('c:layout')):
            area.remove(old)
        area.insert(0, etree.fromstring(f'<c:layout xmlns:c="{ns}"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>'
                                        f'<c:x val="{x0:.4f}"/><c:y val="{y0:.4f}"/><c:w val="{w0:.4f}"/><c:h val="{h0:.4f}"/></c:manualLayout></c:layout>'))
        lo, prev = min(0, min(vals)), -1e9
        for v, k in sorted(((v, k) for k, v in enumerate(last)), reverse=True):
            y = (max(vals) - v) / (max(vals) - lo or 1) * h0 * box['h'] * .85
            at = max(y, prev + box['font'] * 1.35)
            drop[k], prev = (at - y) / box['h'], at
    for j, se in enumerate(plot.series):
        c = box['colors'][j % len(box['colors'])]
        if line:
            se.smooth = False
            se.format.line.color.rgb, se.format.line.width = rgb(c), Pt(2.5 if fo is None else 3.5 if j == fo else 1.5)
            se.marker.style, se.marker.size = XL_MARKER_STYLE.CIRCLE, 7 if fo in (None, j) else 3
            se.marker.format.fill.solid()
            se.marker.format.fill.fore_color.rgb = rgb(c)
            se.marker.format.line.color.rgb = rgb(c)
        else:
            se.format.fill.solid()
            se.format.fill.fore_color.rgb = rgb(c)
            se.invert_if_negative = False
        if stack:
            se.format.line.color.rgb, se.format.line.width = rgb(box['bg']), Pt(1)
            for k in range(len(sp['labels'])):
                if box['values'][j][k]:
                    label(se.points[k], [255] * 3 if sum(w * (v / 255) ** 2.2 for w, v in zip((.2126, .7152, .0722), c)) < .26 else [20] * 3, box['font'], pos=XL_LABEL_POSITION.CENTER)
            continue
        for k in range(len(sp['labels'])):
            on = hi is None or many or k == hi
            if not line and not on:
                pt = se.points[k]
                pt.format.fill.solid()
                pt.format.fill.fore_color.rgb = rgb(faint(box['dim'], .45))
            if shown and not every and box['values'][j][k]:      # 값이 많으면 화면처럼 몇 곳만
                label(se.points[k], box['ink'] if fo in (None, j) else box['mute'], box['font'] + (6 if line and fo == j else 0), ser=line and many, pos=(XL_LABEL_POSITION.RIGHT if many else XL_LABEL_POSITION.ABOVE) if line else XL_LABEL_POSITION.OUTSIDE_END, down=drop.get(j, 0))
            elif every and not on:
                label(se.points[k], box['mute'], box['font'], pos=XL_LABEL_POSITION.ABOVE if line else XL_LABEL_POSITION.OUTSIDE_END)
        if every:
            dl = se.data_labels
            dl.show_value, dl.number_format, dl.number_format_is_linked = True, fmt, False
            dl.position = XL_LABEL_POSITION.ABOVE if line else XL_LABEL_POSITION.OUTSIDE_END
            look(dl.font, box['ink'], box['font'])
    if unit and box['unitApart']:
        tb = sl.shapes.add_textbox(Emu(round((box['x'] + box['w'] - 320) * px)), Emu(round((box.get('top', box['y'] + 4)) * px)), Emu(320 * px), Emu(34 * px))
        tb.name, tf = '단위', tb.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment, r = 3, p.add_run()
        r.text = ('Unit: ' if box['say'].startswith('Chart') else '단위: ') + unit
        look(r.font, box['mute'], 22)


def to_pptx_edit(html_path, bare, texts, out, live=None):
    """글을 고칠 수 있는 파워포인트: 글을 지운 장 그림을 슬라이드 배경으로 깔고, 글은 같은 자리의 글상자로 옮긴다.
    제목은 제목 개체라 개요 보기에도 나온다. 차트는 파워포인트 차트로 다시 그려 값을 고칠 수 있고, 그림·카드 모양은 배경 그림 안에 있다.
    live = (영상 폴더, 요소 그림 폴더, 장별 기록): 배경은 영상으로 틀고, 카드와 글은 따로 떼어 HTML 과 같은 때에 나타나게 한다."""
    from lxml import etree
    prs, (meta, _) = open_pptx(), slide_meta(html_path)
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Emu, Pt
    px = 6350                                                     # 1920px = 12192000 EMU

    def style_run(r, run):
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
        if run.get('under'):                                      # 강조 밑줄: 글을 고치면 따라 늘고 준다
            pr.set('u', 'heavy')
            etree.SubElement(etree.SubElement(etree.SubElement(pr, qn('a:uFill')), qn('a:solidFill')), qn('a:srgbClr')).set('val', '%02X%02X%02X' % tuple(run['under']))
        face = '바탕' if run['font'].startswith(SERIF) else '맑은 고딕'
        for tag in ('a:latin', 'a:ea', 'a:cs'):
            etree.SubElement(pr, qn(tag)).set('typeface', face)
    A, P, R = (qn(x + ':x')[1:-2] for x in 'apr')
    for i, png in enumerate(bare):
        sl = prs.slides.add_slide(prs.slide_layouts[5])           # 제목만
        made = {}                                                 # 등장 요소 번호 → 개체 번호들
        if live:
            base, row = os.fspath(live[0] / f'{i + 1:02d}'), live[2][i]
            mov = sl.shapes.add_movie(base + '.mp4', 0, 0, prs.slide_width, prs.slide_height, poster_frame_image=base + '-first.jpg', mime_type='video/mp4')
            if row.get('loop'):
                last = sl.shapes.add_movie(base + '-loop.mp4', 0, 0, prs.slide_width, prs.slide_height, poster_frame_image=base + '-last.jpg', mime_type='video/mp4')
            else:
                last = sl.shapes.add_picture(base + '-last.jpg', 0, 0, prs.slide_width, prs.slide_height)
            mov.name, last.name = '배경 영상 (열릴 때)', '배경 영상 (되풀이)' if row.get('loop') else '배경 (영상이 끝난 화면)'
            for key in ['rest', 'sig', *range(len(row['parts']))]:
                cut = trim(live[1] / f'{i + 1:02d}-{key}.png')
                if cut:
                    pic = sl.shapes.add_picture(cut[0], *(Emu(v * px) for v in cut[1]))
                    pic.name = {'rest': '모양', 'sig': '이어지는 한 줄'}.get(key, f'모양 {key if isinstance(key, str) else key + 1}')
                    made.setdefault(key, []).append(pic.shape_id)
        rid = sl.part.get_or_add_image_part(base + '-last.jpg' if live else os.fspath(png))[1]
        sl._element.cSld.insert(0, etree.fromstring(
            f'<p:bg xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}"><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="{rid}"/><a:srcRect/>'
            '<a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>'))
        title = sl.shapes.title
        if live:                                                  # 제목을 영상·그림보다 앞으로
            title._element.getparent().append(title._element)
        for box in texts[i] if i < len(texts) else []:
            if 'chart' in box:
                had = {x.shape_id for x in sl.shapes}
                native_chart(sl, box)
                made.setdefault(box.get('part', 'rest'), []).extend(x.shape_id for x in sl.shapes if x.shape_id not in had)
                continue
            if 'table' in box:
                native_table(sl, box, [b for b in texts[i] if (b.get('cell') or [None])[0] == box['table']], style_run)
                made.setdefault(box.get('part', 'rest'), []).append(sl.shapes[-1].shape_id)
                continue
            if box.get('cell'):
                continue
            one = len(box['lines']) == 1
            lh, n = max(box['lh'], box['h'] if one else 0), len(box['lines'])
            mid = box['lines'][0]['y'] + box['lines'][0]['h'] / 2      # 첫 줄 가운데
            y, h = mid - lh / 2, lh * n
            slack = box['w'] * .3 + 16                           # 글꼴이 바뀌어 조금 넓어져도 줄이 바뀌지 않게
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
                    # 화면 폭을 채운 제목(wide)은 바뀐 글꼴이 넓어 끝이 잘리므로 조금 줄인다
                    style_run(para.add_run(), dict(run, size=run['size'] * .86) if run['size'] >= 150 and box['w'] > 1500 else run)
            made.setdefault(box.get('part', 'rest'), []).append(sh.shape_id)
            sh.name = ('제목' if box['title'] else '글') + ' · ' + ''.join(r['t'] for r in box['lines'][0]['runs'])[:20]
        if live:
            moves, first = [], min([x['start'] for x in row['parts']] or [0])
            for key, ids in made.items():
                g = row['parts'][key] if isinstance(key, int) else {'start': first, 'end': first + .6, 'dx': 0, 'dy': 0, 'kind': 'draw' if key == 'sig' else ''}
                how = 'wipe' if g['kind'] == 'draw' else 'fade'
                moves += [(k, round(g['start'] * 1000), max(200, round((g['end'] - g['start']) * 1000)), *((0, 0) if how == 'wipe' else (g['dx'] / 1920, g['dy'] / 1080)), how) for k in ids]
            for old in sl._element.findall(qn('p:timing')):
                sl._element.remove(old)
            sl._element.append(etree.fromstring(f'<p:transition xmlns:p="{P}" spd="fast"><p:fade/></p:transition>'))
            sl._element.append(etree.fromstring(live_timing(mov.shape_id, last.shape_id, round(row['seconds'] * 1000), sorted(moves, key=lambda m: m[1]), round(row.get('loop', 0) * 1000))))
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
