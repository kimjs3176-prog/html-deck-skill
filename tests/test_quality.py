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
        x = next(x for x in deck['slides'] if x['layout'] in ('chart', 'infographic'))
        return x.get('chart') or x
    a = chart(['매출(억원)'], ['1,250.5'])
    assert a['unit'] == '억원' and a['series'][0] == {'name': '매출', 'data': [1250.5, 1250.5]}
    assert chart(['달성률'], ['85%'])['unit'] == '%'
    assert 'unit' not in chart(['실적'], ['12'])
    mixed = chart(['매출(억원)', '건수'], ['3', '4'])
    assert mixed['type'] == 'versus' and [(r['label'], r['unit']) for r in mixed['rows']] == [('매출', '억원'), ('건수', '건')]      # 단위가 다르면 한 축에 그리지 않는다


def test_template_accent_is_refitted_when_theme_changes(tmp_path):
    tpl = tailor.make_template(tailor.profile(draft.read_any(os.path.join(EX, 'draft-sample.md'))), 'launch', '#12B886')
    (tmp_path / 't.yaml').write_text(tailor.dump(tpl, 'x'), encoding='utf-8')
    p = tmp_path / 'd.yaml'
    p.write_text('template: t.yaml\nslides:\n  - {layout: big, title: t}\n', encoding='utf-8')
    for theme in ('launch', 'classic', 'briefing', 'zoom'):
        out = build.build(str(p), str(tmp_path / f'{theme}.html'), theme, warn=lambda m: None)[0]
        ac = re.findall(r'--ac1:(#[0-9A-F]{6})', open(out, encoding='utf-8').read())[-1]
        assert tailor.contrast(ac, tailor.BG[theme]) >= 3, theme


def test_tailor_matches_theme_json_metadata():
    import json
    for theme in build.THEME_NAMES:
        with open(os.path.join(ROOT, 'themes', theme, 'theme.json'), encoding='utf-8') as f:
            meta = json.load(f)
        assert tailor.HOVER.get(theme, 'full') == meta['hover'], theme
        assert (1 if theme in tailor.DARK else 0) == meta['dark'], theme


def test_draft_edge_cases(tmp_path):
    md = (
        '# 문서 제목\n\n'
        '머리말 본문\n\n'
        '|  |  |\n|---|---|\n|  |  |\n\n'
        '## 첫째\n\n| 항목 |\n|---|\n| 하나 |\n\n'
        '## 둘째\n\n- 가\n- 나\n\n'
        '## 셋째\n\n- 다\n- 라\n'
    )
    deck, _ = draft.make_deck(read(md, tmp_path), 'classic')
    assert [s['items'] for s in deck['slides'] if s['layout'] == 'agenda'] == [['첫째', '둘째', '셋째']]
    # 생성된 YAML 이 build.py 에서 오류 없이 빌드되어야 함
    y = tmp_path / 'edge.yaml'
    y.write_text(draft.dump_yaml(deck, [], 'edge.md'), encoding='utf-8')
    build.build(str(y), str(tmp_path / 'edge.html'), warn=lambda m: None)


def test_build_validation_and_unique_svg_ids(tmp_path):
    p = tmp_path / 'v.yaml'
    for bad in (
        'slides:\n  - {layout: agenda, items: [a, b], current: nope}\n',
        'slides:\n  - {layout: stats, items: [{value: 1, label: a, meter: bad}]}\n',
        'slides:\n  - {layout: chart, chart: {labels: [a], series: [{name: s, data: [bad]}]}}\n',
        'slides:\n  - {layout: network, center: A, nodes: [B], links: [[A, MISSING]]}\n',
    ):
        p.write_text(bad, encoding='utf-8')
        with pytest.raises(build.DeckError):
            build.build(str(p), str(tmp_path / 'x.html'), warn=lambda m: None)

    p.write_text(
        'footer: 궯\n'
        'slides:\n'
        '  - {layout: cover, title: 표지1, ring: A}\n'
        '  - {layout: cover, title: 표지2, ring: B}\n'
        '  - {layout: infographic, type: cycle, items: [a, b, c]}\n'
        '  - {layout: infographic, type: cycle, items: [d, e, f]}\n',
        encoding='utf-8',
    )
    out = build.build(str(p), str(tmp_path / 'u.html'), 'classic', warn=lambda m: None)[0]
    html = open(out, encoding='utf-8').read()
    rg_ids = re.findall(r'linearGradient id="(rg\d+)"', html)
    ah_ids = re.findall(r'marker id="(ah\d+)"', html)
    assert len(rg_ids) == 2 and len(set(rg_ids)) == 2
    assert len(ah_ids) == 2 and len(set(ah_ids)) == 2
    assert all(f'url(#{i})' in html for i in rg_ids + ah_ids)
    # footer 전용 글자가 폰트 서브셋에 포함되는지 확인
    import base64
    import io
    from fontTools.ttLib import TTFont
    m = re.search(r'data:font/woff2;base64,([A-Za-z0-9+/=]+)', html)
    assert m
    font = TTFont(io.BytesIO(base64.b64decode(m.group(1))))
    assert ord('궯') in font.getBestCmap()

