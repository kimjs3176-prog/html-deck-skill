"""눈금선·짚기(point)·문장 속 알약·글자 앞 사진(front)·계기판·minimal 테마."""
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402

STEPS = '  - {layout: steps, title: 단계, point: %s, items: [{title: 하나, text: 가}, {title: 둘, text: 나}, {title: 셋, text: 다}]}\n'


def make(tmp_path, slides, theme='classic', warn=None):
    y, out = tmp_path / 'd.yaml', tmp_path / 'd.html'
    y.write_text(f'title: 시험\ntheme: {theme}\nslides:\n{slides}', encoding='utf-8')
    build.build(str(y), str(out), warn=warn or (lambda m: None))
    return out.read_text(encoding='utf-8')


def test_pill():
    h = build.rt('하루 ((clock 3시간))을 줄이고 ((50%)) 아낍니다')
    assert h.count('class="tok"') == 2 and h.count('<svg') == 1 and '((' not in h
    assert build.unmark('하루 ((clock 3시간))을 ==더==\n씁니다', ' ') == '하루 3시간을 더 씁니다'
    assert build.unmark('((새 기술 하나))') == '새 기술 하나'


def test_pill_is_clean_in_slide_name(tmp_path):
    h = make(tmp_path, '  - {layout: ending, title: "((leaf 물 30%)) 아낍니다"}\n')
    assert 'data-title="물 30% 아낍니다"' in h


def test_point_auto(tmp_path):
    h = make(tmp_path, STEPS % 'true')
    assert h.count('data-a="lit"') == 4 and 'data-k="99"' in h and 'data-press="' not in h


def test_point_each_waits(tmp_path):
    h = make(tmp_path, STEPS % 'each')
    assert 'data-press="2"' in h and all(f'data-a="lit" data-step="{k}"' in h for k in (2, 3, 4, 5))


def test_point_one(tmp_path):
    h = make(tmp_path, STEPS % '2')
    assert 'data-lit="2"' in h and 'data-a="lit"' not in h
    with pytest.raises(build.DeckError, match='point'):
        make(tmp_path, STEPS % '9')


def test_point_elsewhere_warns(tmp_path):
    got = []
    make(tmp_path, '  - {layout: big, value: "3", title: 셋, point: true}\n', warn=got.append)
    assert any('point' in m for m in got)


def test_front_needs_cutout(tmp_path):
    image = pytest.importorskip('PIL.Image')
    image.new('RGB', (40, 60), 'red').save(tmp_path / 'a.jpg')
    cut = image.new('RGBA', (100, 100), (0, 0, 0, 0))
    cut.paste((255, 0, 0, 255), (40, 20, 60, 100))
    cut.save(tmp_path / 'b.png')
    got = []
    assert 'class="frontpic' not in make(tmp_path, '  - {layout: cover, title: 표지, front: a.jpg}\n', warn=got.append)
    assert any('PNG' in m for m in got)
    assert 'class="frontpic f-left"' in make(tmp_path, '  - {layout: cover, title: 표지, front: b.png, front_side: left}\n')
    import base64
    import io
    d = build.image_data('b.png', str(tmp_path), print, True)
    assert image.open(io.BytesIO(base64.b64decode(d.split(',')[1]))).size == (20, 80)


def test_minimal_theme(tmp_path):
    h = make(tmp_path, '  - {layout: cover, title: 표지}\n', 'minimal')
    assert 'data-theme="minimal"' in h and 'id="mn"' in h


@pytest.mark.skipif(not shutil.which('node'), reason='node 필요')
def test_pptx_output_from_build(tmp_path):
    pptx = pytest.importorskip('pptx')
    y = tmp_path / 'd.yaml'
    y.write_text('title: 시험\ntheme: minimal\nslides:\n  - {layout: cover, title: 첫 장}\n  - {layout: statement, text: "하루 ((clock 3시간)) 걸리던 일을 줄였습니다"}\n', encoding='utf-8')
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), str(y), '-o', str(tmp_path / 'd.pptx')], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    prs = pptx.Presentation(str(tmp_path / 'd.pptx'))
    words = ' '.join(s.text_frame.text for p in prs.slides for s in p.shapes if s.has_text_frame)
    assert len(prs.slides) == 2 and '첫 장' in words and '3시간' in words
    assert (tmp_path / 'd.html').read_text(encoding='utf-8').startswith('<!')
