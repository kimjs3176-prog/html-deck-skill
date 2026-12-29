"""차트에서 한 갈래만 진하게(highlight: 이름) · 인용에 말한 사람의 얼굴과 직함(face·role)"""
import json
import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402

TWO = 'series: [{name: 가, data: [3, 4, 5]}, {name: 우리 기술, data: [1, 6, 9]}]'
ONE = 'series: [{name: 가, data: [3, 4, 5]}]'


def make(tmp_path, *slides, theme='keynote'):
    said, y, out = [], tmp_path / 'd.yaml', tmp_path / 'd.html'
    y.write_text(f'title: 시험\ntheme: {theme}\nslides:\n' + ''.join(f'  - {s}\n' for s in slides), encoding='utf-8')
    build.build(str(y), str(out), warn=said.append)
    return re.findall(r'<section class="slide.*?</section>', out.read_text(encoding='utf-8'), re.S), said, out


def chart(kind, hi, series, extra=''):
    return f'{{layout: chart, title: 차트, chart: {{type: {kind}, labels: [2023, 2024, 2025], highlight: {hi}, {series}{extra}}}}}'


def spec(html):
    return json.loads(re.search(r'data-chart="([^"]*)"', html).group(1).replace('&quot;', '"'))


@pytest.mark.parametrize('kind', ['line', 'bar', 'hbar'])
def test_a_name_picks_one_series(tmp_path, kind):
    s, said, _ = make(tmp_path, chart(kind, '우리 기술', TWO))
    assert spec(s[0])['focus'] == 1 and 'highlight' not in spec(s[0]) and not said


def test_one_series_keeps_numbers_and_takes_label_names(tmp_path):
    for hi in ('1', '"1"', '2024', '"2024"'):
        s, _, _ = make(tmp_path, chart('bar', hi, ONE))
        assert spec(s[0])['highlight'] == (1 if hi != '2024' else 2024) and 'focus' not in spec(s[0])


def test_wrong_use_is_told(tmp_path):
    with pytest.raises(build.DeckError, match='우리 기술'):
        make(tmp_path, chart('line', '없는 이름', TWO))
    assert any('이름' in m for m in make(tmp_path, chart('line', '1', TWO))[1])
    s, said, _ = make(tmp_path, chart('bar', '우리 기술', TWO, ', stack: true'))
    assert 'focus' not in spec(s[0]) and any('stack' in m for m in said)


def test_quote_with_face_and_role(tmp_path):
    Image = pytest.importorskip('PIL.Image')
    Image.new('RGB', (300, 400), (120, 130, 140)).save(tmp_path / 'f.png')
    s, said, _ = make(tmp_path, '{layout: quote, text: 한마디, cite: 홍길동, role: 대표, face: f.png}', '{layout: quote, text: 한마디, cite: 홍길동}', '{layout: quote, text: 한마디, role: 대표}')
    assert re.search(r'class="by".*<img class="face" src="data:[^"]+" alt="홍길동"><cite>홍길동<small>대표</small></cite>', s[0])
    assert 'class="by"' not in s[1] and '<cite' in s[1] and '대표' not in s[2]
    assert len([m for m in said if 'cite' in m]) == 1


def test_in_a_browser(tmp_path):
    Image = pytest.importorskip('PIL.Image')
    Image.new('RGB', (300, 400), (120, 130, 140)).save(tmp_path / 'f.png')
    _, _, out = make(tmp_path, chart('line', '우리 기술', TWO), chart('hbar', '우리 기술', TWO), '{layout: quote, text: 한마디, cite: 홍길동, role: 대표, face: f.png}', theme='classic')
    r = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'check.js'), str(out)], capture_output=True, text=True, timeout=180)
    assert '오류 0개 · 문제 0개' in r.stdout, r.stdout + r.stderr


def test_powerpoint_chart_keeps_the_focus(tmp_path):
    pptx = pytest.importorskip('pptx')
    three = 'series: [{name: 가, data: [30, 48, 50]}, {name: 우리 기술, data: [10, 60, 90]}, {name: 나, data: [40, 47, 49]}]'
    _, _, out = make(tmp_path, chart('line', '우리 기술', three), theme='classic')
    p = tmp_path / 'd.pptx'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'export.py'), str(out), '--pptx-edit', str(p)], capture_output=True, text=True, timeout=180)
    assert p.exists(), r.stdout + r.stderr
    ch = next(x.chart for x in pptx.Presentation(str(p)).slides[0].shapes if x.has_chart)
    lines = [s.format.line for s in ch.plots[0].series]
    spread = [max(c) - min(c) for c in (tuple(x.color.rgb) for x in lines)]
    assert not ch.has_legend and lines[1].width > lines[0].width == lines[2].width
    assert spread[1] > 100 and max(spread[0], spread[2]) < 40        # 강조만 색, 나머지는 회색
    moved = [float(v) for v in ch._chartSpace.xpath('.//c:dLbl/c:layout/c:manualLayout/c:y/@val')]
    assert len(moved) == 1 and moved[0] > .01                        # 끝값이 붙은 이름은 아래로 비켜 선다
