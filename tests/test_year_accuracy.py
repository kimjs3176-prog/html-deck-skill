"""연도별 실적판의 비율, 표시값과 표 자동 변환을 함께 검증한다."""
import html
import re
import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugin/skills/html-deck/scripts'))
import build  # noqa: E402
import draft  # noqa: E402


def bars(values, unit='건'):
    return build.year_bars({'label': '계약', 'unit': unit, 'trend': values},
                           list(range(2020, 2020 + len(values))))


def heights(h):
    return [Decimal(a) for a in re.findall(r'height:([^%"]+)%', h)]


@pytest.mark.parametrize('values', [
    [0, 1, 10, 19, 20, 21, 1000],
    ['0.00000001', '0.01', '25.00'],
    [1, 2, 3], [1, '1,000', '10,000,000'],
    [0, 0, 0], ['0.10', '0.20', '0.30'],
    ['1e-100', '1e100', '1e300'],
])
def test_height_tracks_ratio(values):
    numbers = [Decimal(str(v).replace(',', '')) for v in values]
    got = heights(bars(values))
    assert len(got) == len(numbers)
    for h, n in zip(got, numbers):
        expected = n * 100 / (max(numbers) or 1)
        assert 0 <= h <= 100
        assert abs(h - expected) <= expected * Decimal('1e-12')


@pytest.mark.parametrize('missing', [None, '', '  ', '-', ' – ', '—'])
def test_tiny_zero_and_missing_have_separate_labels(missing):
    h = bars([1000, 1, 0, missing, 500])
    assert heights(h) == [100, Decimal('0.1'), 0, 0, 50]
    assert re.findall(r'<em>(.*?)</em>', h) == ['1,000', '1', '0', '–']
    assert '2021 1건, 2022 0건, 2023 미집계' in h
    assert 'title="2021 1건"' in h


def test_all_missing_and_missing_last():
    with pytest.raises(build.DeckError, match='모두'):
        bars([None, '-', '—'])
    item = {'label': '가', 'trend': [0, 1, None]}
    with pytest.raises(build.DeckError, match='value'):
        render(item)
    h = render(dict(item, value='미정'))
    assert '미정' in h and '2025 미집계' in h and heights(h)[:3] == [0, 100, 0]


def render(item, years=None):
    years = [2023, 2024, 2025] if years is None else years
    return build.L_years({'years': years}, [item, {'label': '나', 'trend': [1] * len(years)}], None)


def test_unit_precision_and_no_stale_value():
    item = {'label': '수입', 'unit': '억원', 'trend': ['0.01', '1,000', '12.00']}
    h = render(item)
    assert '2023 0.01억원, 2024 1,000억원, 2025 12.00억원' in h
    assert 'data-dec="2"' in h and '>12.00</span><small>억원</small>' in h
    assert 'value' not in item
    item['trend'][-1] = 0
    assert '>0</span><small>억원</small>' in render(item)


def test_unit_is_escaped_once():
    h = bars([1, 2, 3], 'a"&<')
    assert '2021 2a&quot;&amp;&lt;' in h and '&amp;amp;' not in h


@pytest.mark.parametrize('bad', [-1, 'NaN', 'inf', True, '12건', '1,2', '1,,000', '2%', '1e999'])
def test_invalid_value(bad):
    with pytest.raises(build.DeckError, match='trend|음수'):
        bars([1, bad, 3])


@pytest.mark.parametrize('years', [
    [2023, 2023, 2024], [2025, 2024, 2023], [2023, '2023년', 2025],
    [2023, '’23', 2025], ['2022', "'24", '2023'], [2023, None, 2025],
    [2023, True, 2025], ['1팀', '2팀', '3팀'], list(range(2017, 2026)),
])
def test_invalid_years(years):
    with pytest.raises(build.DeckError, match='years'):
        render({'trend': [1] * len(years)}, years)
    rows = [['계약(건)'] + ['1'] * len(years), ['수입(억원)'] + ['2'] * len(years)]
    assert draft.year_board(['구분', *map(str, years)], rows) is None


@pytest.mark.parametrize('years', [["'22", '2024년', '’25'], list(range(2019, 2027))])
def test_gaps_and_short_years_preserve_order(years):
    rows = [['계약(건)'] + ['1'] * len(years), ['수입(억원)'] + ['2'] * len(years)]
    board = draft.year_board(['구분', *map(str, years)], rows)
    assert board and len(board['years']) == len(years)
    h = render(board['items'][0], years)
    assert html.unescape(h).count('class="yc"') == 2 * len(years)


@pytest.mark.parametrize('label,values', [
    ('계약(건)', ['1%', '2%', '3%']), ('성공률(%)', ['1%', '2', '3%']),
    ('계약(건)', ['1,2', '2', '3']), ('계약(건)', ['1', '2', '—']),
])
def test_uncertain_table_is_not_a_board(label, values):
    assert draft.year_board(['구분', '2023', '2024', '2025'],
                            [[label, *values], ['수입(억원)', '1', '2', '3']]) is None


def test_draft_to_html_both_directions():
    rows = [['구분', '2023년', '2024년', '2025년'], ['계약(건)', '1', '0', '1,000'],
            ['성공률', '–', '0.10%', '25.00%']]
    for matrix in (rows, list(map(list, zip(*rows)))):
        board = draft.year_board(matrix[0], matrix[1:])
        assert [x['unit'] for x in board['items']] == ['건', '%']
        h = build.L_years(board, board['items'], None)
        assert heights(h) == [Decimal('0.1'), 0, 100, 0, Decimal('0.4'), 100]
        assert '2024 0.10%, 2025 25.00%' in h and '%%' not in h


@pytest.mark.parametrize('years,values', [
    (['2023', '2024', '2025'], ['10%', '11%', '12%']),
    (['2023', '2024', '2025'], ['10', '1,1', '12']),
    (['2023', '2023년', '2025'], ['10', '11', '12']),
])
def test_invalid_year_table_is_not_reinterpreted_as_chart(years, values):
    rows = [['구분', *years], ['계약(건)', *values], ['수입(억원)', '1', '2', '3']]
    unit = dict(head='실적', items=[], paras=[], quotes=[], imgs=[], tables=[rows])
    layout, slide, _ = draft.plan_unit(unit, '')
    assert layout == 'table' and slide['rows'] == rows[1:]


def test_explicit_zero_and_long_tiny_label():
    h = render({'value': 0, 'trend': [1000, '0.0000001', None], 'unit': '건'})
    assert '>0</span><small>건</small>' in h
    assert '<em>&gt;0</em>' in h and '2024 0.0000001건' in h
    assert '2025 미집계' in h


def test_valid_table_formats_and_unit_variants():
    years = ['연도', '2023', '2024', '2025']
    assert draft.year_board(years, [['수입(억 원)', '1', '2', '3'], ['매출(억원)', '3', '4', '5']]) is None
    assert draft.year_board(years, [['계약(건)', '1', '2'], ['수입(억원)', '1', '2', '3']]) is None
    assert draft.year_board(years, [['계약(건)', '1', '2', '3'], ['수입(억원)', '1', '–', '–']]) is None


def test_decimal_precision_from_yaml():
    h = build.L_stats(build.deckyaml.load('''years: [2023, 2024, 2025]
items:
  - {label: 수입, unit: 억원, trend: [0.10, 0.00, 25.00]}
  - {label: 계약, unit: 건, trend: [0, 1, 1000]}
'''), None)
    assert '2023 0.10억원, 2024 0.00억원, 2025 25.00억원' in h
    assert 'data-dec="2"' in h and '>25.00</span>' in h
