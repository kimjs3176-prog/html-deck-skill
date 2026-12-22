"""엑셀(.xlsx)·쉼표 표(.csv .tsv) → draft.py 의 블록. 시트마다 표 하나 이상. 화면에 보이는 모양(%, 날짜, 쉼표)대로 옮긴다."""
import csv
import datetime
import io
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

LIMIT = 40                                        # 이보다 긴 표는 발표 화면에 올릴 것이 아니라 원본 자료다
DATES = {14: 'ymd', 15: 'ymd', 16: 'md', 17: 'ym', 22: 'ymd', 27: 'ymd', 30: 'md', 31: 'ymd', 34: 'ymd', 35: 'ymd', 50: 'ymd', 55: 'ym', 57: 'ymd', 58: 'md'}
TIMES = {18, 19, 20, 21, 32, 33, 45, 46, 47}
name_of = lambda el: el.tag.rsplit('}', 1)[-1]   # noqa: E731


def kids(el, name):
    return [x for x in el if name_of(x) == name] if el is not None else []


def style_of(code):
    """표시 형식 → (갈래, 소수 자리, 쉼표). 갈래: num pct ymd ym md time"""
    c = re.sub(r'"[^"]*"|\\.|\[[^\]]*\]|_.', '', code.split(';')[0]).lower()
    dec = len(m.group(1)) if (m := re.search(r'\.([0#?]+)', c)) else 0
    if '%' in c:
        return 'pct', dec, False
    if re.search(r'[yd]', c) or re.fullmatch(r'[\s\-./]*m+[\s\-./]*', c):
        return ('ymd' if 'y' in c and 'd' in c else 'ym' if 'y' in c else 'md'), 0, False
    if 'h' in c or 's' in c and ':' in c:
        return 'time', 0, False
    return 'num', dec if re.search('[0#]', c) else None, ',' in c


def show(v, st, old):
    """셀 값 → 보이는 글"""
    try:
        n = float(v)
    except ValueError:
        return v.strip()
    kind, dec, comma = st
    if kind in ('ymd', 'ym', 'md'):
        d = (datetime.datetime(1904, 1, 1) if old else datetime.datetime(1899, 12, 30)) + datetime.timedelta(days=n)
        return {'ymd': f'{d.year}. {d.month}. {d.day}.', 'ym': f'{d.year}년 {d.month}월', 'md': f'{d.month}월 {d.day}일'}[kind]
    if kind == 'time':
        m = round(n * 1440)
        return f'{m // 60}:{m % 60:02d}'
    if kind == 'pct':
        return f'{n * 100:.{dec}f}%'
    if dec is None:                               # 일반: 셈의 끝자리 찌꺼기만 없앤다
        return f'{round(n, 4):.10g}' if abs(n) < 1e10 else f'{n:.0f}'
    return f'{n:{"," if comma else ""}.{dec}f}'


def read_xlsx(path):
    """[(시트 이름, [[칸]])] — 숨긴 시트와 숨긴 줄은 뺀다"""
    with zipfile.ZipFile(path) as z:
        xml = lambda n: ET.fromstring(z.read(n)) if n in z.namelist() else None   # noqa: E731
        book, rel = xml('xl/workbook.xml'), xml('xl/_rels/workbook.xml.rels')
        if book is None or rel is None:
            sys.exit(f'엑셀 통합 문서가 아닙니다: {os.path.basename(path)}')
        where = {r.get('Id'): r.get('Target') for r in rel}
        ss = xml('xl/sharedStrings.xml')
        text = lambda si: ''.join(t.text or '' for r in si for t in ([r] if name_of(r) == 't' else kids(r, 't') if name_of(r) == 'r' else []))   # noqa: E731
        shared = [text(si) for si in ss] if ss is not None else []
        sty, looks = xml('xl/styles.xml'), []
        if sty is not None:
            own = {int(f.get('numFmtId')): f.get('formatCode', '') for g in kids(sty, 'numFmts') for f in g}
            for g in kids(sty, 'cellXfs'):
                for xf in g:
                    i = int(xf.get('numFmtId', 0))
                    looks.append(style_of(own[i]) if i in own else (DATES[i], 0, False) if i in DATES else ('time', 0, False) if i in TIMES
                                 else {1: ('num', 0, False), 2: ('num', 2, False), 3: ('num', 0, True), 4: ('num', 2, True), 9: ('pct', 0, False), 10: ('pct', 2, False), 37: ('num', 0, True), 38: ('num', 0, True), 39: ('num', 2, True), 40: ('num', 2, True)}.get(i, ('num', None, False)))
        old = any(p.get('date1904') in ('1', 'true') for p in kids(book, 'workbookPr'))
        out, blank = [], 0
        for g in kids(book, 'sheets'):
            for s in g:
                rid = next((v for k, v in s.attrib.items() if k.endswith('}id')), '')
                f = (where.get(rid) or '').lstrip('/')
                root = xml(f if f.startswith('xl/') else 'xl/' + f)
                if s.get('state', 'visible') != 'visible' or root is None or name_of(root) != 'worksheet':
                    continue
                rows, last = [], 0
                for r in (r for d in kids(root, 'sheetData') for r in kids(d, 'row')):
                    no, cells = int(r.get('r') or last + 1), []
                    if r.get('hidden') in ('1', 'true'):
                        last = no if no == last + 1 else last      # 숨긴 줄은 표를 끊지 않는다
                        continue
                    for c in kids(r, 'c'):
                        col = 0
                        for ch in re.match(r'[A-Z]*', c.get('r') or '').group():
                            col = col * 26 + ord(ch) - 64
                        col = col - 1 if col else len(cells)
                        if col > 60:
                            break
                        cells += [''] * (col + 1 - len(cells))
                        v, t = next((x.text or '' for x in kids(c, 'v')), ''), c.get('t', 'n')
                        if t == 's':
                            v = shared[int(v)] if v.isdigit() and int(v) < len(shared) else ''
                        elif t == 'inlineStr':
                            v = ''.join(text(i) for i in kids(c, 'is'))
                        elif t == 'b':
                            v = {'1': '예', '0': '아니오'}.get(v, v)
                        elif t == 'n' and v:
                            i = int(c.get('s') or 0)
                            v = show(v, looks[i] if i < len(looks) else ('num', None, False), old)
                        blank += bool(kids(c, 'f')) and not v
                        cells[col] = '' if t == 'e' else ' '.join(v.split())
                    if rows and no > last + 1:      # 건너뛴 줄 = 빈 줄
                        rows.append([])
                    rows.append(cells)
                    last = no
                out.append((s.get('name', ''), rows))
        if blank:
            print(f'주의: 셈식 칸 {blank}곳에 값이 저장되어 있지 않아 비웠습니다. 엑셀에서 열어 한 번 저장한 뒤 다시 주세요.', file=sys.stderr)
        return out


def read_csv(text, path):
    tab = path.lower().endswith('.tsv') or text[:2000].count('\t') > text[:2000].count(',')
    return [('', [[' '.join(c.split()) for c in r] for r in csv.reader(io.StringIO(text), delimiter='\t' if tab else ',')])]


NUM = re.compile(r'^[-△▲]?[\d,]+(?:\.\d+)?%?$')


def blocks_of(sheets):
    out, many = [], len([1 for _, r in sheets if any(any(c) for c in r)]) > 1
    for name, rows in sheets:
        name = '' if re.fullmatch(r'(?:Sheet|시트)\s*\d*', name, re.I) else name.strip()
        parts, cur = [], []
        for r in rows + [[]]:                     # 빈 줄로 나뉜 덩이마다 표 하나
            if any(r):
                cur.append(r)
            elif cur:
                parts.append(cur)
                cur = []
        for k, part in enumerate(parts):
            head, unit, note = '', '', []
            while part and sum(map(bool, part[0])) == 1 and (len(part) > 1 or len(parts) > 1):
                t = next(filter(None, part.pop(0)))
                m = re.fullmatch(r'[(（\[]?\s*단위\s*[:：]\s*([^)）\]]+?)\s*[)）\]]?', t)
                if m:
                    unit = m.group(1)
                elif not head and not NUM.match(t):
                    head = t
                else:
                    note.append(t)
            tail = []
            while len(part) > 2 and sum(map(bool, part[-1])) == 1 and part[-1][0]:      # 표 아래의 '※ 출처: …'
                tail.insert(0, part.pop()[0])
            n = max(map(len, part), default=0)
            part = [r + [''] * (n - len(r)) for r in part]
            use = [j for j in range(n) if any(r[j] for r in part)]
            part = [[r[j] for j in use] for r in part]
            title = head or (name if k == 0 or not many else '') or name
            if not part:                          # 제목만 있는 덩이
                out += [('h', 2, head)] if head else []
                out += [('p', 0, t) for t in note]
                continue
            if len(use) == 1:
                out += ([('h', 2, title)] if title else []) + [('li', 1, r[0]) for r in part]
                continue
            if unit:
                for j in range(1, len(use)):
                    if part[0][j] and not re.search(r'[(（%]', part[0][j]) and any(NUM.match(r[j]) and '%' not in r[j] for r in part[1:]):
                        part[0][j] += f'({unit})'
            if len(part) - 1 > LIMIT:
                print(f'주의: "{title or "표"}" 은(는) {len(part) - 1}줄입니다. 발표에는 요약표가 맞아 앞 {LIMIT}줄만 옮겼습니다 — 보여 줄 줄만 골라 주세요.', file=sys.stderr)
                part = part[:LIMIT + 1]
            out += ([('h', 2, title)] if title else []) + [('p', 0, t) for t in note] + [('table', 0, part)] + [('p', 0, t) for t in tail]
    return out
