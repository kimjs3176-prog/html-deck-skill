"""spaces 테마(색의 방, 3D 공간 이동): 블렌더·C++로 만든 소재가 제대로 실렸는지."""
import ast, math, base64, json, os, re, struct, subprocess, sys, zlib

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(TOP, 'plugin', 'skills', 'html-deck')
T = os.path.join(ROOT, 'themes', 'spaces')


def assets():
    s = open(os.path.join(T, 'assets.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def test_example_builds_offline(tmp_path):
    out = tmp_path / 's.html'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), os.path.join(ROOT, 'examples', 'spaces.yaml'), '-o', str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    html = out.read_text(encoding='utf-8')
    assert 'SPACES_ASSETS' in html and html.count('class="slide') >= 12
    assert out.stat().st_size < 6_000_000
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', html)


def test_rooms_are_whole():
    A = assets()
    assert len(A['rooms']) == 7
    for q in A['rooms']:
        b, n, wide = zlib.decompress(base64.b64decode(q['g'])), q['n'], 4 if q['n'] > 65535 else 2
        assert len(b) == n * 16 + q['t'] * 3 * wide
        planes, m = b[n * 16:], q['t'] * 3
        assert max(int.from_bytes(planes[i * wide:i * wide + wide], 'little') for i in range(m)) < n
        assert q['l'].startswith('data:image/webp;base64,') and q['k'] > 0


def test_balls_settle_inside_the_room():
    b = assets()['balls']; N, F = b['n'], b['f']
    d = struct.unpack(f'<{N * F * 3}h', zlib.decompress(base64.b64decode(b['g'])))
    assert len(b['r']) == N
    for a in range(3):
        for i in range(N):
            row = d[(a * N + i) * F:(a * N + i + 1) * F]
            end = (sum(row) + 32768) % 65536 - 32768
            assert -10 <= end <= 7000
            assert max(abs(v) for v in row[-6:]) < 120      # 끝에는 거의 멈춘다


def test_world_supports_export():
    src = open(os.path.join(ROOT, 'engine', 'rooms3d.js'), encoding='utf-8').read()
    for flag in ('deckSkip', 'deckDraw', 'deckRes', 'deckLoop', 'deckLayer', 'deckHold', 'deckQ', 'prefers-reduced-motion'):
        assert flag in src, flag


def test_method_is_documented():
    doc = open(os.path.join(ROOT, 'references', '3D-ASSETS.md'), encoding='utf-8').read()
    for f in re.findall(r'`(tools/[\w/]+\.(?:py|cpp))`', doc):
        assert os.path.exists(os.path.join(TOP, f)), f
    assert '3D-ASSETS.md' in open(os.path.join(ROOT, 'SKILL.md'), encoding='utf-8').read()


def test_camera_path_clears_every_door():
    """길은 곡선 하나다. 벽을 지나는 동안 문 너비(반폭 1.7m) 안에 있어야 문설주를 뚫지 않는다."""
    src = open(os.path.join(ROOT, 'engine', 'rooms3d.js'), encoding='utf-8').read()
    seat = ast.literal_eval(re.search(r'const SEAT = (\[.*?\n\]);', src, re.S).group(1))
    door = ast.literal_eval(re.search(r'DOOR = (\[\[.*?\]\])', src).group(1))
    for lap in range(2):
        for i in range(6):
            a, b, q = seat[i][lap][:3], seat[(i + 1) % 6][lap if i < 5 else 1 - lap][:3], door[i]
            d = [q[0], q[1], 2.5]; da = math.dist(a, d); u = min(.8, max(.2, da / (da + math.dist(b, d))))
            c = [(d[k] - (1 - u) ** 2 * a[k] - u * u * b[k]) / (2 * u * (1 - u)) for k in range(3)]
            for n in range(201):
                s = n / 200; x, y, z = ((1 - s) ** 2 * a[k] + 2 * s * (1 - s) * c[k] + s * s * b[k] for k in range(3))
                if abs((x - q[0]) * q[2] + (y - q[1]) * q[3]) < 1.05:
                    assert abs((x - q[0]) * q[3] - (y - q[1]) * q[2]) < 1.6, (lap, i)
