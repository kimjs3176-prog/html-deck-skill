"""시험용 한글 5.0(.hwp) 파일 만들기. 공개 규격의 레코드와 복합 파일(OLE)을 최소한으로 쓴다."""
import struct
import zlib

FREE, END, FATSECT = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD


def ole(files):
    """{'BodyText/Section0': 내용} → 복합 파일. 4096 바이트보다 작은 것은 규격대로 작은 칸(mini stream)에 담는다."""
    dirs, minis, mfat, big = [['Root Entry', 5, FREE, FREE, 0, 0]], b'', [], []
    folders = {'': 0}
    kids = {0: []}
    for path, data in files.items():
        up, _, name = path.rpartition('/')
        if up not in folders:
            folders[up] = len(dirs)
            kids[0].append(len(dirs))
            kids[len(dirs)] = []
            dirs.append([up, 1, FREE, FREE, 0, 0])
        kids[folders[up]].append(len(dirs))
        dirs.append([name, 2, FREE, FREE, 0, len(data)])
        if len(data) < 4096:
            n, first = max(1, -(-len(data) // 64)), len(mfat)
            mfat += [first + k + 1 for k in range(n - 1)] + [END]
            minis += data.ljust(n * 64, b'\0')
            dirs[-1][4] = first
        else:
            big.append((len(dirs) - 1, data))
    child = {i: (k[0] if k else FREE) for i, k in kids.items()}
    for k in kids.values():                                  # 형제는 오른쪽으로만 잇는다
        for a, b in zip(k, k[1:]):
            dirs[a][3] = b
    sectors, fat = [], []

    def put(data):
        n, first = -(-len(data) // 512), len(sectors)
        for k in range(n):
            sectors.append(data[k * 512:(k + 1) * 512].ljust(512, b'\0'))
            fat.append(first + k + 1 if k < n - 1 else END)
        return first if n else END
    for i, data in big:
        dirs[i][4] = put(data)
    dirs[0][4], dirs[0][5] = put(minis), len(minis)
    mini_at = put(b''.join(struct.pack('<I', v) for v in mfat + [FREE] * (-len(mfat) % 128)))
    raw = b''
    for i, (name, kind, left, right, start, size) in enumerate(dirs):
        nm = name.encode('utf-16-le')
        raw += nm.ljust(64, b'\0') + struct.pack('<HBB3I', len(nm) + 2, kind, 1, left, right, child.get(i, FREE)) + bytes(36) + struct.pack('<IQ', start, size)
    dir_at = put(raw)
    fat_at, n = len(sectors), 1
    while (len(fat) + n) > n * 128:
        n += 1
    fat += [FATSECT] * n
    table = b''.join(struct.pack('<I', v) for v in fat + [FREE] * (n * 128 - len(fat)))
    head = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + bytes(16) + struct.pack('<5H', 0x3E, 3, 0xFFFE, 9, 6) + bytes(6)
    head += struct.pack('<9I', 0, n, dir_at, 0, 4096, mini_at, -(-len(mfat) // 128), END, 0)
    head += b''.join(struct.pack('<I', fat_at + k if k < n else FREE) for k in range(109))
    return head + b''.join(sectors) + table


def rec(tag, lv, data=b''):
    n = len(data)
    return struct.pack('<I', tag | lv << 10 | min(n, 0xFFF) << 20) + (struct.pack('<I', n) if n >= 0xFFF else b'') + data


def w(s):
    return struct.pack('<H', len(s)) + s.encode('utf-16-le')


def para(text, lv=0, shape=0, style=0, ctrls=()):
    """ctrls: 문단에 매인 것들의 [(이름, 아래 레코드를 만드는 함수(수준))]"""
    t = b''.join(struct.pack('<8H', 11, *([0] * 6), 11) for _ in ctrls) + text.replace('\n', '\x0a').encode('utf-16-le') + b'\x0d\0'
    out = rec(66, lv, struct.pack('<IIHBBHHHI', len(t) // 2, 0, shape, style, 0, 1, 0, 0, 0)) + rec(67, lv + 1, t)
    for name, body in ctrls:
        out += rec(71, lv + 1, name.encode()[::-1] + bytes(16) + b'\x01\0' + bytes(20)) + body(lv + 2)
    return out


def table(rows, spans=None, lead=b''):
    spans = spans or {}

    def body(lv):
        out = rec(77, lv, struct.pack('<IHH', 0, len(rows), len(rows[0])) + bytes(20))
        for r, row in enumerate(rows):
            for c, t in enumerate(row):
                if t is None:
                    continue
                down, wide = spans.get((r, c), (1, 1))
                ps = t if isinstance(t, list) else [t]
                out += rec(72, lv, struct.pack('<HHI4H', len(ps), 0, 0, c, r, wide, down) + bytes(24)) + b''.join(para(x, lv) for x in ps)
        return out
    return 'tbl ', body


def note(name, text):
    return name, lambda lv: rec(72, lv, struct.pack('<HHI', 1, 0, 0) + bytes(16)) + para(text, lv)


def box(*texts):
    return 'gso ', lambda lv: rec(76, lv, bytes(40)) + rec(72, lv + 1, struct.pack('<HHI', len(texts), 0, 0) + bytes(16)) + b''.join(para(t, lv + 1) for t in texts)


def picture(n):
    return 'gso ', lambda lv: rec(76, lv, bytes(40)) + rec(85, lv + 1, bytes(71) + struct.pack('<H', n) + bytes(10))


def hwp(body, images=(), flags=1):
    """번호 모양 1: 1. 가. / 2: □ ○ -(개요) · 글머리 1: □ 2: ○ · 문단 모양 0 보통 1 □ 2 ○ 3 번호 4~5 개요(□ ○)"""
    num = lambda fs: b''.join(struct.pack('<IHHI', k << 5, 0, 0, 0) + w(t) for k, t in fs)      # noqa: E731
    shape = lambda kind, ref, lv: struct.pack('<I', kind << 23 | lv << 25) + bytes(26) + struct.pack('<H', ref) + bytes(20)      # noqa: E731
    info = b''.join(rec(18, 1, struct.pack('<HH', 1, i + 1) + w('png')) for i in range(len(images)))
    info += rec(23, 1, num([(0, '^1.'), (8, '^2.'), (0, '^3)'), (8, '^4)'), (0, '(^5)'), (8, '(^6)'), (1, '^7')]))
    info += rec(23, 1, num([(0, '□'), (0, '○'), (0, '-')] + [(0, '')] * 4))
    info += b''.join(rec(24, 1, bytes(12) + c.encode('utf-16-le')) for c in '□○')
    info += b''.join(rec(25, 1, shape(*x)) for x in ((0, 0, 0), (3, 1, 0), (3, 2, 0), (2, 1, 0), (1, 0, 0), (1, 0, 1)))
    info += b''.join(rec(26, 1, w(a) + w(b) + bytes(8)) for a, b in (('바탕글', 'Normal'), ('개요 1', 'Outline 1')))
    sec = ('secd', lambda lv: b'')
    first = para('', ctrls=[sec])
    first = first.replace(b'dces' + bytes(16) + b'\x01\0', b'dces' + bytes(14) + b'\x02\0' + bytes(2))
    z = (lambda b: (lambda c: c.compress(b) + c.flush())(zlib.compressobj(9, zlib.DEFLATED, -15))) if flags & 1 else (lambda b: b)
    files = {'FileHeader': b'HWP Document File'.ljust(32, b'\0') + struct.pack('<II', 0x05010001, flags) + bytes(216), 'DocInfo': z(info), 'BodyText/Section0': z(first + body)}
    files.update({f'BinData/BIN{i + 1:04X}.png': z(d) for i, d in enumerate(images)})
    return ole(files)
