"""빌드·초안 구조화 시험 (브라우저 없이).  python3 -m pytest tests"""
import os
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402
import draft  # noqa: E402

EX = os.path.join(ROOT, 'examples')


@pytest.mark.parametrize('theme', build.THEME_NAMES)
@pytest.mark.parametrize('name', ['sample', 'showcase'])
def test_every_theme_builds(tmp_path, theme, name):
    out, n, size, _ = build.build(os.path.join(EX, name + '.yaml'), str(tmp_path / 'd.html'), theme, warn=lambda m: None)
    html = open(out, encoding='utf-8').read()
    assert n >= 14 and f'data-theme="{theme}"' in html
    assert html.count('<section class="slide') == n


def test_theme_libraries_only_when_needed(tmp_path):
    lib = lambda t: open(build.build(os.path.join(EX, 'showcase.yaml'), str(tmp_path / f'{t}.html'), t, warn=lambda m: None)[0], encoding='utf-8').read()
    assert 'OGL 1.0.11' in lib('launch') and 'rough-notation 0.5.1' not in lib('launch')
    assert 'rough-notation 0.5.1' in lib('classic') and 'Motion 11' in lib('keynote')


def test_infographic_errors(tmp_path):
    p = tmp_path / 'bad.yaml'
    p.write_text('slides:\n  - layout: infographic\n    type: rings\n    items: []\n', encoding='utf-8')
    with pytest.raises(build.DeckError, match='rings'):
        build.build(str(p), str(tmp_path / 'x.html'), warn=lambda m: None)
    p.write_text('slides:\n  - layout: table\n    columns: [a, b]\n    rows: [[1, 2, 3]]\n', encoding='utf-8')
    with pytest.raises(build.DeckError, match='칸 수'):
        build.build(str(p), str(tmp_path / 'x.html'), warn=lambda m: None)


def test_draft_report_structure():
    deck, why = draft.make_deck(draft.read_any(os.path.join(EX, 'draft-sample.md')), 'classic')
    lays = [s['layout'] for s in deck['slides']]
    assert lays[0] == 'cover' and lays[1] == 'agenda' and lays[-1] == 'ending'
    for want in ('compare', 'steps', 'chart', 'table', 'plan'):
        assert want in lays, want
    types = [s.get('type') for s in deck['slides'] if s['layout'] == 'infographic']
    assert 'ratio' in types and 'rings' in types
    ratio = next(s for s in deck['slides'] if s.get('type') == 'ratio')
    assert (ratio['value'], ratio['total']) == (7, 10)
    # 숫자는 원문 그대로, 원문은 notes 에
    rings = next(s for s in deck['slides'] if s.get('type') == 'rings')
    assert [i['value'] for i in rings['items']] == ['38', '62', '15']
    assert '물 사용량 38% 절감' in rings['notes']
    assert len(why) == len(deck['slides'])


def test_draft_yaml_builds(tmp_path):
    y = tmp_path / 'd.yaml'
    subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'draft.py'), os.path.join(EX, 'draft-sample.md'), '-o', str(y)], check=True, capture_output=True)
    assert '# 4장 ·' in y.read_text(encoding='utf-8')
    build.build(str(y), str(tmp_path / 'd.html'), warn=lambda m: None)


def test_report_markers():
    c = draft.classify_line
    assert c('Ⅱ. 추진 경과') == ('h', 1, '추진 경과')
    assert c('□ 주요 성과') == ('li', 0, '주요 성과')
    assert c('○ 기술이전 51건') == ('li', 1, '기술이전 51건')
    assert c('- 설명회 연 4회', report=True) == ('li', 2, '설명회 연 4회')
    assert c('## Ⅲ. 성과') == ('h', 2, '성과')


# ---------------------------------------------------------------- 테마 공통 기준 (references/THEMES.md)
import json as _json
import re as _re

TOKENS = ['--body', '--bg', '--ink', '--ink2', '--mute', '--line', '--line2', '--card', '--card-line', '--card-shadow',
          '--chip', '--on-ac', '--dim-bg', '--dim-op', '--menu-bg', '--title-font', '--title-weight', '--radius',
          '--ac1', '--ac2', '--ac3', '--grad', '--glow', '--glow2']


@pytest.mark.parametrize('theme', build.THEME_NAMES)
def test_theme_meets_common_standard(theme):
    d = os.path.join(ROOT, 'themes', theme)
    meta = _json.load(open(os.path.join(d, 'theme.json'), encoding='utf-8'))
    for k in ('label', 'desc', 'dark', 'canvas', 'hover'):
        assert k in meta, f'{theme}: theme.json 에 {k} 없음'
    assert meta['hover'] in ('light', 'full')
    tokens = open(os.path.join(d, 'tokens.css'), encoding='utf-8').read()
    root = _re.search(r':root\{([^}]*)\}', tokens).group(1)
    missing = [t for t in TOKENS if t + ':' not in root]
    assert not missing, f'{theme}: 토큰 없음 {missing}'
    js = open(os.path.join(d, 'bg.js'), encoding='utf-8').read()
    assert 'window.DeckBG' in js and 'go(' in js and 'init' in js
    # 바깥 주소 금지
    assert not _re.search(r'https?://(?!www\.w3\.org)', tokens + js + meta['canvas'])


def test_signature_and_hover_in_every_deck(tmp_path):
    for t in build.THEME_NAMES:
        html = open(build.build(os.path.join(EX, 'sample.yaml'), str(tmp_path / f'{t}.html'), t, warn=lambda m: None)[0], encoding='utf-8').read()
        assert 'function sigGo' in html, t
        assert '"hover": "' in html and 'data-hover' in html, t


def test_hover_and_more(tmp_path):
    p = tmp_path / 'h.yaml'
    p.write_text('hover: off\nslides:\n  - layout: cards\n    title: t\n    cards:\n      - {title: a, more: 풀이 한 줄}\n      - {title: b}\n', encoding='utf-8')
    html = open(build.build(str(p), str(tmp_path / 'h.html'), 'glass', warn=lambda m: None)[0], encoding='utf-8').read()
    assert '"hover": "off"' in html and 'has-more' in html and '풀이 한 줄' in html
    assert 'pointerover' not in html  # off 이면 hover.js 빠짐
    p.write_text('hover: sometimes\nslides:\n  - layout: big\n    title: t\n', encoding='utf-8')
    with pytest.raises(build.DeckError, match='hover'):
        build.build(str(p), str(tmp_path / 'x.html'), warn=lambda m: None)


def test_removed_themes_stay_removed():
    for t in ('sky', 'space', 'flight'):
        assert t not in build.THEME_NAMES and not os.path.isdir(os.path.join(ROOT, 'themes', t))
