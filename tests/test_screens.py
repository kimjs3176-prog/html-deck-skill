"""HTML 화면을 넣은 파워포인트 (scripts/screens.py)"""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parent.parent / 'plugin' / 'skills' / 'html-deck'
sys.path.insert(0, str(ROOT / 'scripts'))
pptx = pytest.importorskip('pptx')
import deckyaml  # noqa: E402
import screens  # noqa: E402

PAGE = '<!DOCTYPE html><meta charset="utf-8"><title>화면</title><style>body{margin:0;font:20px sans-serif}#b{width:200px;height:100px;background:#c00}</style><p id="t">처음</p><div id="b"></div>'


@pytest.fixture
def browser():
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')


def make(tmp_path, text, name='d.pptx', base=None):
    n, k, folder, warns = screens.make(deckyaml.load(text), tmp_path, tmp_path / name, base)
    return pptx.Presentation(str(tmp_path / name)), folder, warns


def pics(slide):
    return [s for s in slide.shapes if s.shape_type == 13]


@pytest.mark.parametrize('slide,why', [
    ('{title: 가, htm: a.html}', '"html"'),
    ('{title: 가, html: 없음.html}', '없습니다'),
    ('{title: 가, html: a.html, frame: tv}', 'frame'),
    ('{title: 가, html: a.html, view: [10, 10]}', 'view'),
    ('{title: 가, html: a.html, do: [{tap: b}]}', 'do'),
    ('{title: 가, html: a.html, slide: 2}', '2장이 없습니다'),
    ('{title: 가, html: a.html, place: full, points: [나]}', 'full'),
    ('{lead: 나}', '제목이나 화면'),
])
def test_wrong_script_says_what_to_fix(tmp_path, slide, why):
    (tmp_path / 'a.html').write_text(PAGE, encoding='utf-8')
    with pytest.raises(screens.ScreenError, match='1장.*' + why):
        make(tmp_path, f'slides:\n  - {slide}\n')
    assert not (tmp_path / 'd.pptx').exists()


def test_example(tmp_path, browser):
    D = deckyaml.load((ROOT / 'examples' / 'screens.yaml').read_text(encoding='utf-8'))
    n, k, folder, warns = screens.make(D, ROOT / 'examples', tmp_path / 'ex.pptx')
    prs = pptx.Presentation(str(tmp_path / 'ex.pptx'))
    assert (n, k, warns, folder) == (4, 4, [], 'ex-screens')
    assert [s.shapes.title.text for s in prs.slides][1] == '밭의 물 사정이 한 화면에 모입니다'
    assert [len(pics(s)) for s in prs.slides] == [0, 1, 2, 1]
    a, b = pics(prs.slides[2])
    assert a.image.sha1 != b.image.sha1                        # do: 누른 뒤의 모습
    for s in prs.slides:
        ids = [x.shape_id for x in s.shapes]
        assert len(ids) == len(set(ids))
        for x in s.shapes:
            assert x.left >= 0 and x.top >= 0 and x.left + x.width <= prs.slide_width and x.top + x.height <= prs.slide_height
        for p in pics(s):
            assert (tmp_path / p.click_action.hyperlink.address).is_file()
            assert abs(p.width / p.height - p.image.size[0] / p.image.size[1]) < .01


def test_template_slides_stay_and_new_ones_go_after(tmp_path, browser):
    b = pptx.Presentation()
    for t in ('앞', '뒤'):
        b.slides.add_slide(b.slide_layouts[5]).shapes.title.text = t
    b.save(str(tmp_path / 'b.pptx'))
    old = (tmp_path / 'b.pptx').read_bytes()
    (tmp_path / 'a.html').write_text(PAGE, encoding='utf-8')
    text = 'after: 1\nslides:\n  - {title: 새 장, html: a.html, link: false}\n'
    prs, folder, _ = make(tmp_path, text, base=tmp_path / 'b.pptx')
    assert [s.shapes.title.text for s in prs.slides] == ['앞', '새 장', '뒤'] and folder is None
    assert prs.slide_width == b.slide_width and (tmp_path / 'b.pptx').read_bytes() == old
    prs, _, _ = make(tmp_path, 'keep: false\nslides:\n  - {title: 새 장, html: a.html}\n', 'k.pptx', tmp_path / 'b.pptx')
    assert [s.shapes.title.text for s in prs.slides] == ['새 장']
    with pytest.raises(screens.ScreenError, match='덮어쓰지'):
        make(tmp_path, text, 'b.pptx', tmp_path / 'b.pptx')


def test_live_files_travel_with_the_deck_but_not_outsiders(tmp_path, browser):
    web = tmp_path / 'web'
    (web / 'img').mkdir(parents=True)
    (web / 'img' / 'a.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"/>')
    (web / 'next.html').write_text(PAGE, encoding='utf-8')
    (tmp_path / 'secret.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    (web / '첫 화면.html').write_text(PAGE + '<img src="img/a.svg"><img src="../secret.svg"><a href="next.html">다음</a>', encoding='utf-8')
    prs, folder, warns = make(tmp_path, 'slides:\n  - {html: "web/첫 화면.html#b", pick: "#b"}\n', '보고.pptx')
    got = {p.relative_to(tmp_path / folder / '01').as_posix() for p in (tmp_path / folder).rglob('*') if p.is_file()}
    assert {'첫 화면.html', 'index.html', 'next.html', 'img/a.svg'} < got and not any('secret' in g for g in got)
    assert any('secret.svg' in w for w in warns)
    p = pics(prs.slides[0])[0]
    assert p.click_action.hyperlink.address.isascii() and not set('?#') & set(p.click_action.hyperlink.address)
    assert 'index.html#b' in (tmp_path / p.click_action.hyperlink.address).read_text(encoding='utf-8')
    assert abs(p.width / p.height - 2) < .02                    # pick: 200×100 요소만


def test_warnings_and_failure_keep_the_old_file(tmp_path, browser):
    (tmp_path / 'a.html').write_text(PAGE + '<p style="font-size:8px">깨알</p><div style="height:3000px"></div><img src="no.png"><script>nope()</script>', encoding='utf-8')
    _, _, warns = make(tmp_path, 'slides:\n  - {title: 가, html: a.html}\n')
    for w in ('스크립트 오류', '못 읽은 파일', '아래쪽', '작은 글자'):
        assert any(w in x for x in warns), (w, warns)
    old = (tmp_path / 'd.pptx').read_bytes()
    with pytest.raises(RuntimeError):
        make(tmp_path, 'slides:\n  - {title: 가, html: a.html, do: [{click: "#none"}]}\n')
    assert (tmp_path / 'd.pptx').read_bytes() == old and not [p for p in os.listdir(tmp_path) if p.startswith('.screens-')]


def test_slide_of_an_html_deck(tmp_path, browser):
    import build
    (tmp_path / 'd.yaml').write_text('title: 시험\nslides:\n  - {layout: cover, title: 표지}\n  - {layout: big, value: 38, unit: "%", title: 줄어든 물}\n', encoding='utf-8')
    build.build(str(tmp_path / 'd.yaml'), str(tmp_path / 'deck.html'), 'classic', warn=lambda m: None)
    prs, _, warns = make(tmp_path, 'slides:\n  - {title: 한 장, html: deck.html, slide: 2}\n')
    p = pics(prs.slides[0])[0]
    assert not warns and abs(p.width / p.height - 16 / 9) < .01
    assert 'deck.html?s=2' in (tmp_path / p.click_action.hyperlink.address).read_text(encoding='utf-8')
