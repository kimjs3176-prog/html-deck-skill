"""PDF 초안 읽기: 제목·목록·표·줄바꿈을 글자 자리와 그은 선으로 되살리는지"""
import os
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'plugin', 'skills', 'html-deck', 'scripts'))
import draft  # noqa: E402
import readpdf  # noqa: E402


def test_neat_and_join():
    assert readpdf.neat('작은도서관 14 곳 가운데 5 곳, 21 %') == '작은도서관 14곳 가운데 5곳, 21%'
    assert readpdf.neat('2027 명단공개 안내') == '2027 명단공개 안내'
    assert readpdf.join('사실로 조사', '했다.') == '사실로 조사했다.' and readpdf.join('먼저 해', '봅니다.') == '먼저 해 봅니다.'


def test_grid_with_merged_cells():
    # 2열 머리가 합쳐진 3×3 표. 첫 칸은 세로로 합침
    hs = [(0, 0, 300), (20, 100, 300), (40, 0, 300), (60, 0, 300)]
    vs = [(0, 0, 60), (100, 0, 60), (200, 20, 60), (300, 0, 60)]
    w = lambda x, y, t: (x, y, x + 20, y + 10, t)   # noqa: E731
    tabs, left = readpdf.grids(hs, vs, [w(40, 15, '항목'), w(190, 5, '금액'), w(140, 25, '올해'), w(240, 25, '내년'), w(40, 45, '인건비'), w(140, 45, '12'), w(240, 45, '15'), w(40, 90, '바깥')])
    assert tabs[0][3] == [['항목', '금액', ''], ['항목', '올해', '내년'], ['인건비', '12', '15']]
    assert [x[4] for x in left] == ['바깥']
    assert readpdf.grids([(0, 0, 100), (50, 0, 100)], [(0, 0, 50), (100, 0, 50)], [w(5, 5, '상자')]) == ([], [w(5, 5, '상자')])      # 네모 하나는 표가 아니다


@pytest.fixture
def pdf(tmp_path):
    if not shutil.which('pdftotext') or not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('poppler·Playwright 없음')

    def make(body, css='@page{size:A4;margin:20mm}'):
        src, out = tmp_path / 'a.html', tmp_path / 'a.pdf'
        src.write_text(f'<meta charset=utf-8><style>{css}body{{font:15px/1.7 sans-serif;word-break:break-all;text-align:justify}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #555;padding:4px}}.b{{font-weight:700;font-size:19px}}</style>{body}', encoding='utf-8')
        subprocess.run(['node', '-e', "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage();await p.goto('file://'+process.argv[1]);await p.pdf({path:process.argv[2],preferCSSPageSize:true});await b.close()})()", str(src), str(out)], check=True, timeout=60)
        return draft.read_any(str(out))
    return make


def test_report_pdf(pdf):
    long = '마을버스 노선은 2015년에 정한 뒤 한 번도 고치지 않아 새로 들어선 아파트 단지와 학교를 지나지 않고 있음. 지난해 접수된 교통 민원 가운데 512건이 버스 노선과 배차 간격에 관한 것이었음'
    got = pdf(f'''<h1 style="text-align:center">노선 개편 계획</h1><p>2027. 3. 12.(금) / 교통과</p>
<table style="width:auto"><tr><td class=b>Ⅰ</td><td class=b>추진 배경</td></tr></table><div>○ {long}</div><div style="margin-left:30px">- 배차 간격 22분</div>
<div class=b>Ⅱ. 추진 내용</div><table><tr><th rowspan=2>노선</th><th colspan=2>간격(분)</th></tr><tr><th>현재</th><th>개편</th></tr><tr><td>1번</td><td>22</td><td>12</td></tr><tr><td>2번</td><td>25</td><td>15</td></tr></table>
<div class=b>Ⅲ. 할 일</div><div>1. 설명회</div><div>2. 시범 운행</div>''')
    assert got[0] == ('h', 0, '노선 개편 계획') and got[1][2] == '2027. 3. 12.(금) / 교통과'
    assert [b[2] for b in got if b[0] == 'h'][1:] == ['추진 배경', '추진 내용', '할 일']
    li = [b[1:] for b in got if b[0] == 'li']
    assert li[0][0] == 1 and li[0][1].replace(' ', '') == long.replace(' ', '')                     # 줄바꿈된 글이 한 항목
    assert li[1:] == [(2, '배차 간격 22분'), (1, '설명회'), (1, '시범 운행')]
    assert next(b[2] for b in got if b[0] == 'table') == [['노선', '간격(분)', ''], ['노선', '현재', '개편'], ['1번', '22', '12'], ['2번', '25', '15']]


def test_slide_pdf(pdf):
    page = '<section style="break-after:page"><h1>{}</h1>{}</section>'
    got = pdf(page.format('사업 보고', '<p>기획팀</p>') + page.format('주요 성과', '<p>• 계약 24건</p><p style="margin-left:40px">• 8건 늘어남</p><p>• 만족도 91점</p>') + page.format('절차', '<div style="display:flex;justify-content:space-around"><b>접수</b><b>검토</b><b>승인</b></div>'),
              '@page{size:960px 540px;margin:40px}')
    assert got == [('h', 0, '사업 보고'), ('sub', 0, '기획팀'), ('li', 0, '주요 성과'), ('li', 1, '계약 24건'), ('li', 2, '8건 늘어남'), ('li', 1, '만족도 91점'), ('li', 0, '절차'), ('li', 1, '접수'), ('li', 1, '검토'), ('li', 1, '승인')]


def test_bad_pdf_says_why(tmp_path):
    if not shutil.which('pdftotext'):
        pytest.skip('poppler 없음')
    p = tmp_path / 'x.pdf'
    p.write_bytes(b'not a pdf')
    with pytest.raises(SystemExit, match='손상'):
        draft.read_any(str(p))


def test_two_columns_and_table_over_pages(pdf):
    say = lambda t, n: ''.join(f'<p>{t} {i}번째 문장은 단의 너비를 채울 만큼 넉넉히 길게 적은 글입니다.</p>' for i in range(n))   # noqa: E731
    rows = ''.join(f'<tr><td>{i}</td><td>과제 {i}</td></tr>' for i in range(60))
    got = pdf(f'<h1 style="text-align:center">두 단 논문</h1><div style="columns:2;column-gap:26px"><h2>1. 서론</h2>{say("가", 6)}<h2>2. 방법</h2>{say("나", 6)}</div><h2>3. 표</h2><table><thead><tr><th>번호</th><th>이름</th></tr></thead>{rows}</table>')
    text = [b[2] for b in got if b[0] in 'hp']
    assert [t for t in text if len(t) < 8] == ['두 단 논문', '서론', '방법', '표']
    seen = [t[0] for t in text if '번째' in t]
    assert seen == sorted(seen)                                                    # 왼 단을 다 읽고 오른 단
    tabs = [b[2] for b in got if b[0] == 'table']
    assert len(tabs) == 1 and [r[0] for r in tabs[0]] == ['번호'] + [str(i) for i in range(60)]      # 쪽이 바뀌어도 한 표


def test_cards_in_slide_pdf(pdf):
    card = lambda n, t, s: f'<div style="width:240px"><div style="font-size:13px">{n}</div><b style="font-size:24px">{t}</b><p style="font-size:14px">{s}</p></div>'   # noqa: E731
    got = pdf('<section style="break-after:page"><h1>보고</h1></section><h1>세 단계</h1><div style="display:flex;gap:40px">' + card('01', '접수', '서류를 받음') + card('02', '심사', '두 번 봄') + card('03', '지급', '한 달 안') + '</div>', '@page{size:960px 540px;margin:40px}')
    assert got[1:] == [('li', 0, '세 단계'), ('li', 1, '접수'), ('li', 2, '서류를 받음'), ('li', 1, '심사'), ('li', 2, '두 번 봄'), ('li', 1, '지급'), ('li', 2, '한 달 안')]


def test_browser_pdf_keeps_lists_and_bold_names(pdf):
    font = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'plugin', 'skills', 'html-deck', 'vendor', 'PretendardVariable.woff2'))
    b = pdf(f'<style>@font-face{{font-family:P;font-weight:100 900;src:url(file://{font})}}body{{font:12pt P}}</style><h1>목공방 소개</h1>'
                              '<h2>하는 일</h2><p><b>가구 수리</b> 낡은 의자를 고칩니다</p><p><b>목공 수업</b> 주 2회, 한 반 8명</p>'
                              '<h2>안내</h2><ul><li>화~일 10:00~17:00</li><li>어른 3,000원</li><li>단체는 하루 전 예약</li></ul>')
    assert [x[2] for x in b if x[0] == 'p'] == ['가구 수리: 낡은 의자를 고칩니다', '목공 수업: 주 2회, 한 반 8명']
    assert [x[2] for x in b if x[0] == 'li'] == ['화~일 10:00~17:00', '어른 3,000원', '단체는 하루 전 예약']


def test_narrow_gap_between_hangul_and_digits():
    assert readpdf.stuck('3부', .2) and readpdf.stuck('제2', .2) and not readpdf.stuck('사6', .29) and not readpdf.stuck('년7', .13) and not readpdf.stuck('주목', .2)
    assert readpdf.neat('11:00 차 빌리기') == '11:00 차 빌리기' and readpdf.neat('14 곳') == '14곳'
