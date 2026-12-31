"""빌드·초안 구조화 시험 (브라우저 없이).  python3 -m pytest tests"""
import os
import re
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


@pytest.mark.parametrize('theme,count,texts', [
    ('motion', 12, ('발표 제목 첫 줄', '설명 한 줄', '마무리 전에 남길 말', '감사합니다')),
    ('route', 13, ('업무 이름', '신청서 작성', '붙임 서류', '검토가 필요한가?', '함께 확인', '감사합니다')),
    ('portfolio', 16, ('쉽게 읽히는', '도서관 예약 화면', '다시 맡긴 비율', '감사합니다')),
    ('maker', 11, ('발표 제목 첫 줄', '둘째 단계', '설명 한 줄', '근거 한 줄', '감사합니다')),
])
def test_starter_templates_show_every_filled_field(tmp_path, theme, count, texts):
    out, n, _, _ = build.build(os.path.join(EX, theme + '.yaml'), str(tmp_path / 'm.html'), warn=lambda m: None)
    html = open(out, encoding='utf-8').read()
    assert n == count and f'data-theme="{"poster" if theme == "portfolio" else theme}"' in html
    html = re.sub(r'</?(?:span|em|b)\b[^>]*>', '', html).replace('\xa0', ' ').replace('&nbsp;', ' ')   # 줄바꿈용 묶음·붙임 칸은 빼고 글만
    for t in texts:
        assert t in html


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


def test_new_guide_figures(tmp_path):
    p, o = tmp_path / 'g.yaml', str(tmp_path / 'g.html')
    def make(body):
        p.write_text('slides:\n  - ' + body.strip().replace('\n', '\n    '), encoding='utf-8')
        return open(build.build(str(p), o, 'classic', warn=lambda m: None)[0], encoding='utf-8').read()
    # 칸 번호로 쓰든 목록으로 쓰든 같은 자리에 놓인다
    a = make('layout: infographic\ntype: lanes\ncols: [가, 나, 다]\nrows: [{name: 갑, cells: {3: 일}}, {name: 을, cells: {1: 일}}]')
    b = make('layout: infographic\ntype: lanes\ncols: [가, 나, 다]\nrows: [{name: 갑, cells: [null, null, 일]}, {name: 을, cells: [일]}]')
    cut = lambda h: h[h.index('<div class="ig-lanes"'):h.index('</section>', h.index('<div class="ig-lanes"'))]
    assert cut(a) == cut(b)
    s = make('layout: screen\ntitle: 화면\nsteps: [{text: 하나, x: 10, y: 20}, 둘]')
    assert s.count('class="pin') == 1 and 'class="wf"' in s
    for bad, msg in (('layout: screen\nsteps: [{text: 하나, x: 130, y: 20}]', '0~100'), ('layout: screen\ntitle: 빈', '1~6개'),
                     ('layout: infographic\ntype: lanes\ncols: [가, 나]\nrows: [{name: 갑, cells: {3: 일}}, {name: 을, cells: []}]', '칸 번호'),
                     ('layout: infographic\ntype: branch\nask: 물음\npaths: [{label: A}, {label: B}]', 'steps'),
                     ('layout: infographic\ntype: stairs\nitems: [하나, 둘]', 'stairs'), ('layout: infographic\ntype: parts\nitems: [하나]', 'parts')):
        with pytest.raises(build.DeckError, match=msg):
            make(bad)


def test_unused_fields_are_reported(tmp_path):
    p, got = tmp_path / 'u.yaml', []
    p.write_text('titel: 오타\nslides:\n  - layout: cards\n    title: 카드\n    leed: 설명\n    cards: [{title: 가, txt: 사라질 글}, {title: 나, more: 풀이}]\n'
                 '  - layout: infographic\n    type: versus\n    left: {name: 가}\n    right: {name: 나}\n    rows: [{label: 값, left: 1, right: 2}]\n    points: [옆 설명]\n'
                 '  - layout: chart\n    chart: {labels: [가], series: [{name: 나, data: [1]}], units: 건}\n', encoding='utf-8')
    build.build(str(p), str(tmp_path / 'u.html'), 'classic', warn=got.append)
    for want in ('"titel"', '"title" 를', '1장(cards) "leed"', '"lead" 를', 'cards 1번째 — "txt"', '2장(infographic) "points"', '"units"'):
        assert sum(want in w for w in got) == 1, want
    assert len(got) == 5
    # 예시 원고에는 버려지는 칸이 없다
    for f in ('sample', 'showcase', 'motion', 'maker', 'route'):
        got.clear()
        build.build(os.path.join(EX, f + '.yaml'), str(tmp_path / 'e.html'), warn=got.append)
        assert not [w for w in got if '칸은' in w], f


def test_draft_report_structure():
    deck, why = draft.make_deck(draft.read_any(os.path.join(EX, 'draft-sample.md')), 'classic')
    lays = [s['layout'] for s in deck['slides']]
    assert lays[0] == 'cover' and lays[1] == 'agenda' and lays[-1] == 'ending'
    for want in ('compare', 'steps', 'chart', 'table', 'plan'):
        assert want in lays, want
    types = [s.get('type') for s in deck['slides'] if s['layout'] == 'infographic']
    assert 'ratio' in types and 'rings' not in types          # 절감·증가율은 전체의 몫이 아니라 고리로 그리지 않는다
    ratio = next(s for s in deck['slides'] if s.get('type') == 'ratio')
    assert (ratio['value'], ratio['total']) == (7, 10)
    # 숫자는 원문 그대로, 원문은 notes 에
    nums = next(s for s in deck['slides'] if s['layout'] == 'stats' and '물 사용량 38% 절감' in s['notes'])
    assert [i['value'] for i in nums['items']] == ['38', '62', '15']
    share, _ = draft.make_deck([('h', 0, '조사'), ('h', 2, '이용 비율'), ('li', 1, '버스 이용 45%'), ('li', 1, '도보 30%'), ('li', 1, '자전거 25%')])
    assert share['slides'][1].get('type') == 'rings'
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
    js = open(os.path.join(ROOT, 'themes', meta.get('base', theme), 'bg.js'), encoding='utf-8').read()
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


# ---------------------------------------------------------------- 맞춤 템플릿 (scripts/tailor.py)
import tailor  # noqa: E402


def _blocks(md, tmp_path):
    p = tmp_path / 'd.md'
    p.write_text(md, encoding='utf-8')
    return draft.read_any(str(p))


def test_tailor_reads_genre_and_volume(tmp_path):
    edu = tailor.profile(_blocks('# 신청 안내 교육\n## 신청 방법\n- 절차를 단계별로 안내\n- 준비물 안내\n## 유의 사항\n- 기한\n', tmp_path))
    assert edu['genre'] == 'teach' and edu['density'] == 'airy'
    t = tailor.make_template(edu)
    assert t['base'] == 'route' and t['hover'] == 'light' and 'tokens' not in t   # 초록·라임 한 벌이라 강조색을 따로 얹지 않는다
    big = '# 추진 현황 보고\n' + ''.join(f'## {i}. 분야\n' + '□ 과제 현황\n○ 점검 결과 12건, 전년 대비 5% 증가, 상반기 실적 보고\n' * 8 for i in range(1, 5))
    p = tailor.profile(_blocks(big, tmp_path))
    assert p['genre'] == 'report' and p['density'] == 'dense' and p['slides'] >= 30
    t = tailor.make_template(p)
    assert t['base'] == 'classic' and t['speed'] > 1.1 and t['hold'] < .7


@pytest.mark.parametrize('theme', build.THEME_NAMES)
def test_tailor_palette_is_readable(theme):
    for ac in ('#203040', '#FFE066', '#12B886'):
        t = tailor.palette(ac, theme)
        assert set(t) <= set(tailor.TOKENS)
        assert tailor.contrast(t['--ac1'], tailor.BG[theme]) >= 3.0


def test_template_builds_and_deck_wins(tmp_path):
    (tmp_path / 'm.template.yaml').write_text('name: 맞춤\nbase: editorial\nhover: off\nspeed: 1.3\ndensity: dense\naccent: "#2F9E44"\n'
                                             'tokens: {"--ac1": "#2F9E44", "--radius": "8px"}\n', encoding='utf-8')
    deck = tmp_path / 'd.yaml'
    deck.write_text('template: m.template.yaml\nspeed: 1.0\nslides:\n  - layout: cover\n    title: 시험\n', encoding='utf-8')
    html = open(build.build(str(deck), str(tmp_path / 'd.html'), warn=lambda m: None)[0], encoding='utf-8').read()
    assert 'data-theme="editorial"' in html and 'data-density="dense"' in html and '--radius:8px' in html
    assert '"speed": 1.0' in html and '"hover": "off"' in html
    (tmp_path / 'm.template.yaml').write_text('base: editorial\ntokens: {"--pad": "0"}\n', encoding='utf-8')
    with pytest.raises(build.DeckError, match='--pad'):
        build.build(str(deck), str(tmp_path / 'd.html'), warn=lambda m: None)
    (tmp_path / 'm.template.yaml').write_text('base: editorial\ntokens: {"--ac1": "url(http://x)"}\n', encoding='utf-8')
    with pytest.raises(build.DeckError):
        build.build(str(deck), str(tmp_path / 'd.html'), warn=lambda m: None)


def test_draft_tailor_writes_template(tmp_path):
    out = tmp_path / 'deck.yaml'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'draft.py'), os.path.join(EX, 'draft-sample.md'), '-o', str(out), '--tailor'],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / 'deck.template.yaml').exists() and 'template: deck.template.yaml' in out.read_text(encoding='utf-8')
    assert build.build(str(out), str(tmp_path / 'deck.html'), warn=lambda m: None)[1] >= 10


def test_org_layout(tmp_path):
    p = tmp_path / 'org.yaml'
    p.write_text('slides:\n  - layout: org\n    title: 기관\n    facts: [[설립, 2000]]\n'
                 '    building: {floors: 4, width: 80, wing: {floors: 2}}\n', encoding='utf-8')
    html = open(build.build(str(p), str(tmp_path / 'o.html'), 'field', warn=lambda m: None)[0], encoding='utf-8').read()
    assert 'class="bld is3d"' in html and 'data-building=' in html and 'window.ORG3D={' in html
    p.write_text('slides:\n  - layout: org\n    title: 기관\n', encoding='utf-8')
    with pytest.raises(build.DeckError, match='building'):
        build.build(str(p), str(tmp_path / 'x.html'), warn=lambda m: None)
    # 3D 를 안 쓰는 원고에는 three.js 번들이 들어가지 않음
    plain = open(build.build(os.path.join(EX, 'sample.yaml'), str(tmp_path / 's.html'), 'classic', warn=lambda m: None)[0], encoding='utf-8').read()
    assert 'window.ORG3D={' not in plain


def test_pptx_export(tmp_path):
    pptx = pytest.importorskip('pptx')
    from PIL import Image
    import export
    pngs = []
    for k in range(2):
        f = tmp_path / f'{k}.png'
        Image.new('RGB', (192, 108), (k * 90, 40, 80)).save(f)
        pngs.append(str(f))
    h = tmp_path / 'd.html'
    h.write_text('<section class="slide L-cover" data-layout="cover" data-title="표지" data-notes="첫 &amp; 메모"></section>'
                 '<section class="slide L-cards" data-layout="cards" data-title="둘째" data-notes=""></section>', encoding='utf-8')
    out = tmp_path / 'd.pptx'
    export.to_pptx(str(h), pngs, str(out))
    prs = pptx.Presentation(str(out))
    assert len(prs.slides) == 2 and prs.slide_width * 9 == prs.slide_height * 16
    assert prs.slides[0].notes_slide.notes_text_frame.text == '첫 & 메모'


@pytest.fixture
def export_args(tmp_path):
    from argparse import Namespace

    src = tmp_path / 'source.html'
    src.write_text('<section class="slide" data-title="표지" data-notes="메모"></section>'
                   '<section class="slide" data-title="마지막" data-notes=""></section>', encoding='utf-8')
    png = tmp_path / 'png'
    png.mkdir()
    (png / '03.png').write_bytes(b'previous deck screenshot')
    (png / 'photo.png').write_bytes(b'unrelated')
    return Namespace(html=str(src), png=str(png), pdf=str(tmp_path / 'deck.pdf'),
                     pptx=str(tmp_path / 'deck.pptx'), sheet=None)


def fake_capture(monkeypatch, *, report=True, n=2, files=(1, 2), errors=(), warnings=(), rc=0,
                 image_size=(1920, 1080)):
    import json
    from PIL import Image
    import export

    def runner(args, **kwargs):
        from pathlib import Path
        shots = Path(args[args.index('--shots') + 1])
        shots.mkdir()
        for i in files:
            Image.new('RGB', image_size, (10 * i, 20, 30)).save(shots / f'{i:02d}.png')
        if report:
            Path(args[args.index('--capture-report') + 1]).write_text(
                json.dumps({'slides': n, 'errors': list(errors), 'warnings': list(warnings)}), encoding='utf-8',
            )
        return subprocess.CompletedProcess(args, rc, '', 'renderer failed' if not report and rc else '')

    monkeypatch.setattr(export.subprocess, 'run', runner)


def test_export_reuses_png_folder_without_stale_slides(monkeypatch, export_args):
    from pathlib import Path
    from PIL import Image
    import export

    pptx = pytest.importorskip('pptx')
    fake_capture(monkeypatch, warnings=['layout warning'], rc=1)
    export.run_export(export_args)
    prs = pptx.Presentation(export_args.pptx)
    assert len(prs.slides) == 2
    assert prs.slides[0].notes_slide.notes_text_frame.text == '메모'
    assert prs.slides[1].shapes[0].image.blob == (Path(export_args.png) / '02.png').read_bytes()
    pdf = Path(export_args.pdf).read_bytes()
    assert _re.search(rb'/Type\s*/Pages\b.*?/Count\s+2\b', pdf, _re.S)
    assert (Path(export_args.png) / '03.png').read_bytes() == b'previous deck screenshot'
    assert (Path(export_args.png) / 'photo.png').read_bytes() == b'unrelated'
    with Image.open(Path(export_args.png) / '01.png') as im:
        assert im.size == (1920, 1080)


@pytest.mark.parametrize('opts,message', [
    ({'report': False, 'rc': 1}, 'renderer failed'),
    ({'report': False, 'rc': 0}, '캡처를 마치지 못했습니다'),
    ({'rc': 2}, '캡처를 마치지 못했습니다'),
    ({'files': (1,)}, '캡처가 불완전합니다'),
    ({'files': (1, 2, 3)}, '캡처가 불완전합니다'),
    ({'errors': ('page error',), 'rc': 1}, 'page error'),
    ({'rc': 1}, '보고서가 올바르지 않습니다'),
    ({'image_size': (120, 80)}, '형식 또는 크기 오류'),
])
def test_bad_capture_preserves_existing_outputs(monkeypatch, export_args, opts, message):
    from pathlib import Path
    import export

    fake_capture(monkeypatch, **opts)
    pdf = Path(export_args.pdf)
    pdf.write_bytes(b'previous output')
    with pytest.raises(RuntimeError, match=message):
        export.run_export(export_args)
    assert pdf.read_bytes() == b'previous output'
    assert not Path(export_args.pptx).exists()
    assert sorted(p.name for p in Path(export_args.png).iterdir()) == ['03.png', 'photo.png']


def test_export_writes_no_new_files_when_pptx_generation_fails(monkeypatch, export_args):
    from pathlib import Path
    import export

    fake_capture(monkeypatch)
    pdf = Path(export_args.pdf)
    pdf.write_bytes(b'previous output')
    def fail(*args):
        raise RuntimeError('PPTX writer failure')

    monkeypatch.setattr(export, 'to_pptx', fail)
    with pytest.raises(RuntimeError, match='PPTX writer failure'):
        export.run_export(export_args)
    assert pdf.read_bytes() == b'previous output'
    assert not Path(export_args.pptx).exists()
    assert sorted(p.name for p in Path(export_args.png).iterdir()) == ['03.png', 'photo.png']


def test_comparison_visual_profiles_cover_all_themes():
    from pathlib import Path

    css = Path(ROOT, 'engine', 'comparison.css').read_text(encoding='utf-8')
    found = set(_re.findall(r'^html\[data-theme=([a-z]+)\] \{\s*--cmp-panel:', css, _re.M))
    assert found == set(build.THEME_NAMES)


def test_versus_keeps_values_and_only_scales_comparable_rows():
    s = {'left': {'name': '기존'}, 'right': {'name': '신규'}, 'rows': [
        {'label': '시간', 'left': 48, 'right': 15, 'unit': '분'},
        {'label': '정확도', 'left': '71%', 'right': '92%', 'unit': '%'},
        {'label': '수수료', 'left': 0, 'right': 0},
        {'label': '증감', 'left': -3, 'right': 9},
        {'label': '범위', 'left': '4~6', 'right': 6},
        {'label': '확인', 'left': None, 'right': '확인 중'},
    ]}
    markup = build.ig_versus(s, None)
    assert markup.count('role="row"') == 7
    assert markup.count('role="rowheader"') == 6
    assert markup.count('class="vr vb"') == 3
    assert markup.count('class="vf"') == 6
    assert '--w:31.250%' in markup and markup.count('--w:0.000%') == 2
    assert markup.count('data-a="versus" data-step="2"') == 6
    assert '71%</span>' in markup and '%%' not in markup
    assert '-3</span>' in markup and '4~6</span>' in markup and '확인 중</span>' in markup


def test_font_cache_gives_the_same_font(tmp_path, monkeypatch):
    TTFont = pytest.importorskip('fontTools.ttLib').TTFont
    src = os.path.join(build.THEMES, 'field', 'fonts', 'JetBrainsMono.woff2')
    monkeypatch.setenv('HTML_DECK_CACHE', str(tmp_path / 'c'))
    a = build.plain_font(src)
    assert a.startswith(str(tmp_path)) and build.plain_font(src) == a and len(os.listdir(tmp_path / 'c')) == 1
    f, g = TTFont(src), TTFont(a)
    assert f.getBestCmap() == g.getBestCmap() and f.getGlyphOrder() == g.getGlyphOrder()
    monkeypatch.setenv('HTML_DECK_CACHE', 'off')
    assert build.plain_font(src) == src
    (tmp_path / 'file').write_text('')
    monkeypatch.setenv('HTML_DECK_CACHE', str(tmp_path / 'file' / 'x'))      # 폴더를 만들 수 없을 때
    assert build.plain_font(src) == src


def test_print_check_finds_text_lost_on_paper(tmp_path):
    """브라우저가 있는 곳에서만: 인쇄 바탕이 빠지면 --print-only 가 잡아낸다."""
    import shutil
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    src = tmp_path / 'a.yaml'
    src.write_text('slides:\n  - {layout: section, title: 첫째 장, no: 1}\n', encoding='utf-8')
    out, *_ = build.build(str(src), str(tmp_path / 'd.html'), 'classic', warn=lambda m: None)
    check = lambda f: subprocess.run(['node', os.path.join(ROOT, 'scripts', 'check.js'), str(f), '--print-only'], capture_output=True, text=True, timeout=90)
    good = check(out)
    assert good.returncode == 0, good.stdout + good.stderr
    html = open(out, encoding='utf-8').read()
    assert '[data-mode=print] #flow' in html
    bad = tmp_path / 'bad.html'
    bad.write_text(html.replace('[data-mode=print] #flow', '[data-mode=none] #flow'), encoding='utf-8')
    r = check(bad)
    assert r.returncode == 1 and '인쇄하면 안 보임' in r.stdout and '첫째' in r.stdout


def test_tree_still_pictures_have_a_place():
    """느린 PC·?flat 에서 쓰는 장면 그림 칸은 크기가 있어야 보인다 (빈 <i> 는 0×0)"""
    css = open(os.path.join(build.THEMES, 'tree', 'tokens.css'), encoding='utf-8').read()
    assert re.search(r'#bgstill i\{[^}]*position:absolute;inset:0', css)


def test_table_aligns_numbers_and_long_text():
    h = build.L_table({'title': 't', 'columns': ['항목', '금액', '하는 일', '여부'], 'rows': [['가', '18,000', '신청 서식을 만들고 창구를 엽니다', '예'], ['나', '-', '여건을 살핍니다', '아니오']]}, None)
    assert h.count('class="td n"') == 3 and h.count('class="td l"') == 3 and h.count('class="td"') == 6
    same = build.L_table({'columns': ['구분', '통상실시', '전용실시'], 'rows': [['기술료', '정액 + 경상', '협의']]}, None)
    tc = re.search(r'--tc:([^"]+)', same).group(1).split()
    assert tc[1] == tc[2]


def test_chart_reads_aloud_and_warns_on_too_many(tmp_path):
    y = tmp_path / 'c.yaml'
    y.write_text('slides:\n  - {layout: chart, title: 가, chart: {type: donut, unit: "%", labels: [a, b, c, d, e, f, g], series: [{name: 비중, data: [30, 20, 15, 12.5, 10, 7.5, 5]}]}}\n'
                 '  - {layout: chart, title: 나, chart: {labels: [a, b], series: [{name: s1, data: [1, 2]}, {name: s2, data: [1, 2]}, {name: s3, data: [1, 2]}, {name: s4, data: [1, 2]}, {name: s5, data: [1, 2]}]}}\n', encoding='utf-8')
    got = []
    build.build(str(y), str(tmp_path / 'c.html'), warn=got.append)
    h = (tmp_path / 'c.html').read_text(encoding='utf-8')
    assert 'role="img" aria-label="차트 — 비중: a 30%, b 20%, c 15%, d 12.5%' in h
    assert any('조각이 7개' in w for w in got) and any('갈래(series)가 5개' in w for w in got)


def test_gantt_and_hierarchy(tmp_path):
    p = tmp_path / 'g.yaml'

    def make(body):
        p.write_text('slides:\n  - ' + body.strip().replace('\n', '\n    '), encoding='utf-8')
        return open(build.build(str(p), str(tmp_path / 'g.html'), 'classic', warn=lambda m: None)[0], encoding='utf-8').read()
    g = 'layout: infographic\ntype: gantt\ntitle: 일정\ncols: [1월, 2월, 3월, 4월]\nrows:\n'
    h = make(g + '  - {name: 조사, from: 1월, to: 2월, status: done}\n  - {name: 설계, from: 2.5, to: 3.5}\n  - {name: 보고, at: 4}')
    assert 'left:0.000%;width:50.000%' in h and 'left:37.500%;width:25.000%' in h and 'class="gm" style="left:87.500%"' in h
    for bad in ('{name: 가, from: 5월}', '{name: 가, from: 3, to: 1}', '{name: 가}', '{name: 가, at: 1, status: 몰라}'):
        with pytest.raises(build.DeckError, match='gantt'):
            make(g + '  - ' + bad)
    t = make('layout: infographic\ntype: hierarchy\ntitle: 체계\ntop: 본부장\naside: 자문단\ngroups: [기획팀, {title: 개발팀, items: [설계, 시험]}]')
    assert t.count('class="hg"') == 2 and 'class="dash"' in t and '<li>설계</li>' in t
    with pytest.raises(build.DeckError, match='hierarchy'):
        make('layout: infographic\ntype: hierarchy\ntitle: 체계\ntop: 본부장\ngroups: [하나]')
