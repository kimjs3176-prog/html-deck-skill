"""초안 → 뼈대: 번호 목록 · 시기 · 바뀐 수 · 단위를 원문 뜻대로 읽는지.  python3 -m pytest tests"""
import os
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
    assert [s['title'] for s in ss if s['layout'] == 'section'] == ['배경', '내용', '결과']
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
    assert [s['title'] for s in ss if s['layout'] == 'section'] == ['개요', '계획', '효과']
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
