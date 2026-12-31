"""장면 흐름 기준(references/FLOW.md): 일반 PPT 넘김을 쓰지 않고 장과 장을 잇는다는 지침이 스킬에 실려 있고, 테마가 그 기준을 지키는지."""
import os, re

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(TOP, 'plugin', 'skills', 'html-deck')
read = lambda *p: open(os.path.join(ROOT, *p), encoding='utf-8').read()


def test_guideline_is_written_and_linked():
    f = read('references', 'FLOW.md')
    for k in ('무대는 하나', '무엇인가는 반드시 남는다', '방향', '쓰지 않는 것', '원고를 쓸 때', '테마를 만들 때', '--motion-only'):
        assert k in f, k
    assert 'references/FLOW.md' in read('SKILL.md') and 'FLOW.md' in read('references', 'THEMES.md')


def test_every_theme_moves_text_with_direction_or_keeps_the_stage():
    """장 바꿈이 방향을 타거나(dir), 무대가 이어지는 테마(카메라·persist)여야 한다."""
    T = os.path.join(ROOT, 'themes'); bad = []
    for name in sorted(os.listdir(T)):
        p = os.path.join(T, name, 'bg.js')
        if not os.path.exists(p): continue
        s = open(p, encoding='utf-8').read(); m = re.search(r'swap\s*\(([^)]*)\)\s*\{', s)
        if not m:      # swap 이 없으면 무대가 이어지는 테마여야 한다
            if 'persist' not in s and 'const Z = window.DeckBG' not in s: bad.append(name + ': swap 없음')      # voyage 는 zoom 의 무대를 그대로 쓴다
            continue
        body = s[m.end():m.end() + 1600]
        if not ('dir' in body or 'persist' in s or re.search(r'go\s*\(', s)): bad.append(name)
    assert not bad, bad


def test_no_full_screen_cover_between_slides():
    """화면 전체를 덮는 판은 오프닝에만: swap 안에서 #dim·덮개를 불투명하게 올리지 않는다."""
    T = os.path.join(ROOT, 'themes'); bad = []
    for name in sorted(os.listdir(T)):
        p = os.path.join(T, name, 'bg.js')
        if not os.path.exists(p): continue
        s = open(p, encoding='utf-8').read(); m = re.search(r'swap\s*\(([^)]*)\)\s*\{', s)
        if m and re.search(r"['\"]#(?:dim|cover|curtain|wipe)['\"]", s[m.end():m.end() + 1600]): bad.append(name)
    assert not bad, bad
