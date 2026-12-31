"""spaces 테마(색의 방, 3D 공간 이동): 블렌더·C++로 만든 소재가 제대로 실렸는지."""
import base64, json, os, re, shutil, struct, subprocess, sys, zlib

import pytest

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


def test_camera_passes_doors_head_on(tmp_path):
    """이웃 방으로 갈 때 문 한가운데를 정면으로 보며 지나고(뒤로 갈 때도), 고개를 급히 돌리지 않는다."""
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    out = tmp_path / 's.html'
    subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), os.path.join(ROOT, 'examples', 'spaces.yaml'), '-o', str(out)], capture_output=True, check=True)
    r = subprocess.run(['node', os.path.join(TOP, 'tests', 'doors.js'), str(out)], capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr
    got = json.loads(r.stdout)
    assert len(got) == 12
    for k, v in got.items():
        assert v['side'] < .75, (k, v)      # 벽 두께를 지나는 동안 가운데에서 벗어난 거리(m). 문 반폭 1.7
        assert v['turn'] < 8, (k, v)        # 문 앞 2m 부터 문까지 정면에서 벗어난 각(도)
        assert v['spin'] < 32, (k, v)       # 가장 빠른 회전(도/초)
