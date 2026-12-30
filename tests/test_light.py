"""가볍게: 3D 라이브러리는 한 번만 싣고, 화질을 고를 수 있고, 움직임을 영상으로 넣은 PPTX 가 제대로 짜이는지."""
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402

ORG = '  - {layout: org, title: 기관 이름, lead: 소개 한 줄, building: {floors: 4}}\n'
THREE = 'window.THREE3='


def deck(tmp_path, theme, extra='', slides=''):
    y, out = tmp_path / 'd.yaml', tmp_path / 'd.html'
    y.write_text(f'title: 시험\ntheme: {theme}\n{extra}slides:\n  - {{layout: cover, title: 첫 장, notes: 첫 메모}}\n{slides}  - {{layout: ending, title: 끝 장}}\n', encoding='utf-8')
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build.py'), str(y), '-o', str(out)], capture_output=True, text=True)
    return r, out


@pytest.mark.parametrize('theme,slides,count', [('stage', ORG, 1), ('tree', ORG, 1), ('field', ORG, 1), ('field', '', 1), ('classic', ORG, 1), ('classic', '', 0)])
def test_three_is_embedded_once(tmp_path, theme, slides, count):
    r, out = deck(tmp_path, theme, slides=slides)
    assert r.returncode == 0, r.stdout + r.stderr
    html = out.read_text(encoding='utf-8')
    assert html.count(THREE) == count
    assert html.count('* Copyright 2010-') == count


def test_three_bundles_hold_app_code_only():
    for f in ('themes/stage/world', 'themes/tree/tree-world', 'themes/field/world', 'themes/terrain/world', 'engine/org3d'):
        assert os.path.getsize(os.path.join(ROOT, f + '.bundle.js')) < 60_000, f'{f}: three 가 따로 묶였습니다 — scripts/build_three.sh'


def test_quality_values(tmp_path):
    r, out = deck(tmp_path, 'glass', 'quality: light\n')
    assert r.returncode == 0 and '"quality": "light"' in out.read_text(encoding='utf-8')
    r, _ = deck(tmp_path, 'glass', 'quality: 빠르게\n')
    assert r.returncode != 0 and 'quality' in r.stdout + r.stderr


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('node'), reason='ffmpeg·node 필요')
def test_pptx_video(tmp_path):
    pptx = pytest.importorskip('pptx')
    r, out = deck(tmp_path, 'briefing')
    assert r.returncode == 0, r.stdout + r.stderr
    dest = tmp_path / 'v.pptx'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'export.py'), str(out), '--pptx-video', str(dest), '--fps', '10', '--light'], capture_output=True, text=True)
    if 'Playwright' in r.stderr:
        pytest.skip('Playwright 없음')
    assert r.returncode == 0, r.stdout + r.stderr
    slides = list(pptx.Presentation(str(dest)).slides)
    assert len(slides) == 2 and slides[0].notes_slide.notes_text_frame.text == '첫 메모'
    for s in slides:
        movie, last = s.shapes                      # 아래: 영상, 위: 완성 화면(편집·인쇄에서 보임)
        assert movie.shape_type == pptx.enum.shapes.MSO_SHAPE_TYPE.MEDIA
        t = s._element.findall('.//{*}timing')
        assert len(t) == 1
        assert [x.get('spid') for x in t[0].iter('{*}spTgt')] == [str(movie.shape_id), str(last.shape_id), str(movie.shape_id)]
        ids = [x.get('id') for x in t[0].iter('{*}cTn')]
        assert len(ids) == len(set(ids))
