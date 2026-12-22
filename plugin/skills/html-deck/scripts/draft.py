#!/usr/bin/env python3
"""초안 문서 → 발표 원고(YAML) 뼈대.

보고서·기획안·회의자료 같은 초안을 읽어 장(슬라이드) 단위로 나누고, 내용의 생김새를 보고
알맞은 레이아웃(숫자 → stats/big, 연도 목록 → steps, 기존/개선 → compare, 표 → table/chart,
'10명 중 7명' → 인포그래픽 ratio, 백분율 여러 개 → rings …)을 골라 줍니다.
원문 문장은 버리지 않고 각 장의 notes(발표자 메모)에 그대로 남깁니다. 숫자는 원문 그대로 씁니다.

    python3 scripts/draft.py 초안.md -o deck.yaml              # 뼈대 원고 만들기
    python3 scripts/draft.py 초안.hwpx -o deck.yaml --theme classic
    python3 scripts/draft.py 초안.docx --outline               # 구조만 보기(무엇을 어느 장으로)

읽는 형식: .md .txt .docx .hwpx (.pdf 는 pdftotext 가 있을 때)
보고서식 머리표도 알아봅니다: Ⅰ. / 1. / 가. (제목) · □ (요점) · ○ ◦ • (항목) · - ㆍ ※ (세부)
이 결과는 '뼈대'입니다. 제목을 한 줄로 다듬고 ==강조== 를 고르는 일은 사람(또는 Claude)이 합니다.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import zipfile
from xml.etree import ElementTree as ET

try:
    import yaml
except ImportError:
    yaml = None

# ---------------------------------------------------------------- 1. 읽기 → 블록
# 블록: ('h', 수준, 글) · ('li', 수준, 글) · ('p', 0, 글) · ('table', 0, [[칸]]) · ('quote', 0, 글)
ROMAN = 'ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ'


def classify_line(t, report=False):
    """보고서식 한 줄 → 블록. 마크다운 머리표도 함께 처리."""
    s = t.strip()
    if not s:
        return None
    m = re.match(r'^(#{1,6})\s+(.*)', s)
    if m:
        t2 = re.sub(rf'^([{ROMAN}]|[IVX]+|\d{{1,2}}|[가-하])\s*[.．)]\s*', '', m.group(2).strip())
        return ('h', len(m.group(1)), t2)
    if s.startswith('>'):
        return ('quote', 0, s.lstrip('> ').strip())
    if re.match(rf'^[{ROMAN}]\s*[.．]?\s+', s) or re.match(r'^(I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s+', s):
        return ('h', 1, re.sub(rf'^([{ROMAN}]|[IVX]+)\s*[.．]?\s+', '', s))
    if re.match(r'^\d{1,2}[.)]\s+\S', s) and len(s) <= 40 and not re.search(r'[.다]$', s):
        return ('h', 2, re.sub(r'^\d{1,2}[.)]\s+', '', s))
    if re.match(r'^[가-하][.)]\s+\S', s) and len(s) <= 40:
        return ('h', 3, re.sub(r'^[가-하][.)]\s+', '', s))
    if s[0] in '□■◆◇':
        return ('li', 0, s[1:].strip())
    if s[0] in '○◦•●▪▸►':
        return ('li', 1, s[1:].strip())
    if re.match(r'^[-*+]\s+', s):
        ind = len(t) - len(t.lstrip())
        return ('li', 2 if report else 1 + (ind >= 2), re.sub(r'^[-*+]\s+', '', s))
    if s[0] in '-ㆍ·※∙':
        return ('li', 2, s[1:].strip())
    if re.match(r'^\d+[.)]\s+', s):
        return ('li', 1, re.sub(r'^\d+[.)]\s+', '', s))
    return ('p', 0, s)


def read_md(text):
    blocks, rows = [], []
    # 보고서식(□ ○ 를 쓰는 글)이면 '-' 는 세부 항목
    report = bool(re.search(r'^\s*[□○◦]', text, re.M))
    for line in text.splitlines() + ['']:
        if line.strip().startswith('|'):
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-{2,}:?', c) for c in cells if c):
                rows.append(cells)
            continue
        if rows:
            blocks.append(('table', 0, rows))
            rows = []
        b = classify_line(line, report)
        if b:
            blocks.append(b)
    return blocks


W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def read_docx(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('word/document.xml'))
    body = root.find(W + 'body')
    blocks = []
    for el in body:
        if el.tag == W + 'p':
            t = ''.join(x.text or '' for x in el.iter(W + 't')).strip()
            if not t:
                continue
            st = el.find(f'{W}pPr/{W}pStyle')
            sty = st.get(W + 'val', '') if st is not None else ''
            m = re.search(r'(?:Heading|제목)\s*(\d)', sty)
            if m:
                blocks.append(('h', int(m.group(1)), t))
            elif sty.lower().startswith('title'):
                blocks.append(('h', 0, t))
            elif el.find(f'{W}pPr/{W}numPr') is not None:
                lvl = el.find(f'{W}pPr/{W}numPr/{W}ilvl')
                blocks.append(('li', 1 + int(lvl.get(W + 'val', 0)) if lvl is not None else 1, t))
            else:
                blocks.append(('raw', 0, t))
        elif el.tag == W + 'tbl':
            rows = []
            for tr in el.iter(W + 'tr'):
                rows.append([' '.join(''.join(x.text or '' for x in tc.iter(W + 't')).split()) for tc in tr.iter(W + 'tc')])
            if rows:
                blocks.append(('table', 0, rows))
    return finish(blocks)


def finish(blocks):
    """('raw', 글) 줄을 머리표로 나눈다. □ ○ 를 쓰는 보고서식이면 '-' 는 세부 항목."""
    report = any(b[0] == 'raw' and b[2].lstrip()[:1] in '□○◦' for b in blocks)
    out = [classify_line(b[2], report) if b[0] == 'raw' else b for b in blocks]
    return [b for b in out if b]


def read_hwpx(path):
    with zipfile.ZipFile(path) as z:
        secs = sorted(n for n in z.namelist() if re.match(r'Contents/section\d+\.xml', n))
        blocks = []
        for n in secs:
            root = ET.fromstring(z.read(n))
            walk_hwpx(root, blocks, in_table=False)
    return finish(blocks)


def _local(tag):
    return tag.rsplit('}', 1)[-1]


def walk_hwpx(el, blocks, in_table):
    for ch in el:
        tag = _local(ch.tag)
        if tag == 'tbl':
            rows = []
            for tr in (x for x in ch.iter() if _local(x.tag) == 'tr'):
                cells = []
                for tc in (x for x in tr if _local(x.tag) == 'tc'):
                    cells.append(' '.join(''.join(t.text or '' for t in tc.iter() if _local(t.tag) == 't').split()))
                rows.append(cells)
            if rows:
                blocks.append(('table', 0, rows))
        elif tag == 'p' and not in_table:
            # 문단 안에 표가 들어 있으면 표는 따로, 글은 글대로
            inner_tbl = [x for x in ch.iter() if _local(x.tag) == 'tbl']
            texts = [t.text or '' for t in ch.iter() if _local(t.tag) == 't' and not any(t in list(tb.iter()) for tb in inner_tbl)]
            t = ''.join(texts).strip()
            if t:
                blocks.append(('raw', 0, t))
            for tb in inner_tbl:
                walk_hwpx(_wrap(tb), blocks, False)
        else:
            walk_hwpx(ch, blocks, in_table)


def _wrap(tb):
    w = ET.Element('wrap')
    w.append(tb)
    return w


def read_any(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == '.docx':
        return read_docx(path)
    if ext == '.hwpx':
        return read_hwpx(path)
    if ext == '.pdf':
        try:
            text = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError):
            sys.exit('PDF 를 읽으려면 pdftotext(poppler) 가 필요합니다. 글을 .txt 로 옮겨 주셔도 됩니다.')
        return read_md(text)
    with open(path, encoding='utf-8-sig') as f:
        return read_md(f.read())


# ---------------------------------------------------------------- 2. 블록 → 단위(장 후보)
def units_of(blocks):
    """제목(h1/h2)은 부(section), 그 아래 h3·□ 요점 하나가 장 하나."""
    title, parts, cur_part, cur = None, [], None, None
    top = min([b[1] for b in blocks if b[0] == 'h'] or [1])
    for n, (kind, lvl, val) in enumerate(blocks):
        if kind == 'h' and title is None and lvl <= top and not parts:
            title = val
            continue
        if n == 0 and kind == 'p' and len(val) <= 40 and not re.search(r'[.다요]$', val):
            title = val      # 머리표 없는 첫 줄(문서 제목)
            continue
        if kind == 'h' and lvl <= top + 1:
            cur_part = {'name': val, 'units': []}
            parts.append(cur_part)
            cur = None
            continue
        if cur_part is None:
            cur_part = {'name': '', 'units': []}
            parts.append(cur_part)
        if (kind == 'h') or (kind == 'li' and lvl == 0) or cur is None:
            cur = {'head': val if kind in ('h', 'li') else '', 'items': [], 'paras': [], 'tables': [], 'quotes': []}
            cur_part['units'].append(cur)
            if kind in ('h', 'li'):
                continue
        if kind == 'li':
            if lvl <= 1 or not cur['items']:
                cur['items'].append({'text': val, 'sub': []})
            else:
                cur['items'][-1]['sub'].append(val)
        elif kind == 'p':
            cur['paras'].append(val)
        elif kind == 'table':
            cur['tables'].append(val)
        elif kind == 'quote':
            cur['quotes'].append(val)
    return title, [p for p in parts if p['units'] or p['name']]


# ---------------------------------------------------------------- 3. 단위 → 레이아웃
UNIT = r'(%|퍼센트|배|건|명|개사|개소|개|곳|원|천원|만원|백만원|천만원|억원|억|조원|조|톤|t|kg|ha|㎡|평|년|개월|주|일|시간|분|초|회|점|위|종|호|대|kW|MW|GWh)'
NUM = re.compile(r'(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*' + UNIT + r'(?![가-힣A-Za-z])?')
YEAR = re.compile(r'^\s*[\'’]?((?:19|20)\d{2})(?:\s*[년.]\s*(\d{1,2})\s*월?)?')
ICON_WORDS = [('search', '검색 찾 탐색 조회'), ('doc', '문서 서류 보고 계약 신청'), ('link', '연계 연결 협력 네트워크'),
              ('users', '사람 고객 참여 인력 직원 농가 기업'), ('chart', '성과 실적 매출 증가 지표 통계'), ('bolt', '속도 신속 단축 즉시'),
              ('leaf', '친환경 탄소 녹색 환경 작물 농업'), ('rocket', '확산 출시 사업화 창업 성장'), ('shield', '안전 보안 품질 인증'),
              ('clock', '시간 기간 일정 지연'), ('target', '목표 전략 집중 핵심'), ('check', '완료 개선 해결 달성'),
              ('gear', '시스템 자동 공정 기술 장비'), ('chat', '소통 상담 홍보 안내'), ('globe', '해외 수출 글로벌 국제'),
              ('money', '비용 예산 절감 수익 기술료 투자'), ('ai', 'AI 인공지능 데이터 디지털 분석'), ('patent', '특허 지식재산 IP 기술이전'),
              ('building', '기관 센터 시설 지자체')]


def guess_icon(t):
    for name, words in ICON_WORDS:
        if any(w in t for w in words.split()):
            return name
    return 'star'


def _split_head(t, n):
    """문장을 제목(최대 n자)과 나머지 설명으로 어긋남 없이 나눈다."""
    norm = re.sub(r'\s+', ' ', str(t)).strip()
    if len(norm) <= n:
        return norm, ''
    for sep in (' - ', ': ', '(', ', ', ' → ', '으로 ', '하여 ', '하고 '):
        k = norm.find(sep)
        if 6 <= k <= n:
            return norm[:k].strip(), norm[k + len(sep):].strip(' ,.')
    head = norm[:n - 1].rstrip()
    return head + '…', norm[len(head):].strip(' ,.')


def short(t, n=34):
    """한 장에 들어갈 길이로: 첫 마디까지, 그래도 길면 자르고 …"""
    return _split_head(t, n)[0]


def nums_in(t):
    return [(m.group(1), m.group(2)) for m in NUM.finditer(t)]


def label_without(t, num):
    s = t.replace(num[0] + num[1], ' ').replace(num[0] + ' ' + num[1], ' ')
    s = re.sub(r'\s+', ' ', s).strip(' ,:·-')
    return short(s, 18) or '항목'


def number(t):
    v = float(t.replace(',', '').replace('%', ''))
    return int(v) if v == int(v) else v


def column_unit(name, cells):
    """표 열의 단위 — 원문에 적힌 것만: '매출(억원)' · 칸의 % · '…건수'."""
    m = re.search(r'[(（]\s*(?:단위\s*[:：]\s*)?' + UNIT + r'\s*[)）]\s*$', name)
    if m:
        return m.group(1)
    if all('%' in c for c in cells):
        return '%'
    return '건' if name.strip().endswith('건수') else ''


def plan_unit(u, part):
    """단위 하나 → (layout, 장 dict, 이유)."""
    head_ = u['head']
    items = u['items']
    texts = [i['text'] for i in items]
    alltext = ' '.join([head_] + texts + u['paras'] + sum([i['sub'] for i in items], []))
    notes = '\n'.join(filter(None, [head_] + [('· ' + i['text'] + ''.join('\n  - ' + x for x in i['sub'])) for i in items] + u['paras'] + u['quotes']))
    base = {'kicker': short(part, 20)} if part else {}
    title = short(head_ or (texts[0] if texts else (u['paras'][0] if u['paras'] else '')), 36)

    # 표 → 숫자 표면 차트, 아니면 표
    if u['tables']:
        rows = [r for r in u['tables'][0] if any(c.strip() for c in r)]
        if len(rows) >= 2 and len(rows[0]) >= 2:
            hdr, body = rows[0], rows[1:]
            ncol = len(hdr)
            body = [r + [''] * (ncol - len(r)) if len(r) < ncol else r[:ncol] for r in body]
            numeric = [j for j in range(1, ncol) if body and all(re.fullmatch(r'[\d,]+(\.\d+)?', (r[j] or '').replace('%', '').strip()) for r in body)]
            if body and numeric and len(numeric) == ncol - 1 and 2 <= len(body) <= 10 and len(numeric) <= 3:
                yearish = all(re.fullmatch(r"(19|20)\d{2}.*|'\d{2}.*", r[0].strip()) for r in body)
                ch = {'type': 'line' if yearish and len(body) >= 5 else 'bar', 'labels': [r[0] for r in body],
                      'series': [{'name': hdr[j], 'data': [number(r[j]) for r in body]} for j in numeric]}
                units = {column_unit(hdr[j], [r[j] for r in body]) for j in numeric}
                if len(units) == 1 and units != {''}:      # 열마다 단위가 다르면 붙이지 않고 열 이름에 남긴다
                    ch['unit'] = units.pop()
                    for se in ch['series']:
                        se['name'] = re.sub(r'\s*[(（][^()（）]*[)）]\s*$', '', se['name']) or se['name']
                if len(numeric) == 1:
                    ch['highlight'] = len(body) - 1
                return 'chart', dict(base, layout='chart', title=title, chart=ch, notes=notes), '숫자만 있는 표 → 차트'
            if 2 <= ncol <= 6 and 1 <= len(body) <= 8:
                return 'table', dict(base, layout='table', title=title, columns=hdr, rows=[[short(c, 16) for c in r] for r in body], notes=notes), '표 → 표(table)'
            notes += '\n(표가 커서 일부만 옮김 — 나눠 담기를 검토)'
            return 'table', dict(base, layout='table', title=title, columns=hdr[:6], rows=[[short(c, 16) for c in r[:6]] for r in body[:8]], notes=notes), '큰 표 → 앞부분만 table'

    # 'N명 중 M명' → 픽토그램
    m = re.search(r'(\d+)\s*(명|개|곳|가구|농가|기업)\s*중\s*(\d+)\s*\2?', alltext)
    if m and 2 <= int(m.group(1)) <= 100 and int(m.group(3)) <= int(m.group(1)):
        return 'infographic', dict(base, layout='infographic', type='ratio', title=title, value=int(m.group(3)), total=int(m.group(1)),
                                   icon='person' if m.group(2) == '명' else 'box', label=short(next((t for t in texts + u['paras'] if m.group(0) in t), m.group(0)), 40),
                                   points=[short(t, 40) for t in texts if m.group(0) not in t][:3], notes=notes), f'"{m.group(0)}" → 인포그래픽 ratio(픽토그램)'

    # 기존/개선 → 비교
    bi = [k for k, t in enumerate(texts) if re.match(r'^\s*(기존|현행|현재|AS-?IS|문제|이전)', t, re.I)]
    ai = [k for k, t in enumerate(texts) if re.match(r'^\s*(개선|변경|향후|TO-?BE|해결|도입 후|이후)', t, re.I)]
    if bi and ai:
        b, a = items[bi[0]], items[ai[0]]
        strip = lambda t: re.sub(r'^\s*\S+\s*[:：)]?\s*', '', t, count=1)
        return 'compare', dict(base, layout='compare', title=title,
                               before={'label': '기존', 'title': short(strip(b['text']), 24), 'items': [short(x, 30) for x in b['sub'][:4]]},
                               after={'label': '개선', 'title': short(strip(a['text']), 24), 'items': [short(x, 30) for x in a['sub'][:4]]},
                               notes=notes), '기존/개선 짝 → compare'

    # 연도로 시작하는 항목들 → 단계(타임라인)
    yrs = [YEAR.match(t) for t in texts]
    if len(texts) >= 2 and sum(1 for y in yrs if y) >= max(2, len(texts) - 1) and len(texts) <= 6:
        st = []
        for t, y in zip(texts, yrs):
            when = (y.group(1) + ('.' + y.group(2) if y.group(2) else '')) if y else ''
            rest = YEAR.sub('', t).strip(' .:)-')
            st_title, st_tail = _split_head(rest, 16)
            st.append({'when': when, 'title': st_title, 'text': short(st_tail, 28) if st_tail else None})
        st[-1]['hot'] = True
        return 'steps', dict(base, layout='steps', title=title, items=[{k: v for k, v in x.items() if v} for x in st], notes=notes), '연도 목록 → steps'

    # 숫자
    per_item = [(t, nums_in(t)) for t in texts]
    numbered = [(t, n[0]) for t, n in per_item if n]
    pcts = [(t, n) for t, n in numbered if n[1] in ('%', '퍼센트') and float(n[0].replace(',', '')) <= 100]
    if len(pcts) >= 2 and len(pcts) == len(numbered) and len(pcts) <= 4:
        return 'infographic', dict(base, layout='infographic', type='rings', title=title,
                                   items=[{'value': n[0], 'label': label_without(t, n)} for t, n in pcts], notes=notes), '백분율 여러 개 → 인포그래픽 rings'
    if 2 <= len(numbered) <= 4:
        return 'stats', dict(base, layout='stats', title=title,
                             items=[{'value': n[0], 'unit': n[1], 'label': label_without(t, n)} for t, n in numbered],
                             note=short(next((t for t, n in per_item if not n), ''), 60), notes=notes), f'숫자 {len(numbered)}개 → stats'
    whole = nums_in(alltext)
    if len(whole) == 1 and len(texts) <= 1:
        n = whole[0]
        return 'big', dict(base, layout='big', value=n[0], unit=n[1], title=title, notes=notes), '숫자 하나 → big(한 방)'

    # 계획·일정 → plan
    if re.search(r'계획|추진|향후|일정|로드맵|과제', head_ + part) and 1 <= len(items) <= 4 and any(i['sub'] for i in items):
        return 'plan', dict(base, layout='plan', title=title,
                            items=[{'no': f'{k + 1:02d}', 'title': short(i['text'], 18), 'points': [short(x, 26) for x in i['sub'][:3]]} for k, i in enumerate(items)],
                            notes=notes), '계획·과제 묶음 → plan'

    # 항목 목록 → 카드 / 너무 많으면 목차형
    if 2 <= len(items) <= 6:
        cs = []
        for k, i in enumerate(items):
            t = i['text']
            ttl, rest = (t.split(':', 1) + [''])[:2] if ':' in t[:20] else _split_head(t, 14)
            cs.append({'no': f'{k + 1:02d}', 'icon': guess_icon(t), 'title': short(ttl, 16),
                       'text': short((rest.strip(' ,.…') or (i['sub'][0] if i['sub'] else '')), 34) or None})
        return 'cards', dict(base, layout='cards', title=title, cards=[{k: v for k, v in c.items() if v} for c in cs], notes=notes), f'항목 {len(items)}개 → cards'
    if len(items) > 6:
        return 'agenda', dict(base, layout='agenda', title=title, items=[short(i['text'], 24) for i in items[:8]], notes=notes), '항목이 많음 → agenda 목록(나눠 담기 검토)'

    # 인용·짧은 글
    if u['quotes']:
        return 'quote', dict(layout='quote', text=short(u['quotes'][0], 60), notes=notes), '인용 → quote'
    lead = short(u['paras'][0], 60) if u['paras'] else None
    return 'big', {k: v for k, v in dict(base, layout='big', title=title, lead=lead if lead != title else None, notes=notes).items() if v}, '글만 있음 → 한 문장 장(big)'


def make_deck(blocks, theme='stage', src=''):
    title, parts = units_of(blocks)
    slides, why = [], []
    title = title or (parts[0]['name'] if parts else '발표')
    slides.append({'layout': 'cover', 'kicker': '', 'title': short(title, 40)})
    why.append('문서 제목 → cover')
    named = [p for p in parts if p['name']]
    if len(named) >= 3:
        slides.append({'layout': 'agenda', 'title': '목차', 'items': [short(p['name'], 24) for p in named[:8]]})
        why.append(f'큰 제목 {len(named)}개 → agenda(목차)')
    sec_no = 0
    for p in parts:
        if p['name'] and len(named) >= 3:
            sec_no += 1
            slides.append({'layout': 'section', 'no': f'{sec_no:02d}', 'title': short(p['name'], 30)})
            why.append('큰 제목 → section')
        for u in p['units']:
            if not (u['head'] or u['items'] or u['paras'] or u['tables'] or u['quotes']):
                continue
            lay, sl, reason = plan_unit(u, p['name'])
            sl = {kk: vv for kk, vv in sl.items() if vv not in (None, '', [])}
            slides.append(dict([('layout', sl.pop('layout'))] + list(sl.items())))
            why.append(reason)
    # 문서 끝의 인용 한 줄은 맺음말로. 발표자·연락처는 모르는 값이라 지어내지 않는다
    last = parts[-1]['units'][-1] if parts and parts[-1]['units'] else None
    if last and last['quotes'] and len(last['quotes'][-1]) <= 44 and slides[-1]['layout'] != 'quote':
        slides.append({'layout': 'ending', 'title': last['quotes'][-1], 'thanks': '감사합니다'})
        why.append('끝맺는 인용 → ending')
    else:
        slides.append({'layout': 'ending', 'title': '감사합니다'})
        why.append('마무리 → ending')
    for s in slides:
        if s.get('kicker') == '':
            s.pop('kicker')
    deck = {'title': short(title, 40), 'theme': theme, 'steps': 'auto', 'slides': slides}
    return deck, why


# ---------------------------------------------------------------- 4. 내보내기
def dump_yaml(deck, why, src):
    head = (f'# 초안에서 만든 뼈대 원고 — {os.path.basename(src)}\n'
            '# 각 장 notes 에 원문을 남겼습니다. 제목을 한 줄로 다듬고, 장마다 ==강조== 를 한 곳 고르세요.\n'
            '# 숫자는 원문 그대로입니다. 출처·기준(연도·대상)은 note 나 notes 로 밝혀 주세요.\n'
            '# 표지 who: [발표자 이름, 소속] 과 마무리 lead: 연락처 는 아는 값이 있을 때만 넣으세요.\n')
    class D(yaml.SafeDumper):
        pass
    D.add_representer(str, lambda d, v: d.represent_scalar('tag:yaml.org,2002:str', v, style='|' if '\n' in v else None))
    # 짧은 목록·짝(dict)은 한 줄로, 나머지는 펼쳐서
    def flow_list(d, v):
        flat = all(not isinstance(x, (dict, list)) and '\n' not in str(x) for x in v)
        return d.represent_sequence('tag:yaml.org,2002:seq', v, flow_style=flat)
    def flow_map(d, v):
        flat = len(v) <= 4 and all(not isinstance(x, (dict, list)) and '\n' not in str(x) for x in v.values()) and 'layout' not in v
        return d.represent_mapping('tag:yaml.org,2002:map', v.items(), flow_style=flat)
    D.add_representer(list, flow_list)
    D.add_representer(dict, flow_map)
    body = yaml.dump(deck, Dumper=D, allow_unicode=True, sort_keys=False, width=200)
    # 장마다 어떤 판단으로 고른 레이아웃인지 주석으로
    out, k = [], -1
    for line in body.splitlines():
        if line.startswith('- layout:'):
            k += 1
            if 0 <= k < len(why):
                out.append(f'\n# {k + 1}장 · {why[k]}')
        out.append(line)
    return head + '\n'.join(out) + '\n'


def main():
    ap = argparse.ArgumentParser(description='초안 문서 → 발표 원고(YAML) 뼈대')
    ap.add_argument('src', help='초안 (.md .txt .docx .hwpx .pdf)')
    ap.add_argument('-o', '--out', help='원고 YAML 저장 경로 (없으면 화면에)')
    ap.add_argument('--theme', default=None)
    ap.add_argument('--tailor', action='store_true', help='초안의 성격·분량을 진단해 맞춤 템플릿(<원고>.template.yaml)을 만들고 원고가 그것을 쓰게 함 (scripts/tailor.py)')
    ap.add_argument('--outline', action='store_true', help='원고 대신 구조(어느 내용 → 어느 장)만 보기')
    a = ap.parse_args()
    a.theme_given = a.theme is not None
    a.theme = a.theme or 'stage'
    if yaml is None:
        sys.exit('pyyaml 이 필요합니다: pip install pyyaml')
    blocks = read_any(a.src)
    if not blocks:
        sys.exit('글을 찾지 못했습니다')
    tpl = None
    if a.tailor:
        import tailor
        prof = tailor.profile(blocks)
        tpl = tailor.check_template(tailor.make_template(prof, a.theme if a.theme_given else None))
        print(tailor.report(prof, tpl), file=sys.stderr)
        a.theme = tpl['base']
    deck, why = make_deck(blocks, a.theme, a.src)
    if tpl:
        tpath = os.path.splitext(a.out)[0] + '.template.yaml' if a.out else None
        if tpath:
            os.makedirs(os.path.dirname(os.path.abspath(tpath)), exist_ok=True)
            with open(tpath, 'w', encoding='utf-8') as f:
                f.write(tailor.dump(tpl, a.src))
            deck = dict([('title', deck['title']), ('template', os.path.basename(tpath))] + [(k, v) for k, v in deck.items() if k != 'title'])
            print(f'맞춤 템플릿: {tpath}', file=sys.stderr)
    if a.outline:
        for k, (s, w) in enumerate(zip(deck['slides'], why), 1):
            t = str(s.get('title') or s.get('text') or '').replace('\n', ' ')
            print(f'{k:>2}. {s["layout"]:<12} {t[:40]:<42} ← {w}')
        return
    text = dump_yaml(deck, why, a.src)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(text)
        print(f'뼈대 원고: {a.out} — {len(deck["slides"])}장 (레이아웃: ' + ', '.join(sorted({s["layout"] for s in deck["slides"]})) + ')')
    else:
        sys.stdout.write(text)


if __name__ == '__main__':
    main()
