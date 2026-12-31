"""terrain 테마(3D 풍경)와 움직이는 파워포인트(--pptx-motion). 파워포인트에 영상은 넣지 않는다."""
import json, os, re, shutil, subprocess, sys
import pytest

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))


def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', script), *map(str, args)], capture_output=True, text=True)


def test_example_builds_offline(tmp_path):
    out = tmp_path / 't.html'
    r = run('build.py', os.path.join(ROOT, 'examples', 'terrain.yaml'), '-o', out)
    assert r.returncode == 0, r.stdout + r.stderr
    html = out.read_text(encoding='utf-8')
    assert 'TERRAIN_ASSETS' in html and html.count('class="slide') >= 12
    assert out.stat().st_size < 6_000_000
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)="https?:', html)


def test_world_supports_recording():
    src = open(os.path.join(ROOT, 'themes', 'terrain', 'world.src.js'), encoding='utf-8').read()
    for flag in ('deckSkip', 'deckDraw', 'deckRes', 'deckLoop', 'deckLayer', 'deckHold', 'deckQ'):
        assert flag in src, flag


def test_camera_is_steady(tmp_path):
    """카메라는 커서에 흔들리지 않고, 도착하면 멈추고, 땅에 걸려 덜컥거리지 않는다."""
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    out = tmp_path / 't.html'
    assert run('build.py', os.path.join(ROOT, 'examples', 'terrain.yaml'), '-o', out).returncode == 0
    r = subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'steady.js'), str(out)], capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr
    got = json.loads(r.stdout)
    assert got['cursor'] < .001 and got['rest'] < .01, got      # 커서를 휘저을 때 · 도착한 뒤 (m, m/초)
    assert got['accel'] < 45 and got['spin'] < 20, got          # 이동 중 가장 센 가속(m/초²)·회전(도/초)
    assert got['floor'] > 3.5, got                              # 땅과의 거리(m)


def test_motion_timing_is_valid():
    from lxml import etree
    import export
    p = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
    for layers in ({'full': 5}, {'base': 5, 'w1': 6, 'w2': 7, 'air': 8}):
        root = etree.fromstring(export.motion_timing(layers, [(20, 400, 500, 0, .05, 'fade'), (21, 0, 600, 0, 0, 'wipe')]))
        ids = [e.get('id') for e in root.iter(p + 'cTn')]
        assert len(ids) == len(set(ids))
        assert {int(e.get('spid')) for e in root.iter(p + 'spTgt')} == {*layers.values(), 20, 21}
        assert not list(root.iter(p + 'video')) and not list(root.iter(p + 'cmd'))


@pytest.mark.parametrize('old', ['--pptx-video', '--pptx-live'])
def test_no_video_option(tmp_path, old):
    r = run('export.py', 'd.html', old, tmp_path / 'x.pptx')
    assert r.returncode != 0 and '--pptx-motion' in r.stderr


@pytest.mark.skipif(not shutil.which('node'), reason='node 필요')
def test_pptx_motion(tmp_path):
    pptx = pytest.importorskip('pptx')
    y = tmp_path / 'd.yaml'
    y.write_text('title: 시험\ntheme: briefing\nslides:\n- layout: cover\n  title: 첫 장\n- layout: cards\n  title: 고칠 제목\n  items:\n  - {title: 하나, text: 설명}\n  - {title: 둘, text: 설명}\n', encoding='utf-8')
    r = run('build.py', y, '-o', tmp_path / 'd.html')
    assert r.returncode == 0, r.stdout + r.stderr
    dest = tmp_path / 'd.pptx'
    r = run('export.py', tmp_path / 'd.html', '--pptx-motion', dest)
    if 'Playwright' in r.stderr:
        pytest.skip('Playwright 없음')
    assert r.returncode == 0, r.stdout + r.stderr
    import zipfile
    names = zipfile.ZipFile(dest).namelist()
    assert not [n for n in names if re.search(r'\.(mp4|mov|wmv|avi|m4v|gif)$', n, re.I)]
    slides = list(pptx.Presentation(str(dest)).slides)
    assert len(slides) == 2
    for s in slides:
        have = {x.shape_id for x in s.shapes}
        assert {int(e.get('spid')) for e in s._element.iter('{*}spTgt')} <= have
        assert not any(x.shape_type == pptx.enum.shapes.MSO_SHAPE_TYPE.MEDIA for x in s.shapes)
    assert '고칠 제목' in ' '.join(x.text_frame.text for x in slides[1].shapes if x.has_text_frame)
