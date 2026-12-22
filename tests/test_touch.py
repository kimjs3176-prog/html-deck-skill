"""휴대전화에서 열었을 때: 화면 맞춤 · 밀어 넘기기 · 쪽 번호로 목록 열기.  python3 -m pytest tests"""
import json
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'plugin', 'skills', 'html-deck', 'scripts'))
import build  # noqa: E402


def test_phone(tmp_path):
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    y = tmp_path / 'd.yaml'
    y.write_text('slides:\n  - {layout: cover, title: 표지}\n  - {layout: cards, title: 카드, cards: [{title: 하나, icon: leaf}, {title: 둘}]}\n  - {layout: big, title: 끝}\n', encoding='utf-8')
    themes = ['classic', 'zoom', 'route']
    files = [build.build(str(y), str(tmp_path / f'{t}.html'), t, warn=lambda m: None)[0] for t in themes]
    r = subprocess.run(['node', os.path.join(HERE, 'touch.js'), *files], capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr[-800:]
    for t, got in zip(themes, json.loads(r.stdout)):
        assert got == {'fits': True, 'left': 1, 'right': 0, 'menu': True, 'black': True, 'live': '2 / 3 카드', 'img': False, 'errors': []}, t


def test_minutes_is_checked(tmp_path):
    y = tmp_path / 'm.yaml'
    y.write_text('minutes: 15\nslides:\n  - {layout: big, title: 가}\n', encoding='utf-8')
    assert '"minutes": 15' in open(build.build(str(y), str(tmp_path / 'm.html'), warn=lambda m: None)[0], encoding='utf-8').read()
    for bad in ('0', '십오'):
        y.write_text(f'minutes: {bad}\nslides:\n  - {{layout: big, title: 가}}\n', encoding='utf-8')
        with pytest.raises(build.DeckError, match='minutes'):
            build.build(str(y), str(tmp_path / 'm.html'), warn=lambda m: None)
