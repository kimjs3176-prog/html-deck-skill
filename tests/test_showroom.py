"""showroom 테마(쇼룸): 블렌더로 구운 밝은 전시실, 받침대 앞을 굴러 장면을 잇는 공, 글이 읽히게 받치는 막."""
import base64, json, os, re, subprocess, sys, zlib

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(TOP, 'plugin', 'skills', 'html-deck')
T = os.path.join(ROOT, 'themes', 'showroom')
read = lambda *p: open(os.path.join(*p), encoding='utf-8').read()


def assets():
    s = read(T, 'assets.js')
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def lum(h):
    f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    return sum(k * f(int(h[i:i + 2], 16) / 255) for k, i in zip((.2126, .7152, .0722), (1, 3, 5)))


def test_sample_builds_offline(tmp_path):
    out = tmp_path / 's.html'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), os.path.join(ROOT, 'examples', 'sample.yaml'), '--theme', 'showroom', '-o', str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    html = out.read_text(encoding='utf-8')
    assert 'SHOWROOM_ASSETS' in html and html.index('SHOWROOM_ASSETS') < html.index('window.showroomWorld')      # 소재가 3D 코드보다 먼저
    assert out.stat().st_size < 6_000_000
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', html)


def test_room_mesh_is_whole_and_small():
    A = assets(); q = A['room']
    assert os.path.getsize(os.path.join(T, 'assets.js')) < 1_200_000
    b, n, wide = zlib.decompress(base64.b64decode(q['g'])), q['n'], 4 if q['n'] > 65535 else 2
    assert len(b) == n * 16 + q['t'] * 3 * wide
    planes, m = b[n * 16:], q['t'] * 3
    assert max(int.from_bytes(planes[i * wide:i * wide + wide], 'little') for i in range(m)) < n
    assert q['lo'][0] < -10 and q['hi'][0] > 100 and q['hi'][1] > 7      # 가로로 긴 방, 천장까지
    assert q['l'].startswith('data:image/webp')


def test_every_slide_gets_its_own_shot_and_the_show_fills_up():
    import math
    w = read(T, 'world.src.js'); g = lambda k: float(re.search(r'\b' + k + r' = ([\d.]+)', w).group(1))
    q = assets()['room']; src = read(TOP, 'tools', 'showroom', 'room.py'); m = re.search(r'N, FIRST, GAP, PH, PW = (\d+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)', src)
    assert (int(g('COUNT')), g('FIRST'), g('GAP')) == (int(m.group(1)), float(m.group(2)), float(m.group(3)))      # 블렌더와 three.js 가 같은 받침대 자리를 쓴다
    shots = re.findall(r'\{ a: (-?[\d.]+), r: ([\d.]+), y: ([\d.]+)', w[w.index('const SHOTS'):w.index('LAST =')])
    assert len(shots) >= 8
    for a, r, y in shots:      # 카메라는 방 안에 있다(내용 장은 1.1배 물러선다): 앞벽·천장·양 끝 벽 안쪽
        a, r, y = float(a), float(r), float(y)
        assert 1 < r * 1.1 * math.cos(math.radians(a)) < q['hi'][2] - .4 and .8 < y < q['hi'][1] - .8 and q['lo'][0] < g('FIRST') + r * math.sin(math.radians(a))
    for (a, r, y), (b, p, z) in zip(shots, shots[1:] + shots[:1]):      # 이웃한 장의 구도는 눈에 띄게 다르다
        assert abs(float(a) - float(b)) >= 20 or abs(float(r) - float(p)) >= 4 or abs(float(y) - float(z)) >= 2, (a, r, y, b, p, z)
    assert 'vA' in w and 'discard' in w and 'g: k + 1' in w      # 작품이 차례로 솟고, 솟기 전에는 보이지 않는다
    assert g('BZ') - g('BR') > float(m.group(5)) / 2 + .2      # 공은 받침대 앞 바닥을 굴러간다(받침대에 닿지 않게)
    assert len(re.findall(r"'#[0-9A-F]{6}'", w[w.index('ART = ['):w.index('].map', w.index('ART = ['))])) == int(g('COUNT'))      # 공이 물드는 색도 조형물 수만큼


def test_text_stays_readable_in_the_room():
    css = read(T, 'tokens.css'); tok = dict(re.findall(r'--([\w-]+):(#[0-9A-Fa-f]{6})', css))
    con = lambda a, b: (max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05)
    for k in ('ink', 'ink2', 'mute', 'ac1', 'ac2', 'ac3'):
        assert con(tok[k], tok['bg']) >= 4.5, (k, con(tok[k], tok['bg']))
    assert '.sheet' not in css and '--dim-bg:linear-gradient' in css      # 화면을 덮는 막 대신 엔진의 옅은 받침
    src = read(TOP, 'tools', 'showroom', 'room.py'); room = re.findall(r"hexc\('(#[0-9A-Fa-f]{6})'\)", src[src.index('WALL, FLOOR'):src.index('ART = ')]); panel = re.findall(r"'(#[0-9A-Fa-f]{6})'", src[src.index('PANEL = '):src.index('bpy.ops.wm')])
    assert len(room) == 5 and len(panel) == 8 and all(lum(h) > .65 for h in room + panel)      # 벽·바닥·벽판은 모두 옅은 색: 짙은 글씨와 같은 계열이 되지 않게


def test_export_flags_and_fallbacks():
    w = read(T, 'world.src.js')
    for k in ('deckSkip', 'deckDraw', 'deckRes', 'deckQ', 'deckHold', 'deckLayer', "has('flat')", 'prefers-reduced-motion'):
        assert k in w, k
    b = read(T, 'bg.js')
    assert 'showroomWorld.go' in b and 'instant' in b


def test_shared_loader_and_docs():
    assert "from '../../engine/baked3d.js'" in read(T, 'world.src.js')
    assert 'showroom' in read(ROOT, 'references', 'WRITING.md') and '<b>showroom</b>' in read(TOP, 'README.md') and os.path.exists(os.path.join(TOP, 'docs', 'previews', 'showroom.jpg'))
    for f in ('room.py', 'bake.py', 'README.md'):
        assert os.path.exists(os.path.join(TOP, 'tools', 'showroom', f)), f
