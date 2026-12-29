"""뜻이 분명한 다른 표기를 이 스킬의 칸 이름으로 맞춘다 (build.py 가 장마다 부른다).

정해진 칸이 이미 있으면 손대지 않는다. 뜻이 갈릴 수 있는 것은 맞추지 않고 build.py 의 알림에 맡긴다.
"""
import re

LAYOUT = {
    'timeline': 'steps', 'process': 'steps', 'roadmap': 'steps', 'flow': 'steps', 'step': 'steps',
    'toc': 'agenda', 'contents': 'agenda', 'kpi': 'stats', 'numbers': 'stats', 'metrics': 'stats', 'stat': 'stats',
    'title': 'cover', 'closing': 'ending', 'thanks': 'ending', 'end': 'ending', 'comparison': 'compare', 'before-after': 'compare',
    'callout': 'callouts', 'annotate': 'callouts', 'annotated': 'callouts', 'hotspots': 'callouts',
    'photo': 'photos', 'image': 'photos', 'images': 'photos', 'gallery': 'photos', 'divider': 'section', 'chapter': 'section',
    'case-study': 'case', 'casestudy': 'case', 'project': 'case', 'before-after': 'case', 'portfolio': 'works', 'projects': 'works', 'work': 'works', 'dashboard': 'bento', 'mosaic': 'bento', 'bento-grid': 'bento', 'manifesto': 'statement', 'paragraph': 'statement', 'clients': 'roster', 'partners': 'roster', 'index': 'roster', 'card': 'cards', 'graph': 'chart',
}
KINDS = ('ratio', 'rings', 'funnel', 'cycle', 'pyramid', 'versus', 'matrix', 'stairs', 'branch', 'lanes', 'parts', 'gantt', 'hierarchy')
# 레이아웃 → {제 칸: 다른 이름들}
FIELD = {
    'cards': {'cards': ('items',)}, 'steps': {'items': ('steps', 'stages', 'cards')}, 'agenda': {'items': ('agenda', 'contents')},
    'stats': {'items': ('stats', 'numbers', 'cards')}, 'plan': {'items': ('plans', 'cards')},
    'table': {'columns': ('headers', 'header', 'head', 'cols')},
    'compare': {'before': ('left',), 'after': ('right',)},
    'quote': {'text': ('quote',), 'cite': ('by', 'author', 'source', 'who'), 'face': ('portrait', 'avatar'), 'role': ('position', 'affiliation')},
    'photos': {'photos': ('images', 'items', 'photo', 'image')},
    'callouts': {'items': ('parts', 'points', 'callouts', 'pins'), 'image': ('src', 'photo')},
    'statement': {'text': ('body', 'lead', 'paragraph')}, 'roster': {'groups': ('items', 'rows', 'sections')},
    'big': {'value': ('number',)}, 'bento': {'items': ('tiles', 'cards', 'boxes')}, 'case': {'items': ('story', 'cards', 'points'), 'src': ('image', 'photo'), 'facts': ('meta', 'info'), 'stats': ('results', 'result')}, 'works': {'items': ('works', 'projects', 'rows', 'cards')},
}
TITLE = {'title': ('name', 'label', 'heading'), 'text': ('desc', 'description', 'body', 'detail')}
LABEL = {'value': ('number', 'num'), 'label': ('title', 'name'), 'desc': ('text', 'description', 'detail')}
ITEM = {'cards': TITLE, 'callouts': TITLE, 'steps': dict(TITLE, when=('date', 'time')), 'agenda': TITLE, 'stats': LABEL, 'plan': {'title': ('name', 'label'), 'points': ('items', 'list')},
        'rings': LABEL, 'funnel': LABEL, 'cycle': TITLE, 'pyramid': TITLE, 'stairs': TITLE, 'parts': TITLE, 'matrix': TITLE,
        'roster': {'name': ('title', 'label', 'group'), 'items': ('names', 'list', 'members')},
        'case': {'title': ('label', 'name'), 'text': ('desc', 'description')},
        'works': {'title': ('name', 'label'), 'text': ('desc', 'description', 'role', 'client'), 'when': ('year', 'date', 'time', 'no'), 'tag': ('kind', 'category', 'type', 'value'), 'src': ('image', 'photo', 'file', 'path')},
        'bento': {'title': ('name', 'label', 'heading'), 'text': ('desc', 'description', 'body', 'detail', 'caption'), 'src': ('image', 'photo', 'file', 'path'), 'points': ('list',), 'cite': ('by', 'author', 'source')}}
CHART = {'column': 'bar', 'columns': 'bar', 'vertical': 'bar', 'horizontal': 'hbar', 'barh': 'hbar', 'area': 'line', 'lines': 'line', 'doughnut': 'donut'}
SHAPE = {
    'callouts': 'image: 사진.jpg · items: [{title: 부분 이름, text: 설명, x: 30, y: 40}, …]',
    'cards': 'cards: [{title: 제목, text: 설명}, …]', 'steps': 'items: [{when: 3월, title: 이름, text: 설명}, …]',
    'stats': 'items: [{value: 42, unit: 명, label: 이름}, …]', 'plan': 'items: [{no: 1, title: 이름, points: [글, 글]}, …]',
    'compare': 'before: {title: 전, items: [글]}, after: {title: 후, items: [글]}', 'table': 'columns: [가, 나], rows: [[1, 2], [3, 4]]',
    'chart': 'chart: {type: bar, labels: [가, 나], series: [{name: 이름, data: [1, 2]}]}', 'photos': 'photos: [{src: 사진.jpg, caption: 설명}]',
    'roster': 'groups: [{name: 공공, items: [이름, 이름]}, …]', 'statement': 'text: 한 문단 · label: 머리말 · facts: [시작: 2019년]',
    'case': 'src: 사진.jpg · facts: [기간: 2026, 역할: 설계] · stats: [{value: 32, unit: "%", label: 결과}] · items: [{title: 문제, text: 글}]', 'agenda': 'items: [가, 나, 다]', 'works': 'items: [{when: 2026, title: 이름, text: 한 일, tag: 분야, src: 사진.jpg}, …]', 'bento': 'items: [{value: 42, unit: 명, title: 이름}, {title: 제목, text: 설명}, {src: 사진.jpg}]', 'network': 'center: 가운데, nodes: [가, 나], links: [[가, 나]]', 'infographic': 'type: rings, items: [{value: 40, label: 이름}, …]',
}


# 인포그래픽 → {묶음 칸: 그 안의 {제 칸: 다른 이름들}}
NAME = {'name': ('label', 'title')}
INNER = {
    'gantt': ({'cols': ('columns', 'months', 'labels'), 'rows': ('items', 'tasks')}, {'rows': dict(NAME, **{'from': ('start',), 'to': ('end',), 'text': ('desc',)})}),
    'lanes': ({'cols': ('columns', 'steps'), 'rows': ('lanes', 'items')}, {'rows': NAME}),
    'versus': ({'left': ('before', 'a'), 'right': ('after', 'b'), 'rows': ('items',)}, {'rows': {'label': ('name', 'title'), 'left': ('before', 'a'), 'right': ('after', 'b')}}),
    'branch': ({'ask': ('question',), 'paths': ('branches', 'items')}, {'paths': {'label': ('name', 'title', 'when'), 'steps': ('items',), 'text': ('desc',)}}),
    'hierarchy': ({'groups': ('children', 'items'), 'top': ('root',)}, {'groups': dict(TITLE, items=('children', 'members'))}),
}


def rename(d, table):
    for want, others in table.items():
        if d.get(want) in (None, '', [], {}):
            k = next((o for o in others if d.get(o) not in (None, '', [], {})), None)
            if k:
                d[want] = d.pop(k)
    return d


def number_text(t):
    """'42명' → {value: 42, unit: 명}. '신규 고객 42명' → 이름표까지."""
    m = re.fullmatch(r'(?:(\D*?[^\d\s+\-−.,])\s*:?\s+)?([+\-−]?[\d,.]*\d)\s*([^\d\s]{0,4})', str(t).strip())
    if not m:
        return None
    return {k: v for k, v in (('value', m.group(2)), ('unit', m.group(3)), ('label', (m.group(1) or '').strip(' :'))) if v}


def item(x, kind):
    table = ITEM[kind]
    numeric = 'value' in table
    if isinstance(x, dict):
        known = set(table) | {o for v in table.values() for o in v} | {'icon', 'no', 'hot', 'more', 'status', 'unit', 'prefix', 'delta', 'trend', 'gauge', 'meter', 'lottie', 'when', 'value', 'chart', 'quote', 'size', 'focus', 'tag'}
        if len(x) == 1 and next(iter(x)) not in known:            # '- 예산: 3억원'
            k, v = next(iter(x.items()))
            if isinstance(v, (dict, list)) or v is None:
                return x
            if kind == 'works':
                return {'when' if re.match(r"['’]?\d", str(k)) else 'title': str(k), 'title' if re.match(r"['’]?\d", str(k)) else 'text': v}
            if kind == 'bento':
                n = number_text(v) or {'text': v}
                if n.get('label'):                             # '접수: 하루 평균 42건'
                    n['text'] = n.pop('label')
                return dict(n, title=str(k))
            return dict(number_text(v) or {'value': v}, label=str(k)) if numeric else {'title': str(k), 'points' if kind == 'plan' else 'text': [str(v)] if kind == 'plan' else v}
        x = rename(x, table)
        if kind == 'bento' and isinstance(x.get('chart'), dict):
            chart(x)
        return x
    if isinstance(x, (list, bool)) or x is None:
        return x
    if numeric:
        return number_text(x) or ({'label': str(x)} if kind == 'funnel' else x)
    return {'title': x}


def cell_number(v):
    """차트 값: '1,200' '30%' '45명' → (숫자 글, 단위)."""
    m = re.fullmatch(r'\s*([+\-−]?[\d,]*\.?\d+)\s*([^\d\s]{0,4})\s*', str(v))
    return (m.group(1).replace(',', '').replace('−', '-').lstrip('+'), m.group(2)) if m and not isinstance(v, bool) else None


def chart(s):
    ch = s.get('chart')
    if not isinstance(ch, dict):
        ch = {k: s.pop(k) for k in ('type', 'labels', 'series', 'data', 'unit', 'values') if k in s}
        if isinstance(s.get('chart'), str):                       # chart: bar
            ch.setdefault('type', s['chart'])
        if not ch.get('labels'):
            s.update(ch)
            return
    ch = s['chart'] = rename(dict(ch), {'labels': ('categories', 'x'), 'data': ('values',), 'stack': ('stacked',), 'highlight': ('focus', 'emphasis')})
    ch['type'] = CHART.get(str(ch.get('type') or 'bar').lower(), ch.get('type') or 'bar')
    how = re.sub(r'[\s_-]', '', str(ch['type'])).lower()             # stacked · stacked-bar · 누적 · 누적 가로 막대
    if re.search(r'stack|누적', how):
        ch['type'], ch['stack'] = 'hbar' if re.search(r'hbar|barh|horizontal|가로', how) else 'bar', True
    se = ch.get('series')
    if not se and isinstance(ch.get('data'), list):
        se = [{'name': str(s.get('title') or ''), 'data': ch.pop('data')}]
    elif isinstance(se, dict):
        se = [{'name': str(k), 'data': v} for k, v in se.items()] if all(isinstance(v, list) for v in se.values()) else [se]
    elif isinstance(se, list) and se and not any(isinstance(x, (dict, list)) for x in se):
        se = [{'name': str(s.get('title') or ''), 'data': se}]
    if isinstance(se, list):
        units, out = set(), []
        for x in se:
            if isinstance(x, dict):
                x = rename(dict(x), {'data': ('values',), 'name': ('label', 'title')})
                got = [cell_number(v) for v in x['data'] if v is not None and str(v).strip() not in ('', '-', '–', '—')] if isinstance(x.get('data'), list) else []
                if got and all(got) and len({u for _, u in got}) == 1:      # 단위가 섞였으면 그대로 두어 알린다
                    units |= {u for _, u in got}
                    x['data'] = [v if v is None or isinstance(v, (int, float)) else (cell_number(v) or [None])[0] for v in x['data']]
            out.append(x)
        ch['series'] = out
        if len(units) == 1 and units != {''} and not ch.get('unit'):
            ch['unit'] = units.pop()


def tidy(s):
    """장 하나를 고친 새 묶음으로 돌려준다."""
    s = dict(s)
    lay = str(s.get('layout') or '').strip().lower().replace('_', '-')
    if lay in KINDS and not s.get('type'):
        s['layout'], s['type'] = 'infographic', lay
    elif s.get('layout') != lay or lay in LAYOUT:
        s['layout'] = LAYOUT.get(lay, lay) or None
    lay = s['layout'] = s.get('layout')
    rename(s, FIELD.get(lay, {}))
    if lay == 'chart':
        chart(s)
    elif lay == 'compare':
        for k in ('before', 'after'):
            v = s.get(k)
            if isinstance(v, list):
                v = {'items': v}
            elif v is not None and not isinstance(v, dict):
                v = {'title': v}
            if isinstance(v, dict):
                v = rename(dict(v), {'items': ('points', 'list'), 'title': ('name', 'heading')})
                if v.get('items') and not isinstance(v['items'], list):
                    v['items'] = [v['items']]
                s[k] = v
    elif lay == 'table':
        rows = s.get('rows')
        if isinstance(rows, list) and rows and all(isinstance(r, dict) for r in rows):
            cols = s['columns'] = s.get('columns') or list(dict.fromkeys(k for r in rows for k in r))
            if all(set(r) <= set(cols) for r in rows):
                s['rows'] = [[r.get(c) for c in cols] for r in rows]
    elif lay == 'case':
        for k in ('facts', 'stats'):
            v = s.get(k)
            v = [{a: b} for a, b in v.items()] if isinstance(v, dict) and k == 'facts' else v if isinstance(v, list) else [v] if v else []
            out = []
            for x in v:
                if isinstance(x, dict) and len(x) == 1 and not set(x) & {'label', 'text', 'value'}:
                    (a, b), = x.items()
                    x = {'label': str(a), 'text': b} if k == 'facts' else dict(number_text(b) or {'value': b}, label=str(a))
                elif isinstance(x, dict):
                    x = rename(dict(x), {'label': ('title', 'name'), **({'text': ('value',)} if k == 'facts' else {})})
                elif k == 'stats':
                    x = number_text(x) or {'value': x}
                else:
                    x = {'label': '', 'text': x}
                out.append(x)
            if out:
                s[k] = out
    elif lay == 'photos' and s.get('photos') is not None:
        ps = s['photos'] if isinstance(s['photos'], list) else [s['photos']]
        s['photos'] = [rename(dict(p), {'src': ('image', 'photo', 'file', 'url', 'path'), 'caption': ('title', 'text', 'label')}) if isinstance(p, dict) else p for p in ps]
    kind = s.get('type') if lay == 'infographic' else lay
    if lay == 'infographic' and kind in INNER:
        top, inner = INNER[kind]
        rename(s, top)
        for key, table in inner.items():
            if isinstance(s.get(key), list):
                s[key] = [rename(dict(x), table) if isinstance(x, dict) else x for x in s[key]]
        if kind == 'versus':
            for k in ('left', 'right'):
                if isinstance(s.get(k), dict):
                    s[k] = rename(dict(s[k]), NAME)
                elif s.get(k) not in (None, ''):
                    s[k] = {'name': str(s[k])}
    if kind in ITEM:
        key = 'cards' if lay == 'cards' else 'items'
        v = s.get(key)
        if isinstance(v, (str, int, float)) and not isinstance(v, bool):
            v = [v]
        if isinstance(v, list):
            s[key] = [item(dict(x) if isinstance(x, dict) else x, kind) for x in v]
    return s
