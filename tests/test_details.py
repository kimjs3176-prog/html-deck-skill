"""템플릿 세부: 화면에서 실제로 잰 값으로 확인한다"""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402

DECK = """title: 시험
theme: {t}
slides:
  - {{layout: stats, badge: 배지, kicker: 가, title: 수치, items: [{{value: 5, label: 가, meter: 0.3}}, {{value: 6, label: 나, meter: 1}}]}}
  - layout: stats
    kicker: 한눈에 보기
    title: 여섯 지표가 걸어온 길
    years: [2021, 2022, 2023, 2024, 2025]
    items: [{items}]
    note: 출처와 기준을 여기에 적습니다
"""
ITEMS = ', '.join('{label: 지표 %d, unit: 건, trend: [120, 138, 151, 176, 204], delta: +15.9%%}' % n for n in range(6))
THEMES = ['orbit', 'breeze', 'briefing', 'zoom', 'voyage', 'classic']

LIVE = """
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(), out = {};
  await Promise.all(process.argv.slice(2).map(async f => {
    const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
    const at = async i => { await p.goto('file://' + f + '?still&nomenu&s=' + i); await p.waitForFunction(() => window.Deck); await p.waitForTimeout(1000); };
    await at(1);
    const a = await p.evaluate(() => {
      const box = q => document.querySelector(q).getBoundingClientRect();
      return { bars: [...document.querySelectorAll('.slide.on .meter')].map(m => { const i = m.firstElementChild.getBoundingClientRect(), r = m.getBoundingClientRect(); return [i.width / r.width, i.left - r.left]; }),
        line: Math.abs(box('#sig').left - box('.slide.on .title').left) };
    });
    await at(2);
    a.over = await p.evaluate(() => document.querySelector('.slide.on .bd > *').getBoundingClientRect().bottom - document.querySelector('.slide.on .note').getBoundingClientRect().top);
    out[f] = a;
  }));
  await b.close(); console.log(JSON.stringify(out));
})();
"""


@pytest.fixture(scope='module')
def seen(tmp_path_factory):
    d = tmp_path_factory.mktemp('details')
    files = {}
    for t in THEMES:
        (d / f'{t}.yaml').write_text(DECK.format(t=t, items=ITEMS), encoding='utf-8')
        files[t] = str(d / f'{t}.html')
        build.build(str(d / f'{t}.yaml'), files[t], warn=lambda m: None)
    (d / 'live.js').write_text(LIVE, encoding='utf-8')
    r = subprocess.run(['node', str(d / 'live.js'), *files.values()], capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    got = json.loads(r.stdout)
    return {t: got[f] for t, f in files.items()}


@pytest.mark.parametrize('t', THEMES)
def test_bar_length_title_line_and_note(seen, t):
    g = seen[t]
    assert [round(w, 2) for w, _ in g['bars']] == [.3, 1] and all(abs(x) < 1 for _, x in g['bars'])   # 막대는 값만큼, 왼쪽부터
    assert g['line'] < 2                                                                              # 밑줄과 제목의 왼쪽 끝
    assert g['over'] <= 0                                                                             # 실적판이 아래 설명에 닿지 않는다


def test_check_reports_body_over_note_and_shoots_settled_badge(tmp_path):
    y, h = tmp_path / 'd.yaml', tmp_path / 'd.html'
    y.write_text(DECK.format(t='breeze', items=ITEMS), encoding='utf-8')
    build.build(str(y), str(h), warn=lambda m: None)
    run = lambda: subprocess.run(['node', os.path.join(ROOT, 'scripts', 'check.js'), str(h), '--shots', str(tmp_path / 's')], capture_output=True, text=True, timeout=120).stdout   # noqa: E731
    assert '겹침' not in run()
    Image = pytest.importorskip('PIL.Image')
    im = Image.open(tmp_path / 's' / '01.png').convert('RGB')
    dark = min(sum(p) for p in im.crop((190, 150, 420, 215)).getdata())
    assert dark < 250                                                                                 # 글자가 투명한 채로 찍히지 않는다
    s = h.read_text(encoding='utf-8')
    h.write_text(s.replace('</head>', '<style>.nums.yrs{translate:0 60px}</style></head>', 1), encoding='utf-8')
    assert '겹침' in run()
