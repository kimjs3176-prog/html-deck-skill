"""뜻이 분명한 다른 표기는 맞춰 읽고, 분명하지 않으면 고치는 법을 알린다."""
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'plugin', 'skills', 'html-deck', 'scripts'))
import build  # noqa: E402
import deckyaml  # noqa: E402
import forgive  # noqa: E402

T = lambda t: forgive.tidy(deckyaml.load(t))  # noqa: E731


def make(tmp_path, slide):
    p, got = tmp_path / 'd.yaml', []
    p.write_text('title: 가\nslides:\n  - ' + slide + '\n', encoding='utf-8')
    h = open(build.build(str(p), str(tmp_path / 'd.html'), 'classic', warn=got.append)[0], encoding='utf-8').read()
    return h[h.index('<section'):h.rindex('</section>')].replace('\u00a0', ' '), got


@pytest.mark.parametrize('slide, words', [
    ('{layout: cards, items: [하나, 예산: 3억원]}', ['하나', '예산', '3억원']),
    ('{layout: timeline, steps: [{date: 3월, name: 접수, desc: 온라인}, 검토]}', ['3월', '접수', '온라인', '검토']),
    ('{layout: stats, items: [42명, {number: 3, name: 지점}, 매출: 12억원]}', ['42', '명', '지점', '매출', '12', '억원']),
    ('{layout: compare, left: 종이, right: {name: 온라인, points: [빠름]}}', ['종이', '온라인', '빠름']),
    ('{layout: quote, quote: 좋아요, by: 손님}', ['좋아요', '손님']),
    ('{layout: table, rows: [{이름: 갑, 값: 1}, {이름: 을, 값: 2}]}', ['이름', '갑', '을']),
    ('{layout: table, headers: [가, 나], rows: [[갑, 1]]}', ['갑']),
    ('{layout: plan, items: [{name: 이름, items: [첫째]}, 둘]}', ['이름', '첫째', '둘']),
    ('{layout: funnel, items: [방문: 100명, 가입: 20명]}', ['방문', '100명', '가입', '20명']),
    ('{layout: infographic, type: rings, items: [30%, {value: 40, name: 나}]}', ['30', '40', '나']),
])
def test_other_spellings_show_everything(tmp_path, slide, words):
    h, got = make(tmp_path, slide)
    assert [w for w in words if w not in h] == [] and got == []


def test_chart_shapes():
    ch = T('{layout: chart, title: 매출, type: column, labels: [가, 나], values: ["1,200명", 300명]}')['chart']
    assert (ch['type'], ch['unit'], [float(v) for v in ch['series'][0]['data']]) == ('bar', '명', [1200, 300])
    assert [x['name'] for x in T('{layout: chart, chart: {labels: [가], series: {올해: [1], 작년: [2]}}}')['chart']['series']] == ['올해', '작년']
    mixed = T('{layout: chart, chart: {labels: [가, 나], series: [{name: x, data: [30%, 5명]}]}}')['chart']
    assert mixed['series'][0]['data'] == ['30%', '5명'] and 'unit' not in mixed


def test_right_names_are_left_alone():
    t = '{layout: cards, title: 가, cards: [{title: 나, text: 다, more: 라}], items: [버릴 것]}'
    assert T(t) == deckyaml.load(t)


@pytest.mark.parametrize('slide, msg', [
    ('{layout: crads, cards: [가]}', '"cards" 를 쓰려던'), ('{title: 이름만}', 'layout 칸이 없습니다'), ('글만 씀', '칸 묶음'),
    ('{layout: cards, cards: [가, 나, 다, 라, 마, 바, 사]}', '지금 7개 — 장을 나누세요'), ('{layout: stats, items: [[1, 2]]}', '이렇게 쓰세요: items'),
])
def test_unclear_ones_are_explained(tmp_path, slide, msg):
    with pytest.raises(build.DeckError, match=msg):
        make(tmp_path, slide)


def test_missing_icon_is_reported(tmp_path):
    assert any('아이콘 "usres"' in w and 'users' in w for w in make(tmp_path, '{layout: cards, cards: [{title: 가, icon: usres}]}')[1])


def test_title_only_cards_are_numbered_without_warnings(tmp_path):
    h, got = make(tmp_path, '{layout: cards, title: 할 일, cards: [하나, 둘, 셋]}')
    assert got == [] and '>01<' in h and '>03<' in h and 'n3 bare' in h
    assert 'bare' not in make(tmp_path, '{layout: cards, cards: [{title: 가, text: 나}, 다]}')[0]


def test_infographic_names_are_understood():
    g = T('{layout: gantt, months: [1월, 2월], tasks: [{label: 조사, start: 1, end: 2}]}')
    assert g['cols'] == ['1월', '2월'] and g['rows'] == [{'name': '조사', 'from': 1, 'to': 2}]
    v = T('{layout: versus, before: 전, after: {title: 후}, items: [{name: 시간, before: 30, after: 12}]}')
    assert (v['left'], v['right'], v['rows']) == ({'name': '전'}, {'name': '후'}, [{'label': '시간', 'left': 30, 'right': 12}])
    b = T('{layout: branch, question: 다 있나요?, branches: [{name: 예, items: [접수]}, {name: 아니오, items: [보완]}]}')
    assert b['ask'] == '다 있나요?' and b['paths'][1] == {'label': '아니오', 'steps': ['보완']}
    assert T('{layout: hierarchy, root: 단장, children: [{name: 총괄, members: [예산]}]}')['groups'] == [{'title': '총괄', 'items': ['예산']}]


def test_english_deck_has_no_korean_words(tmp_path):
    slide = '{layout: versus, title: Before and after the garden, left: Today, right: With garden, rows: [{label: Cooling cost, left: 21000, right: 16000, unit: USD}]}\n' \
            '  - {layout: steps, title: Where the project stands today, items: [{when: March, title: Design and permits, status: done}, {when: June, title: Opening, status: next}]}'
    def page(t):
        (tmp_path / 'e.yaml').write_text(t, encoding='utf-8')
        return open(build.build(str(tmp_path / 'e.yaml'), str(tmp_path / 'e.html'), 'classic', warn=lambda m: None)[0], encoding='utf-8').read()
    h = page('title: Garden\nslides:\n  - ' + slide + '\n')
    body = h[h.index('<section'):h.index('<div id="hud">')]
    assert '<html lang="en"' in h and '"lang": "en"' in h and not re.search('[가-힣]', body) and '>Metric<' in body and '>Done<' in body
    h = page('title: Garden\nlang: ko\nslides:\n  - ' + slide + '\n')
    assert '<html lang="ko"' in h and '>비교 항목<' in h


def test_missing_chart_values_stay_empty(tmp_path):
    h, got = make(tmp_path, '{layout: chart, title: 수확, chart: {type: line, unit: 톤, labels: [2022, 2023, 2024], series: [{name: 수확, data: [12, null, "18"]}]}}')
    assert '[12.0, null, 18.0]' in h.replace('&quot;', '"') and '2023' in h and '2022 12톤, 2024 18톤' in h and not got
    assert T('{layout: chart, chart: {labels: [가, 나], series: [{name: x, data: [30%, "-"]}]}}')['chart']['unit'] == '%'
    with pytest.raises(build.DeckError, match='비어 있습니다'):
        make(tmp_path, '{layout: chart, title: 몫, chart: {type: donut, labels: [가, 나], series: [{name: 몫, data: [1, null]}]}}')


def test_stacked_chart_names(tmp_path):
    two = 'labels: [가, 나], series: [{name: x, data: [3, 4]}, {name: y, data: [1, 2]}]'
    for t, kind in (('stacked', 'bar'), ('누적 가로 막대', 'hbar'), ('stacked-bar', 'bar'), ('bar, stacked: true', 'bar')):
        ch = T('{layout: chart, chart: {type: %s, %s}}' % (t, two))['chart']
        assert ch['type'] == kind and ch['stack'] is True
    with pytest.raises(build.DeckError, match='음수'):
        make(tmp_path, '{layout: chart, title: 몫, chart: {type: bar, stack: true, labels: [가], series: [{name: x, data: [-1]}, {name: y, data: [2]}]}}')
    assert 'stack' not in build.check_chart({'type': 'line', 'stack': True, 'labels': ['가'], 'series': [{'name': 'x', 'data': [1]}, {'name': 'y', 'data': [2]}]})
