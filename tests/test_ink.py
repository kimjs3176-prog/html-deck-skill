"""ink 테마(먹과 물): 한 겹씩 그려지는 수묵 산수, 장마다 다른 구도, 글이 읽히는 여백."""
import base64, json, os, re, subprocess, sys, zlib

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(TOP, 'plugin', 'skills', 'html-deck')
T = os.path.join(ROOT, 'themes', 'ink')
read = lambda *p: open(os.path.join(*p), encoding='utf-8').read()


def assets():
    s = read(T, 'assets.js')
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def lum(h):
    f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    return sum(k * f(int(h[i:i + 2], 16) / 255) for k, i in zip((.2126, .7152, .0722), (1, 3, 5)))


def test_sample_builds_offline(tmp_path):
    out = tmp_path / 's.html'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), os.path.join(ROOT, 'examples', 'sample.yaml'), '--theme', 'ink', '-o', str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    html = out.read_text(encoding='utf-8')
    assert 'INK_ASSETS' in html and html.index('INK_ASSETS') < html.index('window.inkWorld')      # 소재가 3D 코드보다 먼저
    assert out.stat().st_size < 4_000_000
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', html)


def test_wash_picture_is_small_and_made_by_our_own_code():
    A = assets()
    assert A['wash'].startswith('data:image/webp') and A['size'] == 512 and os.path.getsize(os.path.join(T, 'assets.js')) < 200_000
    src = read(TOP, 'tools', 'ink', 'wash.cpp')
    assert 'N = 512' in src and all(k in src for k in ('섬유', '번짐', '갈필'))
    for f in ('wash.cpp', 'pack.py', 'README.md'):
        assert os.path.exists(os.path.join(TOP, 'tools', 'ink', f)), f


def test_every_slide_gets_its_own_shot_and_the_painting_grows():
    w = read(T, 'world.src.js'); g = lambda k: float(re.search(r'\b' + k + r' = (-?[\d.]+)', w).group(1))
    shots = re.findall(r'\{ a: (-?[\d.]+), r: ([\d.]+), y: ([\d.]+)', w[w.index('const SHOTS'):w.index('LAST =')])
    assert len(shots) >= 6
    for (a, r, y), (b, q, z) in zip(shots, shots[1:] + shots[:1]):      # 이웃한 장의 구도는 눈에 띄게 다르다
        assert abs(float(a) - float(b)) >= 12 or abs(float(r) - float(q)) >= 6, (a, r, b, q)
    assert len({float(a) < 0 for a, _, _ in shots if float(a)}) == 2 and max(abs(float(a)) for a, _, _ in shots) <= 22      # 양쪽에서 비껴 보되, 납작한 겹이 드러날 만큼 돌지는 않는다
    assert min(float(y) for _, _, y in shots) > .5      # 카메라는 물 위에
    assert g('LAYERS') >= 6 and 'clamp(uG - uK, 0., 1.)' in w and '(LAYERS - 3.3) * u' in w      # 산이 먼 것부터 한 겹씩 그려진다
    assert 'sun: last' in w and 'm.scale.y = -' in w      # 마지막 장에 해가 뜨고, 물에 그림자가 비친다
    assert g('XA') > 0 and g('XB') < 100 and -35 + 170 > g('XB') + 40      # 넓은 구도에서도 산의 끝이 보이지 않는다


def test_text_stays_readable_on_the_painting():
    css = read(T, 'tokens.css'); tok = dict(re.findall(r'--([\w-]+):(#[0-9A-Fa-f]{6})', css))
    con = lambda a, b: (max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05)
    for k in ('ink', 'ink2', 'mute', 'ac1', 'ac2', 'ac3'):
        assert con(tok[k], tok['bg']) >= 4.5, (k, con(tok[k], tok['bg']))
    assert '.sheet' not in css and json.loads(read(T, 'theme.json'))['dark'] == 0
    w = read(T, 'world.src.js')
    assert float(re.search(r'soft: full \? 1 : (\.\d+)', w).group(1)) <= .65      # 내용 장에서는 먹을 옅게: 먹빛 글씨와 같은 짙기가 되지 않게
    assert float(re.search(r'ty: s\.ty \+ \(full \? 0 : ([\d.]+)\)', w).group(1)) >= 2      # 그리고 올려다봐 글 뒤에 빈 종이가 오게
    assert 'L-cover,.L-ending' in css and 'L-section,.L-question' in css      # 넓은 장은 글 자리만 종이빛으로 받친다


def test_export_flags_and_fallbacks():
    w = read(T, 'world.src.js')
    for k in ('deckSkip', 'deckDraw', 'deckRes', 'deckQ', 'deckHold', 'deckLayer', "has('flat')", 'prefers-reduced-motion'):
        assert k in w, k
    b = read(T, 'bg.js')
    assert 'inkWorld.go' in b and 'instant' in b


def test_layers_are_different_mountains_and_the_opening_is_a_drop_of_ink():
    """겹마다 봉우리 간격·높이·뾰족함이 다르고(높이만 다른 같은 산이 겹치지 않게), 오프닝은 먹 한 방울이 번져 열린다."""
    w = read(T, 'world.src.js'); rows = re.findall(r'\{ w: ([\d.]+), h: ([\d.]+), p: ([\d.]+), r: ([\d.]+), v: ([\d.]+) \}', w)
    assert len(rows) == 7 and len({r[0] for r in rows}) == 7 and len({r[1] for r in rows}) == 7
    assert all(abs(float(a[0]) - float(b[0])) >= 5 for a, b in zip(rows, rows[1:]))
    assert 'drop.visible = false' in w and 'uI' in w and 'inkWorld.enter' in read(T, 'bg.js')
    for k in ('pine', 'pavilion', 'standing', 'brook', 'wing'):
        assert k in w, k


def test_docs():
    assert '`ink`' in read(ROOT, 'references', 'WRITING.md') and '<b>ink</b>' in read(TOP, 'README.md') and os.path.exists(os.path.join(TOP, 'docs', 'previews', 'ink.jpg'))
