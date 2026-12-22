"""한글 문서(.hwp 5.0 · .hwpx) → draft.py 의 블록.

두 형식을 같은 나무(문단 → 글 + 표·글상자·그림)로 읽은 뒤 한 곳에서 블록으로 바꾼다.
머리말·꼬리말·각주·숨은 설명은 본문이 아니므로 뺀다. 자동 번호와 글머리표는 글 앞에 되살린다.
.hwp 는 공개된 '한글 문서 파일 형식 5.0' 을 따른다: 복합 파일(OLE) 안의 BodyText/Section* 이 압축된 레코드 줄이다.
"""
import os
import re
import struct
import zipfile
import zlib
from xml.etree import ElementTree as ET

ROMAN = 'ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ'
MARKS = '□■◆◇○◦•●▪▸►-ㆍ·※∙'
name_of = lambda el: el.tag.rsplit('}', 1)[-1]   # noqa: E731


class NotReadable(Exception):
    """사람에게 그대로 보여 줄 까닭"""


class Doc:
    """문서 전체의 모양 정보: styles {스타일: 개요 수준} · nums {번호 모양: {수준: (갈래, 꼴)}} · bullets {글머리: 글자}"""

    def __init__(self, picture):
        self.styles, self.nums, self.bullets, self.outline, self.picture, self.count = {}, {}, {}, None, picture, {}


# ---------------------------------------------------------------- 공통: 문단 나무 → 블록
# 문단: {'t': 글, 'style': 스타일, 'head': (갈래, 모양 id, 수준), 'kids': [('table', [(줄, 칸, 세로, 가로, [문단])]) | ('box', [문단]) | ('pic', 이름)]}
def number(kind, n):
    k = (n - 1) % 14
    if kind in ('HANGUL_SYLLABLE', 8):
        return '가나다라마바사아자차카타파하'[k]
    if kind in ('HANGUL_JAMO', 10):
        return 'ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ'[k]
    if kind in ('ROMAN_CAPITAL', 'ROMAN_SMALL', 2, 3) and n <= 10:
        return ROMAN[n - 1]
    if kind in ('LATIN_CAPITAL', 'LATIN_SMALL', 4, 5) and n <= 26:
        return chr(64 + n)
    if kind in ('CIRCLED_DIGIT', 1) and n <= 20:
        return chr(0x2460 + n - 1)
    if kind in ('CIRCLED_HANGUL_SYLLABLE', 9) and n <= 14:
        return chr(0x326E + n - 1)
    return str(n)


def mark_of(p, doc):
    """자동 번호·글머리표를 글자로. 돌려줌: (글자, 번호인가)"""
    kind, ref, lv = p['head']
    if kind == 'BULLET':
        c = doc.bullets.get(ref, '○')
        return (c if c in MARKS else '○') + ' ', False
    if kind not in ('NUMBER', 'OUTLINE'):
        return '', False
    ref = doc.outline if kind == 'OUTLINE' else ref
    form, text = doc.nums.get(ref, {}).get(lv, ('DIGIT', f'^{lv + 1}.'))
    if '^' not in text:                              # 번호 자리에 □ ○ - 만 적어 둔 개요
        c = text.strip()[:1]
        return (c + ' ', False) if c and c in MARKS else ('', False)
    n = doc.count.setdefault((kind, ref), [0] * 12)
    n[lv] += 1
    n[lv + 1:] = [0] * (11 - lv)
    forms = doc.nums.get(ref, {})
    path = '.'.join(str(max(1, x)) for x in n[:lv + 1])      # ^n 은 1.2.3 꼴, ^N 은 끝에 점 하나 더
    text = text.replace('^n', path).replace('^N', path + '.')
    return re.sub(r'\^(\d+)', lambda m: number(forms.get(int(m.group(1)) - 1, (form,))[0], max(1, n[min(11, int(m.group(1)) - 1)])), text).strip() + ' ', True


def lines_of(t):
    """문단 안의 줄바꿈: 새 줄이 머리표로 시작할 때만 나누고, 모양을 맞추려고 나눈 줄은 잇는다."""
    out = []
    for x in (' '.join(x.split()) for x in t.split('\n')):
        if x and (not out or x[0] in MARKS + '①②③④⑤⑥⑦⑧⑨' or re.match(r'(?:\d{1,2}|[가-하])[.)]\s', x)):
            out.append(x)
        elif x:
            out[-1] += ' ' + x
    return out


def text_of(paras):
    return ' '.join(words(paras))


def words(paras):
    out = []
    for p in paras:
        out += p['t'].split()
        for k in p['kids']:
            out += words(k[1]) if k[0] == 'box' else [w for c in k[1] for w in words(c[4])] if k[0] == 'table' else []
    return out


def rows_of(cells):
    """합친 칸은 펴서: 세로로 합친 칸은 아래 줄에도 같은 글, 가로로 합친 칸은 빈칸."""
    grid = {}
    for r, c, down, _, paras in cells:
        for d in range(min(max(1, down), 200)):
            grid.setdefault((r + d, c), text_of(paras))
    if not grid:
        return []
    return [[grid.get((y, x), '') for x in range(max(k[1] for k in grid) + 1)] for y in range(max(k[0] for k in grid) + 1)]


def blocks_of(paras, doc, table, head):
    """table: 표 줄들 → 블록, head: 제목 앞 번호 떼기 (둘 다 draft.py 의 것)"""
    out = []
    for p in paras:
        ts = lines_of(p['t'])
        if ts:
            mark, numbered = mark_of(p, doc)
            lv = doc.styles.get(p['style'])
            if p['head'][0] == 'OUTLINE' and lv is None:
                lv = p['head'][2] + 1
            if lv and (numbered or not mark) and len(' '.join(ts)) <= 60:
                out.append(('h', lv, head(' '.join(ts))))
            else:
                if mark and ts[0][0] not in MARKS:   # 손으로 적은 머리표가 이미 있으면 그대로
                    ts[0] = mark + ts[0]
                out += [('raw', 0, x) for x in ts]
        for kind, x in p['kids']:
            if kind == 'pic':
                f = doc.picture(x)
                out += [('img', 0, ('', f))] if f else []
            elif kind == 'box':
                out += blocks_of(x, doc, table, head)
            elif len(x) == 1:                        # 한 칸짜리 표는 글을 감싼 네모
                out += blocks_of(x[0][4], doc, table, head)
            else:
                out += table(rows_of(x))
    return out


# ---------------------------------------------------------------- .hwpx
SKIP = ('header', 'footer', 'footNote', 'endNote', 'hiddenComment', 'equation')


def x_text(t):
    """글 한 토막: 줄바꿈·탭·빈칸 표시와, 그 뒤에 이어지는 글까지. 변경 추적으로 지운 글은 뺀다."""
    out, gone = [t.text or ''], False
    for x in t:
        n = name_of(x)
        gone = n == 'deleteBegin' or gone and n != 'deleteEnd'
        out.append({'lineBreak': '\n', 'tab': ' ', 'nbSpace': ' ', 'fwSpace': ' ', 'hyphen': '-'}.get(n, ''))
        out.append('' if gone else x.tail or '')
    return ''.join(out)


def x_paras(el, heads):
    """el 바로 아래(다른 문단 속은 말고)의 문단들"""
    out = []
    for ch in el:
        n = name_of(ch)
        if n == 'p':
            p = {'t': '', 'style': ch.get('styleIDRef'), 'head': heads.get(ch.get('paraPrIDRef'), ('NONE', None, 0)), 'kids': []}
            x_inside(ch, p, heads)
            out.append(p)
        elif n == 'tbl':
            p = {'t': '', 'style': None, 'head': ('NONE', None, 0), 'kids': []}
            x_inside([ch], p, heads)
            out.append(p)
        elif n not in SKIP:
            out += x_paras(ch, heads)
    return out


def x_inside(el, p, heads):
    for ch in el:
        n = name_of(ch)
        if n in SKIP:
            continue
        if n == 't':
            p['t'] += x_text(ch)
        elif n == 'tbl':
            cells = []
            for r, tr in enumerate(x for x in ch if name_of(x) == 'tr'):
                for k, tc in enumerate(x for x in tr if name_of(x) == 'tc'):
                    at, sp = (next((x for x in tc if name_of(x) == q), None) for q in ('cellAddr', 'cellSpan'))
                    got = lambda e, a, d: int(e.get(a, d)) if e is not None else d   # noqa: E731
                    ps = x_paras(tc, heads)
                    if not ps:                       # 문단 없이 글만 든 칸
                        ps = [{'t': ' '.join(x_text(t) for t in tc.iter() if name_of(t) == 't'), 'style': None, 'head': ('NONE', None, 0), 'kids': []}]
                    cells.append((got(at, 'rowAddr', r), got(at, 'colAddr', k), got(sp, 'rowSpan', 1), got(sp, 'colSpan', 1), ps))
            p['kids'].append(('table', cells))
        elif n == 'pic':
            ref = next((i.get('binaryItemIDRef') for i in ch.iter() if i.get('binaryItemIDRef')), None)
            p['kids'] += [('pic', ref)] if ref else []
        elif n == 'drawText':
            p['kids'].append(('box', x_paras(ch, heads)))
        elif n == 'textart' and ch.get('text'):      # 글맵시
            p['kids'].append(('box', [{'t': ch.get('text'), 'style': None, 'head': ('NONE', None, 0), 'kids': []}]))
        elif n != 'caption':
            x_inside(ch, p, heads)


def read_hwpx(z, save):
    names = z.namelist()
    bins, heads = {}, {}
    doc = Doc(lambda ref: save(bins.get(ref, '')))
    for n in names:
        if n == 'Contents/header.xml':
            for x in ET.fromstring(z.read(n)).iter():
                k = name_of(x)
                if k == 'style':
                    m = re.fullmatch(r'(?:개요|제목|outline|heading)\s*(\d{1,2})', (x.get('name') or x.get('engName') or '').strip(), re.I)
                    if m:
                        doc.styles[x.get('id')] = int(m.group(1))
                elif k == 'numbering':
                    doc.nums[x.get('id')] = {int(h.get('level', 1)) - 1: (h.get('numFormat', 'DIGIT'), h.text or '') for h in x.iter() if name_of(h) == 'paraHead'}
                elif k == 'bullet':
                    doc.bullets[x.get('id')] = x.get('char', '')
                elif k == 'paraPr':
                    h = next((h for h in x.iter() if name_of(h) == 'heading'), None)
                    if h is not None:
                        heads[x.get('id')] = (h.get('type', 'NONE'), h.get('idRef'), int(h.get('level', 0)))
        elif n == 'Contents/content.hpf':
            for it in ET.fromstring(z.read(n)).iter():
                if name_of(it) == 'item' and (it.get('media-type') or '').startswith('image'):
                    h = it.get('href') or ''
                    bins[it.get('id')] = h if h in names else 'Contents/' + h
    out = []
    for n in sorted((n for n in names if re.fullmatch(r'Contents/section\d+\.xml', n)), key=lambda n: int(re.search(r'\d+', n).group())):
        root = ET.fromstring(z.read(n))
        sec = next((x.get('outlineShapeIDRef') for x in root.iter() if name_of(x) == 'secPr'), None)
        doc.outline = sec or doc.outline
        out.append((x_paras(root, heads), doc.outline))
    return doc, out


# ---------------------------------------------------------------- .hwp 5.0
class Ole:
    """복합 파일(OLE/CFB) 읽기: 이름 → 내용"""

    def __init__(self, data):
        if data[:8] != b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1':
            raise ValueError('OLE 가 아님')
        self.d, u32 = data, lambda o: struct.unpack_from('<I', data, o)[0]
        self.size, mini = 1 << struct.unpack_from('<H', data, 30)[0], 1 << struct.unpack_from('<H', data, 32)[0]
        difat, nxt = list(struct.unpack_from('<109I', data, 76)), u32(68)
        n = self.size // 4
        while nxt < 0xFFFFFFFA and len(difat) < 200000:
            part = struct.unpack_from(f'<{n}I', data, self.at(nxt))
            difat, nxt = difat + list(part[:-1]), part[-1]
        self.fat = [v for s in difat if s < 0xFFFFFFFA for v in struct.unpack_from(f'<{n}I', data, self.at(s))]
        small = self.chain(u32(60))
        self.minifat = struct.unpack(f'<{len(small) // 4}I', small[:len(small) // 4 * 4])
        tree, dirs = [], self.chain(u32(48))
        for o in range(0, len(dirs) - 127, 128):
            k = struct.unpack_from('<H', dirs, o + 64)[0]
            left, right, child = struct.unpack_from('<3I', dirs, o + 68)
            start, size = struct.unpack_from('<IQ', dirs, o + 116)
            tree.append((dirs[o:o + max(0, k - 2)].decode('utf-16-le', 'replace'), dirs[o + 66], left, right, child, start, size & 0xFFFFFFFF))
        root, self.files = self.chain(tree[0][5]), {}
        todo, seen = [(tree[0][4], '')], set()
        while todo:
            i, up = todo.pop()
            if i >= len(tree) or i in seen:
                continue
            seen.add(i)
            nm, kind, left, right, child, start, size = tree[i]
            todo += [(left, up), (right, up)] + ([(child, f'{up}{nm}/')] if kind == 1 else [])
            if kind == 2:
                self.files[up + nm] = (start, size, root if size < u32(56) else None, mini)

    def at(self, sector):
        return (sector + 1) * self.size

    def chain(self, s):
        out, seen = [], 0
        while s < 0xFFFFFFFA and seen <= len(self.fat):
            out.append(self.d[self.at(s):self.at(s) + self.size])
            s, seen = self.fat[s], seen + 1
        return b''.join(out)

    def read(self, name):
        s, size, root, mini = self.files[name]
        if root is None:
            return self.chain(s)[:size]
        out, seen = [], 0
        while s < 0xFFFFFFFA and seen <= len(self.minifat):
            out.append(root[s * mini:(s + 1) * mini])
            s, seen = self.minifat[s], seen + 1
        return b''.join(out)[:size]


def records(data):
    """레코드 줄 → [(꼬리표, 수준, 내용)]"""
    out, o = [], 0
    while o + 4 <= len(data):
        h = struct.unpack_from('<I', data, o)[0]
        o, size = o + 4, h >> 20
        if size == 0xFFF:
            size, o = struct.unpack_from('<I', data, o)[0], o + 4
        out.append((h & 0x3FF, h >> 10 & 0x3FF, data[o:o + size]))
        o += size
    return out


def nest(recs):
    """수준을 보고 나무로: [꼬리표, 내용, [아래 레코드…]]"""
    root = [None, b'', []]
    path = [root]
    for tag, lv, d in recs:
        node = [tag, d, []]
        del path[lv + 1:]
        path[-1][2].append(node)
        path.append(node)
    return root[2]


PARA, TEXT, CTRL, LIST, TABLE, PICTURE = 66, 67, 71, 72, 77, 85
wide = lambda d, o: (d[o + 2:o + 2 + 2 * struct.unpack_from('<H', d, o)[0]].decode('utf-16-le', 'replace'), o + 2 + 2 * struct.unpack_from('<H', d, o)[0])   # noqa: E731


def h_text(d):
    """글 레코드: 0~31 은 제어 글자. 10·13·0·24~31 만 한 자리, 나머지는 여덟 자리를 차지한다."""
    out, v, i = [], struct.unpack(f'<{len(d) // 2}H', d[:len(d) // 2 * 2]), 0
    while i < len(v):
        c = v[i]
        if c > 31:
            j = i
            while j < len(v) and v[j] > 31:
                j += 1
            out.append(d[i * 2:j * 2].decode('utf-16-le', 'ignore'))
            i = j
            continue
        out.append({10: '\n', 9: ' ', 24: '-', 30: ' ', 31: ' '}.get(c, ''))
        i += 1 if c in (0, 10, 13) or c >= 24 else 8
    return ''.join(out)


def h_paras(nodes, heads):
    out = []
    for tag, d, kids in nodes:
        if tag != PARA:
            continue
        shape, style = struct.unpack_from('<HB', d, 8)
        p = {'t': ''.join(h_text(k[1]) for k in kids if k[0] == TEXT), 'style': style, 'head': heads.get(shape, ('NONE', None, 0)), 'kids': []}
        for k in kids:
            if k[0] == CTRL:
                p['kids'] += h_ctrl(k, heads)
        out.append(p)
    return out


def split_lists(nodes):
    """[문단 묶음 머리, 문단, 문단, 머리, 문단 …] → [(머리 내용, [문단…])]"""
    out = []
    for n in nodes:
        if n[0] == LIST:
            out.append((n[1], []))
        elif n[0] == PARA and out:
            out[-1][1].append(n)
    return out


def h_ctrl(node, heads):
    kind = node[1][3::-1].decode('latin-1')
    if kind == 'tbl ':
        k = next((i for i, x in enumerate(node[2]) if x[0] == TABLE), None)
        if k is None:
            return []
        lists = split_lists(node[2][k + 1:])         # 표 앞의 묶음은 캡션
        rows, cols = struct.unpack_from('<2H', node[2][k][1], 4)
        fits = lambda o: all(c < cols and r < rows and 0 < w <= cols and 0 < h <= rows for c, r, w, h in (struct.unpack_from('<4H', d, o) for d, _ in lists))   # noqa: E731
        o = next((o for o in (8, 6) if fits(o)), None)      # 묶음 머리는 규격서에 6바이트, 실제 파일은 8바이트
        if o is None:
            raise ValueError('셀 자리')
        cells = []
        for d, ps in lists:
            c, r, wide_, down = struct.unpack_from('<4H', d, o)
            cells.append((r, c, down, wide_, h_paras(ps, heads)))
        return [('table', cells)] if cells else []
    if kind != 'gso ':                               # 머리말·꼬리말·각주·미주·숨은 설명·수식 …
        return []
    out, todo = [], [x for x in node[2] if x[0] not in (LIST, PARA)]      # 바로 아래의 묶음은 캡션
    while todo:
        n = todo.pop(0)
        if n[0] == PICTURE and len(n[1]) >= 73:
            out.append(('pic', struct.unpack_from('<H', n[1], 71)[0]))
        out += [('box', h_paras(ps, heads)) for _, ps in split_lists(n[2])]
        todo = [x for x in n[2] if x[0] not in (LIST, PARA)] + todo
    return out


def h_docinfo(recs, doc):
    """글 모양 정보: 스타일의 개요 수준, 번호·글머리 모양, 문단 모양의 머리 갈래, 그림 이름"""
    shapes, bins = [], []
    n_num = n_bul = n_style = 0
    for tag, _, d in recs:
        if tag == 18:                                # 그림
            kind, o = struct.unpack_from('<H', d)[0] & 15, 2
            if kind == 1 and len(d) >= 6:
                bid = struct.unpack_from('<H', d, o)[0]
                bins.append(f'BinData/BIN{bid:04X}.{wide(d, o + 2)[0]}')
            else:
                bins.append('')
        elif tag == 23:                              # 번호 모양: 수준마다 속성 12바이트 + 꼴
            n_num, o, lv = n_num + 1, 0, {}
            for k in range(7):
                if o + 14 > len(d):
                    break
                form = struct.unpack_from('<I', d, o)[0] >> 5 & 15
                text, o = wide(d, o + 12)
                lv[k] = (form, text)
            doc.nums[n_num] = lv
        elif tag == 24:                              # 글머리표
            n_bul += 1
            doc.bullets[n_bul] = d[12:14].decode('utf-16-le', 'ignore')
        elif tag == 25:                              # 문단 모양
            attr = struct.unpack_from('<I', d)[0]
            shapes.append((('NONE', 'OUTLINE', 'NUMBER', 'BULLET')[attr >> 23 & 3], struct.unpack_from('<H', d, 30)[0] if len(d) >= 32 else 0, attr >> 25 & 7))
        elif tag == 26:                              # 스타일
            a, o = wide(d, 0)
            b = wide(d, o)[0]
            m = re.fullmatch(r'(?:개요|제목|outline|heading)\s*(\d{1,2})', (a or b).strip(), re.I)
            if m:
                doc.styles[n_style] = int(m.group(1))
            n_style += 1
    return dict(enumerate(shapes)), bins


def read_hwp(path, save):
    with open(path, 'rb') as f:
        data = f.read()
    if data[:17] == b'HWP Document File' or data[:4] == b'HWP ':
        raise NotReadable('한글 3.0 이하의 옛 문서입니다')
    try:
        ole = Ole(data)
        info = ole.read('FileHeader')
        if info[:17] != b'HWP Document File':
            raise ValueError('한글 문서가 아님')
        flags = struct.unpack_from('<I', info, 36)[0]
        if flags & 2:
            raise NotReadable('암호가 걸린 문서입니다')
        if flags & 4:
            raise NotReadable('배포용(읽기 전용) 문서입니다')
        if flags & (1 << 4 | 1 << 8 | 1 << 10):
            raise NotReadable('보안(DRM·인증서)이 걸린 문서입니다')
        get = (lambda n: zlib.decompressobj(-15).decompress(ole.read(n))) if flags & 1 else ole.read
        doc = Doc(None)
        heads, bins = h_docinfo(records(get('DocInfo')), doc)

        def picture(i):
            n = bins[i - 1] if 0 < i <= len(bins) else ''
            n = next((x for x in ole.files if x.lower() == n.lower()), '')
            if not n:
                return None
            raw = ole.read(n)
            try:
                return save(n, zlib.decompressobj(-15).decompress(raw))
            except zlib.error:                       # 압축하지 않고 담은 그림
                return save(n, raw)
        doc.picture, out = picture, []
        for n in sorted((n for n in ole.files if re.fullmatch(r'BodyText/Section\d+', n)), key=lambda n: int(re.search(r'\d+$', n).group())):
            tree = nest(records(get(n)))
            sec = next((k[1] for p in tree if p[0] == PARA for k in p[2] if k[0] == CTRL and k[1][:4] == b'dces' and len(k[1]) >= 20), None)
            doc.outline = struct.unpack_from('<H', sec, 18)[0] if sec else doc.outline
            out.append((h_paras(tree, heads), doc.outline))
    except (ValueError, IndexError, KeyError, struct.error, zlib.error, RecursionError) as e:
        raise NotReadable('파일 짜임을 알아보지 못했습니다') from e
    if not any(words(ps) for ps, _ in out):
        raise NotReadable('글이 들어 있지 않습니다')
    return doc, out


def read(path, save, table, head):
    """save(이름, 내용) → 꺼낸 그림 경로 또는 None"""
    if os.path.splitext(path)[1].lower() == '.hwp':
        doc, parts = read_hwp(path, save)
        return [b for ps, sec in parts for b in part(ps, sec, doc, table, head)]
    with zipfile.ZipFile(path) as z:
        doc, parts = read_hwpx(z, lambda n: save(n, z.read(n)) if n in z.namelist() else None)
        return [b for ps, sec in parts for b in part(ps, sec, doc, table, head)]


def part(paras, outline, doc, table, head):
    doc.outline = outline
    return blocks_of(paras, doc, table, head)
