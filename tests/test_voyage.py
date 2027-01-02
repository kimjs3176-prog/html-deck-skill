"""voyage 테마(행성 항해): 항성간 이동, 우주정거장, 별자리, 커서에 흔들리지 않는 카메라."""
import json, os, re, shutil, subprocess, sys
import pytest

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(TOP, 'plugin', 'skills', 'html-deck')
T = os.path.join(ROOT, 'themes', 'voyage')
read = lambda *p: open(os.path.join(*p), encoding='utf-8').read()


@pytest.fixture(scope='module')
def deck(tmp_path_factory):
    out = tmp_path_factory.mktemp('voyage') / 's.html'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), os.path.join(ROOT, 'examples', 'sample.yaml'), '--theme', 'voyage', '-o', str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return out


def test_sample_builds_offline(deck):
    html = deck.read_text(encoding='utf-8')
    assert html.index('window.VOYAGE_FS') < html.index('window.voyageWorld') and deck.stat().st_size < 6_000_000
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', html)


def test_camera_flies_straight_between_systems(deck):
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    r = subprocess.run(['node', os.path.join(TOP, 'tests', 'voyage.js'), str(deck)], capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr
    g = json.loads(r.stdout)
    assert g['cursor'] == 0 and g['left'] < .01 and g['back'] == 0, g      # 커서에 안 흔들리고, 닿으면 통로가 걷히고, 되돌아가지 않는다
    assert g['jumps'] >= 2 and g['peak'] > .9 and g['turn'] < 30, g
    assert g['ship'] < .01 and g['bends'] <= 2, g      # 같은 단원 안에서는 제자리, 이동 중에는 가운데로 한 번·새 자리로 한 번만


def test_scene_has_stations_constellations_and_flags():
    w = read(T, 'world.src.js')
    assert len(re.findall(r"^    \w+: \{ s: \[\[", w, re.M)) == 1      # 별자리는 마지막 장에 하나
    kit = w[w.index('const KIT = ['):w.index('], END')]
    for key in ('p', 'b'):      # 항성계마다 행성과 우주선의 자리가 모두 다르다
        spots = re.findall(r'\b%s: (\[[^\]]+\])' % key, kit); assert len(spots) == 6 == len(set(spots)), key
    for k in ('wheel', 'solT', 'plume', 'warp', 'constellation(', 'deckSkip', 'deckDraw', 'deckRes', 'deckQ', 'deckHold', 'deckLayer', "has('flat')", 'prefers-reduced-motion'):
        assert k in w, k
    assert 'pz-over' in read(T, 'tokens.css') and os.path.exists(os.path.join(TOP, 'docs', 'previews', 'voyage.jpg'))
