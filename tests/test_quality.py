"""산출물 품질: 값에 충실한 그림 · 자리표시 없는 초안 · 테마를 바꿔도 읽히는 색.  python3 -m pytest tests"""
import os
import re
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402
import draft  # noqa: E402
import tailor  # noqa: E402

EX = os.path.join(ROOT, 'examples')


def read(md, tmp_path):
    p = tmp_path / 'd.md'
    p.write_text(md, encoding='utf-8')
    return draft.read_any(str(p))


def test_funnel_width_is_proportional():
    s = {'items': [{'label': 'a', 'value': '1,200'}, {'label': 'b', 'value': 340}, {'label': 'c', 'value': 85}, {'label': 'd', 'value': 21}]}
    m = build.ig_funnel(s, None)
    assert [float(w) for w in re.findall(r'--w:([\d.]+)%', m)] == [100.0, 28.3, 7.1, 1.8]
    assert m.count('class="fb out"') == 2      # 좁은 단은 값을 막대 옆에


@pytest.mark.parametrize('total,extra,cols', [(3, {}, 3), (10, {}, 5), (7, {}, 4), (10, {'points': ['a']}, 10), (40, {}, 10), (100, {}, 20)])
def test_ratio_columns(total, extra, cols):
    assert f'--cols:{cols}"' in build.ig_ratio(dict({'value': 2, 'total': total}, **extra), None)


def test_draft_leaves_no_placeholders_and_keeps_facts():
    deck, _ = draft.make_deck(draft.read_any(os.path.join(EX, 'draft-sample.md')), 'classic')
    s = deck['slides']
    assert 'who' not in s[0] and 'lead' not in s[-1]
    assert s[-1]['title'] == '기술은 현장에서 쓰일 때 완성됩니다.'
    ratio = next(x for x in s if x.get('type') == 'ratio')
    assert ratio['points'] == ['가뭄 피해가 해마다 늘어 작물 손실이 커지고 있습니다']
    ch = next(x for x in s if x['layout'] == 'chart')['chart']
    assert ch['unit'] == '건' and ch['series'][0]['data'] == [3, 9, 21, 34]


def test_draft_chart_units_only_when_written(tmp_path):
    def chart(hdr, row):
        md = '# 제목\n\n## 성과\n\n□ 실적\n\n| 연도 | ' + ' | '.join(hdr) + ' |\n|---' * 1 + '|---' * len(hdr) + '|\n'
        md += ''.join(f'| {y} | ' + ' | '.join(row) + ' |\n' for y in (2023, 2024))
        deck, _ = draft.make_deck(read(md, tmp_path))
        return next(x for x in deck['slides'] if x['layout'] == 'chart')['chart']
    a = chart(['매출(억원)'], ['1,250.5'])
    assert a['unit'] == '억원' and a['series'][0] == {'name': '매출', 'data': [1250.5, 1250.5]}
    assert chart(['달성률'], ['85%'])['unit'] == '%'
    assert 'unit' not in chart(['실적'], ['12'])
    mixed = chart(['매출(억원)', '건수'], ['3', '4'])
    assert 'unit' not in mixed and mixed['series'][0]['name'] == '매출(억원)'


def test_template_accent_is_refitted_when_theme_changes(tmp_path):
    tpl = tailor.make_template(tailor.profile(draft.read_any(os.path.join(EX, 'draft-sample.md'))), 'launch', '#12B886')
    (tmp_path / 't.yaml').write_text(tailor.dump(tpl, 'x'), encoding='utf-8')
    p = tmp_path / 'd.yaml'
    p.write_text('template: t.yaml\nslides:\n  - {layout: big, title: t}\n', encoding='utf-8')
    for theme in ('launch', 'classic', 'briefing', 'zoom'):
        out = build.build(str(p), str(tmp_path / f'{theme}.html'), theme, warn=lambda m: None)[0]
        ac = re.findall(r'--ac1:(#[0-9A-F]{6})', open(out, encoding='utf-8').read())[-1]
        assert tailor.contrast(ac, tailor.BG[theme]) >= 3, theme
