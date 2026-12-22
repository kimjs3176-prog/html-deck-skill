"""원고 읽기: 쓴 글자가 화면에 그대로 나오고, 잘못 쓴 줄은 줄 번호와 고치는 법이 나온다."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'plugin', 'skills', 'html-deck', 'scripts'))
import build  # noqa: E402
import deckyaml  # noqa: E402


def make(tmp_path, text, warn=lambda m: None):
    p = tmp_path / 'd.yaml'
    p.write_text(text, encoding='utf-8')
    h = open(build.build(str(p), str(tmp_path / 'd.html'), 'classic', warn=warn)[0], encoding='utf-8').read()
    return h[h.index('<section'):h.rindex('</section>')]


def test_numbers_keep_their_written_form():
    v = deckyaml.load('[10:30, 1:20:05, 010, 3.10, +15, -4, 1e3, 1500]')
    assert [str(x) for x in v] == ['10:30', '1:20:05', '010', '3.10', '+15', '-4', '1e3', '1500']
    assert v[2] == 10 and v[3] == 3.1 and v[4] + 1 == 16 and f'{v[3]}|{v[3]:.1f}' == '3.10|3.1'
    assert json.dumps(v[2:6]) == '[10, 3.1, 15, -4]'                       # 차트로 넘어가는 값은 보통 숫자
    assert deckyaml.load('{3: 가}') == {3: '가'} and deckyaml.load('a: &x {b: 1}\nc: {<<: *x, d: 2}')['c'] == {'b': 1, 'd': 2}


def test_written_text_reaches_the_slide(tmp_path):
    h = make(tmp_path, 'slides:\n  - {layout: steps, title: 하루, items: [{when: 10:30, title: 모임}, {when: 13:00, title: 점심}]}\n'
                       '  - layout: compare\n    title: 견줌\n    before: {title: 전, items: [가]}\n    after:\n      title: 후\n      items:\n        - 예산: 3억원\n'
                       '  - {layout: stats, title: 수, items: [{value: 3.10, label: 평점}, {value: 1500, label: 명}]}\n')
    assert '10:30' in h and '630' not in h and '예산: 3억원' in h.replace('\u00a0', ' ') and '3.10' in h
    assert "{'" not in h and '&#x27;' not in h


@pytest.mark.parametrize('line, msg', [
    ('    title: 제목: 부제', '따옴표로 감싸'),
    ('    title: **굵게** 글', '\\* & %'),
    ('    title: "인용" 뒤의 글', '따옴표의 짝'),
    ('\ttitle: 가', '탭'),
    ('    title: yes', 'yes'),
    ('    title: {가: 1, 나: 2}', '묶음'),
])
def test_mistakes_say_where_and_how(tmp_path, line, msg):
    with pytest.raises(build.DeckError, match=msg) as e:
        make(tmp_path, f'title: 발표\nslides:\n  - layout: cover\n{line}\n')
    assert '4줄' in str(e.value) or '1장' in str(e.value)


def test_same_field_twice_is_reported(tmp_path):
    got = []
    make(tmp_path, 'slides:\n  - layout: cover\n    title: 가\n    title: 나\n', got.append)
    assert len([w for w in got if '두 번' in w and '4줄' in w]) == 1


def test_question_marks_commas_and_hashes_stay_in_the_text():
    """한 줄 묶음의 물음표·쉼표, 낱말에 붙은 '#' 은 글이다. 줄 앞이나 빈칸이 뒤따르는 '#' 은 설명."""
    assert deckyaml.load('{title: 시작할까요?, value: 1,250, text: 물, 흙, 볕, unit: 명}') == {'title': '시작할까요?', 'value': '1,250', 'text': '물, 흙, 볕', 'unit': '명'}
    assert deckyaml.load('[왜?, 1, 2]') == ['왜?', 1, 2]
    assert deckyaml.load('accent: #FF7A00\ntitle: 우리의 #1 목표   # 설명\n#주석\nitems:\n  - 가나\n  #- 다라\n  - #태그\n') == {'accent': '#FF7A00', 'title': '우리의 #1 목표', 'items': ['가나', '#태그']}
