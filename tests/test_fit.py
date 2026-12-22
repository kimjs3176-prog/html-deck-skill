"""긴 글을 넣어도 제목·큰 숫자·표가 제자리에 맞는지.  python3 -m pytest tests"""
import json
import os
import shutil
import subprocess
import sys

import pytest
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'plugin', 'skills', 'html-deck', 'scripts'))
import build  # noqa: E402

LONG = '처리 기간을 줄이고 신청 창구를 하나로 모아 주민이 한 번만 방문하게'
DECK = {'slides': [
    {'layout': 'cover', 'title': LONG + ' 하는 사업 추진계획(안)', 'who': ['홍길동', '기획팀'], 'lead': LONG, 'en': 'Service Improvement Plan'},
    {'layout': 'table', 'title': LONG, 'columns': ['사업명', '부서', '예산(백만원)', '비고'],
     'rows': [[f'{i}번째 창구 통합 사업', '기획팀', '1,234', '신규 과제'] for i in range(8)]},
    {'layout': 'stats', 'title': LONG, 'items': [{'value': '1,234,567', 'unit': '백만원', 'label': '총사업비'}] * 3 + [{'value': '40억', 'unit': '원', 'label': '첫해'}]},
    {'layout': 'infographic', 'type': 'pyramid', 'title': '층', 'items': [{'title': '위'}, {'title': '가운데'}, {'title': '아래'}]},
]}


def test_long_text_fits(tmp_path):
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    y = tmp_path / 'd.yaml'
    y.write_text(yaml.safe_dump(DECK, allow_unicode=True), encoding='utf-8')
    themes = ['classic', 'briefing', 'route', 'keynote', 'editorial']
    files = [build.build(str(y), str(tmp_path / f'{t}.html'), t, warn=lambda m: None)[0] for t in themes]
    r = subprocess.run(['node', os.path.join(HERE, 'fit.js'), *files], capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr[-800:]
    for t, got in zip(themes, json.loads(r.stdout)):
        assert got == {'cover': True, 'titleLines': 1, 'table': True, 'pyramid': True, 'even': True, 'nums': True}, t


def test_text_goes_into_pdf_and_editable_pptx(tmp_path):
    """PDF 에서 글을 찾고, 파워포인트에서 글을 고칠 수 있어야 한다."""
    pptx = pytest.importorskip('pptx')
    pypdf = pytest.importorskip('pypdf')
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    y = tmp_path / 'd.yaml'
    y.write_text('title: 새 창구\nslides:\n  - {layout: cover, title: "창구를\\n==하나로== 모읍니다"}\n'
                 '  - {layout: stats, title: 줄어든 시간, items: [{value: "3.2", unit: 배, label: 빨라진 처리}], notes: 여기서 잠깐}\n', encoding='utf-8')
    h = build.build(str(y), str(tmp_path / 'd.html'), 'keynote', warn=lambda m: None)[0]
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(build.__file__), 'export.py'), h, '--pdf', str(tmp_path / 'd.pdf'), '--pptx-edit', str(tmp_path / 'd.pptx')],
                       capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr[-800:]
    pdf = pypdf.PdfReader(str(tmp_path / 'd.pdf'))
    assert '하나로 모읍니다' in pdf.pages[0].extract_text() and pdf.metadata.title == '새 창구' and pdf.outline[1]['/Title'] == '줄어든 시간'
    a, b = pptx.Presentation(str(tmp_path / 'd.pptx')).slides
    assert a.shapes.title.text_frame.text.replace('\v', '\n') == '창구를\n하나로 모읍니다'
    assert '3.2배' in [s.text_frame.text for s in b.shapes] and b.notes_slide.notes_text_frame.text == '여기서 잠깐'
    assert not [s for s in b.shapes if s.shape_type == 13]          # 그림은 배경이라 글을 고를 때 걸리지 않는다


def test_charts_stay_editable_in_pptx(tmp_path):
    """차트는 그림이 아니라 값을 고칠 수 있는 파워포인트 차트로 나오고, XML 차례가 규격에 맞아야 한다."""
    pptx = pytest.importorskip('pptx')
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    ch = lambda t, d, **k: {'layout': 'chart', 'title': t, 'chart': dict({'type': t, 'labels': ['가', '나', '다'], 'series': d}, **k)}   # noqa: E731
    one, two = [{'name': '값', 'data': [12.5, 8, 5]}], [{'name': '우리', 'data': [10, 22, 35]}, {'name': '평균', 'data': [12, 15, 17]}]
    y = tmp_path / 'd.yaml'
    y.write_text(yaml.safe_dump({'slides': [ch('bar', one, unit='건', highlight=0), ch('hbar', two), ch('line', two, unit='%'), ch('donut', one, unit='%'), ch('bar', [{'name': '이익', 'data': [-12, None, 9]}]), ch('hbar', two, unit='명', stack=True)]}, allow_unicode=True), encoding='utf-8')
    h = build.build(str(y), str(tmp_path / 'd.html'), 'classic', warn=lambda m: None)[0]
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(build.__file__), 'export.py'), h, '--pdf', str(tmp_path / 'd.pdf'), '--pptx-edit', str(tmp_path / 'd.pptx')], capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr[-800:]
    charts = [[s.chart for s in sl.shapes if s.has_chart] for sl in pptx.Presentation(str(tmp_path / 'd.pptx')).slides]
    assert [len(c) for c in charts] == [1] * 6
    bar, hbar, line, donut, loss, pile = (c[0] for c in charts)
    assert loss.plots[0].series[0].values == (-12, None, 9) and 'LOW' in str(loss.category_axis.tick_label_position)      # 음수·빈 값, 항목 이름은 맨 아래
    assert list(bar.plots[0].categories) == ['가', '나', '다'] and bar.plots[0].series[0].values == (12.5, 8, 5)
    assert [s.name for s in line.plots[0].series] == ['우리', '평균'] and hbar.category_axis.reverse_order and line.has_legend and not bar.has_legend
    order = ['idx', 'delete', 'layout', 'tx', 'numFmt', 'spPr', 'txPr', 'dLblPos', 'showLegendKey', 'showVal', 'showCatName', 'showSerName', 'showPercent', 'showBubbleSize', 'separator']
    assert 'STACKED' in str(pile.chart_type) and pile.plots[0].overlap == 100 and list(pile.plots[0].categories)[0] == '가\n합계 22'
    for c in (bar, hbar, line, donut, loss, pile):
        for e in c._chartSpace.iter('{*}dLbl', '{*}dLbls'):
            at = [order.index(x.tag.split('}')[1]) for x in e if x.tag.split('}')[1] in order]
            assert at == sorted(at)
    assert not list(donut._chartSpace.iter('{*}dLblPos'))          # 도넛에 자리를 적으면 파워포인트가 파일을 고치려 든다


def test_tables_stay_editable_and_emphasis_keeps_cells_whole(tmp_path):
    """표는 줄을 더할 수 있는 파워포인트 표로 나오고, 칸 속 ==강조== 는 글을 쪼개지 않는다."""
    pptx = pytest.importorskip('pptx')
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    y = tmp_path / 'd.yaml'
    y.write_text(yaml.safe_dump({'slides': [{'layout': 'table', 'kicker': '한눈에 ==보는== 표', 'title': '표', 'columns': ['시기', '할 일', '확인'], 'rows': [['3월', '방이 많으면 ==정보화팀==에 알려 주세요', True], ['4월', '내려받기', False]]}]}, allow_unicode=True), encoding='utf-8')
    h = build.build(str(y), str(tmp_path / 'd.html'), 'classic', warn=lambda m: None)[0]
    page = open(h, encoding='utf-8').read()
    assert '<span>방이 많으면 <em class="hl">정보화팀</em>에 알려 주세요</span>' in page and '<span>한눈에 <em class="hl">보는</em> 표</span>' in page
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(build.__file__), 'export.py'), h, '--pptx-edit', str(tmp_path / 'd.pptx')], capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr[-800:]
    sl = pptx.Presentation(str(tmp_path / 'd.pptx')).slides[0]
    t = next(s.table for s in sl.shapes if s.has_table)
    assert [[c.text for c in r.cells] for r in t.rows] == [['시기', '할 일', '확인'], ['3월', '방이 많으면 정보화팀에 알려 주세요', '✓'], ['4월', '내려받기', '—']]
    assert not any(s.has_text_frame and '정보화팀' in s.text_frame.text for s in sl.shapes)      # 글상자로 한 번 더 나오지 않는다


def test_check_sees_clipped_text_and_columns_stay_even(tmp_path):
    """카드 밖으로 나가 잘린 글을 점검이 잡아내고, 끝 두 어절이 길어도 칸을 밀거나 잘리지 않는다."""
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    long = [{'title': t} for t in ('사내 포털에서 설치 파일을 받습니다', '사번과 비밀번호로 로그인합니다', '휴대전화 인증을 합니다', '부서 대화방에 들어갑니다')]
    y = tmp_path / 'd.yaml'
    y.write_text(yaml.safe_dump({'slides': [{'layout': 'cards', 'title': '카드', 'cards': long}, {'layout': 'steps', 'title': '차례', 'items': long}]}, allow_unicode=True), encoding='utf-8')
    h = build.build(str(y), str(tmp_path / 'd.html'), 'classic', warn=lambda m: None)[0]
    check = lambda f: subprocess.run(['node', os.path.join(os.path.dirname(build.__file__), 'check.js'), f], capture_output=True, text=True, timeout=110)   # noqa: E731
    r = check(h)
    assert r.returncode == 0 and '문제 0개' in r.stdout, r.stdout
    page = open(h, encoding='utf-8').read()
    bad = tmp_path / 'bad.html'
    bad.write_text(page.replace('</head>', '<style>.card.deck h3{white-space:nowrap!important}</style></head>', 1), encoding='utf-8')
    r = check(str(bad))
    assert r.returncode == 1 and '1장 잘림' in r.stdout, r.stdout
    assert subprocess.run(['node', os.path.join(os.path.dirname(build.__file__), 'check.js'), h, '--slides', '1'], capture_output=True, text=True).returncode == 2


def test_editable_pptx_keeps_gradient_titles_and_underlines(tmp_path):
    """바탕을 글자 모양으로 오려 낸 제목(orbit)도 글로 옮기고, 강조 밑줄(grid)은 글과 함께 움직이는 진짜 밑줄로."""
    pptx = pytest.importorskip('pptx')
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    y = tmp_path / 'd.yaml'
    y.write_text('title: 새 창구\nslides:\n  - {layout: cover, title: "창구를 모읍니다"}\n  - {layout: cards, title: "셋을 ==하나로==", cards: [{title: 접수}, {title: 심사}]}\n', encoding='utf-8')
    got = {}
    for th in ('orbit', 'grid'):
        h = build.build(str(y), str(tmp_path / f'{th}.html'), th, warn=lambda m: None)[0]
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(build.__file__), 'export.py'), h, '--pptx-edit', str(tmp_path / f'{th}.pptx')], capture_output=True, text=True, timeout=110)
        assert r.returncode == 0, r.stderr[-800:]
        got[th] = list(pptx.Presentation(str(tmp_path / f'{th}.pptx')).slides)
    t = got['orbit'][0].shapes.title
    assert t.text_frame.text == '창구를 모읍니다' and t.top > 0 and str(t.text_frame.paragraphs[0].runs[0].font.color.rgb) == 'FFFFFF'
    runs = {r.text.strip(): r._r.rPr.get('u') for r in got['grid'][1].shapes.title.text_frame.paragraphs[0].runs}
    assert runs == {'셋을': None, '하나로': 'heavy'}
    # 색을 섞어 만든 글씨(color-mix)와 원근이 남은 카드의 글도 빠지지 않는다
    y.write_text('title: 새 창구\nslides:\n  - {layout: infographic, type: cycle, title: 도는 구조, items: [{title: 수집}, {title: 분석}, {title: 실행}]}\n'
                 '  - {layout: infographic, type: versus, title: 견주기, left: {name: 전}, right: {name: 후}, rows: [{label: 시간, left: 48, right: 15, unit: 분}, {label: 인력, left: 5, right: 2, unit: 명}]}\n', encoding='utf-8')
    for th in ('stage', 'launch'):
        h = build.build(str(y), str(tmp_path / f'{th}.html'), th, warn=lambda m: None)[0]
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(build.__file__), 'export.py'), h, '--pptx-edit', str(tmp_path / f'{th}.pptx')], capture_output=True, text=True, timeout=110)
        assert r.returncode == 0, r.stderr[-800:]
        a, b = pptx.Presentation(str(tmp_path / f'{th}.pptx')).slides
        assert {'수집', '분석', '실행'} <= {s.text_frame.text for s in a.shapes} and {'48분', '15분', '2명'} <= {s.text_frame.text for s in b.shapes}, th


def test_long_text_keeps_branch_and_spotlight_in_place(tmp_path):
    """갈래길 상자는 줄이 늘어도 선 위에, 큰 그림은 제목이 두 줄이어도 제목 아래에."""
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    deck = {'slides': [
        {'layout': 'infographic', 'type': 'branch', 'title': '갈래', 'start': {'title': '상담 완료 함께 준비합니다', 'text': '조건 확인을 마친 새로운 방식으로'}, 'ask': '두 곳 이상?', 'end': '사용 시작 함께 준비합니다',
         'paths': [{'label': 'A', 'text': '바로 설치합니다', 'steps': [{'title': '한 곳 설치'}]}, {'label': 'B', 'text': '확인한 뒤 넓힙니다', 'steps': [{'title': '시범 설치 함께 준비합니다'}, {'title': '나머지 확대 함께 준비합니다'}]}]},
        {'layout': 'spotlight', 'title': LONG + ' 바꾸는 새로운 방식의 접수 단말기', 'image': 'none.png', 'caption': LONG, 'specs': [{'value': '3', 'unit': '분', 'label': '시간'}, {'value': '1', 'unit': '곳', 'label': '창구'}]}]}
    y = tmp_path / 'd.yaml'
    y.write_text(yaml.safe_dump(deck, allow_unicode=True), encoding='utf-8')
    files = [build.build(str(y), str(tmp_path / f'{t}.html'), t, warn=lambda m: None)[0] for t in ('keynote', 'classic')]
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1920,height:1080}}),o=[];
for(const f of process.argv.slice(1)){const g=async(n,fn)=>{await p.goto('file://'+f+'?still&nomenu&s='+n);await p.waitForTimeout(1500);return p.evaluate(fn)};
o.push(await g(1,()=>{const s=document.querySelector('.slide.on'),c=e=>{const q=e.getBoundingClientRect();return q.top+q.height/2},k=c(s.querySelector('.ig-branch')),e=s.querySelector('.be'),r=document.createRange();r.selectNodeContents(e);
const bn=[...s.querySelectorAll('.bn')].map(x=>x.getBoundingClientRect());return [Math.abs(c(s.querySelector('.bn.s'))-k)<2,r.getBoundingClientRect().width<e.getBoundingClientRect().width,s.querySelectorAll('.bt')[1].getBoundingClientRect().top>=bn[bn.length-1].bottom-2]}));
o.push(await g(2,()=>{const s=document.querySelector('.slide.on');return s.querySelector('.hero').getBoundingClientRect().top>=s.querySelector('.title').getBoundingClientRect().bottom-1}))}
console.log(JSON.stringify(o));await b.close()})()"""
    r = subprocess.run(['node', '-e', js, *files], capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr[-800:]
    assert json.loads(r.stdout) == [[True, True, True], True] * 2


def test_compare_columns_share_one_alignment():
    import re
    from types import SimpleNamespace
    t = build.L_table({'highlight': 2, 'columns': ['항목', '가', '나', '다'], 'rows': [['값', '정액과 경상을 함께 내는 방식', '협의', '별도'], ['기간', '3년', '5년', '과제 기간이 끝나는 날까지']]}, SimpleNamespace())
    cls = [re.findall(r'<div class="td(?: hc)?([^"]*)">', row) for row in t.split('class="tr ')[1:]]
    assert all(len(set(c[1:])) == 1 for c in cls)


def test_network_names_fit_and_check_sees_covered_text(tmp_path):
    """관계도: 긴 이름은 접혀 동그라미 안에, 원고 순서대로 12시부터. check.js 는 겹치고 가려지고 밖으로 나간 글을 알린다."""
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    y = tmp_path / 'd.yaml'
    y.write_text('title: 시험\nslides:\n'
                 '  - {layout: network, title: 엮기, center: 하나로 모은 자료 창고, nodes: [신청 자료와 이력, 현장점검기록시스템, 예산, 시세]}\n'
                 '  - {layout: infographic, type: lanes, title: 역할, cols: [상담, 확인, 계약], rows: [{name: 신청하는 농업인과 단체 대표자, cells: [상담 신청, 확인]}, {name: 담당자, cells: [안내]}]}\n', encoding='utf-8')
    f = build.build(str(y), str(tmp_path / 'd.html'), 'classic', warn=lambda m: None)[0]
    chk = os.path.join(os.path.dirname(build.__file__), 'check.js')
    r = subprocess.run(['node', chk, f, '--no-contrast'], capture_output=True, text=True, timeout=110)
    assert '문제 0개' in r.stdout, r.stdout
    h = open(f, encoding='utf-8').read()
    # 이름표를 넓혀 첫 칸을 덮고, 동그라미를 줄이고, 칸 머리와 번호를 겹쳐 본다
    open(f, 'w', encoding='utf-8').write(h.replace('</head>', '<style>.nd circle{r:24px!important}.ig-lanes .ln{max-width:none!important;width:620px;text-align:right!important}.ig-lanes .lh b{margin-bottom:-44px!important}</style></head>', 1))
    r = subprocess.run(['node', chk, f, '--no-contrast'], capture_output=True, text=True, timeout=110)
    for word in ('1장 도형 밖 글', '2장 가려진 글', '2장 글 겹침'):
        assert word in r.stdout, r.stdout


def test_long_numbers_stay_on_one_line_and_inside_rings(tmp_path):
    """견줌 표의 긴 수가 숫자 중간에서 줄이 바뀌거나 막대에 가려지지 않고, 고리 안의 수가 고리에 닿지 않는다."""
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    y = tmp_path / 'd.yaml'
    y.write_text(yaml.safe_dump({'slides': [
        {'layout': 'versus', 'title': '차이', 'left': {'name': '전'}, 'right': {'name': '후'}, 'rows': [{'label': '면적', 'left': 1250000, 'right': 3, 'unit': '㎡'}, {'label': '사고', 'left': 14, 'right': 0, 'unit': '건'}]},
        {'layout': 'rings', 'title': '끝', 'items': [{'value': 0, 'label': '재발률'}, {'value': 99.97, 'label': '가동률'}, {'value': 100, 'label': '참여율'}, {'value': 5, 'label': '불량률'}]}]}, allow_unicode=True), encoding='utf-8')
    h = build.build(str(y), str(tmp_path / 'd.html'), 'classic', warn=lambda m: None)[0]
    assert open(h, encoding='utf-8').read().count('style="stroke:transparent"') == 1      # 0%에는 점도 남기지 않는다
    check = lambda f: subprocess.run(['node', os.path.join(os.path.dirname(build.__file__), 'check.js'), f], capture_output=True, text=True, timeout=60).stdout   # noqa: E731
    assert '문제 0개' in check(h)
    bad = tmp_path / 'bad.html'                                   # 일부러 좁혀 숫자가 끊기게 하면 점검이 잡는다
    bad.write_text(open(h, encoding='utf-8').read().replace('</head>', '<style>.ig-versus .vb .vs.l .vv{width:60px!important;white-space:normal!important;overflow-wrap:anywhere!important}</style></head>', 1), encoding='utf-8')
    assert '1장 끊긴 숫자: 1,250,000' in check(str(bad))
