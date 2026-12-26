"""표지 짜임(cover)과 제목 등장(cover_motion)"""
import json
import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402

THEMES = sorted(os.listdir(os.path.join(ROOT, 'themes')))


def spec(t):
    return json.load(open(os.path.join(ROOT, 'themes', t, 'theme.json'), encoding='utf-8'))['cover']


def make(tmp_path, slide, theme='keynote', warn=lambda m: None):
    y = tmp_path / 'd.yaml'
    y.write_text(f'title: 시험\ntheme: {theme}\nslides:\n  - {slide}\n', encoding='utf-8')
    out = tmp_path / 'd.html'
    build.build(str(y), str(out), warn=warn)
    h = out.read_text(encoding='utf-8')
    return re.search(r'<section class="slide L-cover.*?</section>', h, re.S).group(0), out


TWO = 'title: "첫 줄 제목\\n==둘째 줄 제목=="'


def test_every_theme_names_a_cover_and_they_vary():
    got = [spec(t) for t in THEMES]
    assert all(c['layout'] in build.COVERS and c['motion'] in build.COVER_MOTIONS for c in got)
    assert {c['layout'] for c in got} == set(build.COVERS) and {c['motion'] for c in got} == set(build.COVER_MOTIONS)
    js = open(os.path.join(ROOT, 'engine', 'deck.js'), encoding='utf-8').read()
    assert all(f"'cv-{m}'" in js for m in build.COVER_MOTIONS if m != 'lines')


def test_choice_and_fallbacks(tmp_path):
    got = []
    lay = lambda s, t='stage': re.search(r'data-cover="(\w+)"', make(tmp_path, s, t, got.append)[0]).group(1)   # noqa: E731
    assert lay('{layout: cover, %s}' % TWO) == 'cross'
    assert lay('{layout: cover, title: 한 줄 제목}') == 'floor'                        # 엇갈릴 둘째 줄이 없다
    assert lay('{layout: cover, cover: column, %s}' % TWO) == 'column'
    assert not got
    assert lay('{layout: cover, cover: column, %s}' % TWO, 'classic') == 'side' and 'classic' in got[0]
    h, _ = make(tmp_path, '{layout: cover, cover_motion: scan, %s}' % TWO, 'keynote')
    assert 'data-fx="cv-scan"' in h and 'data-a="lines"' in h
    for bad in ('cover: diagonal', 'cover_motion: spin'):
        with pytest.raises(build.DeckError):
            make(tmp_path, '{layout: cover, %s, title: 가}' % bad)


LIVE = """
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(), out = {};
  await Promise.all(process.argv.slice(2).map(async f => {
    const p = await b.newPage({ viewport: { width: 960, height: 540 } }), bad = [];
    p.on('pageerror', e => bad.push(e.message));
    await p.goto('file://' + f);
    await p.waitForFunction(() => window.Deck && Deck.timing.intro > 0, null, { timeout: 60000 });
    await p.waitForTimeout(4000);
    out[f] = await p.evaluate(() => {
      const t = document.querySelector('.L-cover .title'), r = document.createRange(); r.selectNodeContents(t);
      const s = document.querySelector('#po .s1'), sig = document.querySelector('#sig').getBoundingClientRect();
      const ln = [...document.querySelectorAll('.L-cover .ln')].map(e => { const q = document.createRange(); q.selectNodeContents(e); return q.getBoundingClientRect().left; });
      return { text: t.textContent, lines: Math.round(t.offsetHeight / parseFloat(getComputedStyle(t).lineHeight)), gap: Math.abs(sig.left - r.getBoundingClientRect().left),
        faint: [t, ...t.querySelectorAll('.cw,.sc,.ln')].filter(e => +getComputedStyle(e).opacity < .99).length, ink: s && getComputedStyle(s).backgroundColor, ln };
    });
    out[f].bad = bad;
  }));
  await b.close(); console.log(JSON.stringify(out));
})();
"""


def test_opening_really_ends_with_the_whole_cover(tmp_path):
    """바로 띄운 화면이 아니라 오프닝을 거친 화면: 글이 모두 켜지고, 밑줄이 제목 왼쪽 끝에 서고, 줄이 다시 꺾이지 않는다"""
    files = {}
    for t in ('keynote', 'launch', 'stage', 'data', 'poster', 'editorial'):
        d = tmp_path / t
        d.mkdir()
        files[t] = str(make(d, '{layout: cover, title: "농업기술 이전과 사업화 지원\\n==현장 중심으로 다시 짜는 계획=="}', t)[1])
    js = tmp_path / 'live.js'
    js.write_text(LIVE, encoding='utf-8')
    r = subprocess.run(['node', str(js), *files.values()], capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    got = json.loads(r.stdout)
    for t, f in files.items():
        g = got[f]
        assert not g['bad'] and g['faint'] == 0 and g['lines'] == 2 and g['gap'] < 8, (t, g)
    assert got[files['poster']]['ink'] == 'rgb(244, 86, 42)'                             # 오른쪽 도형이 색을 가진다
    a, b = got[files['stage']]['ln']
    assert b - a > 40                                                                   # 긴 두 줄도 엇갈려 보인다


def test_editable_pptx_keeps_the_two_lines_apart(tmp_path):
    pptx = pytest.importorskip('pptx')
    _, h = make(tmp_path, '{layout: cover, %s}' % TWO, 'stage')
    x = tmp_path / 'd.pptx'
    subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'export.py'), str(h), '--pptx-edit', str(x)], check=True, capture_output=True, timeout=120)
    at = {s.text_frame.text: s.left for s in pptx.Presentation(str(x)).slides[0].shapes if s.has_text_frame}
    assert at['둘째 줄 제목'] > at['첫 줄 제목']
