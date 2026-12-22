"""한글(.hwp · .hwpx)과 개방형 문서(.odt) 초안 읽기."""
import io
import os
import sys
import zipfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'plugin', 'skills', 'html-deck', 'scripts')]
import draft          # noqa: E402
import hwpmaker as H  # noqa: E402
import readhwp        # noqa: E402

WANT = [('p', 0, '민원 창구 통합 계획'), ('h', 2, '추진 배경'), ('li', 0, '신청이 늘었음'), ('li', 1, '작년보다 20% 많음'),
        ('li', 0, '요약 첫 줄'), ('li', 1, '요약 둘째 줄'), ('h', 1, '추진 계획')]


def png():
    from PIL import Image
    b = io.BytesIO()
    Image.effect_noise((300, 200), 60).save(b, 'PNG')
    return b.getvalue()


def test_hwp_text_tables_boxes_and_pictures(tmp_path):
    body = H.para('민원 창구\n통합 계획', ctrls=[H.note('head', '머리말 글')]) + H.para('추진 배경', shape=3) + H.para('신청이\x1e늘었음', shape=1)
    body += H.para('작년보다 20% 많음', shape=2, ctrls=[H.note('fn  ', '각주 글')])
    body += H.para('', ctrls=[H.table([[['□ 요약 첫 줄', '○ 요약 둘째 줄']]])]) + H.para('', ctrls=[H.table([['Ⅱ', '추진 계획']])])
    body += H.para('추진 과제', shape=4) + H.para('창구를 하나로', shape=5)
    body += H.para('', ctrls=[H.table([['구분', '2025년'], ['시설', '창'], [None, '벽']], {(1, 0): (2, 1)})])
    body += H.para('화면', style=1) + H.para('', ctrls=[H.box('글상자 하나', '글상자 둘'), H.picture(1)]) + H.para('긴 글 ' * 900)
    f = tmp_path / 'd.hwp'
    f.write_bytes(H.hwp(body, [png()]))
    bs = draft.read_any(str(f), str(tmp_path / 'm'))
    assert bs[:7] == WANT
    assert bs[7:10] == [('li', 0, '추진 과제'), ('li', 1, '창구를 하나로'), ('table', 0, [['구분', '2025년'], ['시설', '창'], ['시설', '벽']])]
    assert bs[10:13] == [('h', 1, '화면'), ('p', 0, '글상자 하나'), ('p', 0, '글상자 둘')] and os.path.isfile(bs[13][2][1])
    assert len(bs[14][2]) == 900 * 4 - 1                      # 큰 스트림·긴 레코드
    f.write_bytes(H.hwp(body, flags=0))                       # 압축하지 않은 문서
    assert draft.read_any(str(f))[:7] == WANT


@pytest.mark.parametrize('flag,say', [(2, '암호'), (4, '배포용'), (16, '보안')])
def test_hwp_that_cannot_be_read_says_why(tmp_path, flag, say):
    f = tmp_path / 'd.hwp'
    f.write_bytes(H.hwp(H.para('글'), flags=1 | flag))
    with pytest.raises(SystemExit) as e:
        draft.read_any(str(f))
    assert say in str(e.value) and '.hwpx' in str(e.value)


def test_broken_hwp_never_shows_a_traceback(tmp_path):
    good, f = H.hwp(H.para('글' * 50) + H.para('', ctrls=[H.table([['가', '나'], ['다', '라']])])), tmp_path / 'd.hwp'
    for cut in range(8, len(good), 97):
        for data in (good[:cut], good[:cut] + bytes([good[cut] ^ 0xFF]) + good[cut + 1:]):
            f.write_bytes(data)
            try:
                readhwp.read(str(f), lambda n, d: None, draft.table_or_text, draft.bare_head)
            except readhwp.NotReadable:
                pass


def test_hwpx_marks_line_breaks_and_side_text(tmp_path):
    ns = 'xmlns:hp="p" xmlns:hh="h" xmlns:hs="s"'
    p = lambda t, pr=0, x='': f'<hp:p paraPrIDRef="{pr}" styleIDRef="0"><hp:run>{x}<hp:t>{t}</hp:t></hp:run></hp:p>'      # noqa: E731
    sub = lambda n, *t: f'<hp:{n}><hp:subList>' + ''.join(t) + f'</hp:subList></hp:{n}>'      # noqa: E731
    tbl = lambda *c: p('', 0, '<hp:tbl><hp:tr>' + ''.join(c) + '</hp:tr></hp:tbl>')      # noqa: E731
    head = ''.join(f'<hh:paraPr id="{i}"><hh:heading type="{k}" idRef="{r}" level="0"/></hh:paraPr>' for i, (k, r) in enumerate((('NONE', 0), ('BULLET', 1), ('BULLET', 2), ('NUMBER', 1))))
    body = p('민원 창구<hp:lineBreak/>통합 계획', 0, '<hp:ctrl>' + sub('header', p('머리말 글')) + '</hp:ctrl>') + p('추진 배경', 3) + p('신청이<hp:nbSpace/>늘었음', 1)
    body += p('작년보다 20% 많음', 2, '<hp:ctrl>' + sub('footNote', p('각주 글')) + '</hp:ctrl>')
    body += tbl(sub('tc', p('□ 요약 첫 줄'), p('○ 요약 둘째 줄'))) + tbl(sub('tc', p('Ⅱ')), sub('tc', p('추진 계획')))
    with zipfile.ZipFile(tmp_path / 'd.hwpx', 'w') as z:
        z.writestr('Contents/header.xml', f'<hh:head {ns}><hh:numbering id="1"><hh:paraHead level="1" numFormat="DIGIT">^1.</hh:paraHead></hh:numbering><hh:bullet id="1" char="□"/><hh:bullet id="2" char="○"/>{head}</hh:head>')
        z.writestr('Contents/section0.xml', f'<hs:sec {ns}>{body}</hs:sec>')
    assert draft.read_any(str(tmp_path / 'd.hwpx')) == WANT


def test_auto_numbers_follow_their_format():
    doc = readhwp.Doc(None)
    doc.nums[1] = {0: (2, '^1.'), 1: (8, '^2.'), 2: (0, '^1-^3)'), 3: (0, '^n')}
    say = lambda lv: readhwp.mark_of({'head': ('NUMBER', 1, lv)}, doc)[0]      # noqa: E731
    assert [say(0), say(1), say(1), say(0), say(1), say(2)] == ['Ⅰ. ', '가. ', '나. ', 'Ⅱ. ', '가. ', 'Ⅱ-1) ']
    assert say(3) == '2.1.1.1 '


def test_odt_headings_lists_merged_cells_and_boxes(tmp_path):
    ns = ' '.join(f'xmlns:{k}="urn:oasis:names:tc:opendocument:xmlns:{v}:1.0"' for k, v in (('office', 'office'), ('text', 'text'), ('table', 'table'), ('style', 'style'), ('draw', 'drawing'))) + ' xmlns:xlink="http://www.w3.org/1999/xlink"'
    c = lambda t, a='': f'<table:table-cell {a}><text:p>{t}</text:p></table:table-cell>'      # noqa: E731
    cov = '<table:covered-table-cell/>'
    body = ('<text:p text:style-name="P1">민원 창구 통합</text:p><text:h text:outline-level="1">1. 배경</text:h>'
            '<text:p>□ 신청이<text:s text:c="2"/>늘었음<text:note><text:note-body><text:p>각주</text:p></text:note-body></text:note></text:p>'
            '<text:list><text:list-item><text:p>주말 신청</text:p><text:list><text:list-item><text:p>토요일만</text:p></text:list-item></text:list></text:list-item></text:list>'
            f'<table:table><table:table-row>{c("구분")}{c("2025년")}{c("2026년")}</table:table-row><table:table-row>{c("시설", "table:number-rows-spanned=\'2\'")}{c("창", "table:number-columns-spanned=\'2\'")}{cov}</table:table-row>'
            f'<table:table-row>{cov}{c("벽")}{c("담")}</table:table-row></table:table>'
            f'<table:table><table:table-row>{c("□ 네모 안 글")}</table:table-row></table:table>'
            '<text:p><draw:frame><draw:image xlink:href="Pictures/a.png"/></draw:frame><draw:frame><draw:text-box><text:p>글상자</text:p></draw:text-box></draw:frame></text:p>')
    with zipfile.ZipFile(tmp_path / 'd.odt', 'w') as z:
        z.writestr('content.xml', f'<office:document-content {ns}><office:automatic-styles><style:style style:name="P1" style:family="paragraph" style:parent-style-name="Title"/></office:automatic-styles><office:body><office:text>{body}</office:text></office:body></office:document-content>')
        z.writestr('styles.xml', f'<office:document-styles {ns}><style:style style:name="Title" style:family="paragraph"/></office:document-styles>')
        z.writestr('Pictures/a.png', png())
    bs = draft.read_any(str(tmp_path / 'd.odt'), str(tmp_path / 'm'))
    assert bs[:5] == [('h', 0, '민원 창구 통합'), ('h', 1, '배경'), ('li', 0, '신청이 늘었음'), ('li', 1, '주말 신청'), ('li', 2, '토요일만')]
    assert bs[5] == ('table', 0, [['구분', '2025년', '2026년'], ['시설', '창', ''], ['시설', '벽', '담']])
    assert bs[6] == ('li', 0, '네모 안 글') and os.path.isfile(bs[7][2][1]) and bs[8] == ('p', 0, '글상자')


def test_word_box_keeps_its_paragraphs(tmp_path):
    docx = pytest.importorskip('docx')
    d = docx.Document()
    d.add_paragraph('계획')
    t = d.add_table(1, 1).cell(0, 0)
    t.text = '□ 첫 줄'
    t.add_paragraph('○ 둘째 줄')
    d.save(tmp_path / 'd.docx')
    assert draft.read_any(str(tmp_path / 'd.docx'))[1:] == [('li', 0, '첫 줄'), ('li', 1, '둘째 줄')]


def test_word_list_styles_text_boxes_and_hidden_text(tmp_path):
    docx = pytest.importorskip('docx')
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls
    d = docx.Document()
    for t, st in (('통합 계획', 'Title'), ('추진 배경', 'List Number'), ('신청이 늘었음', 'List Bullet'), ('작년보다 20% 많음', 'List Bullet 2'), ('추진 계획\n가. 첫째\n나. 둘째', 'List Number')):
        d.add_paragraph(t, style=st)
    p = d.add_paragraph('본문 글입니다.')
    p.add_run('숨긴 글').font.hidden = True
    p._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:pict><w:txbxContent><w:p><w:r><w:t>글상자 하나</w:t></w:r></w:p><w:p><w:r><w:t>글상자 둘</w:t></w:r></w:p></w:txbxContent></w:pict></w:r>'))
    d.save(tmp_path / 'd.docx')
    assert draft.read_any(str(tmp_path / 'd.docx')) == [
        ('h', 0, '통합 계획'), ('h', 2, '추진 배경'), ('li', 1, '신청이 늘었음'), ('li', 2, '작년보다 20% 많음'), ('h', 2, '추진 계획'),
        ('h', 3, '첫째'), ('h', 3, '둘째'), ('p', 0, '본문 글입니다.'), ('p', 0, '글상자 하나'), ('p', 0, '글상자 둘')]
    d = docx.Document()
    for t, st in (('계획', 'Heading 1'), ('신청서 쓰기', 'List Number'), ('내기', 'List Number'), ('본문입니다.', 'Normal')):
        d.add_paragraph(t, style=st)
    d.save(tmp_path / 'e.docx')
    assert draft.read_any(str(tmp_path / 'e.docx')) == [('h', 1, '계획'), ('li', 1, '신청서 쓰기'), ('li', 1, '내기'), ('p', 0, '본문입니다.')]


def test_powerpoint_smart_art_and_merged_cells(tmp_path):
    pptx = pytest.importorskip('pptx')
    from pptx.opc.package import Part
    from pptx.opc.packuri import PackURI
    from pptx.oxml import parse_xml
    ns = 'xmlns:dgm="http://schemas.openxmlformats.org/drawingml/2006/diagram" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
    P = pptx.Presentation()
    P.slides.add_slide(P.slide_layouts[0]).shapes.title.text = '보고'
    s = P.slides.add_slide(P.slide_layouts[5])
    s.shapes.title.text = '추진 체계'
    pt = lambda i, t: f'<dgm:pt modelId="{i}"><dgm:t><a:p><a:r><a:t>{t}</a:t></a:r></a:p></dgm:t></dgm:pt>'      # noqa: E731
    cx = lambda a, b, n: f'<dgm:cxn modelId="c{b}" srcId="{a}" destId="{b}" srcOrd="{n}" destOrd="0"/>'      # noqa: E731
    data = f'<dgm:dataModel {ns}><dgm:ptLst><dgm:pt modelId="0" type="doc"/>{pt(2, "운영팀")}{pt(1, "총괄")}{pt(3, "접수")}</dgm:ptLst><dgm:cxnLst>{cx(0, 1, 0)}{cx(0, 2, 1)}{cx(2, 3, 0)}<dgm:cxn modelId="z" type="presOf" srcId="3" destId="1" srcOrd="0" destOrd="0"/></dgm:cxnLst></dgm:dataModel>'
    rid = s.part.relate_to(Part(PackURI('/ppt/diagrams/data1.xml'), 'application/vnd.openxmlformats-officedocument.drawingml.diagramData+xml', P.part.package, data.encode()), 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/diagramData')
    s.shapes._spTree.append(parse_xml(f'<p:graphicFrame {ns}><p:nvGraphicFramePr><p:cNvPr id="9" name="d"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x="0" y="2000000"/><a:ext cx="9" cy="9"/></p:xfrm>'
                                      f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/diagram"><dgm:relIds r:dm="{rid}"/></a:graphicData></a:graphic></p:graphicFrame>'))
    t = P.slides.add_slide(P.slide_layouts[5])
    t.shapes.title.text = '표'
    g = t.shapes.add_table(3, 2, 0, 0, 900000, 900000).table
    for (r, c), x in {(0, 0): '구분', (0, 1): '항목', (1, 0): '시설', (1, 1): '창', (2, 1): '문'}.items():
        g.cell(r, c).text = x
    g.cell(1, 0).merge(g.cell(2, 0))
    P.save(tmp_path / 'd.pptx')
    bs = draft.read_any(str(tmp_path / 'd.pptx'))
    assert bs[1:5] == [('li', 0, '추진 체계'), ('li', 1, '총괄'), ('li', 1, '운영팀'), ('li', 2, '접수')]
    assert bs[-1] == ('table', 0, [['구분', '항목'], ['시설', '창'], ['시설', '문']])
