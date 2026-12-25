"""여러 해 실적판(stats + years)과 문장 속 사진."""
import os
import re
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402
import draft  # noqa: E402


def make(tmp_path, slides, warn=None):
    y, out = tmp_path / 'd.yaml', tmp_path / 'd.html'
    y.write_text(f'title: 시험\ntheme: classic\nslides:\n{slides}', encoding='utf-8')
    build.build(str(y), str(out), warn=warn or (lambda m: None))
    return out.read_text(encoding='utf-8')


def board(items, years='[2023, 2024, 2025]'):
    return f'  - {{layout: stats, title: 실적, years: {years}, items: [{items}]}}\n'


def test_bars_start_at_zero_and_value_is_last(tmp_path):
    h = make(tmp_path, board('{label: 계약, unit: 건, trend: [50, 100, 200]}, {label: 상담, trend: [1000, 1500, 1200]}'))
    bars = re.findall(r'class="yb".*?</div>', h, re.S)
    assert re.findall(r'height:([\d.]+)%', bars[0]) == ['25.0', '50.0', '100.0']
    assert 'data-to="200.0"' in h and '>1,200</span>' in h
    assert 'aria-label="계약: 2023 50건, 2024 100건, 2025 200건"' in h


def test_empty_year_has_no_bar(tmp_path):
    h = make(tmp_path, board('{label: 계약, trend: ["-", 5, 10]}, {label: 상담, trend: [0, 0, 0]}'))
    bars = re.findall(r'class="yb".*?</div>', h, re.S)
    assert re.findall(r'height:([\d.]+)%', bars[0]) == ['0', '50.0', '100.0'] and '<em>–</em>' in bars[0] and '<em>5</em>' in bars[0]
    assert re.findall(r'height:([\d.]+)%', bars[1]) == ['0', '0', '0']


@pytest.mark.parametrize('items, years, word', [
    ('{label: 가, trend: [1, 2]}, {label: 나, trend: [1, 2, 3]}', '[2023, 2024, 2025]', '3개'),
    ('{label: 가, trend: [1, -2, 3]}, {label: 나, trend: [1, 2, 3]}', '[2023, 2024, 2025]', '음수'),
    ('{label: 가, trend: [1, 2, "-"]}, {label: 나, trend: [1, 2, 3]}', '[2023, 2024, 2025]', 'value'),
    ('{label: 가, trend: [1, 2, 3]}', '[2023, 2024, 2025]', '2~6'),
    ('{label: 가, trend: [1, 2]}, {label: 나, trend: [1, 2]}', '[2024, 2025]', 'years'),
])
def test_bad_boards_say_why(tmp_path, items, years, word):
    with pytest.raises(build.DeckError, match=word):
        make(tmp_path, board(items, years))


def test_plain_stats_keep_four(tmp_path):
    with pytest.raises(build.DeckError, match='1~4'):
        make(tmp_path, '  - {layout: stats, title: 실적, items: [{value: 1}, {value: 2}, {value: 3}, {value: 4}, {value: 5}]}\n')


def test_photo_in_sentence(tmp_path):
    pytest.importorskip('PIL.Image').new('RGB', (900, 600), 'green').save(tmp_path / 'a b.jpg')
    got = []
    h = make(tmp_path, '  - {layout: statement, text: "연구실의 ((a b.jpg 실험실))기술을 ((none.jpg)) 현장에 놓습니다"}\n', got.append)
    assert h.count('class="tok pic"') == 1 and 'alt="실험실"' in h and 'data-pic' not in h
    assert any('none.jpg' in m for m in got)
    assert 'data-title="연구실의 기술을 현장에 놓습니다"' in h


def test_unmark_keeps_plain_spacing():
    assert build.unmark('**가** 나\n==다==', ' ') == '가 나 다'


def table(hdr, *rows):
    return draft.year_board(hdr, [list(r) for r in rows])


def test_draft_picks_board():
    b = table(['구분', '2023년', '2024년', '2025년'], ('계약(건)', '10', '12', '15'), ('기술료(억원)', '-', '9.0', '9.5'))
    assert b['years'] == ['2023', '2024', '2025']
    assert b['items'][1] == {'label': '기술료', 'unit': '억원', 'trend': ['-', '9.0', '9.5']}
    t = table(['연도', '매출(억원)', '인원(명)'], ('2023', '10', '5'), ('2024', '12', '6'), ('2025', '15', '9'))
    assert [i['label'] for i in t['items']] == ['매출', '인원'] and t['items'][0]['trend'] == ['10', '12', '15']


def test_draft_leaves_charts_alone():
    y = ['구분', '2023', '2024', '2025']
    assert table(y, ('계약(건)', '1', '2', '3'), ('출원(건)', '1', '2', '3')) is None            # 같은 단위 둘은 차트
    assert table(y, ('가(%)', '20', '30', '40'), ('나(%)', '30', '30', '30'), ('다(%)', '30', '20', '20'), ('라(%)', '20', '20', '10')) is None      # 더해 100%
    assert table(y, ('매출(억원)', '1', '2', '3'), ('인원(명)', '1', '2', '-')) is None            # 마지막 해가 비면 표로
    assert table(['구분', '1팀', '2팀', '3팀'], ('매출(억원)', '1', '2', '3'), ('인원(명)', '1', '2', '3')) is None
