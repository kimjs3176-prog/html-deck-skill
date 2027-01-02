"""PPTX 움직임판: 장이 배경 층 안에 들어 있는 테마(줌·행성 항해)에서도 카드와 그림이 빠지지 않는다."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / 'plugin' / 'skills' / 'html-deck'
YAML = """title: 부품 점검
slides:
  - {layout: cover, title: 표지}
  - layout: cards
    title: 카드 장
    items:
      - {t: 하나, d: 설명}
      - {t: 둘, d: 설명}
"""


def has_browser():
    r = subprocess.run(['node', '-e', "require('playwright')"], capture_output=True)
    return r.returncode == 0


@pytest.mark.skipif(not has_browser(), reason='브라우저 없음')
@pytest.mark.parametrize('theme', ['zoom', 'voyage', 'ink'])
def test_parts_hold_cards(tmp_path, theme):
    from PIL import Image
    (tmp_path / 'd.yaml').write_text(YAML, encoding='utf-8')
    subprocess.run([sys.executable, str(ROOT / 'scripts' / 'build.py'), str(tmp_path / 'd.yaml'), '--theme', theme, '-o', str(tmp_path / 'd.html')], check=True, capture_output=True)
    subprocess.run(['node', str(ROOT / 'scripts' / 'check.js'), str(tmp_path / 'd.html'), '--only', '2', '--no-contrast', '--shots', str(tmp_path / 's'), '--texts', str(tmp_path / 't.json'),
                    '--bare', str(tmp_path / 'b'), '--parts', str(tmp_path / 'p')], capture_output=True, text=True, timeout=280)
    pics = sorted((tmp_path / 'p').glob('02-*.png'))
    assert pics
    drawn = {p.stem: p_alpha(Image.open(p)) for p in pics}
    cards = [v for k, v in drawn.items() if not k.endswith('-sig')]
    assert max(cards) > .02, drawn            # 카드 모양이 그려졌다
    assert max(cards) < .9, drawn             # 배경까지 딸려 오지 않았다


def p_alpha(im):
    a = im.convert('RGBA').getchannel('A').resize((192, 108))
    return sum(a.histogram()[21:]) / (192 * 108)
