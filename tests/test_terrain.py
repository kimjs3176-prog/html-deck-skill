"""terrain 테마(3D 풍경)와 움직이는 파워포인트(--pptx-live)."""
import os, re, shutil, subprocess, sys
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
    for flag in ('deckSkip', 'deckDraw', 'deckRes', 'deckLoop', 'deckHold', 'deckQ'):
        assert flag in src, flag


def test_live_timing_is_valid():
    from lxml import etree
    import export
    p = 'http://schemas.openxmlformats.org/presentationml/2006/main'
    for loop in (0, 5000):
        root = etree.fromstring(export.live_timing(5, 6, 4500, [], loop))
        ids = [e.get('id') for e in root.iter('{%s}cTn' % p)]
        assert len(ids) == len(set(ids))
        reps = [e for e in root.iter('{%s}cTn' % p) if e.get('repeatCount') == 'indefinite']
        assert len(reps) == (1 if loop else 0)


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('node'), reason='ffmpeg·node 필요')
def test_pptx_live(tmp_path):
    pptx = pytest.importorskip('pptx')
    y = tmp_path / 'd.yaml'
    y.write_text('title: 시험\ntheme: briefing\nslides:\n- layout: cover\n  title: 첫 장\n- layout: cards\n  title: 고칠 제목\n  items:\n  - {title: 하나, text: 설명}\n  - {title: 둘, text: 설명}\n', encoding='utf-8')
    r = run('build.py', y, '-o', tmp_path / 'd.html')
    assert r.returncode == 0, r.stdout + r.stderr
    dest = tmp_path / 'd.pptx'
    r = run('export.py', tmp_path / 'd.html', '--pptx-live', dest, '--fps', '4', '--seconds', '1')
    if 'Playwright' in r.stderr:
        pytest.skip('Playwright 없음')
    assert r.returncode == 0, r.stdout + r.stderr
    slides = list(pptx.Presentation(str(dest)).slides)
    assert len(slides) == 2
    for s in slides:
        assert sum(x.shape_type == pptx.enum.shapes.MSO_SHAPE_TYPE.MEDIA for x in s.shapes) == 2      # 열릴 때 + 되풀이
    assert '고칠 제목' in ' '.join(x.text_frame.text for x in slides[1].shapes if x.has_text_frame)
