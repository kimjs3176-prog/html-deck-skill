"""leaf 테마(잎 속의 세계): 한 길로 매끄럽게 나아가는 카메라, 함께 쓰는 엔진(path3d), 읽히는 글, 내보내기."""
import json, os, re, shutil, subprocess, sys
import pytest

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(TOP, 'plugin', 'skills', 'html-deck')
T = os.path.join(ROOT, 'themes', 'leaf')
read = lambda *p: open(os.path.join(*p), encoding='utf-8').read()


@pytest.fixture(scope='module')
def deck(tmp_path_factory):
    out = tmp_path_factory.mktemp('leaf') / 's.html'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), os.path.join(ROOT, 'examples', 'sample.yaml'), '--theme', 'leaf', '-o', str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return out


def test_sample_builds_offline(deck):
    html = deck.read_text(encoding='utf-8')
    assert 'lf3d' in html and deck.stat().st_size < 4_000_000
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', html)


def test_camera_is_steady(deck):
    """커서에 흔들리지 않고, 도착하면 멈추고, 덜컥거리지 않는다."""
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    r = subprocess.run(['node', os.path.join(TOP, 'tests', 'steady.js'), str(deck), 'leafWorld'], capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr
    got = json.loads(r.stdout)
    assert got['cursor'] < .001 and got['rest'] < .01, got
    assert got['accel'] < 40 and got['spin'] < 25, got


def test_text_and_export_flags():
    lum = lambda h: sum(k * (lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for k, i in zip((.2126, .7152, .0722), (1, 3, 5)))
    tok = dict(re.findall(r'--([\w-]+):(#[0-9A-Fa-f]{6})', read(T, 'tokens.css')))
    for k in ('ink', 'ink2', 'mute', 'ac1', 'ac2', 'ac3'):
        assert (lum(tok[k]) + .05) / (lum(tok['bg']) + .05) >= 4.5, k
    assert "'../../engine/path3d.js'" in read(T, 'world.src.js')
    assert 'CC0' in read(TOP, 'tools', 'leaf', 'README.md') and os.path.getsize(os.path.join(T, 'assets.js')) < 600_000
    w = read(ROOT, 'engine', 'path3d.js')
    for k in ('deckSkip', 'deckDraw', 'deckRes', 'deckQ', 'deckHold', 'deckLayer', "has('flat')", 'prefers-reduced-motion'):
        assert k in w, k


def test_docs():
    assert '`leaf`' in read(ROOT, 'references', 'WRITING.md') and '<b>leaf</b>' in read(TOP, 'README.md') and os.path.exists(os.path.join(TOP, 'docs', 'previews', 'leaf.jpg'))
