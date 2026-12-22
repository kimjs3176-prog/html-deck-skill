#!/usr/bin/env python3
"""장에 쓴 숫자를 원문과 맞춰 본다.

  python3 scripts/facts.py deck.yaml 초안.hwpx [자료2.docx …]

- 원문에 없는 수: 잘못 옮겼거나, 계산했거나, 지어낸 값 → 고치거나 근거를 note 에 밝힌다(나가는 값 1)
- 장에 안 나온 수: 원문의 백분율·돈·배수 가운데 화면에 없는 것 → 일부러 뺐는지 본다(알림만)
메모(notes)는 원문을 그대로 담는 곳이라 견주지 않는다. '850백만원' 과 '8.5억원' 처럼 같은 돈은 같은 값으로 본다."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draft  # noqa: E402

SCALE = {'조': 10 ** 12, '억': 10 ** 8, '만': 10 ** 4}
PLACE = {'천': 1000, '백': 100, '십': 10}
BARE = re.compile(r'(?<![\d.,A-Za-z#])\d[\d,]*(?:\.\d+)?')
# 화면의 글이 아닌 칸
SKIP = {'notes', 'layout', 'type', 'icon', 'no', 'theme', 'src', 'href', 'url', 'id', 'steps', 'minutes', 'highlight', 'from', 'to', 'now', 'meter', 'total', 'link', 'lottie', 'svg', 'graph', 'rail', 'tokens'}


def num(t):
    return float(str(t).replace(',', '').strip().rstrip('.') or 0)


def won(value, unit):
    """돈을 원으로: ('4조 2,000억', '원') → 4200000000000. 돈이 아니면 None."""
    t = re.sub(r'\s', '', value + unit)
    m = re.fullmatch(r'(.+?)(원|달러|유로|엔)?', t)
    if not m or not (m.group(2) or re.search('[조억]', t)):
        return None
    total, rest = 0.0, m.group(1)
    for g in re.finditer(r'(\d[\d,]*(?:\.\d+)?)?([천백십]?)([조억만]?)', rest):
        if not g.group(0):
            continue
        n = (num(g.group(1)) if g.group(1) else 1) * PLACE.get(g.group(2), 1) * SCALE.get(g.group(3), 1)
        total += n
    return round(total)


def texts_of(node, key=''):
    """장 하나에서 화면에 나오는 글과 숫자. 값·단위가 나뉜 칸은 붙여서 돌려준다."""
    if isinstance(node, dict):
        unit = str(node.get('unit') or '')
        for k, v in node.items():
            if k in SKIP or k == 'unit':
                continue
            if unit and k in ('value', 'left', 'right') and isinstance(v, (str, int, float)):
                yield f'{v}{unit}', True
            elif k == 'data':
                for x in v if isinstance(v, list) else [v]:
                    if isinstance(x, (int, float)):
                        yield f'{x:g}' if abs(x) < 1e6 else str(x), False
            else:
                yield from texts_of(v, k)
    elif isinstance(node, (list, tuple)):
        for x in node:
            yield from texts_of(x, key)
    elif isinstance(node, (str, int, float)) and not isinstance(node, bool):
        yield re.sub(r'==|\*\*', '', str(node)), True


def source_text(paths):
    out = []
    for p in paths:
        for kind, _, val in draft.read_any(p):
            out += [' | '.join(map(str, r)) for r in val] if kind == 'table' else [str(val[0])] if kind == 'img' else [str(val)]
    return '\n'.join(out)


def compare(deck, src):
    """(원문에 없는 수, 장에 안 나온 수). 각각 [(장 번호, 수, 들어 있는 글)] · [(수, 글)]"""
    pairs = [(v, u, line) for line in src.split('\n') for v, u in draft.nums_in(line)]
    bare = {num(x) for x in BARE.findall(src)}
    units = {}
    for v, u, _ in pairs:
        if won(v, u) is None:
            units.setdefault(num(v), set()).add(u)
    money = {won(v, u) for v, u, _ in pairs} - {None}
    header = {w for w in ('천원', '만원', '백만원', '천만원', '억원', '원', '조원') if re.search(r'[(（]\s*(?:단위\s*[:：]?\s*)?' + w, src)}      # 표 머리의 '(백만원)'
    odd, shown, shown_won = [], set(), set()
    for i, s in enumerate(deck.get('slides') or [], 1):
        for t, _ in texts_of({k: v for k, v in s.items()}):
            rest = t
            for v, u in draft.nums_in(t):
                w = won(v, u)
                if w is not None:
                    shown_won.add(w)
                    ok = w in money or u in header and num(re.sub(r'[^\d.,]', '', v)) in bare
                else:
                    shown.add((num(v), u))
                    ok = num(v) in bare and (u in units.get(num(v), {u}))
                if not ok:
                    odd.append((i, v + u, t))
                rest = rest.replace(v, ' ', 1)
            for x in BARE.findall(rest):
                if num(x) not in bare and not (num(x) <= 12 and '.' not in x):       # 1~12 는 차례·달로 흔히 쓴다
                    odd.append((i, x, t))
    lost, seen = [], set()
    for v, u, line in pairs:
        w = won(v, u)
        key = w if w is not None else (num(v), u)
        big = w is not None or u in ('%', '퍼센트', '배', '%p')
        if big and key not in seen and key not in (shown_won if w is not None else shown):
            seen.add(key)
            lost.append((v + u, line.strip()))
    charted = {num(x) for s in deck.get('slides') or [] for t, _ in texts_of(s) for x in BARE.findall(t)}
    lost = [x for x in lost if not (re.fullmatch(r'[\d.,]+(%|퍼센트|배|%p)', x[0]) and num(re.sub(r'[^\d.,]', '', x[0])) in charted)]
    return list(dict.fromkeys(odd)), lost


def main():
    if len(sys.argv) < 3 or sys.argv[1] in ('-h', '--help'):
        sys.exit(__doc__)
    import deckyaml
    with open(sys.argv[1], encoding='utf-8') as f:
        try:
            deck = deckyaml.load(f.read())
        except ValueError as e:
            sys.exit(str(e))
    odd, lost = compare(deck, source_text(sys.argv[2:]))
    clip = draft.clip
    print(f'원문에 없는 수 {len(odd)}개 · 장에 안 나온 수 {len(lost)}개')
    for i, n, t in odd:
        print(f'  {i}장  {n}  — "{clip(t, 50)}"')
    if odd:
        print('  → 잘못 옮긴 값이면 고치고, 계산한 값이면 note 에 셈을 밝히세요.')
    if lost:
        print('화면에 없는 원문의 수(일부러 뺐으면 그대로 두세요):')
        for n, t in lost[:20]:
            print(f'  {n}  — "{clip(t, 60)}"')
        if len(lost) > 20:
            print(f'  … 외 {len(lost) - 20}개')
    sys.exit(1 if odd else 0)


if __name__ == '__main__':
    main()
