#!/usr/bin/env python3
"""화면에 나올 한글을 살펴 알린다(고치지는 않는다). build.py 가 빌드할 때마다 부른다.

  python3 scripts/proof.py deck.yaml      # 글만 따로 볼 때

- 맞춤법: 헷갈려 자주 틀리는 표기(되요 → 돼요)와 외래어 표기(메세지 → 메시지)
- 섞인 끝맺음: 한 장에 '~합니다' 와 '~해요', 한 목록에 문장과 명사형
- 남은 메모: '출처 확인 후 추가', '(주소를 입력해 주세요)' 처럼 만드는 사람에게 하는 말
- 되풀이한 숫자: 떨어져 있는 세 곳 이상에 나오는 같은 수
확실한 것만 알린다. 고유명사라서 그대로 써야 하면 두면 되고, 원고 맨 위 proof: false 로 끈다."""
import os
import re
import sys

# (틀린 표기, 고친 표기). 앞에 글자가 붙으면 다른 말이 되는 것은 B 를 앞에 둔다(지'역활'동)
B, E = r'(?<![가-힣])', r'(?![가-힣])'
SPELL = [(re.compile(a), b) for a, b in [
    (r'되요' + E, '돼요'), (r'됬', '됐'), (r'([할갈볼줄될올살])께요' + E, r'\1게요'), (B + r'몇일', '며칠'), (B + r'안되(?=요|나요|는데요)', '안 돼'), (B + r'않되', '안 되'),
    (B + r'금새' + E, '금세'), (r'오랫만', '오랜만'), (r'어떻해', '어떡해'), (B + r'왠만', '웬만'), (B + r'웬지', '왠지'), (r'희안하', '희한하'), (B + r'역활(?!동|성|용)', '역할'),
    (r'있슴' + E, '있음'), (r'없슴' + E, '없음'), (r'뵈요' + E, '봬요'), (r'받아드(?=리[고는며]|렸|린 |립니)', '받아들'), (r'보여지', '보이'), (r'잊혀(?=진|졌|지)', '잊히'), (r'일일히', '일일이'), (r'깨끗히', '깨끗이'), (r'곰곰히', '곰곰이'),
    (r'메세지', '메시지'), (r'컨텐[츠트]', '콘텐츠'), (r'컨셉트?', '콘셉트'), (r'워크샵', '워크숍'), (r'(리더|파트너|멤버|오너)쉽', r'\1십'), (r'어플리케이션', '애플리케이션'), (r'비지니스', '비즈니스'),
    (r'스케쥴', '스케줄'), (r'타겟', '타깃'), (r'컨퍼런스', '콘퍼런스'), (r'라이센스', '라이선스'), (r'데이타', '데이터'), (r'디지탈', '디지털'), (r'심포지움', '심포지엄'), (r'로얄티', '로열티'), (r'썸네일', '섬네일'), (r'악세사리', '액세서리'), (r'카다로그', '카탈로그')]]
MEMO = re.compile(r'(?:출처|수치|내용|자료|사실|금액|날짜|일정)\s?(?:을|를)?\s?(?:확인|보완|수정|추가)\s?(?:후|필요|요망|예정|바람)|추후\s?(?:작성|보완|추가|기재)|작성\s?(?:예정|필요|요망)|[(\[〔※][^)\]〕\n]{0,24}(?:입력|기재|작성|교체|바꿔|넣어)\s?(?:해|하여)?\s?주?세요|\b(?:TODO|TBD|FIXME)\b|lorem ipsum', re.I)
SKIP = {'notes', 'layout', 'type', 'icon', 'src', 'image', 'photo', 'face', 'front', 'lottie', 'svg', 'graph', 'id', 'href', 'url', 'link', 'query', 'before', 'after', 'cite', 'quote'}
POLITE, SOFT = re.compile(r'(?:니다|니까|십시오)[.!?]?$'), re.compile(r'(?<!세)요[.!?]?$')      # '~해 주세요' 는 '~니다' 와 함께 쓰는 일이 흔해 섞인 것으로 보지 않는다
PLAIN = re.compile(r'(?:[가-힣]다|니다|십시오)[.!?]?$|[가-힣](?:어|아|해|돼|세|예|네|게|지|죠|에|워|려|여|와|춰|커|나|까)요[.!?]?$')
NOUNY = re.compile(r'(?:마다|보다|바다|판다|소다|캐나다|아마다|필요|중요|주요|수요|개요|가요|동요)[.!?]?$')      # 끝 글자만 문장 같은 말
FIGURE = re.compile(r'(?<![\d.,A-Za-z])(\d[\d,]*(?:\.\d+)?)\s?(%|퍼센트|배|억 ?원|만 ?원|원|건|명|곳|개사|톤|ha|kg)(?![가-힣A-Za-z]*\d)')


def bare(t):
    """꾸밈 표시를 뺀 글"""
    return re.sub(r'\(\([^)]*\)\)', ' ', re.sub(r'==|\*\*|`', '', str(t))).strip()


def texts(v, key=''):
    """장에 쓴 글을 (칸 이름, 글)로 하나씩"""
    if isinstance(v, dict):
        for k, x in v.items():
            if k not in SKIP:
                yield from texts(x, k)
    elif isinstance(v, list):
        for x in v:
            yield from texts(x, key)
    elif isinstance(v, str) and v.strip():
        yield key, bare(v)


def lists(v):
    """같은 목록의 같은 칸끼리 모은 글 묶음"""
    if isinstance(v, dict):
        for k, x in v.items():
            if k not in SKIP:
                yield from lists(x)
    elif isinstance(v, list):
        if v and all(isinstance(x, str) for x in v):
            yield [bare(x) for x in v]
        for k in ('title', 'text', 'desc'):
            g = [bare(x[k]) for x in v if isinstance(x, dict) and isinstance(x.get(k), str) and x[k].strip()]
            if g:
                yield g
        for x in v:
            yield from lists(x)


def sentence(t):
    return bool(PLAIN.search(t)) and not NOUNY.search(t)


def spelling(t):
    out = []
    for r, b in SPELL:
        for m in r.finditer(t):
            # 낱말째 보여 준다: '되요' 보다 '안되요 → 안 돼요' 가 찾기 쉽다
            a = max(t.rfind(' ', 0, m.start()), t.rfind('\n', 0, m.start())) + 1
            z = re.search(r'[\s,.!?)\]"\'·]|$', t[m.end():]).start() + m.end()
            out.append((t[a:z], t[a:m.start()] + m.expand(b) + t[m.end():z]))
    return out


def figures(slides):
    """떨어진 세 곳 이상에 되풀이되는 수 → {'38%': [2, 5, 9]}. 이어진 두 장은 앞 장을 잇는 연출일 수 있어 한 곳으로 센다"""
    seen = {}
    for i, s in enumerate(slides, 1):
        if not isinstance(s, dict) or s.get('layout') in ('cover', 'ending', 'agenda'):
            continue
        got = {t[0] + t[1].replace(' ', '') for _, x in texts(s) for t in FIGURE.findall(x)}
        for v in pairs(s):
            got.add(v)
        for f in got:
            if len(re.sub(r'\D', '', f)) > 1 and f != '100%':
                seen.setdefault(f, []).append(i)
    return {f: p for f, p in seen.items() if sum(j == 0 or p[j] - p[j - 1] > 1 for j in range(len(p))) >= 3}


def pairs(v):
    """value 와 unit 을 따로 쓴 숫자"""
    if isinstance(v, dict):
        if v.get('value') is not None and v.get('unit') and re.fullmatch(r'[\d,.]+', str(v['value'])):
            yield str(v['value']) + str(v['unit']).replace(' ', '')
        for k, x in v.items():
            if k not in SKIP:
                yield from pairs(x)
    elif isinstance(v, list):
        for x in v:
            yield from pairs(x)


def check(slides):
    """알릴 말 목록"""
    out, told = [], set()
    for i, s in enumerate(slides, 1):
        if not isinstance(s, dict):
            continue
        T = [t for _, t in texts(s)]
        for t in T + [bare(s[k]) for k in ('notes', 'quote') if isinstance(s.get(k), str)]:
            for a, b in spelling(t):
                if a not in told:
                    told.add(a)
                    out.append(f'{i}장 맞춤법: "{a}" → "{b}"')
        for t in T:
            m = MEMO.search(t)
            if m:
                out.append(f'{i}장에 만드는 사람에게 하는 말이 남은 것 같습니다: "{t[:40]}"')
        ends = [x for t in T for x in t.split('\n')] if s.get('layout') not in ('cover', 'ending') else []      # 인사말은 말투가 달라도 됨
        a, b = next((t for t in ends if POLITE.search(t)), None), next((t for t in ends if SOFT.search(t) and sentence(t)), None)
        if a and b:
            out.append(f'{i}장 끝맺음: "~니다" 와 "~요" 가 섞였습니다 ("{a[-14:]}" · "{b[-14:]}")')
        for g in lists(s):
            k = [sentence(t) for t in g]
            if len(g) >= 3 and 0 < sum(k) < len(k):
                few = min((True, False), key=k.count)
                out.append(f'{i}장 끝맺음: 한 목록에 문장과 명사형이 섞였습니다 — "{g[k.index(few)][:30]}" 만 {"문장" if few else "명사형"}입니다' if k.count(few) == 1 else
                           f'{i}장 끝맺음: 한 목록에 문장({sum(k)}개)과 명사형({len(k) - sum(k)}개)이 섞였습니다')
                break
    for f, p in sorted(figures(slides).items(), key=lambda x: -len(x[1]))[:3]:
        out.append(f'같은 숫자 "{f}" 가 {"·".join(map(str, p))}장에 되풀이됩니다 — 결론이 되는 가장 중요한 장에만 크게 쓰면 더 남습니다')
    return out


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import deckyaml
    with open(sys.argv[1], encoding='utf-8') as f:
        found = check((deckyaml.load(f.read(), print) or {}).get('slides') or [])
    print('\n'.join(found) or '알릴 것이 없습니다')
