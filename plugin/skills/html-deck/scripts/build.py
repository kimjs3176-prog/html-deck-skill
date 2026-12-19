#!/usr/bin/env python3
"""원고(deck.yaml) + 사진 → 인터넷 없이 열리는 HTML 발표자료 한 파일.

    python3 scripts/build.py examples/sample.yaml -o out/sample.html
    python3 scripts/build.py deck.yaml --theme space        # 테마만 바꿔 보기
    python3 scripts/build.py --list                          # 테마·레이아웃 목록

원고 형식은 docs/WRITING.md, 레이아웃은 docs/LAYOUTS.md 를 보세요.
"""
import argparse
import base64
import html
import io
import json
import os
import re
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit('PyYAML이 필요합니다: pip install pyyaml')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE, VENDOR, THEMES = (os.path.join(ROOT, d) for d in ('engine', 'vendor', 'themes'))
THEME_NAMES = ['tree', 'stage', 'basic', 'editorial', 'sky', 'flight', 'space']
LAYOUTS = ['cover', 'section', 'question', 'cards', 'steps', 'compare', 'stats', 'chart', 'photos', 'search',
           'network', 'plan', 'quote', 'ending', 'embed']


class DeckError(Exception):
    pass


# ---------------------------------------------------------------- 글자
def rt(s, keep=True):
    """원고 글 → HTML. **굵게**, ==강조(그라디언트)==, 줄바꿈(\\n).
    keep=True 이면 각 줄의 마지막 두 어절을 붙여 '한 단어만 남는 마지막 줄'을 막는다."""
    if s is None:
        return ''
    s = str(s).strip()
    out = []
    for seg in s.split('\n'):
        seg = seg.strip()
        wrap = None
        if keep:
            plain = re.sub(r'(\*\*|==)', '', seg)
            k = seg.rfind(' ')
            if k > 0 and len(plain.split()) >= 3:
                j = seg.rfind(' ', 0, k)
                tail = seg[j + 1:]
                # 마지막 두 어절이 강조 표시(==, **)를 온전히 품으면 줄바꿈 금지 묶음으로, 아니면 붙임 칸(nbsp)으로
                if ('==' in tail or '**' in tail) and tail.count('==') % 2 == 0 and tail.count('**') % 2 == 0:
                    wrap = j + 1
                seg = seg[:k] + '\u00a0' + seg[k + 1:]
        if wrap is not None:
            seg = seg[:wrap] + '\x01' + seg[wrap:] + '\x02'
        seg = html.escape(seg, quote=False)
        seg = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', seg)
        seg = re.sub(r'==(.+?)==', r'<em class="hl">\1</em>', seg)
        seg = seg.replace('\x01', '<span class="nw">').replace('\x02', '</span>')
        out.append(seg)
    return '<br>'.join(out)


def attr(s):
    return html.escape(str(s or ''), quote=True)


def A(kind, step=0, d=None, gap=None):
    """data-a 속성 묶음: 어떤 등장 효과를, 몇 번째 단계에."""
    s = f' data-a="{kind}"'
    if step:
        s += f' data-step="{step}"'
    if d is not None:
        s += f' data-d="{d}"'
    if gap is not None:
        s += f' data-gap="{gap}"'
    return s


# ---------------------------------------------------------------- 아이콘 (선 아이콘, 24x24)
ICONS = {
    'search': '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    'doc': '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    'link': '<path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1"/><path d="M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1"/>',
    'users': '<circle cx="9" cy="8" r="4"/><path d="M2 21a7 7 0 0 1 14 0"/><path d="M16 4a4 4 0 0 1 0 8M22 21a7 7 0 0 0-4-6.3"/>',
    'chart': '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    'bolt': '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    'leaf': '<path d="M5 21c0-9 6-15 16-16-1 10-7 16-16 16z"/><path d="M5 21l8-8"/>',
    'rocket': '<path d="M5 15c-1.5 1.5-2 5-2 5s3.5-.5 5-2"/><path d="M9 15l-3-3c2-6 7-10 15-10 0 8-4 13-10 15z"/><circle cx="15" cy="9" r="2"/>',
    'shield': '<path d="M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z"/><path d="M9 12l2 2 4-4"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    'target': '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    'check': '<circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-6"/>',
    'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    'chat': '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
    'globe': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18"/>',
    'star': '<path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z"/>',
    'money': '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="3"/><path d="M6 10v4M18 10v4"/>',
    'ai': '<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/><path d="M9.5 15l1.5-6 1.5 6M10 13.5h2M15 9v6"/>',
    'farm': '<path d="M3 21V10l9-6 9 6v11"/><path d="M9 21v-6h6v6"/><path d="M3 10h18"/>',
    'patent': '<circle cx="12" cy="9" r="6"/><path d="M9 14.5L7 22l5-3 5 3-2-7.5"/><path d="M10 9h3a1.5 1.5 0 0 0 0-3h-3v6"/>',
    'building': '<rect x="4" y="3" width="16" height="18" rx="1"/><path d="M8 7h2M14 7h2M8 11h2M14 11h2M8 15h2M14 15h2M10 21v-3h4v3"/>',
    'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
}


def icon(name):
    p = ICONS.get(str(name or '').strip())
    return f'<svg viewBox="0 0 24 24">{p}</svg>' if p else ''


# ---------------------------------------------------------------- 사진
def image_data(src, base, warn):
    """사진 → data URL. 회전(EXIF) 바로잡고 긴 변 1600px로 줄여 JPEG로."""
    if not src:
        return None
    if re.match(r'^(https?:)?//', str(src)):
        warn(f'인터넷 주소 사진은 넣지 않습니다(인터넷 없이 열리도록): {src}')
        return None
    p = src if os.path.isabs(src) else os.path.join(base, src)
    if not os.path.exists(p):
        warn(f'사진이 없습니다: {src} — 자리 표시로 둡니다')
        return None
    ext = os.path.splitext(p)[1].lower()
    if ext == '.svg':
        return 'data:image/svg+xml;base64,' + base64.b64encode(open(p, 'rb').read()).decode()
    try:
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(p))
        im.thumbnail((1600, 1600))
        buf = io.BytesIO()
        if im.mode in ('RGBA', 'LA', 'P') and ext == '.png':
            im.save(buf, 'PNG', optimize=True)
            return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
        im.convert('RGB').save(buf, 'JPEG', quality=86, optimize=True)
        return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()
    except ImportError:
        mime = {'.png': 'image/png', '.webp': 'image/webp', '.gif': 'image/gif'}.get(ext, 'image/jpeg')
        return f'data:{mime};base64,' + base64.b64encode(open(p, 'rb').read()).decode()


# ---------------------------------------------------------------- 레이아웃
class Ctx:
    def __init__(self, base, warn):
        self.base, self.warn = base, warn
        self.need = set()
        self.lotties = {}


def head(s, size=None, step=0):
    """장 윗부분: 작은 머리말(kicker)+배지, 제목, 한 줄 설명."""
    out = ''
    if s.get('kicker') or s.get('badge'):
        b = f'<span class="badge deck">{rt(s["badge"], False)}</span>' if s.get('badge') else ''
        out += f'<div class="kicker"{A("left", step)}>{rt(s.get("kicker"), False)}{b}</div>'
    if s.get('title'):
        out += f'<h2 class="title {size or s.get("size", "")}"{A("lines", step)}>{rt(s["title"])}</h2>'
    if s.get('lead'):
        out += f'<p class="lead"{A("up", step)}>{rt(s["lead"])}</p>'
    return out


def bd(x):
    return f'<div class="bd">{x}</div>'


def note(s, step):
    return f'<p class="note"{A("up", step)}>{rt(s["note"])}</p>' if s.get('note') else ''


def L_cover(s, c):
    who = s.get('who') or []
    if isinstance(who, str):
        who = [who]
    w = ''
    if who:
        parts = [f'<b>{rt(who[0], False)}</b>'] + [f'<i></i><span>{rt(x, False)}</span>' for x in who[1:]]
        w = f'<div class="who"{A("up")}>{"".join(parts)}</div>'
    ring = ''
    if s.get('ring'):
        ring = (f'<div class="orb"{A("zoom", 0, .2)}><svg viewBox="0 0 400 400"><defs><linearGradient id="rg" x1="0" y1="0" x2="1" y2="1">'
                '<stop offset="0" stop-color="var(--ac1)"/><stop offset=".55" stop-color="var(--ac2)"/><stop offset="1" stop-color="var(--ac3)"/></linearGradient></defs>'
                '<circle cx="200" cy="200" r="180" fill="none" stroke="url(#rg)" stroke-width="22"/></svg>'
                f'<b class="hl">{rt(s["ring"], False)}</b></div>')
    k = f'<div class="kicker"{A("left")}>{rt(s.get("kicker"), False)}</div>' if s.get('kicker') else ''
    lead = f'<p class="lead"{A("up")}>{rt(s["lead"])}</p>' if s.get('lead') else ''
    return f'{k}<h1 class="title xl"{A("lines")}>{rt(s.get("title"))}</h1>{w}{lead}{ring}'


def L_section(s, c):
    no = f'<div class="no hl"{A("chars")}>{rt(s.get("no"), False)}</div>' if s.get('no') else ''
    k = f'<div class="kicker" style="justify-content:center"{A("fade")}>{rt(s.get("kicker"), False)}</div>' if s.get('kicker') else ''
    lead = f'<p class="lead"{A("up")}>{rt(s["lead"])}</p>' if s.get('lead') else ''
    return f'{k}{no}<h2 class="title l"{A("lines")}>{rt(s.get("title"))}</h2>{lead}'


def L_question(s, c):
    lead = f'<p class="lead"{A("fade")}>{rt(s["lead"])}</p>' if s.get('lead') else ''
    return f'{lead}<h2 class="title"{A("lines", 0, .25)}>{rt(s.get("title"))}</h2>' + note(s, 1)


def card(x, step, kind='up', extra=''):
    ic = icon(x.get('icon'))
    if x.get('lottie'):
        ic = ''
    no = f'<div class="no">{rt(x.get("no"), False)}</div>' if x.get('no') else ''
    return (f'<div class="card deck{" hot" if x.get("hot") else ""}{extra}"{A(kind, step)}>'
            + (f'<div class="ico">{ic}</div>' if ic else '') + no
            + (f'<h3>{rt(x.get("title"))}</h3>' if x.get('title') else '')
            + (f'<p>{rt(x.get("text"))}</p>' if x.get('text') else '') + '</div>')


def L_cards(s, c):
    cs = s.get('cards') or []
    if not 1 <= len(cs) <= 6:
        raise DeckError('cards: 카드는 1~6장')
    body = ''.join(card(x, 1, 'flip') for x in cs)
    cols = 3 if len(cs) == 6 else len(cs)
    return head(s) + bd(f'<div class="cards n{len(cs)}" style="--n:{cols}">{body}</div>') + note(s, 2)


def L_steps(s, c):
    it = s.get('items') or []
    if not 2 <= len(it) <= 6:
        raise DeckError('steps: 항목은 2~6개')
    rail = (f'<svg class="rail" viewBox="0 0 1000 6" preserveAspectRatio="none"{A("draw", 1)}>'
            '<line x1="0" y1="3" x2="1000" y2="3" stroke="var(--line2)" stroke-width="4" vector-effect="non-scaling-stroke"/></svg>')
    body = ''
    for x in it:
        body += (f'<div class="st{" hot" if x.get("hot") else ""}"{A("up", 1)}><i class="dot"></i>'
                 + (f'<div class="when">{rt(x.get("when"), False)}</div>' if x.get('when') else '')
                 + f'<h3>{rt(x.get("title"))}</h3>' + (f'<p>{rt(x.get("text"))}</p>' if x.get('text') else '') + '</div>')
    return head(s) + bd(f'<div class="tline" style="--n:{len(it)}">{rail}{body}</div>') + note(s, 2)


def L_compare(s, c):
    def side(x, cls, step, kind):
        x = x or {}
        items = ''.join(f'<li>{rt(i)}</li>' for i in (x.get('items') or []))
        return (f'<div class="card deck {cls}"{A(kind, step)}><div class="lbl">{rt(x.get("label", ""), False)}</div>'
                + (f'<h3>{rt(x.get("title"))}</h3>' if x.get('title') else '') + (f'<ul>{items}</ul>' if items else '') + '</div>')
    arrow = f'<div class="arrow"{A("draw", 2)}><svg viewBox="0 0 24 24"><path d="M4 12h15M13 6l6 6-6 6"/></svg></div>'
    after = dict(s.get('after') or {})
    return head(s) + bd(f'<div class="compare">{side(s.get("before"), "before", 1, "left")}{arrow}{side(after, "after hot", 3, "right")}</div>') + note(s, 4)


def num_parts(v):
    """'1,234.5' → (1234.5, 소수자리, 쉼표여부). 숫자가 아니면 None."""
    t = str(v).strip()
    m = re.fullmatch(r'-?[\d,]*\.?\d+', t)
    if not m:
        return None
    dec = len(t.split('.')[1]) if '.' in t else 0
    return float(t.replace(',', '')), dec, (',' in t or abs(float(t.replace(',', ''))) >= 10000)


def stat_value(x):
    v = x.get('value', '')
    n = num_parts(v)
    pre = f'<span class="pre">{rt(x["prefix"], False)}</span>' if x.get('prefix') else ''
    unit = f'<small>{rt(x["unit"], False)}</small>' if x.get('unit') else ''
    if n is None:
        L = len(str(v))
        size = '' if L <= 4 else (' m' if L <= 7 else ' s')
        return f'<div class="v{size}"><span class="hl">{pre}{rt(v, False)}</span>{unit}</div>'
    val, dec, sep = n
    return (f'<div class="v">{pre}<span class="hl" data-a="count" data-to="{val}" data-dec="{dec}" data-sep="{1 if sep else 0}">'
            f'{attr(v)}</span>{unit}</div>')


def L_stats(s, c):
    it = s.get('items') or []
    if not 1 <= len(it) <= 4:
        raise DeckError('stats: 숫자는 1~4개')
    body = ''
    for x in it:
        meter = ''
        if x.get('meter') is not None:
            meter = f'<div class="meter"><i data-a="bar" data-v="{max(0, min(1, float(x["meter"])))}" data-step="1"></i></div>'
        body += (f'<div class="numi"{A("up", 1)}>{stat_value(x)}<div class="k">{rt(x.get("label"))}</div>'
                 + (f'<div class="d">{rt(x.get("desc"))}</div>' if x.get('desc') else '') + meter + '</div>')
    # count 는 stat 안쪽이라 같은 단계(1)로
    body = body.replace('data-a="count"', 'data-a="count" data-step="1"')
    return head(s) + bd(f'<div class="nums" style="--n:{len(it)}">{body}</div>') + note(s, 2)


def check_chart(ch):
    if not isinstance(ch, dict) or not ch.get('labels') or not ch.get('series'):
        raise DeckError('chart: labels 와 series 가 필요합니다')
    ch.setdefault('type', 'bar')
    if ch['type'] not in ('bar', 'hbar', 'line', 'donut', 'pie'):
        raise DeckError('chart.type 은 bar · hbar · line · donut · pie')
    for se in ch['series']:
        if len(se.get('data', [])) != len(ch['labels']):
            raise DeckError(f'chart: "{se.get("name", "")}" 값 개수가 labels 와 다릅니다')
        se['data'] = [float(str(v).replace(',', '')) for v in se['data']]
    return ch


def side_list(s, step):
    pts = s.get('points') or []
    if not pts and not s.get('text'):
        return ''
    t = f'<p class="lead"{A("up", step)} style="margin-top:0">{rt(s["text"])}</p>' if s.get('text') else ''
    lis = ''.join(f'<li{A("left", step)}>{rt(p)}</li>' for p in pts)
    return f'<div class="side">{t}<ul>{lis}</ul></div>'


def L_chart(s, c):
    c.need.add('echarts')
    ch = check_chart(dict(s.get('chart') or {}))
    box = f'<div class="chartbox" data-a="chart" data-step="1" data-chart="{attr(json.dumps(ch, ensure_ascii=False))}"></div>'
    side = side_list(s, 2)
    cols = '1fr' if not side else ('1.35fr 1fr' if s.get('side', 'right') == 'right' else '1fr 1.35fr')
    inner = (box + side) if s.get('side', 'right') == 'right' else (side + box)
    return head(s) + bd(f'<div class="split" style="--cols:{cols}">{inner}</div>') + note(s, 3)


def L_photos(s, c):
    ps = s.get('photos') or []
    if not 1 <= len(ps) <= 4:
        raise DeckError('photos: 사진은 1~4장')
    figs = ''
    h = {1: 620, 2: 560, 3: 470, 4: 300}[len(ps)]
    for x in ps:
        x = x if isinstance(x, dict) else {'src': x}
        d = image_data(x.get('src'), c.base, c.warn)
        pos = attr(x.get('focus', 'center'))
        img = f'<img src="{d}" alt="{attr(x.get("caption"))}" style="object-position:{pos}">' if d else f'<div class="ph"><b>사진</b>{attr(os.path.basename(str(x.get("src") or "")))}</div>'
        cap = f'<figcaption>{rt(x.get("caption"), False)}</figcaption>' if x.get('caption') else ''
        figs += f'<figure{A("zoom", 1)}><div class="frame" style="height:{h}px">{img}</div>{cap}</figure>'
    pc = {1: '1fr', 2: '1fr 1fr', 3: '1fr 1fr 1fr', 4: '1fr 1fr'}[len(ps)]
    grid = f'<div class="photos" style="--pcols:{pc}">{figs}</div>'
    side = side_list(s, 2)
    if side:
        return head(s) + bd(f'<div class="split" style="--cols:{"1.5fr 1fr" if len(ps) < 3 else "1.8fr 1fr"}">{grid}{side}</div>') + note(s, 3)
    return head(s) + bd(grid) + note(s, 2)


def L_search(s, c):
    r = s.get('result') or {}
    rows = ''
    for x in r.get('rows') or []:
        bar = x.get('bar')
        tr = f'<div class="track"><i data-a="bar" data-step="2" data-v="{max(0, min(1, float(bar)))}"></i></div>' if bar is not None else '<div></div>'
        rows += f'<div class="row"{A("up", 2)}><span>{rt(x.get("label"), False)}</span><div>{rt(x.get("value"), False)}</div>{tr}</div>'
    res = ''
    if r:
        res = (f'<div class="card deck result hot"{A("up", 2)}><div class="no">{rt(r.get("tag", "검색 결과"), False)}</div>'
               f'<h3>{rt(r.get("title"))}</h3><div class="rows">{rows}</div></div>')
    q = attr(s.get('query', ''))
    bar = (f'<div class="sbar"{A("pop", 1)}><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>'
           f'<span class="q" data-a="type" data-step="1" data-text="{q}">{q}</span></div>')
    return head(s) + bd(f'<div class="search">{bar}{res}</div>') + note(s, 3)


def L_network(s, c):
    c.need.add('d3')
    if not s.get('center') or not s.get('nodes'):
        raise DeckError('network: center 와 nodes 가 필요합니다')
    spec = {'center': str(s['center']), 'nodes': [str(n) for n in s['nodes']], 'links': s.get('links') or []}
    box = f'<div class="graphbox" data-a="graph" data-step="1" data-graph="{attr(json.dumps(spec, ensure_ascii=False))}"></div>'
    side = side_list(s, 2)
    if side:
        return head(s) + bd(f'<div class="split" style="--cols:1.4fr 1fr">{box}{side}</div>') + note(s, 3)
    return head(s) + bd(f'<div class="split" style="--cols:1fr">{box}</div>') + note(s, 2)


def L_plan(s, c):
    it = s.get('items') or []
    if not 1 <= len(it) <= 4:
        raise DeckError('plan: 항목은 1~4개')
    body = ''
    for x in it:
        lis = ''.join(f'<li>{rt(p)}</li>' for p in (x.get('points') or []))
        body += (f'<div class="card deck{" hot" if x.get("hot") else ""}"{A("up", 1)}><div class="no">{rt(x.get("no"), False)}</div>'
                 f'<h3>{rt(x.get("title"))}</h3>' + (f'<ul>{lis}</ul>' if lis else '') + '</div>')
    return head(s) + bd(f'<div class="plan" style="--n:{len(it)}">{body}</div>') + note(s, 2)


def L_quote(s, c):
    cite = f'<cite{A("fade", 1)}>{rt(s["cite"], False)}</cite>' if s.get('cite') else ''
    return f'<blockquote{A("lines")}>{rt(s.get("text") or s.get("title"))}</blockquote>{cite}'


def L_ending(s, c):
    k = f'<div class="kicker"{A("left")}>{rt(s.get("kicker"), False)}</div>' if s.get('kicker') else ''
    lead = f'<p class="lead"{A("up", 1)}>{rt(s["lead"])}</p>' if s.get('lead') else ''
    th = f'<div class="thanks"{A("fade", 2)}>{rt(s["thanks"], False)}</div>' if s.get('thanks') else ''
    fine = f'<p class="fine"{A("fade", 2)}>{rt(s["fine"])}</p>' if s.get('fine') else ''
    return f'{k}<h2 class="title"{A("lines")}>{rt(s.get("title"))}</h2>{lead}{th}{fine}'


def L_embed(s, c):
    if s.get('lottie'):
        c.need.add('lottie')
        p = s['lottie'] if os.path.isabs(s['lottie']) else os.path.join(c.base, s['lottie'])
        if not os.path.exists(p):
            raise DeckError(f'lottie 파일이 없습니다: {s["lottie"]}')
        key = f'l{len(c.lotties)}'
        c.lotties[key] = json.load(open(p, encoding='utf-8'))
        box = f'<div class="embed"{A("lottie", 1)} data-lottie="{key}"></div>'
    elif s.get('spline') or s.get('iframe'):
        url = s.get('spline') or s.get('iframe')
        if not re.match(r'^https://', str(url)):
            raise DeckError('spline / iframe 주소는 https:// 로 시작해야 합니다')
        c.warn(f'{url} 은(는) 인터넷이 있어야 보입니다')
        box = f'<div class="embed"{A("fade", 1)}><iframe src="{attr(url)}" loading="lazy" allow="fullscreen"></iframe></div>'
    else:
        raise DeckError('embed: lottie · spline · iframe 중 하나가 필요합니다')
    side = side_list(s, 2)
    return head(s) + bd(f'<div class="split" style="--cols:{"1.4fr 1fr" if side else "1fr"};height:620px">{box}{side}</div>')


RENDER = {k: globals()['L_' + k] for k in LAYOUTS}


# ---------------------------------------------------------------- 조립
def read(p, mode='r'):
    with open(p, mode, **({} if 'b' in mode else {'encoding': 'utf-8'})) as f:
        return f.read()


def b64(p):
    return base64.b64encode(read(p, 'rb')).decode()


def subset_font(path, text):
    """쓴 글자만 남긴 woff2 (fontTools 있을 때). 없으면 원본."""
    try:
        from fontTools import subset
        from fontTools.ttLib import TTFont
    except ImportError:
        return read(path, 'rb'), False
    chars = set(text) | set('0123456789,.%+-~·()[]/:!?\'" ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz')
    opt = subset.Options()
    opt.flavor = 'woff2'
    opt.layout_features = ['*']
    opt.name_IDs = ['*']
    opt.notdef_outline = True
    opt.variations = None
    f = TTFont(path)
    sub = subset.Subsetter(options=opt)
    sub.populate(text=''.join(chars))
    sub.subset(f)
    buf = io.BytesIO()
    f.flavor = 'woff2'
    f.save(buf)
    return buf.getvalue(), True


def script(code):
    return '<script>' + code.replace('</script', '<\\/script') + '</script>\n'


def fix_keys(x):
    """YAML 1.1은 no·yes·on·off 키를 참/거짓으로 읽는다 → 글자 키로 되돌림."""
    if isinstance(x, dict):
        return {({False: 'no', True: 'yes'}.get(k, k) if isinstance(k, bool) else k): fix_keys(v) for k, v in x.items()}
    if isinstance(x, list):
        return [fix_keys(v) for v in x]
    return x


def build(deck_path, out_path=None, theme=None, warn=print, minimal_font=True):
    base = os.path.dirname(os.path.abspath(deck_path))
    D = fix_keys(yaml.safe_load(read(deck_path)) or {})
    theme = theme or D.get('theme', 'stage')
    if theme not in THEME_NAMES:
        raise DeckError(f'theme 은 {", ".join(THEME_NAMES)} 중 하나')
    T = json.load(open(os.path.join(THEMES, theme, 'theme.json'), encoding='utf-8'))
    slides = D.get('slides') or []
    if not slides:
        raise DeckError('slides 가 비어 있습니다')
    c = Ctx(base, warn)
    c.need.update(T.get('lib', []))
    secs, flow = [], []
    for i, s in enumerate(slides, 1):
        if not isinstance(s, dict):
            raise DeckError(f'{i}장: 항목 형식이 아닙니다')
        lay = s.get('layout')
        if lay not in RENDER:
            raise DeckError(f'{i}장: layout "{lay}" 은 없습니다 ({", ".join(LAYOUTS)})')
        try:
            inner = RENDER[lay](s, c)
        except DeckError as e:
            raise DeckError(f'{i}장({lay}) — {e}')
        title = re.sub(r'(\*\*|==)', '', str(s.get('title') or s.get('text') or s.get('kicker') or lay)).replace('\n', ' ')
        notes = rt(s.get('notes'), False) if s.get('notes') else ''
        secs.append(f'<section class="slide L-{lay}" data-layout="{lay}" data-title="{attr(title[:40])}" data-notes="{attr(notes)}">{inner}</section>')
    # 화면에 쓰인 글자 → 폰트 줄이기
    visible = re.sub(r'<[^>]+>', ' ', ''.join(secs)) + html.unescape(''.join(secs)) + '빠른 이동메모 없음고도속도'
    font, did = subset_font(os.path.join(VENDOR, 'PretendardVariable.woff2'), visible) if minimal_font else (read(os.path.join(VENDOR, 'PretendardVariable.woff2'), 'rb'), False)
    css = read(os.path.join(ENGINE, 'deck.css'))
    css = css.replace('var(--font-pretendard)', 'url(data:font/woff2;base64,' + base64.b64encode(font).decode() + ')')
    css += '\n' + read(os.path.join(THEMES, theme, 'tokens.css'))
    for fnt in T.get('fonts', []):
        fam = 'SerifEmb'
        data = subset_font(os.path.join(THEMES, theme, fnt), visible)[0] if minimal_font else read(os.path.join(THEMES, theme, fnt), 'rb')
        css += f"\n@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{base64.b64encode(data).decode()}) format('woff2');font-weight:700}}"
    if D.get('accent'):
        css += f"\n:root{{--ac1:{D['accent']}}}"
    cfg = {'hold': D.get('hold', .7), 'speed': D.get('speed', 1.1), 'steps': D.get('steps', 'auto'), 'intro': D.get('intro', True)}
    libs = ['gsap.min.js', 'SplitText.min.js', 'ScrollTrigger.min.js', 'lenis.min.js', 'anime.min.js']
    if 'pixi' in c.need:
        libs.append('pixi.min.js')
    if 'echarts' in c.need:
        libs.append('echarts.common.min.js')
    if 'd3' in c.need:
        libs.append('d3.min.js')
    if 'lottie' in c.need:
        libs.append('lottie_light.min.js')
    js = ''.join(script(read(os.path.join(VENDOR, l))) for l in libs)
    js += script('window.DECK=' + json.dumps(cfg) + ';' + ('window.LOTTIE=' + json.dumps(c.lotties) + ';' if c.lotties else ''))
    if T.get('stills'):
        stills = sorted(f for f in os.listdir(os.path.join(THEMES, theme, 'stills')) if f.endswith('.jpg'))
        js += script('window.STILLS=' + json.dumps(['data:image/jpeg;base64,' + b64(os.path.join(THEMES, theme, 'stills', f)) for f in stills]) + ';')
    for f in T.get('data', []):
        js += script(read(os.path.join(THEMES, theme, f)))
    for f in T.get('js', []):
        js += script(read(os.path.join(THEMES, theme, f)))
    js += script(read(os.path.join(THEMES, theme, 'bg.js')))
    if c.need & {'echarts', 'd3'}:
        js += script(read(os.path.join(ENGINE, 'viz.js')))
    js += script(read(os.path.join(ENGINE, 'deck.js')))
    title = html.escape(str(D.get('title') or re.sub(r'(\*\*|==|\n)', ' ', str(slides[0].get('title', '발표')))).strip())
    brand = f'<div id="brand">{rt(D["footer"], False)}</div>' if D.get('footer') else ''
    body = '\n'.join(secs)
    doc = f'''<!doctype html>
<html lang="ko" data-theme="{theme}" data-dark="{T.get('dark', 1)}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="generator" content="html-deck-skill">
<style>{css}</style>
</head>
<body>
<div id="stage">
<div id="bgwrap">{T['canvas']}</div><div id="dim" class="bg-layer"></div>
{body}
<div id="hud">{brand}<div id="pg"></div><div id="bar"><i></i></div><div id="menu"></div><div id="notes"></div></div>
</div>
<script>/* 스크롤·인쇄 모드: 장을 세로 흐름으로 옮김 */(function(){{var q=new URLSearchParams(location.search);if(!q.has('scroll')&&!q.has('print'))return;var f=document.createElement('div');f.id='flow';document.querySelectorAll('#stage .slide').forEach(function(s){{f.appendChild(s)}});document.body.appendChild(f);}})();</script>
{js}</body>
</html>'''
    out_path = out_path or os.path.splitext(deck_path)[0] + '.html'
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(doc)
    return out_path, len(secs), len(doc), did


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('deck', nargs='?', help='원고 파일 (.yaml)')
    ap.add_argument('-o', '--out', help='만들 HTML 경로 (기본: 원고 이름.html)')
    ap.add_argument('--theme', choices=THEME_NAMES, help='원고의 theme 대신 쓸 테마')
    ap.add_argument('--full-font', action='store_true', help='글꼴을 줄이지 않고 통째로 넣기(나중에 글을 고칠 때)')
    ap.add_argument('--list', action='store_true', help='테마·레이아웃 목록')
    a = ap.parse_args()
    if a.list or not a.deck:
        for t in THEME_NAMES:
            m = json.load(open(os.path.join(THEMES, t, 'theme.json'), encoding='utf-8'))
            print(f'  {t:10s} {m["label"]} — {m["desc"]}')
        print('레이아웃:', ', '.join(LAYOUTS))
        return
    warns = []
    try:
        out, n, size, did = build(a.deck, a.out, a.theme, warns.append, not a.full_font)
    except DeckError as e:
        sys.exit(f'원고 오류: {e}')
    for w in warns:
        print('주의:', w)
    print(f'완성: {out} — {n}장, {size / 1024 / 1024:.1f}MB{" (글꼴은 쓴 글자만)" if did else ""}')


if __name__ == '__main__':
    main()
