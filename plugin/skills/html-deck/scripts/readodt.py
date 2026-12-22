"""개방형 문서(.odt) → draft.py 의 블록. 한글·워드·LibreOffice 에서 [다른 이름으로 저장] 한 파일을 읽는다."""
import re
import zipfile
from xml.etree import ElementTree as ET

name_of = lambda el: el.tag.rsplit('}', 1)[-1]   # noqa: E731
SKIP = ('note', 'annotation', 'annotation-end', 'tracked-changes', 'table-of-content', 'alphabetical-index', 'forms', 'sequence-decls')


def attr(el, name, default=None):
    return next((v for k, v in el.attrib.items() if k.rsplit('}', 1)[-1] == name), default)


def text_of(el):
    """문단의 글(글상자·그림·각주 속 글은 빼고)"""
    out = [el.text or '']
    for x in el:
        n = name_of(x)
        if n == 's':
            out.append(' ' * int(attr(x, 'c', 1)))
        elif n in ('tab', 'line-break'):
            out.append(' ' if n == 'tab' else '\n')
        elif n not in SKIP and n not in ('frame', 'custom-shape', 'g', 'text-box'):
            out.append(text_of(x))
        out.append(x.tail or '')
    return ''.join(out)


def cell_text(tc):
    return ' '.join(' '.join(text_of(p) for p in tc.iter() if name_of(p) in ('p', 'h')).split())


def rows_of(tbl):
    """합친 칸은 펴서: 세로로 합친 칸은 위의 글, 가로로 합친 칸은 빈칸"""
    rows, down = [], {}
    for tr in (x for x in tbl.iter() if name_of(x) == 'table-row'):
        row = []
        for tc in tr:
            n = name_of(tc)
            if n not in ('table-cell', 'covered-table-cell'):
                continue
            for _ in range(min(60, int(attr(tc, 'number-columns-repeated', 1)))):
                c = len(row)
                if n == 'table-cell':
                    row.append(cell_text(tc))
                    down[c] = (int(attr(tc, 'number-rows-spanned', 1)) - 1, row[-1])
                    for k in range(1, int(attr(tc, 'number-columns-spanned', 1))):      # 두 칸에 걸친 칸이 아래로도 이어지면 둘째 칸은 빈칸
                        down[c + k] = (down[c][0] + 1, '')
                else:
                    left, t = down.get(c, (0, ''))
                    row.append(t if left > 0 else '')
                    down[c] = (left - 1, t)
        rows.append(row)
    return rows


def read(path, save, table, head, named=lambda bits: None):
    with zipfile.ZipFile(path) as z:
        root, level, up, thick = ET.fromstring(z.read('content.xml')), {}, {}, set()
        for part in ('styles.xml', 'content.xml'):
            if part not in z.namelist():
                continue
            for st in ET.fromstring(z.read(part)).iter():
                if name_of(st) == 'style' and attr(st, 'family') == 'text' and (any(attr(q, 'font-weight') in ('bold', '700', '800', '900') for q in st) or attr(st, 'parent-style-name') in thick):
                    thick.add(attr(st, 'name'))
                if name_of(st) == 'style' and attr(st, 'family') == 'paragraph':
                    nm = re.sub(r'_20_', ' ', attr(st, 'name', ''))
                    show = attr(st, 'display-name') or nm
                    m = re.fullmatch(r'(?:heading|제목|개요|outline)\s*(\d{1,2})', show.strip(), re.I)
                    lv = attr(st, 'default-outline-level')
                    if show.lower() in ('title', '표제', '제목'):
                        level[attr(st, 'name')] = 0
                    elif m or lv and lv.isdigit():
                        level[attr(st, 'name')] = int(m.group(1)) if m else int(lv)
                    up[attr(st, 'name')] = attr(st, 'parent-style-name')

        def level_of(s):
            for _ in range(9):
                if s in level:
                    return level[s]
                s = up.get(s)
            return None

        def walk(el, depth):
            out = []
            for x in el:
                n = name_of(x)
                if n in SKIP:
                    continue
                if n in ('p', 'h'):
                    ts = [' '.join(t.split()) for t in text_of(x).split('\n')]
                    ts = [t for t in ts if t]
                    lv = int(attr(x, 'outline-level', 1)) if n == 'h' else level_of(attr(x, 'style-name'))
                    if ts and lv is not None:
                        out.append(('h', lv, head(' '.join(ts)) if lv else ' '.join(ts)))
                    elif ts and depth:
                        out.append(('li', min(depth, 2), ' '.join(ts)))
                    elif len(ts) == 1 and len(ts[0]) <= 90 and (nl := named([(x.text or '', False)] + [y for q in x for y in ((text_of(q) if name_of(q) == 'span' else ' ', attr(q, 'style-name') in thick), (q.tail or '', False))])) and nl[1] == ts[0]:
                        out.append(('lead', 0, nl))
                    else:
                        out += [('raw', 0, t) for t in ts]
                    out += inner(x)
                elif n == 'table':
                    cells = [c for c in x.iter() if name_of(c) == 'table-cell']
                    out += walk(cells[0], 0) if len(cells) == 1 else table(rows_of(x))
                elif n == 'list':
                    out += walk(x, depth + 1)
                elif n in ('frame', 'custom-shape', 'g'):
                    out += inner([x])
                else:
                    out += walk(x, depth)
            return out

        def inner(el):
            """문단에 매인 글상자와 그림"""
            out = []
            for x in el:
                n = name_of(x)
                if n in SKIP:
                    continue
                if n == 'image':
                    ref = attr(x, 'href', '')
                    f = save(ref, z.read(ref)) if ref in z.namelist() else None
                    out += [('img', 0, ('', f))] if f else []
                elif n in ('text-box', 'custom-shape'):
                    out += walk(x, 0)
                else:
                    out += inner(x)
            return out
        body = next((x for x in root.iter() if name_of(x) == 'text' and x.tag.endswith('office:1.0}text')), root)
        return walk(body, 0)
