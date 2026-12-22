"""PDF → draft.py 의 블록. 글자 자리(pdftotext -bbox-layout)를 보고 제목·목록·표·문단을 되살린다.

한글·워드에서 PDF 로 저장한 문서와 슬라이드 PDF(가로 쪽)를 다룬다. 차트 그림의 값과 사진은 읽지 못한다.
"""
import html
import re
import statistics as st
import subprocess
import sys

MARK = re.compile(r'^(?:[\uf000-\uf0ff•●○◦▪▸►■□◆◇※∙·ㆍo*–-]|\(?\d{1,2}[.)]|\d{1,2}(?:\.\d{1,2})+\.?|[가-하][.)]|[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ][.]?|[①-⑳])$')
DOT = re.compile(r'^[\uf000-\uf0ff•●▪▸►∙o*–-]\s+')
SENT_END = re.compile(r'[.!?다요]$')
UNITS = r'(?:년|월|일|시|분|초|개|곳|명|건|회|차|번|점|원|억|만|천|백|조|대|동|층|단계|가지|주|배|위|쪽|장|세|인|학년|학기|학급|강|분기|퍼센트|여|팀|편|부|도|박)'
# 줄 첫머리에 홀로 설 수 없는 말 — 낱말 가운데에서 줄이 바뀐 것
TAIL = re.compile(r'^(?:을|를|은|는|의|에|에는|에도|에서|에서는|으로는|이지만|이며|이고|이라는|이라고|처럼|마다|에게|으로|까지|부터|니다|습니다|합니다|입니다|됩니다|했다|한다|된다|였다|었다|하고|하며|하여|하는|되어|되는)(?=[\s.,!?)]|$)')


def words_of(path):
    """쪽마다 (너비, 높이, [낱말])"""
    try:
        raw = subprocess.run(['pdftotext', '-bbox-layout', path, '-'], capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    except OSError:
        sys.exit('PDF 를 읽으려면 pdftotext(poppler) 가 필요합니다. 글을 .txt 로 옮겨 주셔도 됩니다.')
    except subprocess.CalledProcessError as e:
        why = '암호가 걸린 PDF 입니다. 암호를 풀어 다시 저장해 주세요.' if b'assword' in e.stderr else '손상되었거나 PDF 가 아닙니다.'
        sys.exit(f'PDF 를 읽지 못했습니다: {path} — {why}')
    pages = []
    for m in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', raw, re.S):
        ws = []
        for w in re.finditer(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>', m.group(3), re.S):
            x0, y0, x1, y1 = map(float, w.groups()[:4])
            t = html.unescape(w.group(5)).strip()
            if t and y1 > y0 and x1 > x0:
                ws.append((x0, y0, x1, y1, t))
        pages.append((float(m.group(1)), float(m.group(2)), ws))
    return pages


def looks_of(path, pages):
    """쪽마다 글 토막의 꾸밈 [(x0, x1, 가운데 y, 크기, 굵게, 색, 글)] — 제목을 알아보는 데 쓴다. 못 얻으면 빈 목록."""
    try:
        raw = subprocess.run(['pdftohtml', '-xml', '-i', '-zoom', '6', '-stdout', path], capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    except (OSError, subprocess.CalledProcessError):
        return [[] for _ in pages]
    font, out = {}, []
    for m in re.finditer(r'<page [^>]*?width="(\d+)"[^>]*>(.*?)</page>', raw, re.S):
        z = float(m.group(1)) / pages[len(out)][0] if len(out) < len(pages) else 1
        for f in re.finditer(r'<fontspec id="(\d+)" size="(-?\d+)" family="([^"]*)" color="([^"]*)"', m.group(2)):
            font[f.group(1)] = (int(f.group(2)) / z, bool(re.search('bold|black|heavy|견고딕|헤드라인', f.group(3), re.I)), f.group(4))
        got = []
        for t in re.finditer(r'<text top="(-?\d+)" left="(-?\d+)" width="(-?\d+)" height="(\d+)" font="(\d+)">(.*?)</text>', m.group(2), re.S):
            y, x, w, h = (int(v) / z for v in t.groups()[:4])
            size, bold, color = font.get(t.group(5), (0, False, ''))
            got.append((x, x + w, y + h / 2, size, bold or '<b>' in t.group(6), color, html.unescape(re.sub('<[^>]+>', '', t.group(6)))))
        out.append(got)
    return out + [[] for _ in pages[len(out):]]


class Line:
    """한 줄. segs = 넓게 벌어진 자리에서 나눈 토막 [(x0, x1, 글)]"""

    def __init__(self, ws, page):
        ws = sorted(ws)
        self.page, self.h, self.ws = page, max(w[3] - w[1] for w in ws), ws
        wide = [(w[2] - w[0]) / len(w[4]) for w in ws if re.fullmatch('[가-힣]+', w[4])]
        thick = lambda t: sum(1 if c >= '가' else .3 if c in ' .,:;~()|!' else .57 for c in t)   # noqa: E731
        thin = [(w[2] - w[0]) / thick(w[4]) for w in ws if len(w[4]) > 1]
        em = st.median(wide or thin) if wide or thin else self.h / 1.3      # 한글 한 글자의 너비
        self.h = min(self.h, em * 1.6)            # 브라우저가 만든 PDF 는 글자 높이를 두 배로 적기도 한다
        self.y = st.median((w[1] + w[3]) / 2 for w in ws)
        self.segs = []
        for x0, _, x1, _, t in ws:
            if self.segs:
                a, b, s = self.segs[-1]
                gap = x0 - b
                if gap <= self.h * (1.05 if self.h < 34 else .42) or len(self.segs) == 1 and MARK.match(s) and gap < self.h * 3:
                    self.segs[-1] = (a, x1, s + ('' if stuck(s[-1:] + t[:1], gap / em) else ' ') + t)
                    continue
            self.segs.append((x0, x1, t))
        self.segs = [(a, b, neat(t)) for a, b, t in self.segs]
        self.x0, self.x1 = self.segs[0][0], self.segs[-1][1]
        self.first_w = ws[0][2] - ws[0][0]
        self.size, self.bold, self.color, self.trail = self.h / 1.3, False, '', None
        self.lead = ''                            # 줄 앞의 굵은 이름 ('가구 수리 낡은 의자를 …')
        self.edge = 0                             # 두 단일 때 그 단의 오른쪽 끝

    def dress(self, looks):
        mine = [t for t in looks if abs(t[2] - self.y) < self.h * .35 and t[1] > self.x0 - 2 and t[0] < self.x1 + 2]
        full = sum(len(t[6].strip()) for t in mine)
        if not full:
            return
        top = lambda i: max({t[i] for t in mine}, key=lambda v: sum(len(t[6].strip()) for t in mine if t[i] == v))   # noqa: E731
        self.size, self.color = top(3) or self.size, top(5)
        self.bold = sum(len(t[6].strip()) for t in mine if t[4]) > full * .6
        self.trail = max(mine, key=lambda t: t[1])[6].endswith(' ')
        row = [t for t in sorted(mine) if t[6].strip()]
        k = next((i for i, t in enumerate(row) if not t[4]), len(row))
        name, text = ' '.join(''.join(t[6] for t in row[:k]).split()), self.text
        if 0 < k < len(row) and not any(t[4] for t in row[k:]) and 2 <= len(name) <= 16 and not re.search('[:：]', name) and text.startswith(name + ' ') and len(text) - len(name) > 3:
            self.lead = name

    @property
    def text(self):
        return ' '.join(s[2] for s in self.segs)


def stuck(pair, gap):
    """두 낱말 토막이 원래 붙은 글인지. 문서 편집기는 한글과 숫자가 맞닿은 곳에 띄어쓰기보다 좁은 틈(글자 너비의 0.2쯤)을 저절로 넣는다"""
    if re.match('[A-Za-z0-9][가-힣]', pair):
        return gap < .24
    return .195 <= gap <= .235 if re.match('[가-힣][A-Za-z0-9]', pair) else gap < .08


def neat(t):
    """한글과 숫자 사이를 벌려 놓는 문서(워드·리브레오피스)의 '14 곳' → '14곳'"""
    t = re.sub(r'(?<!:\d\d)(?<=\d) (?=' + UNITS + r'(?![가-힣]{3}))', '', t)
    return re.sub(r'(?<=\d) (?=[%℃])', '', t).strip()


def rules_of(path, no):
    """no 쪽에 그은 가로줄 [(y, x0, x1)]·세로줄 [(x, y0, y1)]. 얇게 칠한 네모도 줄로 본다."""
    try:
        svg = subprocess.run(['pdftocairo', '-svg', '-f', str(no), '-l', str(no), path, '-'], capture_output=True, check=True, timeout=30).stdout.decode('utf-8', 'replace')
    except (OSError, subprocess.SubprocessError):
        return [], []
    hs, vs = [], []
    for tag in re.findall(r'<path [^>]*>', re.sub(r'<defs>.*?</defs>', '', svg, flags=re.S)):
        d = re.search(r' d="([^"]*)"', tag)
        if not d or len(d.group(1)) > 20000 or ' C ' in d.group(1):
            continue
        m = re.search(r'matrix\(([^)]*)\)', tag)
        a, b, c, e, f, g = map(float, m.group(1).split(',')) if m else (1, 0, 0, 1, 0, 0)
        for sub in d.group(1).split('M ')[1:]:
            v = [float(x) for x in re.findall(r'-?[\d.]+', sub)]
            pt = [(a * x + c * y + f, b * x + e * y + g) for x, y in zip(v[::2], v[1::2])]
            if len(pt) < 2:
                continue
            xs, ys = [q[0] for q in pt], [q[1] for q in pt]
            w, h = max(xs) - min(xs), max(ys) - min(ys)
            if 'fill="none"' not in tag:
                if h < 2.5 < w:
                    hs.append(((min(ys) + max(ys)) / 2, min(xs), max(xs)))
                elif w < 2.5 < h:
                    vs.append(((min(xs) + max(xs)) / 2, min(ys), max(ys)))
                continue
            for (x0, y0), (x1, y1) in zip(pt, pt[1:] + ([pt[0]] if 'Z' in sub else [])):
                if abs(y0 - y1) < .8 < abs(x0 - x1):
                    hs.append((y0, min(x0, x1), max(x0, x1)))
                elif abs(x0 - x1) < .8 < abs(y0 - y1):
                    vs.append((x0, min(y0, y1), max(y0, y1)))
    return hs, vs


def snap(vals, tol=2.5):
    """가까운 값끼리 묶어 하나로"""
    out = []
    for v in sorted(vals):
        if out and v - out[-1][-1] <= tol:
            out[-1].append(v)
        else:
            out.append([v])
    return [sum(g) / len(g) for g in out]


def grids(hs, vs, words):
    """줄로 그린 표들 → ([(y, x0, x1, 행들)], 남은 낱말). 합친 칸은 가로로는 빈칸, 세로로는 위의 글을 되풀이한다(docx 와 같게)."""
    if len(vs) > 1500 or len(hs) > 1500 or not hs or not vs:
        return [], words
    # 맞닿은 줄끼리 한 무리
    segs = [('h', *h) for h in hs] + [('v', *v) for v in vs]
    box = [(s[2], s[1], s[3], s[1]) if s[0] == 'h' else (s[1], s[2], s[1], s[3]) for s in segs]
    top = list(range(len(segs)))
    def root(i):
        while top[i] != i:
            top[i] = top[top[i]]
            i = top[i]
        return i
    for i in range(len(segs)):
        for j in range(i):
            if box[i][0] <= box[j][2] + 2 and box[j][0] <= box[i][2] + 2 and box[i][1] <= box[j][3] + 2 and box[j][1] <= box[i][3] + 2:
                top[root(i)] = root(j)
    out = []
    for g in {root(i) for i in range(len(segs))}:
        H = [s[1:] for i, s in enumerate(segs) if root(i) == g and s[0] == 'h']
        V = [s[1:] for i, s in enumerate(segs) if root(i) == g and s[0] == 'v']
        if not H or not V:
            continue
        xs = snap([v[0] for v in V] + [min(h[1] for h in H), max(h[2] for h in H)])      # 양옆 테두리가 없는 표
        ys = snap([h[0] for h in H] + [min(v[1] for v in V), max(v[2] for v in V)])
        nr, nc = len(ys) - 1, len(xs) - 1
        if nr < 1 or nc < 1 or nr * nc < 2 or nr * nc > 2000:
            continue
        cover = lambda parts, a, b: sum(max(0, min(b, q) - max(a, p)) for p, q in parts) > (b - a) * .5   # noqa: E731
        wall = lambda r, c: cover([(v[1], v[2]) for v in V if abs(v[0] - xs[c + 1]) < 2.6], ys[r], ys[r + 1])   # noqa: E731
        floor = lambda r, c: cover([(h[1], h[2]) for h in H if abs(h[0] - ys[r + 1]) < 2.6], xs[c], xs[c + 1])   # noqa: E731
        home = {(r, c): (r, c) for r in range(nr) for c in range(nc)}
        for r in range(nr):
            for c in range(nc):
                if c + 1 < nc and not wall(r, c):
                    home[r, c + 1] = home[r, c]
                if r + 1 < nr and not floor(r, c):
                    home[r + 1, c] = home[r, c]
        put, left = {}, []
        for w in words:
            x, y = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
            c, r = sum(x > v for v in xs) - 1, sum(y > v for v in ys) - 1
            if 0 <= r < nr and 0 <= c < nc:
                put.setdefault(home[r, c], []).append(w)
            else:
                left.append(w)
        cells = {}
        for k, ws in put.items():
            for l in rows_of(ws):
                t = Line(l, 0).text
                cells[k] = (cells[k] + t if re.fullmatch('[가-힣]', cells[k]) and re.fullmatch('[가-힣]', t) else neat(join(cells[k], t))) if k in cells else t      # 좁은 칸에서 꺾인 '노/선'
        rows = [[cells.get(home[r, c], '') if home[r, c][1] == c or home[r, c][0] == r and home[r, c] == (r, c) else '' for c in range(nc)] for r in range(nr)]
        rows = [r for r in rows if any(r)]
        used = [i for i in range(nc) if any(r[i] for r in rows)]
        rows = [[r[i] for i in used] for r in rows]
        if len(used) * len(rows) < 2 or sum(bool(c) for r in rows for c in r) < len(rows) * len(used) * .4:
            continue
        words = left
        out.append(((ys[0] + ys[-1]) / 2, xs[0], xs[-1], rows))
    return out, words


def rows_of(ws):
    """낱말들을 줄로 묶는다"""
    rows = []
    for w in sorted(ws, key=lambda w: (w[1] + w[3]) / 2):
        c, h = (w[1] + w[3]) / 2, w[3] - w[1]
        r = next((r for r in rows[-3:] if abs(r[0] - c) < min(h, r[1]) * .32), None)
        if r:
            r[2].append(w)
        else:
            rows.append([c, h, [w]])
    return [sorted(r[2]) for r in rows]


class Ruled:
    """줄로 그린 표 하나가 차지한 자리"""
    segs, text, ws, h, size, bold, color, trail = (), '', (), 12, 0, False, '', None

    def __init__(self, page, y, x0, x1, rows):
        self.page, self.y, self.x0, self.x1, self.rows = page, y, x0, x1, rows

    def dress(self, looks):
        pass


def two_columns(ws, width, no):
    """두 단으로 짠 쪽 → 왼 단을 다 읽고 오른 단. 두 단이 아니면 None"""
    best = None
    for g in range(int(width * .42), int(width * .58), 3):
        n = sum(w[0] < g + 3 and w[2] > g - 3 for w in ws)
        if best is None or n < best[0]:
            best = (n, g)
    g = best[1]
    cut = sorted((w[1] + w[3]) / 2 for w in ws if w[0] < g + 3 and w[2] > g - 3)
    if len(ws) < 60 or len(cut) > len(ws) * .3:
        return None
    band, prose = {}, False
    for w in ws:                                  # 가운데를 가로지르는 줄(제목·표)로 나뉜 토막
        y = (w[1] + w[3]) / 2
        h = (w[3] - w[1]) * .4
        k = next((i for i, c in enumerate(cut) if y < c + h), len(cut))
        cross = any(abs(y - c) <= h for c in cut)
        band.setdefault((k, not cross), []).append(w)
    out = []
    for (k, free), part in sorted(band.items(), key=lambda t: min(w[1] for w in t[1])):
        sides = [rows_of([w for w in part if w[2] <= g + 3]), rows_of([w for w in part if w[0] >= g - 3])]
        if free and all(len(r) >= 4 and st.mean(sum(len(w[4]) for w in l) for l in r) > 11 for r in sides):
            prose, sides, after = True, [[Line(l, no) for l in r] for r in sides], []
            for ls, other in (sides, sides[::-1]):      # 두 단이 끝난 아래에 한 줄로 놓인 제목
                while len(ls) > 4 and ls[-1].y > other[-1].y + ls[-1].h * 1.4 and ls[-1].y - ls[-2].y > ls[-2].h * 1.6:
                    after.insert(0, ls.pop())
            for ls in sides:
                edge = max(l.x1 for l in ls)
                for l in ls:
                    l.edge = edge
                out += ls
            out += after
        else:
            out += [Line(r, no) for r in rows_of(part)]
    return out if prose else None


def lines_of(pages, tables=None):
    out = []
    for no, (w, h, ws) in enumerate(pages):
        two = two_columns(ws, w, no) if ws and h > w else None
        if two:
            for t in (tables or {}).get(no, []):
                t = Ruled(no, *t)
                two.insert(next((i for i, l in enumerate(two) if l.y > t.y and l.x1 > t.x0 and l.x0 < t.x1), len(two)), t)
            out.append(two)
            continue
        out.append(sorted([Line(r, no) for r in rows_of(ws)] + [Ruled(no, *t) for t in (tables or {}).get(no, [])], key=lambda l: l.y))
    return out


def drop_margins(lines, pages):
    """쪽 번호와 되풀이되는 머리말·꼬리말을 뺀다."""
    key = lambda t: re.sub(r'\d+', '#', t)   # noqa: E731
    edge = lambda l: l.y < pages[l.page][1] * .1 or l.y > pages[l.page][1] * .9   # noqa: E731
    seen = {}
    for p in lines:
        for t in {key(l.text) for l in p if edge(l)}:
            seen[t] = seen.get(t, 0) + 1
    num = re.compile(r'^[-–—<\[ ]*(?:\d{1,3}|[ivx]{1,4})\s*(?:/\s*\d{1,3})?[-–—>\] ]*$')
    return [[l for l in p if not (edge(l) and (num.match(l.text) or seen[key(l.text)] >= 3))] for p in lines]


def table_at(ls, k):
    """k 번째 줄부터 이어지는 표 → (줄 수, 행들) 또는 None"""
    if isinstance(ls[k], Ruled):
        return 1, ls[k].rows
    pre = []
    if len(ls[k].segs) < 2:                       # 좁은 머리 줄은 한 토막으로 보인다: 바로 아래에서 표가 시작하는지 본다
        m = next((m for m in range(k + 1, min(k + 4, len(ls))) if len(ls[m].segs) > 1), None)
        if m is None or any(isinstance(l, Ruled) for l in ls[k:m]) or any(MARK.match(l.text.split(' ')[0]) or SENT_END.search(l.text) or len(l.text) > 40 or not .8 < l.h / ls[m].h < 1.25 for l in ls[k:m]) or any(b.y - a.y > b.h * 2.6 for a, b in zip(ls[k:m], ls[k + 1:m + 1])):
            return None
        pre, k = ls[k:m], m
    run, j = [ls[k]], k + 1
    while j < len(ls):
        a, b = run[-1], ls[j]
        step = b.y - a.y
        if isinstance(b, Ruled) or step > b.h * 3.6 or not .7 < b.h / ls[k].h < 1.45:
            break
        full = max(run, key=lambda l: len(l.segs))
        alone = len(b.segs) == 1 and (step < b.h * .85 and b.x1 - b.x0 < (full.x1 - full.x0) * .8 or b.x0 >= full.segs[1][0] - b.h and step < b.h * 1.7)
        if len(b.segs) < 2 and not alone:
            break
        run.append(b)
        j += 1
    many = [l for l in run if len(l.segs) > 1]
    if len(many) < 2:
        return None
    n = st.mode([len(l.segs) for l in many if len(l.segs) == max(len(x.segs) for x in many)])
    cols = [[min(s[0] for s in c), max(s[1] for s in c)] for c in zip(*[l.segs for l in many if len(l.segs) == n])]
    if any(a[1] > b[0] for a, b in zip(cols, cols[1:])):
        return None
    if pre:
        if not all(l.x0 > cols[0][0] - l.h and l.x1 < cols[-1][1] + l.h * 2 for l in pre) or not any(l.x0 >= cols[1][0] - l.h * 1.5 or l.x1 >= cols[1][0] for l in pre):
            return None
        run = pre + run
    edge = [(a[1] + b[0]) / 2 for a, b in zip(cols, cols[1:])]
    for l in run:                                 # 칸 사이가 좁아 붙어 버린 줄은 낱말 자리로 다시 나눈다
        if len(l.segs) < n and len(l.ws) > 1:
            put, chunk = {}, []
            for w in l.ws:
                if chunk and w[0] - chunk[-1][-1][2] < l.h * .25:
                    chunk[-1].append(w)
                else:
                    chunk.append([w])
            for c in chunk:
                put.setdefault(sum((c[0][0] + c[-1][2]) / 2 > e for e in edge), []).extend(c)
            if len(put) > len(l.segs):
                l.segs = [(c[0][0], c[-1][2], neat(' '.join(w[4] for w in c))) for _, c in sorted(put.items())]
    over = lambda s, c: min(s[1], c[1]) - max(s[0], c[0])   # noqa: E731
    rows, last = [], None
    for l in run:
        cells, wide = [''] * n, False
        for s in l.segs:
            hit = [i for i in range(n) if over(s, cols[i]) > 0]
            i = hit[0] if len(hit) > 1 else max(range(n), key=lambda i: over(s, cols[i]))
            wide = wide or len(hit) > 1
            cells[i] = (cells[i] + ' ' + s[2]).strip()
        near = last is not None and l.y - last.y < l.h * .85
        if rows and near and rows[-1][1] and cells[0] and not any(cells[1:]):      # 두 줄 머리의 가운데에 걸친 '항목'
            rows[-1][0][0] = cells[0]
        elif rows and (near and not rows[-1][1] or not cells[0] and l.y - last.y < l.h * 1.7 and rows[-1][0][0] and not rows[-1][1]):
            rows[-1][0] = [join(a, b) if a and b else a or b for a, b in zip(rows[-1][0], cells)]
        else:
            rows.append([cells, wide])
        last = l
    if len(rows) > 2 and rows[0][1] and not rows[0][0][0] and rows[1][0][0]:      # 두 줄 머리의 첫 칸은 윗줄로
        rows[0][0][0], rows[1][0][0] = rows[1][0][0], ''
    rows = [r for r, _ in rows]
    if len(rows) < 2 or sum(len(c) for r in rows for c in r) / (len(rows) * n) > 40:
        return None
    return j - k + len(pre), rows


def named_box(rows):
    """'Ⅰ │ 추진 배경' 처럼 번호와 제목을 나란히 넣은 한 줄 표는 제목이다"""
    r = [c for c in rows[0] if c] if len(rows) == 1 else []
    if len(r) == 2 and re.fullmatch(r'[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]|[IVX]{1,4}|\d{1,2}', r[0]) and len(r[1]) <= 40:
        return [('raw', 0, f'{r[0]}. {r[1]}')] if not r[0].isdigit() else [('h', 1, r[1])]
    return None


WORDS = set()                                     # 지금 읽는 문서의 낱말(줄 처음과 끝은 빼고) — 줄바꿈으로 갈라진 낱말을 알아보는 데 쓴다


def join(a, b):
    p, q = re.search(r'[가-힣]+$', a), re.match(r'[가-힣]+', b)
    cut = p and q and (TAIL.match(b) or p.group() + q.group() in WORDS and not (p.group() in WORDS and q.group() in WORDS))
    return a + ('' if cut else ' ') + b


def blocks_of(path):
    pages = words_of(path)
    if not any(p[2] for p in pages):
        sys.exit(f'글자가 없는 PDF 입니다(스캔한 그림): {path} — 글자를 알아보게 바꾸거나 글을 .txt 로 옮겨 주세요.')
    tables = {}
    for no, (w, h, ws) in enumerate(pages[:200]):
        if ws:
            tables[no], ws = grids(*rules_of(path, no + 1), ws)
            pages[no] = (w, h, ws)
    lines = drop_margins(lines_of(pages, tables), pages)
    for ls, looks in zip(lines, looks_of(path, pages)):
        for l in ls:
            l.dress(looks)
    WORDS.clear()
    WORDS.update(w for ls in lines for l in ls for w in re.findall('[가-힣]+', ' '.join(x[4] for x in l.ws[1:-1])))
    wide = sum(w > h * 1.2 for w, h, _ in pages) * 2 > len(pages)
    return slides(lines, pages) if wide else document(lines, pages)


def document(lines, pages=()):
    allof = [l for p in lines for l in p if l.text]
    report = any(re.match('[□○◦]', l.text) for l in allof)      # 보고서식: '-' 는 세부 항목
    if not allof:
        return [('table', 0, l.rows) for p in lines for l in p if not l.text]
    look = lambda l: (round(l.size, 1), l.bold, l.color)   # noqa: E731
    count = {}
    for l in allof:
        count[look(l)] = count.get(look(l), 0) + len(l.text)
    base = max(count, key=count.get)              # 본문의 꾸밈
    def stands(l):
        """본문보다 크거나, 굵게·다른 색으로 따로 쓴 짧은 줄"""
        if len(l.segs) > 1 or len(l.text) > 60:
            return False
        if l.size > base[0] * 1.13:
            return True
        return l.size > base[0] * .97 and len(l.text) <= 40 and not SENT_END.search(l.text) and not DOT.match(l.text) and not re.match('[□■○◦※<(【]', l.text) and (l.bold and not base[1] or l.color != base[2] and l.size > base[0] * 1.04)
    heads = [l for l in allof if stands(l)]
    kinds = sorted({(round(l.size), l.bold) for l in heads}, reverse=True)
    steps = []                                    # 비슷한 꾸밈은 한 수준
    for k in kinds:
        if not steps or k[0] < steps[-1][0] * .93 or k[1] != steps[-1][1] and k[0] <= base[0] * 1.13:
            steps.append(k)
    def level_of(l):
        return next((i for i, k in enumerate(steps) if l.size >= k[0] * .93 and (l.size > base[0] * 1.13 or l.bold == k[1])), len(steps) - 1)
    first = [l for l in heads if level_of(l) == 0]
    alone = bool(first) and first[0].page == 0 and len(first) <= 2 and allof.index(first[-1]) <= 3
    titled = len(heads) - (len(first) if alone else 0) >= 2      # 소제목을 꾸밈으로 쓰는 글: 본문의 '1.' 은 번호 목록
    trails = any(l.trail for l in allof if l.x1 > max(x.x1 for x in allof) - l.h * 3)      # 줄 끝의 빈칸까지 적힌 PDF
    right = max(l.x1 for l in allof if len(l.segs) == 1)
    page = pages[allof[0].page] if pages and allof[0].page < len(pages) else None
    left = min(l.x0 for l in allof)
    if page and right < page[0] - left - allof[0].h * 3 and (right - left < (page[0] - left * 2) * .72 or sum(l.x1 > right - l.h * 2 for l in allof) <= max(2, len(allof) * .3)):
        right = page[0]                           # 오른쪽 끝까지 간 줄이 없는 글: 줄바꿈은 모두 쓴 사람이 한 것
    dots = sorted({round(l.x0) for l in allof if DOT.match(l.text)})
    # 점이 글자가 아니라 그림인 목록(브라우저의 'PDF로 저장'): 본문보다 들여쓴 줄이 둘 이상 이어지면 목록
    listed, plain = set(), [l for l in allof if l not in heads]
    if not dots and heads and plain:
        edge = min(l.x0 for l in heads)
        for ls in lines:
            run = []
            for l in ls + [None]:
                if l is not None and l.text and l not in heads and len(l.segs) == 1 and l.h * 1.2 < l.x0 - edge < l.h * 5 and not MARK.match(l.text.split(' ')[0]) and (not run or abs(l.x0 - run[0].x0) < 1.5 and l.y - run[-1].y < l.h * 2.2):
                    run.append(l)
                    continue
                if len(run) > 1 and sum(l_.x1 > right - l_.h * 2.2 for l_ in run[:-1]) * 2 < len(run):
                    listed.update(id(q) for q in run)
                run = [l] if l is not None and l.text and l not in heads and len(l.segs) == 1 and l.h * 1.2 < l.x0 - edge < l.h * 5 and not MARK.match(l.text.split(' ')[0]) else []
    out, prev = [], None
    for ls in lines:
        k = 0
        while k < len(ls):
            l = ls[k]
            tab = table_at(ls, k)
            if tab:
                rows = tab[1]
                if k == 0 and out and out[-1][0] == 'table' and len(out[-1][2][0]) == len(rows[0]) and len(rows[0]) > 1:      # 다음 쪽으로 이어진 표
                    out[-1][2].extend(rows[1:] if rows[0] == out[-1][2][0] else rows)
                else:
                    out += named_box(rows) or [('table', 0, rows)]
                k, prev = k + tab[0], None
                continue
            k += 1
            t = l.text
            level = level_of(l) if l in heads else None
            same = prev is not None and abs(prev.size - l.size) < l.size * .08 and (prev in heads) == (l in heads)
            near = same and (prev.page == l.page and l.y - prev.y < l.h * 2.3 or prev.page != l.page and not re.search(r'[.!?다]$', prev.text))
            marked = MARK.match(t.split(' ')[0]) and not (t.startswith('다.') and prev is not None and re.search(r'[가-힣]$', prev.text) and prev.x1 > (prev.edge or right) - l.h * 2.2)      # '… 살펴보았 / 다.' 의 '다.' 는 머리표가 아니다
            if near and not marked and not l.lead and out and prev.x1 > (prev.edge or right) - l.h * 2.2 - (l.first_w if not re.search(r'[.!?]$', prev.text) else 0) and out[-1][0] in ('raw', 'h', 'li'):
                kind, lv, s = out[-1]
                out[-1] = (kind, lv, s + t if trails and not prev.trail and re.search('[가-힣]$', s) and re.match('[가-힣]', t) else join(s, t))
                prev = l
                continue
            if prev is not None and prev.page == l.page and l.y - prev.y > l.h * 2.1:
                out.append(('gap', 0, ''))
            if level is not None:
                lv = 0 if alone and level == 0 else level + 1
                out.append(('h', lv, t))
            elif titled and re.match(r'^\d{1,2}[.)]\s', t):
                out.append(('li', 1, re.sub(r'^\S+\s+', '', t)))
            elif id(l) in listed:
                out.append(('li', 1, t))
            elif DOT.match(t):
                out.append(('li', 2 if report or l.x0 >= dots[0] + l.h * .8 else 1, DOT.sub('', t)))
            elif l.lead and len(t) <= 90:
                out.append(('lead', 0, (f'{l.lead}: {t[len(l.lead):].strip()}', t)))
            else:
                out.append(('raw', 0, t))
            prev = l
    return out


def cards_at(ls, k):
    """나란히 놓인 카드·단계: 칸마다 큰 글이 이름, 작은 글이 설명 → (줄 수, 항목들). 글 크기가 고르면 표로 본다."""
    if len(ls[k].segs) < 2:
        return None
    cols, run, j = [[a, b, []] for a, b, _ in ls[k].segs], [], k
    while j < len(ls):
        l = ls[j]
        if not l.text or run and l.y - run[-1].y > l.h * 6:
            break
        hit = [[c for c in cols if min(s[1], c[1]) > max(s[0], c[0])] for s in l.segs]
        if any(len(h) != 1 for h in hit) or len({id(h[0]) for h in hit}) != len(hit):
            break
        big = max((x.size for x in run), default=0)
        if big and l.size > big * .95 and any(x.size < big * .9 for x in run[next(i for i, x in enumerate(run) if x.size == big):]):      # 다음 줄의 카드
            break
        for s, h in zip(l.segs, hit):
            h[0][0], h[0][1] = min(h[0][0], s[0]), max(h[0][1], s[1])
            h[0][2].append((l.size, s[2]))
        run.append(l)
        j += 1
    big = max(l.size for l in run) if run else 0
    if len(run) < 2 or min(l.size for l in run) > big * .9 or not all(any(z > big * .95 for z, _ in c[2]) for c in cols):
        return None
    out = []
    for _, _, parts in cols:
        i = next(i for i, (z, _) in enumerate(parts) if z > big * .95)
        tag = ' '.join(t for _, t in parts[:i] if not re.fullmatch(r'0?\d', t))
        name = ' '.join([tag] * bool(tag) + [t for z, t in parts[i:] if z > big * .95])
        more = [DOT.sub('', t) for z, t in parts[i:] if z <= big * .95]
        out += [('li', 1, name)] + ([('li', 2, ' '.join(more))] if more else [])
    return j - k, out


def slides(lines, pages):
    """슬라이드 PDF: 쪽마다 한 단위"""
    out, charts = [], []
    for no, ls in enumerate(lines):
        texts = [l for l in ls if l.text]
        nums = [l for l in ls if len(l.segs) == 1 and re.fullmatch(r'-?[\d,.]+%?', l.text)]
        if len(nums) >= 4:                        # 차트의 눈금
            charts.append(no + 1)
            low = max(l.y for l in nums)
            ls = [l for l in ls if l not in nums and not (len(l.segs) > 1 and abs(l.y - low) < l.h * 3)]
        if not texts:
            continue
        top = max((l for l in ls if l.text and l.y < pages[no][1] * (.75 if no == 0 else .4) and re.search('[가-힣A-Za-z]', l.text)), key=lambda l: l.size, default=texts[0])
        k = ls.index(top)
        name, used = top.text, {k}
        while k + 1 < len(ls) and ls[k + 1].text and abs(ls[k + 1].size - top.size) < top.size * .05 and ls[k + 1].y - ls[k].y < top.h * 1.7 and top.h > st.median(l.h for l in texts) * 1.15:
            k += 1
            used.add(k)
            name = join(name, ls[k].text)
        rest = [l for i, l in enumerate(ls) if i not in used]
        if no == 0:
            out.append(('h', 0, name))
            if rest:
                out.append(('sub', 0, ' · '.join(l.text for l in rest if l.text)))
            continue
        out.append(('li', 0, name))
        k, prev = 0, None
        dots = min((l.x0 for l in rest if DOT.match(l.text)), default=0)
        right = max((l.x1 for l in rest), default=0)
        while k < len(rest):
            col = cards_at(rest, k)
            if col:
                out += col[1]
                k, prev = k + col[0], None
                continue
            l, tab = rest[k], table_at(rest, k)
            if tab and any(DOT.match(c) for r in tab[1] for c in r):      # 나란히 놓인 두 글상자: 칸마다 첫 줄이 이름, 나머지는 세부
                for col in zip(*tab[1]):
                    out += [('li', 1 + (i > 0), DOT.sub('', c)) for i, c in enumerate(filter(None, col))]
                k, prev = k + tab[0], None
                continue
            if tab:
                out.append(('table', 0, tab[1]))
                k, prev = k + tab[0], None
                continue
            k += 1
            if len(l.segs) > 1:
                out += [('li', 1, s[2]) for s in l.segs]
                prev = None
                continue
            t = l.text
            if prev and not MARK.match(t.split(' ')[0]) and abs(prev.h - l.h) < l.h * .08 and l.y - prev.y < l.h * 1.7 and prev.x1 > right - l.h * 2.2 - l.first_w:
                out[-1] = out[-1][:2] + (join(out[-1][2], t),)
            elif DOT.match(t):
                out.append(('li', 1 if l.x0 < dots + l.h * .6 else 2, DOT.sub('', t)))
            else:
                out.append(('raw', 0, t))
            prev = l
    if charts:
        print(f"주의: PDF {', '.join(map(str, charts))}쪽의 차트는 값을 읽지 못했습니다. 표나 원래 파일(.pptx)로 주시면 차트로 옮깁니다.", file=sys.stderr)
    return out
