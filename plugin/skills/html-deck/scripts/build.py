#!/usr/bin/env python3
"""원고(deck.yaml) + 사진 → 인터넷 없이 열리는 HTML 발표자료 한 파일.

    python3 scripts/build.py examples/sample.yaml -o out/sample.html
    python3 scripts/build.py deck.yaml --theme keynote      # 테마만 바꿔 보기
    python3 scripts/build.py --list                          # 테마·레이아웃 목록

원고 형식은 references/WRITING.md, 구성·레이아웃은 references/STRUCTURE.md 를 보세요.
"""
import argparse
import base64
import difflib
import functools
import hashlib
import math
import html
import io
import json
import os
import re
import sys
import tempfile
from decimal import Decimal, InvalidOperation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import deckyaml
    import forgive
    import proof
    import year_data
except ImportError:  # pragma: no cover
    sys.exit('PyYAML이 필요합니다: pip install pyyaml')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE, VENDOR, THEMES = (os.path.join(ROOT, d) for d in ('engine', 'vendor', 'themes'))
THEME_NAMES = ['minimal', 'stage', 'keynote', 'launch', 'glass', 'zoom', 'classic', 'briefing', 'grid', 'data', 'editorial', 'tree', 'treelite', 'field', 'terrain', 'spaces', 'smartfarm', 'paper', 'showroom', 'city', 'ink', 'deep', 'cave', 'clockwork', 'leaf', 'meadow', 'orbit', 'voyage', 'breeze', 'motion', 'maker', 'route', 'poster', 'basic']
HOVER = ('off', 'light', 'full')
LAYOUTS = ['cover', 'section', 'question', 'big', 'agenda', 'cards', 'steps', 'compare', 'stats', 'chart', 'table',
           'infographic', 'statement', 'bento', 'works', 'case', 'roster', 'photos', 'screen', 'callouts', 'spotlight', 'search', 'network', 'plan', 'quote', 'ending', 'embed', 'org']


class DeckError(Exception):
    pass


# ---------------------------------------------------------------- 글자
def plain_text(s):
    """글 자리에 온 값 → 글. '- 예산: 3억' 은 YAML 이 묶음으로 읽으므로 도로 이어 붙이고, 글로 볼 수 없는 값은 알린다."""
    if isinstance(s, dict) and len(s) == 1:
        k = next(iter(s.keys()))
        if not isinstance(s.get(k), (dict, list, bool)):
            return f'{k}: {s.get(k)}' if s.get(k) is not None else f'{k}:'
    if isinstance(s, (dict, list)):
        raise DeckError(f'글이 올 자리에 {"묶음" if isinstance(s, dict) else "목록"}이 있습니다: {str(s)[:60]}')
    if isinstance(s, bool):
        raise DeckError('글이 올 자리에 yes·no·on·off·true·false 가 있습니다. 화면에 낼 글이면 따옴표로 감싸세요. 예: "yes"')
    return str(s)


PILL = re.compile(r'\(\((.+?)\)\)')
PICT = re.compile(r'(.+?\.(?:jpe?g|png|webp|gif|svg))(?:\s+(.+))?$', re.I)


def _pill(m):
    """((아이콘 글)) → 문장 속 색 알약. 첫 낱말이 아이콘 이름이면 아이콘을 앞에 단다."""
    pic = PICT.match(m.group(1).strip().replace('\u00a0', ' '))
    if pic:                                    # ((사진.jpg 설명)) → 문장 속 작은 사진. 파일은 inline_pics 가 넣는다
        alt = re.sub(r'<[^>]+>', '', pic.group(2) or '').replace('"', '&quot;')
        return f'<span class="nw"><span class="tok pic"><img data-pic="{pic.group(1).replace(chr(34), "&quot;")}" alt="{alt}"></span>{m.group(2)}</span>'
    a, _, b = m.group(1).strip().replace('\u00a0', ' ').partition(' ')
    ico = b and (a in ICONS or a.lower() in ICONS or a.lower() in ICON_AKA)
    txt = (b if ico else m.group(1)).strip().replace(' ', '\u00a0')
    return f'<span class="nw"><span class="tok">{icon(a) if ico else ""}<b>{txt}</b></span>{m.group(2)}</span>'


def unmark(s, br=''):
    """화면 표시용 기호(**굵게** ==강조== ((알약)) 줄바꿈)를 뺀 글."""
    s = PILL.sub(lambda m: re.sub(r'<svg.*?</svg>|<[^>]+>', '', _pill(re.match(r'\(\((.+?)\)\)()', m.group(0)))).replace('\u00a0', ' '), str(s or ''))
    return re.sub(r'(?<=\S) {2,}(?=\S)', ' ', re.sub(r'\*\*|==', '', s)).strip(' ').replace('\n', br)


def rt(s, keep=True):
    """원고 글 → HTML. **굵게**, ==강조(그라디언트)==, 줄바꿈(\\n).
    keep=True 이면 각 줄의 마지막 두 어절을 붙여 '한 단어만 남는 마지막 줄'을 막는다."""
    if s is None:
        return ''
    s = plain_text(s).strip()
    out = []
    for seg in s.split('\n'):
        seg = seg.strip()
        wrap = None
        if keep:
            # '6월 1일' '오전 8시' 가 줄 끝에서 갈라지지 않게
            seg = re.sub(r'(\d월|오전|오후|제) (?=\d)', '\\1\u00a0', seg)
            # 따옴표로 묶은 짧은 이름('함께 걷는 골목')도 한 덩어리로
            seg = re.sub(r"(?<![\w가-힣])(['‘“「『\"])([^'’”」』\"=*]{2,12})(['’”」』\"])", lambda m: m.group(1) + m.group(2).replace(' ', '\u00a0') + m.group(3), seg)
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
        seg = re.sub(PILL.pattern + r'([가-힣]{0,4}[.,!?]?)', _pill, seg)
        # '교육(2시간)을' 도 닫는 괄호와 '을' 사이에서 잘린다 → 보이지 않는 이음표
        seg = re.sub(r'(?<=[)）\]”’」』])(?=[가-힣])', '\u2060', seg) if keep else seg
        # 브라우저는 '1%도' 를 '1%' 와 '도' 사이에서 자른다
        seg = re.sub(r'(?<![\w.,>])([\d.,]+[%℃][가-힣]{1,4})(?![가-힣])', r'<span class="nw">\1</span>', seg) if keep else seg
        seg = seg.replace('\x01', '<span class="nw">').replace('\x02', '</span>')
        out.append(seg)
    return '<br>'.join(out)


def whole(s, keep=False):
    """flex 칸에 바로 들어가는 글: 하나로 감싼다. 감싸지 않으면 ==강조== 앞뒤가 따로 놓여 글이 쪼개진다."""
    t = rt(s, keep)
    return f'<span>{t}</span>' if '<' in t else t


def attr(s):
    return html.escape(str(s or ''), quote=True)


def A(kind, step=0, d=None, gap=None, fx=None):
    """data-a 속성 묶음: 어떤 등장 효과를, 몇 번째 단계에."""
    s = f' data-a="{kind}"'
    if step:
        s += f' data-step="{step}"'
    if d is not None:
        s += f' data-d="{d}"'
    if gap is not None:
        s += f' data-gap="{gap}"'
    if fx:                                     # 그 그림에만 맞는 움직임(flow·stair·drop). 엔진이 모르면 kind 로 등장
        s += f' data-fx="{fx}"'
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
    'drop': '<path d="M12 3c-3 4.5-6.5 8-6.5 11.8a6.5 6.5 0 0 0 13 0C18.5 11 15 7.5 12 3z"/><path d="M9 15a3 3 0 0 0 3 3"/>',
    'sun': '<circle cx="12" cy="12" r="4"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/>',
    'cloud': '<path d="M7 18.5a4.5 4.5 0 0 1-.6-8.96A6 6 0 0 1 18 11a3.8 3.8 0 0 1-.5 7.5z"/>',
    'temp': '<path d="M14 14.5V5a2.5 2.5 0 0 0-5 0v9.5a4.5 4.5 0 1 0 5 0z"/><path d="M11.5 9v8M17.5 6H20M17.5 10H20"/>',
    'calendar': '<rect x="3.5" y="5" width="17" height="16" rx="2"/><path d="M3.5 10h17M8 2.5V7M16 2.5V7M8 14h2M14 14h2M8 17.5h2"/>',
    'phone': '<path d="M5 3h3.5l2 5-2.5 1.8a12 12 0 0 0 6.2 6.2L16 13.5l5 2V19a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z"/>',
    'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 7l8.5 6 8.5-6"/>',
    'book': '<path d="M12 6.5C10 4.7 7 4 3 4v14c4 0 7 .7 9 2.5 2-1.8 5-2.5 9-2.5V4c-4 0-7 .7-9 2.5zM12 6.5v14"/>',
    'truck': '<path d="M2 6h12v11H2zM14 10h4.5l3.5 3.5V17h-8z"/><circle cx="6.5" cy="18" r="2"/><circle cx="17.5" cy="18" r="2"/>',
    'heart': '<path d="M12 20.5C6 16 3 12.8 3 9a4.7 4.7 0 0 1 9-2 4.7 4.7 0 0 1 9 2c0 3.8-3 7-9 11.5z"/>',
    'pin': '<path d="M12 21.5c-4.5-5-7-8.5-7-12a7 7 0 0 1 14 0c0 3.5-2.5 7-7 12z"/><circle cx="12" cy="9.5" r="2.5"/>',
    'home': '<path d="M3 11.5L12 4l9 7.5"/><path d="M5.5 9.5V20h13V9.5M10 20v-6h4v6"/>',
    'camera': '<path d="M3 8h4l1.5-3h7L17 8h4v11H3z"/><circle cx="12" cy="13" r="3.5"/>',
    'lock': '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7.5a4 4 0 0 1 8 0V11M12 15v2.5"/>',
    'warn': '<path d="M12 3.5L2.5 20h19z"/><path d="M12 10v4.5M12 17.3v.2"/>',
    'bell': '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l2 2H4z"/><path d="M10 21.5h4M12 5V2.5"/>',
    'tool': '<path d="M20.5 6.5l-3.5 3.5-3-3 3.5-3.5a5.5 5.5 0 0 0-7 7L3.5 17.5a2.1 2.1 0 0 0 3 3l7-7a5.5 5.5 0 0 0 7-7z"/>',
    'food': '<path d="M3 12h18a9 9 0 0 1-6 8.5H9A9 9 0 0 1 3 12z"/><path d="M8 8.5c0-1.5 1.5-1.5 1.5-3M13 8.5c0-1.5 1.5-1.5 1.5-3"/>',
    'edit': '<path d="M4 20l1-4.5L16.5 4a2.1 2.1 0 0 1 3 3L8 18.5z"/><path d="M14.5 6l3 3M13 20.5h7"/>',
    'mic': '<rect x="9" y="2.5" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5v4M8.5 21.5h7"/>',
    'gift': '<path d="M4 11.5h16V21H4zM3 7.5h18v4H3zM12 7.5V21"/><path d="M12 7.5C8 7.5 7 3 9.5 3S12 7.5 12 7.5s0-4.5 2.5-4.5S16 7.5 12 7.5z"/>',
    'flag': '<path d="M5 22V3.5h13l-2.5 4.5 2.5 4.5H5"/>',
    'cycle': '<path d="M20 11a8 8 0 0 0-14.3-4L4 9M4 4v5h5M4 13a8 8 0 0 0 14.3 4L20 15M20 20v-5h-5"/>',
    'box': '<path d="M12 2.5l9 4.7v9.6l-9 4.7-9-4.7V7.2zM3.3 7.3L12 12l8.7-4.7M12 12v9.3"/>',
}
# 흔히 떠올리는 다른 이름
ICON_AKA = {a: k for k, v in {
    'drop': 'water rain 물 비', 'sun': 'light weather 해 햇빛', 'temp': 'thermometer temperature 온도', 'calendar': 'date schedule 달력 날짜 일정', 'phone': 'call tel 전화', 'mail': 'email letter 메일 편지',
    'book': 'education study learn school 책 교육', 'truck': 'delivery shipping car transport 배송 트럭', 'heart': 'health love care 건강 하트', 'pin': 'map location place marker 장소 지도 위치', 'home': 'house 집',
    'camera': 'photo image picture 사진', 'lock': 'security password 보안 잠금', 'warn': 'warning alert danger error 주의 경고 위험', 'bell': 'alarm notification notice 알림 종', 'tool': 'wrench repair fix build 수리 공구',
    'food': 'meal rice restaurant 음식 밥', 'edit': 'pencil pen write 연필 글', 'mic': 'voice speech 마이크', 'gift': 'present reward 선물', 'flag': 'goal milestone 깃발', 'cycle': 'refresh repeat recycle sync loop 순환 반복',
    'box': 'package product 상자 제품', 'users': 'people person team group user 사람 팀', 'chart': 'graph stats data analytics 그래프 통계', 'doc': 'document file paper report note 문서', 'gear': 'settings setting system cog 설정 톱니',
    'bolt': 'energy power electric lightning fast 전기 번개', 'leaf': 'plant eco nature green crop tree 잎 식물', 'money': 'cost price budget finance won coin 돈 비용', 'search': 'find magnifier zoom 검색 돋보기', 'clock': 'time hour timer 시간 시계',
    'chat': 'talk message comment 대화 말', 'globe': 'world global internet web earth 세계 지구', 'link': 'connect connection chain network 연결', 'check': 'ok done complete success 완료 확인', 'target': 'aim focus 목표 과녁', 'star': 'best favorite 별',
    'rocket': 'launch start growth 로켓 출시', 'shield': 'safe safety protect 안전 방패', 'ai': 'robot brain chip 인공지능', 'farm': 'barn field 농장', 'building': 'office company organization 건물 회사', 'patent': 'award medal certificate 특허 상장', 'cloud': '구름'}.items() for a in v.split()}
# 인포그래픽 픽토그램(채운 도형, 24x24)
PICTO = {
    'person': '<circle cx="12" cy="5.2" r="3.6"/><path d="M5.5 23v-9.2A4.8 4.8 0 0 1 10.3 9h3.4a4.8 4.8 0 0 1 4.8 4.8V23z"/>',
    'house': '<path d="M12 2.5 2 11h3v11h5.5v-6.5h3V22H19V11h3z"/>',
    'tree': '<path d="M12 1.5 4 13h4l-4 5.5h6.5V23h3v-4.5H20L16 13h4z"/>',
    'box': '<path d="M12 1.5 2.5 6.5v11L12 22.5l9.5-5v-11zM12 4l6.6 3.4L12 10.8 5.4 7.4z"/>',
    'drop': '<path d="M12 1.5C9 6.5 4.5 11 4.5 15.5a7.5 7.5 0 0 0 15 0C19.5 11 15 6.5 12 1.5z"/>',
    'bolt': '<path d="M13.5 1 3.5 14h7l-1.5 9 11-13.5h-7z"/>',
    'star': '<path d="M12 1.8l3.2 6.6 7.2 1-5.2 5.1 1.3 7.2L12 18.3l-6.5 3.4 1.3-7.2L1.6 9.4l7.2-1z"/>',
    'car': '<path d="M5 6.5h14l3 6.5v6.5h-3a2.5 2.5 0 0 1-5 0h-4a2.5 2.5 0 0 1-5 0H2V13zM6.4 8.5 4.8 12h14.4l-1.6-3.5z"/>',
}


def more(x):
    """마우스를 올리면 보이는 풀이(more:). 발표 화면에는 안 보이므로 꼭 필요한 말은 넣지 않는다."""
    if not isinstance(x, dict) or not x.get('more'):
        return '', ''
    return ' has-more', f'<i class="mdot"></i><div class="more">{rt(x["more"], False)}</div>'


NO_ICON = set()      # 원고가 부른, 없는 아이콘


def icon(name):
    name = str(name or '').strip()
    p = ICONS.get(name) or ICONS.get(ICON_AKA.get(name.lower().rstrip('s')) or ICON_AKA.get(name.lower()) or name.lower())
    if name and not p:
        NO_ICON.add(name)
        p = ICONS['star']                         # 비우면 그 칸만 줄이 어긋난다
    return f'<svg viewBox="0 0 24 24">{p}</svg>' if p else ''


# ---------------------------------------------------------------- 사진
def image_data(src, base, warn, trim=False, side=1600):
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
        return 'data:image/svg+xml;base64,' + base64.b64encode(read(p, 'rb')).decode()
    try:
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(p))
        im.thumbnail((side, side))
        buf = io.BytesIO()
        if trim and im.mode in ('RGBA', 'LA'):                      # 둘레의 투명한 여백을 잘라 자리를 정확히 잡는다
            im = im.crop(im.getchannel('A').getbbox())
        if im.mode in ('RGBA', 'LA', 'P') and ext == '.png':
            im.save(buf, 'PNG', optimize=True)
            return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
        im.convert('RGB').save(buf, 'JPEG', quality=86, optimize=True)
        return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()
    except ImportError:
        mime = {'.png': 'image/png', '.webp': 'image/webp', '.gif': 'image/gif'}.get(ext, 'image/jpeg')
        return f'data:{mime};base64,' + base64.b64encode(read(p, 'rb')).decode()


def inline_pics(h, c):
    """문장 속 사진 자리(data-pic)에 파일을 넣는다. 없는 사진은 자리째 뺀다(문장은 그대로 읽힌다)."""
    def put(m):
        d = image_data(html.unescape(m.group(1)), c.base, c.warn, side=520)
        return f'<span class="tok pic"><img src="{d}" alt="{m.group(2)}"></span>' if d else ''
    return re.sub(r'<span class="tok pic"><img data-pic="([^"]*)" alt="([^"]*)"></span>', put, h)


# ---------------------------------------------------------------- 레이아웃
class Ctx:
    def __init__(self, base, warn):
        self.base, self.warn = base, warn
        self.need = set()
        self.lotties = {}
        self.uid = 0

    def next_id(self, prefix):
        self.uid += 1
        return f'{prefix}{self.uid}'


def _parse_int(v, default, msg):
    if v in (None, ''):
        return default
    try:
        return int(v)
    except (TypeError, ValueError):
        raise DeckError(msg)


def _parse_float(v, msg):
    try:
        val = float(str(v).replace(',', ''))
    except (TypeError, ValueError):
        raise DeckError(msg)
    if not math.isfinite(val):
        raise DeckError(msg)
    return val


def head(s, size=None, step=0):
    """장 윗부분: 작은 머리말(kicker)+배지, 제목, 한 줄 설명."""
    out = ''
    if s.get('kicker') or s.get('badge'):
        b = f'<span class="badge deck">{rt(s["badge"], False)}</span>' if s.get('badge') else ''
        out += f'<div class="kicker"{A("left", step)}>{whole(s.get("kicker"))}{b}</div>'
    if s.get('title'):
        tail = f'<br><span class="ttl2">{rt(s["tail"])}</span>' if s.get('tail') else ''
        out += f'<h2 class="title {size or s.get("size", "")}"{A("lines", step)}>{rt(s["title"])}{tail}</h2>'
    if s.get('lead'):
        out += f'<p class="lead"{A("up", step)}>{rt(s["lead"])}</p>'
    return out


def bd(x):
    return f'<div class="bd">{x}</div>'


def note(s, step):
    return f'<p class="note"{A("up", step)}>{rt(s["note"])}</p>' if s.get('note') else ''


# 표지 짜임(배치)과 제목이 등장하는 방식. 기본은 테마의 theme.json "cover": {"layout", "motion", "fixed"} 가 정한다.
COVERS = ('side', 'center', 'floor', 'cross', 'column', 'frame')
COVER_MOTIONS = ('lines', 'focus', 'gather', 'words', 'cross', 'wipe', 'scan')


def cover_plan(s, spec, theme, warn, i):
    """이 표지에 쓸 (짜임, 등장 방식). fixed 테마는 배경 그림이 제자리를 가지므로 짜임을 바꾸지 않는다."""
    base, motion = spec.get('layout', 'side'), s.get('cover_motion') or spec.get('motion', 'lines')
    lay = s.get('cover') or base
    if lay not in COVERS:
        raise DeckError(f'cover 는 {", ".join(COVERS)} 중 하나')
    if motion not in COVER_MOTIONS:
        raise DeckError(f'cover_motion 은 {", ".join(COVER_MOTIONS)} 중 하나')
    if spec.get('fixed') and lay != base:
        warn(f'{i}장: {theme} 테마는 표지 그림의 자리가 정해져 있어 cover: {lay} 를 쓰지 않았습니다')
        lay = base
    if lay != 'center' and (s.get('photo') or s.get('front') or s.get('wide')):
        lay = 'side'                                    # 사진·인물은 왼쪽 글을 전제로 어둡게 깔린다
    if lay == 'cross' and not re.search(r'\S\s*\n\s*\S', plain_text(s.get('title') or '')):
        lay = 'floor'                                   # 엇갈릴 둘째 줄이 없다
    if motion == 'cross' and lay != 'cross':
        motion = 'wipe'
    return lay, motion


def orb(text, c, full=False):
    """표지의 고리. full = 마무리 장에서 속이 채워져 돌아온 모습."""
    gid = c.next_id('rg') if c else 'rg'
    disc = f'<circle cx="200" cy="200" r="154" fill="url(#{gid})" stroke="none"/>' if full else ''
    return (f'<div class="orb{" full" if full else ""}"{A("zoom", 0, .2)}><svg viewBox="0 0 400 400"><defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="var(--ac1)"/><stop offset=".55" stop-color="var(--ac2)"/><stop offset="1" stop-color="var(--ac3)"/></linearGradient></defs>'
            f'<circle cx="200" cy="200" r="{190 if full else 180}" fill="none" stroke="url(#{gid})" stroke-width="{6 if full else 22}"/>{disc}</svg>'
            + ('<b>' if full else '<b class="hl">') + f'{rt(text, False)}</b></div>')


def echo_plan(s, first, cover, spec, warn, i):
    """마무리 장이 표지를 이어받는 모습 {layout, title, ring}. 표지가 없거나 echo: false 면 None."""
    want = s.get('echo')
    if want is False or not cover or s.get('wide'):
        return None
    lay = spec.get('ending') or cover[0]
    if s.get('photo'):
        lay = 'side'
    if lay == 'cross' and not re.search(r'\S\s*\n\s*\S', plain_text(s.get('title') or '')):
        lay = 'floor'
    norm = lambda x: re.sub(r'\W+', '', unmark(x or ''))   # noqa: E731
    title = first.get('title')
    if norm(title) == norm(s.get('title')):
        title = None                                    # 같은 말을 한 장에 두 번 쓰지 않는다
    return {'layout': lay, 'title': title, 'ring': None if s.get('photo') else first.get('ring')}


def L_cover(s, c):
    who = s.get('who') or []
    if isinstance(who, str):
        who = [who]
    w = ''
    if who:
        parts = [f'<b>{rt(who[0], False)}</b>'] + [f'<i></i><span>{rt(x, False)}</span>' for x in who[1:]]
        w = f'<div class="who"{A("up")}>{"".join(parts)}</div>'
    ring = orb(s['ring'], c) if s.get('ring') else ''
    k = f'<div class="kicker"{A("left")}>{whole(s.get("kicker"))}</div>' if s.get('kicker') else ''
    lead = f'<p class="lead"{A("up")}>{rt(s["lead"])}</p>' if s.get('lead') else ''
    en = f'<p class="en"{A("fade")}>{rt(s["en"], False)}</p>' if s.get('en') else ''
    plain = unmark(s.get('title'))
    short = ' short' if 0 < len(plain) <= 6 else ''
    lay, motion = getattr(c, 'cover', None) or ('side', 'lines')
    title = rt(s.get('title'))
    if lay == 'cross':
        title = ''.join(f'<span class="ln">{x}</span>' for x in title.split('<br>'))
    rule = f'<i class="cv-rule"{A("rule-y", 0, None, 0)}></i>' if lay == 'column' else ''
    fx = '' if motion == 'lines' else 'cv-' + motion
    return f'{k}{rule}<h1 class="title xl{short}"{A("lines", fx=fx or None)} data-text="{attr(plain)}">{title}</h1>{en}{w}{lead}{ring}'


def L_section(s, c):
    no = f'<div class="no hl"{A("chars")}>{rt(s.get("no"), False)}</div>' if s.get('no') else ''
    k = f'<div class="kicker" style="justify-content:center"{A("fade")}>{whole(s.get("kicker"))}</div>' if s.get('kicker') else ''
    lead = f'<p class="lead"{A("up")}>{rt(s["lead"])}</p>' if s.get('lead') else ''
    return f'{k}{no}<h2 class="title l"{A("lines")}>{rt(s.get("title"))}</h2>{lead}'


def L_question(s, c):
    lead = f'<p class="lead"{A("fade")}>{rt(s["lead"])}</p>' if s.get('lead') else ''
    return f'{lead}<h2 class="title"{A("lines", 0, .25)}>{rt(s.get("title"))}</h2>' + note(s, 1)


def L_big(s, c):
    """한 장에 한 가지: 아주 큰 숫자·말 한 개 + 그 뜻 한 줄 (키노트·언팩식 '한 방')."""
    k = f'<div class="kicker"{A("fade")}>{whole(s.get("kicker"))}</div>' if s.get('kicker') else ''
    big, st = '', 0
    if s.get('value') not in (None, ''):
        v = stat_value(s)
        if 'data-a="count"' not in v:
            v = v.replace('<div class="v', f'<div{A("rise")} class="v', 1)
        big, st = f'<div class="big">{v}</div>', 1
    t = f'<h2 class="title{" xl" if not big else ""}"{A("blur" if big else "lines", st)}>{rt(s.get("title"))}</h2>' if s.get('title') else ''
    lead = f'<p class="lead"{A("up", st)}>{rt(s["lead"])}</p>' if s.get('lead') else ''
    return k + big + t + lead + note(s, st + 1)


def L_agenda(s, c):
    it = s.get('items') or []
    if not 2 <= len(it) <= 8:
        raise DeckError('agenda: 항목은 2~8개')
    cur = _parse_int(s.get('current'), 0, 'agenda: current 는 정수여야 합니다')
    body = ''
    for j, x in enumerate(it, 1):
        x = x if isinstance(x, dict) else {'title': x}
        cls = ' on' if cur == j else (' off' if cur else '')
        mc, mh = more(x)
        body += (f'<li class="ag{cls}{mc}"{A("up", 1, None, .08)}><b class="num">{j:02d}</b><div>'
                 f'<h3>{rt(x.get("title"))}</h3>' + (f'<p>{rt(x.get("text"))}</p>' if x.get('text') else '') + '</div>' + mh + '</li>')
    cols = 1 if len(it) <= 4 else 2
    return head(s) + bd(f'<ol class="agenda" style="--c:{cols}">{body}</ol>') + note(s, 2)


def cell(v):
    if v is True:
        return '<span class="ok">' + icon('check') + '</span>'
    if v is False or v is None:
        return '<span class="no-v">—</span>'
    return whole(v)


def L_table(s, c):
    cols = s.get('columns') or []
    rows = s.get('rows') or []
    if not 2 <= len(cols) <= 6:
        raise DeckError('table: columns 는 2~6개')
    if not 1 <= len(rows) <= 8:
        raise DeckError('table: rows 는 1~8줄')
    hc = _parse_int(s.get('highlight'), 0, 'table: highlight 는 정수여야 합니다')  # 강조할 열 (1부터)
    def row(cells, cls, a):
        out = ''
        for j, v in enumerate(cells, 1):
            out += f'<div class="td{" hc" if j == hc else ""}{align[j - 1]}">{cell(v)}</div>'
        return f'<div class="tr {cls}"{a}>{out}</div>'
    plain = [[re.sub(r'[=*]{2}', '', str('' if x is None else x)).strip() for x in (r if isinstance(r, (list, tuple)) else [r])] for r in rows]
    for i, r in enumerate(plain, 1):
        if len(r) != len(cols):
            raise DeckError(f'table: {i}번째 줄 칸 수({len(r)})가 columns({len(cols)})와 다릅니다')
    # 정렬: 숫자 열은 자릿수가 맞게 오른쪽, 긴 글이 든 열은 왼쪽, 짧은 낱말·○× 는 가운데
    align = ['']
    for j in range(1, len(cols)):
        v = [r[j] for r in plain if j < len(r) and r[j] not in ('', '-', '—', '–')]
        num = v and all(re.fullmatch(r'[-+−△▲▼]?\s*[\d,]+(?:\.\d+)?\s*[^\d\s,]{0,4}', x) for x in v)
        align.append(' n' if num else ' l' if v and (len(cols) == 2 or max(map(len, v)) > 12) else '')
    # 열 폭은 칸 글 길이에 맞춘다(짧은 구분 열은 좁게, 설명 열은 넓게). 비슷하면 고르게
    wide = [max(len(x) for x in [str(cols[j])] + [r[j] for r in plain]) for j in range(len(cols))]
    fr = [max(5, min(26, w)) ** .75 for w in wide]
    level = bool(hc) or max(fr[1:]) < min(fr[1:]) * 1.8
    if max(fr[1:]) < min(fr[1:]) * 1.8:      # 견주는 열끼리는 같은 폭으로
        fr[1:] = [sum(fr[1:]) / len(fr[1:])] * len(fr[1:])
    words = [a for a in align[1:] if a != ' n']
    if level and ' l' in words and '' in words:      # 견주는 열끼리 어떤 열은 왼쪽, 어떤 열은 가운데면 어수선하다
        longest = max(len(r[j]) for r in plain for j in range(1, len(cols)) if align[j] == ' l' and j < len(r))
        same = ' l' if longest > 20 or words.count(' l') * 2 >= len(words) else ''
        align = align[:1] + [a if a == ' n' else same for a in align[1:]]
    body = row([str(x) for x in cols], 'th', A('fade', 1))
    for i, r in enumerate(rows, 1):
        r = list(r) if isinstance(r, (list, tuple)) else [r]
        body += row(r, 'tb', A('up', 1, None, .09))
    fr[0] = max(fr[0], sum(fr) / len(fr) * .8)
    tc = ' '.join(f'{f / min(fr):.2f}fr' for f in fr)
    return head(s) + bd(f'<div class="tbl" style="--tc:{tc}">{body}</div>') + note(s, 2)


def L_spotlight(s, c):
    """제품·결과물 공개: 가운데 큰 그림(배경 지운 PNG가 가장 좋음) + 양옆 사양 숫자 최대 4개."""
    specs = s.get('specs') or []
    if len(specs) > 4:
        raise DeckError('spotlight: specs 는 0~4개')
    src = s.get('image') or s.get('src')
    d = image_data(src, c.base, c.warn)
    img = f'<img src="{d}" alt="{attr(s.get("caption") or s.get("title"))}">' if d else f'<div class="ph"><b>그림</b>{attr(os.path.basename(str(src or "")))}</div>'
    cap = f'<figcaption>{rt(s.get("caption"), False)}</figcaption>' if s.get('caption') else ''
    hero = f'<figure class="hero"{A("rise", 1)}><i class="halo"></i>{img}{cap}</figure>'
    def spec(x, kind):
        x = x if isinstance(x, dict) else {'value': x}
        u = f'<small>{rt(x["unit"], False)}</small>' if x.get('unit') else ''
        mc, mh = more(x)
        return (f'<div class="spec{mc}"{A(kind, 2)}><div class="sv"><span class="hl">{rt(x.get("value"), False)}</span>{u}</div>'
                f'<div class="sk">{rt(x.get("label"), False)}</div>{mh}</div>')
    h = (len(specs) + 1) // 2
    L = ''.join(spec(x, 'right') for x in specs[:h])
    R = ''.join(spec(x, 'left') for x in specs[h:])
    return head(s) + bd(f'<div class="spot{" solo" if not specs else ""}"><div class="specs l">{L}</div>{hero}<div class="specs r">{R}</div></div>') + note(s, 3)


def card(x, step, kind='up', extra='', extra_ico=''):
    ic = icon(x.get('icon')) or extra_ico
    if x.get('lottie'):
        ic = ''
    no = f'<div class="no">{rt(x.get("no"), False)}</div>' if x.get('no') else ''
    mc, mh = more(x)
    return (f'<div class="card deck{" hot" if x.get("hot") else ""}{extra}{mc}"{A(kind, step)}>'
            + (f'<div class="ico">{ic}</div>' if ic else '') + no
            + (f'<h3>{rt(x.get("title"))}</h3>' if x.get('title') else '')
            + (f'<p>{rt(x.get("text"))}</p>' if x.get('text') else '') + mh + '</div>')


def L_cards(s, c):
    cs = s.get('cards') or []
    if not 1 <= len(cs) <= 6:
        raise DeckError('cards: 카드는 1~6장')
    cols = 3 if len(cs) == 6 else len(cs)
    bare = 2 <= len(cs) <= 5 and not any(x.get(k) for x in cs for k in ('text', 'lottie', 'more'))
    if bare and not any(x.get('icon') or x.get('no') for x in cs):      # 제목뿐이면 번호를 붙여 빈 위쪽을 채운다
        cs = [x.copy() for x in cs]
        for k, x in enumerate(cs, 1):
            x['no'] = f'{k:02d}'
    room = '<svg viewBox="0 0 24 24"></svg>' if any(x.get('icon') for x in cs) else ''      # 어떤 칸만 아이콘이 없으면 빈 자리를 두어 제목 줄을 맞춘다
    body = ''.join(card(x, 1, 'flip', extra_ico=room) for x in cs)
    return head(s) + bd(f'<div class="cards n{len(cs)}{" bare" if bare else ""}{" long" if bare and max(len(plain_text(x.get("title") or "")) for x in cs) > {2: 40, 3: 17, 4: 12, 5: 7}[len(cs)] else ""}" style="--n:{cols}">{body}</div>') + note(s, 2)


def L_steps(s, c):
    it = s.get('items') or []
    if not 2 <= len(it) <= 6:
        raise DeckError('steps: 항목은 2~6개')
    rail = (f'<svg class="rail" viewBox="0 0 1000 6" preserveAspectRatio="none"{A("draw", 1, fx="flow")}>'
            '<line x1="0" y1="3" x2="1000" y2="3" stroke="var(--line2)" stroke-width="4" vector-effect="non-scaling-stroke"/></svg>')
    body, last = '', -1
    # 이름만 있는 절차: 번호를 붙이고 글을 키워 장을 채운다
    bare = not any((x or {}).get(k) for x in it for k in ('when', 'text', 'status', 'more'))
    for k, x in enumerate(it):
        mc, mh = more(x)
        st = str(x.get('status') or '').strip()
        if st and st not in STATUS:
            raise DeckError(f'steps: status 는 {", ".join(STATUS)} 중 하나')
        if st in ('done', 'now'):
            last = k
        pill = f'<span class="pill">{builtin_text(STATUS[st])}</span>' if st else ''
        body += (f'<div class="st{" hot" if x.get("hot") else ""}{" s-" + st if st else ""}{mc}"{A("up", 1)}><i class="dot"></i>'
                 + (f'<div class="when">{rt(x.get("when"), False)}</div>' if x.get('when') else f'<div class="when">{k + 1:02d}</div>' if bare else '')
                 + f'<h3>{rt(x.get("title"))}</h3>' + (f'<p>{rt(x.get("text"))}</p>' if x.get('text') else '') + pill + mh + '</div>')
    if last >= 0:
        # 지나온 구간을 강조색으로 (마지막 완료·진행 중 단계까지)
        x2 = round(1000 * (last + .5) / len(it))
        rail = rail.replace('</svg>', f'<line class="done" x1="0" y1="3" x2="{x2}" y2="3" stroke="var(--ac1)" stroke-width="6" vector-effect="non-scaling-stroke"/></svg>')
    return head(s) + bd(f'<div class="tline{" bare" if bare else ""}{" long" if bare and max(len(plain_text(x.get("title") or "")) for x in it) > 8 else ""}{" has-status" if any(x.get("status") for x in it) else ""}" style="--n:{len(it)}">{rail}{body}</div>') + note(s, 2)


# 스킬이 스스로 넣는 화면 글. 영어 덱(lang: en, 또는 화면 글에 한글이 하나도 없는 원고)에서는 영어로 바꾼다
EN = {'완료': 'Done', '진행 중': 'In progress', '예정': 'Next', '계획': 'Planned', '알아두기': 'Good to know', '검색 결과': 'Result', '비교 항목': 'Metric',
      '막대 길이는 같은 항목 안에서만 비교합니다.': 'Bars compare values within the same row only.', '항목별 비교': 'Side-by-side comparison', '구성': 'Structure', '지금': 'Now',
      '기초': 'Foundation', '골조': 'Frame', '슬래브': 'Slabs', '외피': 'Envelope', '지붕': 'Roof', '조경·완공': 'Landscaping', '짓는 중': 'Building', '드래그 · 360° 항공 시점': 'Drag · 360° aerial view',
      '차트 — ': 'Chart — ', ' 3D 모형': ' 3D model', '발표': 'Presentation'}
LANG = ['ko']


def builtin_text(ko):
    return ko if LANG[0] == 'ko' else EN.get(ko, ko)


def deck_lang(D, slides):
    """원고의 lang, 없으면 화면에 나올 글(메모 제외)로 판단: 한글·한자·가나가 하나도 없고 영어 낱말이 있으면 en."""
    if D.get('lang'):
        v = str(D['lang']).strip().lower()
        if not re.fullmatch(r'[a-z]{2,3}(-[a-z0-9]{2,8})*', v):
            raise DeckError('lang 은 ko · en 같은 언어 부호')
        return v
    def said(x):
        return ' '.join(said(v) for k, v in x.items() if k != 'notes') if isinstance(x, dict) else ' '.join(map(said, x)) if isinstance(x, list) else str(x)
    t = said(slides) + str(D.get('title') or '')
    return 'ko' if re.search(r'[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7a3]', t) or len(re.findall(r'[A-Za-z]{3,}', t)) < 12 else 'en'


STATUS = {'done': '완료', 'now': '진행 중', 'next': '예정', 'plan': '계획'}


def L_compare(s, c):
    def side(x, cls, step, kind):
        x = x or {}
        items = ''.join(f'<li>{rt(i)}</li>' for i in (x.get('items') or []))
        sp = x.get('specs') or []
        if isinstance(sp, dict):
            sp = list(sp.items())
        if sp and not all(isinstance(r, (list, tuple)) and len(r) == 2 for r in sp):
            raise DeckError('compare: specs 는 [항목, 값] 짝의 목록')
        specs = ''.join(f'<div><dt>{rt(k, False)}</dt><dd>{rt(v, False)}</dd></div>' for k, v in sp)
        foot = (f'<div class="cfoot"><b>{rt(x["value"], False)}</b>' + (f'<span>{rt(x.get("unit"), False)}</span>' if x.get('unit') else '') + '</div>') if x.get('value') not in (None, '') else ''
        return (f'<div class="card deck {cls}"{A(kind, step)}><div class="lbl">{rt(x.get("label", ""), False)}</div>'
                + (f'<h3>{rt(x.get("title"))}</h3>' if x.get('title') else '') + (f'<ul>{items}</ul>' if items else '')
                + (f'<dl class="specs">{specs}</dl>' if specs else '') + foot + '</div>')
    arrow = f'<div class="arrow"{A("draw", 2)}><svg viewBox="0 0 24 24"><path d="M4 12h15M13 6l6 6-6 6"/></svg></div>'
    after = (s.get('after') or Seen({})).copy()
    # 목록·제원 없이 한 줄씩만 맞대면 글을 키워 칸을 채운다
    plain = '' if any((x or {}).get(k) for x in (s.get('before'), after) for k in ('items', 'specs', 'value')) else ' plain'
    return head(s) + bd(f'<div class="compare{plain}">{side(s.get("before"), "before", 1, "left")}{arrow}{side(after, "after hot", 3, "right")}</div>') + note(s, 4)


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


def delta(x):
    """증감 표시 delta: "+5.8%" → ▲ (음수 → ▼). 받은 글 그대로 보인다."""
    d = x.get('delta')
    if d in (None, ''):
        return ''
    t = str(d).strip()
    down = t[:1] in '-−▼↓'
    t = t.lstrip('▲▼↑↓ ')
    return f'<div class="delta {"dn" if down else "up"}"><i aria-hidden="true">{"▼" if down else "▲"}</i>{rt(t, False)}</div>'


def mini(x):
    """숫자 카드 안의 작은 그림: trend(추이선, 숫자 3개↑) 또는 gauge(0~1 반원 게이지)."""
    tr = x.get('trend')
    if tr:
        if not isinstance(tr, list) or len(tr) < 3:
            raise DeckError('stats: trend 는 숫자 3개 이상의 목록')
        try:
            v = [float(str(a).replace(',', '')) for a in tr]
        except ValueError:
            raise DeckError('stats: trend 에는 숫자만')
        lo, hi = min(v), max(v)
        rng = (hi - lo) or 1
        pts = [(round(i * 300 / (len(v) - 1), 1), round(70 - (a - lo) / rng * 58, 1)) for i, a in enumerate(v)]
        line = ' '.join(f'{x_},{y_}' for x_, y_ in pts)
        ex, ey = pts[-1]
        return (f'<svg class="spark" viewBox="-6 -6 312 86" preserveAspectRatio="none" data-a="draw" data-step="1">'
                f'<path class="ar" d="M0,80 L{line.replace(" ", " L")} L300,80Z"/><polyline points="{line}"/>'
                f'<circle cx="{ex}" cy="{ey}" r="5"/></svg>')
    g = x.get('gauge')
    if g is not None:
        try:
            g = max(0.0, min(1.0, float(g)))
        except (TypeError, ValueError):
            raise DeckError('stats: gauge 는 0~1 숫자')
        import math as _m
        a = _m.pi * (1 - g)
        ex, ey = round(100 + 80 * _m.cos(a), 1), round(100 - 80 * _m.sin(a), 1)
        val = f'<path class="gv" d="M20,100 A80,80 0 0 1 {ex},{ey}"/>' if g > 0 else ''
        return (f'<svg class="gauge" viewBox="0 0 200 112" data-a="draw" data-step="1">'
                f'<path class="gb" d="M20,100 A80,80 0 0 1 180,100"/>{val}</svg>')
    return ''


def _year_value(raw, name):
    if raw is None or str(raw).strip() in year_data.EMPTY:
        return None
    text = str(raw).strip()
    msg = f'stats: "{name}" 의 trend 에는 숫자만 (단위는 unit 에 적으세요)'
    if not year_data.VALUE.fullmatch(text):
        raise DeckError(msg)
    # 부동소수점으로 먼저 나누면 작은 비율이 0으로 사라질 수 있다.
    n = _parse_float(text, msg)
    try:
        value = Decimal(text.replace(',', ''))
    except InvalidOperation:
        raise DeckError(msg) from None
    if n == 0 and value:
        raise DeckError(f'stats: "{name}" 의 trend 수치가 표시 범위를 벗어났습니다')
    if value < 0:
        raise DeckError(f'stats: "{name}" 에 음수가 있습니다 — 음수가 있는 값은 chart(line)로')
    return value


def _year_text(raw):
    if isinstance(raw, int):
        return f'{raw:,}'
    return str(raw).strip()


def year_bars(x, years):
    """칸마다 최댓값을 100%로 둔다. 가느다란 막대는 높이 대신 숫자로 보완한다."""
    tr, name = x.get('trend'), x.get('label') or ''
    if not isinstance(tr, list) or len(tr) != len(years):
        raise DeckError(f'stats: "{name}" 의 trend 는 years 와 같은 {len(years)}개여야 합니다')
    values = [_year_value(a, name) for a in tr]
    top = max((a for a in values if a is not None), default=None)
    if top is None:
        raise DeckError(f'stats: "{name}" 의 trend 가 모두 비어 있습니다')
    first = next(j for j, a in enumerate(values) if a is not None)
    unit = plain_text(x.get('unit') or '').strip()
    cols, text = [], []
    for j, (a, y) in enumerate(zip(values, years)):
        height = a * 100 / top if a else Decimal(0)
        pct = format(height, 'f')
        if height and '.' not in pct:
            pct += '.0'
        label = '–' if a is None else _year_text(tr[j])
        detail = f'{y} 미집계' if a is None else f'{y} {label}{unit}'
        text.append(detail)
        show = height < 2 or (j == first and j < len(values) - 1)
        # 좁은 열에 긴 수를 겹쳐 쓰지 않는다. 전체 값은 title과 대체 텍스트에 남는다.
        if a is not None and height < 2 and len(label) > (5 if len(years) >= 7 else 7):
            label = '>0' if a else '0'
        marker = f'<em>{attr(label)}</em>' if show else ''
        cols.append(f'<span class="yc" title="{attr(detail)}"><span class="yh">{marker}'
                    f'<i style="height:{pct}%"></i></span><b>{rt(y, False)}</b></span>')
    desc = attr(plain_text(name) + ': ' + ', '.join(text))
    return f'<div class="yb" role="img" aria-label="{desc}" data-a="bars" data-step="1">{"".join(cols)}</div>'


def L_years(s, it, c):
    """여러 해 실적판: 지표 2~6개를 칸마다 '지금 값 + 연도별 막대'로."""
    years = s.get('years')
    if not year_data.valid_years(years):
        raise DeckError('stats: years 는 연도 3~8개를 중복 없이 오름차순으로 (예: [2022, 2023, 2024, 2025])')
    if not 2 <= len(it) <= 6:
        raise DeckError('stats: years 를 쓰면 숫자는 2~6개')
    body = ''
    for x in it:
        bars = year_bars(x, years)
        if x.get('value') in (None, ''):                      # 안 적으면 마지막 해의 값
            last = x['trend'][-1]
            if last is None or str(last).strip() in year_data.EMPTY:
                raise DeckError(f'stats: "{x.get("label") or ""}" 의 마지막 해가 비어 있어 value 를 적어야 합니다')
            x = dict(x, value=_year_text(last))
        elif x.get('value') == 0:
            x = dict(x, value=str(x['value']))
        mc, mh = more(x)
        body += (f'<div class="numi{mc}"{A("up", 1)}><div class="k">{rt(x.get("label"))}</div><div class="yv">{stat_value(x)}{delta(x)}</div>'
                 + (f'<div class="d">{rt(x.get("desc"))}</div>' if x.get('desc') else '') + bars + mh + '</div>')
    n = len(it)
    return f'<div class="nums yrs r{1 if n < 4 else 2}" style="--n:{ {2: 2, 3: 3, 4: 2}.get(n, 3)}">{body}</div>'


def L_stats(s, c):
    it = s.get('items') or []
    if s.get('years') is not None:
        return head(s) + bd(L_years(s, it, c).replace('data-a="count"', 'data-a="count" data-step="1"')) + note(s, 2)
    if not 1 <= len(it) <= 4:
        raise DeckError('stats: 숫자는 1~4개')
    body = ''
    for x in it:
        meter = ''
        if x.get('meter') is not None:
            mv = _parse_float(x['meter'], 'stats: meter 는 0~1 숫자')
            meter = f'<div class="meter"><i data-a="bar" data-v="{max(0, min(1, mv))}" data-step="1"></i></div>'
        mc, mh = more(x)
        body += (f'<div class="numi{mc}"{A("up", 1)}>{stat_value(x)}<div class="k">{rt(x.get("label"))}</div>{delta(x)}'
                 + (f'<div class="d">{rt(x.get("desc"))}</div>' if x.get('desc') else '') + meter + mini(x) + mh + '</div>')
    # count 는 stat 안쪽이라 같은 단계(1)로
    body = body.replace('data-a="count"', 'data-a="count" data-step="1"')
    return head(s) + bd(f'<div class="nums" style="--n:{len(it)}">{body}</div>') + note(s, 2)


def check_chart(ch):
    if not isinstance(ch, dict) or not ch.get('labels') or not ch.get('series'):
        raise DeckError('chart: labels 와 series 가 필요합니다')
    ch = ch.copy()
    ch.setdefault('type', 'bar')
    if ch['type'] not in ('bar', 'hbar', 'line', 'donut', 'pie'):
        raise DeckError('chart.type 은 bar · hbar · line · donut · pie')
    series = []
    for se in ch['series']:
        if not isinstance(se, dict) or len(se.get('data', [])) != len(ch['labels']):
            raise DeckError(f'chart: "{se.get("name", "") if isinstance(se, dict) else ""}" 값 개수가 labels 와 다릅니다')
        se_copy = se.copy()
        gap = [v is None or str(v).strip() in ('', '-', '–', '—') for v in se['data']]      # 비어 있는 해 — 0 으로 그리지 않는다
        if all(gap) or any(gap) and ch['type'] in ('donut', 'pie'):
            raise DeckError(f'chart: "{se.get("name", "")}" 값이 비어 있습니다')
        se_copy['data'] = [None if g else _parse_float(v, f'chart: "{se.get("name", "")}" 값은 숫자여야 합니다') for v, g in zip(se['data'], gap)]
        series.append(se_copy)
    ch['series'] = series
    if ch.get('stack') and (ch['type'] not in ('bar', 'hbar') or len(series) < 2):
        ch.pop('stack')
    if ch.get('stack') and any((v or 0) < 0 for se in series for v in se['data']):
        raise DeckError('chart: stack(누적)에는 음수를 쓸 수 없습니다 — stack 을 빼세요')
    return chart_focus(ch)


def chart_focus(ch):
    """highlight 를 이름으로 쓰면: 갈래 이름 → 그 갈래만 진하게(focus), 항목 이름 → 그 번호."""
    hi = ch.get('highlight')
    names, labels = [str(se.get('name') or '').strip() for se in ch['series']], [str(x).strip() for x in ch['labels']]
    many = len(names) > 1
    ch.pop('focus', None)
    if hi is None or isinstance(hi, bool) or (isinstance(hi, int) and not (many and str(hi) in names)):
        return ch
    key = str(hi).strip()
    if many and key in names:
        ch.pop('highlight')
        if not ch.get('stack'):
            ch['focus'] = names.index(key)
    elif not many and key in labels:
        ch['highlight'] = labels.index(key)
    elif re.fullmatch(r'\d+', key):
        ch['highlight'] = int(key)
    else:
        raise DeckError(f'chart: highlight "{key}" 와 같은 이름이 없습니다 — ' + ('갈래(series) 이름' if many else 'labels 의 이름이나 번호(0부터)') + '를 쓰세요: ' + ', '.join(names if many else labels))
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
    ch = check_chart(s.get('chart'))
    for k in ch:
        if k not in ('type', 'unit', 'labels', 'series', 'highlight', 'stack', 'focus'):
            near = difflib.get_close_matches(str(k), ['type', 'unit', 'labels', 'series', 'highlight', 'stack'], 1, .6)
            c.warn(f'chart: "{k}" 칸은 쓰이지 않습니다' + (f' ("{near[0]}" 를 쓰려던 것인가요?)' if near else ''))
    if len(ch['series']) > 4:
        c.warn(f'chart: 갈래(series)가 {len(ch["series"])}개라 색으로 구분하기 어렵습니다 — 4개까지로 줄이거나 장을 나누세요')
    raw = (s.get('chart') or {}).get('highlight')
    if raw is not None and len(ch['series']) > 1 and 'focus' not in ch and ch['type'] not in ('donut', 'pie'):
        c.warn('chart: 갈래가 둘 이상이면 highlight 에 진하게 할 갈래의 이름을 씁니다' + (' (stack 에는 쓰이지 않습니다)' if ch.get('stack') else ''))
    if ch['type'] in ('donut', 'pie') and len(ch['labels']) > 6:
        c.warn(f'chart: 조각이 {len(ch["labels"])}개라 읽기 어렵습니다 — 작은 것은 "기타"로 묶거나 hbar 로 바꾸세요')
    u = ch.get('unit') or ''
    say = '; '.join((f'{se["name"]}: ' if se.get('name') else '') + ', '.join(f'{lb} {v:g}{u}' if abs(v) < 1e6 else f'{lb} {v:,.0f}{u}' for lb, v in zip(ch['labels'], se['data']) if v is not None) for se in ch['series'])
    box = f'<div class="chartbox" role="img" aria-label="{attr(builtin_text("차트 — ") + say)}" data-a="chart" data-step="1" data-chart="{attr(json.dumps(ch, ensure_ascii=False))}"></div>'
    side = side_list(s, 2)
    cols = '1fr' if not side else ('1.35fr 1fr' if s.get('side', 'right') == 'right' else '1fr 1.35fr')
    inner = (box + side) if s.get('side', 'right') == 'right' else (side + box)
    return head(s) + bd(f'<div class="split" style="--cols:{cols}">{inner}</div>') + note(s, 3)


# 벤토: 칸 수 → 자리 [(시작 열, 시작 줄, 너비, 높이)]. 첫 자리가 주인공, 4열 격자를 빈틈없이 채운다
BENTO = {
    3: [(1, 1, 2, 2), (3, 1, 2, 1), (3, 2, 2, 1)],
    4: [(1, 1, 2, 2), (3, 1, 2, 1), (3, 2, 1, 1), (4, 2, 1, 1)],
    5: [(1, 1, 2, 2), (3, 1, 1, 1), (4, 1, 1, 1), (3, 2, 1, 1), (4, 2, 1, 1)],
    6: [(1, 1, 2, 2), (3, 1, 1, 1), (4, 1, 1, 1), (3, 2, 2, 1), (1, 3, 2, 1), (3, 3, 2, 1)],
    7: [(1, 1, 2, 2), (3, 1, 1, 1), (4, 1, 1, 1), (3, 2, 2, 1), (1, 3, 1, 1), (2, 3, 1, 1), (3, 3, 2, 1)],
}


def bento_weight(x):
    """넓은 칸이 얼마나 필요한가: 사진·목록·추이선·긴 글이 앞선다."""
    t = sum(len(plain_text(str(x.get(k) or ''))) for k in ('title', 'text', 'quote', 'cite'))
    return t + 60 * bool(x.get('src')) + 40 * bool(x.get('trend')) + 30 * bool(x.get('quote')) + sum(12 + len(plain_text(str(p))) for p in x.get('points') or [])


def bento_order(it, spots):
    """칸을 자리에 앉힌다: 주인공(size: big → 그래프 → 첫 칸)이 큰 자리, 나머지는 원고 차례를 지키되 무거운 것이 넓은 자리로."""
    lead = next((x for x in it if x.get('size') == 'big'), None) or next((x for x in it if x.get('chart')), None) or it[0]
    rest = [x for x in it if x is not lead]
    wide = sum(w > 1 for _, _, w, _ in spots[1:])
    big = {id(x) for x in sorted(rest, key=lambda x: (x.get('size') != 'wide', -bento_weight(x)))[:wide]}
    a, b = [x for x in rest if id(x) in big], [x for x in rest if id(x) not in big]
    return [lead] + [(a if w > 1 else b).pop(0) for _, _, w, _ in spots[1:]]


def L_bento(s, c):
    it = s.get('items') or []
    if not 3 <= len(it) <= 7:
        raise DeckError('bento: 칸은 3~7개')
    for x in it:
        if x.get('size') not in (None, 'big', 'wide'):
            raise DeckError('bento: size 는 big · wide')
    if sum(x.get('size') == 'big' for x in it) > 1 or sum(bool(x.get('chart')) for x in it) > 1:
        raise DeckError('bento: 큰 칸(size: big)과 그래프(chart)는 한 장에 하나')
    side = s.get('side', 'left')
    spots, body = BENTO[len(it)], ''
    for k, (x, (cx, cy, w, h)) in enumerate(zip(bento_order(it, spots), spots)):
        if x.get('chart') and k:
            raise DeckError('bento: 그래프(chart)는 큰 칸에만 — size: big 을 그 칸으로 옮기세요')
        if side == 'right':
            cx = 6 - cx - w
        name = f'<div class="tk">{rt(x["title"])}</div>' if x.get('title') else ''
        text = f'<div class="td">{rt(x["text"])}</div>' if x.get('text') else ''
        ico = f'<div class="ico">{icon(x["icon"])}</div>' if x.get('icon') else ''
        kind = 'word'
        if x.get('src'):
            kind = 'pic'
            d = image_data(x['src'], c.base, c.warn)
            inner = (f'<img src="{d}" alt="{attr(x.get("title"))}" style="object-position:{attr(x.get("focus", "center"))}">' if d else f'<div class="ph"><b>사진</b>{attr(os.path.basename(str(x["src"])))}</div>')
            inner += f'<div class="cap">{name}{text}</div>' if name or text else ''
        elif x.get('chart'):
            kind = 'plot'
            c.need.add('echarts')
            ch = check_chart(x['chart'])
            say = '; '.join((f'{se["name"]}: ' if se.get('name') else '') + ', '.join(f'{lb} {v:g}{ch.get("unit") or ""}' for lb, v in zip(ch['labels'], se['data']) if v is not None) for se in ch['series'])
            inner = name + text + f'<div class="chartbox" role="img" aria-label="{attr(builtin_text("차트 — ") + say)}" data-a="chart" data-step="1" data-chart="{attr(json.dumps(ch, ensure_ascii=False))}"></div>'
        elif x.get('value') not in (None, ''):
            kind = 'num'
            inner = ico + name + '<i class="sp"></i>' + mini(x) + stat_value(x).replace('data-a="count"', 'data-a="count" data-step="1"') + delta(x) + text
        elif x.get('quote'):
            kind = 'say'
            inner = f'<i class="sp"></i><blockquote>{rt(x["quote"])}</blockquote>' + (f'<cite>{rt(x["cite"], False)}</cite>' if x.get('cite') else '')
        elif x.get('points'):
            kind = 'list'
            inner = ico + name + '<ul>' + ''.join(f'<li>{rt(p)}</li>' for p in x['points']) + '</ul>'
        else:
            inner = ico + '<i class="sp"></i>' + name + text
        mc, mh = more(x)
        body += (f'<div class="card deck tile {kind}{" big" if not k else " wide" if w > 1 else ""}{" hot" if x.get("hot") and kind != "pic" else ""}{mc}"'
                 f' style="grid-area:{cy}/{cx}/span {h}/span {w}"{A("flip", 1)}>{inner}{mh}</div>')
    return head(s) + bd(f'<div class="bento n{len(it)}">{body}</div>') + note(s, 2)


# 사진 벽: 장수 → 12칸 격자에서 줄마다 놓을 장수
WALL = {3: (3,), 4: (2, 2), 5: (2, 3), 6: (3, 3), 7: (3, 4), 8: (4, 4)}


def works_wall(s, c, it):
    """작업 사진을 좁은 틈으로 가득 깐 벽. 이름과 연도는 사진 아래쪽에 겹친다."""
    if len(it) not in WALL:
        raise DeckError('works: wall 은 사진 3~8장')
    if not all(x.get('src') for x in it):
        raise DeckError('works: wall 은 모든 줄에 src(사진)가 있어야 합니다')
    spans, figs = [12 // n for n in WALL[len(it)] for _ in range(n)], ''
    for x, w in zip(it, spans):
        d = image_data(x['src'], c.base, c.warn)
        img = f'<img src="{d}" alt="{attr(x.get("title"))}" style="object-position:{attr(x.get("focus", "center"))}">' if d else f'<div class="ph"><b>사진</b>{attr(os.path.basename(str(x["src"])))}</div>'
        sub = ' · '.join(rt(x[k], False) for k in ('when', 'text', 'tag') if x.get(k))
        mc, mh = more(x)
        figs += (f'<figure class="wl{" hot" if x.get("hot") else ""}{mc}" style="grid-column:span {w}"{A("zoom", 1)}>{img}'
                 f'<div class="wc"><h3>{rt(x.get("title"))}</h3>{f"<p>{sub}</p>" if sub else ""}</div>{mh}</figure>')
    return head(s) + bd(f'<div class="wall" style="--rows:{len(WALL[len(it)])}">{figs}</div>') + note(s, 2)


def L_works(s, c):
    """작업·실적 목록: 큰 글씨 줄이 차례로 놓이고, 오른쪽 그림은 짚은 줄의 것으로 바뀐다."""
    it = s.get('items') or []
    if s.get('wall'):
        return works_wall(s, c, it)
    if not 2 <= len(it) <= 6:
        raise DeckError('works: 줄은 2~6개')
    show = next((k for k, x in enumerate(it) if x.get('hot') and x.get('src')), None)
    if show is None:
        show = next((k for k, x in enumerate(it) if x.get('src')), None)
    rows = shots = ''
    for k, x in enumerate(it):
        sub = f'<p>{rt(x["text"])}</p>' if x.get('text') else ''
        tag = f'<span class="wt">{rt(x["tag"], False)}</span>' if x.get('tag') else ''
        mc, mh = more(x)
        rows += (f'<li class="wk{" hot" if x.get("hot") else ""}{mc}" data-k="{k}"{A("up", 1)}><span class="wn">{rt(x.get("when") or f"{k + 1:02d}", False)}</span>'
                 f'<div class="wb"><h3>{rt(x.get("title"))}</h3>{sub}</div>{tag}{mh}</li>')
        if x.get('src'):
            d = image_data(x['src'], c.base, c.warn)
            img = f'<img src="{d}" alt="{attr(x.get("title"))}" style="object-position:{attr(x.get("focus", "center"))}">' if d else f'<div class="ph"><b>사진</b>{attr(os.path.basename(str(x["src"])))}</div>'
            shots += f'<div class="ws{" on" if k == show else ""}" data-k="{k}">{img}</div>'
    pics = f'<div class="wshots"{A("zoom", 1)}>{shots}</div>' if shots else ''
    return head(s) + bd(f'<div class="works n{len(it)}{" pics" if shots else ""}" style="--wn:{max(124, 17 * max(len(str(x.get("when") or "")) for x in it))}px"><ul>{rows}</ul>{pics}</div>') + note(s, 2)


def L_case(s, c):
    """작업 한 건: 큰 그림(또는 전·후 비교) + 사실 띠 + 결과 숫자 + 짧은 이야기."""
    def pic(src, alt):
        d = image_data(src, c.base, c.warn)
        return f'<img src="{d}" alt="{attr(alt)}" style="object-position:{attr(s.get("focus", "center"))}">' if d else f'<div class="ph"><b>사진</b>{attr(os.path.basename(str(src or "")))}</div>'
    if s.get('before') or s.get('after'):
        if not (s.get('before') and s.get('after')):
            raise DeckError('case: 전·후 비교는 before 와 after 사진이 둘 다 있어야 합니다')
        a, b = (rt(x, False) for x in (list(s.get('labels') or []) + ['전', '후'][len(s.get('labels') or []):])[:2])
        shot = (f'<div class="cshot ba"{A("sweep", 1)}>{pic(s["before"], "전")}<div class="aft">{pic(s["after"], "후")}</div>'
                f'<i class="cut"></i><span class="bl">{a}</span><span class="al">{b}</span></div>')
    elif s.get('src'):
        shot = f'<div class="cshot"{A("zoom", 1)}>{pic(s["src"], s.get("title") or "")}</div>'
    else:
        raise DeckError('case: src(사진) 또는 before·after(전·후 사진)가 있어야 합니다')
    facts, st, story = s.get('facts') or [], s.get('stats') or [], s.get('items') or []
    if len(facts) > 4 or len(st) > 2 or len(story) > 3:
        raise DeckError('case: facts 는 4개, stats 는 2개, items 는 3개까지')
    if not (st or story):
        raise DeckError('case: stats(결과 숫자) 또는 items(이야기)가 하나는 있어야 합니다')
    fx = ''.join(f'<div><dt>{rt(f.get("label"), False)}</dt><dd>{rt(f.get("text"), False)}</dd></div>' for f in facts)
    fx = f'<dl class="cfacts" style="--n:{len(facts)}"{A("up", 1)}>{fx}</dl>' if fx else ''
    nums = ''.join(f'<div class="cnum"{A("up", 2)}>{stat_value(x)}<p>{rt(x.get("label") or x.get("title"))}</p></div>' for x in st)
    nums = f'<div class="cnums" style="--n:{len(st)}">{nums}</div>' if nums else ''
    tale = ''.join(f'<div class="ct"{A("up", 3 if st else 2)}><h3>{rt(x.get("title"))}</h3>' + (f'<p>{rt(x["text"])}</p>' if x.get('text') else '') + '</div>' for x in story)
    return head(s) + bd(f'<div class="case"><div class="cl">{shot}{fx}</div><div class="cr">{nums}{tale}</div></div>') + note(s, 4)


# 화면을 가득 채우는 사진(photo:)을 깔 수 있는 장 — 글이 몇 줄뿐이라 사진 위에서도 읽힌다
ON_PHOTO = ('cover', 'section', 'question', 'big', 'statement', 'quote', 'ending')


def wide_title(s, lay, theme, warn, i, pic):
    """wide: true → 제목이 화면 폭을 채운다. 표지·마무리는 테마가 오른쪽에 그림을 두므로 사진을 깔았거나 poster 일 때만."""
    if lay not in ('cover', 'section', 'big', 'ending') or not s.get('wide'):
        return False
    if lay in ('cover', 'ending') and not pic and theme != 'poster':
        warn(f'{i}장: wide 는 표지·마무리에서는 photo 와 함께 쓰거나 poster 테마에서만 됩니다')
        return False
    return True


def back_photo(s, c):
    d = image_data(s.get('photo'), c.base, c.warn)
    if not d:
        return ''
    return f'<div class="backpic"{A("backpic")}><img src="{d}" alt="" style="object-position:{attr(s.get("focus", "center"))}"></div>'


def front_photo(s, c, i=0):
    """front: 배경을 지운 사진(PNG). 큰 제목 앞에 세워 글자와 겹친다."""
    d = image_data(s.get('front'), c.base, c.warn, True)
    if not d:
        return ''
    if d.startswith('data:image/jpeg'):
        c.warn(f'{i}장: front 는 배경을 지운 PNG 여야 합니다. 배경이 남은 사진이라 넣지 않았습니다')
        return ''
    side = s.get('front_side') or 'right'
    if side not in ('left', 'center', 'right'):
        raise DeckError('front_side 는 left, center, right 중 하나')
    return f'<div class="frontpic f-{side}"{A("frontpic")}><img src="{d}" alt=""></div>'


def pointed(s, lay, inner, i, warn):
    """point: 말하는 항목만 색을 채우고 나머지는 선 그림으로. → (장 class, 장 속성, 표식)
    true = 저절로 하나씩, each = 누를 때마다 하나씩, 번호 = 그 항목만."""
    p = s.get('point')
    if p in (None, False, ''):
        return '', '', ''
    it = s.get('cards') if lay == 'cards' else s.get('items') if lay in ('steps', 'agenda', 'callouts') or (lay == 'infographic' and s.get('type') == 'parts') else None
    if not it:
        warn(f'{i}장({lay}): point 는 steps · agenda · cards · callouts · infographic parts 에서만 됩니다')
        return '', '', ''
    n = len(it)
    if p is not True and p != 'each':
        k = _parse_int(p, 0, 'point 는 true, each, 또는 항목 번호')
        if not 1 <= k <= n:
            raise DeckError(f'point 는 true, each, 또는 1~{n}')
        return ' pt', f' data-lit="{k}"', ''
    at = max([0] + [int(x) for x in re.findall(r'data-step="(\d+)"', inner)]) + 1
    each = p == 'each'
    marks = ''.join(f'<i class="mk" aria-hidden="true" data-k="{k}"{A("lit", at + (j if each else 0), None, round(min(.8, 3.6 / n), 2))}></i>' for j, k in enumerate([*range(1, n + 1), 99]))
    return ' pt', f' data-press="{at}"' if each else '', marks


def L_statement(s, c):
    """우리가 누구인지·왜 하는지를 한 문단으로. 흐린 머리말에 이어 읽는 차례대로 밝아진다."""
    text = s.get('text')
    n = len(unmark(plain_text(text or ''), '\n'))
    if not n:
        raise DeckError('statement: text(한 문단)가 있어야 합니다')
    if n > 190:
        raise DeckError(f'statement: 글은 190자까지 (지금 {n}자) — 줄이거나 장을 나누세요')
    label = s.get('label') or s.get('title')
    facts = s.get('facts') or []
    if len(facts) > 4:
        raise DeckError('statement: facts 는 4개까지')
    f = ''
    for x in facts:
        k, v = (x.get('label'), x.get('text')) if isinstance(x, dict) and ('label' in x or 'text' in x) else next(iter(x.items())) if isinstance(x, dict) and len(x) == 1 else ('', x)
        f += f'<div{A("up", 1, None, .08)}>{f"<span>{rt(k, False)}</span>" if k else ""}<b>{rt(v, False)}</b></div>'
    size = 'l' if n <= 60 else 'm' if n <= 110 else 's'
    lab = f'<span class="lab">{rt(label, False)}</span> ' if label else ''
    return f'<p class="stmt {size}"{A("ink")}>{lab}{rt(text)}</p>' + (f'<div class="sfacts" style="--n:{len(facts)}">{f}</div>' if f else '') + note(s, 2)


def L_roster(s, c):
    """이름 색인: 갈래마다 한 줄, 그 안에 이름을 흘려 놓는다 (협력 기관·고객·참여자·수상)."""
    gs = s.get('groups') or []
    if not 1 <= len(gs) <= 5:
        raise DeckError('roster: groups(갈래)는 1~5개')
    gs = [g if isinstance(g, dict) and 'items' in g else {'name': next(iter(g)), 'items': next(iter(g.values()))} if isinstance(g, dict) and len(g) == 1 else g for g in gs]
    if not all(isinstance(g.get('items'), list) and g['items'] for g in gs):
        raise DeckError('roster: 갈래마다 items(이름 목록)가 있어야 합니다')
    total = sum(len(g['items']) for g in gs)
    if total > 48:
        raise DeckError(f'roster: 이름은 모두 48개까지 (지금 {total}개) — 장을 나누세요')
    # 이름 글자 크기: 큰 것부터 넣어 보고 높이에 맞는 첫 값 (한글 1em · 영문 .55em 어림)
    room = 620 - (90 if s.get('note') else 0)
    for px in (58, 50, 44, 38, 34, 30, 27):
        used = 0
        for g in gs:
            x, lines = 0, 1
            for it in g['items']:
                w = sum(1 if ord(ch) > 0x2E80 else .56 for ch in plain_text(it).replace('==', '')) * px * .95 + px * .95
                x, lines = (w, lines + 1) if x and x + w > 1290 else (x + w, lines)
            used += max(74, lines * px * 1.5) + 44
        if used <= room:
            break
    rows, unit = '', str(s.get('unit') or '')
    for g in gs:
        names = ''.join(f'<span{A("up", 1, None, .03)}>{rt(x, False)}</span>' for x in g['items'])
        cnt = f'<em>{len(g["items"])}{rt(unit, False)}</em>' if s.get('count', True) else ''
        rows += f'<li class="rog"><div class="rl"{A("fade", 1)}><h3>{rt(g.get("name"), False)}</h3>{cnt}</div><div class="rn">{names}</div></li>'
    return head(s) + bd(f'<ul class="roster" style="--px:{px}px">{rows}</ul>') + note(s, 2)


# 어긋난 사진: 장수 → 사진마다 (세로줄, 가로줄), 마지막은 글 자리
LOOSE = {2: (('1/8', '1/13'), ('9/13', '6/13'), ('9/13', '1/6')),
         3: (('1/7', '1/13'), ('7/10', '1/8'), ('10/13', '6/13'), ('10/13', '1/6')),
         4: (('1/6', '1/13'), ('6/9', '1/7'), ('9/13', '5/13'), ('6/9', '7/13'), ('9/13', '1/5'))}


def photos_loose(s, c, ps):
    if len(ps) not in LOOSE:
        raise DeckError('photos: spread 는 사진 2~4장')
    spots, figs = LOOSE[len(ps)], ''
    for k, (x, (col, row)) in enumerate(zip(ps, spots)):
        x = x if isinstance(x, dict) else {'src': x}
        d = image_data(x.get('src'), c.base, c.warn)
        img = f'<img src="{d}" alt="{attr(x.get("caption"))}" style="object-position:{attr(x.get("focus", "center"))}">' if d else f'<div class="ph"><b>사진</b>{attr(os.path.basename(str(x.get("src") or "")))}</div>'
        cap = f'<figcaption>{rt(x["caption"], False)}</figcaption>' if x.get('caption') else ''
        figs += f'<figure style="grid-column:{col};grid-row:{row}{";padding-bottom:26px" if len(ps) == 4 and k == 1 else ""}"{A("zoom" if k == 0 else "up", 1, None, .18)}><div class="frame">{img}</div>{cap}</figure>'
    if s.get('text'):
        n = len(plain_text(s['text']))
        if n > 90:
            raise DeckError(f'photos: spread 의 글(text)은 90자까지 (지금 {n}자)')
        col, row = spots[-1]
        figs += f'<p class="ltx" style="grid-column:{col};grid-row:{row}"{A("fade", 2)}>{rt(s["text"])}</p>'
    return head(s) + bd(f'<div class="photos loose">{figs}</div>') + note(s, 2)


def L_photos(s, c):
    ps = s.get('photos') or []
    if s.get('spread'):
        return photos_loose(s, c, ps)
    film = bool(s.get('film'))
    if film and not 3 <= len(ps) <= 8:
        raise DeckError('photos: film 은 사진 3~8장')
    if not film and not 1 <= len(ps) <= 4:
        raise DeckError('photos: 사진은 1~4장 (5~8장은 film: true 로 흐르는 띠)')
    figs = ''
    h = 560 if film else {1: 620, 2: 560, 3: 470, 4: 300}[len(ps)]
    for x in ps:
        x = x if isinstance(x, dict) else {'src': x}
        d = image_data(x.get('src'), c.base, c.warn, side=2000 if s.get('peak') is True else 1600)      # 절정이면 화면 끝까지 커진다
        pos = attr(x.get('focus', 'center'))
        img = f'<img src="{d}" alt="{attr(x.get("caption"))}" style="object-position:{pos}">' if d else f'<div class="ph"><b>사진</b>{attr(os.path.basename(str(x.get("src") or "")))}</div>'
        cap = f'<figcaption>{rt(x.get("caption"), False)}</figcaption>' if x.get('caption') else ''
        figs += f'<figure{"" if film else A("zoom", 1)}><div class="frame" style="height:{h}px">{img}</div>{cap}</figure>'
    if film:
        return head(s) + bd(f'<div class="film"{A("right", 1)}><div class="reel" style="--n:{len(ps)}">{figs}</div></div>') + note(s, 2)
    pc = {1: '1fr', 2: '1fr 1fr', 3: '1fr 1fr 1fr', 4: '1fr 1fr'}[len(ps)]
    grid = f'<div class="photos" style="--pcols:{pc}">{figs}</div>'
    side = side_list(s, 2)
    if side:
        return head(s) + bd(f'<div class="split" style="--cols:{"1.5fr 1fr" if len(ps) < 3 else "1.8fr 1fr"}">{grid}{side}</div>') + note(s, 3)
    return head(s) + bd(grid) + note(s, 2)


def L_screen(s, c):
    """화면 따라 하기: 브라우저(또는 앱) 화면 그림 위에 누를 곳 번호, 옆에 순서, 아래에 요령."""
    pins = s.get('steps') or []
    if not 1 <= len(pins) <= 6:
        raise DeckError('screen: steps(따라 할 순서) 1~6개 (text, x, y)')
    d = image_data(s.get('image'), c.base, c.warn)
    img = f'<img src="{d}" alt="{attr(s.get("caption") or s.get("title"))}">' if d else (
        f'<div class="ph"><b>화면</b>{attr(os.path.basename(str(s["image"])))}</div>' if s.get('image') else
        '<div class="wf" aria-hidden="true"><u class="n"></u><u class="h"></u><u></u><u></u><u class="b"></u><u class="b"></u><u class="b"></u></div>')
    marks, lis = '', ''
    for j, x in enumerate(pins, 1):
        x = x if isinstance(x, dict) else {'text': x}
        if x.get('x') is not None and x.get('y') is not None:
            px, py = _parse_float(x['x'], 'screen: x 는 0~100'), _parse_float(x['y'], 'screen: y 는 0~100')
            if not (0 <= px <= 100 and 0 <= py <= 100):
                raise DeckError('screen: x·y 는 그림 안의 자리(왼쪽 위에서 %, 0~100)')
            marks += f'<b data-p="{j}" class="pin{" hot" if x.get("hot") else ""}" style="left:{px:g}%;top:{py:g}%"{A("pop", 1, None, .18, "drop")}>{j}</b>'
        mc, mh = more(x)
        lis += f'<li data-p="{j}" class="{("hot" if x.get("hot") else "") + mc}"{A("left", 1, None, .1)}><b>{j}</b><span>{rt(x.get("text") or x.get("title"))}</span>{mh}</li>'
    bar = f'<div class="bar"><i></i><i></i><i></i><span>{rt(s.get("url") or "", False)}</span></div>'
    tip = s.get('tip')
    tip = tip if isinstance(tip, dict) else {'text': tip} if tip else None
    t = f'<div class="tip"{A("up", 2)}><h3>{rt(tip.get("title") or builtin_text("알아두기"), False)}</h3><p>{rt(tip.get("text"))}</p></div>' if tip else ''
    return head(s) + bd(f'<div class="screen"><div class="win"{A("up")}>{bar}<div class="view"><div class="vi{"" if d else " wide"}">{img}{marks}</div></div></div><div class="how"><ol>{lis}</ol>{t}</div></div>') + note(s, 3)


def L_search(s, c):
    r = s.get('result') or {}
    rows = ''
    for x in r.get('rows') or []:
        bar = x.get('bar')
        bv = _parse_float(bar, 'search: bar 는 0~1 숫자') if bar is not None else None
        tr = f'<div class="track"><i data-a="bar" data-step="2" data-v="{max(0, min(1, bv))}"></i></div>' if bv is not None else '<div></div>'
        rows += f'<div class="row"{A("up", 2)}><span>{rt(x.get("label"), False)}</span><div>{rt(x.get("value"), False)}</div>{tr}</div>'
    res = ''
    if r:
        res = (f'<div class="card deck result hot"{A("up", 2)}><div class="no">{rt(r.get("tag", builtin_text("검색 결과")), False)}</div>'
               f'<h3>{rt(r.get("title"))}</h3><div class="rows">{rows}</div></div>')
    q = attr(s.get('query', ''))
    bar = (f'<div class="sbar"{A("pop", 1)}><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>'
           f'<span class="q" data-a="type" data-step="1" data-text="{q}">{q}</span></div>')
    return head(s) + bd(f'<div class="search">{bar}{res}</div>') + note(s, 3)


def L_network(s, c):
    c.need.add('d3')
    if not s.get('center') or not s.get('nodes'):
        raise DeckError('network: center 와 nodes 가 필요합니다')
    center = str(s['center'])
    nodes = [str(n) for n in s['nodes']]
    known = {center, *nodes}
    links = []
    for lk in (s.get('links') or []):
        if not isinstance(lk, (list, tuple)) or len(lk) != 2:
            raise DeckError('network: links 항목은 [출발, 도착] 짝이어야 합니다')
        u, v = str(lk[0]), str(lk[1])
        if u not in known or v not in known:
            raise DeckError(f'network: links 에 없는 노드가 있습니다 ({u} - {v})')
        links.append([u, v])
    spec = {'center': center, 'nodes': nodes, 'links': links}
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
    face, role = image_data(s.get('face'), c.base, c.warn, side=640), s.get('role')
    if (s.get('face') or role) and not s.get('cite'):
        c.warn('quote: face · role 은 말한 사람(cite)과 함께 씁니다')
    cite = f'<cite{A("fade", 1)}>{rt(s["cite"], False)}</cite>' if s.get('cite') else ''
    if cite and (face or role):
        img = f'<img class="face" src="{face}" alt="{attr(unmark(s["cite"]))}">' if face else ''
        cite = f'<div class="by"{A("fade", 1)}>{img}<cite>{rt(s["cite"], False)}' + (f'<small>{rt(role, False)}</small>' if role else '') + '</cite></div>'
    return f'<blockquote{A("lines")}>{rt(s.get("text") or s.get("title"))}</blockquote>{cite}'


def picture_ratio(src, base):
    """그림의 가로÷세로와 투명한 바탕이 있는지."""
    p = src if os.path.isabs(str(src)) else os.path.join(base, str(src))
    try:
        if p.lower().endswith('.svg'):
            m = re.search(r'viewBox\s*=\s*["\']\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', read(p))
            return (float(m.group(1)) / float(m.group(2)) if m else 1.5), True
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(p))
        return im.width / im.height, im.mode in ('RGBA', 'LA') and im.getchannel('A').getextrema()[0] < 40
    except (ImportError, OSError, ValueError, ZeroDivisionError):
        return 1.5, False


def L_callouts(s, c):
    """제품·장비 사진 짚어 보기: 사진의 부분마다 번호를 찍고, 같은 번호로 풀이를 붙인다."""
    it = s.get('items') or []
    if not isinstance(it, list) or not 2 <= len(it) <= 6:
        raise DeckError('callouts: items 2~6개 (title, text, x, y)')
    d = image_data(s.get('image'), c.base, c.warn)
    ar, cut = picture_ratio(s['image'], c.base) if d else (1.5, False)
    row = ar >= 1.7 and len(it) <= 4                              # 가로로 긴 그림은 위에 넓게, 풀이는 아래 한 줄로
    pic = f'<img src="{d}" alt="{attr(s.get("caption") or s.get("title"))}">' if d else f'<div class="ph"><b>사진</b>{attr(os.path.basename(str(s.get("image") or "")))}</div>'
    pins, li = '', ''
    for j, x in enumerate(it, 1):
        if not isinstance(x, dict) or not x.get('title'):
            raise DeckError(f'callouts: {j}번째 항목에 title 이 없습니다')
        if x.get('x') is None or x.get('y') is None:
            raise DeckError(f'callouts: "{x["title"]}" 의 자리 x, y 가 없습니다 (사진 왼쪽 위에서 %, 0~100)')
        px, py = _parse_float(x['x'], 'callouts: x 는 0~100'), _parse_float(x['y'], 'callouts: y 는 0~100')
        if not (0 <= px <= 100 and 0 <= py <= 100):
            raise DeckError('callouts: x·y 는 사진 안의 자리(왼쪽 위에서 %, 0~100)')
        hot = ' hot' if x.get('hot') else ''
        mc, mh = more(x)
        pins += f'<b data-p="{j}" class="pin{hot}" style="left:{px:g}%;top:{py:g}%"{A("pop", 1, None, .18, "drop")}>{j}</b>'
        li += (f'<li data-p="{j}" class="co-i{hot}{mc}"{A("up" if row else "left", 1, None, .1)}><b>{j}</b><div><h3>{rt(x["title"])}</h3>'
               + (f'<p>{rt(x["text"])}</p>' if x.get('text') else '') + f'</div>{mh}</li>')
    cap = f'<figcaption>{rt(s["caption"], False)}</figcaption>' if s.get('caption') else ''
    return head(s) + bd(f'<div class="co {"row" if row else "col"}{" cut" if cut else ""}" style="--ar:{ar:.4f};--n:{len(it)}"><figure{A("rise", 0)}><div class="cv"><div class="vi">{pic}{pins}</div></div>{cap}</figure><ol>{li}</ol></div>') + note(s, 2)


def L_ending(s, c):
    e, title = getattr(c, 'echo', None) or {}, rt(s.get('title'))
    k = f'<div class="kicker"{A("left", 0, .8 if e.get("title") else None)}>{whole(s.get("kicker"))}</div>' if s.get('kicker') else ''
    lead = f'<p class="lead"{A("up", 1)}>{rt(s["lead"])}</p>' if s.get('lead') else ''
    th = f'<div class="thanks"{A("fade", 2)}>{rt(s["thanks"], False)}</div>' if s.get('thanks') else ''
    fine = f'<p class="fine"{A("fade", 2)}>{rt(s["fine"])}</p>' if s.get('fine') else ''
    was = f'<p class="echo"{A("echo", 0, 0)}>{"<br>".join(attr(unmark(x)) for x in plain_text(e["title"]).splitlines() if x.strip())}</p>' if e.get('title') else ''
    if e.get('layout') == 'cross':
        title = ''.join(f'<span class="ln">{x}</span>' for x in title.split('<br>'))
    rule = f'<i class="cv-rule"{A("rule-y", 0, None, 0)}></i>' if e.get('layout') == 'column' else ''
    ring = orb(e['ring'], c, True) if e.get('ring') else ''
    return f'{was}{k}{rule}<h2 class="title"{A("lines", 0, .45 if was else None)}>{title}</h2>{lead}{th}{fine}{ring}'


def L_embed(s, c):
    if s.get('lottie'):
        c.need.add('lottie')
        p = s['lottie'] if os.path.isabs(s['lottie']) else os.path.join(c.base, s['lottie'])
        if not os.path.exists(p):
            raise DeckError(f'lottie 파일이 없습니다: {s["lottie"]}')
        key = f'l{len(c.lotties)}'
        try:
            with open(p, encoding='utf-8') as f:
                c.lotties[key] = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            raise DeckError(f'lottie JSON 을 읽을 수 없습니다: {s["lottie"]} ({e})')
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


# ---------------------------------------------------------------- 인포그래픽
def _num(v):
    try:
        return float(str(v).replace(',', '').replace('%', ''))
    except (TypeError, ValueError):
        return None


def ig_ratio(s, c):
    """픽토그램: '10명 중 7명' — 아이콘 total 개 중 value 개를 강조."""
    total = _parse_int(s.get('total'), 10, 'infographic ratio: total 은 1~100 정수')
    val = _num(s.get('value'))
    if val is None or not 1 <= total <= 100 or not 0 <= val <= total:
        raise DeckError('infographic ratio: value(0~total) 와 total(1~100) 이 필요합니다')
    shape = PICTO.get(str(s.get('icon') or 'person'), PICTO['person'])
    side = s.get('points') or s.get('text')
    # 6~10개는 두 줄로 나눠 크게 (옆에 글이 있으면 자리가 좁으니 한 줄)
    # 50개가 넘으면 20칸씩 (10칸이면 열 줄이 되어 화면을 넘침)
    cols = 20 if total > 50 else min(total, 10) if side or total <= 5 or total > 10 else math.ceil(total / 2)
    gap = .03 if total <= 20 else (.012 if total <= 50 else .006)
    icons = ''.join(f'<svg class="pi{" on" if j < round(val) else ""}" viewBox="0 0 24 24"{A("pop", 1, None, gap)}>{shape}</svg>' for j in range(total))
    big = s.get('big') or f'{int(val) if val == int(val) else val}/{total}'
    stat = stat_value({'value': big, 'unit': s.get('unit')}).replace('data-a="count"', 'data-a="count" data-step="1"')
    lab = f'<div class="k">{rt(s.get("label"))}</div>' if s.get('label') else ''
    return f'<div class="ig-ratio" style="--cols:{cols}"><div class="numi"{A("up", 1)}>{stat}{lab}</div><div class="picto{" many" if total > 50 else ""}">{icons}</div></div>'


def ig_rings(s, c):
    it = s.get('items') or []
    if not 1 <= len(it) <= 4:
        raise DeckError('infographic rings: items 1~4개 (value 는 0~100)')
    out = ''
    for x in it:
        v = _num(x.get('value'))
        if v is None:
            raise DeckError('infographic rings: value 는 숫자(0~100)')
        dec = len(str(x.get('value')).split('.')[1]) if '.' in str(x.get('value')) else 0
        mc, mh = more(x)
        out += (f'<div class="rg{" hot" if x.get("hot") else ""}{mc}"{A("up", 1)}><div class="rgc"><svg viewBox="0 0 200 200">'
                f'<circle class="trk" cx="100" cy="100" r="86"/><circle class="val" cx="100" cy="100" r="86" data-a="ring" data-step="1" data-v="{max(0, min(100, v)) / 100}"{' style="stroke:transparent"' if v <= 0 else ""}/></svg>'
                f'<div class="rv"><span class="hl" data-a="count" data-step="1" data-to="{v}" data-dec="{dec}" data-sep="0">{attr(x.get("value"))}</span><small>{rt(x.get("unit", "%"), False)}</small></div></div>'
                f'<div class="k">{rt(x.get("label"))}</div>' + (f'<div class="d">{rt(x.get("desc"))}</div>' if x.get('desc') else '') + mh + '</div>')
    return f'<div class="ig-rings" style="--n:{len(it)}">{out}</div>'


def ig_funnel(s, c):
    it = s.get('items') or []
    if not 2 <= len(it) <= 6:
        raise DeckError('infographic funnel: items 2~6개')
    vals = [_num(x.get('value')) for x in it]
    top = max([v for v in vals if v] or [1])
    out = ''
    for j, (x, v) in enumerate(zip(it, vals)):
        # 막대 너비는 값에 비례. 좁아서 글이 안 들어가면 값은 막대 옆에 쓴다
        w = 100 - j * (62 / max(1, len(it) - 1)) if v is None else max(.6, 100 * v / top)
        narrow = ' out' if w < 24 else ''
        mc, mh = more(x)
        out += (f'<div class="fn{mc}"><div class="fb{narrow}" style="--w:{w:.1f}%;--o:{1 - j * .5 / len(it):.2f}"{A("grow", 1, None, .14)}>'
                f'<b>{rt(x.get("value"), False)}{rt(x.get("unit", ""), False)}</b></div>'
                f'<div class="fl"{A("left", 1, None, .14)}><h3>{rt(x.get("label"))}</h3>' + (f'<p>{rt(x.get("desc"))}</p>' if x.get('desc') else '') + '</div>' + mh + '</div>')
    return f'<div class="ig-funnel">{out}</div>'


def ig_cycle(s, c):
    it = s.get('items') or []
    if not 3 <= len(it) <= 6:
        raise DeckError('infographic cycle: items 3~6개')
    aid = c.next_id('ah') if c else 'ah'
    n, R, cx = len(it), 300, 380
    arcs, nodes = '', ''
    for j, x in enumerate(it):
        x = x if isinstance(x, dict) else {'title': x}
        a = -math.pi / 2 + 2 * math.pi * j / n
        a0, a1 = a + .34, a + 2 * math.pi / n - .34
        p0 = (cx + R * math.cos(a0), cx + R * math.sin(a0))
        p1 = (cx + R * math.cos(a1), cx + R * math.sin(a1))
        arcs += f'<path d="M{p0[0]:.1f} {p0[1]:.1f} A{R} {R} 0 0 1 {p1[0]:.1f} {p1[1]:.1f}" marker-end="url(#{aid})"/>'
        X, Y = 50 + 50 * R / cx * math.cos(a), 50 + 50 * R / cx * math.sin(a)
        mc, mh = more(x)
        nodes += (f'<div class="cn{" hot" if x.get("hot") else ""}{mc}" style="left:{X:.2f}%;top:{Y:.2f}%"{A("pop", 1, None, .12)}>'
                  f'<b>{j + 1:02d}</b><h3>{rt(x.get("title"))}</h3>{mh}</div>')
    center = f'<div class="cc"{A("rise")}>{rt(s.get("center"))}</div>' if s.get('center') else ''
    svg = (f'<svg viewBox="0 0 {2 * cx} {2 * cx}"{A("draw", 2, fx="flow")}><defs><marker id="{aid}" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
           f'<path d="M0 0L10 5L0 10z" fill="var(--ac1)" stroke="none"/></marker></defs>{arcs}</svg>')
    descs = ''.join(f'<li{A("left", 2)}><b>{j + 1:02d}</b>{whole((x if isinstance(x, dict) else {}).get("text"), True)}</li>' for j, x in enumerate(it) if isinstance(x, dict) and x.get('text'))
    side = f'<ul class="cdesc">{descs}</ul>' if descs else ''
    return f'<div class="ig-cycle{" wside" if side else ""}"><div class="cwrap">{svg}{center}{nodes}</div>{side}</div>'


def ig_pyramid(s, c):
    it = s.get('items') or []
    if not 2 <= len(it) <= 5:
        raise DeckError('infographic pyramid: items 2~5개 (위 → 아래)')
    n, out = len(it), ''
    for j, x in enumerate(it):
        x = x if isinstance(x, dict) else {'title': x}
        a, b = j / n, (j + 1) / n
        clip = f'polygon({50 - a * 50:.2f}% 0,{50 + a * 50:.2f}% 0,{50 + b * 50:.2f}% 100%,{50 - b * 50:.2f}% 100%)'
        mc, mh = more(x)
        out += (f'<div class="py{mc}"><div class="ps" style="clip-path:{clip};--o:{.55 + .45 * (j + 1) / n:.2f}"{A("up", 1, None, .14)}><b>{rt(x.get("value") or f"{j + 1:02d}", False)}</b></div>'
                f'<div class="pt"{A("left", 1, None, .14)}><h3>{rt(x.get("title"))}</h3>' + (f'<p>{rt(x.get("text"))}</p>' if x.get('text') else '') + '</div>' + mh + '</div>')
    return f'<div class="ig-pyramid" style="--n:{n}">{out}</div>'


def ig_versus(s, c):
    """Compare two values on a shared scale per metric; retain literal values."""
    L, R = s.get('left') or {}, s.get('right') or {}
    rows = s.get('rows') or []
    if not rows or not 1 <= len(rows) <= 6:
        raise DeckError('infographic versus: left·right 이름과 rows 1~6줄 (label, left, right)')
    ln = rt(L.get("name") if isinstance(L, dict) else L, False)
    rn = rt(R.get("name") if isinstance(R, dict) else R, False)
    head_ = (f'<div class="vh" role="row"{A("fade", 1)}>'
             f'<div class="vn l" role="columnheader">{ln}</div><div class="vi" role="columnheader">{builtin_text("비교 항목")}</div>'
             f'<div class="vn r" role="columnheader">{rn}</div></div>')
    out = []
    has_bars = False

    def number(x, unit):
        # Do not turn ranges, mixed units or text containing digits into bars.
        t = str(x).strip()
        if t.endswith('%') and unit == '%':
            t = t[:-1].strip()
        if not re.fullmatch(r'[+]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?', t):
            return None
        v = _num(t)
        return v if v is not None and math.isfinite(v) else None

    def side(x, unit, w, cls):
        text = '' if x is None else (f'{x:,}' if isinstance(x, int) and abs(x) >= 1000 and unit and '년' not in unit else str(x))
        suffix = unit if text.strip() and not text.rstrip().endswith(unit) else ''
        t = (f'<i class="vt" aria-hidden="true"><i class="vf" style="--w:{w:.3f}%"></i></i>' if w is not None else '')
        return (f'<div class="vs {cls}" role="cell">'
                f'<span class="vv">{rt(text, False) or "—"}'
                + (f'<small>{rt(suffix, False)}</small>' if suffix else '') + '</span>' + t + '</div>')

    for x in rows:
        unit = str(x.get('unit') or '').strip()
        a, b = number(x.get('left'), unit), number(x.get('right'), unit)
        bars = a is not None and b is not None
        m = (max(a, b) or 1) if bars else 1
        has_bars |= bars
        mc, mh = more(x)
        out.append(f'<div class="vr{" vb" if bars else ""}{mc}" role="row"{A("versus", 2, None, .105)}>'
                   + side(x.get('left'), unit, a / m * 100 if bars else None, 'l')
                   + f'<div class="vl" role="rowheader">{rt(x.get("label"), False)}</div>'
                   + side(x.get('right'), unit, b / m * 100 if bars else None, 'r') + mh + '</div>')
    key = f'<p class="vk"{A("fade", 2)}>{builtin_text("막대 길이는 같은 항목 안에서만 비교합니다.")}</p>' if has_bars else ''
    return (f'<div class="ig-versus" data-rows="{len(rows)}"><div class="vs-frame" role="table" aria-label="{builtin_text("항목별 비교")}">'
            + head_ + ''.join(out) + '</div>' + key + '</div>')


def ig_matrix(s, c):
    it = s.get('items') or []
    if len(it) != 4:
        raise DeckError('infographic matrix: items 는 4개 (왼위 · 오른위 · 왼아래 · 오른아래)')
    ax = s.get('axes') or {}
    cells = ''.join(card(x if isinstance(x, dict) else {'title': x}, 1, 'pop') for x in it)
    xl = f'<div class="mx-x"{A("fade", 1)}>{rt(ax.get("x"), False)}<i></i></div>' if ax.get('x') else ''
    yl = f'<div class="mx-y"{A("fade", 1)}>{rt(ax.get("y"), False)}<i></i></div>' if ax.get('y') else ''
    return f'<div class="ig-matrix">{yl}<div class="mx">{cells}</div>{xl}</div>'


def _dicts(it):
    return [x if isinstance(x, dict) else {'title': x} for x in it]


def ig_stairs(s, c):
    """계단: 한 칸씩 올라가 마지막 칸에 깃발. 순서가 있고 뒤로 갈수록 완성에 가까워지는 일."""
    it = _dicts(s.get('items') or [])
    if not 3 <= len(it) <= 6:
        raise DeckError('infographic stairs: items 3~6개 (낮은 칸 → 높은 칸)')
    n, out = len(it), ''
    for j, x in enumerate(it):
        mc, mh = more(x)
        flag = '<svg class="fl" viewBox="0 0 60 90"><path d="M8 90V6"/><path class="f" d="M8 8l46 17L8 42z"/></svg>' if j == n - 1 else ''
        out += (f'<div class="sr{" hot" if x.get("hot") else ""}{mc}" style="--h:{.2 + .8 * j / (n - 1):.3f};--m:{round(100 * j / (n - 1))}%">'
                f'<div class="sl"{A("up", 1, None, .16)}><b>{j + 1}</b><h3>{rt(x.get("title"))}</h3>' + (f'<p>{rt(x.get("text"))}</p>' if x.get('text') else '')
                + f'</div><div class="sb"{A("up", 1, None, .16, "stair")}>{flag}</div>{mh}</div>')
    return f'<div class="ig-stairs" style="--n:{n}">{out}</div>'


def ig_branch(s, c):
    """갈래길: 시작 → 물음 → 갈래 2~4개(각 0~2단계) → 끝."""
    ps = s.get('paths') or []
    if not 2 <= len(ps) <= 4 or not all(isinstance(p, dict) for p in ps) or not s.get('ask'):
        raise DeckError('infographic branch: ask(물음)와 paths 2~4개 (label, steps, text)')
    W, H, n = 1620, 640, len(ps)
    start, end = s.get('start'), s.get('end')
    qx, x0, x1, cy = (400 if start else 150), (590 if start else 340), (1370 if end else W - 20), H / 2
    ys = [H * (j + .5) / n for j in range(n)]
    # 갈래 이름은 선 위, 상자 앞에 — 긴 이름('아니오' '조건부')이 상자에 닿지 않게 그만큼 띄운다
    em = lambda t: sum(.58 if ord(ch) < 128 else 1 for ch in t)   # noqa: E731
    lw = max((em(w_) for p in ps for w_ in str(p.get('label') or '').split()), default=0)
    lf = 34 if lw <= 4 else 26
    gap = max(60, round(lw * lf) + 26)
    most = max(len(p['steps']) if isinstance(p.get('steps'), list) else 1 for p in ps)
    if end or any(p.get('text') for p in ps):
        wide = {1: 420, 2: 280 - max(0, gap - 74) / 2 if end else 280}
    else:                                                       # 끝도 풀이도 없으면 상자가 남은 자리를 채운다
        wide = {k: min(700, (W - x0 - gap - (most - 1) * 36) / most) for k in (1, 2)}
    lines, boxes = '', ''
    at = lambda x, y, w: f'left:{x / W * 100:.2f}%;top:{y / H * 100:.2f}%;width:{w}px'   # noqa: E731
    if start:
        x = start if isinstance(start, dict) else {'title': start}
        lines += f'<path d="M230 {cy}H{qx - 100}"/>'
        boxes += f'<div class="bn s" style="{at(120, cy, 236)}"{A("pop")}><h3>{rt(x.get("title"))}</h3>' + (f'<p>{rt(x["text"])}</p>' if x.get('text') else '') + '</div>'
    boxes += f'<div class="bq" style="{at(qx, cy, 212)}"{A("pop")}><i></i><h3{' class="long"' if len(str(s["ask"])) > 10 else ''}>{rt(s["ask"], False)}</h3></div>'
    for j, p in enumerate(ps):
        y, st = ys[j], p.get('steps') or []
        st = _dicts(st if isinstance(st, list) else [st])
        if not 1 <= len(st) <= 2:
            raise DeckError('infographic branch: 갈래마다 steps 1~2개')
        w = round(wide[len(st)])
        right = x0 + gap + len(st) * w + (len(st) - 1) * 36          # 마지막 상자의 오른쪽 끝
        lines += f'<path d="M{qx + 100} {cy}C{qx + 160} {cy} {x0 - 60} {y} {x0} {y}H{x1 - 110 if end else right - 20}' + (f'C{x1 - 50} {y} {x1 - 40} {cy} {x1 + 20} {cy}' if end else '') + '"/>'
        for k, x in enumerate(st):
            cx = x0 + gap + w / 2 + k * (w + 36)
            mc, mh = more(x)
            boxes += f'<div class="bn{" hot" if x.get("hot") or p.get("hot") else ""}{mc}" style="{at(cx, y, w)}"{A("up", 1, None, .12)}><h3>{rt(x.get("title"))}</h3>{mh}</div>'
        if p.get('label'):
            boxes += f'<b class="bl" style="{at(x0 + (gap - 12) / 2, y - 16, max(48, round(lw * lf) + 6))}{";font-size:26px" if lf < 34 else ""}"{A("fade", 1)}>{rt(p["label"], False)}</b>'
        if p.get('text'):
            rows_ = max(int(sum(.3 if ch == ' ' else 1 for ch in str(x.get('title') or '')) * 26 // (w - 46)) + 1 for x in st)      # 상자 글이 접히면 풀이도 그만큼 아래로
            tx = (x0 + gap + 305, y + 50 + 18 * (rows_ - 1), 610) if end else (right + 40 + (W - right - 40) / 2, y, W - right - 40)      # 끝이 없으면 풀이를 상자 오른쪽에
            boxes += f'<p class="bt{"" if end else " r"}" style="{at(*tx)}"{A("fade", 1)}>{rt(p["text"])}</p>'
    if end:
        boxes += f'<div class="be" style="{at(x1 + 110, cy, 200)}"{A("pop", 2)}><h3{' class="long"' if len(str(end).replace(chr(10), '')) > 8 or max(map(len, str(end).split())) > 5 else ''}>{rt(end)}</h3></div>'
    return f'<div class="ig-branch"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none"{A("draw", 1, fx="flow")}>{lines}</svg>{boxes}</div>'


def ig_lanes(s, c):
    """역할 레인: 누가(줄) × 언제(칸) 무엇을 하나."""
    cols, rows = s.get('cols') or [], s.get('rows') or []
    if not 2 <= len(cols) <= 7 or not 2 <= len(rows) <= 5:
        raise DeckError('infographic lanes: cols 2~7개, rows 2~5줄 (name, cells)')
    out = f'<div class="lh"{A("fade", 1)}><span></span>' + ''.join(f'<div class="lc"><b>{j + 1}</b>{rt(x)}</div>' for j, x in enumerate(cols)) + '</div>'
    for j, r in enumerate(rows):
        cells = r.get('cells') if isinstance(r, dict) else None
        if isinstance(cells, dict):                    # {3: 글} — 칸 번호(1부터)로 쓴 꼴
            cells = {_parse_int(k, 0, 'lanes: cells 의 열쇠는 칸 번호'): v for k, v in cells.items()}
            if any(not 1 <= k <= len(cols) for k in cells):
                raise DeckError(f'lanes: 칸 번호는 1~{len(cols)}')
            cells = [cells.get(k + 1) for k in range(len(cols))]
        if not isinstance(cells, list) or len(cells) > len(cols):
            raise DeckError(f'lanes {j + 1}줄: cells 는 칸 {len(cols)}개 이하의 목록이거나 {{칸 번호: 글}}')
        tds = ''.join(f'<div class="lc{" on" if v else ""}">' + (f'<i{A("pop", 1, None, .05, "drop")}></i><p{A("fade", 1, None, .02)}>{rt(v)}</p>' if v else '') + '</div>' for v in cells + [None] * (len(cols) - len(cells)))
        out += f'<div class="lr l{j + 1}{" hot" if r.get("hot") else ""}"><div class="ln"{A("left", 1, None, .05)}>{rt(r.get("name"), False)}</div>{tds}</div>'
    longest = max(sum(.35 if ch.isascii() else 1 for ch in str(r.get('name') or '')) for r in rows if isinstance(r, dict))
    nm = max(220, min(330, round(longest * 25 + 66)))      # 이름표가 첫 칸을 덮지 않게. 더 길면 두 줄로
    return f'<div class="ig-lanes" style="--n:{len(cols)};--nm:{nm}px">{out}</div>'


def ig_parts(s, c):
    """해부도: 왼쪽 문서(또는 물건)의 부분마다 선을 그어 오른쪽에 풀이."""
    it = _dicts(s.get('items') or [])
    if not 3 <= len(it) <= 8:
        raise DeckError('infographic parts: items 3~8개 (title, text, badge)')
    n, H, W = len(it), 660, 1620
    top, step = 96, (H - 96 - 24) / n
    lines = ''.join(f'<path d="M560 {top + step * (j + .5):.0f}C640 {top + step * (j + .5):.0f} 640 {H * (j + .5) / n:.0f} 720 {H * (j + .5) / n:.0f}"/>' for j in range(n))
    strips = ''.join(f'<div data-p="{j + 1}" class="ap{" hot" if x.get("hot") else ""}"{A("left", 1, None, .08)}><b>{j + 1}</b><span>{rt(x.get("title"), False)}</span></div>' for j, x in enumerate(it))
    anns = ''
    for j, x in enumerate(it):
        mc, mh = more(x)
        anns += (f'<div data-p="{j + 1}" class="an{mc}"{A("up", 2, None, .08)}><b>{j + 1}</b><div><div class="ah"><h3>{rt(x.get("title"))}</h3>' + (f'<em>{rt(x["badge"], False)}</em>' if x.get('badge') else '') + '</div>'
                 + (f'<p>{rt(x["text"])}</p>' if x.get('text') else '') + f'</div>{mh}</div>')
    return (f'<div class="ig-parts" style="--n:{n}"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none"{A("draw", 1, fx="flow")}>{lines}</svg>'
            f'<div class="ad"{A("up")}><h4>{rt(s.get("doc") or builtin_text("구성"), False)}</h4>{strips}</div><div class="as">{anns}</div></div>')


def ig_gantt(s, c):
    """추진 일정: 할 일(줄)마다 언제부터 언제까지인지 막대로. 한때에 끝나는 일은 at 으로 마름모."""
    cols, rows = [str(x) for x in s.get('cols') or []], s.get('rows') or []
    n = len(cols)
    if not 2 <= n <= 12 or not 1 <= len(rows) <= 8 or not all(isinstance(r, dict) for r in rows):
        raise DeckError('infographic gantt: cols 2~12칸, rows 1~8줄 (name, from, to 또는 at)')
    names = [x.strip() for x in cols]

    def spot(v, what):
        """칸 이름(3월) 또는 칸 번호(1부터, 2.5 = 둘째 칸 가운데) → 번호"""
        if str(v).strip() in names:
            return names.index(str(v).strip()) + 1
        k = _parse_float(v, f'gantt: {what} 는 칸 번호나 칸 이름({names[0]} …)')
        if not 1 <= k < n + 1:
            raise DeckError(f'gantt: {what} 는 1~{n} 사이의 칸 번호')
        return k
    pct = lambda v: f'{v / n * 100:.3f}%'                       # noqa: E731
    end = lambda b: b if b == int(b) else b - 1                 # noqa: E731  (3 = 셋째 칸 끝까지, 3.5 = 셋째 칸 가운데까지)
    out = f'<div class="gh"{A("fade", 1)}><span></span><div class="gc">' + ''.join(f'<b>{rt(x, False)}</b>' for x in cols) + '</div></div>'
    for j, r in enumerate(rows):
        st = str(r.get('status') or '').strip()
        if st and st not in STATUS:
            raise DeckError(f'gantt: status 는 {", ".join(STATUS)} 중 하나')
        note_ = f'<em>{rt(r["text"], False)}</em>' if r.get('text') else ''
        if r.get('at') is not None:
            k = spot(r['at'], 'at')
            x = k - .5 if k == int(k) else k - 1
            side = ' l' if x > n * .62 else ''
            bar = f'<div class="gm{side}" style="left:{pct(x)}"><i{A("pop", 1, None, .05, "drop")}></i><span{A("fade", 1, None, .02)}>{note_}</span></div>' if note_ else f'<div class="gm" style="left:{pct(x)}"><i{A("pop", 1, None, .05, "drop")}></i></div>'
        else:
            spans = r.get('bars') or [[r.get('from'), r.get('to', r.get('from'))]]
            bar = ''
            for a, b in spans:
                if a is None:
                    raise DeckError(f'gantt {j + 1}줄: from · to(기간) 또는 at(한때)이 필요합니다')
                a, b = spot(a, 'from'), spot(b, 'to')
                x0, x1 = a - 1, end(b)
                if x1 <= x0:
                    raise DeckError(f'gantt {j + 1}줄: to 가 from 보다 앞입니다')
                bar += f'<div class="gb" style="left:{pct(x0)};width:{pct(x1 - x0)}"{A("grow", 1, None, .07)} data-o="0% 50%"></div>'
            if note_:                                               # 풀이는 막대 뒤 빈 곳에, 자리가 없으면 앞에
                e0, e1 = spot(spans[0][0], 'from') - 1, end(spot(spans[-1][1], 'to'))
                w = min(.9, len(str(r['text'])) * 24 / 1300) * n    # 글이 차지할 칸 수(어림)
                pos = f'left:{pct(e1)}' if e1 + w <= n else (f'right:{pct(n - e0)}' if e0 >= w else f'left:{pct(e0)}')
                inn = ' in' if e1 + w > n and e0 < w else ''
                bar += f'<div class="gt{inn}" style="{pos}"{A("fade", 1, None, .02)}>{note_}</div>'
        out += (f'<div class="gr{" hot" if r.get("hot") else ""}{" s-" + st if st else ""}"><div class="gn"{A("left", 1, None, .05)}>{rt(r.get("name"), False)}'
                + (f'<small>{builtin_text(STATUS[st])}</small>' if st else '') + f'</div><div class="gg">{bar}</div></div>')
    now = ''
    if s.get('now') is not None:
        k = spot(s['now'], 'now')
        now = f'<div class="gw"><i style="left:{pct(k - .5 if k == int(k) else k - 1)}"{A("fade", 2)}><b>{builtin_text("지금")}</b></i></div>'
    even = '' if any(r.get('hot') or r.get('status') for r in rows) else ' even'      # 가릴 줄이 없으면 모두 진하게
    return f'<div class="ig-gantt{even}" data-rows="{len(rows)}" style="--n:{n}">{now}{out}</div>'


def ig_hierarchy(s, c):
    """추진 체계·조직도: 위(1~2단) → 갈래 2~5개, 갈래마다 맡은 일. aside 는 옆에서 돕는 곳(점선)."""
    top = s.get('top')
    top = _dicts(top if isinstance(top, list) else [top]) if top else []
    gs = _dicts(s.get('groups') or [])
    if not 1 <= len(top) <= 2 or not 2 <= len(gs) <= 5:
        raise DeckError('infographic hierarchy: top(1~2단)과 groups 2~5개 (title, text, items)')
    for g in gs:
        if len(g.get('items') or []) > 5:
            raise DeckError('infographic hierarchy: groups 의 items 는 5개까지')
    W, n = 1620, len(gs)
    bh, gap = 104, 44                                             # 위 상자 높이와 사이
    y = [j * (bh + gap) for j in range(len(top))]
    yb = y[-1] + bh                                               # 마지막 위 상자의 아래
    yg = yb + 84                                                  # 갈래가 시작하는 높이
    lines = ''.join(f'<path d="M{W / 2} {a + bh}V{b}"/>' for a, b in zip(y, y[1:]))
    xs = [W * (j + .5) / n for j in range(n)]
    lines += ''.join(f'<path d="M{W / 2} {yb}V{yb + 42}H{x:.0f}V{yg}"/>' for x in xs)
    boxes = ''
    for j, x in enumerate(top):
        mc, mh = more(x)
        boxes += f'<div class="hb t{j + 1}{mc}" style="top:{y[j]}px;height:{bh}px"{A("pop", 0 if j == 0 else 1)}><h3>{rt(x.get("title"), False)}</h3>' + (f'<p>{rt(x["text"], False)}</p>' if x.get('text') else '') + f'{mh}</div>'
    aside = s.get('aside')
    if aside:
        x = aside if isinstance(aside, dict) else {'title': aside}
        boxes += f'<svg class="dash" viewBox="0 0 {W} {yg}" style="height:{yg}px"{A("fade", 1)}><path d="M{W / 2 + 230} {y[-1] + bh / 2}H1190"/></svg>'
        boxes += f'<div class="hb as" style="top:{y[-1]}px;height:{bh}px"{A("left", 1)}><h3>{rt(x.get("title"), False)}</h3>' + (f'<p>{rt(x["text"], False)}</p>' if x.get('text') else '') + '</div>'
    cols = ''
    for g in gs:
        mc, mh = more(g)
        li = ''.join(f'<li>{rt(v)}</li>' for v in g.get('items') or [])
        cols += (f'<div class="hg{" hot" if g.get("hot") else ""}{mc}"{A("up", 1, None, .1)}><div class="hh"><h3>{rt(g.get("title"))}</h3>' + (f'<p>{rt(g["text"])}</p>' if g.get('text') else '')
                 + '</div>' + (f'<ul>{li}</ul>' if li else '') + f'{mh}</div>')
    return (f'<div class="ig-hier" style="--n:{n};padding-top:{yg}px"><svg viewBox="0 0 {W} {yg}" style="height:{yg}px"{A("draw", 1, fx="flow")}>{lines}</svg>{boxes}<div class="hs">{cols}</div></div>')


IG = {'ratio': ig_ratio, 'rings': ig_rings, 'funnel': ig_funnel, 'cycle': ig_cycle, 'pyramid': ig_pyramid, 'versus': ig_versus, 'matrix': ig_matrix,
      'stairs': ig_stairs, 'branch': ig_branch, 'lanes': ig_lanes, 'parts': ig_parts, 'gantt': ig_gantt, 'hierarchy': ig_hierarchy}


def L_infographic(s, c):
    kind = s.get('type')
    if kind not in IG:
        raise DeckError(f'infographic.type 은 {" · ".join(IG)} 중 하나')
    g = IG[kind](s, c)
    side = '' if kind in ('versus', 'cycle', 'stairs', 'branch', 'lanes', 'parts', 'gantt', 'hierarchy') else side_list(s, 3)
    if side:
        return head(s) + bd(f'<div class="split" style="--cols:1.5fr 1fr">{g}{side}</div>') + note(s, 4)
    return head(s) + bd(g) + note(s, 4)


# ---------------------------------------------------------------- 기관 소개(건물 사진이 지어지는 인트로)
ORG_PHASES = ['기초', '골조', '슬래브', '외피', '지붕', '조경·완공']


def L_org(s, c):
    """기관 소개: 왼쪽 기관 정보(제목·영문·설명·facts·chips), 오른쪽 건물 사진이
    설계선 → 골조 → 층 → 외피 → 지붕 → 완공 순서로 지어진다(진행 판 포함)."""
    src = s.get('photo') or s.get('image') or s.get('src')
    d = image_data(src, c.base, c.warn)
    facts = s.get('facts') or []
    if isinstance(facts, dict):
        facts = [[k, v] for k, v in facts.items()]
    if len(facts) > 6:
        raise DeckError('org: facts 는 6개까지')
    chips = s.get('chips') or []
    if len(chips) > 8:
        raise DeckError('org: chips 는 8개까지')
    phases = s.get('phases') or [builtin_text(p) for p in ORG_PHASES]
    if not 3 <= len(phases) <= 6:
        raise DeckError('org: phases 는 3~6개')
    k = f'<div class="kicker"{A("left")}>{whole(s.get("kicker"))}</div>' if s.get('kicker') else ''
    t = f'<h2 class="title"{A("lines")}>{rt(s.get("title"))}</h2>'
    en = f'<p class="en"{A("up")}>{rt(s["en"], False)}</p>' if s.get('en') else ''
    lead = f'<p class="lead"{A("up")}>{rt(s["lead"])}</p>' if s.get('lead') else ''
    fx = ''
    for f in facts:
        f = list(f) if isinstance(f, (list, tuple)) else [f.get('label'), f.get('value'), f.get('note')] if isinstance(f, dict) else [f, '']
        sm = f' <small>{rt(f[2], False)}</small>' if len(f) > 2 and f[2] else ''
        fx += f'<dt>{rt(f[0], False)}</dt><dd>{rt(f[1], False)}{sm}</dd>'
    fx = f'<dl class="ofacts"{A("up", 1)}>{fx}</dl>' if fx else ''
    ch = ''.join(f'<span class="chip{" on" if j == 0 else ""}">{whole(x)}</span>' for j, x in enumerate(chips))
    ch = f'<div class="ochips"{A("up", 1)}>{ch}</div>' if ch else ''
    left = f'<div class="orgL">{k}{t}{en}{lead}{fx}{ch}</div>'
    bspec = s.get('building') if isinstance(s.get('building'), dict) else {}
    if not bspec and not d:
        raise DeckError('org: building(건물 값) 또는 photo(사진) 중 하나는 있어야 합니다')
    if bspec:
        c.need.add('org3d')
        bs = dict(bspec)
        bs.setdefault('sign', s.get('sign') or re.sub(r'(\*\*|==|\n)', ' ', str(s.get('title') or '')).strip())
        tags = ''.join(f'<span class="otag">{rt(x, False)}</span>' for x in (s.get('tags') or [])[:2])
        bg = f'<img class="b3dph" src="{d}" alt="">' if d else ''
        fig = (f'<figure class="bld is3d"{A("build")} data-building="{attr(json.dumps(bs, ensure_ascii=False))}" '
               f'aria-label="{attr(s.get("caption") or s.get("title"))}{builtin_text(" 3D 모형")}">{bg}<i class="veil"></i>{tags}</figure>')
    else:
        fig = f'<figure class="bld"{A("build")}><img class="b3dph" src="{d}" alt="{attr(s.get("caption") or s.get("title"))}"></figure>'
    name = rt(s.get('caption') or builtin_text('짓는 중'), False)
    ph = ''.join(f'<div><small>{j + 1:02d}</small>{rt(x, False)}</div>' for j, x in enumerate(phases))
    hint = f'<div class="cap"><span>{builtin_text("드래그 · 360° 항공 시점")}</span></div>' if bspec else ''
    ui = (f'<div class="bui" aria-hidden="true"><div class="hd"><span>{name}</span><b class="pct">0%</b></div>'
          f'<div class="phases" style="--n:{len(phases)}">{ph}</div>{hint}</div>')
    return f'<div class="org">{left}</div>{fig}{ui}' + note(s, 2)


RENDER = {k: globals()['L_' + k] for k in LAYOUTS}


# ---------------------------------------------------------------- 조립
def read(p, mode='r'):
    with open(p, mode, **({} if 'b' in mode else {'encoding': 'utf-8'})) as f:
        return f.read()


def b64(p):
    return base64.b64encode(read(p, 'rb')).decode()


def plain_font(path):
    """woff2 를 푼 글꼴의 경로. 푸는 데만 몇 초가 걸려 사용자 캐시 폴더(~/.cache/html-deck)에 한 번만 풀어 둔다.
    폴더를 쓸 수 없으면 원본 경로를 그대로 돌려준다(느릴 뿐 결과는 같음). HTML_DECK_CACHE=off 로 끔."""
    root = os.environ.get('HTML_DECK_CACHE') or os.path.join(os.environ.get('XDG_CACHE_HOME') or os.path.join(os.path.expanduser('~'), '.cache'), 'html-deck')
    if root == 'off':
        return path
    tmp = None
    try:
        with open(path, 'rb') as f:
            key = hashlib.sha256(f.read()).hexdigest()[:20]
        full = os.path.join(root, f'{os.path.splitext(os.path.basename(path))[0]}-{key}.ttf')
        if os.path.isfile(full):
            return full
        from fontTools.ttLib import TTFont
        os.makedirs(root, exist_ok=True)
        f = TTFont(path)
        f.flavor = None
        fd, tmp = tempfile.mkstemp(dir=root, suffix='.tmp')
        with os.fdopen(fd, 'wb') as o:
            f.save(o)
        os.replace(tmp, full)                                  # 여러 빌드가 함께 돌아도 반쯤 쓴 파일을 읽지 않게
        return full
    except OSError:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)
        return path


@functools.lru_cache(maxsize=16)      # 같은 원고를 여러 테마로 만들 때 되풀이하지 않게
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
    f = TTFont(plain_font(path))
    sub = subset.Subsetter(options=opt)
    sub.populate(text=''.join(chars))
    sub.subset(f)
    buf = io.BytesIO()
    f.flavor = 'woff2'
    f.save(buf)
    return buf.getvalue(), True


def script(code):
    return '<script>' + re.sub(r'</script', r'<\\/script', code, flags=re.I) + '</script>\n'


def fix_keys(x):
    """YAML 1.1은 no·yes·on·off 키를 참/거짓으로 읽는다 → 글자 키로 되돌림."""
    if isinstance(x, dict):
        return {({False: 'no', True: 'yes'}.get(k, k) if isinstance(k, bool) else k): fix_keys(v) for k, v in x.items()}
    if isinstance(x, list):
        return [fix_keys(v) for v in x]
    return x


def load_template(D, base, path=None):
    """맞춤 템플릿(scripts/tailor.py) — 원고에 직접 쓴 값이 늘 이긴다. 바탕 테마의 기준은 그대로."""
    path = path or D.get('template')
    if not path:
        return {}
    full = path if os.path.isabs(path) else os.path.join(base, path)
    if not os.path.isfile(full):
        raise DeckError(f'template 파일이 없습니다: {path}')
    import tailor
    try:
        tpl = tailor.check_template(fix_keys(deckyaml.load(read(full)) or {}))
    except ValueError as e:
        raise DeckError(str(e))
    for k in ('hover', 'cursor', 'speed', 'hold', 'steps', 'signature', 'intro', 'link', 'quality', 'accent'):
        if k in tpl and k not in D:
            D[k] = tpl[k]
    return tpl


MOTION_EASES = ('enter', 'settle', 'exit', 'move', 'draw', 'wipe', 'soft')


def check_motion(m, theme):
    """theme.json 의 motion: 빠르기(tempo)와 곡선 이름만 바꿀 수 있음 (engine/motion.js)"""
    bad = [k for k in m if k != 'tempo' and k not in MOTION_EASES]
    if bad:
        raise DeckError(f'{theme}: theme.json motion 에 없는 이름 {", ".join(bad)} (tempo · {" · ".join(MOTION_EASES)})')
    if not .7 <= float(m.get('tempo', 1)) <= 1.4:
        raise DeckError(f'{theme}: motion.tempo 는 0.7~1.4')
    return m


TOP = ['title', 'theme', 'template', 'accent', 'footer', 'hold', 'speed', 'steps', 'intro', 'hover', 'cursor', 'signature', 'fit', 'link', 'proof', 'quality', 'minutes', 'lang', 'slides']   # 원고 맨 위에 쓰는 칸


class Seen(dict):
    """원고 칸 묶음. 어떤 칸을 찾아봤는지 적어 두었다가, 아무도 찾지 않은 칸(오타·이 레이아웃에 없는 칸)을 알려 준다."""
    def __init__(self, d, asked=None):
        super().__init__({k: seen_all(v) for k, v in d.items()})
        self.asked = set() if asked is None else asked

    def get(self, k, default=None):
        self.asked.add(k)
        return super().get(k, default)

    def __getitem__(self, k):
        self.asked.add(k)
        return super().__getitem__(k)

    def __contains__(self, k):
        self.asked.add(k)
        return super().__contains__(k)

    def items(self):
        self.asked.update(self.keys())
        return super().items()

    def copy(self):
        c = Seen({}, self.asked)
        c.update(self)
        return c


def seen_all(v):
    return Seen(v) if isinstance(v, dict) else [seen_all(x) for x in v] if isinstance(v, list) else v


def unused(v, where=''):
    """쓰이지 않은 칸 → 알림 글 목록. 비슷한 이름이 있으면 함께 적는다."""
    out = []
    if isinstance(v, Seen):
        for k in v.keys():
            x = dict.__getitem__(v, k)
            if k in v.asked:
                out += unused(x, f'{where} {k}' if isinstance(x, (dict, list)) else where)
            elif x not in (None, '', [], {}):
                near = difflib.get_close_matches(str(k), [str(a) for a in v.asked if a not in v.keys()], 1, .6)
                out.append(f'{where.strip()}{" — " if where.strip() else ""}"{k}" 칸은 화면에 나오지 않습니다' + (f' ("{near[0]}" 를 쓰려던 것인가요?)' if near else ''))
    elif isinstance(v, list):
        for j, x in enumerate(v, 1):
            out += unused(x, f'{where} {j}번째')
    return out


PEAKS = {'big': None, 'photos': 'photos', 'cards': 'cards', 'steps': 'items', 'stats': 'items', 'agenda': 'items'}


def peaked(s, lay, i, warn):
    """peak: true — 이 발표의 결정적 장. 핵심(hot 항목, 없으면 마지막 항목 · big 은 큰 숫자)이 크게 떴다가 제자리에 앉는다."""
    p = s.get('peak')
    if p in (None, False, ''):
        return ''
    if p is not True:
        raise DeckError('peak 는 true 만 씁니다. 크게 띄울 항목에는 hot: true 를 답니다')
    it = s.get(PEAKS[lay]) if PEAKS.get(lay) else None
    if lay not in PEAKS or (lay == 'big' and s.get('value') in (None, '')) or s.get('years') is not None or (lay != 'big' and len(it or []) < (1 if lay == 'photos' else 2)) or (lay == 'photos' and (s.get('film') or s.get('spread'))):
        warn(f'{i}장({lay}): peak 는 큰 값이 있는 big, 사진 1~4장의 photos(film·spread 제외), 항목이 둘 이상인 {" · ".join(k for k in PEAKS if k not in ("big", "photos"))} 에서만 됩니다')
        return ''
    if s.get('point') not in (None, False, ''):
        warn(f'{i}장({lay}): peak 와 point 는 함께 쓰지 않습니다 — point 만 적용했습니다')
        return ''
    hot = [k for k, x in enumerate(it or [], 1) if isinstance(x, dict) and x.get('hot')]
    if len(hot) > 1:
        warn(f'{i}장({lay}): hot 이 여럿이라 첫 번째만 크게 띄웁니다')
    return f' data-peak="{hot[0] if hot else len(it or [1])}"'


def build(deck_path, out_path=None, theme=None, warn=print, minimal_font=True, template=None):
    base = os.path.dirname(os.path.abspath(deck_path))
    try:
        D = fix_keys(deckyaml.load(read(deck_path), warn) or {})
    except ValueError as e:
        raise DeckError(str(e))
    if not isinstance(D, dict):
        raise DeckError('원고는 "title: …" 과 "slides:" 로 시작해야 합니다')
    tpl = load_template(D, base, template)
    theme = theme or D.get('theme') or tpl.get('base') or 'stage'
    if theme not in THEME_NAMES:
        raise DeckError(f'theme 은 {", ".join(THEME_NAMES)} 중 하나')
    with open(os.path.join(THEMES, theme, 'theme.json'), encoding='utf-8') as f:
        T = json.load(f)
    slides = D.get('slides') or []
    if not slides:
        raise DeckError('slides 가 비어 있습니다')
    for k in D:
        if k not in TOP:
            near = difflib.get_close_matches(str(k), TOP, 1, .6)
            warn(f'원고 맨 위의 "{k}" 칸은 쓰이지 않습니다' + (f' ("{near[0]}" 를 쓰려던 것인가요?)' if near else ''))
    LANG[0] = deck_lang(D, slides)
    c = Ctx(base, warn)
    c.need.update(T.get('lib', []))
    secs, opened = [], ({}, None)
    for i, s in enumerate(slides, 1):
        if not isinstance(s, dict):
            raise DeckError(f'{i}장: 장은 "- layout: cards" 처럼 칸 묶음으로 씁니다 (지금은 글: {str(s)[:40]})')
        s = forgive.tidy(s)
        lay = s.get('layout')
        if lay not in RENDER:
            if not lay:
                raise DeckError(f'{i}장("{str(s.get("title") or "")[:30]}"): layout 칸이 없습니다 ({", ".join(LAYOUTS)})')
            near = difflib.get_close_matches(str(lay), LAYOUTS, 1, .6)
            raise DeckError(f'{i}장: layout "{lay}" 은 없습니다' + (f' — "{near[0]}" 를 쓰려던 것인가요?' if near else '') + f' ({", ".join(LAYOUTS)})')
        s = seen_all(s)
        s.asked.update(('layout', 'title', 'notes'))
        if isinstance(s.get('building'), dict):
            s['building'] = dict(s['building'])                   # 건물 값은 3D 엔진이 읽는다
        try:
            cov = ''
            if lay == 'cover':
                c.cover = cover_plan(s, T.get('cover') or {}, theme, warn, i)
                cov = f' data-cover="{c.cover[0]}"'
                if i == 1:
                    opened = (s, c.cover)
            elif lay == 'ending':
                c.echo = echo_plan(s, opened[0], opened[1], T.get('cover') or {}, warn, i) if i == len(slides) else None
                cov = f' data-end="{c.echo["layout"]}"' if c.echo else ''
            inner = inline_pics(RENDER[lay](s, c), c)
            pic = back_photo(s, c) if lay in ON_PHOTO and s.get('photo') else ''
            if lay in ('cover', 'section') and s.get('front'):
                inner += front_photo(s, c, i)
            pt, pta, marks = pointed(s, lay, inner, i, warn)
            inner += marks
            pk = peaked(s, lay, i, warn)
            wide = ' wide' if wide_title(s, lay, theme, warn, i, pic) else ''
        except DeckError as e:
            many = next((len(s.get(k)) for k in ('cards', 'items', 'rows', 'photos') if isinstance(s.get(k), list)), None)
            raise DeckError(f'{i}장({lay}) — {e}' + (f' (지금 {many}개' + (' — 장을 나누세요)' if many > 4 else ')') if many is not None and re.search(r'\d~\d+(장|개|줄)', str(e)) else ''))
        except (AttributeError, TypeError, KeyError, ValueError, IndexError) as e:
            raise DeckError(f'{i}장({lay}) — 칸의 모양이 다릅니다. 이렇게 쓰세요: {forgive.SHAPE.get(lay, "references/WRITING.md 의 예")} [{type(e).__name__}: {e}]')
        title = unmark(s.get('title') or (s.get('label') if lay == 'statement' else '') or s.get('text') or s.get('kicker') or lay, ' ')
        notes = rt(s.get('notes'), False) if s.get('notes') else ''
        for n in sorted(NO_ICON):
            near = difflib.get_close_matches(n, ICONS, 3, .5)
            warn(f'{i}장({lay}) 아이콘 "{n}" 은 없어서 별을 넣었습니다' + (f' (비슷한 것: {", ".join(near)})' if near else ''))
        NO_ICON.clear()
        for w in unused(s):
            warn(f'{i}장({lay}) {w}')
        secs.append(f'<section class="slide L-{lay}{" on-pic" if pic else ""}{" has-front" if "frontpic" in inner else ""}{wide}{pt}" data-layout="{lay}"{cov}{pta}{pk} data-title="{attr(title[:40])}" data-notes="{attr(notes)}">{pic}{inner}</section>')
    if theme == 'maker' and any(' data-peak=' in x[:200] for x in secs):
        warn('maker 테마는 커서가 글을 직접 치므로 peak 연출은 나오지 않습니다')
    if LANG[0] == 'ko' and D.get('proof') is not False:
        for w in proof.check([forgive.tidy(s) for s in slides]):
            warn('글: ' + w)
    peaks = sum(' data-peak=' in x[:200] for x in secs)
    if peaks > 3:
        warn(f'peak 장이 {peaks}개입니다 — 결정적인 두세 장에만 써야 도드라집니다')
    # 화면에 쓰인 글자 → 폰트 줄이기 (footer·HUD 고정 문구 포함)
    visible = re.sub(r'<[^>]+>', ' ', ''.join(secs)) + html.unescape(''.join(secs)) + str(D.get('footer') or '') + ('빠른 이동메모 없음' if LANG[0] == 'ko' else 'Go to slideNo notesUnit:Rotate for a larger viewSwipe to move')
    font, did = subset_font(os.path.join(VENDOR, 'PretendardVariable.woff2'), visible) if minimal_font else (read(os.path.join(VENDOR, 'PretendardVariable.woff2'), 'rb'), False)
    css = read(os.path.join(ENGINE, 'deck.css'))
    css = css.replace('var(--font-pretendard)', 'url(data:font/woff2;base64,' + base64.b64encode(font).decode() + ')')
    if T.get('base'):      # 같은 짜임을 나눠 쓰는 테마: 바탕 테마의 규칙을 제 이름으로 바꿔 먼저 싣고, 제 색으로 덮는다
        css += '\n' + read(os.path.join(THEMES, T['base'], 'tokens.css')).replace(f'data-theme={T["base"]}', f'data-theme={theme}')
    css += '\n' + read(os.path.join(THEMES, theme, 'tokens.css'))
    css += '\n' + read(os.path.join(ENGINE, 'comparison.css'))
    for fnt in T.get('fonts', []):
        # "글꼴.woff2"(옛 방식: SerifEmb 700) 또는 {"file", "family", "weight"}
        fd = fnt if isinstance(fnt, dict) else {'file': fnt, 'family': 'SerifEmb', 'weight': '700'}
        fp = os.path.join(THEMES, theme, fd['file'])
        data = subset_font(fp, visible)[0] if minimal_font else read(fp, 'rb')
        css += f"\n@font-face{{font-family:'{fd['family']}';src:url(data:font/woff2;base64,{base64.b64encode(data).decode()}) format('woff2');font-weight:{fd.get('weight', '400')};font-display:block}}"
    toks = dict(tpl.get('tokens') or {})
    if toks and tpl.get('accent') and theme != tpl.get('base'):
        # 템플릿 색은 바탕 테마의 바탕색에 대비를 맞춘 값 — 다른 테마로 만들 땐 그 바탕에 다시 맞춘다
        import tailor
        toks.update(tailor.palette(str(tpl['accent']), theme))
    if D.get('accent') and D.get('accent') != tpl.get('accent'):
        if not re.match(r'^#[0-9A-Fa-f]{6}$', str(D['accent'])):
            raise DeckError('accent 는 #RRGGBB 꼴')
        import tailor
        toks.update(tailor.palette(str(D['accent']), theme))
    elif D.get('accent') and not toks:
        toks['--ac1'] = D['accent']
    if toks:
        css += '\n:root{' + ';'.join(f'{k}:{v}' for k, v in toks.items()) + '}'
    hv = D.get('hover', T.get('hover', 'light'))
    hv = {False: 'off', True: 'light', None: 'off'}.get(hv, hv) if isinstance(hv, (bool, type(None))) else str(hv)
    if hv not in HOVER:
        raise DeckError('hover 는 off · light · full 중 하나')
    cur_ = D.get('cursor', 'auto')
    cur_ = 'off' if cur_ in (False, None, 'off') else 'auto'
    sig_ = D.get('signature', True) is not False
    motion = check_motion(T.get('motion') or {}, theme)
    cfg = {'hold': D.get('hold', .7), 'speed': D.get('speed', 1.1), 'steps': D.get('steps', 'auto'), 'intro': D.get('intro', True),
           'hover': hv, 'cursor': cur_, 'signature': sig_, 'fit': D.get('fit', True) is not False, 'link': D.get('link', True) is not False}
    qual = str(D.get('quality') or 'auto')
    if qual not in ('auto', 'full', 'light', 'still'):
        raise DeckError('quality 는 auto · full · light · still 중 하나')
    if qual != 'auto':
        cfg['quality'] = qual
    if D.get('minutes') is not None:
        mins = _parse_float(D['minutes'], 'minutes 는 발표 시간(분)을 숫자로 적습니다')
        if not 0 < mins <= 600:
            raise DeckError('minutes 는 1~600 사이의 분입니다')
        cfg['minutes'] = mins
    if motion:
        cfg['motion'] = motion
    if LANG[0] != 'ko':
        cfg['lang'] = LANG[0]
    libs = ['gsap.min.js', 'SplitText.min.js', 'ScrollTrigger.min.js', 'lenis.min.js', 'anime.min.js']
    # 테마가 theme.json "lib" 로 부르는 라이브러리
    for k, f in (('pixi', 'pixi.min.js'), ('ogl', 'ogl.min.js'), ('motion', 'motion.min.js'), ('rough', 'rough-notation.min.js')):
        if k in c.need:
            libs.append(f)
    if 'echarts' in c.need:
        libs.append('echarts.common.min.js')
    if 'd3' in c.need:
        libs.append('d3.min.js')
    if 'lottie' in c.need:
        libs.append('lottie_light.min.js')
    js = ''.join(script(read(os.path.join(VENDOR, l))) for l in libs)
    js += script('window.DECK=' + json.dumps(cfg) + ';' + ('window.LOTTIE=' + json.dumps(c.lotties) + ';' if c.lotties else ''))
    js += script(read(os.path.join(ENGINE, 'motion.js')))
    if T.get('stills'):
        stills = sorted(f for f in os.listdir(os.path.join(THEMES, theme, 'stills')) if f.endswith('.jpg'))
        js += script('window.STILLS=' + json.dumps(['data:image/jpeg;base64,' + b64(os.path.join(THEMES, theme, 'stills', f)) for f in stills]) + ';')
    if T.get('three') or 'org3d' in c.need:   # 3D 테마와 기관 소개가 같이 쓰는 three.js — 한 번만 싣는다
        js += script(read(os.path.join(VENDOR, 'three.bundle.js')))
    for f in T.get('data', []):
        js += script(read(os.path.join(THEMES, theme, f)))
    for f in T.get('js', []):
        js += script(read(os.path.join(THEMES, theme, f)))
    js += script(read(os.path.join(THEMES, T.get('base', theme), 'bg.js')))
    if 'org3d' in c.need:
        js += script(read(os.path.join(ENGINE, 'org3d.bundle.js')))
    if c.need & {'echarts', 'd3'}:
        js += script(read(os.path.join(ENGINE, 'viz.js')))
    js += script(read(os.path.join(ENGINE, 'deck.js')))
    if hv != 'off':
        js += script(read(os.path.join(ENGINE, 'hover.js')))
    js += script(read(os.path.join(ENGINE, 'presenter.js')))
    title = html.escape(str(D.get('title') or unmark(slides[0].get('title') or builtin_text('발표'), ' ')).strip())
    brand = f'<div id="brand">{rt(D["footer"], False)}</div>' if D.get('footer') else ''
    body = '\n'.join(secs)
    tpl_attr = (' data-template="%s" data-density="%s"' % (attr(str(tpl.get('name', ''))), tpl.get('density', 'normal'))) if tpl else ''
    doc = f'''<!doctype html>
<html lang="{LANG[0]}" data-theme="{theme}" data-dark="{T.get('dark', 1)}"{tpl_attr}>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,minimum-scale=1,viewport-fit=cover">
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
    ap.add_argument('-o', '--out', help='만들 파일 (기본: 원고 이름.html). .pptx 로 쓰면 글을 고칠 수 있는 파워포인트까지 만듦')
    ap.add_argument('--theme', choices=THEME_NAMES, help='원고의 theme 대신 쓸 테마')
    ap.add_argument('--template', help='맞춤 템플릿(.template.yaml, scripts/tailor.py) — 원고의 template 대신')
    ap.add_argument('--full-font', action='store_true', help='글꼴을 줄이지 않고 통째로 넣기(나중에 글을 고칠 때)')
    ap.add_argument('--list', action='store_true', help='테마·레이아웃 목록')
    a = ap.parse_args()
    if a.list or not a.deck:
        for t in THEME_NAMES:
            with open(os.path.join(THEMES, t, 'theme.json'), encoding='utf-8') as f:
                m = json.load(f)
            print(f'  {t:10s} {m["label"]} — {m["desc"]}')
        print('레이아웃:', ', '.join(LAYOUTS))
        return
    warns = []
    pptx = a.out if a.out and a.out.lower().endswith('.pptx') else None
    if pptx:
        a.out = pptx[:-5] + '.html'
    try:
        out, n, size, did = build(a.deck, a.out, a.theme, warns.append, not a.full_font, a.template)
    except DeckError as e:
        sys.exit(f'원고 오류: {e}')
    for w in warns:
        print('주의:', w)
    print(f'완성: {out} — {n}장, {size / 1024 / 1024:.1f}MB{" (글꼴은 쓴 글자만)" if did else ""}')
    if pptx:
        import subprocess
        sys.exit(subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'export.py'), out, '--pptx-edit', pptx]).returncode)


if __name__ == '__main__':
    main()
