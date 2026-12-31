"""공통 연출 문법: 테마가 속도·곡선을 숫자로 박지 않고 MO 이름을 쓰는지.  python3 -m pytest tests"""
import json
import os
import re
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402

def sources(theme):
    d = os.path.join(ROOT, 'themes', theme)
    meta = json.load(open(os.path.join(d, 'theme.json'), encoding='utf-8'))
    if 'base' in meta:      # 움직임은 바탕 테마의 것을 쓴다
        return sources(meta['base'])
    fs = ['bg.js'] + [f for f in meta.get('js', []) if 'bundle' not in f]
    return '\n'.join(open(os.path.join(d, f), encoding='utf-8').read() for f in fs)


@pytest.mark.parametrize('theme', build.THEME_NAMES)
def test_theme_uses_motion_names(theme):
    js = sources(theme)
    # 0.25~2.1초는 이름으로. 더 짧은 깜빡임이나 더 긴 배경 움직임만 숫자를 쓴다
    raw = [v for v in re.findall(r'duration: (\d*\.?\d+)(?=[ ,}])', js) if .25 <= float(v) <= 2.1]
    assert not raw, f'{theme}: MO.quick~MO.cam 으로 바꿀 숫자 {raw}'
    eases = [e for e in re.findall(r"'((?:power\d|expo|circ|cubic|quart)\.\w+)'", js)]
    assert not eases, f'{theme}: MO.enter 등으로 바꿀 곡선 {eases}'


@pytest.mark.parametrize('theme', build.THEME_NAMES)
def test_theme_motion_stages(theme):
    js = sources(theme)
    missing = {h for h in ('intro', 'swap', 'anims') if not re.search(rf'^\s+{h}\(', js, re.M)}
    assert not missing, f'{theme}: 빠진 연출 단계 {missing}'


@pytest.mark.parametrize('theme', build.THEME_NAMES)
def test_intro_can_be_turned_off(theme):
    """원고의 intro: false 를 테마마다 지키는지"""
    assert re.search(r'DECK\)?\.intro === false|DECK\.intro === false', sources(theme))


def test_meaningful_motion_names_exist(tmp_path):
    """build.py 가 붙이는 data-fx 는 모두 엔진에 있고, 등장 효과(data-a)도 함께 있어야 한다"""
    engine = open(os.path.join(ROOT, 'engine', 'deck.js'), encoding='utf-8').read()
    html = open(build.build(os.path.join(ROOT, 'examples', 'showcase.yaml'), str(tmp_path / 'd.html'), 'classic', warn=lambda m: None)[0], encoding='utf-8').read()
    used = set(re.findall(r' data-fx="(\w+)"', html))
    assert used == {'flow', 'stair', 'drop'}
    for name in used:
        assert f'A.{name} = ' in engine
    assert all('data-a=' in t for t in re.findall(r'<[^>]* data-fx="[^>]*>', html))


def test_motion_config_is_checked(tmp_path):
    assert build.check_motion({'tempo': 1.1, 'enter': 'expo.out'}, 'x')
    for bad in ({'speed': 2}, {'tempo': 3}):
        with pytest.raises(build.DeckError, match='motion'):
            build.check_motion(bad, 'x')
    p = tmp_path / 'd.yaml'
    p.write_text('slides:\n  - {layout: big, title: t}\n', encoding='utf-8')
    h = open(build.build(str(p), str(tmp_path / 'g.html'), 'grid', warn=lambda m: None)[0], encoding='utf-8').read()
    assert '"motion": {"tempo": 0.9' in h and h.index('window.MO =') < h.index('window.DeckBG = {')


def test_link_option(tmp_path):
    """앞 장과 이어지는 글: 기본 켬, link: false 로 끔"""
    for line, want in (('', '"link": true'), ('link: false\n', '"link": false')):
        p = tmp_path / 'd.yaml'
        p.write_text(line + 'slides:\n  - {layout: big, title: t}\n', encoding='utf-8')
        assert want in open(build.build(str(p), str(tmp_path / 'g.html'), 'classic', warn=lambda m: None)[0], encoding='utf-8').read()
