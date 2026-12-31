#!/usr/bin/env python3
"""HTML 로 만든 화면을 파워포인트 슬라이드 안에 넣는다.

    python3 scripts/screens.py 화면.yaml -o 보고.pptx                    # 원고대로 (examples/screens.yaml)
    python3 scripts/screens.py 화면.yaml -o 보고.pptx --base 기관양식.pptx  # 가지고 있는 PPT 의 양식·장을 그대로 두고 뒤에 더함
    python3 scripts/screens.py a.html b.html -o 보고.pptx                # 원고 없이: 화면마다 한 장, 제목은 <title>

제목·설명·이름표는 파워포인트의 글(고칠 수 있음), 화면은 HTML 을 브라우저로 그려 선명하게 찍은 그림입니다.
슬라이드쇼에서 화면을 누르면 진짜 HTML 이 브라우저로 열립니다. 그 파일은 pptx 옆 '…screens' 폴더에 모아 두니 함께 옮기세요.
원고의 칸은 references/SCREENS.md 에 있습니다.
"""
import argparse
import copy
import difflib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

EMU, PT = 914400, 12700
VIEWS = {'pc': (1280, 720), 'tablet': (820, 1100), 'phone': (390, 844)}
FRAMES = ('none', 'line', 'browser', 'phone')
PLACES = ('right', 'left', 'full')
ACTS = ('click', 'fill', 'press', 'hover', 'scroll')
SHOT = {'html', 'slide', 'view', 'frame', 'do', 'pick', 'wait', 'clear', 'caption', 'alt', 'link'}
SLIDE = SHOT | {'title', 'lead', 'points', 'notes', 'place', 'screens', 'layout'}
TOP = {'title', 'base', 'after', 'keep', 'accent', 'link', 'layout', 'slides'}


class ScreenError(ValueError):
    pass


# ---------- 원고 ----------
def check_keys(d, known, where):
    if not isinstance(d, dict):
        raise ScreenError(f'{where}: "칸: 값" 꼴로 적어 주세요')
    for k in d:
        if k not in known:
            near = difflib.get_close_matches(str(k), known, 1)
            raise ScreenError(f'{where}: "{k}" 칸은 없습니다' + (f' ("{near[0]}" 를 쓰려던 것인가요?)' if near else f' (쓸 수 있는 칸: {", ".join(sorted(known))})'))


def one_of(v, names, where, key):
    if v not in names:
        raise ScreenError(f'{where}: {key} 는 {" · ".join(names)} 중 하나입니다 (지금: {v})')
    return v


def read_shot(d, root, where):
    s = {k: d[k] for k in SHOT if k in d}
    src = str(s.get('html') or '').strip()
    if not src:
        raise ScreenError(f'{where}: html 에 화면 파일을 적어 주세요')
    s['web'] = bool(re.match(r'https?://', src))
    s['query'] = ''
    if not s['web']:
        path, s['query'] = root / src, ''
        if not path.is_file() and re.search(r'[?#]', src):
            cut = re.search(r'[?#]', src).start()
            path, s['query'] = root / src[:cut], src[cut:]
        if not path.is_file():
            raise ScreenError(f'{where}: 화면 파일이 없습니다: {src}')
        src = str(path.resolve())
    s['src'] = src
    if 'slide' in s:                                 # html-deck 발표자료의 한 장
        n = s['slide']
        if s['web'] or not isinstance(n, int) or isinstance(n, bool) or n < 1:
            raise ScreenError(f'{where}: slide 는 html-deck 파일의 장 번호(1부터)입니다')
        total = len(re.findall(r'<section class="slide[ "]', Path(src).read_text(encoding='utf-8', errors='replace')))
        if n > total:
            raise ScreenError(f'{where}: {Path(src).name} 에는 {n}장이 없습니다' + (f' (모두 {total}장)' if total else ' (html-deck 으로 만든 파일이 아닙니다)'))
        s['query'] = f'?s={int(n)}'
        s.setdefault('view', [1920, 1080])
    v = s.get('view')
    if isinstance(v, str):
        s['size'] = VIEWS[one_of(v, tuple(VIEWS), where, 'view')]
    elif v is not None:
        if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, int) and 100 <= x <= 4000 for x in v)):
            raise ScreenError(f'{where}: view 는 pc · tablet · phone 또는 [너비, 높이](100~4000)입니다')
        s['size'] = (int(v[0]), int(v[1]))
    else:
        s['size'] = VIEWS['phone'] if s.get('frame') == 'phone' else None
    s['frame'] = one_of(s.get('frame', 'phone' if v == 'phone' else 'line'), FRAMES, where, 'frame')
    acts = s.get('do') or []
    acts = acts if isinstance(acts, list) else [acts]
    for a in acts:
        if not (isinstance(a, dict) and len(a) == 1 and next(iter(a)) in ACTS):
            raise ScreenError(f'{where}: do 는 "- click: \'#단추\'" 꼴의 목록입니다 ({" · ".join(ACTS)})')
        k, x = next(iter(a.items()))
        if not (isinstance(x, list) and len(x) == 2 if k == 'fill' else isinstance(x, str)):
            raise ScreenError(f'{where}: do 의 {k} 값이 올바르지 않습니다' + (' ([칸, 넣을 글])' if k == 'fill' else ' (따옴표로 감싼 글)'))
    s['do'] = [{k: [str(y) for y in x] if isinstance(x, list) else x for k, x in a.items()} for a in acts]
    w = s.get('wait', 0)
    if not isinstance(w, (int, float)) or isinstance(w, bool) or not 0 <= w <= 30:
        raise ScreenError(f'{where}: wait 는 0~30 초입니다')
    s['wait'] = float(w)
    return s


def read_deck(D, root):
    check_keys(D, TOP, '원고 맨 위')
    if not isinstance(D.get('slides'), list) or not D['slides']:
        raise ScreenError('원고에 slides 목록이 없습니다')
    out = []
    for i, d in enumerate(D['slides'], 1):
        where = f'{i}장'
        check_keys(d, SLIDE, where)
        s = {k: d[k] for k in ('title', 'lead', 'notes', 'layout') if d.get(k) is not None}
        s['place'] = one_of(d.get('place', 'right'), PLACES, where, 'place')
        pts = d.get('points') or []
        if not isinstance(pts, list):
            raise ScreenError(f'{where}: points 는 목록입니다')
        s['points'] = []
        for p in pts:
            if isinstance(p, dict):
                check_keys(p, {'title', 'text'}, f'{where} points')
                s['points'].append((str(p.get('title') or ''), str(p.get('text') or '')))
            else:
                s['points'].append(('', str(p)))
        many = d.get('screens')
        if many is not None:
            if d.get('html') or not isinstance(many, list) or not 1 <= len(many) <= 4:
                raise ScreenError(f'{where}: screens 는 화면 1~4개의 목록이고, html 과 함께 쓰지 않습니다')
            common = {k: d[k] for k in SHOT if k in d}
            for k, m in enumerate(many, 1):
                check_keys(m, SHOT, f'{where} 화면 {k}')
            s['shots'] = [read_shot({**common, **m}, root, f'{where} 화면 {k}') for k, m in enumerate(many, 1)]
        else:
            s['shots'] = [read_shot(d, root, where)] if d.get('html') else []
        if s['place'] == 'full' and (len(s['shots']) != 1 or s['points'] or s.get('lead')):
            raise ScreenError(f'{where}: place: full 은 화면 하나만 가득 채웁니다 (points·lead·screens 와 함께 쓰지 않습니다)')
        if not (s['shots'] or s.get('title')):
            raise ScreenError(f'{where}: 제목이나 화면이 있어야 합니다')
        out.append(s)
    return out


# ---------- 자리 잡기 (단위 EMU) ----------
def text_width(t):
    """글자 폭을 글자 크기의 배수로 어림한다"""
    return sum(1 if c > '\u1100' else .3 if c in ' .,:;|il' else .58 for c in t)


def lines_of(t, pt, width):
    return sum(max(1, math.ceil(text_width(x) * pt * PT / width)) for x in str(t).split('\n'))


def points_size(points, width, height):
    """설명 글이 칸에 들어가는 가장 큰 크기. 12pt 로도 넘치면 None"""
    for pt in (20, 18, 16, 14, 13, 12):
        need = sum((lines_of(a, pt, width) * pt if a else 0) + (lines_of(b, pt - 2 if a else pt, width) * (pt - 2 if a else pt) if b else 0) for a, b in points) * 1.3
        need += (len(points) - 1) * pt * .9
        if need * PT <= height:
            return pt
    return None


BEZEL, BAR, GAP, CAP = round(.09 * EMU), round(.3 * EMU), round(.3 * EMU), round(.36 * EMU)


def inner(shot, box):
    """틀을 뺀 화면 자리"""
    x, y, w, h = box
    if shot['frame'] == 'phone':
        return x + BEZEL, y + BEZEL, w - 2 * BEZEL, h - 2 * BEZEL
    if shot['frame'] == 'browser':
        return x, y + BAR, w, h - BAR
    return box


def plan(s, area):
    """화면마다 [칸 x, y, w, h] 와 설명 글의 칸"""
    x, y, w, h = area
    n = len(s['shots'])
    if not n:
        return [], area
    cap = CAP if any(c.get('caption') for c in s['shots']) else 0
    sw, text = w, None
    if s['points']:
        sw = round(w * .64)
        if all(c['frame'] == 'phone' for c in s['shots']):      # 폰은 좁으니 글 칸을 넓힌다
            need = sum((h - cap - 2 * BEZEL) * c['size'][0] / c['size'][1] + 2 * BEZEL for c in s['shots']) + GAP * (n - 1)
            sw = min(round(w * .64), max(round(w * .36), round(need)))
        tw = w - sw - GAP
        text = (x if s['place'] == 'right' else x + sw + GAP, y, tw, h)
        x = x + tw + GAP if s['place'] == 'right' else x
    cw = (sw - GAP * (n - 1)) // n
    return [(x + k * (cw + GAP), y, cw, h - cap) for k in range(n)], text


def contain(box, ratio):
    x, y, w, h = box
    nw, nh = (w, round(w / ratio)) if w / h < ratio else (round(h * ratio), h)
    return x + (w - nw) // 2, y + (h - nh) // 2, nw, nh


# ---------- 파워포인트 ----------
def new_deck(accent):
    """빈 16:9 파워포인트. 색·글꼴을 테마에 넣어 두어, 받은 사람이 글을 더해도 같은 모양이다"""
    from pptx import Presentation
    from pptx.enum.text import MSO_ANCHOR
    from pptx.oxml.ns import qn
    prs = Presentation()
    old = prs.slide_width
    prs.slide_width, prs.slide_height = 12192000, 6858000
    for part in [prs.slide_master, *prs.slide_layouts]:
        for sp in part.placeholders:
            if sp._element.spPr.find(qn('a:xfrm')) is not None:
                sp.left, sp.width = round(sp.left * prs.slide_width / old), round(sp.width * prs.slide_width / old)
    for rel in prs.slide_master.part.rels.values():
        if rel.reltype.endswith('/theme'):
            t = rel.target_part.blob.decode('utf-8')
            t = re.sub(r'(<a:accent1>).*?(</a:accent1>)', rf'\1<a:srgbClr val="{accent}"/>\2', t, flags=re.S)
            t = re.sub(r'(<a:dk1>).*?(</a:dk1>)', r'\1<a:srgbClr val="1B2430"/>\2', t, flags=re.S)
            t = re.sub(r'(<a:(?:major|minor)Font>\s*)<a:latin [^>]*/>\s*<a:ea [^>]*/>', r'\1<a:latin typeface="맑은 고딕"/><a:ea typeface="맑은 고딕"/>', t)
            rel.target_part._blob = t.encode('utf-8')
    only, cover = prs.slide_layouts[5], prs.slide_layouts[0]

    def put(sp, box, pt, anchor, bold):
        from lxml import etree
        sp.left, sp.top, sp.width, sp.height = (round(v * EMU) for v in box)
        sp.text_frame.vertical_anchor, sp.text_frame.margin_left = anchor, 0
        ls = sp.text_frame._txBody.find(qn('a:lstStyle'))
        for e in list(ls):
            ls.remove(e)
        lv = etree.SubElement(ls, qn('a:lvl1pPr'), marL='0', indent='0', algn='l')
        etree.SubElement(lv, qn('a:buNone'))
        etree.SubElement(lv, qn('a:defRPr'), sz=str(pt * 100), b=str(int(bold)))
    put(only.placeholders[0], (.6, .38, 12.13, .9), 28, MSO_ANCHOR.MIDDLE, True)
    put(cover.placeholders[0], (.9, 2.0, 11.5, 1.7), 44, MSO_ANCHOR.BOTTOM, True)
    put(cover.placeholders[1], (.9, 3.9, 11.5, 1.2), 20, MSO_ANCHOR.TOP, False)
    return prs


def kinds(layout):
    from pptx.enum.shapes import PP_PLACEHOLDER as P
    ts = [p.placeholder_format.type for p in layout.placeholders]
    return P, ts, [t for t in ts if t not in (P.DATE, P.FOOTER, P.SLIDE_NUMBER)]


def pick_layout(prs, name, cover):
    ls = list(prs.slide_layouts)
    if name:
        for x in ls:
            if x.name.strip() == str(name).strip():
                return x
        raise ScreenError(f'양식에 "{name}" 레이아웃이 없습니다 (있는 것: {", ".join(x.name for x in ls)})')

    def score(x):
        P, _, body = kinds(x)
        title = any(t in (P.TITLE, P.CENTER_TITLE) for t in body)
        if cover:
            return (P.CENTER_TITLE not in body, not title, len(body))
        return (P.TITLE not in body, not title, len(body))
    return min(ls, key=score)


def body_area(prs, layout, sl):
    """제목 아래, 바닥글 위의 자리"""
    W, H = prs.slide_width, prs.slide_height
    left, top, bottom, t = round(W * .045), round(H * .2), round(H * .955), sl.shapes.title
    if t is not None and t.width and t.top + t.height < H * .45:
        top = t.top + t.height + round(H * .02)
        if t.left < W * .12:
            left = max(t.left, round(W * .02))
    P, _, _ = kinds(layout)
    for p in layout.placeholders:
        if p.placeholder_format.type in (P.DATE, P.FOOTER, P.SLIDE_NUMBER) and p.top and p.top > H * .8:
            bottom = min(bottom, p.top - round(H * .01))
    return left, top, W - 2 * left, bottom - top


def text_box(sl, box, name, anchor=None):
    from pptx.enum.text import MSO_ANCHOR
    tb = sl.shapes.add_textbox(*box)
    tb.name, tf = name, tb.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.word_wrap, tf.vertical_anchor = True, anchor or MSO_ANCHOR.TOP
    return tf


def soft(font):
    """글자색을 조금 흐리게: 양식의 글자색을 따르므로 어두운 양식에서도 읽힌다"""
    from lxml import etree
    from pptx.enum.dml import MSO_THEME_COLOR
    from pptx.oxml.ns import qn
    font.color.theme_color = MSO_THEME_COLOR.TEXT_1
    clr = font._element.find(qn('a:solidFill'))[0]
    etree.SubElement(clr, qn('a:alpha')).set('val', '72000')


def add_text(para, text, pt=None, bold=None, dim=False, accent=False):
    from pptx.enum.dml import MSO_THEME_COLOR
    from pptx.util import Pt
    for k, line in enumerate(str(text).split('\n')):
        if k:
            para.add_line_break()
        r = para.add_run()
        r.text = line
        if pt:
            r.font.size = Pt(pt)
        if bold is not None:
            r.font.bold = bold
        if accent:
            r.font.color.theme_color = MSO_THEME_COLOR.ACCENT_1
        elif dim:
            soft(r.font)


def add_shape(sl, kind, box, color, name, radius=None):
    from pptx.dml.color import RGBColor
    sh = sl.shapes.add_shape(kind, *(round(v) for v in box))
    sh.name = name
    sh.fill.solid()
    sh.fill.fore_color.rgb = RGBColor.from_string(color)
    sh.line.fill.background()
    st = sh._element.find('{http://schemas.openxmlformats.org/presentationml/2006/main}style')
    if st is not None:                               # 양식의 기본 그림자·윤곽을 따르지 않게
        sh._element.remove(st)
    if radius is not None:
        sh.adjustments[0] = radius
    return sh


def add_screen(sl, shot, box, link, name):
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE as M
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Pt
    b = shot['report']['box']
    ix, iy, iw, ih = contain(inner(shot, box), b['width'] / b['height'])
    if shot['frame'] == 'phone':
        out = (ix - BEZEL, iy - BEZEL, iw + 2 * BEZEL, ih + 2 * BEZEL)
        add_shape(sl, M.ROUNDED_RECTANGLE, out, '16191F', '폰 틀', .13)
    elif shot['frame'] == 'browser':
        add_shape(sl, M.ROUND_2_SAME_RECTANGLE, (ix, iy - BAR, iw, BAR), 'E4E8EE', '창 틀', .3)
        d = BAR * .3
        for k in range(3):
            add_shape(sl, M.OVAL, (ix + BAR * .5 + k * d * 1.7, iy - BAR + (BAR - d) / 2, d, d), 'B4BCC8', '창 단추')
    pic = sl.shapes.add_picture(os.fspath(shot['png']), ix, iy, iw, ih)
    pic.name = f'화면 · {name}'[:60]
    pic._element.nvPicPr.cNvPr.set('descr', str(shot.get('alt') or shot.get('caption') or name))
    if shot['frame'] == 'phone':
        pic.auto_shape_type = M.ROUNDED_RECTANGLE
        from lxml import etree
        from pptx.oxml.ns import qn
        geom = pic._element.spPr.find(qn('a:prstGeom'))
        av = geom.find(qn('a:avLst'))
        av = etree.SubElement(geom, qn('a:avLst')) if av is None else av
        etree.SubElement(av, qn('a:gd'), name='adj', fmla='val 10500')
    elif shot['frame'] in ('line', 'browser') and not shot.get('clear'):
        pic.line.color.rgb, pic.line.width = RGBColor(0xD5, 0xDA, 0xE2), Pt(.75)
    if link:
        pic.click_action.hyperlink.address = link
        h = pic._element.nvPicPr.cNvPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}hlinkClick')
        h.set('tooltip', '누르면 HTML 화면이 열립니다')
    if shot.get('caption'):
        x, _, w, _ = box
        tf = text_box(sl, (x, iy + ih + (BEZEL if shot['frame'] == 'phone' else 0) + round(.07 * EMU), w, CAP - round(.07 * EMU)), '화면 이름', MSO_ANCHOR.TOP)
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        add_text(tf.paragraphs[0], shot['caption'], 13, dim=True)
    return iw / PT / b['width']                      # 화면의 1px 이 슬라이드에서 몇 pt 인지


def add_number(sl, layout):
    """양식에 쪽 번호 칸이 있으면 새 장에도 붙인다 (python-pptx 는 옮겨 주지 않음)"""
    P, _, _ = kinds(layout)
    for p in layout.placeholders:
        if p.placeholder_format.type == P.SLIDE_NUMBER:
            e = copy.deepcopy(p._element)
            e.nvSpPr.cNvPr.set('id', str(max(s.shape_id for s in [*sl.shapes, p]) + 1))
            sl.shapes._spTree.append(e)
            return


# ---------- 찍기 · 함께 둘 파일 ----------
def shoot(shots, tmp):
    jobs = []
    for k, s in enumerate(shots):
        s['png'] = tmp / f'{k:03d}.png'
        url = s['src'] if s['web'] else Path(s['src']).as_uri() + s['query'] + ('&still' if 'slide' in s else '')
        jobs.append({'url': url, 'out': str(s['png']), 'w': s['size'][0], 'h': s['size'][1], 'scale': 1.5 if s['size'][0] >= 1600 else 3 if s['size'][0] < 500 else 2,
                     'wait': s['wait'], 'do': s['do'], 'pick': s.get('pick'), 'clear': bool(s.get('clear'))})
    (tmp / 'jobs.json').write_text(json.dumps(jobs), encoding='utf-8')
    r = subprocess.run(['node', os.path.join(HERE, 'shoot.js'), str(tmp / 'jobs.json'), str(tmp / 'report.json')], capture_output=True, text=True)
    if r.returncode or not (tmp / 'report.json').is_file():
        raise RuntimeError(r.stderr.strip() or '화면을 찍지 못했습니다')
    for s, rep in zip(shots, json.loads((tmp / 'report.json').read_text(encoding='utf-8'))):
        if rep.get('fatal'):
            raise RuntimeError(f'{Path(s["src"]).name}: {rep["fatal"]}')
        s['report'] = rep


def screens_folder(out):
    """링크 주소가 깨지지 않게 영문·숫자만 쓴다"""
    stem = Path(out).stem
    return (stem if re.fullmatch(r'[\w.-]+', stem, re.A) else f'deck-{zlib.crc32(stem.encode()):08x}') + '-screens'


def gather(shots, folder):
    """누르면 열릴 HTML 과 그 화면이 읽은 파일을 folder 에 모으고 화면마다 링크를 정한다"""
    homes, warns = {}, []
    for s in shots:
        if s['web']:
            s['href'] = s['src']
            continue
        src, rep = Path(s['src']), s['report']
        base = src.parent
        if src not in homes:
            homes[src] = f'{len(homes) + 1:02d}'
        home = folder / homes[src]
        for f in {str(src), *rep['files'], *(x for x in rep['links'] if x.lower().endswith(('.html', '.htm')))}:
            f = Path(f).resolve()
            if not f.is_file():
                continue
            if not f.is_relative_to(base):           # 화면 폴더 밖의 파일은 함부로 옮기지 않는다
                warns.append(f'{src.name}: 화면 폴더 밖의 파일은 함께 넣지 않았습니다 ({f.name}). 눌러서 열 화면에 필요하면 HTML 옆에 두세요')
                continue
            to = home / f.relative_to(base)
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, to)
        name = src.name
        if not re.fullmatch(r'[\w.-]+', name, re.A):  # 한글 이름은 링크가 깨질 수 있어 영문 이름으로 하나 더
            name = 'index.html'
            if not (home / name).exists():
                shutil.copyfile(src, home / name)
        if s['query']:                                # 파일 주소의 ?…·#… 는 윈도에서 안 열릴 수 있어, 그 주소로 넘겨 주는 작은 파일을 연다
            go = f'go-{zlib.crc32(s["query"].encode()):08x}.html'
            to = json.dumps(quote(name) + s['query']).replace('<', '\\u003c')
            (home / go).write_text(f'<!DOCTYPE html><meta charset="utf-8"><title>여는 중</title><script>location.replace({to})</script>', encoding='utf-8')
            name = go
        s['href'] = f'{folder.name}/{homes[src]}/{quote(name)}'
    return warns


def notices(i, s, shot, scale):
    r, who, out = shot['report'], f'{i}장 {Path(shot["src"]).name}', []
    out += [f'{who}: 스크립트 오류 — {e}' for e in r['errors'][:3]]
    out += [f'{who}: 못 읽은 파일 — {m}' for m in r['missing'][:3]]
    if r['cut'] > 4 and shot['frame'] != 'phone' and 'slide' not in shot:
        out.append(f'{who}: 아래쪽 {r["cut"]}px 이 잘렸습니다 (지금 {shot["size"][0]}×{shot["size"][1]}). 내용을 줄이거나 view 를 키우거나 pick 으로 볼 곳만 고르세요')
    if r['wide'] > 4 and 'slide' not in shot:
        out.append(f'{who}: 오른쪽 {r["wide"]}px 이 잘렸습니다. view 의 너비를 키우거나 화면을 좁은 폭에 맞추세요')
    tiny = [(px * scale, t) for px, t in r['small'] if px * scale < 9.5]
    if tiny and shot['frame'] != 'phone' and 'slide' not in shot:
        out.append(f'{who}: 슬라이드에서 {tiny[0][0]:.1f}pt 로 보이는 작은 글자 — "{tiny[0][1]}". 화면의 글자를 키우거나 view 를 줄이세요')
    if not shot['web'] and r['web']:
        out.append(f'{who}: 인터넷에서 읽는 파일이 있습니다 ({r["web"][0][:80]}). 인터넷 없는 곳에서 눌러 열면 다르게 보입니다')
    from PIL import Image
    with Image.open(shot['png']) as im:
        if all(a == b for a, b in im.convert('RGB').getextrema()):
            out.append(f'{who}: 화면이 비어 있습니다')
    return out


# ---------- 만들기 ----------
def make(D, root, out, base=None):
    from pptx import Presentation
    from pptx.enum.text import MSO_ANCHOR
    from pptx.util import Pt
    out, slides = Path(out).absolute(), read_deck(D, root)
    if not base and D.get('base'):
        base = root / str(D['base'])
    accent = str(D.get('accent') or '#1F5FBF').lstrip('#').upper()
    if not re.fullmatch(r'[0-9A-F]{6}', accent):
        raise ScreenError('accent 는 "#1F5FBF" 꼴의 색입니다')
    if base:
        if not Path(base).is_file():
            raise ScreenError(f'양식 파일이 없습니다: {base}')
        if Path(base).resolve() == out.resolve():
            raise ScreenError('양식 파일 위에 덮어쓰지 않습니다. -o 에 다른 이름을 주세요')
        try:
            prs = Presentation(os.fspath(base))
        except Exception as e:
            raise ScreenError(f'양식을 열지 못했습니다 (.pptx 만 됩니다): {base}') from e
    else:
        prs = new_deck(accent)
    ids = prs.slides._sldIdLst
    if D.get('keep') is False:
        for e in list(ids):
            prs.part.drop_rel(e.rId)
            ids.remove(e)
    had = len(ids)
    after = D.get('after', had)
    if not isinstance(after, int) or isinstance(after, bool) or not 0 <= after <= had:
        raise ScreenError(f'after 는 0~{had} 사이의 장 번호입니다 (양식에 {had}장이 있습니다)')
    warns = []

    # 1) 장과 자리를 먼저 정한다: 화면의 크기(view)를 안 적었으면 들어갈 자리의 크기로 그린다(CSS 1px = 슬라이드 1/96 인치)
    for i, s in enumerate(slides, 1):
        cover = not s['shots'] and not s['points']
        lay = pick_layout(prs, s.get('layout') or (None if cover else D.get('layout')), cover)
        sl = s['sl'] = prs.slides.add_slide(lay)
        title, sub = sl.shapes.title, None
        full = s['place'] == 'full'
        for p in list(sl.placeholders):
            if title is not None and p.shape_id == title.shape_id:
                continue
            if cover and s.get('lead') and sub is None and p.has_text_frame:
                sub = p
                continue
            p._element.getparent().remove(p._element)
        W, H = prs.slide_width, prs.slide_height
        area = body_area(prs, lay, sl)
        inset = next((p.text_frame.margin_left for p in lay.placeholders if title is not None and p.placeholder_format.idx == 0), 0)
        if s.get('title'):
            if title is None:
                tf = text_box(sl, (area[0], round(H * .06), area[2], round(H * .12)), '제목', MSO_ANCHOR.MIDDLE)
                add_text(tf.paragraphs[0], s['title'], 28, True)
            else:
                title.text_frame.text = str(s['title'])
                if not base and not cover and lines_of(s['title'], 28, title.width - .2 * EMU) > 1:
                    for r in (r for p in title.text_frame.paragraphs for r in p.runs):
                        r.font.size = Pt(23)
                    if lines_of(s['title'], 23, title.width - .2 * EMU) > 2:
                        warns.append(f'{i}장: 제목이 두 줄을 넘습니다. 줄여 주세요')
            if full and title is not None:            # 가득 찬 화면: 제목은 화면 밖에 두어 개요에만 보이게
                title.left, title.top, title.width, title.height = 0, -1200000, 9000000, 500000
        elif title is not None:
            title._element.getparent().remove(title._element)
        if not s.get('title') and not full:
            area = (area[0], round(H * .06), area[2], area[1] + area[3] - round(H * .06))
        if s.get('lead'):
            if sub is not None:
                sub.text_frame.text = str(s['lead'])
            else:
                x, y, w, h = area
                lh = round(lines_of(s['lead'], 16, w) * 16 * 1.3 * PT)
                add_text(text_box(sl, (x + inset, y, w - 2 * inset, lh), '설명').paragraphs[0], s['lead'], 16, dim=True)
                area = (x, y + lh + round(.22 * EMU), w, h - lh - round(.22 * EMU))
        s['boxes'], text = ([(0, 0, W, H)], None) if full else plan(s, area)
        if area[3] < H * .3:
            raise ScreenError(f'{i}장: 화면을 넣을 자리가 모자랍니다. 다른 layout 을 고르거나 lead 를 줄여 주세요')
        if s['points']:
            if text[0] == area[0]:                    # 제목 글의 왼쪽 끝에 맞춘다
                text = (text[0] + inset, text[1], text[2] - inset, text[3])
            pt = points_size(s['points'], text[2], text[3])
            if pt is None:
                warns.append(f'{i}장: 설명 글이 칸을 넘칩니다. points 를 줄이거나 장을 나누세요')
                pt = 12
            tf = text_box(sl, text, '설명 글', MSO_ANCHOR.MIDDLE if s['shots'] else MSO_ANCHOR.TOP)
            for k, (a, b) in enumerate(s['points']):
                first = tf.paragraphs[0] if not k else tf.add_paragraph()
                if k:
                    first.space_before = Pt(round(pt * .9))
                if a:
                    add_text(first, a, pt, True, accent=True)
                    if b:
                        add_text(tf.add_paragraph(), b, pt - 2)
                else:
                    add_text(first, b, pt)
        for shot, box in zip(s['shots'], s['boxes']):
            if full and shot['frame'] == 'line':
                shot['frame'] = 'none'
            if shot['size'] is None:
                _, _, w, h = inner(shot, box)
                shot['size'] = max(320, round(w / EMU * 96)), max(200, round(h / EMU * 96))
        if s.get('notes'):
            sl.notes_slide.notes_text_frame.text = str(s['notes'])
        if base:
            add_number(sl, lay)

    # 2) 한꺼번에 찍어 놓는다
    shots = [x for s in slides for x in s['shots']]
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.screens-', dir=out.parent) as t:
        tmp = Path(t)
        if shots:
            shoot(shots, tmp)
        linked = [x for x in shots if x.get('link', D.get('link', True)) is not False]
        folder = tmp / screens_folder(out)
        warns += gather(linked, folder)
        for i, s in enumerate(slides, 1):
            for shot, box in zip(s['shots'], s['boxes']):
                name = str(shot.get('caption') or s.get('title') or shot['report']['title'] or Path(shot['src']).stem).replace('\n', ' ')
                warns += notices(i, s, shot, add_screen(s['sl'], shot, box, shot.get('href'), name))
        new = list(ids)[had:]
        for k, e in enumerate(new):
            ids.remove(e)
            ids.insert(after + k, e)
        if D.get('title') and not base:
            prs.core_properties.title = str(D['title'])
        prs.save(tmp / 'out.pptx')
        if folder.is_dir():
            shutil.copytree(folder, out.parent / folder.name, dirs_exist_ok=True)
        os.replace(tmp / 'out.pptx', out)
        return len(slides), len(shots), folder.name if folder.is_dir() else None, list(dict.fromkeys(warns))


def from_files(files, full):
    slides = []
    for f in files:
        m = None if re.match('https?://', f) else re.search(r'<title[^>]*>(.*?)</title>', Path(f).read_text(encoding='utf-8', errors='replace'), re.S | re.I)
        import html
        s = {'html': f if re.match('https?://', f) else str(Path(f).resolve()), 'title': html.unescape(m.group(1)).strip() if m and m.group(1).strip() else Path(f).stem}
        slides.append({**s, 'place': 'full'} if full else s)
    return {'slides': slides}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='+', help='원고(.yaml) 하나, 또는 화면(.html) 여러 개')
    ap.add_argument('-o', '--out', help='만들 파일 (기본: 원고 이름.pptx)')
    ap.add_argument('--base', help='양식으로 쓸 파워포인트(.pptx). 있는 장은 그대로 두고 뒤에 더함')
    ap.add_argument('--full', action='store_true', help='(.html 을 바로 줄 때) 화면을 슬라이드에 가득 채움')
    a = ap.parse_args()
    try:
        import pptx  # noqa: F401
    except ImportError:
        sys.exit('파워포인트를 만들려면 python-pptx 가 필요합니다: pip install python-pptx')
    import deckyaml
    out = a.out or str(Path(a.files[0]).with_suffix('.pptx'))
    if not out.lower().endswith('.pptx'):
        sys.exit('-o 는 .pptx 파일 이름으로 주세요')
    try:
        if a.files[0].lower().endswith(('.yaml', '.yml')):
            if len(a.files) > 1 or a.full:
                sys.exit('원고(.yaml)는 하나만 주세요. 가득 채우려면 원고에 place: full 을 씁니다')
            D, root = deckyaml.load(Path(a.files[0]).read_text(encoding='utf-8-sig'), lambda m: print('주의:', m)) or {}, Path(a.files[0]).resolve().parent
        else:
            D, root = from_files(a.files, a.full), Path.cwd()
        n, k, folder, warns = make(D, root, out, a.base)
    except (ScreenError, deckyaml.DeckYamlError) as e:
        sys.exit(f'원고 오류: {e}')
    except (OSError, RuntimeError) as e:
        sys.exit(f'만들기 실패: {e}')
    for w in warns:
        print(f'주의: {w}')
    print(f'PPTX: {out} ({n}장 더함, HTML 화면 {k}개)')
    if folder:
        print(f'눌러서 열 HTML: {folder}/ — pptx 와 같은 폴더에 두어야 열립니다')


if __name__ == '__main__':
    main()
