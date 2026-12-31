"""smartfarm 테마(스마트팜, 3D 공간 이동): 작물 모형과 심은 자리, 색의 방과 나눠 쓰는 짜임."""
import base64, json, os, re, subprocess, sys, zlib

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(TOP, 'plugin', 'skills', 'html-deck')
T = os.path.join(ROOT, 'themes', 'smartfarm')


def assets():
    s = open(os.path.join(T, 'assets.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def test_example_builds_with_shared_rules(tmp_path):
    out = tmp_path / 's.html'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), os.path.join(ROOT, 'examples', 'smartfarm.yaml'), '-o', str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    html = out.read_text(encoding='utf-8')
    assert 'SMARTFARM_ASSETS' in html and 'SPACES_ASSETS' not in html
    assert 'html[data-theme=smartfarm] .slide{--edge' in html and 'html[data-theme=spaces] .slide' not in html      # 바탕 테마의 규칙이 제 이름으로 실린다
    assert out.stat().st_size < 6_000_000
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', html)


def test_plants_and_rooms_are_whole():
    A = assets()
    assert len(A['rooms']) == 7 and set(A['kinds']) == {'lettuce', 'berry', 'tomato', 'tree', 'sprout', 'crop'}
    for q in list(A['rooms']) + list(A['kinds'].values()):
        b, n, wide = zlib.decompress(base64.b64decode(q['g'])), q['n'], 4 if q['n'] > 65535 else 2
        assert len(b) == n * 16 + q['t'] * 3 * wide
    tri = sum(A['kinds'][list(A['kinds'])[p[0]]]['t'] for p in A['plants'])
    assert 100 < len(A['plants']) and tri < 600_000      # 내장 그래픽에서도 도는 무게


def test_plants_keep_the_way_clear():
    """문과 문 사이, 카메라가 지나는 자리에는 키 큰 작물을 심지 않는다."""
    door = [(8, 0), (24, 0), (32, 8), (24, 16), (8, 16), (0, 8)]
    for k, room, x, y, z, *_ in assets()['plants']:
        if k in (2, 3):
            assert all((x - a) ** 2 + (y - b) ** 2 > 2.4 ** 2 for a, b in door), (k, room, x, y)
