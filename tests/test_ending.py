"""표지와 짝을 이루는 마무리 장(ending) · 제품 사진 짚어 보기(callouts)"""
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
COVER = '{layout: cover, title: "첫 줄 제목\\n==둘째 줄=="%s}'
END = '{layout: ending, title: "고맙습니다\\n==함께해요=="%s}'
ITEMS = 'items: [{title: 손잡이, text: 잡는 곳, x: 20, y: 30}, {title: 단추, x: 60, y: 50, hot: true}%s]'


def make(tmp_path, *slides, theme='keynote', said=None):
    y = tmp_path / 'd.yaml'
    y.write_text(f'title: 시험\ntheme: {theme}\nslides:\n' + ''.join(f'  - {s}\n' for s in slides), encoding='utf-8')
    out = tmp_path / 'd.html'
    build.build(str(y), str(out), warn=(said if said is not None else []).append)
    return re.findall(r'<section class="slide.*?</section>', out.read_text(encoding='utf-8'), re.S), out


def picture(tmp_path, w, h, name='p.png', mode='RGB'):
    Image = pytest.importorskip('PIL.Image')
    Image.new(mode, (w, h), (200, 210, 205) if mode == 'RGB' else (0, 0, 0, 0)).save(tmp_path / name)
    return name


@pytest.mark.parametrize('theme', THEMES)
def test_ending_takes_the_layout_of_the_cover(tmp_path, theme):
    s, _ = make(tmp_path, COVER % '', END % '', theme=theme)
    spec = json.load(open(os.path.join(ROOT, 'themes', theme, 'theme.json'), encoding='utf-8'))['cover']
    want = spec.get('ending') or re.search(r'data-cover="(\w+)"', s[0]).group(1)
    assert want in build.COVERS and f'data-end="{want}"' in s[1]
    assert re.search(r'class="echo"[^>]*>첫 줄 제목<br>둘째 줄</p>', s[1])


def test_ending_ring_comes_back_filled(tmp_path):
    s, _ = make(tmp_path, COVER % ', ring: AX', END % '')
    assert 'class="orb"' in s[0] and 'class="orb full"' in s[1] and '<b>AX</b>' in s[1]
    s, _ = make(tmp_path, COVER % '', END % '')
    assert 'class="orb' not in s[1]


@pytest.mark.parametrize('slides', [
    (COVER % '', END % ', echo: false'),
    (END % '',),
    (COVER % '', END % '', '{layout: question, title: 질문}'),
])
def test_ending_stands_alone(tmp_path, slides):
    said = []
    s, _ = make(tmp_path, *slides, said=said)
    assert not any('data-end' in x or 'class="echo"' in x for x in s)
    assert not [m for m in said if 'echo' in m]


def test_same_title_is_not_said_twice(tmp_path):
    s, _ = make(tmp_path, COVER % '', '{layout: ending, title: "첫 줄 제목 둘째 줄"}')
    assert 'data-end' in s[1] and 'class="echo"' not in s[1]


def test_callouts_shape_follows_the_picture(tmp_path):
    for w, h, want in ((1600, 700, 'row'), (900, 900, 'col')):
        p = picture(tmp_path, w, h)
        s, _ = make(tmp_path, '{layout: callouts, title: 구성, image: %s, %s}' % (p, ITEMS % ''))
        assert f'class="co {want}"' in s[0] and s[0].count('class="pin') == 2 and s[0].count('<li data-p') == 2
    p = picture(tmp_path, 900, 700, mode='RGBA')
    s, _ = make(tmp_path, '{layout: callouts, title: 구성, image: %s, %s}' % (p, ITEMS % ''))
    assert 'class="co col cut"' in s[0]


def test_callouts_without_picture_keeps_a_place(tmp_path):
    said = []
    s, _ = make(tmp_path, '{layout: callouts, title: 구성, image: none.png, %s}' % (ITEMS % ''), said=said)
    assert 'class="ph"' in s[0] and any('none.png' in m for m in said)


@pytest.mark.parametrize('items', ['items: [{title: 하나, x: 1, y: 1}]', ITEMS % ', {title: 자리 없음}', ITEMS % ', {title: 밖, x: 120, y: 3}', ITEMS % ', {x: 3, y: 3}'])
def test_callouts_says_what_is_wrong(tmp_path, items):
    with pytest.raises(build.DeckError, match='callouts'):
        make(tmp_path, '{layout: callouts, title: 구성, image: a.png, %s}' % items)


def test_callouts_other_names_and_point(tmp_path):
    p = picture(tmp_path, 900, 900)
    s, _ = make(tmp_path, '{layout: hotspots, title: 구성, src: %s, point: 2, parts: [{name: 가, x: 1, y: 2}, {name: 나, x: 30, y: 40}]}' % p)
    assert 'L-callouts' in s[0] and 'data-lit="2"' in s[0] and '<h3>나</h3>' in s[0]


def test_both_pass_the_check_in_a_browser(tmp_path):
    p = picture(tmp_path, 1600, 700)
    _, out = make(tmp_path, COVER % ', ring: AX', '{layout: callouts, title: 구성, image: %s, point: true, %s}' % (p, ITEMS % ''),
                  END % ', kicker: 문의, lead: 담당 부서로 연락해 주세요, thanks: 감사합니다, fine: 예시 자료입니다', theme='route')
    r = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'check.js'), str(out)], capture_output=True, text=True, timeout=180)
    assert '오류 0개 · 문제 0개' in r.stdout, r.stdout + r.stderr
