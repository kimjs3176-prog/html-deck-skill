"""엑셀·쉼표 표를 초안으로 읽기 (openpyxl 없이 최소 xlsx 를 손으로 만든다)"""
import os
import sys
import zipfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'plugin', 'skills', 'html-deck', 'scripts'))
import draft  # noqa: E402
import readsheet  # noqa: E402

NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def book(path, sheets):
    """sheets: [(이름, 상태, <row>…)]"""
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('xl/workbook.xml', f'<workbook {NS}><sheets>' + ''.join(f'<sheet name="{n}" sheetId="{i}" state="{st}" r:id="r{i}"/>' for i, (n, st, _) in enumerate(sheets, 1)) + '</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', '<Relationships>' + ''.join(f'<Relationship Id="r{i}" Target="worksheets/s{i}.xml"/>' for i in range(1, len(sheets) + 1)) + '</Relationships>')
        z.writestr('xl/sharedStrings.xml', f'<sst {NS}><si><t>월</t></si><si><r><t>온</t></r><r><t>라인</t></r><rPh><t>x</t></rPh></si></sst>')
        z.writestr('xl/styles.xml', f'<styleSheet {NS}><numFmts><numFmt numFmtId="170" formatCode="yyyy&quot;년&quot; m&quot;월&quot;"/><numFmt numFmtId="171" formatCode="#,##0.0"/></numFmts><cellXfs><xf numFmtId="0"/><xf numFmtId="9"/><xf numFmtId="14"/><xf numFmtId="170"/><xf numFmtId="171"/></cellXfs></styleSheet>')
        for i, (_, _, rows) in enumerate(sheets, 1):
            z.writestr(f'xl/worksheets/s{i}.xml', f'<worksheet {NS}><sheetData>{rows}</sheetData></worksheet>')


def test_xlsx_shows_what_the_screen_shows(tmp_path, capsys):
    s = lambda ref, t: f'<c r="{ref}" t="inlineStr"><is><t>{t}</t></is></c>'   # noqa: E731
    book(tmp_path / 'a.xlsx', [
        ('매출', 'visible', f'<row r="1">{s("A1", "월별 매출")}</row><row r="2">{s("C2", "(단위: 백만원)")}</row><row r="3"><c r="A3" t="s"><v>0</v></c><c r="B3" t="s"><v>1</v></c>{s("C3", "매장")}</row>'
         f'<row r="4">{s("A4", "1월")}<c r="B4" s="4"><v>1234.56</v></c><c r="C4"><v>0.30000000000000004</v></c></row><row r="5" hidden="1">{s("A5", "숨김")}</row><row r="6">{s("A6", "2월")}<c r="B6"><v>20</v></c><c r="C6"><f>B6*2</f></c></row>'),
        ('숨은 시트', 'hidden', f'<row r="1">{s("A1", "비밀")}{s("B1", "값")}</row>'),
        ('Sheet3', 'visible', f'<row r="1">{s("A1", "날")}{s("B1", "달")}{s("C1", "몫")}</row><row r="2"><c r="A2" s="2"><v>46357</v></c><c r="B2" s="3"><v>46357</v></c><c r="C2" s="1"><v>0.62</v></c></row>')])
    got = draft.read_any(str(tmp_path / 'a.xlsx'))
    assert got == [('h', 2, '월별 매출'), ('table', 0, [['월', '온라인(백만원)', '매장(백만원)'], ['1월', '1,234.6', '0.3'], ['2월', '20', '']]),
                   ('table', 0, [['날', '달', '몫'], ['2026. 12. 1.', '2026년 12월', '62%']])]
    assert '셈식 칸 1곳' in capsys.readouterr().err


def test_csv_and_long_sheets(tmp_path, capsys):
    p = tmp_path / 'b.csv'
    p.write_bytes('분기,신규\n1분기,"1,200"\n2분기,1350\n'.encode('cp949'))
    assert draft.read_any(str(p)) == [('table', 0, [['분기', '신규'], ['1분기', '1,200'], ['2분기', '1350']])]
    p.write_text('이름,값\n' + ''.join(f'항목{i},{i}\n' for i in range(100)), encoding='utf-8')
    assert len(draft.read_any(str(p))[0][2]) == readsheet.LIMIT + 1 and '100줄' in capsys.readouterr().err
    with pytest.raises(SystemExit, match='xlsx'):
        old = tmp_path / 'c.xls'
        old.write_bytes(b'x')
        draft.read_any(str(old))


def chart(md):
    return draft.make_deck(draft.read_md('# 보고\n## 표\n' + md))[0]['slides'][1]


def test_totals_leave_the_chart_and_time_goes_along():
    s = chart('| 구분 | 금액(백만원) |\n|---|---|\n| 인건비 | 1,200 |\n| 장비 | 800 |\n| 합계 | 2,000 |')
    assert s['chart']['labels'] == ['인건비', '장비'] and s['note'] == '합계: 2,000백만원'
    s = chart('| 구분 | 금액 |\n|---|---|\n| 가 | 12 |\n| 나 | 8 |\n| 합계 | 25 |')
    assert s['chart']['labels'][-1] == '합계' and 'note' not in s                     # 더해도 맞지 않으면 건드리지 않는다
    s = chart('| 지점 | 온라인(건) | 매장(건) | 계(건) |\n|---|---|---|---|\n| 서울 | 12 | 30 | 42 |\n| 부산 | 8 | 22 | 30 |\n| 합계 | 20 | 52 | 72 |')
    assert [x['name'] for x in s['chart']['series']] == ['온라인', '매장'] and s['note'] == '합계: 온라인 20건 · 매장 52건 · 모두 72건'
    s = chart('| 구분 | 2024년 | 2025년 | 2026년 |\n|---|---|---|---|\n| 신청(명) | 180 | 240 | 310 |\n| 선정(명) | 80 | 100 | 120 |')
    assert s['chart']['labels'] == ['2024년', '2025년', '2026년'] and s['chart']['series'][1] == {'name': '선정', 'data': [80, 100, 120]} and s['chart']['unit'] == '명'
    s = chart('| 월 | 방문 |\n|---|---|\n' + '\n'.join(f'| {i}월 | {i * 10} |' for i in range(1, 13)))
    assert s['chart']['type'] == 'line' and len(s['chart']['labels']) == 12
    assert chart('| 구분 | 비율 |\n|---|---|\n| 만족 | 62% |\n| 보통 | 25% |\n| 불만 | 13% |')['chart']['type'] == 'donut'
