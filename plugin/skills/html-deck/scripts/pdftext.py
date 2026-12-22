"""장 그림 + 보이지 않는 글로 PDF 만들기. 화면은 그대로 보이고, 글을 찾고 복사하고 읽어 주는 도구로 들을 수 있다.
글자 모양이 없는 작은 글꼴을 넣어 어느 PC에서나 글꼴 안내 없이 열린다(fontTools 필요, 없으면 그림만)."""
import io
import zlib


def _blank_font():
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(['.notdef', 'blank'])
    fb.setupCharacterMap({32: 'blank'})
    fb.setupGlyf({n: TTGlyphPen(None).glyph() for n in ('.notdef', 'blank')})
    fb.setupHorizontalMetrics({n: (1000, 0) for n in ('.notdef', 'blank')})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({'familyName': 'DeckText', 'styleName': 'Regular'})
    fb.setupOS2()
    fb.setupPost()
    b = io.BytesIO()
    fb.save(b)
    return b.getvalue()


def _hex(t):
    return t.encode('utf-16-be').hex().upper()


def _str(t):
    return f'<FEFF{_hex(t)}>'


def write(files, out, texts=None, titles=None, title=''):
    """files: 1920×1080 그림들, texts: textmap.js 의 장마다 글 상자, titles: 책갈피 이름"""
    from PIL import Image
    try:
        font = _blank_font() if texts else None
    except ImportError:
        font = None
    objs = []

    def add(body, data=None, extra=''):
        if data is not None:
            body = f'<<{extra}/Length {len(data)}>>\nstream\n'.encode() + data + b'\nendstream'
        elif isinstance(body, str):
            body = body.encode('latin-1')
        objs.append(body)
        return len(objs)

    def packed(data, extra=''):
        return add(None, zlib.compress(data, 9), '/Filter/FlateDecode' + extra)

    cat, pages = add(''), add('')
    res = ''
    if font:
        ff = packed(font, f'/Length1 {len(font)}')
        gid = packed(b'\x00\x01' * 65536)
        cm = packed(b'/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapType 2 def /CMapName /U def\n'
                    b'1 begincodespacerange <0000> <FFFF> endcodespacerange\n1 beginbfrange <0000> <FFFF> <0000> endbfrange\n'
                    b'endcmap CMapName currentdict /CMap defineresource pop end end')
        fd = add(f'<</Type/FontDescriptor/FontName/DeckText/Flags 4/FontBBox[0 -200 1000 800]/ItalicAngle 0/Ascent 800/Descent -200/CapHeight 700/StemV 80/FontFile2 {ff} 0 R>>')
        df = add(f'<</Type/Font/Subtype/CIDFontType2/BaseFont/DeckText/CIDSystemInfo<</Registry(Adobe)/Ordering(Identity)/Supplement 0>>/DW 1000/CIDToGIDMap {gid} 0 R/FontDescriptor {fd} 0 R>>')
        f0 = add(f'<</Type/Font/Subtype/Type0/BaseFont/DeckText/Encoding/Identity-H/DescendantFonts[{df} 0 R]/ToUnicode {cm} 0 R>>')
        res = f'/Font<</F0 {f0} 0 R>>'
    kids = []
    for i, f in enumerate(files):
        with Image.open(f) as im:
            b = io.BytesIO()
            im.convert('RGB').save(b, 'JPEG', quality=90, subsampling=0, optimize=True)
            w, h = im.size
        pic = add(None, b.getvalue(), f'/Type/XObject/Subtype/Image/Width {w}/Height {h}/ColorSpace/DeviceRGB/BitsPerComponent 8/Filter/DCTDecode')
        ops = ['q 960 0 0 540 0 0 cm /Im0 Do Q']
        if font and i < len(texts) and texts[i]:
            ops.append('BT 3 Tr')
            for box in texts[i]:
                for ln in box.get('lines', []):
                    t = ''.join(r['t'] for r in ln['runs']).strip()
                    units = len(t.encode('utf-16-be')) // 2
                    if not units or ln['w'] <= 0:
                        continue
                    size = ln['h'] / 2
                    ops.append(f"/F0 {size:.2f} Tf {ln['w'] / 2 / (units * size) * 100:.2f} Tz 1 0 0 1 {ln['x'] / 2:.2f} {540 - (ln['y'] + ln['h'] * .8) / 2:.2f} Tm <{_hex(t)}> Tj")
            ops.append('ET')
        con = packed('\n'.join(ops).encode())
        kids.append(add(f'<</Type/Page/Parent {pages} 0 R/MediaBox[0 0 960 540]/Resources<</XObject<</Im0 {pic} 0 R>>{res}>>/Contents {con} 0 R>>'))
    objs[pages - 1] = f'<</Type/Pages/Count {len(kids)}/Kids[{" ".join(f"{k} 0 R" for k in kids)}]>>'.encode()
    marks = ''
    names = [(k, (t or '').strip() or f'{i + 1}장') for i, (k, t) in enumerate(zip(kids, titles or []))]
    if names:
        top = add('')
        first = top + 1
        for j, (k, t) in enumerate(names):
            near = (f'/Prev {first + j - 1} 0 R' if j else '') + (f'/Next {first + j + 1} 0 R' if j < len(names) - 1 else '')
            add(f'<</Title{_str(t)}/Parent {top} 0 R{near}/Dest[{k} 0 R/Fit]>>')
        objs[top - 1] = f'<</Type/Outlines/First {first} 0 R/Last {first + len(names) - 1} 0 R/Count {len(names)}>>'.encode()
        marks = f'/Outlines {top} 0 R'
    objs[cat - 1] = f'<</Type/Catalog/Pages {pages} 0 R/Lang(ko-KR){marks}/ViewerPreferences<</DisplayDocTitle true>>>>'.encode()
    info = add(f'<</Title{_str(title)}/Producer(html-deck)>>')
    with open(out, 'wb') as fp:
        fp.write(b'%PDF-1.5\n%\xe2\xe3\xcf\xd3\n')
        at = []
        for k, body in enumerate(objs, 1):
            at.append(fp.tell())
            fp.write(f'{k} 0 obj\n'.encode() + body + b'\nendobj\n')
        x = fp.tell()
        fp.write(f'xref\n0 {len(objs) + 1}\n0000000000 65535 f \n'.encode() + b''.join(f'{a:010d} 00000 n \n'.encode() for a in at))
        fp.write(f'trailer\n<</Size {len(objs) + 1}/Root {cat} 0 R/Info {info} 0 R>>\nstartxref\n{x}\n%%EOF\n'.encode())
