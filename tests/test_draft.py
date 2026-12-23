"""초안 → 뼈대: 번호 목록 · 시기 · 바뀐 수 · 단위를 원문 뜻대로 읽는지.  python3 -m pytest tests"""
import os
import re
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402
import draft  # noqa: E402


def slides(md, tmp_path, ext='md'):
    p = tmp_path / f'd.{ext}'
    p.write_text(md, encoding='utf-8')
    deck, _ = draft.make_deck(draft.read_any(str(p)), 'classic')
    y = tmp_path / 'd.yaml'
    y.write_text(draft.dump_yaml(deck, [], 'd'), encoding='utf-8')
    build.build(str(y), str(tmp_path / 'd.html'), warn=lambda m: None)      # 만든 원고는 늘 빌드돼야 함
    return deck['slides']


def pick(ss, lay):
    return next(s for s in ss if s['layout'] == lay)


def test_numbered_list_is_not_sections(tmp_path):
    ss = slides('# 보고\n## 1. 배경\n- 가\n- 나\n## 2. 내용\n1. 예측 도입 (3월)\n2. 로봇 2대 설치 (5월)\n3. 전환 (7월)\n## 3. 결과\n### 3.1 학교별 결과\n글입니다.\n', tmp_path)
    assert pick(ss, 'agenda')['items'] == ['배경', '내용', '결과']
    assert [(i['when'], i['title']) for i in pick(ss, 'steps')['items']] == [('3월', '예측 도입'), ('5월', '로봇 2대 설치'), ('7월', '전환')]
    assert any(s.get('title') == '학교별 결과' for s in ss)


def test_bullets_right_under_heading_keep_first_item(tmp_path):
    ss = slides('# 보고\n## 강점\n- 빠르다\n- 쉽다\n- 싸다\n', tmp_path)
    c = pick(ss, 'cards')
    assert c['title'] == '강점' and [x['title'] for x in c['cards']] == ['빠르다', '쉽다', '싸다']


@pytest.mark.parametrize('t,want', [
    ('2027년 1분기: 대상 선정', ('2027 1분기', '대상 선정')), ('2027년 하반기: 확대', ('2027 하반기', '확대')), ('3월 ~ 5월 채용', ('3월~5월', '채용')),
    ('2024 특허 등록', ('2024', '특허 등록')), ('2024. 3. 착수', ('2024.3', '착수')), ('2024년 10월 개통', ('2024 10월', '개통')),
    ('3개월 운영', ('', '3개월 운영')), ('2027. 3. ~ 2027. 12.', ('', '2027. 3. ~ 2027. 12.')), ('1단계 분석', ('1단계', '분석'))])
def test_when(t, want):
    assert draft.when_of(t) == want


@pytest.mark.parametrize('t,want', [
    ('예산 1억 2,000만 원', [('1억 2,000만', '원')]), ('예산 45백만 원', [('45', '백만원')]), ('3개월 운영', [('3', '개월')]),
    ('2인 1조 배치', []), ('2026년 200농가', [('200', '농가')]), ('하루 120인분', [('120', '인분')]), ('3조 원 규모', [('3조', '원')]), ('1분기 실적', [])])
def test_numbers(t, want):
    assert draft.nums_in(t) == want


def test_number_labels_read_as_words():
    lab = lambda t: draft.label_without(t, draft.nums_in(t)[0])   # noqa: E731
    assert lab('물 사용량 38% 절감') == '물 사용량 절감'
    assert lab('식자재 폐기율이 12.4%로 목표(8%)를 넘음') == '식자재 폐기율'
    assert lab('배식 대기 시간이 평균 14분') == '배식 대기 시간'


def test_changes_shares_and_mixed_units(tmp_path):
    ss = slides('계획(안)\n\nⅠ. 현황\n □ 구성\n  ○ 어른 48%, 청년 21%, 청소년 31%\nⅡ. 효과\n □ 연간 이용자 12,000명 → 18,000명\nⅢ. 결과\n □ 비교\n| 항목 | 전 | 후 |\n|---|---|---|\n| 폐기율(%) | 12.4 | 7.1 |\n| 대기(분) | 14 | 6 |\n', tmp_path, 'txt')
    igs = [s for s in ss if s['layout'] == 'infographic']
    assert [s['type'] for s in igs] == ['rings', 'versus', 'versus']
    assert [(i['label'], i['value']) for i in igs[0]['items']] == [('어른', '48'), ('청년', '21'), ('청소년', '31')]
    assert igs[1]['rows'] == [{'label': '연간 이용자', 'left': 12000, 'right': 18000, 'unit': '명'}]
    assert [r['unit'] for r in igs[2]['rows']] == ['%', '분']


def test_subheads_lone_points_and_every_table(tmp_path):
    ss = slides('계획(안)\n\nⅠ. 개요\n □ 기간: 9개월\n □ 대상: 도서관\nⅡ. 계획\n 1. 시범 운영\n  가. 대상: 3곳\n  나. 시간: 18:00~22:00\n 2. 안전\n  ○ 점검\n  ○ 교육\nⅢ. 효과\n □ 이용 편의\n', tmp_path, 'txt')
    assert pick(ss, 'agenda')['items'] == ['개요', '계획', '효과']
    assert [[c['title'] for c in s['cards']] for s in ss if s['layout'] == 'cards'] == [['기간', '대상'], ['대상', '시간'], ['점검', '교육']]
    two = slides('# 표\n## 표 둘\n| 가 | 나 |\n|---|---|\n| 1 | 글 |\n\n글\n\n| 다 | 라 |\n|---|---|\n| 2 | 글 |\n', tmp_path)
    assert sum(s['layout'] == 'table' for s in two) == 2


def test_plain_paragraphs_and_closing(tmp_path):
    ss = slides('회의 메모\n\n문의가 늘었습니다. 챗봇을 시험합니다.\n\n다음 회의는 다음 달입니다.\n\n감사합니다.\n', tmp_path, 'txt')
    assert [s['title'] for s in ss] == ['회의 메모', '문의가 늘었습니다', '다음 회의는 다음 달입니다', '감사합니다']
    assert ss[1]['lead'] == '챗봇을 시험합니다.'


def test_guides_become_steps_branch_and_lanes(tmp_path):
    ss = slides('# 신청 안내\n## 신청 절차\n- 신청서 작성: 양식은 게시판에 있음\n- 담당자 확인\n- 결과 알림\n## 금액별 결재\n- 500만원 이하: 팀장 전결\n- 500만원 초과: 부서장 결재\n'
                '## 맡은 일\n| 역할 | 신청 | 확인 | 알림 |\n|---|---|---|---|\n| 신청자 | 작성 | - |  |\n| 담당자 |  | 검토 | 발송 |\n', tmp_path)
    assert [i['title'] for i in pick(ss, 'steps')['items']] == ['신청서 작성', '담당자 확인', '결과 알림']
    br, ln = [s for s in ss if s['layout'] == 'infographic']
    assert br['type'] == 'branch' and [p['steps'] for p in br['paths']] == [['500만원 이하', '팀장 전결'], ['500만원 초과', '부서장 결재']]
    assert ln['type'] == 'lanes' and ln['cols'] == ['신청', '확인', '알림']
    assert [r['cells'] for r in ln['rows']] == [{1: '작성'}, {2: '검토', 3: '발송'}]


def test_lone_number_keeps_its_sentence(tmp_path):
    ss = slides('회의 메모\n\n문의가 늘었습니다. 결론은 챗봇을 먼저 시험하는 것입니다. 비용은 월 30만 원입니다.\n', tmp_path, 'txt')
    b = pick(ss, 'big')
    assert (b['title'], b['lead']) == ('결론은 챗봇을 먼저 시험하는 것입니다', '비용은 월 30만 원입니다')


def test_compare_never_loses_long_text(tmp_path):
    long = '손으로 적은 점검표를 모아 다시 입력하느라 하루가 걸리고 빠뜨리는 일이 잦음'
    c = pick(slides(f'# 개선\n## 바뀌는 점\n- 기존: {long}\n- 개선: 휴대전화로 바로 입력\n', tmp_path), 'compare')
    assert c['before']['items'] == [long] and 'items' not in c['after']


def test_section_slides_only_when_parts_hold_several_slides(tmp_path):
    one = slides('# 보고\n## 가나\n- 하나\n- 둘\n## 다라\n- 셋\n- 넷\n## 마바\n- 다섯\n- 여섯\n', tmp_path)
    assert [s['layout'] for s in one] == ['cover', 'agenda', 'cards', 'cards', 'cards', 'ending']      # 같은 제목이 두 장 이어지지 않게
    two = slides('# 보고\n' + ''.join(f'## {h}\n### {h} 하나\n- 가\n- 나\n### {h} 둘\n- 다\n- 라\n' for h in ('배경', '내용', '결과')), tmp_path)
    assert [(s['no'], s['title']) for s in two if s['layout'] == 'section'] == [('01', '배경'), ('02', '내용'), ('03', '결과')]


def test_table_cells_and_rows_survive(tmp_path):
    ss = slides('# 보고\n## 개요\n| 구분 | 내용 |\n|---|---|\n| 사업비 | 48억원(국비 24, 지방비 14, 자부담 10) |\n| 지원 | 제어기, 양액기, 보온커튼 |\n', tmp_path)
    t = pick(ss, 'table')
    assert t['rows'] == [['사업비', '48억원(국비 24, 지방비 14, 자부담 10)'], ['지원', '제어기, 양액기, 보온커튼']]
    assert '지원 | 제어기, 양액기, 보온커튼' in t['notes']
    ss = slides('# 보고\n## 목록\n| 이름 | 설명 |\n|---|---|\n' + ''.join(f'| 항목{i} | 설명{i} |\n' for i in range(17)), tmp_path)
    ts = [s for s in ss if s['layout'] == 'table']
    assert [s['title'] for s in ts] == ['목록 (1/3)', '목록 (2/3)', '목록 (3/3)'] and [r[0] for s in ts for r in s['rows']] == [f'항목{i}' for i in range(17)]


def test_plain_text_heads_faq_and_ordered_days(tmp_path):
    ss = slides('새 직원 안내\n\n첫 주에 할 일\n첫째 날에는 사원증을 받습니다. 반나절이면 나옵니다.\n둘째 날에는 보안 교육을 듣습니다.\n\n'
                '자주 묻는 질문\nQ. 휴가는 언제부터 쓰나요?\nA. 한 달 뒤부터 월 1일씩 생깁니다.\nQ. 재택이 되나요?\nA. 수습 뒤 주 2회까지 됩니다.\n', tmp_path, 'txt')
    assert [s['layout'] for s in ss] == ['cover', 'steps', 'cards', 'ending']
    assert [(i['when'], i['title'], i.get('text')) for i in ss[1]['items']] == [('첫째 날', '사원증을 받습니다', '반나절이면 나옵니다.'), ('둘째 날', '보안 교육을 듣습니다', None)]
    assert ss[2]['title'] == '자주 묻는 질문' and ss[2]['cards'][0] == {'icon': 'chat', 'title': '휴가는 언제부터 쓰나요?', 'text': '한 달 뒤부터 월 1일씩 생깁니다.'}


def test_yearly_values_and_contact(tmp_path):
    ss = slides('# 보고\n## 실적\n2023년 32호, 2024년 58호, 2025년 85호로 늘었다.\n## 할 일\n- 가\n- 나\n## 문의\n운영팀 / 내선 1234\n', tmp_path)
    c = pick(ss, 'chart')
    assert c['title'] == '실적' and c['chart']['labels'] == ['2023', '2024', '2025'] and c['chart']['series'][0]['data'] == [32, 58, 85] and c['chart']['unit'] == '호'
    assert ss[-1]['layout'] == 'ending' and ss[-1]['lead'] == '운영팀 / 내선 1234'


def test_month_range_and_share_label():
    assert draft.when_of('7~10월: 설치 및 시운전') == ('7~10월', '설치 및 시운전')
    assert draft.label_without('난방비가 경영비의 38%를 차지함', ('38', '%')) == '경영비 중 난방비'


def test_minutes_become_tables_and_named_agendas(tmp_path):
    ss = slides('제3차 회의록\n\n일시: 2027. 2. 14. 14:00\n장소: 3층 회의실\n참석: 위원장 외 8명\n\n안건 1. 결산 승인\n- 원안대로 의결\n- 이월금은 적립\n\n'
                '결정 사항\n1. 결산안을 총회에 올린다 (담당: 총무팀, 3월 10일까지)\n2. 창구 시안을 만든다 (담당: 전산팀, 2월 28일까지)\n\n끝.\n', tmp_path, 'txt')
    a, b = [s for s in ss if s['layout'] == 'table']
    assert a['title'] == '개요' and a['rows'][1] == ['장소', '3층 회의실']
    assert b['title'] == '결정 사항' and b['columns'] == ['할 일', '담당', '기한'] and b['rows'][0] == ['결산안을 총회에 올린다', '총무팀', '3월 10일까지']
    assert any(s.get('title') == '안건 1. 결산 승인' for s in ss)


def test_tagged_items_and_named_values(tmp_path):
    ss = slides('계획(안)\n\n□ 배경\n ○ 정원 80명 대비 현원 62명으로 충원율 77.5%\n ○ 야간 수요 증가(’24년 12명 → ’26년 31명)\n ○ 만족도 조사 결과 급식(82점), 시설(71점), 통학(64점)\n□ 문제점\n ○ (시설) 바닥재 노후\n ○ (인력) 교사 2명으로 기준 미달\n'
                '□ 방안\n ○ (시설) 바닥재 교체\n  - 예산: 45백만원\n ○ (인력) 교사 3명 채용\n  - 예산: 96백만원\n□ 효과\n ○ 만족도 76점 → 88점\n\n※ 붙임: 일정표 1부.  끝.\n', tmp_path, 'txt')
    st = pick(ss, 'stats')
    assert [(i['value'], i['unit'], i['label']) for i in st['items']] == [('77.5', '%', '충원율'), ('31', '명', '야간 수요 증가')]
    ch = pick(ss, 'chart')
    assert ch['title'] == '만족도 조사 결과' and ch['chart']['labels'] == ['급식', '시설', '통학'] and ch['chart']['highlight'] == 0
    assert [(c['title'], c['text']) for c in pick(ss, 'cards')['cards']] == [('시설', '바닥재 노후'), ('인력', '교사 2명으로 기준 미달')]
    assert pick(ss, 'plan')['items'][1] == {'no': '02', 'title': '인력', 'points': ['교사 3명 채용', '예산: 96백만원']}
    assert next(s for s in ss if s.get('type') == 'versus')['rows'][0]['label'] == '만족도'
    assert '붙임' not in str(ss)


def test_markdown_marks_greeting_and_images(tmp_path):
    from PIL import Image
    Image.new('RGB', (40, 30), 'red').save(tmp_path / 'a.png')
    ss = slides('# 제안\n\n안녕하세요. 지원팀입니다. 오늘은 제안을 드립니다.\n\n## 위험\n- **잘못된 답변**: 근거를 [문서](http://x.y)로 보여 주고, 낮으면 넘김\n- **개인정보**: 저장 전에 가림\n\n## 화면\n![시안 첫 화면](a.png)\n', tmp_path)
    assert ss[0]['notes'].startswith('안녕하세요') and not any('안녕' in str(s.get('title')) for s in ss)
    assert pick(ss, 'cards')['cards'][0]['title'] == '잘못된 답변' and pick(ss, 'cards')['cards'][0]['text'] == '근거를 문서로 보여 주고, 낮으면 넘김'
    assert pick(ss, 'photos')['photos'] == [{'src': 'a.png', 'caption': '시안 첫 화면'}]


@pytest.mark.parametrize('w,want', [('만족도', '만족도'), ('평가', '평가'), ('회의', '회의'), ('폐기율이', '폐기율'), ('농가는', '농가'), ('사업 결과', '사업 결과'), ('차이', '차이'), ('비용을', '비용')])
def test_josa(w, want):
    assert draft.strip_josa(w) == want


def test_split_head_never_cuts_inside_a_word():
    for t in ('기존 회원 추천 시 가입비를 면제한다', '온라인으로 신청하고 결과를 문자로 받는다'):
        h, tail = draft._split_head(t, 14)
        assert (h.rstrip('…') + ' ' + tail) == t


def test_category_table_marks_the_largest_not_the_last(tmp_path):
    c = pick(slides('# 표\n## 예산\n| 항목 | 금액(백만원) |\n|---|---|\n| 시설 개선비 | 45 |\n| 인력 운영비 | 96 |\n| 통학 | 38 |\n', tmp_path), 'chart')
    assert c['chart']['highlight'] == 1


HWPX = {
    'Contents/header.xml': '<h xmlns:hh="x"><hh:style id="3" type="PARA" name="개요 1"/><hh:style id="0" type="PARA" name="바탕글"/></h>',
    'Contents/content.hpf': '<p xmlns:o="x"><o:item id="image1" href="BinData/image1.png" media-type="image/png"/></p>',
    'Contents/section0.xml': '<s xmlns:hp="x"><hp:p><hp:run><hp:tbl><hp:tr><hp:tc><hp:p><hp:t>사업 계획</hp:t></hp:p></hp:tc></hp:tr></hp:tbl></hp:run></hp:p>'
                             '<hp:p styleIDRef="3"><hp:run><hp:t>1. 개요</hp:t></hp:run></hp:p>'
                             '<hp:p styleIDRef="0"><hp:run><hp:tbl><hp:tr><hp:tc><hp:cellAddr colAddr="0" rowAddr="0"/><hp:p><hp:t>구분</hp:t></hp:p></hp:tc><hp:tc><hp:cellAddr colAddr="1" rowAddr="0"/><hp:p><hp:t>항목</hp:t></hp:p></hp:tc></hp:tr>'
                             '<hp:tr><hp:tc><hp:cellAddr colAddr="0" rowAddr="1"/><hp:cellSpan colSpan="1" rowSpan="2"/><hp:p><hp:t>시설</hp:t></hp:p></hp:tc><hp:tc><hp:cellAddr colAddr="1" rowAddr="1"/><hp:p><hp:t>창</hp:t></hp:p></hp:tc></hp:tr>'
                             '<hp:tr><hp:tc><hp:cellAddr colAddr="1" rowAddr="2"/><hp:p><hp:t>문</hp:t></hp:p></hp:tc></hp:tr></hp:tbl></hp:run></hp:p>'
                             '<hp:p styleIDRef="3"><hp:run><hp:t>2. 화면</hp:t></hp:run></hp:p><hp:p><hp:run><hp:pic><hp:img binaryItemIDRef="image1"/></hp:pic></hp:run></hp:p></s>',
}


def test_hwpx_styles_merged_cells_boxes_and_pictures(tmp_path):
    import io
    import zipfile
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (300, 200), 'green').save(buf, 'PNG')
    with zipfile.ZipFile(tmp_path / 'd.hwpx', 'w') as z:
        for k, v in HWPX.items():
            z.writestr(k, v)
        z.writestr('BinData/image1.png', buf.getvalue())
    bs = draft.read_any(str(tmp_path / 'd.hwpx'), str(tmp_path / 'm'))
    assert bs[0] == ('p', 0, '사업 계획') and bs[1] == ('h', 1, '개요') and bs[3] == ('h', 1, '화면')
    assert bs[2][2] == [['구분', '항목'], ['시설', '창'], ['시설', '문']]
    assert os.path.isfile(bs[4][2][1])


def test_powerpoint_slides_keep_titles_charts_and_notes(tmp_path):
    pptx = pytest.importorskip('pptx')
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    P = pptx.Presentation()
    a = P.slides.add_slide(P.slide_layouts[0])
    a.shapes.title.text, a.placeholders[1].text = '사업 보고', '기획팀'
    a.notes_slide.notes_text_frame.text = '인사 먼저'
    b = P.slides.add_slide(P.slide_layouts[1])
    b.shapes.title.text, b.placeholders[1].text = '추진 배경', '신청이 늘어남\n창구가 한 곳뿐임'
    b.notes_slide.notes_text_frame.text = '사례를 말한다'
    c = P.slides.add_slide(P.slide_layouts[5])
    c.shapes.title.text = '연도별 실적'
    d = CategoryChartData()
    d.categories = ['2024', '2025', '2026']
    d.add_series('건수', (120, 180, 260))
    c.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, 0, 0, 5000000, 3000000, d)
    P.slides.add_slide(P.slide_layouts[0]).shapes.title.text = '감사합니다'
    P.save(tmp_path / 'o.pptx')
    ss = draft.make_deck(draft.read_any(str(tmp_path / 'o.pptx')), 'classic')[0]['slides']
    assert [s['layout'] for s in ss] == ['cover', 'cards', 'chart', 'ending']
    assert ss[0]['lead'] == '기획팀' and ss[0]['notes'] == '인사 먼저' and ss[1]['notes'].startswith('사례를 말한다')
    assert ss[2]['chart']['series'][0]['data'] == [120, 180, 260]


def test_word_style_names_not_ids(tmp_path):
    docx = pytest.importorskip('docx')
    from docx.oxml.ns import qn
    d = docx.Document()
    for st in d.styles:
        if st.name.startswith('Heading '):
            st.element.set(qn('w:styleId'), st.name[-1])
    for t, sid in (('1. 개요', '1'), ('본문입니다.', None), ('2. 방법', '1'), ('방법입니다.', None)):
        p = d.add_paragraph(t)
        if sid:
            e = p._p.get_or_add_pPr().makeelement(qn('w:pStyle'), {qn('w:val'): sid})
            p._p.pPr.insert(0, e)
    d.save(tmp_path / 'o.docx')
    assert [b for b in draft.read_any(str(tmp_path / 'o.docx')) if b[0] == 'h'] == [('h', 1, '개요'), ('h', 1, '방법')]


def test_encodings_and_clear_refusals(tmp_path):
    (tmp_path / 'k.txt').write_bytes('회의 메모\n\n문의가 늘었습니다.\n'.encode('cp949'))
    (tmp_path / 'u.txt').write_bytes('회의 메모\n\n문의가 늘었습니다.\n'.encode('utf-16'))
    assert draft.read_any(str(tmp_path / 'k.txt')) == draft.read_any(str(tmp_path / 'u.txt'))
    (tmp_path / 'a.hwp').write_bytes(b'\xd0\xcf\x11\xe0')
    (tmp_path / 'b.docx').write_bytes(b'locked')
    for f, say in (('a.hwp', 'hwpx'), ('b.docx', '암호'), ('none.md', '없습니다')):
        with pytest.raises(SystemExit, match=say):
            draft.read_any(str(tmp_path / f))


def test_schedule_and_team(tmp_path):
    ss = slides('# 추진계획\n## 추진 체계\n- 총괄: 본부장\n- 기획팀: 수요 조사, 성과 관리\n- 개발팀: 설계, 시험\n- 자문단: 외부 전문가\n'
                '## 추진 일정\n- 1~3월 수요 조사\n- 2~5월 설계\n- 6월 보고회\n'
                '## 세부 일정\n| 구분 | 1월 | 2월 | 3월 | 비고 |\n|---|---|---|---|---|\n| 조사 | ○ | ○ | | 120곳 |\n| 시험 | ○ | | ○ | |\n'
                '## 단계별 계획\n- 1~2월 준비\n- 3~5월 구축\n- 6~8월 확산\n', tmp_path)
    team, plan, table = [s for s in ss if s['layout'] == 'infographic']
    assert team['type'] == 'hierarchy' and team['aside']['title'] == '자문단' and [g['items'] for g in team['groups']] == [['수요 조사', '성과 관리'], ['설계', '시험']]
    assert plan['type'] == 'gantt' and plan['rows'] == [{'name': '수요 조사', 'from': 1, 'to': 3}, {'name': '설계', 'from': 2, 'to': 5}, {'name': '보고회', 'at': 6}]
    assert table['cols'] == ['1월', '2월', '3월'] and table['rows'][0]['text'] == '120곳' and table['rows'][1]['bars'] == [[1, 1], [3, 3]]
    assert pick(ss, 'steps')['title'] == '단계별 계획'      # 겹치지 않으면 단계


def test_report_leaves_press_and_quotes():
    """'가. 나.' 만 늘어선 부는 한 장, 보도자료는 진짜 제목, 관계자의 말은 인용."""
    deck, _ = draft.make_deck(draft.read_md("""2026년 창업 지원사업 결과보고
1. 사업 개요
  가. 사업명: 창업 지원사업
  나. 사업 기간: 2026. 1. ~ 2026. 12.
  다. 지원 대상: 예비 창업자 45팀
2. 주요 성과
  가. 창업 38팀, 신규 고용 112명
  나. 매출 총 27억원, 팀당 평균 7,100만원
  다. 투자 유치 6건, 14억원
3. 문제점 및 개선 방안
  가. 문제점: 교육이 상반기에 몰림
  나. 개선 방안: 분기마다 나누어 운영
4. 계획
  가. 1:1 상담 신설
  나. 전시회 참가
"""))
    s = deck['slides']
    assert [x['layout'] for x in s] == ['cover', 'agenda', 'table', 'stats', 'compare', 'cards', 'ending']
    assert s[2]['rows'][0] == ['사업명', '창업 지원사업']
    assert [(i['value'], i['label']) for i in s[3]['items']] == [('38', '창업'), ('27억', '매출'), ('6', '투자 유치')]
    assert s[4]['after']['title'] == '분기마다 나누어 운영' and s[5]['cards'][0]['title'] == '1:1 상담 신설'
    deck, _ = draft.make_deck(draft.read_md("""보도자료
배포 일시: 2027. 3. 5.(금) 조간
담당 부서: 서비스기획팀

동네 도서관, 밤 10시까지 문 연다
- 4월부터 12곳 야간 운영 -

□ ○○시는 오는 4월 1일부터 시내 공공도서관 12곳의 운영 시간을 밤 10시까지 늘린다고 5일 밝혔다.
 ○ 응답자의 68%가 불편하다고 답했다.
 ○ 인력은 24명을 새로 뽑는다.
□ ○○시 관계자는 "퇴근길에 들를 수 있는 도시를 만들겠다"며 "내년에는 더 넓힐 계획"이라고 말했다.

붙임  목록 1부. 끝.
"""))
    s = deck['slides']
    assert s[0]['title'] == '동네 도서관, 밤 10시까지 문 연다' and s[0]['lead'] == '4월부터 12곳 야간 운영' and '서비스기획팀' in s[0]['notes']
    assert s[1]['title'].endswith('밤 10시까지 늘린다')
    assert (s[2]['layout'], s[2]['cite']) == ('quote', '○○시 관계자') and '붙임' not in str(s)


def test_money_and_nested_numbers():
    """'4조 2,000억원' 을 '2,000억' 으로 줄이면 안 된다."""
    assert draft.nums_in('전체 시장 4조 2,000억원') == [('4조 2,000억', '원')]
    assert draft.nums_in('3억 5천만원과 5백만원, 1.2조원') == [('3억 5천만', '원'), ('5', '백만원'), ('1.2조', '원')]
    assert draft.nums_in('850백만원') == [('850', '백만원')]
    deck, _ = draft.make_deck(draft.read_md("""회의록
일시: 2월 3일
장소: 회의실
참석: 5명

■ 논의 내용
1) 홈페이지 개편
 - 시안은 B안
2) 봄 행사 준비
 - 시민공원에서

■ 결정 사항
- 3월 15일 공개
- 포스터는 외주
"""))
    s = deck['slides']
    assert [x['title'] for x in s] == ['회의록', '개요', '논의 내용', '결정 사항', '감사합니다']
    assert [c['title'] for c in s[2]['cards']] == ['홈페이지 개편', '봄 행사 준비'] and len(s[3]['cards']) == 2
    deck, _ = draft.make_deck(draft.read_md("""# 앱 소개
## 문제
농가의 72%가 일손을 못 구한다. 수수료는 15%다.
## 팀
- 대표 홍길동: 농기계 회사 7년
- 개발 김철수: 배달 앱 5년
## 투자 요청
시드 5억원 — 개발 50%, 마케팅 30%, 운영 20%
"""))
    s = {x['title']: x for x in deck['slides']}
    assert s['농가의 72%가 일손을 못 구한다']['value'] == '72' and s['팀']['layout'] == 'cards'
    assert [i['label'] for i in s['투자 요청']['items']] == ['개발', '마케팅', '운영'] and s['투자 요청']['note'] == '시드 5억원'


def test_policy_school_and_review_drafts():
    """상승률을 고리로 그리지 않고, '7시 30분' 을 30분으로 읽지 않고, 번호 제목을 □ 의 항목으로 삼지 않는다."""
    deck, _ = draft.make_deck(draft.read_md("""Ⅰ. 추진 배경
□ 일손 부족 심화
 ○ 농가 인구 중 65세 이상 비율 52.6%(2023년) → 55.8%(2025년)
 ○ 하루 평균 인건비 15만원으로 5년 전보다 38% 상승
Ⅱ. 주요 내용
1. 중개 시스템 구축
 □ 날짜를 등록하면 자동 연결
  ○ 거리와 경력을 기준으로 추천
  ○ 문자로 결과 통보
2. 이동·숙박 지원
 □ 권역별 버스 24대 운영
 □ 빈집을 고친 숙소 60실 제공(1박 1만원)
Ⅲ. 향후 계획
 ○ '27. 3월: 설계
 ○ '27. 7월: 시범 운영(3개 군)
"""), src='/x/plan.txt')
    s = deck['slides']
    assert s[0]['title'] == '발표 제목' and s[1]['items'] == ['추진 배경', '주요 내용', '향후 계획']
    assert s[2]['layout'] == 'stats' and [(i['value'], i['label']) for i in s[2]['items']] == [('55.8', '농가 인구 중 65세 이상 비율'), ('38', '하루 평균 인건비')]
    move = next(x for x in s if x['title'] == '이동·숙박 지원')
    assert [(i['value'], i['unit']) for i in move['items']] == [('24', '대'), ('60', '실')]
    assert s[-2]['layout'] == 'steps' and s[-2]['items'][1]['title'].startswith('시범 운영') and '(3개 군' not in s[-2]['items'][1]['title'].replace('(3개 군)', '')
    assert draft.make_deck(draft.read_md('Ⅰ. 배경\n글\nⅡ. 계획\n글'), src='/x/인력중개_계획.hwpx')[0]['title'] == '인력중개 계획'
    deck, _ = draft.make_deck(draft.read_md("""# 학부모 총회
학사 일정을 안내드립니다.
## 학교 현황
- 학급 24학급, 학생 612명, 교직원 58명
- 학급당 학생 수 25.5명
## 달라지는 점
- 아침 돌봄 확대 — 7시 30분부터 운영
- 방과후 수업 — 강좌 18개에서 26개로 늘림
- 휴대전화 — 등교하면 보관
"""))
    s = deck['slides']
    assert s[0]['lead'] == '학사 일정을 안내드립니다' and [i['value'] for i in s[1]['items']] == ['24', '612', '58', '25.5']
    assert [c['title'] for c in s[2]['cards']] == ['아침 돌봄 확대', '방과후 수업', '휴대전화']
    deck, _ = draft.make_deck(draft.read_md("""실적 리뷰

이번 분기 매출은 12억 4,000만원으로 지난 분기보다 18% 늘었습니다. 주문 수는 31,200건, 객단가는 39,700원입니다.

잘된 점
신규 고객이 지난 분기보다 32% 늘었습니다.
앱 구매 비중이 41%에서 57%로 올랐습니다.
반품률이 6.8%에서 4.9%로 내렸습니다.
"""))
    s = deck['slides']
    assert [(i['value'], i['label']) for i in s[1]['items']] == [('12억 4,000만', '분기 매출'), ('31,200', '주문 수'), ('39,700', '객단가')]
    assert [(i['value'], i['label']) for i in s[2]['items']] == [('32', '신규 고객'), ('57', '앱 구매 비중'), ('4.9', '반품률')]


def test_two_row_table_heads_are_merged():
    one = [['항목', '금액(백만원)', ''], ['항목', '2026년', '2027년'], ['인건비', '120', '260'], ['도서', '45', '80']]
    assert draft.merge_head(one)[0] == ['항목', '2026년(백만원)', '2027년(백만원)']
    two = [['구분', '남', '남', '여', '여'], ['', '2026', '2027', '2026', '2027'], ['가군', '1', '2', '3', '4']]
    assert draft.merge_head(two)[0] == ['구분', '남 2026', '남 2027', '여 2026', '여 2027']
    plain = [['구분', '내용', ''], ['가', '1', '2'], ['나', '3', '4']]
    assert draft.merge_head(plain) == plain
    deck, _ = draft.make_deck([('h', 0, '계획'), ('h', 2, '예산'), ('table', 0, one)])
    ch = next(x for x in deck['slides'] if x['layout'] == 'chart')['chart']
    assert ch['unit'] == '백만원' and [x['name'] for x in ch['series']] == ['2026년', '2027년']


def test_labels_and_side_text_survive():
    assert draft.label_without('신규 계약 24건', ('24', '건')) == '신규 계약'
    assert draft.label_without('비용 약 30% 절감', ('30', '%')).startswith('비용')
    deck, _ = draft.make_deck([('h', 0, '보고'), ('h', 2, '성과'), ('li', 1, '신규 계약 24건'), ('li', 2, '지난해보다 많음'), ('li', 1, '만족도 91점'),
                               ('h', 2, '현행과 개선'), ('li', 1, '현행: 종이 접수'), ('li', 1, '평균 5일'), ('li', 1, '개선: 온라인 접수'), ('li', 1, '평균 1일')])
    a, b = deck['slides'][1:3]
    assert a['items'][0]['desc'] == '지난해보다 많음' and (b['before']['items'], b['after']['items']) == (['평균 5일'], ['평균 1일'])


def test_survey_manual_and_plan_drafts():
    deck, _ = draft.make_deck(draft.read_md("""# 조사 결과
## 주요 결과
전반적 만족도는 72.4점으로 지난해보다 3.1점 올랐다.
## 분야
분야별로는 공원·녹지 81점, 대중교통 76점, 문화시설 68점, 주차 54점 순이었다.
## 연령별 만족도
- 20대 65점
- 30대 69점
- 40대 73점
- 60대 이상 80점
## 과제
주차장 확충(41%), 버스 노선(23%), 도서관(15%), 기타(21%)
## 시사점
20대는 문화시설 이용이 가장 적었다.
"""))
    s = deck['slides'][2:]
    assert (s[0]['layout'], s[0]['value'], s[0]['unit']) == ('big', '72.4', '점')
    assert s[1]['chart']['labels'] == ['공원·녹지', '대중교통', '문화시설', '주차'] and s[1]['chart']['series'][0]['data'] == [81, 76, 68, 54]
    assert s[2]['chart']['labels'] == ['20대', '30대', '40대', '60대 이상'] and s[2]['chart']['unit'] == '점'
    assert s[3]['type'] == 'rings' and [i['value'] for i in s[3]['items']] == ['41', '23', '15', '21']
    assert s[4]['layout'] == 'big' and 'value' not in s[4]                    # 20대는 나이
    assert draft.nums_in('버스 20대 운영') == [('20', '대')]
    deck, _ = draft.make_deck(draft.read_md("""# 이전 안내
준비물
- 사번
- 휴대전화
## 설치 방법
1. 설치 파일을 받습니다.
2. 사번으로 로그인합니다.
3. 휴대전화 인증을 합니다.
## 추진 일정
- 모집: 2월
- 지원: 4월 ~ 10월
- 평가: 11월
## 소요 예산: 총 6억 5,000만원
- 상점 개설비(점포당) 4억 5,000만원
- 교육비 1억 2,000만원
- 운영비 8,000만원
## 기대 효과
- 매출 평균 20% 증가
- 온라인 점포 비율 12% → 35%
"""))
    s = deck['slides'][1:]
    assert s[0]['items'] == ['준비물', '설치 방법', '추진 일정', '소요 예산', '기대 효과'] and s[1]['title'] == '준비물'
    assert s[2]['layout'] == 'steps' and s[2]['items'][2]['title'] == '휴대전화 인증을 합니다'
    assert [(i['when'], i['title']) for i in s[3]['items']] == [('2월', '모집'), ('4월~10월', '지원'), ('11월', '평가')]
    assert {i['unit'] for i in s[4]['items']} == {'원'} and s[4]['items'][2]['value'] == '8,000만'
    assert s[5]['items'][1]['desc'] == '12% → 35%'


def test_mail_minutes_and_incident_report():
    deck, _ = draft.make_deck(draft.read_md("""[회의록] 봄 축제 준비 회의
일시: 2027년 3월 4일
장소: 3층
참석: 6명

안녕하세요. 어제 나눈 이야기를 정리해서 보내드립니다.

1) 프로그램
개막 공연은 오후 6시에 시작하고 공연팀은 세 팀으로 줄입니다.
체험 부스는 지난해 20곳에서 35곳으로 늘립니다.

2) 홍보
- 포스터 시안은 3월 12일까지 받기로 함
- SNS 광고비는 300만원 → 500만원으로 증액

다음 회의: 3월 11일(목) 오후 2시

궁금한 점은 편하게 연락 주세요. 감사합니다.
"""))
    s = deck['slides']
    assert s[0]['kicker'] == '회의록' and s[0]['title'] == '봄 축제 준비 회의' and s[0]['notes'].startswith('안녕하세요')
    assert '안녕' not in str(s[1:]) and s[-1]['lead'] == '다음 회의: 3월 11일(목) 오후 2시' and '감사합니다' in s[-1]['notes']
    cards = [c['title'] for x in s if x['layout'] == 'cards' for c in x['cards']]
    assert '체험 부스는 지난해 20곳에서 35곳으로 늘립니다' in cards and 'SNS 광고비는 300만원 → 500만원으로 증액' in cards      # 바뀐 수를 두 동강 내지 않는다
    deck, _ = draft.make_deck(draft.read_md("""---
title: 장애 보고
date: 2027-02-15
---
## 경과
| 시각 | 일 |
|---|---|
| 21:03 | 경보 |
| 21:26 | 원인 확인: 연결 고갈 |
| 21:47 | 복구 |
## 바꾼 것
| 기존 | 개선 |
|---|---|
| 상한 50 고정 | 자동으로 늘어남 |
| 시험 없음 | 행사 전 시험 |
## 재발 방지
1. 연결을 자동으로 늘리기 — 2월 말
2. 부하 시험을 의무로 — 3월
```python
print(1)
```
## 버틴 시간
손님이 하루 두 명으로 줄었습니다. 석 달 만에 구독자가 300명을 넘었습니다.
"""))
    s = deck['slides']
    assert s[0]['title'] == '장애 보고' and 'print' not in str(deck) and '```' not in str(deck)
    assert [(i['when'], i['title']) for i in s[2]['items']] == [('21:03', '경보'), ('21:26', '원인 확인: 연결 고갈'), ('21:47', '복구')]
    assert s[3]['layout'] == 'compare' and s[3]['after'] == {'label': '개선', 'items': ['자동으로 늘어남', '행사 전 시험']}
    assert [i['when'] for i in s[4]['items']] == ['2월 말', '3월']
    assert (s[5]['value'], s[5]['title']) == ('300', '석 달 만에 구독자가 300명을 넘었습니다')


def test_plan_pitch_and_safety_drafts(tmp_path):
    s = slides("""2027년 업무계획

Ⅰ. 세부 계획
1. 민원 온라인화
□ 현황: 접수만 온라인
□ 개선: 접수부터 결과까지 휴대전화로
 - 1분기 설계, 2분기 개발, 3분기 시범, 4분기 시행
□ 예산: 4억 2,000만원
Ⅱ. 목표
□ 목표
 ○ 민원 처리 3일 이내
 ○ 업무 중단 5시간 이하
Ⅲ. 소요 예산
| 과제 | 2026년 | 2027년 |
|---|---|---|
| 온라인화 | 1.8 | 4.2 |
| 교육 | 0.4 | 0.9 |
(단위: 억원)
Ⅳ. 협조 요청
□ 저장소 자료 정리
□ 교체 희망일을 1월 말까지 제출. 끝.
""", tmp_path, 'txt')
    c = pick(s, 'compare')
    assert c['before']['label'] == '현황' and c['after']['items'] == ['1분기 설계', '2분기 개발', '3분기 시범', '4분기 시행']
    assert pick(s, 'big')['title'] == '예산' and pick(s, 'chart')['chart']['unit'] == '억원'
    assert [(i['label'], i['unit']) for i in pick(s, 'stats')['items']] == [('민원 처리', '일 이내'), ('업무 중단', '시간 이하')]
    assert '끝' not in str(pick(s, 'cards'))

    s = slides("""지게차 안전 교육

1. 왜 지게차인가
최근 5년간 다친 사람은 5,800명이고, 이 중 부딪힘이 36%, 끼임이 24%, 넘어짐이 18%, 떨어짐이 12%, 기타 10%입니다.
2. 점검
① 타이어 ② 포크 ③ 브레이크 ④ 전조등 ⑤ 경보음 ⑥ 안전벨트 ⑦ 누유
3. 사고가 났을 때
1단계: 멈춘다 - 시동을 끄고 주위를 멈춘다
2단계: 알린다 - 119와 안전관리자에게 알린다
4. 이런 분을 찾습니다
일주일에 3시간 이상 가능한 분
6개월 이상 함께할 분
"아이들이 제 목소리를 기다려 줘요." - 3년 차 봉사자
문의: 안내 데스크
""", tmp_path, 'txt')
    ch = pick(s, 'chart')
    assert ch['chart']['type'] == 'donut' and ch['chart']['labels'] == ['부딪힘', '끼임', '넘어짐', '떨어짐', '기타'] and ch['note'].endswith('5,800명')
    assert len([x for x in s if x['layout'] == 'agenda'][-1]['items']) == 7
    assert pick(s, 'steps')['items'][0] == {'when': '1단계', 'title': '멈춘다', 'text': '시동을 끄고 주위를 멈춘다'}
    assert not [x for x in s if x['layout'] == 'stats'] and pick(s, 'quote')['cite'] == '3년 차 봉사자' and s[-1]['lead'] == '문의: 안내 데스크'


def test_table_side_text_team_and_times(tmp_path):
    s = slides("""# 투자 제안
## 지표
| 월 | 대기 시간(ms) |
|---|---|
| 1월 | 320 |
| 2월 | 210 |

재구독률 87%, 고객 획득 비용 1만 2,000원, 생애 가치 18만원.
## 팀
- 대표: 식품 유통 9년, 물류센터 3곳 구축
- 기술: 추천 시스템 개발 7년
## 불만 처리
접수된 불만 1,240건 가운데 1,178건(95%)을 3일 안에 처리했습니다.
## 현황
- 채팅 비중 22%에서 37%로 증가
- 평균 대기 시간 3분 40초 → 1분 50초
## 시간표
- 10:00 개막식
- 11:00 걷기 대회
- 13:00 장터
## 만드는 순서
1. 고기를 냄비에 볶는다 (3분)
2. 김치를 넣고 볶는다 (5분)
3. 물을 붓고 끓인다 (10분)
""", tmp_path)
    assert pick(s, 'chart')['chart']['unit'] == 'ms'
    st = [x for x in s if x['layout'] == 'stats']
    assert [i['value'] for i in st[0]['items']] == ['87', '1만 2,000', '18만'] or st[0]['items'][2]['unit'] == '만원'
    assert (st[1]['items'][1]['value'], st[1]['items'][1]['unit'], st[1]['items'][1]['label']) == ('1분 50', '초', '평균 대기 시간')
    assert '식품 유통 9년' in str(pick(s, 'cards')) and pick(s, 'big')['value'] == '95'
    sp = [x for x in s if x['layout'] == 'steps']
    assert sp[0]['items'][0]['when'] == '10:00' and sp[1]['items'][2] == {'title': '물을 붓고 끓인다', 'text': '10분'}


def test_long_lists_are_split_not_cut(tmp_path):
    s = slides('# 점검\n## 항목\n' + ''.join(f'- 점검할 것 {c}\n' for c in '가나다라마바사아자차카') + '## 끝맺음\n글입니다.\n', tmp_path)
    body = str([{k: v for k, v in x.items() if k != 'notes'} for x in s])
    assert all(f'점검할 것 {c}' in body for c in '가나다라마바사아자차카') and '항목 (2/2)' in body


def test_notice_faq_and_result_report_drafts():
    """공고문·질문답변·결과 보고: 긴 '가.' 줄, 화살표 절차, 엑셀에서 붙인 표, 낱낱의 서류, 문의 줄, Q/A 제목, 문제와 보완 짝."""
    deck, _ = draft.make_deck(draft.read_md('교육생 모집 공고\n\n1. 교육 개요\n 가. 교육 기간: 2027. 4. 1. ~ 2027. 11. 30. (8개월) 매주 월요일부터 금요일까지\n 나. 교육 장소: 교육관\n 다. 모집 인원: 40명\n\n'
                                            '2. 선발 절차\n 서류 심사(3. 2.) → 면접 심사(3. 10.) → 최종 발표(3. 17.)\n\n3. 배점 기준\n 구분\t배점\t비고\n 영농 의지\t40점\t계획서\n 영농 기반\t30점\t농지\n\n'
                                            '4. 제출 서류\n 신청서 1부, 영농 계획서 1부, 자격증 사본(해당자)\n\n5. 문의: 교육운영팀 02-000-0000\n'))
    by = {s.get('title'): s for s in deck['slides']}
    assert [r[0] for r in by['교육 개요']['rows']] == ['교육 기간', '교육 장소', '모집 인원']
    assert [(i['when'], i['title']) for i in by['선발 절차']['items']] == [('3. 2.', '서류 심사'), ('3. 10.', '면접 심사'), ('3. 17.', '최종 발표')]
    assert by['배점 기준']['layout'] == 'table' and by['배점 기준']['columns'] == ['구분', '배점', '비고']
    assert len(by['제출 서류']['cards']) == 3
    assert deck['slides'][-1]['lead'] == '문의: 교육운영팀 02-000-0000' and not any('문의' in str(s.get('items')) for s in deck['slides'])

    deck, _ = draft.make_deck(draft.read_md('# 자주 묻는 질문 모음\n\n## Q. 언제까지 하나요?\nA. 매달 25일 오후 6시까지입니다.\n\n## Q. 비용이 드나요?\nA. 무료입니다.\n'))
    qa = deck['slides'][1]
    assert qa['layout'] == 'cards' and [(c['title'], c['text']) for c in qa['cards']] == [('언제까지 하나요?', '매달 25일 오후 6시까지입니다.'), ('비용이 드나요?', '무료입니다.')]

    deck, _ = draft.make_deck(draft.read_md('실증 결과 보고\n\nⅠ. 실증 결과\n□ 난방비가 평균 27% 줄었다.\n ○ 기존 온실 10a당 412만원, 실증 온실 301만원\n□ 농가의 83%가 계속 쓰겠다고 답했다.\n\n'
                                            'Ⅱ. 문제점과 보완\n□ 센서 고장이 잦음\n ○ 방수 등급을 높인 센서로 교체\n□ 화면이 복잡함\n ○ 첫 화면을 두 개로 줄임\n'))
    ch = next(s for s in deck['slides'] if s['layout'] == 'chart')['chart']
    assert ch['labels'] == ['기존 온실', '실증 온실'] and ch['series'][0]['data'] == [412, 301] and ch['unit'] == '만원'
    tb = next(s for s in deck['slides'] if s['layout'] == 'table')
    assert tb['columns'] == ['문제점', '보완'] and tb['rows'][0] == ['센서 고장이 잦음', '방수 등급을 높인 센서로 교체']


def test_inline_hangul_marks_become_lines():
    assert draft.circled('1. 사업 목적 가. 매출 감소에 대응 나. 능력을 높임') == ['1. 사업 목적', '가. 매출 감소에 대응', '나. 능력을 높임']
    assert draft.circled('2027. 1. 2. 회의') == ['2027. 1. 2. 회의'] and draft.circled('신청은 1) 만 해당') == ['신청은 1) 만 해당']


def test_text_around_lists_is_not_lost_and_mixed_units_are_not_one_axis():
    """목록 앞뒤의 글이 노트로만 숨지 않고, 톤·kg·% 를 한 차트에 그리지 않는다."""
    blocks = draft.read_md('여름철 건강 수칙\n\n더위가 심한 날에는 이렇게 하세요\n\n첫째, 물을 자주 마십니다. 한 시간에 한 컵씩 드세요.\n둘째, 낮에는 밖에 나가지 않습니다. 밭일은 아침 일찍 하세요.\n\n'
                           '이런 증상이 나타나면 바로 119에 전화하세요\n- 어지럽고 머리가 아프다\n- 땀이 나지 않는다\n\n주의: 술과 커피는 몸의 물을 빼앗습니다.\n\n지난해 온열질환자 2,818명 가운데 31.2%가 65세 이상이었습니다.\n')
    deck, _ = draft.make_deck(blocks)
    body = deck['slides'][1:-1]
    assert [s['layout'] for s in body] == ['steps', 'cards', 'big']
    assert body[0]['title'] == '더위가 심한 날에는 이렇게 하세요' and body[1]['title'].startswith('이런 증상이')
    assert body[2]['value'] == '31.2' and not draft.unseen(blocks, deck)
    assert draft.unseen([('p', 0, '화면에서 사라진 아주 다른 문장입니다.')], deck)

    deck, _ = draft.make_deck(draft.read_md('# 효과\n\n> 물을 아끼는 재배\n\n## 결과\n| 처리 | 관수량(톤/10a) | 수량(kg/10a) | 상품과율(%) |\n|---|---|---|---|\n| 타이머 | 412 | 285 | 81.2 |\n| 센서 | 268 | 301 | 86.7 |\n\n'
                                            '## 비교\n| 품종 | 수량(kg) | 당도(%) |\n|---|---|---|\n| 가 | 285 | 12.1 |\n| 나 | 301 | 11.8 |\n| 다 | 290 | 13.0 |\n'))
    assert deck['slides'][0]['lead'] == '물을 아끼는 재배'
    a, b = [s for s in deck['slides'] if s.get('rows')]
    assert a['type'] == 'versus' and a['rows'][0] == {'label': '관수량', 'left': 412, 'right': 268, 'unit': '톤/10a'} and b['layout'] == 'table'


def test_weekly_budget_and_option_review_drafts():
    """체크 목록·이름과 날짜만 적은 할 일·괄호로 견준 지표·후보마다 되풀이한 장단점·증감 열."""
    deck, _ = draft.make_deck(draft.read_md('# 주간 보고\n\n## 한 일\n- [x] 화면 배포\n- [ ] 통계 정리\n\n## 할 일\n- 통계 마무리 (김대리, 12/28)\n- 백업 점검 (박과장, 12/30)\n\n'
                                            '## 이슈\n**결제 오류**: 특정 카드에서 두 번 결제됨.\n**인력 부족**: 대체 인력을 요청함.\n\n## 지표\n방문자 23,410명 (지난주 21,900명), 가입 412명 (지난주 388명)\n'))
    by = {s.get('title'): s for s in deck['slides']}
    assert by['한 일']['rows'] == [['화면 배포', '완료'], ['통계 정리', '남음']]
    assert by['할 일']['rows'][0] == ['통계 마무리', '김대리', '12/28']
    assert [c['title'] for c in by['이슈']['cards']] == ['결제 오류', '인력 부족']
    assert by['지표']['items'][0] == {'value': '23,410', 'unit': '명', 'label': '방문자', 'desc': '지난주 21,900명'}

    deck, _ = draft.make_deck(draft.read_md('도구 검토\n\n1. 후보 비교\n가. A 도구\n - 장점: 값이 싸다\n - 단점: 공유가 어렵다\n나. B 도구\n - 장점: 쓰기 쉽다\n - 단점: 서버가 멀다\n\n'
                                            '2. 평가 결과\nA 도구 82점, B 도구 74점, C 도구 69점으로 A 도구가 가장 높았다.\n\n3. 예산\n사업명\t2026년\t2027년\t증감\n기반\t1,850\t2,100\t250\n교육\t920\t1,040\t120\n'))
    by = {s.get('title'): s for s in deck['slides']}
    assert by['후보 비교']['columns'] == ['구분', '장점', '단점'] and by['후보 비교']['rows'][1] == ['B 도구', '쓰기 쉽다', '서버가 멀다']
    assert by['평가 결과']['chart']['series'][0]['data'] == [82, 74, 69]
    assert [x['name'] for x in by['예산']['chart']['series']] == ['2026년', '2027년']


def test_english_units_formula_and_sum_drafts():
    deck, _ = draft.make_deck(draft.read_md('# Rooftop Garden\n\n## Why now\n- Summer roof temperature reaches 62°C\n- Cooling costs rose 18% in two years\n\n## Plan\nA 300 m² garden with raised beds.\n\n'
                                            '## Timeline\n- March: design and permits\n- April to May: construction\n- June: opening\n\n## Decision needed\nApprove the design budget by March 15.\n'))
    by = {s.get('title'): s for s in deck['slides']}
    assert 'Contents' in by and 'Thank you' in by and not re.search('[가-힣]', str([{k: v for k, v in s.items()} for s in deck['slides']]))
    assert [(i['value'], i['unit'], i['label']) for i in by['Why now']['items']] == [('62', '°C', 'Summer roof temperature'), ('18', '%', 'Cooling costs')]
    assert [i['when'] for i in by['Timeline']['items']] == ['March', 'April to May', 'June'] and any(s.get('unit') == 'm²' for s in deck['slides'])

    deck, _ = draft.make_deck(draft.read_md('# 조사\n\n## 광합성이란?\n빛으로 이산화탄소와 물을 포도당과 산소로 바꾸는 과정이다.\n\n> 이산화탄소 + 물 → 포도당 + 산소\n\n## 나이대별 만족도(점)\n- 20대 65\n- 30대 70\n- 40대 74\n\n'
                                            '## 자금 계획\n- 필요 자금 3억원: 개발 1억 2,000만원, 마케팅 1억원, 운영 8,000만원\n'))
    a, b, c = [s for s in deck['slides'] if s['layout'] in ('big', 'chart', 'stats')]
    assert a['kicker'] == '광합성이란?' and a['title'].startswith('이산화탄소') and a['lead'].startswith('빛으로')
    assert b['title'] == '나이대별 만족도' and b['chart']['unit'] == '점' and b['chart']['series'][0]['data'] == [65, 70, 74]
    assert c['title'] == '필요 자금 3억원' and [i['label'] for i in c['items']] == ['개발', '마케팅', '운영']


def test_bare_lines_with_years_or_values_become_one_slide():
    deck, _ = draft.make_deck(draft.read_md('# 마을 이야기\n\n## 걸어온 길\n1926년 첫 정착민이 들어왔다\n1953년 마을 회관을 다시 지었다\n1974년 전기가 들어왔다\n\n'
                                            '## 조사\n나이대별 만족도(점)\n20대 65\n30대 70\n40대 74\n50대 이상 79\n\n## Q. 상태는 어디서 보나요?\nA: 내 신청에서 봅니다. 단계가 바뀌면 알려 드립니다.\n'))
    a, b, c = deck['slides'][2:-1]
    assert a['layout'] == 'steps' and len(a['items']) == 3
    assert b['title'] == '나이대별 만족도' and b['chart']['series'][0]['data'] == [65, 70, 74, 79]
    assert c['title'] == '내 신청에서 봅니다'


def test_shares_become_stacked_bars_and_units_leave_the_heading(tmp_path):
    a, b, c = slides('# 변화\n## 방식별 몫\n|연도|직접|위탁|\n|---|---|---|\n|2023|62%|38%|\n|2024|45%|55%|\n## 나이대별 이용 (단위: %)\n|구분|20대|30대|40대|50대|계|\n|---|---|---|---|---|---|\n|도시|25|30|25|20|100|\n|농촌|5|15|30|50|100|\n'
                     '## 만족도 (점)\n|연도|전시|교육|\n|---|---|---|\n|2023|80|70|\n|2024|85|72|\n', tmp_path)[2:5]
    assert a['chart']['stack'] and [s['name'] for s in a['chart']['series']] == ['직접', '위탁']
    assert b['title'] == '나이대별 이용' and b['chart']['unit'] == '%' and b['chart']['stack'] and len(b['chart']['series']) == 4 and 'note' not in b
    assert c['title'] == '만족도' and c['chart']['unit'] == '점' and 'stack' not in c['chart']


def test_interview_speech_and_profile(tmp_path):
    a, b = slides('# 온실 관리인 인터뷰\n- 일시: 2025. 4. 12.\n- 장소: 제2온실\n- 만난 사람: 관리인\n\n**Q1. 하루는 어떻게 시작하나요?**\n온도부터 봅니다.\n\n**Q2. 무엇이 달라졌나요?**\n물 주는 시간이 줄었습니다.\n\n**Q3. 한마디**\n"직접 만져 보세요."\n', tmp_path)[1:-1]
    assert a['layout'] == 'table' and len(a['rows']) == 3                        # 질문이 앞 목록에 섞이지 않는다
    assert b['title'] == '묻고 답하기' and [(c['title'], c['text']) for c in b['cards']][0] == ('하루는 어떻게 시작하나요?', '온도부터 봅니다.') and len(b['cards']) == 3
    ss = slides('개관식 발표 대본\n\n안녕하세요. 사회를 맡은 지기입니다.\n\n그 뒤로 3년 동안 모금을 했습니다. 많은 분이 참여했습니다.\n\n앞으로 세 가지를 하려고 합니다. 첫째, 읽기 모임을 엽니다. 둘째, 글쓰기 교실을 엽니다. 셋째, 책을 바꿔 봅니다.\n\n끝까지 들어 주셔서 고맙습니다.\n', tmp_path, 'txt')
    assert len(ss) == 4 and '안녕하세요' in ss[0]['notes'] and '끝까지' in ss[-1]['notes']
    assert ss[2]['title'] == '앞으로 세 가지를 하려고 합니다' and [i['when'] for i in ss[2]['items']] == ['첫째', '둘째', '셋째']
    ss = slides('# 소개\n## 경력\n- 2021 ~ 현재: 연구소 팀장\n- 2018 ~ 2021: 분석가\n- 2016 ~ 2018: 조교\n## 평점\n★★★★☆ 4.6 / 5.0 (후기 312개)\n## 연락\nhello@example.com\n', tmp_path)
    assert [i['when'] for i in pick(ss, 'steps')['items']] == ['2021~현재', '2018~2021', '2016~2018']
    assert pick(ss, 'big')['value'] == '4.6' and pick(ss, 'big')['title'] == '평점' and ss[-1]['layout'] == 'ending' and 'hello@' in str(ss[-1])


def test_running_text_with_years_months_and_pairs(tmp_path):
    ss = slides('# 씨앗 도서관\n## 숫자로 보면\n씨앗 214종 · 회원 380명 · 반납률 71%\n## 인기\n1위 토종 상추 (빌린 횟수 92회)\n2위 조선오이 (77회)\n3위 앉은뱅이밀 (51회)\n4위 쥐눈이콩 (48회)\n'
                '## 지난 날\n2020년에 문을 열었다. 2021년 첫 씨앗 나눔 잔치를 열었다. 2024년 이웃 마을 두 곳에 분관이 생겼다.\n## 월별 문의\n1월 310건, 2월 520건, 3월 380건\n'
                '## 왜 늘었나\n1. 회사 변경 — 2월에 바꾼 뒤 지연이 잦았다\n2. 번호 누락 — 문자 오류로 12%가 받지 못했다\n3. 명절 물량 — 평소의 1.8배로 늘었다\n## 걱정\n- 소음 → 방음벽으로 막는다\n- 한파 → 보일러를 예비로 남긴다\n\n☎ 관리실 02-000-0000\n', tmp_path)[2:]
    a, b, c, d, e, f, end = ss
    assert [(i['value'], i['unit'], i['label']) for i in a['items']] == [('214', '종', '씨앗'), ('380', '명', '회원'), ('71', '%', '반납률')]
    assert b['chart']['labels'][0] == '1위 토종 상추' and b['note'] == '값: 빌린 횟수'
    assert [(i['when'], i['title']) for i in c['items']] == [('2020', '문을 열었다'), ('2021', '첫 씨앗 나눔 잔치를 열었다'), ('2024', '이웃 마을 두 곳에 분관이 생겼다')]
    assert d['chart']['labels'] == ['1월', '2월', '3월'] and d['chart']['series'][0]['data'] == [310, 520, 380]
    assert e['layout'] == 'cards' and len(e['cards']) == 3
    assert [(x['title'], x['text']) for x in f['cards']] == [('소음', '→ 방음벽으로 막는다'), ('한파', '→ 보일러를 예비로 남긴다')]
    assert end['layout'] == 'ending' and '02-000-0000' in str(end)


def test_one_line_lists(tmp_path):
    ss = slides('# 조사\n조사 기간 2025.3.2.~3.15., 응답자 1,204명, 표본오차 ±2.8%p\n## 시장\n전체 시장 4조 2,000억원 / 우리가 노리는 시장 6,000억원 / 3년 안 목표 300억원\n## 이용 횟수\n10대 6.2회 / 20대 4.1회 / 30~40대 2.8회 / 50대 3.3회\n'
                '## 투자\n5억원을 모읍니다. 조리실 확장 60%, 앱 개발 25%, 홍보 15%\n## 어기면\n1회 주의, 2회 한 달 정지, 3회 취소\n## 실험하기\n1. 얼음을 넣는다\n2. 온도를 적는다\n3. 기다린다\n\n주의! 뜨거운 비커를 맨손으로 잡지 않는다.\n', tmp_path)[2:-1]
    a, b, c, d, e, f = ss
    assert a['title'] == '개요' and a['rows'][0] == ['조사 기간', '2025.3.2.~3.15.'] and a['rows'][2] == ['표본오차', '±2.8%p']
    assert [i['value'] + i['unit'] for i in b['items']] == ['4조 2,000억원', '6,000억원', '300억원']
    assert c['chart']['labels'] == ['10대', '20대', '30~40대', '50대'] and c['chart']['unit'] == '회'
    assert d['title'] == '5억원을 모읍니다' and d['chart']['type'] == 'donut' and d['chart']['series'][0]['data'] == [60, 25, 15]
    assert [(i['when'], i['title']) for i in e['items']] == [('1회', '주의'), ('2회', '한 달 정지'), ('3회', '취소')]
    assert f['layout'] == 'steps' and '뜨거운 비커' in f['note']


def test_icons_by_other_names_never_leave_a_hole():
    sys.path.insert(0, str(SCRIPTS)) if 'SCRIPTS' in globals() else None
    import build
    assert set(build.ICON_AKA.values()) <= set(build.ICONS)
    for a, b in (('water', 'drop'), ('People', 'users'), ('settings', 'gear'), ('물', 'drop')):
        assert build.icon(a) == build.icon(b)
    assert not build.NO_ICON
    assert build.icon('없는것') == build.icon('star') and build.NO_ICON == {'없는것'}
    build.NO_ICON.clear()
    html = build.L_cards({'title': '가', 'cards': [{'title': '나', 'text': '다', 'icon': 'sun'}, {'title': '라', 'text': '마'}]}, {})
    assert html.count('class="ico"') == 2


def test_bands_people_dates_and_step_headings(tmp_path):
    ss = slides('# 공방\n## 결과\n수면 시간별 평균 점수\n5시간 미만 61.2점\n5~6시간 66.8점\n6~7시간 72.4점\n7시간 이상 74.1점\n## 사람들\n- 김목수 (대표, 30년)\n- 이나무 (수업, 12년)\n- 박대패 (수리, 8년)\n'
                '## 다음 수업\n10월 7일(화) 도마 만들기\n10월 14일(화) 독서대 만들기\n10월 21일(화) 의자 만들기\n## 빌리기\n### 1단계 앱 깔기\n가입은 1분이면 끝난다.\n### 2단계 자전거 찾기\n지도에서 누른다.\n### 3단계 QR 찍기\n잠금이 풀린다.\n'
                '## 요금\n- 기본 30분 1,000원\n- 추가 10분마다 200원\n- 하루 최대 8,000원\n## 하는 일\n**가구 수리** 낡은 의자를 고칩니다\n**목공 수업** 주 2회, 한 반 8명\n**주문 제작** 문패, 책꽂이\n', tmp_path)[2:-1]
    a, b, c, d, e, f = ss
    assert a['chart']['labels'] == ['5시간 미만', '5~6시간', '6~7시간', '7시간 이상'] and a['chart']['series'][0]['data'] == [61.2, 66.8, 72.4, 74.1] and a['note'] == '수면 시간별 평균 점수'
    assert [(x['title'], x['text']) for x in b['cards']][0] == ('김목수', '대표 · 30년')
    assert [i['when'] for i in c['items']] == ['10월 7일(화)', '10월 14일(화)', '10월 21일(화)']
    assert d['title'] == '빌리기' and [(i['when'], i['title']) for i in d['items']] == [('1단계', '앱 깔기'), ('2단계', '자전거 찾기'), ('3단계', 'QR 찍기')]
    assert [(i['value'], i['label']) for i in e['items']] == [('1,000', '기본 30분'), ('200', '추가 10분마다'), ('8,000', '하루 최대')]
    assert f['rows'][0] == ['가구 수리', '낡은 의자를 고칩니다']


def test_votes_slashes_and_checklists(tmp_path):
    ss = slides('주민 투표 결과\n\n1안 따뜻한 회색 - 214표\n2안 흰색과 남색 - 287표\n3안 연한 갈색 - 110표\n\n결정: 2안 흰색과 남색\n', tmp_path, 'txt')
    s = pick(ss, 'stats')
    assert [(i['label'], i['value'], i['unit']) for i in s['items']] == [('1안 따뜻한 회색', '214', '표'), ('2안 흰색과 남색', '287', '표'), ('3안 연한 갈색', '110', '표')]
    ss = slides('# 가\n## 1부. 병원으로\n다리가 저리다 / 밤에 더 아프다 / 2주 넘게 이어진다\n## 2부. 할 일\n[ ] 방문 12곳 — 영업1팀, 10월\n[x] 양식 통일 — 지원팀, 9월\n## 3부. 끝맺기\n한 문장.\n', tmp_path)
    assert pick(ss, 'agenda')['items'][:2] == ['병원으로', '할 일']
    c = pick(ss, 'cards')['cards']
    assert [x['title'] for x in c] == ['다리가 저리다', '밤에 더 아프다', '2주 넘게 이어진다'] and not any('icon' in x for x in c)
    assert pick(ss, 'table')['rows'] == [['방문 12곳', '영업1팀', '10월', '남음'], ['양식 통일', '지원팀', '9월', '완료']]


def test_then_and_now_and_changes_keep_their_words(tmp_path):
    ss = slides('# 예약\n## 지금은\n- 엑셀을 덮어쓴다\n- 취소를 알 수 없다\n## 바꾸면\n- 바로 보인다\n- 자리가 바로 빈다\n- 겹치지 않는다\n## 결과\n겹친 예약 11건 → 0건\n이용률 54% → 71%\n걸린 시간 4분 → 30초\n'
                '## 지표\n방문자 18,240명 (지난주 16,900명)\n전환율 4.1% (지난주 3.6%)\n## 전시실\n### 1층 도구\n쟁기, 호미\n### 2층 부엌\n가마솥, 소반\n### 3층 놀이\n팽이, 연\n## 함께해 주세요\n옛 물건을 기다립니다.\n전화 02-000-0000\n', tmp_path)[2:]
    a, b, c, d, _, end = ss
    assert a['layout'] == 'compare' and a['before'] == {'label': '지금은', 'items': ['엑셀을 덮어쓴다', '취소를 알 수 없다']} and len(a['after']['items']) == 3
    assert [(i['label'], i['value'], i['desc']) for i in b['items']] == [('겹친 예약', '0', '11건 → 0건'), ('이용률', '71', '54% → 71%'), ('걸린 시간', '30', '4분 → 30초')]
    assert [(i['label'], i['desc']) for i in c['items']] == [('방문자', '지난주 16,900명'), ('전환율', '지난주 3.6%')]
    assert [(x['title'], x['text']) for x in d['cards']] == [('1층 도구', '쟁기, 호미'), ('2층 부엌', '가마솥, 소반'), ('3층 놀이', '팽이, 연')]
    assert end['layout'] == 'ending' and '02-000-0000' in str(end)


def test_mixed_numbered_lines_stay_one_list(tmp_path):
    ss = slides('볶음밥 만들기\n\n재료 (2인분)\n밥 2공기, 김치 200g, 달걀 2개, 대파 1대, 식용유 2큰술\n\n만드는 순서\n1. 대파를 볶는다 (2분)\n2. 김치를 볶는다 (3분)\n3. 밥을 섞는다 (3분)\n4. 달걀을 올린다\n\n비결\n- 찬밥이 더 고슬고슬하다\n- 참기름을 두른다\n\n열량: 1인분 520kcal\n', tmp_path, 'txt')
    s = pick(ss, 'steps')
    assert s['title'] == '만드는 순서' and [i['title'] for i in s['items']] == ['대파를 볶는다', '김치를 볶는다', '밥을 섞는다', '달걀을 올린다'] and s['items'][0]['text'] == '2분'
    b = pick(ss, 'big')
    assert (b['value'], b['unit']) == ('520', 'kcal')
    ss = slides('# 도서관\n## 배경\n우리는 도서관을 조용한 곳으로 배웠다. 그러나 최근 5년 사이 새로 연 곳의 절반이 이야기 공간을 두었다.\n', tmp_path)
    assert 'value' not in pick(ss, 'big')


def test_one_dash_tables_part_of_whole_and_proposals(tmp_path):
    ss = slides('# 시장\n## 지금\n- 가게 128곳 가운데 31곳이 비어 있다\n- 손님의 71%가 60대 이상이다\n## 세 가지 제안\n- 빈 가게를 청년에게 무료로\n- 주차장 1시간 무료\n- 비 가림 지붕 120m\n## 쓰는 법\n번호 입력 → 봉투 찍기 → 끝\n'
                '## 견주기\n|  | 제때 | 앱 A |\n|---|:-:|:-:|\n| 가족 알림 | ✓ | ✓ |\n| 사진 등록 | ✓ |  |\n## 챙길 것\n면허증, 등산화, 비옷\n', tmp_path)[2:-1]
    a, b, c, d, e = ss
    assert (a['items'][0]['value'], a['items'][1]['value']) == ('31', '71')
    assert b['layout'] == 'cards' and [x['title'] for x in b['cards']] == ['빈 가게를 청년에게 무료로', '주차장 1시간 무료', '비 가림 지붕 120m']
    assert c['layout'] == 'steps' and [i['title'] for i in c['items']] == ['번호 입력', '봉투 찍기', '끝']
    assert d['rows'] == [['가족 알림', '✓', '✓'], ['사진 등록', '✓', '']]
    assert [x['title'] for x in e['cards']] == ['면허증', '등산화', '비옷']


def test_bold_name_then_text_in_word_and_odt(tmp_path):
    import zipfile
    w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    rows = [('가구 수리', '낡은 의자를 고칩니다'), ('목공 수업', '주 2회, 한 반 8명'), ('주문 제작', '문패, 책꽂이')]
    body = '<w:p><w:r><w:t>목공방 소개</w:t></w:r></w:p>' + ''.join(f'<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>{a}</w:t></w:r><w:r><w:t xml:space="preserve"> {b}</w:t></w:r></w:p>' for a, b in rows) \
        + '<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>모두 굵은 한 줄은 그대로 둡니다</w:t></w:r></w:p>'
    p = tmp_path / 'a.docx'
    with zipfile.ZipFile(p, 'w') as z:
        z.writestr('word/document.xml', f'<w:document {w}><w:body>{body}</w:body></w:document>')
    o = tmp_path / 'a.odt'
    ns = 'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"'
    with zipfile.ZipFile(o, 'w') as z:
        z.writestr('content.xml', f'<office:document-content {ns}><office:automatic-styles><style:style style:name="T1" style:family="text"><style:text-properties fo:font-weight="bold"/></style:style></office:automatic-styles><office:body><office:text>'
                   '<text:p>목공방 소개</text:p>' + ''.join(f'<text:p><text:span text:style-name="T1">{a}</text:span> {b}</text:p>' for a, b in rows) + '</office:text></office:body></office:document-content>')
    for f in (p, o):
        got = str(draft.read_any(str(f)))
        assert "['가구 수리', '낡은 의자를 고칩니다']" in got and "['주문 제작', '문패, 책꽂이']" in got
    assert '모두 굵은 한 줄은 그대로 둡니다' in str(draft.read_any(str(p)))
    assert draft.named_line([('강조', True), ('가 문장 안에 있다', False)]) is None


def test_square_marks_as_check_boxes(tmp_path):
    ss = slides('사다리 작업\n\n작업 전 확인\n□ 발판이 미끄럽지 않은가\n□ 바닥이 평평한가\n□ 안전모를 썼는가\n\n하지 말 것\n× 맨 위 발판에 올라서기\n× 둘이 오르기\n× 물건을 들고 오르기\n', tmp_path, 'txt')
    a, b = [s for s in ss if s['layout'] == 'cards']
    assert a['title'] == '작업 전 확인' and [x['title'] for x in a['cards']] == ['발판이 미끄럽지 않은가', '바닥이 평평한가', '안전모를 썼는가']
    assert b['title'] == '하지 말 것' and all(x['title'].startswith('×') for x in b['cards'])


def test_from_first_to_now():
    t = '처음 10명에서 지금 34명으로'
    n = draft.best_num(draft.nums_in(t), t)
    assert n == ('34', '명') and draft.number_item(t, n)['label'] == '지금'


PICS = ['![개편 전](a.jpg)', '![개편 후](b.jpg)', '![현장](c.jpg)']


def test_track_record_becomes_works(tmp_path):
    ss = slides('# 소개\n## 수행 실적\n- 2025 예약 화면 개편 — 시립 도서관, 3억원\n- 2023년 길 찾기 표지 (교육청)\n- 겨울 포스터 (2022, 문화재단)\n', tmp_path)
    assert pick(ss, 'works')['items'] == [{'when': '2025', 'title': '예약 화면 개편', 'text': '시립 도서관', 'tag': '3억원'},
                                          {'when': '2023', 'title': '길 찾기 표지', 'text': '교육청'}, {'when': '2022', 'title': '겨울 포스터', 'text': '문화재단'}]
    ss = slides('# 소개\n## 용역 실적\n| 연도 | 사업명 | 발주처 | 금액(백만원) |\n|---|---|---|---|\n| 2025 | 화면 개편 | 도서관 | 300 |\n| 2024 | 지도 제작 | 군청 | 80 |\n', tmp_path)
    assert pick(ss, 'works')['items'][1] == {'when': '2024', 'title': '지도 제작', 'text': '군청', 'tag': '80백만원'}


def test_long_track_record_is_split_and_nothing_is_lost(tmp_path):
    ss = slides('# 소개\n## 수행 실적\n' + ''.join(f'- {2025 - k} 작업{k}호 — 기관{k}\n' for k in range(10)), tmp_path)
    ws = [s for s in ss if s['layout'] == 'works']
    assert [len(w['items']) for w in ws] == [5, 5] and [i['title'] for w in ws for i in w['items']] == [f'작업{k}호' for k in range(10)] and '1/2' in ws[0]['title']


def test_years_without_a_works_heading_stay_a_timeline(tmp_path):
    ss = slides('# 소개\n## 연혁\n- 2021년 설립\n- 2023년 확장 이전\n- 2025년 인증 획득\n## 수행 실적\n- 빠르게 처리했다\n- 꼼꼼하게 검토했다\n', tmp_path)
    assert pick(ss, 'steps') and pick(ss, 'cards') and not any(s['layout'] == 'works' for s in ss)


def test_works_with_a_picture_each_become_a_wall(tmp_path):
    md = '# 소개\n## 대표 작업\n- 2025 마을 지도\n- 2024 예약 화면\n- 2023 축제 포스터\n'
    s = pick(slides(md + '![예약 화면](b.jpg)\n![마을 지도](a.jpg)\n![축제 포스터](c.jpg)\n', tmp_path), 'works')
    assert s['wall'] is True and [i['src'][-5:] for i in s['items']] == ['a.jpg', 'b.jpg', 'c.jpg']
    ss = slides(md + '![사무실](z.jpg)\n', tmp_path)      # 어느 작업의 것인지 모르는 그림은 따로 한 장
    assert 'wall' not in pick(ss, 'works') and len(pick(ss, 'photos')['photos']) == 1


def test_problem_action_result_with_photos_become_a_case(tmp_path):
    ss = slides('# 소개\n## 도서관 사례\n### 문제\n화면 아홉 장을 지나야 했습니다.\n### 한 일\n순서를 바꿨습니다.\n### 결과\n예약 포기율이 32% 줄었습니다.\n' + '\n'.join(PICS) + '\n', tmp_path)
    c = pick(ss, 'case')
    assert c['before'].endswith('a.jpg') and c['after'].endswith('b.jpg') and c['stats'][0]['value'] == '32' and [i['title'] for i in c['items']] == ['문제', '한 일']
    assert pick(ss, 'photos')['photos'][0]['caption'] == '현장'
    ss = slides('# 소개\n## 표지판 사례\n- 기간: 2025년 3월~8월\n- 문제: 길을 묻는 사람이 많았다\n- 해결: 순서를 다시 정했다\n![현장](c.jpg)\n', tmp_path)
    assert pick(ss, 'case')['facts'] == [{'label': '기간', 'text': '2025년 3월~8월'}]
    ss = slides('# 소개\n## 도서관 사례\n### 문제\n화면이 많았습니다.\n### 한 일\n순서를 바꿨습니다.\n', tmp_path)      # 사진이 없으면 그대로
    assert not any(s['layout'] == 'case' for s in ss)


def test_mixed_summary_becomes_bento_but_plain_numbers_stay_stats(tmp_path):
    ss = slides('# 보고\n## 한눈에 보는 성과\n- 하루 두 번 점검\n- 참여 농가 120곳\n- 물 사용량 38% 절감\n- 고장은 문자로 알림\n> "걱정이 줄었어요" — 참여 농가\n', tmp_path)
    it = pick(ss, 'bento')['items']
    assert len(it) == 5 and it[1]['value'] == '120' and it[1]['hot'] and it[1]['size'] == 'big' and it[4] == {'quote': '걱정이 줄었어요', 'cite': '참여 농가'}
    ss = slides('# 보고\n## 주요 성과\n- 참여 농가 120곳\n- 매출 45억원\n- 신규 고용 32명\n', tmp_path)
    assert pick(ss, 'stats') and not any(s['layout'] == 'bento' for s in ss)


def test_many_photos_flow_and_none_is_dropped(tmp_path):
    ss = slides('# 보고\n## 현장\n' + ''.join(f'![사진{k}](p{k}.jpg)\n' for k in range(11)), tmp_path)
    ps = [s for s in ss if s['layout'] == 'photos']
    assert [len(p['photos']) for p in ps] == [8, 3] and ps[0]['film'] is True and 'film' not in ps[1]


def test_works_reads_short_years_and_skips_the_number_column(tmp_path):
    ss = slides("# 보고\n## 최근 3년 사업 실적\n- '23년 시범 온실 구축 (국비 3억원)\n- '24년 관수 장비 보급\n## 용역 수행 실적\n| 번호 | 용역명 | 발주기관 | 기간 | 금액(천원) |\n|---|---|---|---|---|\n| 1 | 관수 설계 | A시 | 2024.03~2024.11 | 120,000 |\n| 2 | 관제 화면 | B군 | 2023.05~2023.12 | 85,000 |\n", tmp_path)
    a, b = [s['items'] for s in ss if s['layout'] == 'works']
    assert a == [{'when': "'23", 'title': '시범 온실 구축', 'text': '국비 3억원'}, {'when': "'24", 'title': '관수 장비 보급'}]
    assert b[0] == {'when': '2024.03~2024.11', 'title': '관수 설계', 'text': 'A시', 'tag': '120,000천원'}


def test_case_number_keeps_its_name(tmp_path):
    ss = slides('# 소개\n## 온실 사례\n- 배경: 누수가 잦았음\n- 추진 내용: 배관 교체\n- 성과: 누수 신고 75% 감소, 점검 시간 3시간 → 30분\n![현장](c.jpg)\n', tmp_path)
    assert [s['label'] for s in pick(ss, 'case')['stats']] == ['누수 신고 감소', '점검 시간 3시간 → 30분']


def test_roman_numbered_heading_can_be_saved():
    assert 'title: 향후 계획' in draft.dump_yaml({'slides': [{'layout': 'big', 'title': draft.Roman('향후 계획')}]}, [], 'd')


def test_name_lists_become_a_roster_but_duties_do_not(tmp_path):
    ss = slides('# 소개\n## 협력 기관\n- 공공: 시립 도서관, 교육청, 기록원\n- 기업: 가람 식품, 미르 전자, Contoso\n## 참여 기관\n- 도서관: 자료를 모으고, 전시를 연다\n- 교육청: 강사를 보낸다\n- 군청: 자리를 빌려준다\n', tmp_path)
    assert pick(ss, 'roster')['groups'] == [{'name': '공공', 'items': ['시립 도서관', '교육청', '기록원']}, {'name': '기업', 'items': ['가람 식품', '미르 전자', 'Contoso']}]
    assert sum(s['layout'] == 'roster' for s in ss) == 1 and pick(ss, 'cards')


def test_intro_paragraph_becomes_a_statement(tmp_path):
    t = '누구나 처음 보는 화면 앞에서 망설이지 않도록 길을 냅니다. 글자는 줄이고, 순서는 바로 세웁니다.'
    ss = slides(f'# 모임\n## 우리가 하는 일\n{t}\n## 비 오는 날\n{t}\n', tmp_path)
    s = pick(ss, 'statement')
    assert s['title'] == '우리가 하는 일' and s['text'] == t and sum(x['layout'] == 'statement' for x in ss) == 1
