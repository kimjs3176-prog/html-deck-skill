"""city 테마(미니어처 도시): 블렌더로 구운 도시 모형, 큰길을 달려 장면을 잇는 전차, 글이 읽히게 받치는 막."""
import base64, json, os, re, subprocess, sys, zlib

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(TOP, 'plugin', 'skills', 'html-deck')
T = os.path.join(ROOT, 'themes', 'city')
read = lambda *p: open(os.path.join(*p), encoding='utf-8').read()


def assets():
    s = read(T, 'assets.js')
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def lum(h):
    f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    return sum(k * f(int(h[i:i + 2], 16) / 255) for k, i in zip((.2126, .7152, .0722), (1, 3, 5)))


def test_sample_builds_offline(tmp_path):
    out = tmp_path / 's.html'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), os.path.join(ROOT, 'examples', 'sample.yaml'), '--theme', 'city', '-o', str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    html = out.read_text(encoding='utf-8')
    assert 'CITY_ASSETS' in html and html.index('CITY_ASSETS') < html.index('window.cityWorld')      # 소재가 3D 코드보다 먼저
    assert out.stat().st_size < 6_000_000
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', html)


def test_town_mesh_is_whole_and_small():
    A = assets(); q = A['town']
    assert os.path.getsize(os.path.join(T, 'assets.js')) < 1_500_000
    b, n, wide = zlib.decompress(base64.b64decode(q['g'])), q['n'], 4 if q['n'] > 65535 else 2
    assert len(b) == n * 16 + q['t'] * 3 * wide
    planes, m = b[n * 16:], q['t'] * 3
    assert max(int.from_bytes(planes[i * wide:i * wide + wide], 'little') for i in range(m)) < n
    assert q['lo'][0] < -20 and q['hi'][0] > 115 and q['hi'][1] > 6      # 양 끝 숲까지 긴 땅, 높은 건물까지
    assert q['l'].startswith('data:image/webp')


def test_every_slide_gets_its_own_shot_and_the_town_grows():
    w = read(T, 'world.src.js'); g = lambda k: float(re.search(r'\b' + k + r' = ([\d.]+)', w).group(1))
    src = read(TOP, 'tools', 'city', 'town.py'); m = re.search(r'N, BLOCK, ROAD = (\d+), ([\d.]+), ([\d.]+)', src)
    assert (int(g('COUNT')), g('GAP'), g('FIRST')) == (int(m.group(1)), float(m.group(2)), float(m.group(2)) / 2)      # 블렌더와 three.js 가 같은 동네 자리를 쓴다
    shots = re.findall(r'\{ a: (-?[\d.]+), r: ([\d.]+), y: ([\d.]+), ty', w[w.index('const SHOTS'):w.index('LAST =')])
    assert len(shots) >= 8
    for (a, r, y), (b, q, z) in zip(shots, shots[1:] + shots[:1]):      # 이웃한 장의 구도는 눈에 띄게 다르다: 도는 각이나 거리·높이가
        assert abs(float(a) - float(b)) >= 20 or abs(float(r) - float(q)) >= 8 or abs(float(y) - float(z)) >= 8, (a, r, y, b, q, z)
    assert len({float(a) < 0 for a, _, _ in shots}) == 2 and max(float(y) for _, _, y in shots) > 5 * min(float(y) for _, _, y in shots)      # 왼쪽·오른쪽, 낮게·높이
    assert 'p.y *= vR' in w and 'g: k + 1' in w and 'discard' in w      # 동네가 차례로 솟고, 솟기 전에는 보이지 않는다
    assert 'vLit' in w and 'AdditiveBlending' in w      # 창과 가로등에 불이 켜진다
    assert 0 < g('TZ') < float(m.group(3)) - .28      # 전차는 큰길 안, 앞쪽 차로를 달린다


def test_text_stays_readable_over_the_town():
    css = read(T, 'tokens.css'); tok = dict(re.findall(r'--([\w-]+):(#[0-9A-Fa-f]{6})', css))
    con = lambda a, b: (max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05)
    for k in ('ink', 'ac1', 'ac2', 'ac3'):
        assert con(tok[k], tok['bg']) >= 7, (k, con(tok[k], tok['bg']))
    assert float(re.search(r'--dim-op:(\.\d+)', css).group(1)) >= .8 and '--dim-bg:linear-gradient' in css      # 내용 장은 왼쪽부터 어둡게 받친다(막으로 덮지 않고)
    assert '.sheet' not in css and json.loads(read(T, 'theme.json'))['dark'] == 1
    w = read(T, 'world.src.js'); amb = [float(v) for v in re.search(r'vec3\((\.\d+), (\.\d+), (\.\d+)\) \+ l \* vec3\((\.\d+), (\.\d+), (\.\d+)\)', w).groups()]
    assert max(amb[:3]) + max(amb[3:]) < .4      # 장면은 어둑하게: 밝은 글씨와 같은 밝기가 되지 않게


def test_export_flags_and_fallbacks():
    w = read(T, 'world.src.js')
    for k in ('deckSkip', 'deckDraw', 'deckRes', 'deckQ', 'deckHold', 'deckLayer', "has('flat')", 'prefers-reduced-motion'):
        assert k in w, k
    b = read(T, 'bg.js')
    assert 'cityWorld.go' in b and 'instant' in b


def test_shared_loader_and_docs():
    assert "from '../../engine/baked3d.js'" in read(T, 'world.src.js')
    assert 'city' in read(ROOT, 'references', 'WRITING.md') and '<b>city</b>' in read(TOP, 'README.md') and os.path.exists(os.path.join(TOP, 'docs', 'previews', 'city.jpg'))
    for f in ('town.py', 'bake.py', 'README.md'):
        assert os.path.exists(os.path.join(TOP, 'tools', 'city', f)), f
