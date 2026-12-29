"""절정(peak: true): 핵심 하나가 크게 떴다가 제자리에 · 카드가 펼쳐져 다음 장이 됨"""
import json
import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402

CARDS = '{layout: cards, peak: true, title: 남은 일, cards: [{title: 하나}, {title: 둘, hot: true}, {title: 셋}]}'
BIG = '{layout: big, peak: true, value: 38, unit: "%", title: 줄어든 물}'


def make(tmp_path, *slides, theme='keynote'):
    said, y, out = [], tmp_path / 'd.yaml', tmp_path / 'd.html'
    y.write_text(f'title: 시험\ntheme: {theme}\nslides:\n' + ''.join(f'  - {s}\n' for s in slides), encoding='utf-8')
    build.build(str(y), str(out), warn=said.append)
    return re.findall(r'<section class="slide[^>]*>', out.read_text(encoding='utf-8')), said, out


def test_peak_picks_the_hot_item_or_the_last(tmp_path):
    s, said, _ = make(tmp_path, CARDS, '{layout: stats, peak: true, title: 숫자, items: [{value: 1, label: 가}, {value: 2, label: 나}]}', BIG)
    assert ['data-peak="2"' in s[0], 'data-peak="2"' in s[1], 'data-peak="1"' in s[2]] == [True] * 3 and not said


def test_hot_is_allowed_on_a_peak_stat(tmp_path):
    s, said, _ = make(tmp_path, '{layout: stats, peak: true, title: 숫자, items: [{value: 1, label: 가, hot: true}, {value: 2, label: 나}]}')
    assert 'data-peak="1"' in s[0] and not said


@pytest.mark.parametrize('slide, word', [
    ('{layout: quote, peak: true, text: 말, cite: 이름}', 'peak 는'),
    ('{layout: big, peak: true, title: 말만}', 'peak 는'),
    ('{layout: cards, peak: true, point: true, title: 둘 다, cards: [{title: 가}, {title: 나}]}', 'point'),
])
def test_peak_where_it_cannot_work_warns(tmp_path, slide, word):
    s, said, _ = make(tmp_path, slide)
    assert 'data-peak' not in s[0] and any(word in w for w in said)


PIC = '{layout: photos, peak: true, title: 현장, photos: [{src: a.jpg, hot: true}, {src: a.jpg}]}'


def test_peak_photo_fills_the_screen_and_hides_the_line(tmp_path):
    from PIL import Image
    Image.new('RGB', (1600, 1000), '#456').save(tmp_path / 'a.jpg')
    assert any('peak 는' in w for w in make(tmp_path, PIC.replace('title:', 'spread: true, title:'))[1])
    for theme in ('keynote', 'zoom'):
        s, said, out = make(tmp_path, '{layout: cards, title: 앞, cards: [{title: 가}, {title: 나}]}', PIC, theme=theme)
        assert 'data-peak="1"' in s[1] and not said
        js = tmp_path / 'p.js'
        js.write_text('''const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto('file://' + process.argv[2] + '?nomenu'); await p.waitForFunction(() => window.Deck && Deck.cur === 0);
  const r = await p.evaluate(async () => {
    const wait = t => new Promise(f => setTimeout(f, t)), on = () => getComputedStyle(document.querySelector('#sig')).filter;
    Deck.jump(1); await wait(150); Deck.skip(); const tl = Deck.build(1), P = tl._peak; tl.pause(); tl.time(P.at[1] - .02);
    const q = P.pic.getBoundingClientRect(), R = { l: q.left, t: q.top, r: q.right, b: q.bottom, hid: on() };
    Deck.jump(0); await wait(100); R.left = on(); tl.progress(1); R.end = on(); tl.time(P.at[0] - .15); R.back = on(); return R;
  });
  console.log(JSON.stringify(r)); await b.close();
})();''', encoding='utf-8')
        r = subprocess.run(['node', str(js), str(out)], capture_output=True, text=True, timeout=90)
        if r.returncode and 'Cannot find module' in r.stderr:
            pytest.skip('playwright 없음')
        assert r.returncode == 0, r.stderr
        v = json.loads(r.stdout)
        assert v['l'] <= 0 and v['t'] <= 0 and v['r'] >= 1920 and v['b'] >= 1080, v
        assert v['hid'] == 'opacity(0)' and v['left'] == v['end'] == v['back'] == 'opacity(1)', v


def test_too_many_peaks_and_bad_value(tmp_path):
    assert any('두세 장' in w for w in make(tmp_path, *[BIG] * 4)[1])
    assert any('maker' in w for w in make(tmp_path, BIG, theme='maker')[1])
    with pytest.raises(build.DeckError, match='peak'):
        make(tmp_path, BIG.replace('peak: true', 'peak: 2'))


def test_peak_and_card_in_the_browser(tmp_path):
    """크게 떴다가 정확히 제자리로, 나머지도 다시 또렷하게. 카드는 화면을 채운 뒤 흔적 없이 사라짐"""
    out = make(tmp_path, '{layout: cards, title: 할 일, cards: [{title: 자동 급수}, {title: 조사}]}', '{layout: section, title: 자동 급수}', CARDS, theme='classic')[2]
    js = tmp_path / 't.js'
    js.write_text('''const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto('file://' + process.argv[2] + '?nomenu'); await p.waitForFunction(() => window.Deck && Deck.cur === 0);
  const r = await p.evaluate(async () => {
    const wait = t => new Promise(f => setTimeout(f, t)), R = {};
    Deck.jump(0); await wait(100); Deck.skip(); Deck.go(1, 1); Deck.busy.pause();
    Deck.busy.time(Deck.busy.duration() * .74); const q = document.querySelector('.lk-pane').getBoundingClientRect(); R.pane = q.width / 1920;
    Deck.busy.resume(); Deck.skip(); await wait(100); R.left = document.querySelectorAll('.lk-pane,.lk').length;
    Deck.jump(2); await wait(100); Deck.skip();
    const tl = Deck.build(2), P = tl._peak, box = () => { const q = P.el.getBoundingClientRect(); return [q.left, q.top, q.width]; };
    tl.pause(); const end = box(); tl.time(P.at[1] - .02); const up = box();
    R.big = up[2] / end[2]; R.mid = up[0] + up[2] / 2; R.dim = Math.max(...P.dim.map(e => +getComputedStyle(e).opacity));
    tl.progress(1); const back = box();
    R.home = Math.max(...back.map((v, i) => Math.abs(v - P.el.parentElement.children[1].getBoundingClientRect()[['left', 'top', 'width'][i]])), Math.abs(back[2] - P.items[0].getBoundingClientRect().width));
    R.lit = Math.min(...P.dim.map(e => +getComputedStyle(e).opacity)); return R;
  });
  console.log(JSON.stringify(r)); await b.close();
})();''', encoding='utf-8')
    r = subprocess.run(['node', str(js), str(out)], capture_output=True, text=True, timeout=90)
    if r.returncode and 'Cannot find module' in r.stderr:
        pytest.skip('playwright 없음')
    assert r.returncode == 0, r.stderr
    v = json.loads(r.stdout)
    assert v['pane'] > .85 and v['left'] == 0
    assert v['big'] > 1.1 and abs(v['mid'] - 960) < 3 and v['dim'] < .1
    assert v['home'] < 1 and v['lit'] == 1
