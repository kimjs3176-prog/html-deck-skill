#!/usr/bin/env python3
"""초안 진단 → 맞춤 템플릿.

초안(원문)의 성격(보고·제안·성과·기술 공개·교육·강연·시연·개인 발표)과 분량(글자 수·요점 수·숫자·표)을 읽고,
이 스킬의 기준(references/THEMES.md · STRUCTURE.md) 안에서 그 자료에 맞는 템플릿을 만든다.

맞춤 템플릿은 새 테마가 아니다. 17개 테마 중 하나를 바탕(base)으로 두고 색·연출 속도·오버 단계·분량 기준만
정한다. 그래서 바탕 테마의 연출 세 겹·시그니처 한 줄·한 장 한 누름·점검 기준을 그대로 지킨다.

    python3 scripts/tailor.py 초안.hwpx                         # 진단만 보기
    python3 scripts/tailor.py 초안.hwpx -o 맞춤.template.yaml   # 맞춤 템플릿 파일
    python3 scripts/draft.py  초안.hwpx -o deck.yaml --tailor   # 진단 + 템플릿 + 그 템플릿을 쓰는 뼈대 원고

원고에서는 맨 위에 `template: 맞춤.template.yaml` 로 부른다. 원고에 직접 쓴 값(theme·accent·hover·speed …)이 늘 이긴다.
"""
import argparse
import colorsys
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draft  # noqa: E402  (같은 폴더)

try:
    import yaml
except ImportError:
    yaml = None

THEMES = ['minimal', 'stage', 'keynote', 'launch', 'glass', 'zoom', 'classic', 'briefing', 'grid', 'data', 'editorial', 'tree', 'treelite', 'field', 'terrain', 'spaces', 'smartfarm', 'paper', 'showroom', 'city', 'ink', 'deep', 'cave', 'clockwork', 'leaf', 'meadow', 'orbit', 'voyage', 'breeze', 'motion', 'maker', 'route', 'poster', 'basic']
DARK = {'stage', 'city', 'keynote', 'launch', 'glass', 'tree', 'treelite', 'field', 'terrain', 'deep', 'cave', 'clockwork', 'leaf', 'spaces', 'smartfarm', 'orbit', 'voyage', 'motion', 'basic', 'data'}
BG = {'paper': '#F3EBDD', 'showroom': '#F3F1EC', 'ink': '#F1ECE0', 'city': '#0B1228', 'minimal': '#CDD0D2', 'classic': '#FFFFFF', 'briefing': '#F5F1E8', 'breeze': '#FBFCFD', 'motion': '#262C39', 'maker': '#FAFAF8', 'route': '#F3F1E7', 'grid': '#F2EEE6', 'poster': '#F5F5F3', 'data': '#0A1320', 'treelite': '#020409', 'field': '#04110C', 'terrain': '#0B1626', 'deep': '#04182A', 'cave': '#0C0A1C', 'clockwork': '#1C1009', 'leaf': '#052015', 'meadow': '#F6FAF4', 'spaces': '#17123A', 'smartfarm': '#0E3A24', 'orbit': '#000000', 'voyage': '#0A0D1C', 'editorial': '#F4F0E6', 'zoom': '#F6F2EA', 'keynote': '#000000', 'launch': '#000000',
      'glass': '#070A16', 'stage': '#0A0E1A', 'tree': '#020409', 'basic': '#070A14'}
HOVER = {'paper': 'light', 'meadow': 'light', 'showroom': 'light', 'ink': 'light', 'minimal': 'light', 'classic': 'light', 'editorial': 'light', 'zoom': 'light', 'briefing': 'light', 'voyage': 'light', 'maker': 'light', 'route': 'light'}   # 나머지는 full (theme.json 과 같게)

# 템플릿이 덮어쓸 수 있는 토큰 (THEMES.md 필수·선택 토큰 중 색·모양만. 여백·글 크기 위계는 바꾸지 않는다)
TOKENS = ('--ink --ink2 --mute --line --line2 --card --card-line --card-shadow --chip --on-ac --title-weight --radius '
          '--ac1 --ac2 --ac3 --grad --glow --glow2 --ink-strong --hero-radius --hv-shadow --spot --glare --sig --sig-base').split()
SAFE = re.compile(r'^[#\w\s.,%()+\-/]*$')

# ---------------------------------------------------------------- 1. 성격
GENRES = {
    # 이름: (낱말들, 바탕 테마, 강조색(None = 바탕 테마 그대로), 한 줄 설명)
    'report':   ('보고 현황 실적 추진 결과 점검 운영 경과 조치 개요 대비 전년 상반기 하반기 분기 월간 주간', 'classic', None, '보고 — 결론 먼저, 표·숫자 정리'),
    'proposal': ('제안 계획 기획 방안 전략 예산 사업 과제 추진계획 로드맵 단계 목표 기대효과 협약 공모 정책 브리핑 국정 시책', 'briefing', None, '제안·기획·정책 — 문제 → 해결 → 계획'),
    'data':     ('데이터 시스템 구조 아키텍처 파이프라인 인프라 모델 알고리즘 API 서버 클라우드 대시보드 분석 실시간', 'data', None, '데이터·기술 구조 — 흐름과 지표'),
    'design':   ('디자인 건축 공간 브랜드 포트폴리오 형태 구조미 전시 작품 스튜디오', 'grid', None, '디자인·건축 — 대비와 형태'),
    'result':   ('성과 달성 증가 감소 절감 향상 개선 매출 기술료 수익 효과 우수 사례 수상 최초 최대', 'launch', '#12B886', '성과 — 숫자 하이라이트'),
    'launch':   ('신기술 신제품 출시 공개 특허 개발 사양 성능 기능 플랫폼 솔루션 기술이전 상용화 시제품', 'launch', None, '기술·제품 공개 — 한 장 한 기능'),
    'teach':    ('교육 안내 방법 절차 순서 매뉴얼 가이드 신청 유의 사항 FAQ 질문 단계별 준비물 승인 접수 따라', 'route', None, '교육·안내 — 차근차근 읽히게'),
    'talk':     ('비전 이야기 왜 생각 미래 변화 의미 가치 함께 꿈 도전 질문 여정', 'keynote', None, '강연 — 한 장 한 메시지'),
    'demo':     ('시연 화면 서비스 앱 사용자 클릭 메뉴 대시보드 인터페이스 체험 데모', 'glass', None, '시연 — 짚어 가며 설명'),
    'personal': ('자기소개 지원 면접 경력 역량 저는 나는 포트폴리오 이력', 'stage', None, '개인 발표 — 나를 중심에'),
}
DOMAIN = [  # 내용 분야 → 강조색 (바탕 테마가 색을 정하지 않은 성격일 때만)
    ('농업 농가 작물 재배 스마트팜 축산 식품 농산물 종자 토양 수확', '#2F9E44'),
    ('환경 탄소 녹색 에너지 기후 친환경', '#0CA678'),
    ('안전 재난 사고 보안 위험', '#E8590C'),
    ('AI 인공지능 데이터 디지털 소프트웨어 플랫폼', '#5F3DC4'),
]


def _count(text, words):
    return sum(text.count(w) for w in words.split())


# ---------------------------------------------------------------- 2. 진단
def profile(blocks):
    """블록 → 진단(분량·성격·숫자 성향·구조)."""
    title, parts = draft.units_of(blocks)
    text = ' '.join(b[2] if isinstance(b[2], str) else ' '.join(' '.join(r) for r in b[2]) if b[0] == 'table' else b[2][0] for b in blocks)
    chars = len(re.sub(r'\s', '', text))
    units = [u for p in parts for u in p['units']]
    named = [p for p in parts if p['name']]
    tables = sum(1 for b in blocks if b[0] == 'table')
    nums = len(draft.NUM.findall(text))
    pct = len(re.findall(r'\d\s*%', text))
    years = len(re.findall(r'(?:19|20)\d{2}\s*[년.]', text))
    items = sum(len(u['items']) for u in units)
    report_marks = sum(1 for b in blocks if b[0] == 'li' and b[1] == 0)          # □ 요점
    score = {g: _count(text, v[0]) for g, v in GENRES.items()}
    # 생김새로 보정: 숫자·백분율이 많으면 성과, 표·□ 머리표가 많으면 보고, 연도 목록이 많으면 제안(로드맵)
    per_k = nums / max(chars / 1000, 1)
    score['result'] += pct * 2 + (4 if per_k >= 8 else 0)
    score['report'] += tables * 2 + report_marks
    score['proposal'] += years
    genre = max(score, key=lambda g: (score[g], g == 'report'))
    if score[genre] == 0:
        genre = 'report'
    # 분량 → 밀도
    density = 'airy' if chars < 1500 and len(units) <= 8 else 'dense' if chars > 6000 or len(units) > 22 or tables >= 4 else 'normal'
    # 발표 장 수 기준: 표지·목차·구분·마무리 + 요점 수. 한 장 약 1분
    frame = 2 + (len(named) >= 3) + (len(named) if draft.divided(parts) else 0)
    slides = frame + len(units)
    return {
        'title': title or '', 'chars': chars, 'parts': len(named), 'units': len(units), 'items': items, 'tables': tables,
        'numbers': nums, 'percents': pct, 'years': years, 'numbers_per_1000': round(per_k, 1),
        'genre': genre, 'genre_scores': {g: s for g, s in sorted(score.items(), key=lambda x: -x[1]) if s},
        'density': density, 'slides': slides, 'minutes': f'{max(5, round(slides * 0.8))}~{max(6, round(slides * 1.2))}',
        '_text': text,
    }


# ---------------------------------------------------------------- 3. 색
def _rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(r, g, b):
    return '#%02X%02X%02X' % tuple(round(max(0, min(1, v)) * 255) for v in (r, g, b))


def _lum(h):
    def ch(c):
        return c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in _rgb(h))
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + .05) / (lb + .05)


def _shift(h, dl=0.0, dh=0.0, ds=0.0):
    hh, l, s = colorsys.rgb_to_hls(*_rgb(h))
    return _hex(*colorsys.hls_to_rgb((hh + dh) % 1, max(0, min(1, l + dl)), max(0, min(1, s + ds))))


def readable(accent, theme):
    """강조색이 바탕에서 읽히도록(대비 3:1 이상 — 큰 글씨·그래픽 기준) 밝기만 조정."""
    bg, dark = BG[theme], theme in DARK
    c = accent
    for _ in range(20):
        if contrast(c, bg) >= 3.0:
            break
        c = _shift(c, .04 if dark else -.04)
    return c


def palette(accent, theme):
    """강조색 하나 → 테마 토큰 묶음(ac1·ac2·ac3·grad·glow…). 대비는 바탕 테마의 바탕색에 맞춤."""
    if not re.match(r'^#[0-9A-Fa-f]{6}$', accent or ''):
        raise ValueError('강조색은 #RRGGBB 꼴')
    dark = theme in DARK
    a1 = readable(accent.upper(), theme)
    a2 = readable(_shift(a1, .10 if dark else .08, .02), theme)
    a3 = readable(_shift(a1, 0, .12), theme)           # 이웃 색(색상환 약 43° 옆)
    r, g, b = (round(v * 255) for v in _rgb(a1))
    rgba = lambda al: f'rgba({r},{g},{b},{al})'   # noqa: E731
    t = {'--ac1': a1, '--ac2': a2, '--ac3': a3, '--grad': f'linear-gradient(90deg,{a1},{a2})',
         '--glow': rgba(.18 if dark else .08), '--glow2': rgba(.5 if dark else .35), '--hv-shadow': rgba(.45), '--spot': rgba(.1 if dark else .06)}
    if theme != 'classic':          # classic 은 시그니처가 남색 면 위에서 흰색이라 그대로 둔다
        t['--sig'] = a1
    return t


# ---------------------------------------------------------------- 4. 템플릿
PACE = {  # 밀도 → 연출 속도(speed: 클수록 빠름)·장 안 쉼(hold)·원고 기준
    'airy':   (1.0, .9, '요점이 적음 — 한 장 한 메시지로 크게(big·question·quote·spotlight), 장 수를 억지로 늘리지 않는다'),
    'normal': (1.1, .7, '보통 — 글 장과 숫자·인포그래픽 장을 번갈아'),
    'dense':  (1.25, .5, '분량 많음 — 부마다 section, 장마다 카드 4개·단계 5개 이하, 다 못 담는 말은 notes로, 표는 핵심 행만'),
}


def make_template(p, base=None, accent=None, name=None):
    """진단 → 맞춤 템플릿(dict)."""
    g = GENRES[p['genre']]
    theme = base or g[1]
    if not base and p['genre'] == 'proposal' and p['parts'] >= 4 and p['density'] != 'dense':
        theme = 'zoom'                      # 부가 여럿인 기획 → 큰 그림과 세부를 오가는 줌 캔버스
    if theme not in THEMES:
        raise ValueError(f'base 는 {", ".join(THEMES)} 중 하나')
    sc = ' · '.join(f'{GENRES[k][3].split(" —")[0]} {v}' for k, v in list(p['genre_scores'].items())[:3]) or '없음'
    why = [f'성격: {g[3]} (점수 {sc})',
           f'분량: {p["chars"]:,}자 · 큰 제목 {p["parts"]}개 · 요점 {p["units"]}개 · 표 {p["tables"]}개 · 숫자 {p["numbers"]}개 → {p["density"]}']
    ac = accent or g[2]
    if not ac and theme in ('classic', 'editorial', 'zoom', 'briefing'):
        for words, col in DOMAIN:
            if _count(p['_text'], words) >= 3:
                ac = col
                why.append(f'분야 낱말({words.split()[0]} …)이 많아 강조색 {col}')
                break
    speed, hold, rule = PACE[p['density']]
    tpl = {'name': name or (re.sub(r'\s+', '-', p['title'])[:20] or '맞춤') + '-맞춤',
           'base': theme, 'hover': HOVER.get(theme, 'full'), 'cursor': 'auto', 'speed': speed, 'hold': hold,
           'density': p['density'], 'rules': rule}
    if p['density'] == 'dense' and theme in ('stage', 'tree', 'basic'):
        tpl['hover'] = 'light'             # 글이 많으면 3D 기울기보다 읽기
    if ac:
        tpl['accent'] = ac
        tpl['tokens'] = palette(ac, theme)
        if tpl['tokens']['--ac1'] != ac.upper():
            why.append(f'강조색 {ac} → {tpl["tokens"]["--ac1"]} (바탕 대비 3:1 맞춤)')
    tpl['target'] = {'slides': p['slides'], 'minutes': p['minutes']}
    tpl['why'] = why
    return tpl


def check_template(tpl):
    """빌드 전에 템플릿이 기준 안에 있는지. 틀리면 ValueError."""
    if not isinstance(tpl, dict):
        raise ValueError('템플릿은 키: 값 형식이어야 합니다')
    if tpl.get('base') not in THEMES:
        raise ValueError(f'template base 는 {", ".join(THEMES)} 중 하나')
    for k, v in (tpl.get('tokens') or {}).items():
        if k not in TOKENS:
            raise ValueError(f'template tokens 에 {k} 는 쓸 수 없습니다 (여백·글 크기는 테마 기준을 따름). 쓸 수 있는 것: {" ".join(TOKENS)}')
        if not SAFE.match(str(v)) or 'url' in str(v).lower():
            raise ValueError(f'template tokens {k} 값이 올바르지 않습니다: {v}')
    if tpl.get('density', 'normal') not in PACE:
        raise ValueError('template density 는 airy · normal · dense 중 하나')
    return tpl


def dump(tpl, src):
    head = (f'# 맞춤 템플릿 — {os.path.basename(src)} 진단 결과 (scripts/tailor.py)\n'
            f'# 바탕 테마 {tpl["base"]} 의 연출·시그니처·한 장 한 누름 기준은 그대로이고, 색·속도·오버 단계·분량 기준만 맞췄습니다.\n'
            '# 원고 맨 위 `template: 이 파일` 로 부릅니다. 원고에 직접 쓴 값이 늘 이깁니다.\n')
    return head + yaml.safe_dump(tpl, allow_unicode=True, sort_keys=False, width=200)


def report(p, tpl):
    lines = [f'■ 진단 — {p["title"] or "(제목 없음)"}',
             f'  분량  {p["chars"]:,}자 · 큰 제목 {p["parts"]} · 요점 {p["units"]} · 항목 {p["items"]} · 표 {p["tables"]} · 숫자 {p["numbers"]}(백분율 {p["percents"]}) · 연도 {p["years"]}',
             f'  성격  {GENRES[p["genre"]][3]}',
             f'  밀도  {p["density"]} — {tpl["rules"]}',
             f'  예상  {p["slides"]}장 · 발표 {p["minutes"]}분',
             f'■ 맞춤 템플릿 — {tpl["name"]}',
             f'  바탕  {tpl["base"]} · 오버 {tpl["hover"]} · speed {tpl["speed"]} · hold {tpl["hold"]}' + (f' · 강조색 {tpl["tokens"]["--ac1"]}' if tpl.get('tokens') else ' · 강조색은 테마 그대로')]
    lines += ['  근거  ' + w for w in tpl['why']]
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description='초안 진단 → 맞춤 템플릿', formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument('src', help='초안 (.md .txt .docx .hwpx .pptx .pdf)')
    ap.add_argument('-o', '--out', help='맞춤 템플릿 저장 경로 (.template.yaml)')
    ap.add_argument('--base', choices=THEMES, help='바탕 테마를 직접 정함')
    ap.add_argument('--accent', help='강조색을 직접 정함 (#RRGGBB)')
    ap.add_argument('--name', help='템플릿 이름')
    a = ap.parse_args()
    if yaml is None:
        sys.exit('pyyaml 이 필요합니다: pip install pyyaml')
    blocks = draft.read_any(a.src)
    if not blocks:
        sys.exit('글을 찾지 못했습니다')
    p = profile(blocks)
    try:
        tpl = check_template(make_template(p, a.base, a.accent, a.name))
    except ValueError as e:
        sys.exit(f'오류: {e}')
    print(report(p, tpl))
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(dump(tpl, a.src))
        print(f'맞춤 템플릿: {a.out}')


if __name__ == '__main__':
    main()
