"""긴 글을 넣어도 제목·큰 숫자·표가 제자리에 맞는지.  python3 -m pytest tests"""
import json
import os
import shutil
import subprocess
import sys

import pytest
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'plugin', 'skills', 'html-deck', 'scripts'))
import build  # noqa: E402

LONG = '처리 기간을 줄이고 신청 창구를 하나로 모아 주민이 한 번만 방문하게'
DECK = {'slides': [
    {'layout': 'cover', 'title': LONG + ' 하는 사업 추진계획(안)', 'who': ['홍길동', '기획팀'], 'lead': LONG, 'en': 'Service Improvement Plan'},
    {'layout': 'table', 'title': LONG, 'columns': ['사업명', '부서', '예산(백만원)', '비고'],
     'rows': [[f'{i}번째 창구 통합 사업', '기획팀', '1,234', '신규 과제'] for i in range(8)]},
    {'layout': 'stats', 'title': LONG, 'items': [{'value': '1,234,567', 'unit': '백만원', 'label': '총사업비'}] * 4},
]}


def test_long_text_fits(tmp_path):
    if not shutil.which('node') or subprocess.run(['node', '-e', "require('fs').accessSync(require('playwright').chromium.executablePath())"], capture_output=True).returncode:
        pytest.skip('node·Playwright 없음')
    y = tmp_path / 'd.yaml'
    y.write_text(yaml.safe_dump(DECK, allow_unicode=True), encoding='utf-8')
    themes = ['classic', 'briefing', 'route', 'keynote']
    files = [build.build(str(y), str(tmp_path / f'{t}.html'), t, warn=lambda m: None)[0] for t in themes]
    r = subprocess.run(['node', os.path.join(HERE, 'fit.js'), *files], capture_output=True, text=True, timeout=110)
    assert r.returncode == 0, r.stderr[-800:]
    for t, got in zip(themes, json.loads(r.stdout)):
        assert got == {'cover': True, 'titleLines': 1, 'table': True, 'nums': True}, t
