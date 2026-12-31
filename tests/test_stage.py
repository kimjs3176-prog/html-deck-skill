"""stage 테마(3D 무대): 블렌더·C++로 만든 전시 홀 소재가 제대로 실렸는지."""
import base64, json, math, os, re, subprocess, sys, zlib

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(TOP, 'plugin', 'skills', 'html-deck')
T = os.path.join(ROOT, 'themes', 'stage')


def assets():
    s = open(os.path.join(T, 'assets.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def test_sample_builds_offline(tmp_path):
    out = tmp_path / 's.html'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), os.path.join(ROOT, 'examples', 'sample.yaml'), '--theme', 'stage', '-o', str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    html = out.read_text(encoding='utf-8')
    assert 'STAGE_ASSETS' in html and html.index('STAGE_ASSETS') < html.index('window.bg3d')      # 소재가 3D 코드보다 먼저
    assert out.stat().st_size < 6_000_000
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', html)


def test_hall_is_whole_and_small():
    A = assets(); q = A['hall']
    assert os.path.getsize(os.path.join(T, 'assets.js')) < 1_000_000
    b, n, wide = zlib.decompress(base64.b64decode(q['g'])), q['n'], 4 if q['n'] > 65535 else 2
    assert len(b) == n * 16 + q['t'] * 3 * wide
    planes, m = b[n * 16:], q['t'] * 3
    assert max(int.from_bytes(planes[i * wide:i * wide + wide], 'little') for i in range(m)) < n
    assert q['l'].startswith('data:image/webp;base64,') and q['k'] > 0
    x0, x1, y0, y1, h = A['box']
    assert q['lo'][0] <= x0 and q['hi'][0] >= x1 and q['hi'][1] >= h and q['lo'][2] <= -y1


def test_air_light_matches_its_grid():
    v = assets()['vol']; nx, nz, ny = v['s']
    d = zlib.decompress(base64.b64decode(v['g']))
    assert len(d) == nx * nz * ny * 3 and v['k'] > 0
    assert max(d) == 255 and sum(1 for x in d[::97] if x < 8) > 20      # 밝은 빛줄기와 기둥 뒤 어둠이 함께 있다


def test_lights_sit_on_the_walls():
    A = assets(); x0, x1, y0, y1, h = A['box']
    assert len(A['lights']) == 5
    for l in A['lights']:
        x, y, z = l['p']; d = l['d']
        assert abs(math.hypot(*d) - 1) < 1e-6
        assert min(abs(x - x0), abs(x - x1), abs(y - h), abs(-z - y1)) < .2      # 벽이나 천장에 붙어 있다
        assert x0 < x + d[0] < x1 and 0 < y + d[1] < h      # 홀 안쪽을 본다


def obstacles():
    """hall.py 의 지도에서 카메라가 피해야 할 것: (x, y, 반지름)"""
    src = open(os.path.join(TOP, 'tools', 'stage', 'hall.py'), encoding='utf-8').read()
    cols = [(float(m.group(1)), y, .55 * 1.42) for m in [re.search(r'COLS = \[\(([\d.-]+), y, ', src)] for y in range(8, 33, 4)]
    cx, cy = -3, 58
    ring = [(cx + 8.2 * math.cos(a), cy + 8.2 * math.sin(a), .32) for a in (2 * math.pi * k / 10 for k in range(10))]
    assert 'RING = [(-3 + 8.2' in src and 'BALL = (-3, 58,' in src and len(cols) == 7
    return cols + ring + [(cx, cy, 1.5)]


def seats():
    src = open(os.path.join(T, 'world.src.js'), encoding='utf-8').read()
    body = src[src.index('const SEAT = ') + 13:src.index('];', src.index('const SEAT = ')) + 1]
    S = json.loads(re.sub(r'(?<![\d.])\.(\d)', r'0.\1', body).replace('-0.', '-0.'))
    assert len(S) == 16 and all(len(s) == 6 for s in S)
    return S


def test_camera_keeps_clear_of_columns():
    S, O = seats(), obstacles(); A = assets(); x0, x1, y0, y1, h = A['box']
    for a, b in zip(S, S[1:]):
        if b is S[-1]: a = b      # 마지막 자리는 멀리서 부드럽게 바뀌어도 되지만, 자리 자체는 본다
        for k in range(41):
            t = k / 40; x, y, z = (a[i] + (b[i] - a[i]) * t for i in range(3))
            assert x0 + 1.5 < x < x1 - 1.5 and y0 + 1.5 < y < y1 - 1.5 and 1 < z < h - 1.5
            for ox, oy, r in O:
                assert math.hypot(x - ox, y - oy) > r + 1.2, (a, b, t, ox, oy)
            if y > 91: assert abs(x) < 6 and z > .36 * 8 * min(1, (y - 91) / 12) + 2      # 계단 위에서는 옆벽 안쪽, 디딤판 위로


def test_camera_turns_gently():
    S = seats()
    for a, b in zip(S, S[1:-1]):
        az = lambda s: math.atan2(s[3] - s[0], s[4] - s[1])
        assert abs(az(a) - az(b)) < math.radians(50), (a, b)


def test_world_supports_export_and_slow_pcs():
    src = open(os.path.join(T, 'world.src.js'), encoding='utf-8').read()
    for flag in ('deckSkip', 'deckDraw', 'deckRes', 'deckLayer', 'deckHold', 'deckQ', 'deck-quality', 'prefers-reduced-motion', "has('flat')"):
        assert flag in src, flag
    assert 'window.bg3d = { go' in src


def test_tools_are_documented():
    doc = open(os.path.join(ROOT, 'references', '3D-ASSETS.md'), encoding='utf-8').read()
    for f in ('tools/stage/hall.py', 'tools/stage/air.cpp'):
        assert f in doc and os.path.exists(os.path.join(TOP, f))
    readme = open(os.path.join(TOP, 'tools', 'stage', 'README.md'), encoding='utf-8').read()
    assert 'hall.py' in readme and 'air.cpp' in readme and 'bake.py' in readme


def test_text_sits_on_dark_not_on_coloured_light():
    """배경 빛(연두·청록·보라)이 글의 강조색과 같은 계열이라, 글 뒤는 늘 어두운 막으로 받친다."""
    css = open(os.path.join(T, 'tokens.css'), encoding='utf-8').read()
    assert re.search(r'html\[data-theme=stage\]:is\(\[data-layout=cover\][^{]*\) #dim\{opacity:1', css)
    op = float(re.search(r'--dim-op:([\d.]+)', css).group(1)); assert op >= .6
    src = open(os.path.join(T, 'world.src.js'), encoding='utf-8').read()
    assert float(re.search(r'EXPO = ([\d.]+)', src).group(1)) <= 1.1
