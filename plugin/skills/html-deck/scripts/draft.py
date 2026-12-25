#!/usr/bin/env python3
"""초안 문서 → 발표 원고(YAML) 뼈대.

보고서·기획안·회의자료 같은 초안을 읽어 장(슬라이드) 단위로 나누고, 내용의 생김새를 보고
알맞은 레이아웃(숫자 → stats/big, 연도 목록 → steps, 기존/개선 → compare, 표 → table/chart,
'10명 중 7명' → 인포그래픽 ratio, 백분율 여러 개 → rings …)을 골라 줍니다.
원문 문장은 버리지 않고 각 장의 notes(발표자 메모)에 그대로 남깁니다. 숫자는 원문 그대로 씁니다.

    python3 scripts/draft.py 초안.md -o deck.yaml              # 뼈대 원고 만들기
    python3 scripts/draft.py 초안.hwpx -o deck.yaml --theme classic
    python3 scripts/draft.py 초안.docx --outline               # 구조만 보기(무엇을 어느 장으로)

읽는 형식: .md .txt .docx .hwp .hwpx .odt .pptx .xlsx .csv (.pdf 는 pdftotext 가 있을 때)
보고서식 머리표도 알아봅니다: Ⅰ. / 1. / 가. (제목) · □ (요점) · ○ ◦ • (항목) · - ㆍ ※ (세부)
이 결과는 '뼈대'입니다. 제목을 한 줄로 다듬고 ==강조== 를 고르는 일은 사람(또는 Claude)이 합니다.
"""
import argparse
import json
import os
import pathlib
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

import year_data

try:
    import yaml
except ImportError:
    yaml = None

# ---------------------------------------------------------------- 1. 읽기 → 블록
# 블록: ('h', 수준, 글) · ('li', 수준, 글) · ('p', 0, 글) · ('table', 0, [[칸]]) · ('quote', 0, 글)
ROMAN = 'ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ'


class Roman(str):
    """'Ⅰ. …' 로 시작한 제목 — 문서 제목이 아니라 첫 부의 이름이다."""


class Numbered(str):
    """문장으로 끝나 목록으로 본 '1. …' 줄. 이어진 다른 번호 줄도 제목이 아니라 같은 목록이다."""


def bare_head(t):
    """제목 앞의 차례 번호(Ⅰ. 1. 3.1 가. 제1장)를 뗀다."""
    t = re.sub(r'^제\s*\d{1,2}\s*[장절]\s*[.:]?\s*', '', t.strip()) or t
    return re.sub(rf'^(?:\d{{1,2}}(?:\.\d{{1,2}})+[.)]?\s+|(?:[{ROMAN}]|[IVX]+|\d{{1,2}}|[가-하])\s*[.．)](?!\d)\s*|[{ROMAN}]\s+)', '', t) or t


def plain(s):
    """마크다운 글꾸밈(**굵게** `코드` [글](주소))을 벗긴다. 제목·칸으로 나눌 때 짝이 끊기지 않게."""
    s = re.sub(r'\s*<br\s*/?>\s*', ' ', s)
    s = re.sub(r'(?<!!)\[([^\]]+)\]\((?:[^()]|\([^()]*\))*\)', r'\1', s)
    s = re.sub(r'(\*\*|__)(?=\S)(.+?)(?<=\S)\1', r'\2', s)
    return re.sub(r'`([^`]+)`', r'\1', s)


def classify_line(t, report=False, listed=False):
    """보고서식 한 줄 → 블록. 마크다운 머리표도 함께 처리. ('n' = '1. …' 꼴의 짧은 줄: 제목인지 목록인지는 shape 가 앞뒤를 보고 정함)
    listed: 제목을 # 로 따로 쓰는 글 → '1.' '가.' 는 제목이 아니라 번호 목록."""
    s = plain(t.strip())
    if not s or re.match(r'^[※*]?\s*(붙임|첨부)(\s*[:：\d]|\s{2}|.*끝\s*\.?$)', s) or re.fullmatch(r'[-*_=]{3,}', s):
        return None
    m = re.match(r'^(#{1,6})\s+(.*)', s)
    if m:
        return ('h', len(m.group(1)), bare_head(re.sub(r'\s+#+$', '', m.group(2))))
    if s.startswith('>'):
        return ('quote', 0, s.lstrip('> ').strip())
    if re.match(rf'^[{ROMAN}]\s*[.．]?\s+', s) or re.match(r'^(I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s+', s):
        return ('h', 1, Roman(re.sub(rf'^([{ROMAN}]|[IVX]+)\s*[.．]?\s+', '', s)))
    if listed and re.match(r'^(\d{1,2}|[가-하])[.)]\s+\S', s):
        deep = len(t) - len(t.lstrip()) >= 2 or not s[0].isdigit()
        return ('li', 2 if deep else 1, re.sub(r'^\S+\s+', '', s))
    if re.match(r'^\d{1,2}(\.\d{1,2})+[.)]?\s+\S', s) and len(s) <= 40 and not re.search(r'[.다]$', s):
        return ('h', 3, bare_head(s))
    if re.match(r'^\d{1,2}[.)]\s+\S', s) and (len(s) <= 40 and not re.search(r'[.다]$', s) or len(s) <= 22 and s.endswith('니다')):
        return ('n', 2, re.sub(r'^\d{1,2}[.)]\s+', '', s))
    if re.match(r'^(안건|의제|사례|주제)\s*\d{1,2}\s*[.:)]\s*\S', s) and len(s) <= 44:
        return ('h', 2, s)
    if re.match(r'^[가-하][.)]\s+\S', s) and len(s) <= 40:
        return ('h', 3, re.sub(r'^[가-하][.)]\s+', '', s))
    if re.match(r'^[가-하][.)]\s+\S', s):          # '가. 교육 기간: 2027. 4. 1. ~ …' 처럼 긴 줄. 이름표가 있으면 짧은 형제들과 한 묶음
        t = re.sub(r'^[가-하][.)]\s+', '', s)
        return ('h', 3, t) if len(t) <= 90 and re.match(r'^[^:：]{1,12}[:：]\s*\S', t) else ('li', 1, t)
    if s[0] in '□■◆◇':
        return ('li', 0, s[1:].strip())
    if s[0] in '○◦•●▪▸►':
        return ('li', 1, s[1:].strip())
    if re.match(r'^[-*+]\s+', s):
        ind = len(t) - len(t.lstrip())
        return ('li', 2 if report else 1 + (ind >= 2), re.sub(r'^[-*+]\s+', '', s))
    if s[0] in '-ㆍ·※∙':
        return ('li', 2, s[1:].strip())
    if re.match(r'^(?:[①-⑳㉮-㉻⑴-⒇]|[(（]\s*(?:\d{1,2}|[가-하])\s*[)）])\s*\S', s):      # ① ㉮ ⑴ (1) (가)
        return ('li', 2 if report else 1, re.sub(r'^(?:[①-⑳㉮-㉻⑴-⒇]|[(（][^)）]*[)）])\s*', '', s))
    if re.match(r'^\d{1,3}[.)]\s+', s):            # '2027. 3. 12.' 는 날짜
        return ('li', 1, Numbered(re.sub(r'^\d{1,3}[.)]\s+', '', s)))
    if re.fullmatch(r'(?:구분|항목|내역|이름)\s*[/|]\s*[가-힣]{1,6}(?:\s*[/|]\s*[가-힣]{1,6})?', s):      # 줄글로 쓴 표의 머리
        return None
    return ('quote' if CITE.match(s) else 'p', 0, s)


def circled(line):
    """'① 접수 ② 심사 ③ 통보' 처럼 한 줄에 늘어놓은 번호는 줄마다 하나로."""
    if re.match(r'\s*①.*\s②', line):
        return re.sub(r'\s+(?=[②-⑳])', '\n', line).split('\n')
    # '사업 목적 가. … 나. … 다. …' · '1) … 2) … 3) …' — 차례로 이어질 때만 (날짜 '1. 2.' 는 그대로)
    for marks, end in ((list('가나다라마바사아'), r'[.)]\s+(?=\S)'), ([str(i) for i in range(1, 10)], r'\)\s+(?=\S)')):
        at, k = [], 0
        for m in re.finditer(rf'(?:^|(?<=\s))({"|".join(marks)}){end}', line):
            if k < len(marks) and m.group(1) == marks[k]:
                at.append(m.start())
                k += 1
        if k >= 2 and '|' not in line:
            cut = [0] * bool(line[:at[0]].strip()) + at
            return [line[x:y].rstrip() for x, y in zip(cut, cut[1:] + [len(line)])]
    return [line]


def clean_md(text):
    """맨 앞의 설정(--- title: … ---)에서 제목만 살리고, ``` 로 묶은 코드와 HTML 주석은 뺀다."""
    m = re.match(r'\s*---\s*\n((?:[\w-]+\s*:.*\n|[ \t]+.*\n|-\s.*\n)+)---\s*\n', text)
    if m:
        t = re.search(r'^title\s*:\s*["\']?(.+?)["\']?\s*$', m.group(1), re.M)
        text = text[m.end():]
        if t and not re.match(r'\s*#\s', text):
            text = f'# {t.group(1)}\n\n{text}'
    text, n = re.subn(r'^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$', '', text, flags=re.M | re.S)
    if n:
        print(f'주의: 코드 묶음 {n}개는 옮기지 않았습니다. 화면에 보여야 하면 그림으로 넣어 주세요.', file=sys.stderr)
    return re.sub(r'<!--.*?-->', '', text, flags=re.S)


def tabbed(text):
    """엑셀에서 복사해 붙인 표(칸을 탭으로 나눔)를 '| … |' 줄로. 칸 수가 같은 줄이 둘 이상 이어질 때만."""
    out, run = [], []

    def flush():
        ok = len(run) >= 2 and len({len(c) for _, c in run}) == 1
        out.extend('| ' + ' | '.join(x.replace('|', '/') for x in c) + ' |' if ok else raw for raw, c in run)
        run.clear()
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip(' ').split('\t')] if '\t' in line.strip() and '|' not in line else []
        while cells and not cells[0] and not run:      # 들여쓰기로 친 탭
            cells.pop(0)
        if len(cells) >= 2 and not re.match(r'\s*(?:[-*□■○◦•ㆍ·※]|\d{1,2}[.)]|[가-하][.)])\s', line):
            if run and len(run[-1][1]) != len(cells):
                flush()
            run.append((line, cells))
        else:
            flush()
            out.append(line)
    flush()
    return '\n'.join(out)


def read_md(text):
    lead_ = re.compile(r'^(\s*)\*\*([^*\n:：]{2,16}?)\s*[:：]?\*\*\s*[:：]?[ \t]+(\S[^\n]{2,70})$', re.M)
    if len(lead_.findall(text)) >= 2 and re.search(lead_.pattern + r'\s*\n\s*\*\*', text, re.M):      # '**가구 수리** 낡은 의자를 …' 가 이어지면 이름: 설명
        text = lead_.sub(lambda m: f'{m[1]}{m[2]}: {m[3]}', text)
    if re.search(r'^\s*□', text, re.M) and not re.search(r'^\s*[○◦]', text, re.M):      # '□ 안전모를 썼는가' 가 셋 이상 붙어 있기만 하면 보고서의 요점이 아니라 확인란
        runs = re.findall(r'(?:^[ \t]*□.*(?:\n|\Z))+', text, re.M)
        if all(x.count('□') >= 3 for x in runs) and all(len(y) <= 40 for x in runs for y in x.splitlines()):
            text = re.sub(r'^([ \t]*)□\s*', r'\1- ', text, flags=re.M)
    text = re.sub(r'^([ \t]*)([×✕✗]\s+\S)', r'\1- \2', text, flags=re.M)
    text = tabbed(clean_md(text))
    blocks, rows = [], []
    # 보고서식(□ ○ 를 쓰는 글)이면 '-' 는 세부 항목
    report = bool(re.search(r'^\s*[□○◦]', text, re.M) or re.search(r'^\s*[■◆]', text, re.M) and re.search(r'^\s*\d{1,2}[.)]\s', text, re.M))
    # '## 제목' 을 쓰는 글이면 '1.' 은 번호 목록
    listed = len(re.findall(r'^#{1,6}\s+\S', text, re.M)) >= 2
    for line in [x for t in text.splitlines() for x in circled(t)] + ['']:
        if line.strip().startswith('|'):
            cells = [plain(c.strip()) for c in line.strip().removeprefix('|').removesuffix('|').split('|')]
            if not (all(re.fullmatch(r':?-{2,}:?', c) for c in cells if c) or len(rows) == 1 and all(re.fullmatch(r':?-+:?', c) for c in cells)):
                rows.append(cells)
            continue
        if rows:
            blocks.append(('table', 0, rows))
            rows = []
        m = re.fullmatch(r'\s*!\[([^\]]*)\]\(\s*<?([^)>]+?)>?(?:\s+"[^"]*")?\s*\)\s*', line)
        b = ('img', 0, (m.group(1).strip(), m.group(2).strip())) if m else classify_line(line, report, listed)
        if b:
            blocks.append(b)
        elif blocks and blocks[-1][0] != 'gap':
            blocks.append(('gap', 0, ''))
    return shape(blocks, not re.search(r'^#{1,6}\s+\S', text, re.M))


CITE = re.compile(r'^["“](.{4,}?)["”]\s*[—–-]+\s*(\S.{1,29})$')      # "…" — 말한 사람
SENT = re.compile(r'(?:[.!?…:,]|다|요|함|음|임|됨)$')
NTH = r'(?<![^\s.!?])(?:첫|둘|셋|넷|다섯|여섯)째(?:[,.:]|는|로)\s'      # 문단 안의 차례
QA = re.compile(r'^(?:([Qq]|질문|문)|([Aa]|답변|답))\s*\d{0,2}\s*[.:：)]\s*(\S.*)$')


def shape(blocks, hashless=True):
    """머리표 없는 글의 짜임을 살린다: 빈 줄 뒤의 짧은 한 줄은 소제목, 'Q. … / A. …' 는 질문과 답 한 짝."""
    blocks = list(blocks)
    # '■ 논의 내용' 아래의 '1) …' 은 새 제목이 아니라 그 요점의 항목
    under = False                                 # 제목 하나의 범위 안에서 □ 가 번호보다 먼저 나왔는지. 번호가 먼저면 번호가 제목이다
    lead_n = False
    for i, b in enumerate(blocks):
        if b[0] == 'h':
            under = lead_n = False
        elif b[0] == 'li' and b[1] == 0:
            under = not lead_n
        elif b[0] == 'n':
            lead_n = lead_n or not under
            if under:
                blocks[i] = ('li', 1, b[2])
    # '1. …' 짧은 줄이 본문 없이 이어지면 번호 목록, 아니면 제목
    k = 0
    while k < len(blocks):
        if blocks[k][0] != 'n':
            k += 1
            continue
        j, run = k, []
        while j < len(blocks) and blocks[j][0] in ('n', 'gap'):
            run += [j] if blocks[j][0] == 'n' else []
            j += 1
        led = j < len(blocks) and blocks[j][0] in ('li', 'p', 'table', 'img') and blocks[j - 1][0] != 'gap'      # 마지막 줄이 본문을 거느림
        kin = j < len(blocks) and isinstance(blocks[j][2], Numbered) or k and isinstance(blocks[k - 1][2], Numbered) and not led      # '1. 볶는다 (2분)' 과 '2. 올린다' 가 섞인 목록
        for i in run:
            blocks[i] = ('li', 1, blocks[i][2]) if kin or len(run) > 1 and not led else ('h', 2, blocks[i][2])
        k = j
    # '일시: … / 장소: …' 처럼 이름표가 붙은 줄이 이어지면 표
    pair = lambda b: b[0] == 'p' and re.match(r'^([가-힣A-Za-z][가-힣A-Za-z ·]{0,9}?)\s*[:：]\s*(\S.*)$', b[2]) and not QA.match(b[2])   # noqa: E731
    k = 0
    while k < len(blocks):
        j = k
        while j < len(blocks) and pair(blocks[j]):
            j += 1
        if j - k >= 3:
            rows = [list(re.match(r'^(.+?)\s*[:：]\s*(.+)$', b[2]).groups()) for b in blocks[k:j]]
            blocks[k:j] = [('table', 0, [['구분', '내용']] + rows)]
        k = max(j, k + 1)
    # '첫째, … / 둘째, …' 로 이어지는 글은 목록. 머리표 없는 글에서 빈 줄 뒤 짧은 한 줄이 목록을 거느리면 그 목록의 제목
    k = 0
    while k < len(blocks):
        j = k
        while j < len(blocks) and blocks[j][0] in ('p', 'gap') and (blocks[j][0] == 'gap' and j > k or blocks[j][0] == 'p' and re.match(r'^(?:첫|둘|셋|넷|다섯|여섯)째[,.\s]', blocks[j][2])):
            j += 1
        run = [i for i in range(k, j) if blocks[i][0] == 'p']
        if len(run) >= 2:
            for i in run:
                blocks[i] = ('li', 1, blocks[i][2])
        k = max(j, k + 1)
    # 글머리표 없이 이어 쓴 '1953년 …' 줄들, '20대 65' 줄들도 목록. 바로 위 짧은 줄은 그 목록의 제목
    dated = lambda t: len(t) <= 80 and bool(YEAR.match(t) and re.match(r'\D', t[YEAR.match(t).end():].strip() or '0') or WHEN.match(t))   # noqa: E731
    valued = lambda t: bool(re.fullmatch(r'[^\s\d.,][^:：.,]{0,16}?\s\d[\d,.]*\s?' + UNIT + r'?|\d0대(?:\s?이상)?\s\d[\d,.]*\s?' + UNIT + '?', t))   # noqa: E731
    scored = lambda t: bool(re.fullmatch(r'\S.{1,22}?\s*[-–—:：]\s*\d[\d,.]*\s?' + UNIT, t))      # '1안 따뜻한 회색 - 214표'   # noqa: E731
    for test in (dated, valued, scored):
        k = 0
        while k < len(blocks):
            j = k
            while j < len(blocks) and blocks[j][0] == 'p' and test(blocks[j][2]):
                j += 1
            if j - k >= 3 and (test is scored or j == len(blocks) or blocks[j][0] != 'p'):
                blocks[k:j] = [('li', 1, b[2]) for b in blocks[k:j]]
                t = blocks[k - 1][2] if k > 1 and blocks[k - 1][0] == 'p' and blocks[k - 2][0] in ('gap', 'h', 'n') else ''
                if t and len(t) <= 24 and not SENT.search(t) and not re.search(r'[.,:：]$', t) and not hashless:
                    blocks[k - 1] = ('h', 1 + max([b[1] for b in blocks[:k] if b[0] == 'h'][-1:] or [1]), t)
            k = max(j, k + 1)
    if hashless and not any(b[0] == 'li' and b[1] == 0 or b[0] == 'h' and b[1] != 2 for b in blocks):
        for k in range(1, len(blocks) - 1):
            t = blocks[k][2]
            nx = k + 1 + (blocks[k + 1][0] == 'gap')
            if k > 1 and blocks[k][0] == 'p' and blocks[k - 1][0] == 'gap' and nx < len(blocks) and blocks[nx][0] == 'li' and (nx == k + 1 or ORDER.match(blocks[nx][2])) and 4 <= len(t) <= 34 and not re.search(r'[.,]$', t) and not QA.match(t) and not re.search(r'[:：]\s*\S', t):
                blocks[k] = ('h', 2, t.rstrip(' :：'))
    if not any(b[0] == 'li' and b[1] == 0 for b in blocks):
        low = min([b[1] for b in blocks if b[0] == 'h'] or [2])
        plain_doc = not any(b[0] == 'h' and b[1] != low for b in blocks)
        for k in range(2, len(blocks) - 1) if plain_doc and low == 2 and hashless else ():
            kind, _, t = blocks[k]
            if kind == 'p' and blocks[k - 1][0] == 'gap' and blocks[k + 1][0] != 'gap' and not QA.match(t) and (len(t) <= 24 and not SENT.search(t) or len(t) <= 18 and re.search(r'(?:니다|세요|[나까]요|까)$', t) and not SENT.search(str(blocks[k + 1][2]))):      # '이런 분을 찾습니다' 도 소제목
                blocks[k] = ('h', 2, t)
    out = []
    asks = sum(1 for b in blocks if b[0] == 'h' and (QA.match(b[2]) or [0, 0])[1]) >= 2      # '## Q. …' 로 쓴 질문들
    said = 0                                      # 질문 바로 아래의 글은 'A.' 가 없어도 그 답이다 (0 아님 · 1 답을 기다림 · 2 답을 받는 중)
    for b in blocks:
        m = QA.match(b[2]) if b[0] in ('p', 'li') or b[0] == 'h' and asks else None
        if m and m.group(1):
            if not said and any(x[0] in ('li', 'table') for x in out[-1:]) and not str(out[-1][2]).startswith('Q. ') and out[-1][:2] != ('li', 2):      # 앞 목록(일시·장소)과 섞이지 않게
                out.append(('h', min(4, 1 + max([x[1] for x in out if x[0] == 'h'][-1:] or [1])), '묻고 답하기'))
            b, said = ('li', 1, 'Q. ' + m.group(3)), 1
        elif not m and said and b[0] in ('p', 'quote'):
            b, said = ('li', 2, b[2]), 2
        elif b[0] != 'gap' or said == 2:
            said = 0
        if b[0] == 'p' and len(b[2]) > 40:         # '2020년에 문을 열었다. 2021년 … . 2023년 …' 한 문단으로 쓴 연혁
            years = re.split(r'(?<=[^\d\s][.!?])\s+', b[2])
            if len(years) >= 3 and all(re.match(r'(?:19|20)\d{2}\s*년', x) and len(x) <= 80 for x in years):
                out += [('li', 1, x.rstrip('.')) for x in years]
                continue
        if b[0] == 'p' and len(re.findall(NTH, b[2])) >= 2:      # 한 문단 안의 '첫째, … 둘째, …'
            pre, *each = [x.strip() for x in re.split(r'(?=' + NTH + ')', b[2])]
            if pre and len(pre) <= 34:
                out.append(('li', 0, pre.rstrip('.')))
            elif pre:
                out.append(('p', 0, pre))
            out += [('li', 1, x) for x in each]
            continue
        if m and m.group(1):
            pass
        elif m and any(x[0] == 'li' and x[2].startswith('Q. ') for x in out[-3:]):
            b = ('li', 2, m.group(3))
        if b[0] != 'gap':
            out.append(b)
    return out


W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
DML = '{http://schemas.openxmlformats.org/drawingml/2006/main}'


def rels_of(z, part):
    """OOXML 부품의 관계표: id → 가리키는 부품 경로"""
    d, f = os.path.split(part)
    try:
        root = ET.fromstring(z.read(f'{d}/_rels/{f}.rels'))
    except KeyError:
        return {}
    return {r.get('Id'): (r.get('Type', '').rsplit('/', 1)[-1], os.path.normpath(os.path.join(d, r.get('Target', ''))) if not r.get('Target', '').startswith('/') else r.get('Target')[1:])
            for r in root if r.get('TargetMode') != 'External'}


def save_media(z, name, media):
    try:
        return put_image(name, z.read(name), media) if media and name else None
    except KeyError:
        return None


def put_image(name, data, media):
    """문서 속 그림을 media 폴더로 꺼낸다. 로고·글머리 그림처럼 작은 것과 벡터(emf·wmf)는 뺀다."""
    if not media or os.path.splitext(name)[1].lower() not in ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'):
        return None
    try:
        from PIL import Image
        import io
        with Image.open(io.BytesIO(data)) as im:
            if min(im.size) < 160:
                return None
    except (ImportError, OSError, ValueError):
        return None
    os.makedirs(media, exist_ok=True)
    out = os.path.join(os.path.abspath(media), os.path.basename(name))
    with open(out, 'wb') as f:
        f.write(data)
    return out


def drop_fallback(root):
    """같은 글상자를 옛 형식으로 한 번 더 담은 mc:Fallback 을 버린다(글이 두 번 나오지 않게)."""
    for par in list(root.iter()):
        for ch in [c for c in par if _local(c.tag) == 'Fallback']:
            par.remove(ch)
    return root


def docx_styles(z):
    """스타일 id 는 언어마다 다르다(한글 워드는 '1' '2' 'a3'). 이름과 개요 수준으로 제목·글머리·차례를 알아본다.
    돌려줌: {id: 제목 수준}, {id: (번호 모양, 수준)}, 차례(TOC) 스타일들"""
    level, lists, toc, based = {}, {}, set(), {}
    if 'word/styles.xml' not in z.namelist():
        return level, lists, toc
    for st in ET.fromstring(z.read('word/styles.xml')).iter(W + 'style'):
        sid, nm, ol, bo = st.get(W + 'styleId', ''), st.find(W + 'name'), st.find(f'{W}pPr/{W}outlineLvl'), st.find(W + 'basedOn')
        nm = (nm.get(W + 'val', '') if nm is not None else '').lower()
        m = re.fullmatch(r'(?:heading|제목|개요)\s*(\d)', nm)
        if nm in ('title', '표제'):
            level[sid] = 0
        elif m or ol is not None and int(ol.get(W + 'val', 9)) < 9:
            level[sid] = int(m.group(1)) if m else int(ol.get(W + 'val')) + 1
        elif bo is not None:
            based[sid] = bo.get(W + 'val')
        if re.fullmatch(r'(?:toc|목차)\s*\d', nm):
            toc.add(sid)
        num = st.find(f'{W}pPr/{W}numPr')
        if num is not None and num.find(W + 'numId') is not None:
            il, deep = num.find(W + 'ilvl'), re.search(r'(?:list|목록|글머리|번호).*?(\d)$', nm)      # 'List Bullet 2' 는 둘째 수준
            lists[sid] = (num.find(W + 'numId').get(W + 'val'), int(il.get(W + 'val', 0)) if il is not None else int(deep.group(1)) - 1 if deep else 0)
    for sid in based:
        up, n = based[sid], 0
        while up in based and n < 9 and up not in lists:
            up, n = based[up], n + 1
        for d in (level, lists):
            if up in d:
                d.setdefault(sid, d[up])
    return level, lists, toc


def docx_marks(z):
    """번호 모양 id → {수준: (갈래, 꼴)}"""
    if 'word/numbering.xml' not in z.namelist():
        return {}
    root = ET.fromstring(z.read('word/numbering.xml'))
    get = lambda el, tag: el.find(W + tag).get(W + 'val', '') if el.find(W + tag) is not None else ''   # noqa: E731
    kinds = {a.get(W + 'abstractNumId'): {int(v.get(W + 'ilvl', 0)): (get(v, 'numFmt'), get(v, 'lvlText')) for v in a.findall(W + 'lvl')} for a in root.findall(W + 'abstractNum')}
    return {n.get(W + 'numId'): kinds.get(get(n, 'abstractNumId'), {}) for n in root.findall(W + 'num')}


def docx_text(p):
    """문단의 글. 글상자 속 글·숨긴 글·옮겨 간 글(변경 추적)은 뺀다."""
    out = []
    for x in p:
        if x.tag in (W + 't', W + 'br', W + 'cr', W + 'tab', W + 'noBreakHyphen'):
            out.append('\n' if x.tag in (W + 'br', W + 'cr') else ' ' if x.tag == W + 'tab' else '-' if x.tag == W + 'noBreakHyphen' else x.text or '')
        elif x.tag == W + 'r' and x.find(f'{W}rPr/{W}vanish') is not None and x.find(f'{W}rPr/{W}vanish').get(W + 'val', '1') not in ('0', 'false'):
            continue
        elif x.tag not in (W + 'txbxContent', W + 'pPr', W + 'rPr', W + 'moveFrom'):
            out.append(docx_text(x))
    return ''.join(out)


def named_line(bits):
    """[(글, 굵은가)…] 이 '굵은 이름 + 설명' 한 줄이면 ('이름: 설명', 원래 글). 아니면 None"""
    bits = [(t, b) for t, b in bits if t]
    k = next((i for i, (t, b) in enumerate(bits) if not b and t.strip()), len(bits))
    lead, rest = ''.join(t for t, _ in bits[:k]), ''.join(t for t, _ in bits[k:])
    if any(b and t.strip() for t, b in bits[k:]) or not (lead[-1:].isspace() or rest[:1].isspace() or lead.rstrip()[-1:] in (':', '：')):
        return None
    name, rest = lead.strip().rstrip(':： '), ' '.join(rest.split())
    return (f'{name}: {rest}', ' '.join((lead + ' ' + rest).split())) if 2 <= len(name) <= 16 and not re.search(r'[:：\n]', name) and 3 <= len(rest) <= 70 else None


def docx_bits(p):
    """문단의 (글, 굵은가) 조각"""
    for r in p.iter(W + 'r'):
        b = r.find(f'{W}rPr/{W}b')
        yield docx_text(r), b is not None and b.get(W + 'val', '1') not in ('0', 'false')


def read_docx(path, media=None):
    with zipfile.ZipFile(path) as z:
        root = drop_fallback(ET.fromstring(z.read('word/document.xml')))
        rel, (level, lists, toc), marks = rels_of(z, 'word/document.xml'), docx_styles(z), docx_marks(z)

        def spread(box):
            """내용 컨트롤(sdt)로 싼 것과 한 칸짜리 표(글을 감싼 네모)를 편다"""
            for el in box:
                if el.tag == W + 'sdt':
                    yield from spread(el.find(W + 'sdtContent') if el.find(W + 'sdtContent') is not None else [])
                elif el.tag == W + 'tbl' and len(tcs := el.findall(f'{W}tr/{W}tc')) == 1:
                    yield from spread(tcs[0])
                else:
                    yield el

        def para(el):
            t, out = docx_text(el).strip(), []
            st, own, num = el.find(f'{W}pPr/{W}pStyle'), el.find(f'{W}pPr/{W}outlineLvl'), el.find(f'{W}pPr/{W}numPr')
            sty = st.get(W + 'val', '') if st is not None else ''
            if sty in toc:
                return []
            for bl in el.iter(DML + 'blip'):
                f = save_media(z, rel.get(bl.get(REL + 'embed'), ('', ''))[1], media)
                if f:
                    d = next((x for x in el.iter() if _local(x.tag) == 'docPr'), None)
                    alt = d.get('descr', '') if d is not None else ''
                    out.append(('img', 0, ('' if re.search(r'자동 생성|AI-generated|\.(png|jpe?g)$', alt) else alt.split('\n')[0], f)))
            m = re.search(r'(?:Heading|제목)\s*(\d)', sty)
            lv = int(own.get(W + 'val', 9)) + 1 if own is not None and int(own.get(W + 'val', 9)) < 9 else level.get(sty, int(m.group(1)) if m else 0 if sty.lower().startswith('title') else None)
            one = ' '.join(t.split())
            if num is not None and num.find(W + 'numId') is not None:
                il = num.find(W + 'ilvl')
                num = num.find(W + 'numId').get(W + 'val'), int(il.get(W + 'val', 0)) if il is not None else 0
            else:
                num = lists.get(sty)
            if not t:
                pass
            elif lv is not None:
                out.append(('h', lv, bare_head(one) if lv else one))
            elif num and num[0] != '0':
                from readhwp import lines_of
                one, *rest = lines_of(t)             # 한 문단 안에서 줄을 바꿔 적은 '가. …' '- …'
                kind, form = marks.get(num[0], {}).get(num[1], ('', ''))
                if kind == 'bullet':
                    out.append(('li', 0 if form.strip()[:1] in tuple('□■◆◇') else 1 + num[1], one))
                elif num[1] == 0 and len(one) <= 40 and not re.search(r'[.다]$', one):
                    out.append(('num', kind, one))       # 제목인지 번호 목록인지는 앞뒤를 보고
                else:
                    out.append(('li', 1 + num[1], one))
                out += [('raw', 0, x) for x in rest]
            elif '\n' not in t and len(t) <= 90 and el.find(f'.//{W}txbxContent') is None and (nl := named_line(docx_bits(el))) and nl[1] == one:
                out.append(('lead', 0, nl))
            else:
                out += [('raw', 0, x.strip()) for x in t.split('\n') if x.strip()]
            boxes = list(el.iter(W + 'txbxContent'))
            inside = {id(x) for b in boxes for x in b.iter(W + 'txbxContent') if x is not b}
            for b in boxes:
                out += walk(b) if id(b) not in inside else []
            return out

        def walk(box):
            blocks = []
            for el in spread(box):
                if el.tag == W + 'p':
                    blocks += para(el)
                elif el.tag == W + 'tbl':
                    rows = []
                    for tr in el.findall(W + 'tr'):
                        cells = []
                        for tc in tr.findall(W + 'tc'):
                            vm, gs = tc.find(f'{W}tcPr/{W}vMerge'), tc.find(f'{W}tcPr/{W}gridSpan')
                            t = ' '.join(' '.join(docx_text(p) for p in tc.iter(W + 'p')).split())
                            if vm is not None and vm.get(W + 'val', 'continue') == 'continue' and rows and len(rows[-1]) > len(cells):
                                t = rows[-1][len(cells)]            # 세로로 합친 칸은 위의 글을 이어받는다
                            cells += [t] + [''] * (int(gs.get(W + 'val', 1)) - 1 if gs is not None else 0)
                        rows.append(cells)
                    blocks += table_or_text(rows)
            return blocks
        blocks = walk(root.find(W + 'body'))
    # 자동 번호: 따로 제목 스타일을 쓰거나 번호 문단이 이어지면 번호 목록, 홀로 본문을 거느리면 제목
    heads = any(b[0] == 'h' and b[1] for b in blocks)
    for i, b in enumerate(blocks):
        if b[0] == 'num':
            near = any(0 <= k < len(blocks) and blocks[k][0] in ('num', 'was') for k in (i - 1, i + 1))
            form = {'upperRoman': 'Ⅰ. ', 'ganada': '가. '}.get(b[1], '1. ')
            blocks[i] = ('was', 1, b[2]) if heads or near else ('raw', 0, form + b[2])
    return finish([('li', *b[1:]) if b[0] == 'was' else b for b in blocks])


def table_or_text(rows):
    """칸이 하나뿐인 표(글을 감싼 네모 상자)는 글로 푼다."""
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        return []
    if max(len(r) for r in rows) == 1:
        return [('raw', 0, r[0]) for r in rows]
    r = [c.strip() for c in rows[0] if c.strip()] if len(rows) == 1 else []
    if len(r) == 2 and re.fullmatch(rf'[{ROMAN}]|[IVX]{{1,4}}|\d{{1,2}}', r[0]) and len(r[1]) <= 40:      # 'Ⅰ │ 추진 배경' 한 줄 표는 제목
        return [('h', 1, r[1])] if r[0].isdigit() else [('raw', 0, f'{r[0]}. {r[1]}')]
    n = max(len(r) for r in rows)
    return [('table', 0, [r + [''] * (n - len(r)) for r in rows])]


PML = '{http://schemas.openxmlformats.org/presentationml/2006/main}'


def read_pptx(path, media=None):
    """기존 파워포인트 → 장마다 한 단위. 제목·글머리·표·차트 값·그림·발표자 노트를 옮긴다(꾸밈은 버림)."""
    blocks = []
    with zipfile.ZipFile(path) as z:
        rel = rels_of(z, 'ppt/presentation.xml')
        order = [rel[s.get(REL + 'id')][1] for s in ET.fromstring(z.read('ppt/presentation.xml')).iter(PML + 'sldId') if s.get(REL + 'id') in rel]
        seen = {}
        for part in order:
            for t, f in rels_of(z, part).values():
                if t == 'image':
                    seen[f] = seen.get(f, 0) + 1
        for no, part in enumerate(order):
            root, r = drop_fallback(ET.fromstring(z.read(part))), rels_of(z, part)
            if root.get('show') == '0':          # 숨긴 장
                continue
            title, out = '', []
            para = lambda p: ' '.join(''.join('\n' if x.tag == DML + 'br' else x.text or '' for x in p.iter() if x.tag in (DML + 't', DML + 'br')).split())   # noqa: E731
            for sp in (x for x in root.iter() if x.tag in (PML + 'sp', PML + 'graphicFrame', PML + 'pic')):
                ph = next((x for x in sp.iter(PML + 'ph')), None)
                kind = ph.get('type', 'body') if ph is not None else ''
                off = next(sp.iter(DML + 'off'), None)
                at = (int(off.get('y', 0)) // 400000, int(off.get('x', 0))) if off is not None else (0, 0) if ph is not None else (99, 0)
                if kind in ('sldNum', 'dt', 'ftr', 'hdr'):
                    continue
                if sp.tag == PML + 'pic':
                    f = next((r.get(b.get(REL + 'embed'), ('', ''))[1] for b in sp.iter(DML + 'blip')), '')
                    f = save_media(z, f, media) if seen.get(f, 0) < 3 else None        # 여러 장에 되풀이되는 그림은 로고·바탕
                    out += [(at, [('img', 0, ('', f))])] if f else []
                    continue
                if sp.tag == PML + 'graphicFrame':
                    rows = []
                    for tr in sp.iter(DML + 'tr'):
                        tcs = tr.findall(DML + 'tc')      # 세로로 합친 칸은 위의 글을 이어받는다
                        rows.append([rows[-1][k] if tc.get('vMerge') in ('1', 'true') and rows and k < len(rows[-1]) else ' '.join(filter(None, map(para, tc.iter(DML + 'p')))) for k, tc in enumerate(tcs)])
                    art = next((x.get(REL + 'dm') for x in sp.iter() if _local(x.tag) == 'relIds'), None)
                    if art in r:
                        out.append((at, smart_art(ET.fromstring(z.read(r[art][1])), para)))
                        continue
                    ch = next((x.get(REL + 'id') for x in sp.iter() if _local(x.tag) == 'chart' and x.get(REL + 'id')), None)
                    if ch in r:
                        rows = chart_rows(ET.fromstring(z.read(r[ch][1])))
                    out += [(at, table_or_text(rows))] if rows else []
                    continue
                ps = [(int((p.find(DML + 'pPr').get('lvl', 0)) if p.find(DML + 'pPr') is not None else 0), para(p)) for p in sp.iter(DML + 'p')]
                ps = [(l, t) for l, t in ps if t]
                if not ps:
                    continue
                if kind in ('title', 'ctrTitle') and not title:
                    title = ' '.join(t for _, t in ps)
                elif kind == 'subTitle':
                    out.append((at, [('p', 0, t) for _, t in ps]))
                elif len(ps) == 1 and (ph is None or re.search(r'[.다요]$', ps[0][1])):
                    out.append((at, [('p', 0, ps[0][1])]))
                else:
                    out.append((at, [classify_line(t) if re.match(r'^[□○◦•\-]\s*\S', t) else ('li', 1 + (l > 0), t) for l, t in ps]))
            bs = [b for _, x in sorted(out, key=lambda x: x[0]) for b in x if b]
            bs = [('li', 1, b[2]) if b[0] == 'li' and b[1] == 0 else b for b in bs]
            if not title:                         # 제목 자리표시자를 안 쓴 장: 맨 위의 짧은 글
                k = next((k for k, b in enumerate(bs) if b[0] == 'p' and len(b[2]) <= 40), None)
                title = bs.pop(k)[2] if k is not None else ''
            memo = next((f for t, f in r.values() if t == 'notesSlide'), None)
            note = ''
            if memo:
                for sp in ET.fromstring(z.read(memo)).iter(PML + 'sp'):
                    if any(x.get('type') == 'body' for x in sp.iter(PML + 'ph')):
                        note = '\n'.join(filter(None, map(para, sp.iter(DML + 'p'))))
            if no == 0 and title:
                sub = ' · '.join(b[2] for b in bs if b[0] in ('p', 'li'))
                blocks += [('h', 0, title)] + ([('sub', 0, sub)] if sub else []) + ([('note', 0, note)] if note else [])
                continue
            if title or bs:
                texts = [b for b in bs if b[0] == 'p']
                if len(texts) >= 3 and len(texts) == len(bs):      # 글상자만 여럿 늘어놓은 장 → 항목
                    bs = [('li', 1, b[2]) for b in texts]
                blocks += [('li', 0, title)] + bs + ([('note', 0, note)] if note else [])
    return [b for b in blocks if b]


def smart_art(root, para):
    """스마트아트(도식)의 글 → 항목. 이어진 차례와 층을 살린다."""
    pts = {x.get('modelId'): x for x in root.iter() if _local(x.tag) == 'pt'}
    kids = {}
    for c in (x for x in root.iter() if _local(x.tag) == 'cxn' and x.get('type', 'parOf') == 'parOf'):
        kids.setdefault(c.get('srcId'), []).append((int(c.get('srcOrd', 0)), c.get('destId')))
    out, seen = [], set()

    def go(i, lv):
        if i in seen:
            return
        seen.add(i)
        t = ' '.join(filter(None, map(para, pts[i].iter(DML + 'p')))) if i in pts else ''
        if t:
            out.append(('li', min(2, max(1, lv)), t))
        for _, k in sorted(kids.get(i, [])):
            go(k, lv + 1)
    for i, x in pts.items():
        if x.get('type') == 'doc':
            go(i, 0)
    return out


def chart_rows(root):
    """파워포인트 차트 → [[항목, 갈래…], …] 표"""
    val = lambda el: [(int(p.get('idx', 0)), next((v.text or '' for v in p if _local(v.tag) == 'v'), '')) for p in el.iter() if _local(p.tag) == 'pt'] if el is not None else []   # noqa: E731
    sub = lambda el, n: next((x for x in el if _local(x.tag) == n), None)   # noqa: E731
    cats, cols = {}, []
    for se in (x for x in root.iter() if _local(x.tag) == 'ser'):
        cats.update(val(sub(se, 'cat')))
        cols.append((' '.join(v for _, v in val(sub(se, 'tx'))) or '값', dict(val(sub(se, 'val')))))
    if not cats or not cols:
        return []
    def tidy(v):
        try:
            return f'{float(v):.10g}'
        except ValueError:
            return v
    return [['항목'] + [n for n, _ in cols]] + [[cats[i]] + [tidy(c.get(i, '')) for _, c in cols] for i in sorted(cats)]


def read_text(path):
    """글 파일: UTF-8 이 아니면 UTF-16(메모장), CP949(옛 윈도우·한글 저장)로 읽는다."""
    with open(path, 'rb') as f:
        data = f.read()
    for enc in (['utf-16'] if data[:2] in (b'\xff\xfe', b'\xfe\xff') else []) + ['utf-8-sig', 'cp949']:
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    sys.exit(f'글로 읽을 수 없는 파일입니다: {os.path.basename(path)} — .txt(UTF-8) .docx .hwp .hwpx .pptx 로 저장해 주세요.')


def finish(blocks):
    """('raw', 글) 줄을 머리표로 나눈다. □ ○ 를 쓰는 보고서식이면 '-' 는 세부 항목."""
    kin = lambda k: any(0 <= x < len(blocks) and blocks[x][0] == 'lead' for x in (k - 1, k + 1))      # '굵은 이름 설명' 이 이어질 때만 이름과 설명으로 나눈다   # noqa: E731
    blocks = [('raw', 0, b[2][0] if kin(k) else b[2][1]) if b[0] == 'lead' else b for k, b in enumerate(blocks)]
    report = any(b[0] == 'raw' and b[2].lstrip()[:1] in '□○◦' for b in blocks)
    blocks = [c for b in blocks for c in ([(*b[:2], x) for x in circled(b[2])] if b[0] == 'raw' else [b])]
    out = [classify_line(b[2], report) if b[0] == 'raw' else b for b in blocks]
    return shape([b for b in out if b])


def read_hangul(path, media=None):
    import readhwp
    try:
        return finish(readhwp.read(path, lambda name, data: put_image(name, data, media), table_or_text, bare_head))
    except readhwp.NotReadable as e:
        sys.exit(f'{os.path.basename(path)}: {e}. 한글에서 [다른 이름으로 저장] → .hwpx 로 저장해 주세요. PDF 로 저장하셔도 됩니다.')


def _local(tag):
    return tag.rsplit('}', 1)[-1]


def modern(path, to):
    """옛 형식을 LibreOffice 로 새 형식으로 바꿔 임시 폴더에 둔다(old.docx …). 프로그램이 없거나 실패하면 None"""
    import shutil
    import subprocess
    import tempfile
    exe = shutil.which('soffice') or shutil.which('libreoffice')
    with open(path, 'rb') as f:
        real = f.read(8) == b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'      # 이름만 .xls 인 파일을 글자로 읽어 버리지 않게
    if not exe or not real:
        return None
    d = tempfile.TemporaryDirectory(prefix='olddoc_')
    src = os.path.join(d.name, 'old' + os.path.splitext(path)[1].lower())
    try:
        shutil.copyfile(path, src)
        subprocess.run([exe, '-env:UserInstallation=' + pathlib.Path(d.name, 'lo').as_uri(), '--headless', '--convert-to', to, '--outdir', d.name, src],
                       capture_output=True, timeout=90, check=True)
        if zipfile.is_zipfile(os.path.join(d.name, 'old.' + to)):
            return d
    except (OSError, subprocess.SubprocessError):
        pass
    d.cleanup()
    return None


def read_any(path, media=None):
    """media: 문서 속 그림을 꺼내 둘 폴더(없으면 그림은 건너뜀)"""
    ext = os.path.splitext(path)[1].lower()
    if not os.path.isfile(path):
        sys.exit(f'초안 파일이 없습니다: {path}')
    old = {'.doc': '워드에서 [다른 이름으로 저장] → .docx', '.ppt': '파워포인트에서 [다른 이름으로 저장] → .pptx', '.xls': '엑셀에서 [다른 이름으로 저장] → .xlsx'}
    if ext in old:
        new = modern(path, {'.doc': 'docx', '.ppt': 'pptx', '.xls': 'xlsx'}[ext])
        if new:
            with new as d:
                return read_any(os.path.join(d, 'old.' + {'.doc': 'docx', '.ppt': 'pptx', '.xls': 'xlsx'}[ext]), media)
        sys.exit(f'옛 형식({ext})은 읽지 못합니다. {old[ext]} 로 저장해 주세요. PDF 로 저장하셔도 됩니다.')
    if ext in ('.docx', '.hwpx', '.odt', '.pptx', '.xlsx', '.xlsm') and not zipfile.is_zipfile(path):
        sys.exit(f'{os.path.basename(path)} 을(를) 열 수 없습니다. 암호가 걸렸거나 손상된 파일입니다. 암호를 풀어 다시 저장해 주세요.')
    if ext == '.pptx':
        return read_pptx(path, media)
    if ext == '.docx':
        return read_docx(path, media)
    if ext == '.odt':
        import readodt
        return finish(readodt.read(path, lambda name, data: put_image(name, data, media), table_or_text, bare_head, named_line))
    if ext in ('.hwp', '.hwpx'):
        return read_hangul(path, media)
    if ext in ('.xlsx', '.xlsm', '.csv', '.tsv'):
        import readsheet
        return shape(readsheet.blocks_of(readsheet.read_csv(read_text(path), path) if ext in ('.csv', '.tsv') else readsheet.read_xlsx(path)))
    if ext == '.pdf':
        from readpdf import blocks_of
        return finish([('h', b[1], bare_head(b[2])) if b[0] == 'h' and b[1] else b for b in blocks_of(path)])
    return read_md(read_text(path))


# ---------------------------------------------------------------- 2. 블록 → 단위(장 후보)
CLOSING = re.compile(r'^\s*[-–—]*\s*(감사합니다|고맙습니다|끝|이상)\s*[.!。]*\s*[-–—]*\s*$')


def new_unit(head=''):
    return {'head': head, 'items': [], 'paras': [], 'tables': [], 'quotes': [], 'imgs': [], 'memo': ''}


def has_body(u):
    return bool(u['items'] or u['paras'] or u['tables'] or u['quotes'] or u['imgs'])


def fold_heads(blocks, top):
    """부 아래 제목이 다시 짧은 하위 제목만 거느리면(1. 시범 운영 → 가. 대상 / 나. 시간) 하위 제목을 항목으로."""
    out, i = [], 0
    while i < len(blocks):
        out.append(blocks[i])
        kind, lvl, _ = blocks[i]
        i += 1
        if kind != 'h' or lvl <= top:
            continue
        j = i
        while j < len(blocks) and not (blocks[j][0] == 'h' and blocks[j][1] <= lvl):
            j += 1
        body = blocks[i:j]
        kids = [k for k, b in enumerate(body) if b[0] == 'h'] + [len(body)]
        light = len(kids) > 2 and kids[0] == 0 and all(
            q - p <= 3 and all(b[0] == 'li' and b[1] > 0 for b in body[p + 1:q]) for p, q in zip(kids, kids[1:]))
        if light:
            out += [('li', 1 if b[0] == 'h' else 2, b[2]) for b in body]
            i = j
    return out


UNIT_LINE = re.compile(r'^[(（\[<]?\s*단위\s*[:：]\s*([^()（）\[\]<>]{1,16}?)\s*[)）\]>]?$')      # 표 위나 아래의 '(단위: 억원)'



def lift_units(blocks):
    """'연도별 예산 (단위: 억원)' 제목 바로 아래가 표이면 단위를 떼어 '(단위: 억원)' 줄로 내린다."""
    out = []
    for i, b in enumerate(blocks):
        m = isinstance(b[2], str) and b[0] in ('h', 'li', 'p') and len(b[2]) <= 60 and next((x[0] for x in blocks[i + 1:i + 2]), '') == 'table' and (
            re.match(r'^(\S.*?)\s*[(（\[<]\s*단위\s*[:：]\s*([^()（）\[\]<>]{1,16}?)\s*[)）\]>]$', b[2]) or re.match(r'^(\S.*?)\s*[(（]\s*(' + UNIT + r')\s*[)）]$', b[2]))
        out += [(*b[:2], type(b[2])(m.group(1)), *b[3:]), ('p', 0, f'(단위: {m.group(2)})')] if m else [b]
    return out


def units_of(blocks):
    """가장 큰 제목은 부(section), 그 아래 제목·□ 요점 하나가 장 하나."""
    title, parts, cur_part, cur = None, [], None, None
    blocks = lift_units([b for b in blocks if not (isinstance(b[2], str) and CLOSING.match(b[2]))])
    if blocks and blocks[-1][0] in ('p', 'li'):      # 공문의 마지막 '… 제출. 끝.'
        blocks[-1] = (*blocks[-1][:2], re.sub(r'(?<=\S)\s*[.)]?\s+끝\s*\.?$', '', blocks[-1][2]))
    if blocks:
        kind, lvl, val = blocks[0]
        hs = [b[1] for b in blocks if b[0] == 'h']
        if kind == 'h' and lvl <= min(hs) and not (isinstance(val, Roman) and hs.count(lvl) > 1) and (len(hs) == 1 or lvl == 0 or hs.count(lvl) == 1 or lvl < 2):
            title, blocks = val, blocks[1:]
        elif kind == 'p' and len(val) <= 40 and not re.search(r'[.다요]$', val):
            title, blocks = val, blocks[1:]      # 머리표 없는 첫 줄(문서 제목)
        elif kind != 'h' and hs and hs.count(min(hs)) == 1 and min(hs) <= 1:      # 제목 앞에 날짜·머리말이 있는 글
            k = next(k for k, b in enumerate(blocks) if b[0] == 'h' and b[1] == min(hs))
            title, blocks = blocks[k][2], blocks[:k] + blocks[k + 1:]
    top = min([b[1] for b in blocks if b[0] == 'h'] or [1])
    for kind, lvl, val in fold_heads(blocks, top):
        if kind == 'h' and lvl <= top:
            cur_part = {'name': val, 'units': []}
            parts.append(cur_part)
            cur = None
            continue
        if cur_part is None:
            cur_part = {'name': '', 'units': []}
            parts.append(cur_part)
        if kind == 'h' or (kind == 'li' and lvl == 0):
            cur = new_unit(val)
            cur['mark'] = kind
            cur_part['units'].append(cur)
            continue
        if cur is None:                # 부 제목 바로 아래의 목록·글 → 장 제목은 부 이름
            cur = new_unit()
            cur_part['units'].append(cur)
        if kind == 'li' and not cur['items'] and not cur['tables'] and len(cur['paras']) >= 2 and sum(map(len, cur['paras'])) > 90:      # 긴 글 뒤의 목록은 따로 한 장(글이 화면에서 사라지지 않게)
            cur = new_unit(cur['head'])
            cur_part['units'].append(cur)
        if kind == 'p' and len(cur['items']) > 1 and not cur['tables'] and not UNIT_LINE.match(val) and not re.fullmatch(r'\S*(?:https?://|www\.)\S+', val) and (len(val) > 64 or len(nums_in(val)) and not re.match(r'^\s*[(（※*]', val) or cur['paras']):      # 목록 뒤의 글: 짧은 한 줄은 아래 설명, 나머지는 따로 한 장
            cur = new_unit()
            cur_part['units'].append(cur)
        if kind == 'li':
            if lvl <= 1 or not cur['items'] or not cur.get('one'):      # '□ → -' 로 바로 내려온 글은 '-' 가 항목
                cur['one'] = cur.get('one') or lvl <= 1
                cur['items'].append({'text': val, 'sub': []})
            else:
                cur['items'][-1]['sub'].append(val)
        elif kind in ('p', 'note') and UNIT_LINE.match(val):
            cur['unit'] = UNIT_LINE.match(val).group(1)
        elif kind == 'p':
            cur['paras'].append(val)
        elif kind == 'table':
            cur['tables'].append(val)
        elif kind == 'quote':
            cur['quotes'].append(val)
        elif kind == 'img':
            cur['imgs'].append(val)
        elif kind == 'note':
            cur['memo'] = val
    parts = then_now(parts)
    for p in parts:
        p['units'] = tidy_units(one_case(p['name'], side_by_side(p['name'], problem_pairs(p['name'], p['units']))), p['name'])
    return title, [p for p in parts if p['units'] or p['name']]


ORDER = re.compile(r'^((?:첫|둘|셋|넷|다섯|여섯)째(?:\s*(?:날|주|달|단계))?|첫날|이튿날|마지막\s*(?:날|으로)|먼저|우선|다음으로|그다음|이어서|끝으로)(?:에는|에|은|는|부터는|부터)?[\s,]+(?=\S)')


def merge_head(tbl):
    """머리가 두 줄인 표(금액 아래 2026년·2027년)를 한 줄로. 묶음이 하나면 그 단위만 옮기고, 여럿이면 '묶음 이름'을 앞에 붙인다."""
    rows = [list(map(str, r)) for r in tbl if any(str(c).strip() for c in r)]
    n = len(rows[0]) if rows else 0
    if len(rows) < 3 or n < 3 or any(len(r) != n for r in rows[:3]):
        return tbl
    a, b = [c.strip() for c in rows[0]], [c.strip() for c in rows[1]]
    spans = any(j and (not a[j] or a[j] == a[j - 1]) for j in range(1, n))
    is_num = lambda c: bool(re.fullmatch(r'[\d,.\s%△▲-]+', c.strip() or 'x'))   # noqa: E731
    if not spans or b[0] not in ('', a[0]) or not a[0] or any(is_num(c) and not re.fullmatch(r"(19|20)\d{2}|'\d{2}", c) for c in b[1:]) or not any(is_num(c) for c in rows[2][1:]):
        return tbl
    for j in range(1, n):
        a[j] = a[j] or a[j - 1]
    groups = list(dict.fromkeys(a[j] for j in range(1, n) if b[j] and b[j] != a[j]))
    unit = lambda t: (re.search(r'[(（][^()（）]{1,8}[)）]\s*$', t) or [''])[0]   # noqa: E731
    head = [a[0]]
    for j in range(1, n):
        if not b[j] or b[j] == a[j]:
            head.append(a[j])
        elif len(groups) == 1:
            head.append(b[j] + ('' if unit(b[j]) else unit(a[j])))
        else:
            g = a[j][:len(a[j]) - len(unit(a[j]))].strip()
            head.append(f'{g} {b[j]}' + ('' if unit(b[j]) else unit(a[j])))
    return [head] + rows[2:]


def split_rows(tbl):
    """8줄이 넘는 표는 머리 줄을 되풀이해 여러 장으로 나눈다(숫자만 있는 10줄 이하 표는 차트가 되므로 그대로)."""
    rows = [r for r in tbl if any(c.strip() for c in r)]
    n = len(rows) - 1
    if n <= 8 or n <= (13 if all(TIMED.match(r[0].strip()) or TOTAL.match(r[0].strip()) for r in rows[1:]) else 10) and len(rows[0]) <= 5 and all(re.fullmatch(r'[\d,.\s%]+', c or 'x') for r in rows[1:] for c in r[1:]):
        return [tbl]
    k = -(-n // 7)
    step = -(-n // k)
    return [[rows[0]] + rows[1 + i:1 + i + step] for i in range(0, n, step)]


def divided(parts):
    """구분 장을 넣을지: 부가 셋 이상이고 그 가운데 절반 넘게 두 장 이상일 때. 부마다 한 장뿐이면 같은 제목이 두 번 나온다."""
    named = [p for p in parts if p['name']]
    return len(named) >= 3 and sum(len(p['units']) > 1 for p in named) * 2 > len(named)


def named_values(t):
    """'만족도: 급식(82점), 시설(71점), 통학(64점)' · '시설 45백만원, 인력 96백만원' → (머리말, [(이름, 값)], 단위). 셋 이상, 단위가 같을 때만."""
    pat = re.compile(r'([가-힣A-Za-z][가-힣A-Za-z·/ ]{0,11}?)\s*[(（:：]?\s*(\d[\d,]*(?:\.\d+)?)\s*' + UNIT + r'\s*[)）]?\s*(?:[,·/]\s*|$|(?=\s*(?:등|으로|로|이며|순|이다|입니다|이었|였)))')
    k = next((m.start() for m in pat.finditer(t)), None)
    if k is None:
        return None
    got, pos = [], k
    while (m := pat.match(t, pos)):
        got.append((m.group(1).strip(), m.group(2), re.sub(r'\s', '', m.group(3))))
        pos = m.end()
    if not 3 <= len(got) <= 10 or len({g[2] for g in got}) != 1 or got[0][2] in ('일', '월', '년', '분기') or len(t[pos:].strip(' .')) > (30 if re.match(r'\s*(?:으로|로|이며)\s', t[pos:]) else 8):
        return None
    lead, first = t[:k].strip(' :：'), got[0][0].split(' ')
    if len(first) > 1 and all(' ' not in g[0] for g in got[1:]):          # '만족도 조사 결과 급식' → 머리말 + 첫 이름
        lead, got[0] = (lead + ' ' + ' '.join(first[:-1])).strip(), (first[-1],) + got[0][1:]
    if sum(bool(re.search('[이가은는]$', g[0])) for g in got) >= len(got) - 1:      # '부딪힘이 36%, 끼임이 24%'
        got = [(strip_josa(g[0]), *g[1:]) for g in got]
    if len({g[0] for g in got}) != len(got):
        return None
    return lead, [g[:2] for g in got], got[0][2]


def pair_up(units):
    """'□ 현황: …' 바로 다음에 '□ 개선: …' 이 오면 두 장이 아니라 한 장의 맞대기."""
    out, last_h = [], ''
    for u in units:
        if u.get('mark') == 'h':
            last_h = u['head']
        b = out[-1] if out else None
        if b and b.get('mark') == u.get('mark') == 'li' and re.match(r'(?:현황|현행|기존|문제점?)\s*[:：]', b['head']) and re.match(r'(?:개선|변경|향후|해결)\S{0,2}\s*[:：]', u['head']) \
                and not any(x[k] for x in (b, u) for k in ('tables', 'imgs', 'quotes', 'paras')):
            out[-1] = dict(new_unit(last_h), mark='li', items=[{'text': x['head'], 'sub': [i['text'] for i in x['items']]} for x in (b, u)])
        else:
            out.append(u)
    return out


TWIN = re.compile(r'^(\S{0,4}?\s?(?:문제점?|애로\s?사항|쟁점|위험|한계점?|의견|요구|건의|지적|과제|원인)\S{0,2}?)\s*(?:과|와|및|·|,|/)\s*((?:보완|대책|대응|개선|해결|조치|방안|반영|처리)\S{0,4}(?:\s\S{1,4})?)$')


def problem_pairs(name, units):
    """'문제점과 보완' 아래 '□ 문제 / ○ 보완' 이 짝지어 이어지면 장마다 흩지 않고 두 칸 표 한 장으로."""
    m = TWIN.match(re.sub(r'\s+', ' ', name or '').strip())
    if m and 2 <= len(units) <= 6 and all(u['head'] and 1 <= len(u['items']) <= 2 and not any(u[k] for k in ('tables', 'imgs', 'quotes', 'paras')) and not any(i['sub'] for i in u['items']) for u in units):
        return [dict(new_unit(name), tables=[[[m.group(1), m.group(2)]] + [[u['head'], ' · '.join(i['text'] for i in u['items'])] for u in units]])]
    return units


LABELED = re.compile(r'^([가-힣A-Za-z][가-힣A-Za-z ]{0,9}?)\s*[:：]\s*(\S.*)$')


def side_by_side(name, units):
    """'가. A 도구 (장점: … 단점: …) / 나. B 도구 (장점: … 단점: …)' 처럼 같은 이름표를 되풀이하는 후보들은 한 표에서 견준다."""
    if not 2 <= len(units) <= 6:
        return units
    got = []
    for u in units:
        ms = [LABELED.match(i['text']) for i in u['items']]
        if not u['head'] or len(u['head']) > 24 or not 2 <= len(ms) <= 4 or not all(ms) or any(i['sub'] for i in u['items']) or any(u[k] for k in ('tables', 'imgs', 'quotes', 'paras')):
            return units
        got.append((u['head'], [m.group(1) for m in ms], [m.group(2) for m in ms]))
    if any(g[1] != got[0][1] for g in got):
        return units
    return [dict(new_unit(name), tables=[[['구분'] + got[0][1]] + [[h] + v for h, _, v in got]])]


def tidy_units(units, name=''):
    """장 후보 다듬기: 제목만 있는 요점은 모으고, 표가 여럿이거나 표와 목록이 섞이면 나누고, 긴 글은 문단마다 나눈다."""
    out, lone, group, leaves = [], [], '', False
    units = step_heads(pair_up(units))

    def flush():
        if len(lone) == 1:
            out.append(dict(new_unit(lone[0]), group=group))
        elif lone:
            for k in range(0, len(lone), 6):
                out.append(dict(new_unit(group), items=[{'text': t, 'sub': []} for t in lone[k:k + 6]]))
        lone.clear()
    for n, u in enumerate(units):
        mark = u.pop('mark', '')
        u.pop('one', None)
        # 본문 없는 제목이 줄줄이면('가. 사업명 …' '나. 사업비 …') 한 장의 항목들이다
        leaf = mark == 'h' and u['head'] and not has_body(u) and not (n + 1 < len(units) and units[n + 1].get('mark') == 'li')
        if (mark == 'h' or not mark) and not (leaf and leaves):
            flush()
            group = ''
        leaves = leaf
        if not has_body(u):
            if mark == 'h' and n + 1 < len(units) and units[n + 1].get('mark') == 'li':
                group = u['head']      # □ 요점을 거느린 소제목은 장이 아니라 그 장들의 이름표
            elif u['head']:
                lone.append(u['head'])
            continue
        flush()
        kit = showcase(u, name)
        if kit:
            out += [dict(u, group=group, kit=k, page=k[3]) for k in kit[0]] + ([dict(new_unit(u['head']), imgs=kit[1], group=group)] if kit[1] else [])
            continue
        if len(u['paras']) == 1 and not (u['items'] or u['tables'] or u['imgs']):      # '접수 → 심사 → 통보' · '신청서 1부, 계획서 1부, 등본 1부'
            one = u['paras'][0].rstrip(' .')
            arrows, commas = re.split(r'\s*(?:→|➔|⇒|->|▶)\s*', one), re.split(r',\s+', one)
            if 3 <= len(arrows) <= 6 and all(1 < len(x) <= 26 or x in '끝' and x for x in arrows) and not CHANGE.search(one):
                u = dict(u, items=[{'text': x, 'sub': []} for x in arrows], paras=[], flow=True)
            elif (u['head'] or name) and 3 <= len(commas) <= 8 and all(1 < len(x) <= 22 for x in commas) and not re.search(r'(?:다|요|함|음|임)$', one) and re.search(r'서류|준비물|챙길|챙겨|가져올|필요한 것|장보기|구비|지참|구성|품목|종류|목록|과목|재료', u['head'] or name):
                u = dict(u, items=[{'text': x, 'sub': []} for x in commas], paras=[])
        if not u['items'] and 2 <= len(u['paras']) <= 6 and not u['tables'] and all(map(ORDER.match, u['paras'])):
            u = dict(u, items=[{'text': t, 'sub': []} for t in u['paras']], paras=[])
        if not u['items'] and not u['tables'] and not u['imgs'] and 2 <= len(u['paras']) <= 6 and all(len(t) <= 90 and LABELED.match(t) for t in u['paras']):
            u = dict(u, items=[{'text': LABELED.match(t).group(1), 'sub': [LABELED.match(t).group(2)]} for t in u['paras']], paras=[])      # '결제 오류: …' 문단들은 이름과 설명
        if not u['items'] and not u['tables'] and not u['imgs'] and 2 <= len(u['paras']) <= 8 and all(len(t) <= 40 and len(re.findall(r'[.!?](?:\s|$)', t)) <= 1 for t in u['paras']):
            u = dict(u, items=[{'text': t.rstrip('.'), 'sub': []} for t in u['paras']], paras=[])      # 한 줄짜리 글이 이어지면 목록
        # 항목 하나에 이름 붙은 값이 셋 이상이면 그 항목은 따로 차트 한 장
        nv = [i for i in u['items'] if len(u['items']) > 1 and not i['sub'] and named_values(i['text'])]
        own = [dict(new_unit(named_values(i['text'])[0] or u['head']), items=[i], group=group or u['head']) for i in nv]
        if nv:
            u = dict(u, items=[i for i in u['items'] if i not in nv])
        said = [t for t in u['quotes'] if CITE.match(t)] if u['items'] or u['tables'] else []      # 말한 사람이 있는 따옴표는 따로 한 장
        own += [dict(new_unit(), quotes=[t]) for t in said]
        u = dict(u, quotes=[t for t in u['quotes'] if t not in said])
        if u['tables'] and len(u['items']) <= 1:      # 표에 딸린 글: 수를 늘어놓았거나 길면 따로 한 장, 짧으면 표 아래 한 줄
            far = [t for t in u['paras'] if len(nums_in(t)) >= 3 or len(t) > 90]
            own += [dict(new_unit(), paras=[t], group=group or u['head']) for t in far]
            u = dict(u, paras=[t for t in u['paras'] if t not in far])
        if len(u['items']) > 8 and not value_rows([i['text'] for i in u['items']]) and not year_series([i['text'] for i in u['items']]):      # 목록이 길면 나눈다(잘라 버리지 않는다)
            k = -(-len(u['items']) // 6)
            step = -(-len(u['items']) // k)
            for n_ in range(1, k):
                own.insert(n_ - 1, dict(new_unit(u['head']), items=u['items'][n_ * step:(n_ + 1) * step], group=group, page=f'{n_ + 1}/{k}'))
            u = dict(u, items=u['items'][:step], page=f'1/{k}')
        cut = [split_rows(merge_head(t)) for t in u['tables']]
        part_of = {id(t): f'{k}/{len(c)}' for c in cut if len(c) > 1 for k, t in enumerate(c, 1)}
        u['tables'] = [t for c in cut for t in c]
        if u['tables'] and (len(u['tables']) > 1 or len(u['items']) > 1):
            bits = [dict(new_unit(u['head']), tables=[t], unit=u.get('unit'), page=part_of.get(id(t), '')) for t in u['tables']]
            bits[-1]['paras'] = u['paras'] if len(u['items']) <= 1 else []
            rest = dict(new_unit(u['head']), items=u['items'], paras=[] if bits[-1]['paras'] else u['paras'], quotes=u['quotes'])
            bits += [rest] if has_body(rest) else []
        elif not u['items'] and not u['tables'] and len(u['paras']) > 1:
            bits = [dict(new_unit(u['head']), paras=[t]) for t in u['paras']]
            bits[-1]['quotes'] = u['quotes']
        else:
            bits = [u]
        if u['imgs'] and (bits[0]['items'] or bits[0]['tables']):
            bits[0]['imgs'], pics = [], u['imgs']
            bits.append(dict(new_unit(u['head']), imgs=pics))
        bits = [dict(b, imgs=b['imgs'][k:k + 8], **({'page': f'{k // 8 + 1}/{-(-len(b["imgs"]) // 8)}'} if len(b['imgs']) > 8 else {})) for b in bits for k in range(0, max(1, len(b['imgs'])), 8)]      # 사진이 많으면 여덟 장씩
        out += [dict(b, group=group) for b in bits if has_body(b)] + own
    flush()
    return out


# ---------------------------------------------------------------- 3. 단위 → 레이아웃
UNITS = ('% 퍼센트 %p 배 건 명 인분 개사 개소 개교 개국 개월 개 곳 원 천원 만원 백만원 천만원 억원 조원 억 조 톤 t kg g km cm mm m m² m³ km² cm² mL ml L ℃ °C ha ㎡ ㎥ 평 년 주 일 '
         '실 석 면 학급 강좌 과목 필지 시간 분기 분 초 회 점 위 종 호 대 권 편 쪽 가구 세대 농가 기업 팀 kW MW GWh kcal W MB GB TB 표').split()
# 긴 단위부터 맞춰 '3개월' 이 '3개' 로 읽히지 않게, '백만 원' 처럼 띄어 쓴 돈 단위도 하나로
UNIT = '(' + '|'.join(re.sub(r'원$', r'\\s?원', re.escape(u)) if len(u) > 1 and u.endswith('원') else re.escape(u)
                      for u in sorted(UNITS, key=len, reverse=True)) + ')'
NUM = re.compile(r'(?<![\w.,])(\d[\d,]*(?:\.\d+)?)\s*' + UNIT + r'(?![A-Za-z])')
LASTING = re.compile(r'(?<![\w.,])(\d+\s*시간\s*\d+|\d+\s*분\s*\d+)\s*(분|초)(?![가-힣]*전)')      # '3분 40초' '1시간 20분' 은 한 값
MONEY = re.compile(r'(?<![\w.,])(\d[\d,.]*\s*만\s*\d[\d,]*(?=\s*원)|\d[\d,.]*\s*조(?:\s*\d[\d,]*\s*[천백]?\s*억)?|\d[\d,.]*\s*[천백]?\s*억(?:\s*\d[\d,]*\s*[천백]?\s*만)?)\s*(원|달러|유로|엔)')
YEAR = re.compile(r'^\s*[\'’]?((?:19|20)\d{2})(?:\s*[년.]\s*(\d{1,2})(?![\d분])\s*월?)?\s*년?(?!\d)')
PERIOD = r'(?:\d{1,2}\s*[~∼–-]\s*\d{1,2}\s*월|\d{1,2}\s*월(?:\s*[~∼–-]\s*\d{1,2}\s*월)?(?:\s*(?:초|중순|말))?|[1-4]\s*분기|[상하]반기|\d{1,2}\s*(?:주차|일차|차시|단계|개월\s*차|차\s*년도|년\s*차))'
CLOCK = r'(?:오전|오후)?\s*\d{1,2}:\d{2}(?:\s*[~∼–-]\s*\d{1,2}:\d{2})?|(?:오전|오후)?\s*\d{1,2}\s*시(?:\s*(?:\d{1,2}\s*분|반))?|(?:(?:19|20)\d{2}\s*[년.]\s*)?' + PERIOD + r'|(?:\d{1,2}\s*월\s*)?\d{1,2}\s*일(?:\s*\(.\))?|(?:19|20)\d{2}\s*년?|\d{1,2}[./]\s?\d{1,2}\.?(?:\s*\(.\))?'
WHEN = re.compile(r'^\s*(?:((?:[\'’]?(?:19|20)|[\'’‘])\d{2})\s*[년.]?\s*)?(' + PERIOD + r')(?![가-힣])\s*[:：.)\]-]?\s*')
WHEN_TAIL = re.compile(r'\s*[(（]\s*((?:(?:19|20)\d{2}\s*[년.]?\s*)?' + PERIOD + r'|(?:19|20)\d{2}\s*년?)\s*[)）]\s*$')
WHEN_DASH = re.compile(r'\s+[—–-]\s+((?:(?:19|20)\d{2}\s*[년.]?\s*)?' + PERIOD + r')\s*(?:까지)?\.?$')
ICON_WORDS = [('search', '검색 찾 탐색 조회'), ('doc', '문서 서류 보고 계약 신청'), ('link', '연계 연결 협력 네트워크'),
              ('users', '사람 고객 참여 인력 직원 농가 기업'), ('chart', '성과 실적 매출 증가 지표 통계'), ('bolt', '속도 신속 단축 즉시'),
              ('leaf', '친환경 탄소 녹색 환경 작물 농업'), ('rocket', '확산 출시 사업화 창업 성장'), ('shield', '안전 보안 품질 인증'),
              ('clock', '시간 기간 일정 지연'), ('target', '목표 전략 집중 핵심'), ('check', '완료 개선 해결 달성'),
              ('gear', '시스템 자동 공정 기술 장비'), ('chat', '소통 상담 홍보 안내'), ('globe', '해외 수출 글로벌 국제'),
              ('money', '비용 예산 절감 수익 기술료 투자'), ('ai', 'AI 인공지능 데이터 디지털 분석'), ('patent', '특허 지식재산 IP 기술이전'),
              ('building', '기관 센터 시설 지자체'), ('drop', '수분 관수 급수 물주기 빗물'), ('temp', '온도 난방 냉방 습도'), ('sun', '햇빛 태양 채광 날씨'), ('warn', '위험 주의 사고 우려 재해'),
              ('truck', '배송 유통 물류 납품 운송'), ('book', '교육 학습 교재 수업 도서'), ('heart', '건강 복지 돌봄 의료 봉사'), ('calendar', '행사 축제 예약 날짜'), ('food', '식품 음식 급식 식사 메뉴'),
              ('camera', '사진 영상 촬영'), ('bell', '알림 경보'), ('lock', '비밀번호 개인정보'), ('tool', '수리 정비 공사 설치'), ('phone', '전화 콜센터'), ('mail', '메일 우편'), ('home', '주택 주거 가정'), ('pin', '현장 지역 마을 장소'), ('box', '제품 상품 포장 재고'),
              ('edit', '작성 기록 글쓰기'), ('cycle', '순환 반복 재활용 교체')]


def guess_icon(t):
    for name, words in ICON_WORDS:
        if any(w in t for w in words.split()):
            return name
    return 'star'


def roomy(t, n):
    """로마자 글은 한글의 절반 남짓한 폭 — 같은 자리에 더 많은 글자가 들어간다."""
    return int(n * 1.7) if len(re.findall(r'[A-Za-z]', t)) > len(t) * .5 and not re.search(r'[가-힣]', t) else n


def _split_head(t, n):
    """문장을 제목(최대 n자)과 나머지 설명으로 어긋남 없이 나눈다."""
    norm = re.sub(r'\s+', ' ', str(t)).strip()
    n = roomy(norm, n)
    if len(norm) <= n:
        return norm, ''
    for sep in (' - ', ' — ', ' – ', ': ', '(', ', ', ' → ' if not re.search(r'\d\S*\s*→\s*\d', norm) else '\0', '으로 ', '하여 ', '하고 '):
        k = norm.find(sep)
        if (2 if sep in (' - ', ' — ', ' – ', ': ', '(') else 6) <= k <= n:
            if sep == '(':
                tail = norm[k:].strip(' ,.')
                return norm[:k].strip(), tail[1:-1] if tail.find(')') == len(tail) - 1 else tail
            keep = len(sep) - 1 if sep[0] in '으하' else 0
            return norm[:k + keep].strip(), norm[k + len(sep):].strip(' ,.')
    k = norm.rfind(' ', 0, n)                      # 낱말 사이에서만 끊는다
    head = norm[:k if k >= n * .4 else n - 1].rstrip(' ,')
    return head + '…', norm[len(head):].strip(' ,.')


def short(t, n=34):
    """한 장에 들어갈 길이로: 첫 마디까지, 그래도 길면 자르고 …"""
    return _split_head(t, n)[0]


def nums_in(t):
    """글 속의 (숫자, 단위). '1억 2,000만 원' 은 통째로, '2인 1조'(두 사람 한 조)와 기간·연도는 세지 않는다."""
    got = [(m.start(), m.end(), re.sub(r'\s+', ' ', m.group(1)), m.group(2)) for p_ in (MONEY, LASTING) for m in p_.finditer(t)]
    for m in NUM.finditer(t):
        v, unit = m.group(1).rstrip(','), re.sub(r'\s', '', m.group(2))
        if unit in ('개월', '년') and re.match(r'\s*차', t[m.end():]) or unit == '년' and re.search(r"['’‘]\s*$", t[:m.start()]):
            continue
        if unit == '대' and re.fullmatch('[1-9]0', v) and re.search(r'(?:^|[,·(~]|특히|연령|이하|[1-9]0대)\s*$', t[:m.start()]):      # '20대는' 은 나이
            continue
        if unit == '년' and re.search(r'(?:최근|지난|앞으로|향후)\s*$', t[:m.start()]) and re.match(r'\s*(?:사이|동안|간|새)', t[m.end():]) or unit == '인분' and v == '1' and re.match(r'\s*\d', t[m.end():]):      # '최근 5년 사이' '1인분 520kcal' 은 잰 값이 아니라 기준
            continue
        if unit == '일' and re.search(r'\d\s*월\s*$', t[:m.start()]):      # 날짜
            continue
        if unit == '분' and re.search(r'\d\s*시\s*$', t[:m.start()]):      # 시각
            continue
        if any(a <= m.start() < b for a, b, *_ in got) or unit in ('분기', '주') and re.match(r'\s*차|', t[m.end():]).group(0) + unit != '주':
            continue
        if unit == '조' and re.search(r'\d\s*인\s*$', t[:m.start()]) or unit == '년' and re.fullmatch(r'(19|20)\d{2}', v):
            continue
        got.append((m.start(), m.end(), v, unit))
    return [(v, u) for *_, v, u in sorted(got)]


JOSA = r'(?:에서는|에는|에서|이|가|은|는|을|를|의|에|로|으로|와|과|도|이며|이고)'


KEEP_END = re.compile(r'(?:평|단|원|물|증|추|국|농|허|인|참|휴|여|주|정|시|대|작|전문)가$|(?:차|나|높|길|넓|깊|종|사|놀|어린)이$|(?:회|합|협|동|주|문|심|논|건|강|편|정|상)의$|(?:성|결|효|학|경|초|통|부|사)과$|(?:도|진|경|활|항|선|통|서|피)로$|(?:마|가|고)을$')


def strip_josa(x):
    """끝의 조사를 뗀다. '만족도' '평가' '회의' '결과' 처럼 조사와 같은 글자로 끝나는 낱말은 그대로."""
    if KEEP_END.search(x) or x.endswith('도'):
        return x
    return re.sub(r'(?<=[가-힣A-Za-z0-9)])' + JOSA + r'$', '', x)


def best_num(ns, t=''):
    """한 항목의 여러 수 가운데 말하려는 수: 백분율·배 → 큰돈 → 처음 것."""
    out = nums_in(re.sub(r'[(（][^()（）]*[)）]', ' ', t)) if t else []      # 괄호 속은 덧붙인 말
    ns = [n for n in ns if n in out] or ns
    if len(ns) > 1 and ns[0][1] == ns[1][1] and re.search(re.escape(ns[0][0]) + r'\s*' + re.escape(ns[0][1]) + r'\s*(?:중|가운데)(?:에서?)?\s', t):      # '128곳 가운데 31곳이 비어 있다' 는 31곳
        return ns[1]
    if re.search(r'→|에서\s*(?:지금(?:은)?\s*|현재\s*|올해\s*)?(?:약\s*)?\d', t) and len(ns) > 1:       # '12명 → 31명' '41%에서 57%로' 는 바뀐 뒤의 값
        return ns[-1]
    if ns[-1][1] == '원' and len(ns) > 1 and re.search(re.escape(ns[-1][0]) + r'\s*원\s*$', t):      # '기본 30분 1,000원' 은 값이 1,000원
        return ns[-1]
    return next((n for n in ns if n[1] in ('%', '퍼센트', '배')), None) or next((n for n in ns if '원' in n[1] and (n[1] != '원' or re.search('[억조]', n[0]))), None) or ns[0]


def label_without(t, num):
    """숫자를 뺀 이름표. 숫자 뒤에 조사가 붙은 문장이면('폐기율이 12.4%로 목표를 넘음') 숫자 앞의 말만."""
    if roomy(t, 10) > 10 and num[0] in t:      # 'Cooling costs rose 18% in two years' → 'Cooling costs'
        en = re.sub(r'(?:\s+(?:reach(?:es|ed)?|rose|grew|fell|dropped|is|are|was|were|has|have|by|to|at|of|in|about|around|over|up|down|nearly|only|from|will|be))+$', '', t[:t.index(num[0])].rstrip(' $€£:('), flags=re.I).strip(' ,:-–—')
        if 3 <= len(en) <= 36:
            return en
    tag = re.match(r'^([가-힣A-Za-z][가-힣A-Za-z0-9· ]{0,11}?)\s*(?:[:：]|\s[—–-]\s)\s*\S', t)
    if tag:                                       # '수학: 14.2% 단축' → 수학
        return tag.group(1)
    than = re.match(r'^([가-힣A-Za-z][가-힣A-Za-z ]{1,16}?)(?:이|가|은|는)\s+(?:지난|작년|전년|올해|목표|기존|예년)', t) or re.match(r'^(\D{3,20}?)\s*(?:(?<=\s)약\s*)?\d[\d,.]*\s*' + UNIT + r'\s*으?로\s', t)
    if than and num[1] in ('%', '퍼센트', '배', '%p'):                                      # '신규 고객이 지난 분기보다 32% …' → 신규 고객
        return short(strip_josa(than.group(1).strip(' ,:')), 20)
    was = re.match(r'^([^\d(（][^(（]{1,22}?)(?:이|가|은|는|을|를)?\s*(?:(?<=\s)약\s*)?(?:\d[\d,.]*\s*' + UNIT + r'?\s*){1,2}(?:[(（][^()（）]*[)）])?\s*(?:→|에서)', t)
    if was:                                       # '앱 비중이 41%에서 57%로' → 앱 비중
        return short(re.sub(r'\s+(?:평균|약|총|최대|최소|하루|연간|월|연|월평균|연평균)$', '', was.group(1).strip(' ,:')), 20)
    m = re.search(re.escape(num[0]).replace(r'\ ', r'\s*') + r'\s*' + r'\s*'.join(map(re.escape, num[1])), t)
    pre, post = (t[:m.start()], t[m.end():]) if m else (t, '')
    trim = lambda x: strip_josa(re.sub(r'(?:^|\s+)(평균|약|총|하루|연간|월)\s*$', '', x.strip(' ,:·-(→')).strip()).strip(' ,:·-(')   # noqa: E731
    of = re.match(r'(.{2,}?)(?:이|가|은|는)\s+(\S.*?)의\s*(?:약\s*)?$', pre)
    if of and num[1] in ('%', '퍼센트'):          # '난방비가 경영비의 38%' → '경영비 중 난방비'
        return short(f'{of.group(2)} 중 {of.group(1)}', 20)
    if len(pre) > 18:                             # '…현원 62명으로 충원율 77.5%' → 숫자 바로 앞 마디만
        pre = re.split(r'(?<=으로)\s|(?<=에서)\s|(?<=하여)\s|(?<=하고)\s|,\s', pre)[-1] if len(trim(re.split(r'(?<=으로)\s|(?<=에서)\s|(?<=하여)\s|(?<=하고)\s|,\s', pre)[-1])) >= 2 else pre
    if len(trim(pre)) >= 2 and (not post.strip(' .,)') or re.match(r'[가-힣(]', post)):
        s = trim(pre)
    else:
        s = re.sub(r'\s+', ' ', re.sub(r'^' + JOSA + r'(?=\s)', '', post) if len(pre.strip()) < 2 else pre + ' ' + post)
    return short(s.strip(' ,:·-.'), 18) or '항목'


def lost_text(t, num, label):
    """이름표에 다 못 담은 말이 있으면 원래 문장을 설명으로 돌려준다."""
    tag = re.match(re.escape(label) + r'\s*[:：]\s*', t)      # '민원 처리 기간: 평균 7일 → 4일' 에서 이름표를 되풀이하지 않는다
    t = t[tag.end():] if tag else t
    paren = re.fullmatch(r'\s*(?:' + re.escape(label) + r'\s+)?(?:약\s*|총\s*)?' + re.escape(num[0]) + r'\s*' + re.escape(num[1]) + r'\s*[(（]([^()（）]+)[)）]\s*\.?', t)      # '7개(신규 2개, 계속 5개)' → 괄호 안만
    if paren:
        return clip(paren.group(1), 44)
    left = re.sub(r'[\s,.:·()]', '', t).replace(re.sub(r'[\s,.]', '', num[0] + num[1]), '')
    return clip(t, 44) if len(left) - len(re.sub(r'[\s,.:·()…]', '', label)) > 4 else None


def clip(t, n):
    """낱말 중간에서 끊지 않고 n자까지. 문장이 여럿이면 들어가는 문장까지만."""
    t = re.sub(r'\s+', ' ', t).strip()
    n = roomy(t, n)
    if len(t) <= n:
        return t
    cut = [m.end() for m in re.finditer(r'[.!?](?=\s)', t) if m.end() <= n]
    if cut:
        return t[:cut[-1]]
    k = t.rfind(' ', 0, n)
    return t[:k if k > n * .5 else n - 1].rstrip(' ,') + '…'


MONTH = r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?'
_MD = r'(?:' + MONTH + r'(?:\s+\d{1,2})?(?:,?\s+20\d\d)?|Q[1-4](?:\s+20\d\d)?|(?:Week|Day|Phase)\s+\d+)'
WHEN_EN = re.compile(r'^(' + _MD + r'(?:\s*(?:to|[-–~])\s*(?:' + _MD + r'|\d{1,2}))?)\s*(?::|\s[–—-])\s*(\S.*)$')


def when_of(t):
    """항목 앞(또는 끝 괄호)의 시기 → (시기, 나머지). '2027년 2분기: 설치' · '3월 채용' · '로봇 설치 (5월)'"""
    tidy = lambda w: re.sub(r'\s*([~∼–-])\s*', r'\1', re.sub(r'\s+', ' ', w)).strip()   # noqa: E731
    m = ORDER.match(t)
    if m:
        return tidy(m.group(1)), t[m.end():].strip()
    m = DATED.match(t)
    if m:
        return tidy(m.group(1)), t[m.end():].strip()
    m = WHEN_EN.match(t)
    if m:
        return tidy(m.group(1)), m.group(2).strip()
    m = WHEN.match(t)
    if m and t[m.end():].strip():
        return tidy((m.group(1) + ' ' if m.group(1) else '') + m.group(2)), t[m.end():].lstrip(' .:)-–').rstrip(' .:')
    m = re.match(r'^((?:오전|오후|저녁|밤)?\s*\d{1,2}:\d{2}(?:\s*[~∼–-]\s*\d{1,2}:\d{2})?)\s+(?=[^\d\s~∼–-])', t)      # '10:00 개막식'
    if m:
        return tidy(m.group(1)), t[m.end():].strip()
    m = re.match(r'^((?:19|20)\d{2}(?:\.\s?\d{1,2})?\.?\s*[~∼–-]\s*(?:현재|지금|(?:19|20)\d{2}(?:\.\s?\d{1,2})?\.?)?)\s*(?:[:：)]\s*|\s)(?=[^\d\s~∼–-])', t)      # '2021 ~ 현재: 연구소'
    if m:
        return tidy(m.group(1)), t[m.end():].strip()
    m = YEAR.match(t)
    if m and t[m.end():].strip(' .:)-~') and not re.match(r'[\s.]*[~∼]', t[m.end():]):
        return m.group(1) + ('.' + m.group(2) if m.group(2) else ''), re.sub(r'^(?:에는|에|부터는?|까지)\s+', '', t[m.end():].strip(' .:)-'))
    m = WHEN_TAIL.search(t) or WHEN_DASH.search(t)
    if m and t[:m.start()].strip():
        return tidy(m.group(1)), t[:m.start()].strip()
    m = re.search(r'\s*[(（]\s*(\d{1,2})\.\s*(\d{1,2})\.?\s*(까지|부터)?\s*[)）]$', t)      # '서류 심사(3. 2.)'
    if m and 1 <= int(m.group(1)) <= 12 and 1 <= int(m.group(2)) <= 31 and t[:m.start()].strip():
        return f'{m.group(1)}. {m.group(2)}.' + (m.group(3) or ''), t[:m.start()].strip()
    m = re.match(r'^([^:：]{1,20}?)\s*[:：]\s*(\S.*)$', t)      # '모집: 2월' '지원: 4월 ~ 10월'
    if m and re.fullmatch(r'(?:(?:19|20)\d{2}\s*[년.]?\s*)?(?:' + PERIOD + r'|\d{1,2}\s*월\s*\d{1,2}\s*일)(?:\s*[~∼–-]\s*(?:' + PERIOD + r'))?', m.group(2).strip()):
        return tidy(m.group(2)), m.group(1)
    return '', t


COUNT = ('일', '회', '주', '년', '명', '개', '곳', '분', '시간', '개월', '대', '종', '건', '개소')
TAG = re.compile(r'^[(（\[]\s*([^()（）\[\]]{1,10})\s*[)）\]]\s*(\S.*)$')
TASK = re.compile(r'^(.{2,}?)\s*[(（]\s*(?:담당\s*[:：]?\s*)?([^,()（）:：]{2,14}?)\s*(?:[,/]\s*([^()（）]*?(?:까지|월|일|중|초|말|\d{1,2}[./]\s?\d{1,2})[^()（）]*?))?\s*[)）]\s*\.?$')


def value_rows(texts, head=''):
    """'20대 65점' '30대 69점' … 처럼 줄마다 이름과 값 하나, 단위가 모두 같을 때 (넷 이상) → named_values 와 같은 모양"""
    got = [re.match(r'^(\S.{0,17}?)\s*(?:[:：]\s*|[(（]\s*|\s)(\d[\d,]*(?:\.\d+)?)\s*' + UNIT + r'\s*[)）]?\.?$', t.strip()) for t in texts]
    own = re.search(r'[(（]\s*' + UNIT + r'\s*[)）]\s*$', head)      # '나이대별 만족도(점)' 아래의 '20대 65'
    if own and 3 <= len(texts) <= 10 and all(texts):
        bare = [re.fullmatch(r'(\S.{0,17}?)\s*[:：]?\s+(\d[\d,]*(?:\.\d+)?)', t.strip()) for t in texts]
        if all(bare) and len({m.group(1) for m in bare}) == len(bare):
            return '', [(m.group(1).strip(), m.group(2)) for m in bare], own.group(1)
    if not 4 <= len(got) <= 10 or not all(got) or len({m.group(3) for m in got}) != 1 or got[0].group(3) in ('일', '월', '년', '분기') or len({m.group(1) for m in got}) != len(got):
        return None
    return '', [(re.sub(r'\s*[(（][^()（）]*$', '', m.group(1)).strip() or m.group(1).strip(), m.group(2)) for m in got], re.sub(r'\s', '', got[0].group(3))


TIMED = re.compile(r"^(?:(?:19|20)\d{2}(?!\d).*|'\d{2}.*|\D{0,3}\d+\s*(?:월|분기|주차|차|일|호|회차?).*|[상하]반기)$")
TOTAL = re.compile(r'^(?:합\s*계|총\s*계|소\s*계|계|총합|전체|total)$', re.I)


def drop_totals(hdr, body):
    """차트에 함께 그리면 다른 막대를 눌러 버리는 합계 줄·칸을 뺀다(정말 나머지의 합일 때만) → (머리, 줄, 합계를 적은 한 줄)"""
    name = lambda t: re.sub(r'\s*[(（][^()（）]*[)）]\s*$', '', t).strip()   # noqa: E731
    same = lambda a, b: abs(a - b) <= max(abs(a), abs(b)) * .005 + 1e-9   # noqa: E731
    said, n = [], len(hdr)
    if len(body) >= 3 and TOTAL.match(name(body[-1][0])) and '%' not in ''.join(body[-1]) and all(same(sum(number(r[j]) for r in body[:-1]), number(body[-1][j])) for j in range(1, n)):
        t, body = body[-1], body[:-1]
        said = [(f'{name(hdr[j])} ' if n > 2 else '') + t[j].strip() + (column_unit(hdr[j], [t[j]]) if '%' not in t[j] else '') for j in range(1, n)]
    d = next((j for j in range(3, n) if re.match(r'^(?:증\s*감|차이|증가|감소)(?:액|분|량)?$', name(hdr[j]))), None)      # 앞 두 열의 차이는 새 값이 아니다
    if d and all(same(number(r[d - 1]) - number(r[d - 2]), number(r[d])) or same(number(r[d - 2]) - number(r[d - 1]), number(r[d])) for r in body):
        if said:
            said = [x for j, x in enumerate(said, 1) if j != d]
        hdr, body, n = hdr[:d] + hdr[d + 1:], [r[:d] + r[d + 1:] for r in body], n - 1
    k = next((j for j in range(1, n) if TOTAL.match(name(hdr[j]))), None)
    if k and n >= 4 and len(body) >= 2 and all(same(sum(number(r[j]) for j in range(1, n) if j != k), number(r[k])) for r in body):
        if not said and len(body) <= 4:
            said = [f'{r[0].strip()} {r[k].strip()}{column_unit(hdr[k], [r[k]])}' for r in body]
        elif said:
            said.append(said.pop(k - 1).replace(name(hdr[k]), '모두', 1))
        hdr, body = hdr[:k] + hdr[k + 1:], [r[:k] + r[k + 1:] for r in body]
    return hdr, body, '합계: ' + ' · '.join(said) if said else ''


def turn_time(hdr, body):
    """때가 가로로 놓인 표(구분 | 2024년 | 2025년 | …)는 돌려서 때를 가로축에. 줄이 셋 이하이고 단위가 같을 때만."""
    if not 3 <= len(hdr) - 1 <= 12 or len(body) > 3 or not all(TIMED.match(h.strip()) for h in hdr[1:]) or all(TIMED.match(r[0].strip()) for r in body):
        return hdr, body
    if len({column_unit(r[0], r[1:]) for r in body}) != 1:
        return hdr, body
    return [hdr[0]] + [r[0] for r in body], [[re.sub(r'\s*[(（][^()（）]*[)）]\s*$', '', h)] + [r[j] for r in body] for j, h in enumerate(hdr[1:], 1)]


def year_board(hdr, body, *, invalid=None):
    """지표 × 연도 표 → 실적판 {years, items}. 한 축에 그릴 수 없는 것만: 단위가 서로 다르거나 지표가 넷 이상."""
    if not hdr or not body or any(len(r) != len(hdr) for r in body):
        return None
    if 3 <= len(hdr) - 1 <= 8 and all(year_data.YEAR.fullmatch(str(y).strip()) for y in hdr[1:]):
        years, names, cells = hdr[1:], [r[0].strip() for r in body], [[c.strip() for c in r[1:]] for r in body]
    elif 3 <= len(body) <= 8 and all(year_data.YEAR.fullmatch(str(r[0]).strip()) for r in body):
        years, names, cells = [r[0] for r in body], [h.strip() for h in hdr[1:]], [[r[j].strip() for r in body] for j in range(1, len(hdr))]
    else:
        return None
    years = [re.sub(r'\s*년$', '', str(y).strip()) for y in years]
    if not 2 <= len(names) <= 6 or not all(names) or any(TOTAL.match(n) for n in names):
        return None
    if not year_data.valid_years(years):
        return invalid
    units = []
    for n, r in zip(names, cells):
        got = [c for c in r if c not in year_data.EMPTY]
        if len(got) < 2 or r[-1] in year_data.EMPTY or not all(year_data.CELL.fullmatch(c) for c in got):
            return invalid
        percent = sum(c.endswith('%') for c in got)
        if 0 < percent < len(got):
            return invalid
        unit = column_unit(n, got) or (re.search(r'[(（]\s*([^()（）\d][^()（）]{0,9})\s*[)）]\s*$', n) or [None, ''])[1]
        if percent and unit not in ('%', '퍼센트'):
            return invalid
        units.append(unit)
    if len(names) < 4 and (len({w.replace(' ', '') for w in units}) == 1 or '' in units):
        return None
    if set(units) == {'%'} and all(99 <= sum(number(r[j]) for r in cells if r[j][:1].isdigit()) <= 101 for j in range(len(years))):
        return None                                           # 다 더해 100% 면 몫의 변화(누적 막대)
    return {'years': years, 'items': [{k: v for k, v in {'label': re.sub(r'\s*[(（][^()（）]*[)）]\s*$', '', n) or n, 'unit': w, 'trend': [c.replace('%', '') or '-' for c in r]}.items() if v}
                                      for n, w, r in zip(names, units, cells)]}


def year_series(texts):
    """'2023년 32호, 2024년 58호, 2025년 85호' → ([연도], [값], 단위). 한 줄에 있든 항목마다 하나씩 있든."""
    pat = re.compile(r'((?:19|20)\d{2})\s*년?\s*(?:에는|에|은|는|[:：(])?\s*(\d[\d,]*(?:\.\d+)?)\s*' + UNIT + r'(?![A-Za-z])\s*[)）]?')
    got = [pat.findall(t) for t in texts]
    if not any(got):                      # '1월 310건, 2월 520건, 3월 380건' · '1분기 …'
        for w in ('월', '분기', '주차'):
            pat = re.compile(r'(?<![\d.])(\d{1,2})\s*' + w + r'\s*(?:에는|에|은|는|[:：(])?\s*(\d[\d,]*(?:\.\d+)?)\s*' + UNIT + r'(?![A-Za-z])\s*[)）]?')
            got = [[(f'{int(a):02d}{w}', b, c) for a, b, c in pat.findall(t)] for t in texts]
            if any(got):
                break
    flat = [g for gs in got for g in gs]
    units = {re.sub(r'\s', '', g[2]) for g in flat}
    years = [g[0] for g in flat]
    if not 3 <= len(flat) <= 12 or len(units) != 1 or years != sorted(set(years)) or units & {'월', '일'}:
        return None
    if len(texts) > 1 and any(len(g) != 1 or len(pat.sub('', t).strip(' .,·')) > 6 for g, t in zip(got, texts)):
        return None                       # 항목에 숫자 말고 할 말이 더 있으면 차트로 줄이지 않는다
    return [y.lstrip('0') for y in years], [number(g[1]) for g in flat], units.pop()


SHARE = re.compile(r'\s*([^,·/%]*?[^\s,·/%\d][^,·/%]*?)\s*[:：]?\s*(\d{1,3}(?:\.\d+)?)\s*%\s*(?:[,·/]|$)')
CHANGE = re.compile(r'(\d[\d,]*(?:\.\d+)?)\s*' + UNIT + r'?\s*(?:→|->|➔|⇒|에서)\s*(?:[\'’‘]?\d{2,4}\s*년\s*)?(\d[\d,]*(?:\.\d+)?)\s*' + UNIT)


def change_of(t):
    """'이용자 12,000명 → 18,000명' → (이름, 앞, 뒤, 단위)"""
    m = CHANGE.search(t)
    if not m or (m.group(2) and re.sub(r'\s', '', m.group(2)) != re.sub(r'\s', '', m.group(4))) or m.group(4) == '년':
        return None
    name = strip_josa(t[:m.start()].strip(' :：,·(（')).strip()
    return (name or '변화', number(m.group(1)), number(m.group(3)), re.sub(r'\s', '', m.group(4)))


def number(t):
    v = float(t.replace(',', '').replace('%', ''))
    return int(v) if v == int(v) else v


def column_unit(name, cells):
    """표 열의 단위 — 원문에 적힌 것만: '매출(억원)' · 칸의 % · '…건수'."""
    m = re.search(r'[(（]\s*(?:단위\s*[:：]\s*)?' + UNIT + r'\s*[)）]\s*$', name)
    if m:
        return m.group(1)
    m = re.search(r'[(（]\s*([A-Za-zµ℃°%/·²³]{1,7})\s*[)）]\s*$', name)      # 표에서만 쓰는 단위: (ms) (kWh) (℃)
    if m and all(re.fullmatch(r'[\d,.\s%-]*', c) for c in cells):
        return m.group(1)
    if all('%' in c for c in cells):
        return '%'
    return '건' if name.strip().endswith('건수') else ''


def number_item(t, n, unit=True):
    bits = [b.strip() for b in re.split(r',\s+', t)]
    own = next((b for b in bits if n in nums_in(b)), None)
    if 2 <= len(bits) <= 3 and own and all(len(nums_in(b)) == 1 and len(b) <= 20 for b in bits):      # '창업 38팀, 신규 고용 112명' → 앞의 수가 값, 나머지는 설명
        if own != bits[0] and re.fullmatch(r'[\d.,억조천백만원\s]+', own):      # '투자 유치 6건, 14억원' → 이름은 첫 마디에만 있다
            own, n = bits[0], nums_in(bits[0])[0]
        lab, more = label_without(own, n), ', '.join(b for b in bits if b != own)
    else:
        lab = label_without(t, n)
        more = lost_text(t, n, lab)
    ch = change_of(t) if '→' in t else None
    if '→' in t and not ch and not more and (far := re.search(r'\d[\d,.]*\s*' + UNIT + r'\s*→\s*(\d[\d,.]*)\s*' + UNIT, t)):      # '4분 → 30초' 처럼 단위가 바뀌어도 앞값을 남긴다
        more = re.sub(r'\s*→\s*', ' → ', far.group(0))
    par = re.match(r'^(\S[^()（）]*?)\s*[(（]\s*([^()（）]{2,24}?)\s*[)）]?$', lab) if not more else None
    if par and re.search(r'\d', par.group(2)) and re.search(r'[(（]\s*' + re.escape(par.group(2)) + r'\s*[)）]\s*$', t):      # '방문자 18,240명 (지난주 16,900명)' → 괄호는 설명으로
        lab, more = par.group(1), par.group(2)
    if ch and not more:
        more = re.sub(r'\s*→\s*', ' → ', t[CHANGE.search(t).start():]).strip(' ().')
    lab = re.sub(r'\s*[(（][^()（）]*$', '', lab) or lab                # '상점 개설(점포당' → 상점 개설
    if lab in ('처음', '시작', '처음에') and n != nums_in(t)[0]:      # '처음 10명에서 지금 34명으로' 의 34명은 지금 값
        lab = '지금'
    lim = re.search(re.escape(n[0]) + r'\s*' + re.escape(n[1]) + r'\s*(이내|이하|이상|미만|초과)[\s.)]*$', t)      # '3일 이내' 의 '이내' 는 이름이 아니라 값에 붙는 말
    if lim and unit:
        lab = re.sub(r'\s*' + lim.group(1) + '$', '', lab)
        n, more = (n[0], f'{n[1]} {lim.group(1)}'), None if more and more.startswith(lab) and more.rstrip(' .').endswith(lim.group(1)) else more
    it = {'value': n[0], 'unit': n[1] if unit else None, 'label': lab, 'desc': more}
    return {k: v for k, v in it.items() if v}


MARK = re.compile(r'^[○●◯◎■□▣▦▶►→━─═√✓✔★☆vVoO\s-]*$')
TIMECOL = re.compile(r"^\D{0,3}\d{1,2}\s*(?:월|분기|주차?|일차|차)$|^[상하]반기$|^\d{1,2}$")
SPAN = re.compile(r'(\d{1,2})\s*(월|분기|주차)?\s*[~∼–-]\s*(\d{1,2})\s*(월|분기|주차)|(\d{1,2})\s*(월|분기|주차)')


def mark_runs(cells):
    """표시가 있는 칸이 이어진 구간들 [[1, 3], [5, 5]]"""
    out = []
    for j, c in enumerate(cells, 1):
        if c.strip(' -'):
            if out and out[-1][1] == j - 1:
                out[-1][1] = j
            else:
                out.append([j, j])
    return out


def gantt_items(texts):
    """기간이 붙은 항목들 → (칸, 줄). 기간이 서로 겹칠 때만(겹치지 않으면 차례대로 가는 단계라 steps 가 낫다)."""
    rows, units = [], set()
    for t in texts:
        when, rest = when_of(t)
        m = SPAN.search(when or '')
        if not m or not rest or re.search(r'\d{1,2}\s*일|(?:19|20)\d{2}', when):
            return None
        a, b, w = (int(m.group(1)), int(m.group(3)), m.group(4)) if m.group(1) else (int(m.group(5)), int(m.group(5)), m.group(6))
        if not 1 <= a <= b <= 12:
            return None
        units.add(w)
        h, tail = _split_head(rest, 14) if len(rest) > 14 else (rest, '')
        rows.append((a, b, h, tail))
    if len(units) != 1 or sum(1 for a, b, *_ in rows if b > a) < 2:
        return None
    if not any(x[0] <= y[1] and y[0] <= x[1] for i, x in enumerate(rows) for y in rows[i + 1:] if x[1] > x[0] and y[1] > y[0]):
        return None
    lo, hi, w = min(x[0] for x in rows), max(x[1] for x in rows), units.pop()
    if hi - lo < 2:
        return None
    return [f'{k}{w}' for k in range(lo, hi + 1)], [dict({'name': short(h, 16)}, **({'at': a - lo + 1} if a == b else {'from': a - lo + 1, 'to': b - lo + 1}), **({'text': clip(tail, 18)} if tail else {})) for a, b, h, tail in rows]


def team_of(items):
    """추진 체계·조직 목록 → {top, aside, groups}. 총괄이 하나 있고 그 아래 갈래가 둘 이상일 때만."""
    top, aside, groups = [], None, []
    for i in items:
        m = re.match(r'^(.{1,16}?)\s*[:：]\s*(.+)$', i['text']) or re.match(r'^(.{1,16}?)\s*[(（](.+)[)）]$', i['text'])
        name, desc = (m.group(1), m.group(2)) if m else (i['text'], '')
        if len(name) > 16:
            return None
        node = dict({'title': name}, **({'text': clip(desc, 22)} if desc else {}))
        if re.search(r'총괄|위원장|단장|본부장|주관|책임자|대표|센터장|원장', name) and not groups and len(top) < 2 and not i['sub']:
            top.append(node)
        elif re.search(r'자문|외부 전문가|감리', name) and not aside and not i['sub']:
            aside = node
        else:
            its = [clip(x, 26) for x in i['sub'][:5]]
            if not its and re.search(r'[,·、]', desc):
                its, node = [x.strip() for x in re.split(r'\s*[,、]\s*', desc)][:5], {'title': name}
            groups.append(dict(node, **({'items': its} if its else {})))
    if not top or not 2 <= len(groups) <= 5:
        return None
    return dict({'top': top, 'groups': groups}, **({'aside': aside} if aside else {}))


NTIMES = re.compile(r'^(\d{1,2}\s*(?:회|차|번째)(?:\s*(?:이상|위반|적발))?)\s*(?:[:：]\s*|\s)(?=\S)(\D?.*\S)$')


DATED = re.compile(r'^(\d{1,2}\s*월\s*\d{1,2}\s*일(?:\s*[(（][월화수목금토일][)）])?(?:\s*[~∼–-]\s*(?:\d{1,2}\s*월\s*)?\d{1,2}\s*일(?:\s*[(（][월화수목금토일][)）])?)?)(?:\s*[:：]\s*|\s+)(?=[^\s~∼–-])')
BAND = re.compile(r'^(\d[\d,.]*\s*(?:[~∼–-]\s*\d[\d,.]*\s*)?(?:시간|분|세|살|대|명|인|개월|년|회|일|km|kg|평|만\s?원|천만\s?원|억\s?원|등급|학년|호봉)(?:\s*(?:미만|이하|이상|초과))?)\s*[:：]?\s+(\d[\d,]*(?:\.\d+)?)\s*' + UNIT + r'$')
CAREER = re.compile(r'^([가-힣A-Za-z][가-힣A-Za-z ]{1,14}?)\s*[(（]\s*([^()（）\d,]{1,14}),\s*((?:경력\s*)?\d{1,2}\s*(?:년(?:\s*차)?|years?|yrs?))\s*[)）]$')
STEP_HEAD = re.compile(r'^(?:제?\s*(\d{1,2}\s*단계)|(?:단계|[Ss]tep|STEP)\s*(\d{1,2}))\s*[:：.)\-–—]?\s+(\S.*)$')


def banded(texts):
    """'5시간 미만 61.2점' '5~6시간 66.8점' … 처럼 구간마다 값이 있으면 (구간들, 값들, 단위)."""
    ms = [BAND.match(t.strip(' .')) for t in texts]
    if 3 <= len(ms) <= 12 and all(ms) and len({m.group(3) for m in ms}) == 1 and any(re.search(r'[~∼–-]|미만|이하|이상|초과', m.group(1)) for m in ms):
        return [re.sub(r'\s+', ' ', m.group(1)) for m in ms], [number(m.group(2)) for m in ms], re.sub(r'\s', '', ms[0].group(3))
    return None


NOWISH = re.compile(r'^(?:지금(?:은|까지는?)?|현재(?:는)?|기존(?:에는)?|이전(?:에는)?|예전(?:에는)?|도입\s*전|바꾸기\s*전|개선\s*전|before|today)$', re.I)
LATERISH = re.compile(r'^(?:바꾸면|바뀌면|앞으로(?:는)?|이제(?:는)?|개선\s*(?:후|하면)|도입\s*(?:후|하면)|바꾼\s*(?:뒤|후)|이후(?:에는)?|after|tomorrow)$', re.I)


def then_now(parts):
    """'## 지금은' 의 목록 바로 뒤에 '## 바꾸면' 의 목록이 오면 두 장이 아니라 맞대는 한 장."""
    listy = lambda p: len(p['units']) == 1 and 2 <= len(p['units'][0]['items']) <= 5 and not p['units'][0]['head'] and not any(p['units'][0][k] for k in ('tables', 'imgs', 'quotes', 'paras')) and all(not i['sub'] and len(i['text']) <= 32 for i in p['units'][0]['items'])   # noqa: E731
    out = []
    for p in parts:
        b = out[-1] if out else None
        if b and NOWISH.match(b['name'] or '') and LATERISH.match(p['name'] or '') and listy(b) and listy(p):
            rows = [[i['text'] for i in x['units'][0]['items']] for x in (b, p)]
            n = max(map(len, rows))
            out[-1] = {'name': f"{b['name']} / {p['name']}", 'units': [dict(new_unit(), tables=[[[b['name'], p['name']]] + [[r[k] if k < len(r) else '' for r in rows] for k in range(n)]], versus=True)]}
        else:
            out.append(p)
    return out


def step_heads(units):
    """'### 1단계 앱 깔기' + 한 문장이 줄줄이 이어지면 한 장의 단계로 모은다."""
    out, k = [], 0
    while k < len(units):
        run = []
        while k + len(run) < len(units):
            u = units[k + len(run)]
            m = STEP_HEAD.match(u['head']) if u.get('mark') == 'h' else None
            if not m or any(u[x] for x in ('items', 'tables', 'imgs', 'quotes')) or len(u['paras']) > 1 or len(' '.join(u['paras'])) > 50:
                break
            run.append((m, u))
        if 3 <= len(run) <= 6:
            out.append(dict(new_unit(), mark='', flow=True, items=[{'text': m.group(3), 'sub': u['paras'], 'when': m.group(1) or m.group(2) + '단계'} for m, u in run]))
            k += len(run)
        else:
            out.append(units[k])
            k += 1
    # 소제목마다 짧은 한 줄뿐이면 한 장의 카드로
    if len(out) == len(units) and 3 <= len(out) <= 6 and all(u.get('mark') == 'h' and 2 <= len(u['head']) <= 16 and not re.search(r'\d[\d,.]*\s*(?:%|원|명)', u['head']) and len(u['paras']) == 1 and len(u['paras'][0]) <= 32
                                                               and not any(u[x] for x in ('items', 'tables', 'imgs', 'quotes')) and not re.search(r'→|->', u['paras'][0]) for u in out):
        return [dict(new_unit(), mark='', items=[{'text': u['head'], 'sub': u['paras']} for u in out])]
    return out


def unroll(u):
    """한 줄에 늘어놓은 것을 항목으로: '전체 4조원 / 우리 몫 6,000억원 / …' · '1회 주의, 2회 정지, 3회 취소' · '조사 기간 3.2.~3.15., 응답자 1,204명, …'"""
    if len(u['items']) >= 3 and not any(i['sub'] for i in u['items']):
        nth = [NTIMES.match(i['text']) for i in u['items']]
        return dict(u, items=[{'text': m.group(2), 'sub': [], 'when': m.group(1)} for m in nth]) if all(nth) else u
    if u['items'] or u['tables'] or u['imgs'] or u['quotes'] or len(u['paras']) != 1:
        return u
    one = u['paras'][0].strip()
    bits = [x.strip() for x in re.split(r'\s+[/|]\s+', one)]
    if 3 <= len(bits) <= 8 and all(2 <= len(x) <= 32 and (len(x) <= 22 or not SENT.search(x)) for x in bits):
        return dict(u, paras=[], items=[{'text': x, 'sub': []} for x in bits])
    bits = [x.strip(' .') if not re.search(r'\d\.$', x.strip()) else x.strip() for x in re.split(r',\s+', one)]
    if 3 <= len(bits) <= 6:
        nth = [NTIMES.match(x) for x in bits]
        if all(nth):
            return dict(u, paras=[], items=[{'text': m.group(2), 'sub': [], 'when': m.group(1)} for m in nth])
        kv = [re.match(r'^((?:[가-힣]{2,8}\s)?[가-힣]{2,8})\s+([±약총\s]*\d[\d\s.,~∼%가-힣p()]*)$', x) for x in bits]
        if all(kv) and any(re.search(r'기간|일시|일자|응답자|표본|대상|날짜', m.group(1)) for m in kv):
            return dict(u, paras=[], tables=[[['구분', '내용']] + [[m.group(1), m.group(2).strip()] for m in kv]])
    return u


# ---- 실적 목록(works) · 작업 한 건(case) · 한눈에 보기(bento): 원문에 뚜렷한 신호가 있을 때만 고른다
WORKS = re.compile(r'(?:수행|사업|참여|유사|용역|시공|납품|공연|전시|연구|제작|설계|컨설팅|작업|과제)\s*실적|수행\s*(?:이력|경험|사례)|(?:주요|대표|지난|최근|그동안(?:의|\s*한)?)\s*(?:작업|작품|프로젝트|수행\s*과제|구축\s*사례)|포트폴리오|프로젝트\s*(?:목록|이력|경험)|작품\s*(?:목록|소개)|해\s?온\s*일|portfolio|selected\s+works?|past\s+projects', re.I)
SUMMARY = re.compile(r'한눈에|하이라이트|요약|(?:핵심|주요|대표|올해|지난해|올\s?한\s?해|\d{4}년?)(?:의)?\s*(?:사업\s*)?(?:성과|기록)|highlights?|at a glance', re.I)
STORY = re.compile(r'(?P<why>문제|배경|상황|어려움|애로\s?사항|필요성?|과제|problem|challenge)|(?P<did>한\s?일|해결|접근|방법|추진|개선|실행|진행|solution|approach|process)|(?P<got>결과|성과|효과|변화|results?|outcomes?|impact)|(?P<learn>배운\s?점|교훈|시사점|느낀\s?점|lessons?)', re.I)
FACT = re.compile(r'(?:사업|수행|작업|제작|설치|주요|참여)?\s*(?:기간|시기|일시|역할|맡은\s?일|발주처?|발주\s?기관|의뢰(?:인|처)?|고객사?|클라이언트|맡긴\s?곳|대상|장소|위치|분야|규모|예산|사업비|인원|도구|팀|담당|client|role|year|period|team|budget)', re.I)
BEFORE = re.compile(r'^(?:전|이전|기존|before)$|(?:^|\s)(?:개편|개선|도입|설치|공사|정비|변경|시공|리모델링|사업)?\s?전(?:\s*(?:사진|모습|화면))?$|\bbefore\b', re.I)
AFTER = re.compile(r'^(?:후|이후|개선|after)$|(?:^|\s)(?:개편|개선|도입|설치|공사|정비|변경|시공|리모델링|사업)?\s?후(?:\s*(?:사진|모습|화면))?$|\bafter\b', re.I)
SPLIT = re.compile(r'\s+[—–|/-]\s+|\s*[:：]\s+')


def work_row(when, title, bits):
    """실적 한 줄. 돈은 오른쪽 꼬리표로, 나머지는 이름 아래 한 줄로. 다 담을 수 없으면 None."""
    bits = [b.strip(' .') for b in bits if b and b.strip(' .-')]
    tag = next((b for b in bits if len(b) <= 14 and re.fullmatch(r'(?:약|총)?\s*[\d,.억조천백만\s]+(?:원|달러|유로)', b)), '')
    text = ' · '.join(b for b in bits if b != tag)
    if not (2 <= len(title) <= roomy(title, 26)) or len(text) > roomy(text, 48) or len(when) > 15:
        return None
    return {k: v for k, v in {'when': when, 'title': title, 'text': text, 'tag': tag}.items() if v}


def works_of(u):
    """'2025 도서관 예약 화면 — 시립 도서관, 3억원' 줄들이나 '연도 · 사업명 · 발주처 · 금액' 표 → works 줄. 하나라도 어긋나면 None."""
    rows = []
    if u['tables']:
        t = [r for r in u['tables'][0] if any(c.strip() for c in r)]
        if len(t) > 2 and re.fullmatch(r'번호|순번|연번|순|no\.?|#', t[0][0].strip(), re.I) and all(r and re.fullmatch(r'\d{1,3}\.?', r[0].strip()) for r in t[1:]):      # 차례만 적은 칸은 옮기지 않는다
            t = [r[1:] for r in t]
        if len(u['tables']) > 1 or u['items'] or len(t) < 3 or not 3 <= len(t[0]) <= 5 or any(len(r) != len(t[0]) for r in t):
            return None
        hdr = [h.strip() for h in t[0]]
        at = next((j for j, h in enumerate(hdr) if re.search(r'연도|년도|기간|시기|일자|^때$|year|date|period', h, re.I)), None)
        nm = next((j for j, h in enumerate(hdr) if j != at and re.search(r'(?:사업|과제|용역|작업|작품|행사|공사|제품|프로젝트|건)\s*명|^(?:사업|과제|용역|작업|작품|프로젝트|이름|제목|project|title)$', h, re.I)), None)
        if at is None or nm is None:
            return None
        cash = {j: column_unit(h, [r[j] for r in t[1:]]) for j, h in enumerate(hdr) if re.search(r'금액|예산|사업비|계약액|규모', h)}
        for r in t[1:]:
            when = re.sub(r'\s*([~∼–-])\s*', r'\1', re.sub(r'\s*년$', '', r[at].strip()))
            bits = [r[j].strip() + (cash[j] if cash.get(j) and re.fullmatch(r'[\d,.]+', r[j].strip()) else '') for j in range(len(hdr)) if j not in (at, nm)]
            rows.append((when, r[nm].strip(), bits))
    else:
        for i in u['items']:
            m = re.match(r'^(.{2,}?)\s*[(（]\s*[\'’]?((?:19|20)\d{2}[^,()（）]{0,9}?)\s*년?\s*,\s*([^()（）]+)[)）]\.?$', i['text'])      # '예약 화면 (2025, 시립 도서관)'
            y = re.match(r'^([\'’‘]\d{2})(?:\s*년|\.(?=\D))?\s*[:：.)-]?\s+(?=\D)(\S.*)$', i['text'])      # \'23년 …
            when, rest = (m.group(2), m.group(1) + ' — ' + m.group(3)) if m else y.groups() if y else (i['when'], i['text']) if i.get('when') else when_of(i['text'])
            rest += ')' if rest.count('(') > rest.count(')') else ''      # when_of 가 끝 괄호를 떼어 낸 줄
            title, *more = SPLIT.split(rest, maxsplit=1)
            p = re.match(r'^(.{2,}?)\s*[(（]([^()（）]{2,})[)）]$', title) if not more else None
            title, more = (p.group(1), [p.group(2)]) if p else (title, more)
            rows.append((re.sub(r'\s*년$', '', when), title.strip(' .'), [b for x in more for b in re.split(r',\s+|\s+[·/|]\s+', x)] + [re.sub(r'^\S{2,5}\s*[:：]\s*', '', x) for x in i['sub']]))
    got = [work_row(*r) for r in rows if re.match(r'(?:(?:19|20)\d{2}|[\'’‘]\d{2})(?!\d)', r[0])]
    return got if len(got) == len(rows) >= 2 and all(got) else None


def works_kits(u):
    """실적 목록을 6줄까지씩 나눈 장들. 그림은 설명에 작업 이름이 있거나 수가 꼭 맞을 때만 줄에 붙인다."""
    rows = works_of(u)
    if not rows or len(' '.join(u['paras'])) > 90 or u['quotes']:
        return None
    bare = lambda t: re.sub(r'\s', '', t)   # noqa: E731
    left = []
    for k, (alt, src) in enumerate(u['imgs']):
        hit = next((w for w in rows if 'src' not in w and len(bare(alt)) > 1 and (bare(w['title']) in bare(alt) or bare(alt) in bare(w['title']))), None)
        if not hit and len(u['imgs']) == len(rows) and 'src' not in rows[k]:
            hit = rows[k]
        if hit:
            hit['src'] = src
        else:
            left.append((alt, src))
    wall = len(rows) >= 3 and all('src' in w for w in rows)      # 모든 줄에 사진이 있으면 사진 벽
    n = -(-len(rows) // (8 if wall else 6))
    step = -(-len(rows) // n)
    wall = wall and len(rows) - step * (n - 1) >= 3
    if not wall and step > 6:
        n = -(-len(rows) // 6)
        step = -(-len(rows) // n)
    note = {'note': ' '.join(u['paras'])} if u['paras'] else {}
    return [('works', dict({'wall': True} if wall else {}, items=rows[k * step:(k + 1) * step], **(note if k == n - 1 else {})), f'연도가 붙은 실적 {len(rows)}건 → works' + (' wall(사진 벽)' if wall else ''), f'{k + 1}/{n}' if n > 1 else '') for k in range(n)], left


def case_kits(u):
    """문제 · 한 일 · 결과가 이름표로 나뉘고 사진이 있으면 작업 한 건."""
    if not u['imgs'] or u['tables'] or u['quotes']:
        return None
    facts, story, stats, note = [], [], [], []
    for i in u['items'] + [{'text': t, 'sub': []} for t in u['paras']]:
        m = LABELED.match(i['text'])
        k, v = (m.group(1).strip(), m.group(2)) if m else (i['text'].strip(' :：'), '')
        role = STORY.match(k)
        if role and len(k) <= 9 and (v or i['sub']):
            if any(role.lastgroup == g for g, _, _ in story):
                return None
            story.append((role.lastgroup, k, [x for x in [v] + i['sub'] if x]))
        elif m and FACT.fullmatch(k) and not i['sub'] and len(v) <= roomy(v, 20):
            facts.append({'label': k, 'text': v})
        elif i['text'] in u['paras'] and not note and len(i['text']) <= 90:
            note.append(i['text'])
        else:
            return None
    kinds = {g for g, _, _ in story}
    if not kinds & {'why', 'did'} or len(kinds) < 2 or len(facts) > 4:
        return None
    for one in story:
        bits = [b.strip(' .') for x in one[2] for b in re.split(r',\s+', x)]
        if one[0] == 'got' and len(bits) <= 2 and all(nums_in(b) and len(b) <= 36 for b in bits):      # 결과가 수로만 적혔으면 크게
            for b in bits:
                it = number_item(b, best_num(nums_in(b), b))
                stats.append({k: v for k, v in {'value': it['value'], 'unit': it.get('unit'), 'label': it['label'] if not it.get('desc') else it['desc'] if it['label'].split()[0] in it['desc'] else f"{it['label']} {it['desc']}"}.items() if v})
            story.remove(one)
            break
    if len(story) > 3 or not story:
        return None
    pics = list(u['imgs'])
    a, b = next((x for x in pics if BEFORE.search(x[0].strip())), None), next((x for x in pics if AFTER.search(x[0].strip()) and not BEFORE.search(x[0].strip())), None)
    shot = {'before': a[1], 'after': b[1]} if a and b else {'src': pics[0][1]}
    left = [x for x in pics if x not in ((a, b) if a and b else pics[:1])]
    return [('case', {k: v for k, v in dict(shot, facts=facts, stats=stats, items=[{'title': k, 'text': clip(' '.join(x), 80)} for _, k, x in story], note=' '.join(note)).items() if v},
             '문제·한 일·결과와 사진 → case' + ('(전·후 비교)' if a and b else ''), '')], left


def bento_kits(u):
    """'한눈에 보는 성과' 아래에 숫자와 글(또는 사진·한마디)이 섞여 있으면 크기가 다른 칸으로."""
    if u['tables'] or not u['items'] or len(u['imgs']) > 1 or len(u['quotes']) > 1 or len(' '.join(u['paras'])) > 64:
        return None
    tiles, kinds = [], []
    for i in u['items']:
        t, ns = i['text'].strip(), nums_in(i['text'])
        if ns and len(t) <= roomy(t, 40) and len(i['sub']) <= 1 and not when_of(t)[0]:
            it = number_item(t, best_num(ns, t))
            tiles.append({k: v for k, v in {'value': it['value'], 'unit': it.get('unit'), 'title': it['label'], 'text': it.get('desc') or (i['sub'] or [''])[0]}.items() if v})
            kinds.append('num')
        elif 2 <= len(i['sub']) <= 3 and len(t) <= roomy(t, 20) and all(len(x) <= roomy(x, 24) for x in i['sub']):
            tiles.append({'title': t, 'points': i['sub']})
            kinds.append('list')
        elif not ns and len(i['sub']) <= 1 and len(t) <= roomy(t, 44):
            m = LABELED.match(t)
            h, more = (m.group(1), m.group(2)) if m else (t.rstrip('.'), (i['sub'] or [''])[0])
            if m and i['sub'] or len(h) > roomy(h, 30):
                return None
            icon = guess_icon(t)
            tiles.append({k: v for k, v in {'title': h, 'text': more, 'icon': '' if icon == 'star' else icon}.items() if v})
            kinds.append('word')
        else:
            return None
    for alt, src in u['imgs']:
        tiles.append({k: v for k, v in {'src': src, 'title': clip(alt, 24)}.items() if v})
        kinds.append('pic')
    for q in u['quotes']:
        m = CITE.match(q)
        text = (m.group(1) if m else q).strip('"“”').rstrip('.')
        if len(text) > roomy(text, 36):
            return None
        tiles.append({k: v for k, v in {'quote': text, 'cite': m.group(2) if m else ''}.items() if v})
        kinds.append('say')
    nums = kinds.count('num')
    if not 3 <= len(tiles) <= 7 or not nums or len(set(kinds)) < 2 or set(kinds) == {'num', 'word'} and kinds.count('word') < 2:      # 숫자뿐이면 stats 가 낫다
        return None
    k = kinds.index('num')
    tiles[k] = dict(tiles[k], hot=True, **({'size': 'big'} if k else {}))
    return [('bento', dict({'items': tiles}, **({'note': ' '.join(u['paras'])} if u['paras'] else {})), f'숫자와 글이 섞인 한눈에 보기 {len(tiles)}칸 → bento', '')], []


ROSTER = re.compile(r'(?:협력|참여|협업|후원|회원|제휴|거래|공동|주요\s*고객|함께\s*(?:한|하는))\s*(?:연구\s*)?(?:기관|기업|단체|업체|학교|대학|사|곳|분들?|사람들?|팀)(?:\s*(?:목록|현황|명단))?$|고객사(?:\s*(?:목록|현황))?$|파트너(?:사)?$|(?:수상|참가|참여)자\s*명단$|명단$|clients?$|partners?$', re.I)
CREED = re.compile(r'^(?:우리(?:는|가\s*하는\s*일|의\s*\S{1,4})?|(?:회사|기관|단체|팀|가게|사업|작품|작가)\s*소개|소개|비전|미션|철학|취지|목적|(?:설립|사업|제작|기획)\s*(?:목적|취지|의도)|about(?:\s+us)?|mission|vision)$', re.I)


def roster_kits(u):
    """'공공: 도서관, 교육청, …' 처럼 갈래마다 이름만 늘어선 목록(또는 갈래 아래 이름들) → 이름 색인."""
    if u['tables'] or u['imgs'] or u['quotes'] or not u['items'] or len(' '.join(u['paras'])) > 90:
        return None
    gs, loose = [], []
    for i in u['items']:
        m = LABELED.match(i['text'])
        names = [x for t in ([m.group(2)] if m else []) + i['sub'] for x in re.split(r'\s*[,、·]\s+|\s*,\s*', t)]
        if names and len(names) > 1:
            gs.append({'name': m.group(1) if m else i['text'].strip(' :：'), 'items': names})
        elif not m and not i['sub']:
            loose += [x for x in re.split(r'\s*[,、]\s*', i['text'])]
        else:
            return None
    names = [x.strip(' .') for g in gs for x in g['items']] + loose
    if gs and loose or not 6 <= len(names) <= 48 or len(gs) == 1 or len(gs) > 5 or any(not 1 < len(x) <= roomy(x, 14) or nums_in(x) or re.search(r'(?:다|요|음|함|기)$', x) and ' ' in x for x in names) or any(len(g['name']) > roomy(g['name'], 9) for g in gs):
        return None
    if loose:
        gs = [{'name': '모두', 'items': loose}]
    return [('roster', dict({'groups': [dict(g, items=[x.strip(' .') for x in g['items']]) for g in gs]}, **({'note': ' '.join(u['paras'])} if u['paras'] else {})), f'이름 {len(names)}개' + (f'가 {len(gs)}갈래' if len(gs) > 1 else '') + ' → roster(이름 색인)', '')], []


def showcase(u, name):
    """(장들, 남은 그림) 또는 None. tidy_units 가 표·그림을 떼어 놓기 전에 물어본다."""
    head = u['head'] or name or ''
    return WORKS.search(head) and works_kits(u) or case_kits(u) or SUMMARY.search(head) and bento_kits(u) or ROSTER.search(head.strip()) and roster_kits(u) or None


def one_case(name, units):
    """'### 문제' '### 한 일' '### 결과' 로 나눠 쓴 사례(사진 있음)는 세 장으로 흩지 않고 한 장으로."""
    heads = [u for u in units if u['head']]
    if not name or not 2 <= len(heads) <= 4 or not any(u['imgs'] for u in units) or not all(len(u['head']) <= 9 and STORY.match(u['head']) for u in heads) or any(u['tables'] or u['quotes'] for u in units):
        return units
    lines = [[i['text'] for i in u['items']] + u['paras'] for u in heads]
    if any(not x or len(' '.join(x)) > 90 or any(i['sub'] for i in u['items']) for x, u in zip(lines, heads)):
        return units
    whole = dict(new_unit(name), items=[i for u in units if not u['head'] for i in u['items']] + [{'text': u['head'], 'sub': x} for u, x in zip(heads, lines)],
                 paras=[t for u in units if not u['head'] for t in u['paras']], imgs=[x for u in units for x in u['imgs']], memo='\n\n'.join(filter(None, (u['memo'] for u in units))))
    return [whole] if case_kits(whole) else units


def plan_unit(u, part):
    """단위 하나 → (layout, 장 dict, 이유)."""
    u = unroll(u)
    head_ = u['head'] or (part if u['items'] or u['tables'] else '')
    items = u['items']
    part = u.get('group') or part
    texts = [i['text'] for i in items]
    alltext = ' '.join([head_] + texts + u['paras'] + sum([i['sub'] for i in items], []))
    notes = '\n'.join(filter(None, [head_] + [('· ' + (i['when'] + ' ' if i.get('when') else '') + i['text'] + ''.join('\n  - ' + x for x in i['sub'])) for i in items] + u['paras'] + u['quotes'] + [a for a, _ in u['imgs'] if a] + [' | '.join(r) for t in u['tables'] for r in t if any(c.strip() for c in r)]))
    if u.get('memo'):                       # 발표자 노트가 따로 있던 자료(pptx)는 그 노트를 앞에
        notes = u['memo'] + '\n\n' + notes
    base = {'kicker': short(part, 26)} if part and part != head_ else {}
    title = headline(head_ or (texts[0] if texts else (u['paras'][0] if u['paras'] else '')))
    if len(texts) == 1 and head_ == part and not u['tables']:      # 부 아래 항목 하나뿐이면 그 항목이 제목
        title, base = headline(texts[0]), {'kicker': short(part, 26)} if part else {}

    if not head_ and u['tables'] and u['paras'] and re.match(r'^[가-힣 ]{2,8}\s*[:：]\s*\S', u['paras'][0]):      # '참석: 기획팀, …' 은 표의 제목이 아니다
        names = [r[0].strip() for r in u['tables'][0][1:]]
        title = '부서별 내용' if names and all(re.search(r'(?:팀|부|과|실|센터)$', n) for n in names) else '주요 내용'
    if not head_ and len(texts) > 1 and title == headline(texts[0]):      # 제목 없는 목록: 첫 항목을 제목으로 되풀이하지 않는다
        title = '주요 내용'
    if u.get('page'):
        title = f'{title} ({u["page"]})'
    if u.get('kit'):
        lay, fields, reason, _ = u['kit']
        return lay, dict(base, layout=lay, title=title, **fields, notes=notes), reason
    if re.fullmatch(r'목\s*차|차\s*례|순\s*서|contents|agenda|index', head_.strip(), re.I) and 2 <= len(texts or u['paras']) <= 8:
        return 'agenda', dict(layout='agenda', title=title, items=[short(bare_head(t), 24) for t in texts or u['paras']], notes=notes), '목차 → agenda'
    star = re.search(r'(\d(?:\.\d+)?)\s*(?:점)?\s*/\s*(5|10|100)(?:\.0)?\s*(?:점)?', alltext) if len(items) + len(u['paras']) == 1 and not (u['tables'] or u['imgs'] or u['quotes']) and re.search(r'★|별점|평점|만족도', alltext) else None
    if star and len(alltext) <= 80:      # '★★★★☆ 4.6 / 5.0 (후기 312개)'
        rest = re.sub(r'[★☆⭐]+', '', (texts + u['paras'])[0]).replace(star.group(0), '').strip(' ()（）,·-')
        return 'big', dict(layout='big', title=headline(head_ or part or title), value=star.group(1), unit='/ ' + star.group(2), **({'lead': rest} if rest else {}), notes=notes), '별점 → big'
    # 표 → 숫자 표면 차트, 아니면 표
    below = clip(u['paras'][0], 90) if u['tables'] and u['paras'] else ''
    if below and len(below) <= 14 and not re.search(r'(?:[.!?…:,다]|[세에해어아]요)$', below) and not re.search(r'\d', below):      # '조사 개요' 는 표 아래 글이 아니라 표의 이름
        title, below = title or below, ''
    if u['tables'] and not title:
        title = '개요' if u['tables'][0][0] == ['구분', '내용'] else '표'
    if u['tables']:
        rows = [r for r in u['tables'][0] if any(c.strip() for c in r)]
        if len(rows) >= 2 and len(rows[0]) >= 2:
            hdr, body = list(rows[0]), rows[1:]
            ncol = len(hdr)
            body = [r + [''] * (ncol - len(r)) if len(r) < ncol else r[:ncol] for r in body]
            numeric = [j for j in range(1, ncol) if body and all(re.fullmatch(r'[\d,]+(\.\d+)?', (r[j] or '').replace('%', '').strip()) for r in body)]
            row_units = [(re.search(r'[(（]\s*' + UNIT + r'\s*[)）]\s*$', r[0]) or [None, ''])[1] for r in body] if body else []
            if ncol == 3 and numeric == [1, 2] and len(body) <= 6 and len(set(row_units)) > 1:
                # 줄마다 단위가 다른 전·후 표는 한 축에 그리면 크기가 거짓말을 하므로 줄마다 따로 견준다
                return 'infographic', dict(base, layout='infographic', type='versus', title=title, left={'name': hdr[1]}, right={'name': hdr[2]},
                                           rows=[{'label': re.sub(r'\s*[(（][^()（）]*[)）]\s*$', '', r[0]) if w else r[0], 'left': number(r[1]), 'right': number(r[2]), **({'unit': w} if w else {})}
                                                 for r, w in zip(body, row_units)], notes=notes), '단위가 다른 전·후 표 → 인포그래픽 versus'
            cells = [c.strip() for r in body for c in r[1:]]
            if re.search(r'역할|담당|주체|누가|수행', hdr[0]) and 3 <= ncol <= 8 and 2 <= len(body) <= 5 and sum(1 for c in cells if c in ('', '-', '—')) >= len(cells) * .25 and max(map(len, cells)) <= 18:
                return 'infographic', dict(base, layout='infographic', type='lanes', title=title, cols=hdr[1:],
                                           rows=[{'name': short(r[0], 10), 'cells': {j: c.strip() for j, c in enumerate(r[1:], 1) if c.strip() not in ('', '-', '—')}} for r in body], notes=notes), '역할 × 단계 표 → 인포그래픽 lanes'
            board = year_board(hdr, body, invalid=False)
            if board is False:                       # 연도·단위·숫자에 문제가 있으면 차트로 다시 해석하지 않는다
                numeric = []
            if board:
                return 'stats', dict(base, layout='stats', title=title, **board, **({'note': below} if below else {}), notes=notes), '지표별 여러 해 실적 표 → 연도별 실적판(stats years)'
            tail_ = 1 if ncol > 3 and re.search(r'비고|담당|내용|부서', hdr[-1]) else 0
            tcols, marks = hdr[1:ncol - tail_], [r[1:ncol - tail_] for r in body]
            if 3 <= len(tcols) <= 12 and len(body) <= 8 and all(TIMECOL.match(h.strip()) for h in tcols) and all(MARK.match(c) for r in marks for c in r) and all(mark_runs(r) for r in marks):
                unit_ = '월' if all(h.strip().isdigit() for h in tcols) and len(tcols) in (6, 12) else ''
                rows_ = []
                for r_, m_ in zip(body, marks):
                    ru = mark_runs(m_)
                    rows_.append(dict({'name': clip(r_[0], 16)}, **({'from': ru[0][0], 'to': ru[0][1]} if len(ru) == 1 else {'bars': ru}), **({'text': clip(r_[-1], 18)} if tail_ and r_[-1].strip(' -') else {})))
                return 'infographic', dict(base, layout='infographic', type='gantt', title=title, cols=[h.strip() + unit_ for h in tcols], rows=rows_, notes=notes), '기간에 표시한 일정표 → 인포그래픽 gantt'
            sums = None
            if body and numeric and len(numeric) == ncol - 1:
                hdr, body, sums = drop_totals(hdr, body)
                hdr, body = turn_time(hdr, body)
                ncol, numeric = len(hdr), list(range(1, len(hdr)))
            share = len(numeric or []) > 1 and len(numeric) == ncol - 1 and bool(body) and all(99 <= sum(number(r[j]) for j in numeric) <= 101 and all(number(r[j]) >= 0 for j in numeric) for r in body)      # 줄마다 다 더해 100
            if body and numeric and len(numeric) == ncol - 1 and 2 <= len(body) <= (12 if all(TIMED.match(r[0].strip()) for r in body) else 10) and len(numeric) <= (5 if share else 3):
                yearish = all(re.fullmatch(r"(19|20)\d{2}.*|'\d{2}.*", r[0].strip()) for r in body)
                timed = yearish or all(TIMED.match(r[0].strip()) for r in body)
                ch = {'type': 'line' if yearish and len(body) >= 5 or timed and len(body) >= 7 else 'bar', 'labels': [r[0] for r in body],
                      'series': [{'name': hdr[j], 'data': [number(r[j]) for r in body]} for j in numeric]}
                units = {column_unit(hdr[j], [r[j] for r in body]) for j in numeric}
                if units == {''} and u.get('unit') and len(re.split(r'[,·/]', u['unit'])) == 1:
                    units = {u['unit']}
                own_u = [(re.search(r'[(（]\s*([^()（）\d][^()（）]{0,9})\s*[)）]\s*$', hdr[j]) or [None, ''])[1] for j in numeric]      # '관수량(톤/10a)'
                cu = [column_unit(hdr[j], [r[j] for r in body]) or w for j, w in zip(numeric, own_u)]
                if len(set(cu)) > 1 and '' not in cu:      # 톤·kg·% 를 한 축에 그리면 막대 길이가 거짓말을 한다
                    if len(body) == 2:
                        return 'infographic', dict(base, layout='infographic', type='versus', title=title, left={'name': clip(body[0][0], 14)}, right={'name': clip(body[1][0], 14)},
                                                   rows=[{'label': re.sub(r'\s*[(（][^()（）]*[)）]\s*$', '', hdr[j]) or hdr[j], 'left': number(body[0][j]), 'right': number(body[1][j]), 'unit': w} for j, w in zip(numeric, cu)],
                                                   **({'note': below} if below else {}), notes=notes), '단위가 다른 두 줄 표 → 인포그래픽 versus'
                    return 'table', dict(base, layout='table', title=title, columns=hdr, rows=[[clip(c, 26) for c in r] for r in body[:8]], **({'note': below} if below else {}), notes=notes), '열마다 단위가 다른 표 → 표(table)'
                if len(units) == 1 and units != {''}:      # 열마다 단위가 다르면 붙이지 않고 열 이름에 남긴다
                    ch['unit'] = units.pop()
                    for se in ch['series']:
                        se['name'] = re.sub(r'\s*[(（][^()（）]*[)）]\s*$', '', se['name']) or se['name']
                if share and ch.get('unit') == '%':
                    sums = '' if re.fullmatch(r'합계:.*', sums or '') and set(re.findall(r'\d+(?:\.\d+)?%?$', sums)) <= {'100', '100%', '100.0', '100.0%'} else sums      # '합계 100' 은 새 말이 아니다
                    ch['type'], ch['stack'] = 'bar' if timed or max(len(r[0]) for r in body) <= 6 else 'hbar', True      # 줄마다 다 더해 100% — 몫의 변화
                if len(numeric) == 1:
                    vals = [number(r[numeric[0]]) for r in body]
                    ch['highlight'] = len(body) - 1 if timed else vals.index(max(vals))      # 때의 흐름은 마지막, 항목끼리는 가장 큰 것
                    if not timed and len(body) >= 5 and max(len(r[0]) for r in body) > 6:
                        ch['type'] = 'hbar'                                                  # 긴 이름은 가로 막대라야 한 줄로 읽힌다
                    if not timed and 3 <= len(body) <= 6 and ch.get('unit') == '%' and 99 <= sum(vals) <= 101 and min(vals) > 0:
                        ch['type'] = 'donut'                                                 # 다 더해 100% 인 몫
                return 'chart', dict(base, layout='chart', title=title, chart=ch, **({'note': sums or below} if sums or below else {}), notes=notes), '숫자만 있는 표 → 차트'
            if ncol == 2 and 3 <= len(body) <= 6 and all(re.fullmatch(CLOCK, r[0].strip()) for r in body) and all(2 <= len(r[1].strip()) <= 44 for r in body):
                its = [dict(zip(('when', 'title', 'text'), (r[0].strip(), *((r[1].strip(), None) if len(r[1].strip()) <= 22 else _split_head(r[1].strip(), 18))))) for r in body]
                return 'steps', dict(base, layout='steps', title=title, items=[{k: v for k, v in x.items() if v} for x in its], notes=notes), '때와 일 두 칸 표 → steps'
            if u.get('versus') or ncol == 2 and 1 <= len(body) <= 4 and re.match(r'기존|현행|현재|이전|전$|AS-?IS|문제|도입 전|변경 전|개편 전', hdr[0].strip(), re.I) and re.match(r'개선|변경|향후|TO-?BE|해결|이후|후$|도입 후|변경 후|개편 후|바뀐|제안', hdr[1].strip(), re.I):
                side = lambda j: {'label': hdr[j].strip(), **({'title': body[0][j]} if len(body) == 1 else {'items': [r[j] for r in body if r[j].strip()]})}   # noqa: E731
                return 'compare', dict(base, layout='compare', title=title, before=side(0), after=side(1), notes=notes), '바꾸기 전·후 두 칸 표 → compare'
            hdr[0] = hdr[0].strip() or '구분'
            after = next((j for j, h in enumerate(hdr, 1) if j > 1 and re.search(r'도입 후|개선|이후|변경 후|신규|제안', h)), 0)
            if after and ncol <= 4:
                base['highlight'] = after
            room = {2: 60, 3: 40, 4: 28}.get(ncol, 20)      # 칸 하나에 담을 글자 수
            if 2 <= ncol <= 6 and 1 <= len(body) <= 8:
                return 'table', dict(base, layout='table', title=title, columns=hdr, rows=[[clip(c, room) for c in r] for r in body], note=' · '.join(filter(None, [below, u.get('unit') and f'단위: {u["unit"]}'])), notes=notes), '표 → 표(table)'
            notes += '\n(표가 커서 일부만 옮김 — 나눠 담기를 검토)'
            return 'table', dict(base, layout='table', title=title, columns=hdr[:6], rows=[[clip(c, 16) for c in r[:6]] for r in body[:8]], notes=notes), '큰 표 → 앞부분만 table'

    # 그림
    if u['imgs'] and not items:
        pics = u['imgs'][:8]
        return 'photos', dict(base, layout='photos', title=(head_ or part or clip(pics[0][0], 30) or '사진'), photos=[{k: v for k, v in {'src': f, 'caption': clip(a, 30)}.items() if v} for a, f in pics],
                              film=len(pics) > 4 or None, note=clip(u['paras'][0], 60) if u['paras'] else '', notes=notes), f'그림 {len(pics)}장 → photos' + (' film(흐르는 띠)' if len(pics) > 4 else '')

    # '[x] 한 일 / [ ] 남은 일' → 상태 표
    box = [re.match(r'^\[\s*([xXvV✓✔]?)\s*\]\s*(\S.*)$', t) for t in texts]
    if 2 <= len(texts) <= 8 and all(box):
        own_ = [re.match(r'^(.{2,}?)\s*(?:\s[—–-]\s|[(（:：])\s*([^,/·()（）]{2,12}?)\s*[,/·]\s*([^,()（）]*(?:월|일|주|분기|까지|말|\d)[^,()（）]*?)\s*[)）]?$', m.group(2)) for m in box]
        if all(own_) and not any(i['sub'] for i in items):      # '방문 12곳 — 영업1팀, 10월' → 담당과 기한은 따로
            return 'table', dict(base, layout='table', title=title, columns=['할 일', '담당', '기한', '상태'], rows=[[clip(o.group(1), 40), o.group(2), o.group(3), '완료' if m.group(1) else '남음'] for m, o in zip(box, own_)], notes=notes), '체크 목록 → 표(table)'
        return 'table', dict(base, layout='table', title=title, columns=['할 일', '상태'], rows=[[clip(m.group(2) + (' — ' + i['sub'][0] if i['sub'] else ''), 60), '완료' if m.group(1) else '남음'] for m, i in zip(box, items)], notes=notes), '체크 목록 → 표(table)'
    # 할 일 (담당: 누구, 언제까지) → 표
    tk = [TASK.match(t) for t in texts]
    if 2 <= len(texts) <= 8 and all(tk) and ('담당' in ' '.join(texts) or all(m.group(3) and len(m.group(2)) <= 8 and not re.search(r'\d', m.group(2)) for m in tk)):
        due = any(m.group(3) for m in tk)
        return 'table', dict(base, layout='table', title=title, columns=['할 일', '담당'] + (['기한'] if due else []),
                             rows=[[clip(m.group(1), 40), m.group(2)] + ([(m.group(3) or '-').strip()] if due else []) for m in tk], notes=notes), '할 일과 담당 → 표(table)'

    # 이름 붙은 값 셋 이상 → 가로 막대
    nv = named_values(texts[0]) if len(texts) == 1 and not items[0]['sub'] else value_rows(texts, head_ or part) if not any(i['sub'] for i in items) else None
    if not texts and len(u['paras']) == 1 and (head_ or part):      # '분야별로는 공원 81점, 교통 76점, … 순이었다'
        nv = named_values(u['paras'][0])
        if nv:
            nv = (re.sub(r'(?:로)?(?:는|은)$', '', nv[0]),) + nv[1:]
            if len(nv[0]) > 14 or len(nv[1]) < (4 if nv[0] or nv[2] == '%' else 3):
                nv = None
        if nv and nv[2] == '%' and len(nv[1]) <= 4:
            return 'infographic', dict(base, layout='infographic', type='rings', title=headline(head_ or part), items=[{'value': v, 'label': short(n, 18)} for n, v in nv[1]], notes=notes), '늘어놓은 비율 → 인포그래픽 rings'
        sh = named_values(u['paras'][0]) if not nv else None
        if sh and sh[2] == '%' and len(sh[1]) >= 4 and 99 <= sum(number(v) for _, v in sh[1]) <= 101:      # 다 더해 100% 인 몫 → 도넛
            lead_ = re.sub(r'[,\s]*(?:이\s*중|이\s*가운데|그\s*중|그\s*가운데|원인은|비율은|구성은)\s*$', '', sh[0]).strip(' ,')
            return 'chart', dict(base if head_ else {}, layout='chart', title=headline(head_ or part), chart={'type': 'donut', 'labels': [n for n, _ in sh[1]], 'unit': '%', 'highlight': max(range(len(sh[1])), key=lambda k: number(sh[1][k][1])),
                                 'series': [{'name': clip(headline(head_ or part), 14), 'data': [number(v) for _, v in sh[1]]}]}, note=clip(re.sub(r'이고$', '', lead_), 60), notes=notes), '글 속의 구성비 → 도넛'
        head_ = head_ or part if nv else head_
        if nv and nv[0]:
            head_, nv = f'{head_}: {nv[0]}', ('',) + nv[1:]
    if nv and not (nv[2] == '%' and len(nv[1]) <= 4):
        t_ = short(re.sub(r'\s*[(（]\s*' + re.escape(nv[2]) + r'\s*[)）]\s*$', '', head_ if head_ and head_ != part else nv[0] or part), 36)
        return 'chart', dict({'kicker': short(part, 26)} if part and not part.startswith(t_) else {}, layout='chart', title=t_,
                             chart={'type': 'hbar', 'labels': [n for n, _ in nv[1]], 'unit': nv[2], 'series': [{'name': clip(nv[0], 14) or t_, 'data': [number(v) for _, v in nv[1]]}],
                                    'highlight': max(range(len(nv[1])), key=lambda k: number(nv[1][k][1]))}, **({'note': f'값: {what.group(1).strip()}'} if (what := re.search(r'[(（]\s*([^\d()（）]{2,14}?)\s*\d[^()（）]*[)）]\s*$', texts[0] if texts else '')) else {}), notes=notes), '이름 붙은 값 → 차트'

    # '기존 온실 412만원, 실증 온실 301만원' → 두 막대
    if head_ and len(texts) == 1 and not items[0]['sub'] and not u['tables'] and not u['paras']:
        two = [re.fullmatch(r'(\S.{1,18}?)\s*(\d[\d,]*(?:\.\d+)?)\s*' + UNIT, b.strip(' .')) for b in re.split(r',\s+', texts[0])]
        if len(two) == 2 and all(two) and two[0].group(3) == two[1].group(3) and two[0].group(3) != '%':
            per = re.search(r'\s+(\S{1,6}당)$', two[0].group(1))
            return 'chart', dict(base, layout='chart', title=title, chart={'type': 'bar', 'labels': [re.sub(r'\s+\S{1,6}당$', '', m.group(1)) for m in two], 'unit': two[0].group(3), 'highlight': 1,
                                                                           'series': [{'name': clip(title, 14), 'data': [number(m.group(2)) for m in two]}]}, note=per.group(1) if per else '', notes=notes), '견주는 두 값 → 차트'

    # 해마다의 값을 글로 늘어놓은 것 → 차트
    ys = year_series(texts or u['paras'][:1])
    if ys:
        years, vals, w = ys
        title = short(head_ or part or title, 36)
        base = {} if title == part else base
        return 'chart', dict(base, layout='chart', title=title, chart={'type': 'line' if len(vals) >= 5 else 'bar', 'labels': years, 'unit': w, 'highlight': len(vals) - 1,
                                                                       'series': [{'name': clip(title, 14), 'data': vals}]}, notes=notes), '연도별 값 → 차트'

    # 질문과 답 → 카드
    if 1 <= len(texts) <= 6 and all(t.startswith('Q. ') and i['sub'] for t, i in zip(texts, items)):
        qs = [{'icon': 'chat', 'title': clip(t[3:], 32), 'text': clip(' '.join(i['sub']), 70)} for t, i in zip(texts, items)]
        if len(qs) == 1:
            return 'big', dict(base, layout='big', title=qs[0]['title'], lead=qs[0]['text'], notes=notes), '질문과 답 → big'
        if len(qs) >= 4 and max(len(' '.join(i['sub'])) for i in items) > 40:      # 좁은 카드 넷에 긴 답은 읽기 어렵다
            return 'table', dict(base, layout='table', title=short(head_, 36) or '자주 묻는 질문', columns=['질문', '답'], rows=[[clip(t[3:], 32), clip(' '.join(i['sub']), 90)] for t, i in zip(texts, items)], notes=notes), f'질문과 답 {len(qs)}개 → 표(table)'
        return 'cards', dict(base, layout='cards', title=short(head_, 36) or '자주 묻는 질문', cards=qs, notes=notes), f'질문과 답 {len(qs)}개 → cards'

    # 'A → B' 로 바뀐 수 → 맞대기
    chg = [c for c in map(change_of, texts or [head_]) if c]
    if chg and len(chg) == max(1, len(texts)) and len(chg) <= 6:
        return 'infographic', dict(base, layout='infographic', type='versus', title=title, left={'name': '이전'}, right={'name': '이후'},
                                   rows=[{'label': short(n, 16), 'left': a, 'right': b, 'unit': w} for n, a, b, w in chg], notes=notes), '"A → B" 로 바뀐 수 → 인포그래픽 versus'

    # 한 줄에 늘어놓은 구성비 '가 48%, 나 21%, 다 31%' → 고리(4개까지)
    for t in texts or u['paras'][:1] or [head_]:
        sh = SHARE.findall(t)
        lead_in = re.match(r'(.{2,40}?)\s*[—–:]\s*(?=\S)', t) if not texts and u['paras'] else None      # '시드 5억원 — 개발 50%, …'
        if not texts and u['paras'] and (not lead_in or not head_ and not part or abs(sum(float(v) for _, v in sh) - 100) > 1):
            continue
        if len(texts) <= 1 and 2 <= len(sh) <= 4 and all(float(v) <= 100 for _, v in sh):
            if lead_in:
                title, base = headline(head_ or part), {} if not head_ else base
            return 'infographic', dict(base, layout='infographic', type='rings', title=title,
                                       items=[{'value': v, 'label': short(re.split(r'[:—–]', n)[-1].strip(), 18)} for n, v in sh], note=lead_in.group(1) if lead_in else '', notes=notes), '구성비 → 인포그래픽 rings'

    # '1,240건 가운데 1,178건(95%)' → 비율을 크게
    m = re.search(r'\d[\d,]*\s*(?:명|건|개|곳|대|팀|가구|농가|기업)\s*(?:중|가운데)(?:에서?)?\s*\d[\d,]*\s*\S?\s*[(（]\s*(\d{1,3}(?:\.\d+)?)\s*%\s*[)）]', u['paras'][0]) if len(u['paras']) == 1 and not texts and not u['tables'] else None
    if m:
        first, *rest = re.split(r'(?<=[^\d\s][.!?])\s+', u['paras'][0], maxsplit=1)
        if m.group(0) in first and len(first) <= 60:
            return 'big', {k: v for k, v in dict(base if head_ else {'kicker': short(part, 26)} if part else {}, layout='big', value=m.group(1), unit='%', title=first.rstrip('.'), lead=clip(rest[0], 90) if rest else None, notes=notes).items() if v}, '가운데 몇(%) → big(한 방)'

    # '2,818명 가운데 31.2%가 …' → 비율을 크게
    if len(u['paras']) == 1 and not texts and not u['tables']:
        m = re.search(r'\d[\d,]*\s*(?:명|건|개|곳|대|팀|가구|농가|기업)\s*(?:중|가운데)(?:에서?)?\s*(?:약\s*)?(\d{1,3}(?:\.\d+)?)\s*(?:%|퍼센트)', u['paras'][0])
        first, *rest = re.split(r'(?<=[^\d\s][.!?])\s+', u['paras'][0], maxsplit=1)
        if m and m.group(0) in first and len(first) <= 60:
            return 'big', {k: v for k, v in dict(base if head_ else {'kicker': short(part, 26)} if part else {}, layout='big', value=m.group(1), unit='%', title=first.rstrip('.'), lead=clip(rest[0], 90) if rest else None, notes=notes).items() if v}, '가운데 몇 % → big(한 방)'

    # 'N명 중 M명' → 픽토그램
    m = re.search(r'(\d+)\s*(명|개|곳|건|대|팀|회|학교|가구|농가|기업)\s*(?:중|가운데)(?:에서?)?\s*(\d+)\s*\2?', alltext)
    if m and 2 <= int(m.group(1)) <= 100 and int(m.group(3)) <= int(m.group(1)):
        return 'infographic', dict(base, layout='infographic', type='ratio', title=title, value=int(m.group(3)), total=int(m.group(1)),
                                   icon='person' if m.group(2) == '명' else 'box', label=clip(next((t for t in texts + u['paras'] if m.group(0) in t and headline(t) != title), m.group(0)), 40),
                                   points=[clip(t, 44) for t in texts if m.group(0) not in t][:3], notes=notes), f'"{m.group(0)}" → 인포그래픽 ratio(픽토그램)'

    # 기존/개선 → 비교
    bi = [k for k, t in enumerate(texts) if re.match(r'^\s*(기존|현행|현재|현황|AS-?IS|문제|이전)', t, re.I)]
    ai = [k for k, t in enumerate(texts) if re.match(r'^\s*(개선|변경|향후|TO-?BE|해결|도입 후|이후)', t, re.I)]
    if bi and ai:
        b, a = items[bi[0]], items[ai[0]]
        strip = lambda t: re.sub(r'^\s*(?:[^:：]{1,12}[:：]|\S+?[)）]|\S+)\s*', '', t, count=1) or t   # noqa: E731
        name = lambda t, d: next((w for w in ('문제', '현행', '현황', '해결', '도입 후') if t.lstrip().startswith(w)), d)   # noqa: E731
        own = lambda k, end: [x['text'] for x in items[k + 1:end]]   # noqa: E731  ('현행: 종이 접수' 다음 줄의 '평균 5일')
        extra = {id(b): own(bi[0], ai[0]) if bi[0] < ai[0] else [], id(a): [t for t in own(ai[0], None) if t not in [texts[k] for k in bi]]}
        def side(i, d):
            t = strip(i['text']); h = t if len(t) <= 40 else short(t, 24)
            its = i['sub'] + extra[id(i)]
            its = re.split(r',\s+', its[0]) if len(its) == 1 and its[0].count(', ') in (2, 3) else its
            its = [short(x, 30) for x in its[:4]] or ([clip(t, 60)] if h.endswith('…') else [])
            return dict({'label': name(i['text'], d), 'title': h}, **({'items': its} if its else {}))
        return 'compare', dict(base, layout='compare', title=title,
                               before=side(b, '기존'),
                               after=side(a, '개선'),
                               notes=notes), '기존/개선 짝 → compare'

    # '조건: 처리' 가 나란히 → 갈래길
    cond = [re.match(r'^(.{1,18}?(?:이하|미만|이상|초과|경우|없으면|있으면|때))(?:에는|엔|은|는)?\s*[:：→]\s*(.{2,40})$', t.strip()) for t in texts]
    if 2 <= len(texts) <= 4 and all(cond):
        return 'infographic', dict(base, layout='infographic', type='branch', title=title, ask=clip(head_, 14) or '어떤 경우?',
                                   paths=[dict({'steps': [m[1].strip(), clip(m[2], 22)]}, **({'text': clip(i['sub'][0], 40)} if i['sub'] else {})) for m, i in zip(cond, items)],
                                   notes=notes), '조건마다 다른 처리 → 인포그래픽 branch'

    # 겹치는 기간들 → 일정 막대
    gt = gantt_items(texts) if 3 <= len(texts) <= 8 else None
    if gt:
        return 'infographic', dict(base, layout='infographic', type='gantt', title=title, cols=gt[0], rows=gt[1], notes=notes), '겹치는 기간 목록 → 인포그래픽 gantt'

    # 추진 체계·조직 → 체계도
    tm = team_of(items) if re.search(r'체계|조직|구성|거버넌스', head_ or '') and 3 <= len(items) <= 8 else None
    if tm:
        return 'infographic', dict(base, layout='infographic', type='hierarchy', title=title, **tm, notes=notes), '총괄과 갈래 → 인포그래픽 hierarchy'

    # 시기가 붙은 항목들 → 단계(타임라인)
    bd_, say = None, ' '.join(u['paras'])
    if not any(i['sub'] for i in items) and not u['tables']:
        bd_ = banded(texts)
        if not bd_ and len(texts) > 3 and not re.search(r'\d', texts[0]):      # 첫 줄은 무엇의 값인지
            bd_, say = banded(texts[1:]), (texts[0] + ' ' + say).strip()
    if bd_:
        return 'chart', dict(base, layout='chart', title=title, chart={'type': 'bar' if len(bd_[0]) <= 6 else 'hbar', 'labels': bd_[0], 'unit': bd_[2], 'highlight': bd_[1].index(max(bd_[1])),
                             'series': [{'name': clip(title, 14), 'data': bd_[1]}]}, **({'note': clip(say, 60)} if say else {}), notes=notes), '구간마다의 값 → 차트'
    who = [CAREER.match(t) for t in texts]
    if 2 <= len(who) <= 6 and all(who) and not u['tables']:
        return 'cards', dict(base, layout='cards', title=title, cards=[{'icon': 'users', 'title': m.group(1), 'text': f'{m.group(2).strip()} · {m.group(3)}'} for m in who], notes=notes), '이름(맡은 일, 경력) → 카드'

    whens = [(i['when'], i['text']) if i.get('when') else when_of(i['text']) for i in items]
    if 5 <= len(texts) <= 8 and all(w for w, _ in whens) and sum(len(t) > 20 for _, t in whens) * 2 > len(whens) and not any(ORDER.match(t) for t in texts):      # 문장으로 쓴 연혁은 좁은 칸에서 잘린다
        return 'table', dict(base, layout='table', title=title, columns=['때', '내용'], rows=[[w, clip(t + (' — ' + i['sub'][0] if i['sub'] else ''), 60)] for (w, t), i in zip(whens, items)], notes=notes), '문장으로 쓴 때와 일 → 표(table)'
    if 2 <= len(texts) <= 6 and sum(1 for w, _ in whens if w) >= max(2, len(texts) - 1):
        st = []
        for i, (when, rest) in zip(items, whens):
            first, *more_ = re.split(r'(?<=[^\d\s][.!?])\s+', rest, maxsplit=1)
            if ORDER.match(i['text']) and len(first) <= 34:         # 문장으로 쓴 차례: 첫 문장이 제목, 나머지가 설명
                st_title, st_tail = first.rstrip('.'), more_[0] if more_ else ''
            else:
                st_title, st_tail = (rest.rstrip('.'), '') if len(rest) <= 24 and SENT.search(rest) and len(texts) <= 5 and not re.search(r'\s[-—–]\s|[:：(,]', rest) else _split_head(rest, 16)      # 짧은 한 문장은 자르지 않는다
            st_tail = st_tail or (i['sub'][0] if i['sub'] else '')
            st.append({'when': when, 'title': st_title, 'text': clip(st_tail, 40) if st_tail else None})
        st[-1]['hot'] = True
        return 'steps', dict(base, layout='steps', title=title, items=[{k: v for k, v in x.items() if v} for x in st], notes=notes), '시기 목록 → steps'

    # 절차·순서 → 단계
    if u.get('flow') or 3 <= len(texts) <= 6 and re.search(r'절차|순서|흐름|과정|진행 방법|(?:설치|사용|이용|신청|접수|참여|가입|조리|작성|등록|예약|준비) ?방법|하는 (?:방)?법|^실험(?:하기| ?방법)?$|^만들기$|^따라 ?하기$', head_) and (not any(nums_in(re.sub(r'[(（][^()（）]*[)）]', '', t)) for t in texts) or all(re.search(r'[다요기](?:\s*[(（][^()（）]*[)）])?\.?$', t) for t in texts)):
        st = []
        for i in items:
            m = re.match(r'^(.{2,26}?)\s*[(（]([^()（）]{1,14})[)）]\.?$', i['text'])      # '김치를 볶는다 (5분)' → 걸리는 시간은 아래 줄
            if m and not i['sub']:
                st.append({'title': m.group(1), 'text': m.group(2)})
                continue
            whole_ = len(i['text']) <= 26 and SENT.search(i['text'])      # '휴대전화 인증을 합니다.' 는 자르지 않는다
            h, tail = (i['text'].split(':', 1) + [''])[:2] if ':' in i['text'][:20] else (i['text'].rstrip('.'), '') if whole_ else _split_head(i['text'], 14)
            tail = tail.strip(' ,.…') or (i['sub'][0] if i['sub'] else '')
            st.append({k: v for k, v in {'title': short(h.strip(), 26 if whole_ else 16), 'text': clip(tail, 30) if tail else ''}.items() if v})
        return 'steps', dict(base, layout='steps', title=title, items=st, notes=notes), '절차·순서 → steps'

    # '(시설) …' '(인력) …' 처럼 갈래 이름이 앞에 붙은 항목 → 갈래마다 카드
    tg = [TAG.match(t) for t in texts]
    if 2 <= len(texts) <= 6 and all(tg):
        if len(texts) <= 4 and any(i['sub'] for i in items):
            return 'plan', dict(base, layout='plan', title=title, items=[{'no': f'{k + 1:02d}', 'title': m.group(1), 'points': [clip(m.group(2), 40)] + [clip(x, 34) for x in i['sub'][:3]]}
                                                                         for k, (m, i) in enumerate(zip(tg, items))], notes=notes), '갈래 이름이 붙은 항목 → plan'
        return 'cards', dict(base, layout='cards', title=title, cards=[{'icon': guess_icon(t), 'title': m.group(1), 'text': clip(m.group(2) + (' — ' + i['sub'][0] if i['sub'] else ''), 60)}
                                                                       for m, t, i in zip(tg, texts, items)], notes=notes), '갈래 이름이 붙은 항목 → cards'

    # '사업명: … / 사업 기간: … / 사업비: …' → 개요 표
    kv = [re.match(r'^([가-힣A-Za-z][가-힣A-Za-z· ]{0,11}?)\s*[:：]\s*(\S.*)$', t) for t in texts]
    if 3 <= len(texts) <= 8 and all(kv) and sum(bool(re.search(r'명$|명칭|기간|일시|일자|장소|대상|사업비|예산|규모|주최|주관|목적|근거|방법|방식|인원', m.group(1))) for m in kv) >= 2:
        return 'table', dict(base, layout='table', title=title if head_ else '개요', columns=['구분', '내용'],
                             rows=[[m.group(1), clip(m.group(2) + (' — ' + ', '.join(i['sub'][:2]) if i['sub'] else ''), 60)] for m, i in zip(kv, items)], notes=notes), '이름표가 붙은 개요 → 표(table)'

    # 참고 문헌 → 번호 표
    if re.search(r'참고\s*(문헌|자료)|references', head_, re.I) and texts and len(texts) <= 8:
        return 'table', dict(base, layout='table', title=title, columns=['번호', '문헌'], rows=[[str(k + 1), clip(t, 90)] for k, t in enumerate(texts)], notes=notes), '참고 문헌 → 표(table)'

    if not texts and len(u['paras']) == 1 and not u['tables']:      # '재구독률 87%, 고객 획득 비용 1만 2,000원, …' 한 줄
        bits = [b.strip(' .') for b in re.split(r',\s+|\s+[·ㆍ|/]\s+', u['paras'][0])]
        if 3 <= len(bits) <= 4 and all(len(nums_in(b)) == 1 and len(b) <= 24 and re.search(re.escape(nums_in(b)[0][1]) + '$', b) for b in bits):
            return 'stats', dict(base if head_ else {}, layout='stats', title=headline(head_ or part), items=[number_item(b, nums_in(b)[0]) for b in bits], notes=notes), f'늘어놓은 숫자 {len(bits)}개 → stats'
    # '필요 자금 3억원: 개발 1억 2,000만원, 마케팅 1억원, 운영 8,000만원' → 총액은 제목, 내역은 숫자
    one = texts[0] if len(texts) == 1 and not items[0]['sub'] else u['paras'][0] if len(u['paras']) == 1 and not texts else ''
    m = re.match(r'^([^:：]{2,24}\d[^:：]{0,8}?)\s*[:：—–]\s*(\S.*)$', one) if not u['tables'] else None
    if m:
        bits = [b.strip(' .') for b in re.split(r',\s+', m.group(2))]
        if 2 <= len(bits) <= 4 and nums_in(m.group(1)) and all(len(nums_in(b)) == 1 and '원' in nums_in(b)[0][1] and len(b) <= 24 for b in bits):
            t_ = m.group(1).strip()
            return 'stats', dict({'kicker': str(head_ or part)} if (head_ or part) and (head_ or part) != t_ else {}, layout='stats', title=t_, items=[number_item(b, nums_in(b)[0]) for b in bits], notes=notes), '총액과 내역 → stats'
    # '방문자 23,410명 (지난주 21,900명), 가입 412명 (지난주 388명)' → 값과 괄호 속 설명
    if len(u['paras']) == 1 and not texts and not u['tables']:
        vs = [re.fullmatch(r'([가-힣A-Za-z][^\d()（）]{0,16}?)\s*(\d[\d,.]*)\s*' + UNIT + r'\s*[(（]([^()（）]{2,30})[)）]', b.strip(' .')) for b in re.split(r',\s+(?![^()（）]*[)）])', u['paras'][0])]
        if 2 <= len(vs) <= 4 and all(vs):
            return 'stats', dict(base if head_ else {}, layout='stats', title=headline(head_ or part), items=[{'value': m.group(2), 'unit': m.group(3), 'label': m.group(1).strip(), 'desc': m.group(4)} for m in vs], notes=notes), f'값과 견줄 값 {len(vs)}개 → stats'
    # 숫자. 한 줄에 '학급 24학급, 학생 612명, 교직원 58명' 처럼 늘어놓은 것은 하나씩 나눈다
    flat = []
    for t in texts:
        bits = [b.strip() for b in re.split(r',\s+', t)]
        flat += bits if len(bits) >= 3 and all(len(nums_in(b)) == 1 and len(b) <= 18 for b in bits) else [t]
    if len(flat) > len(texts) and len(flat) <= 4 and all(nums_in(t) for t in flat):
        return 'stats', dict(base, layout='stats', title=title, items=[number_item(t, best_num(nums_in(t), t)) for t in flat], notes=notes), f'늘어놓은 숫자 {len(flat)}개 → stats'
    # 'A는 12억원으로 …, B는 31,200건, C는 …' → 이름과 값
    if not texts and len(u['paras']) == 1:
        said = []
        for c in re.split(r'(?<=[^\d\s][.!?])\s+|,\s+', u['paras'][0]):
            ns = nums_in(c)
            m = re.match(r'^(?:이번|올해|지난)?\s*((?:[가-힣A-Za-z]+\s){0,2}[가-힣A-Za-z]+?)(?:은|는|이|가)\s*(?:약|총|평균|모두)?\s*(?=\d)', c.strip())
            if ns and m:
                tail = re.sub(r'^.*?' + re.escape(ns[0][1]) + r'(?:으로|로|이며|이고|입니다|이다|다)?[\s.]*', '', c.strip()[m.end():], count=1)
                said.append({k: v for k, v in {'value': ns[0][0], 'unit': ns[0][1], 'label': short(m.group(1), 16), 'desc': clip(tail.rstrip('.'), 40)}.items() if v})
            elif ns:
                said = []
                break
        if 3 <= len(said) <= 4:
            return 'stats', dict(base, layout='stats', title=headline(head_ or part) or '한눈에 보기', items=said, notes=notes), f'글 속의 이름과 값 {len(said)}개 → stats'
    per_item = [(t, nums_in(t)) for t in texts]
    numbered = [(t, best_num(n, t)) for t, n in per_item if n]
    big_ones = [n for _, n in numbered if not (n[1] in COUNT and float(re.sub(r'[^\d.]', '', n[0]) or 0) < 5)]
    pcts = [(t, n) for t, n in numbered if n[1] in ('%', '퍼센트') and float(n[0].replace(',', '')) <= 100]
    grown = any(re.search(re.escape(n[0]) + r'\s*(?:%|퍼센트)\s*(?:이상\s*)?(?:상승|증가|늘|올|성장|향상|개선|감소|하락|줄|내|절감|단축|빨라|느려|높|낮)', t) for t, n in pcts)      # 증감률은 전체의 몫이 아니라 고리로 그리면 안 된다
    if len(pcts) >= 2 and len(pcts) == len(numbered) and len(pcts) <= 4 and not grown:
        return 'infographic', dict(base, layout='infographic', type='rings', title=title,
                                   items=[number_item(t, n, False) for t, n in pcts], notes=notes), '백분율 여러 개 → 인포그래픽 rings'
    people = re.search(r'^팀$|팀\s*(?:소개|구성)|팀원|운영진|창업자|구성원|(?:강사|발표자|연사)\s*소개|만든 사람', head_)
    reasons = len(numbered) < len(texts) and all(re.match(r'^[^—–]{2,18}\s[—–-]\s\S.{7,}', t) for t in texts)      # '추적 번호 누락 — …' 처럼 이름과 까닭을 적은 목록은 수만 남기지 않는다
    telling = reasons or len(numbered) < len(texts) and re.search(r'제안|대책|방안|할 일|과제|건의|요청', head_) or re.search(r'결론|시사점|제언|반성|문제점|한계|교훈', head_) and sum(bool(re.search(r'(?:[다요함됨임]|시작|필요|의존)\.?$', t)) for t in texts) * 2 > len(texts)      # 수가 아니라 하고 싶은 말
    bound = any(n[1] not in ('%', '퍼센트', '배') and re.search(re.escape(n[0]) + r'\s*' + re.escape(n[1]) + r'\s*(?:이내|이하|이상|미만|초과)\s+[가-힣]', t) for t, n in numbered)      # '일주일에 3시간 이상 가능한 분' 은 수를 떼면 말이 안 된다
    career = people or telling or bound or all(n[1] in ('년', '개월') for _, n in numbered) and all(re.match(r'^[^:：]{2,14}[:：]', t) for t in texts)      # '대표 홍길동: … 7년' 은 사람 소개
    if 2 <= len(numbered) <= 4 and len(numbered) >= len(texts) - 1 and big_ones and not career:
        return 'stats', dict(base, layout='stats', title=title,
                             items=[{**number_item(t, n), **({'desc': clip(i['sub'][0], 44)} if i['sub'] and 'desc' not in number_item(t, n) else {})} for i, (t, n_) in zip(items, per_item) if n_ for n in [best_num(n_, t)]],
                             note=clip(next((t for t, n in per_item if not n), ''), 60), notes=notes), f'숫자 {len(numbered)}개 → stats'
    whole = nums_in(alltext)
    tiny = len(whole) == 1 and whole[0][1] in COUNT and float(re.sub(r'[^\d.]', '', whole[0][0]) or 0) < 5      # '월 1일' '2회' 는 크게 내세울 수가 아니다
    if len(whole) == 1 and not tiny and len(texts) <= 1 and not re.search(r'\d{1,2}:\d{2}|\d\s*[~∼]\s*\d', alltext):
        n = whole[0]
        sent = [x.strip() for x in re.split(r'(?<=[^\d\s][.!?])\s+', ' '.join(texts + u['paras'])) if x.strip()]
        own = next((x for x in sent if nums_in(x)), '')            # 숫자가 든 문장
        if not head_ and len(sent) > 1:                            # 제목 없는 글: 결론 문장(없으면 첫 문장)이 제목
            end_ = next((x for x in sent if x != own and re.match(r'결론|요약|핵심|정리하면', x)), '')
            if not end_ and part and len(own) <= 44:                # 큰 수 아래에는 그 수가 든 문장이 와야 읽힌다
                return 'big', dict(base, layout='big', value=n[0], unit=n[1], title=own.rstrip('.'), lead=clip(next(x for x in sent if x != own), 60), notes=notes), '숫자 하나 → big(한 방)'
            title = clip(end_ or next(x for x in sent if x != own), 44).rstrip('.')
        lab_ = re.match(r'^([가-힣A-Za-z][가-힣A-Za-z· ]{0,14}?)\s*[:：]\s*(?:총|약)?\s*' + re.escape(n[0]) + r'\s*' + re.escape(n[1]) + r'\.?$', title)
        title = lab_.group(1) if lab_ else title                    # '예산: 4억원' 아래에 같은 수를 되풀이하지 않는다
        lead = clip(own, 60).rstrip('.')
        if lead and lead != title.rstrip('.'):
            return 'big', dict(base, layout='big', value=n[0], unit=n[1], title=title, lead=lead, notes=notes), '숫자 하나 → big(한 방)'
        return 'big', dict(base, layout='big', value=n[0], unit=n[1], title=title.rstrip('.'), notes=notes), '숫자 하나 → big(한 방)'

    # '만족도는 72.4점으로 지난해보다 3.1점 올랐다' → 지금 값을 크게
    now = re.match(r'^[^\d,.]{2,24}(?:은|는|이|가)\s*(?:약|평균|총)?\s*(?=\d)', u['paras'][0]) if len(u['paras']) == 1 and not texts else None
    if now and len(whole) == 2 and len(u['paras'][0]) <= 60 and re.search(r'(?:보다|대비)\s*\d[\d,.]*\s*' + UNIT, u['paras'][0]):
        return 'big', dict({'kicker': short(head_ or part, 20)} if head_ or part else {}, layout='big', value=whole[0][0], unit=whole[0][1], title=u['paras'][0].rstrip('.'), notes=notes), '지금 값과 변화 → big(한 방)'

    # '5억원을 모읍니다. 조리실 확장 60%, 앱 개발 25%, 홍보 15%' → 앞 문장은 제목, 몫은 도넛
    two = re.split(r'(?<=[^\d\s][.!?])\s+', u['paras'][0], maxsplit=1) if len(u['paras']) == 1 and not texts and not u['tables'] else []
    sh = named_values(two[1]) if len(two) == 2 and len(two[0]) <= 40 else None
    if sh and sh[2] == '%' and not sh[0] and 99 <= sum(number(v) for _, v in sh[1]) <= 101:
        return 'chart', dict({'kicker': short(head_ or part, 26)} if head_ or part else {}, layout='chart', title=two[0].rstrip('.'), chart={'type': 'donut', 'labels': [n for n, _ in sh[1]], 'unit': '%',
                             'series': [{'name': '몫', 'data': [number(v) for _, v in sh[1]]}]}, notes=notes), '한 문장과 몫 → 도넛'

    # 글 한 단락이 백분율·배수를 내세우며 시작하면 그 수를 크게
    first = re.split(r'(?<=[^\d\s][.!?])\s+', u['paras'][0], maxsplit=1) if len(u['paras']) == 1 and not texts else []
    if first and nums_in(first[0]) and (len(nums_in(first[0])) == 1 or first[0].find(nums_in(first[0])[0][0]) <= 8) and nums_in(first[0])[0][1] in ('%', '퍼센트', '배') and len(first[0]) <= 60:
        n = nums_in(first[0])[0]
        return 'big', dict(base if head_ else {'kicker': short(part, 26)} if part else {}, layout='big', value=n[0], unit=n[1], title=first[0].rstrip('.') if not head_ else title,
                           lead=clip((first[1] if len(first) > 1 else '') if not head_ else u['paras'][0], 90), notes=notes), '앞세운 백분율 → big(한 방)'

    # 계획·일정 → plan
    if re.search(r'계획|추진|향후|일정|로드맵|과제', head_ + part) and 1 <= len(items) <= 4 and any(i['sub'] for i in items):
        return 'plan', dict(base, layout='plan', title=title,
                            items=[{'no': f'{k + 1:02d}', 'title': short(i['text'], 18), **({'points': [short(x, 26) for x in i['sub'][:3]]} if i['sub'] else {})} for k, i in enumerate(items)],
                            notes=notes), '계획·과제 묶음 → plan'

    # '소음 → 방음벽으로 막는다' · '산책 → 박물관 관람' → 앞은 제목, 뒤는 설명
    turn = [re.fullmatch(r'([^→➔⇒]{2,26}?)\s*(?:→|➔|⇒|->)\s*([^→➔⇒]{2,70})', t) for t in texts]
    if 2 <= len(items) <= 6 and all(turn) and not any(i['sub'] or CHANGE.search(i['text']) for i in items):
        return 'cards', dict(base, layout='cards', title=title, cards=[{'icon': guess_icon(i['text']), 'title': m.group(1), 'text': '→ ' + m.group(2)} for m, i in zip(turn, items)], **({'note': clip(u['paras'][0], 60)} if u['paras'] else {}), notes=notes), '이럴 때 → 이렇게 → cards'

    # 항목 목록 → 카드 / 너무 많으면 목차형
    if 2 <= len(items) <= 6:
        cs = []
        for k, i in enumerate(items):
            t = i['text']
            cut_ = r'(?<!\d):|:(?!\d)|\s[—–]\s'
            ttl, rest = (re.split(cut_, t, maxsplit=1) + [''])[:2] if re.search(cut_, t[:20]) else _split_head(t, 26 if len(t) <= 26 else 18)
            whole_ = ttl.endswith('…') and len(t) <= 44      # 나눌 자리가 없는 문장은 자르지 않고 통째로
            ttl, rest = (t.rstrip('.'), '') if whole_ else (ttl, rest)
            cs.append({'no': f'{k + 1:02d}', 'icon': guess_icon(t), 'title': ttl if whole_ else short(ttl, 26),
                       'text': clip((rest.strip(' ,.…') or ' · '.join(i['sub'][:2])), 60) or None})
        return 'cards', dict(base, layout='cards', title=title, cards=[{k: v for k, v in c.items() if v} for c in cs], notes=notes), f'항목 {len(items)}개 → cards'
    if len(items) > 6 and all(w for w, _ in whens):      # 일정이 길면 단계 대신 표
        return 'table', dict(base, layout='table', title=title, columns=['시간' if ':' in whens[0][0] else '때', '내용'], rows=[[w, clip(t + (' — ' + i['sub'][0] if i['sub'] else ''), 60)] for (w, t), i in zip(whens, items)], notes=notes), '긴 일정 → 표(table)'
    if len(items) > 6:
        return 'agenda', dict(base, layout='agenda', title=title, items=[short(i['text'], 24) for i in items[:8]], notes=notes), '항목이 많음 → agenda 목록(나눠 담기 검토)'

    # 인용·짧은 글
    if u['quotes'] and CITE.match(u['quotes'][0]):
        m = CITE.match(u['quotes'][0])
        return 'quote', dict(layout='quote', text=clip(m.group(1), 80).rstrip('.'), cite=m.group(2), notes=notes), '말한 사람이 있는 따옴표 → quote'
    if u['quotes'] and len(u['paras']) == 1 and not texts and len(u['quotes'][0]) <= 40 and re.search(r'[→=＝]', u['quotes'][0]) and (head_ or part):      # 풀이와 식 하나
        return 'big', dict(layout='big', kicker=str(head_ or part), title=u['quotes'][0], lead=clip(u['paras'][0], 110), notes=notes), '풀이와 식 → 한 문장 장(big)'
    if u['quotes']:
        return 'quote', dict(layout='quote', text=short(u['quotes'][0], 60), notes=notes), '인용 → quote'
    if QA.match(part) and len(u['paras']) == 1 and QA.match(u['paras'][0]):      # '## Q. …' 아래의 'A: …'
        u = dict(u, paras=[QA.match(u['paras'][0]).group(3)])
    say = (head_ or part or '').strip()
    if len(u['paras']) == 1 and not items and CREED.match(say) and 40 <= len(u['paras'][0]) <= 170:
        return 'statement', dict(base if head_ else {}, layout='statement', title=say, text=u['paras'][0], notes=notes), '우리가 누구인지 한 문단 → statement(큰 문단)'
    if u['paras'] and not head_:       # 제목 없는 글: 첫 문장이 제목, 다음 문장이 설명
        first, *rest = re.split(r'(?<=[^\d\s][.!?])\s+', u['paras'][0], maxsplit=1)
        if len(first) > roomy(first, 44) and part:                # 첫 문장이 길면 자르지 않고 부 이름을 제목으로
            return 'big', dict(layout='big', title=short(part, 36), lead=clip(u['paras'][0], 130), notes=notes), '긴 글 → 부 이름 + 설명(big)'
        if len(first) <= 5 and rest and len(rest[0]) <= 60:      # '주의! 뜨거운 비커를 …' 의 '주의!' 만 크게 남기지 않는다
            base, title, u = {'kicker': first.rstrip('.!')}, clip(rest[0], 60).rstrip('.'), dict(u, paras=[])
        else:
            title, u = clip(first, 44).rstrip('.'), dict(u, paras=rest)
    talk = TALK.match(head_ or (texts or [''])[0])
    if talk and len(talk.group(2)) <= 70:
        return 'quote', dict(layout='quote', text=talk.group(2).rstrip('.'), cite=talk.group(1), notes=notes), '말한 사람이 있는 따옴표 → quote'
    more = items[0]['text'] if items and headline(items[0]['text']) != title else ''      # 요점 아래 한 줄이면 그 줄이 설명
    lead = clip(u['paras'][0] if u['paras'] else more or (items[0]['sub'] or [''])[0] if items else '', 110)
    return 'big', {k: v for k, v in dict(base, layout='big', title=title, lead=lead if lead != title else None, notes=notes).items() if v}, '글만 있음 → 한 문장 장(big)'


FORM_NAME = re.compile(r'^\[?\s*(보도\s*(?:참고\s*|해명\s*|설명\s*)?자료|참고\s*자료|설명\s*자료|알림|공지)\s*\]?$')
FORM_LINE = re.compile(r'^(?:배포|보도|작성|담당|책임|문의|연락)\s*(?:일시|일자|일|시점|부서|자|처)?\s*[:：]')


HELLO = re.compile(r'^(?:존경하는\s*|친애하는\s*)?.{1,20}(?:께|귀하|귀중|님들?)\s*[,.]?$')


def press_head(blocks):
    """'보도자료' 처럼 서식 이름으로 시작하는 글: 배포 일시·담당 부서를 지나 나오는 첫 줄이 제목, '- … -' 로 묶은 줄이 부제."""
    if len(blocks) > 2 and all(b[0] in 'ph' and isinstance(b[2], str) for b in blocks[:2]) and HELLO.match(blocks[0][2]) and len(blocks[1][2]) <= 40 and not SENT.search(blocks[1][2]):
        return [('h', 0, blocks[1][2]), ('sub', 0, blocks[0][2])] + blocks[2:]      # '입주민 여러분께' 다음 줄이 제목
    if not blocks or not isinstance(blocks[0][2], str) or not FORM_NAME.match(blocks[0][2].strip()):
        return blocks
    skip = [k for k, b in enumerate(blocks[:8]) if k and (b[0] == 'table' and FORM_LINE.match(' '.join(b[2][-1]) + ':') or isinstance(b[2], str) and FORM_LINE.match(b[2]))]
    rest = [b for k, b in enumerate(blocks) if k and k not in skip]
    if not rest or rest[0][0] not in ('p', 'h', 'n') or len(rest[0][2]) > 60:
        return blocks
    sub = []
    while len(rest) > 1 and rest[1][0] in ('li', 'p') and len(rest[1][2]) <= 80 and re.search(r'\s[-–—]\s*$', rest[1][2]):
        sub.append(rest.pop(1)[2].strip(' -–—'))
    memo = '\n'.join([blocks[0][2]] + [b[2] if isinstance(b[2], str) else '\n'.join(': '.join(r) for r in b[2][1:]) for k, b in enumerate(blocks) if k in skip])
    return [('h', 0, rest[0][2])] + ([('sub', 0, ' '.join(sub))] if sub else []) + [('note', 0, memo)] + rest[1:]


SAID = re.compile(r'\s*(?:고|라고)\s*(?:지난\s*)?(?:\d{1,2}일\s*)?(?:밝혔|말했|전했|설명했|강조했|덧붙였)다\s*\.?$')
TALK = re.compile(r'^(.{2,24}?)[은는]\s*["“](.+?)["”]')


def headline(t, n=36):
    """문장으로 쓴 요점 → 제목. '…늘린다고 5일 밝혔다' 는 '…늘린다' 로 줄이고, 두 줄에 들어가면 자르지 않는다."""
    s = re.sub(r'\s+', ' ', t).strip()
    s = SAID.sub('', s).rstrip('.') if len(s) > n else s
    return s if len(s) <= n or len(s) <= 72 and SENT.search(s) and _split_head(s, n)[0].endswith('…') else short(s, n)


EN_WORDS = {'목차': 'Contents', '감사합니다': 'Thank you', '개요': 'Overview', '주요 내용': 'Highlights', '때': 'When', '시간': 'Time', '내용': 'What', '할 일': 'Task', '담당': 'Owner', '기한': 'Due',
            '상태': 'Status', '완료': 'Done', '남음': 'Open', '구분': 'Item', '번호': 'No.', '문헌': 'Reference', '질문': 'Question', '답': 'Answer', '문제': 'Problem', '보완': 'Fix'}
GREET = re.compile(r'^(?:안녕하(?:세요|십니까)|반갑습니다)')
BYE = re.compile(r'(?:연락|문의|회신|말씀|답장)\S*\s*(?:해\s*)?(?:주세요|주십시오|바랍니다|부탁드립니다)|^(?:이상입니다|감사합니다|고맙습니다)[.!]?$|감사합니다[.!]?$')


def mail_talk(blocks):
    """편지로 보낸 글의 인사말과 맺음말은 장이 아니라 표지·마무리 메모로 → (블록, 인사말, 맺음말, 다음 모임)"""
    if not any(b[0] in ('h', 'n') for b in blocks[1:]):
        ps = blocks                               # 제목 없이 쓴 말하기 대본: 첫인사와 끝인사
        if len(ps) >= 5 and ps[0][0] == ps[1][0] == 'p' and len(ps[0][2]) <= 40 and GREET.match(ps[1][2]) and len(ps[1][2]) <= 120:
            end = ps[-1][2] if ps[-1][0] == 'p' and re.search(r'(?:감사합니다|고맙습니다)[.!]?$', ps[-1][2]) and len(ps[-1][2]) <= 60 else ''
            return [ps[0]] + ps[2:-1 if end else None], ps[1][2], end, ''
        return blocks, '', '', ''
    top = next((i for i, b in enumerate(blocks) if i and b[0] == 'h'), 0)
    hi = [i for i, b in enumerate(blocks[:top]) if i and b[0] == 'p' and GREET.match(b[2]) and len(b[2]) <= 80 and any(x[0] in ('table', 'li') for x in blocks[:top])]
    lo = []
    for i in range(len(blocks) - 1, max(len(blocks) - 4, 0), -1):
        if blocks[i][0] != 'p' or not BYE.search(blocks[i][2]) or len(blocks[i][2]) > 60 or blocks[i - 1][0] == 'h' or not GREET.match(' '.join(b[2] for b in blocks if b[0] == 'p')) and not hi:
            break
        lo.insert(0, i)
    left = [b for i, b in enumerate(blocks) if i not in hi + lo]
    nxt = ''
    if len(left) > 3 and left[-1][0] == 'p' and left[-2][0] != 'h' and re.match(r'^(?:다음|차기)\s*(?:회의|모임|만남|수업|발표|일정)\s*[:：]\s*\S', left[-1][2]) and len(left[-1][2]) <= 60:
        nxt = left.pop()[2]                       # '다음 회의: 3월 11일' 은 마무리 장에
    return left, '\n'.join(blocks[i][2] for i in hi), '\n'.join(blocks[i][2] for i in lo), nxt


CONTACT = re.compile(r'^(?:대표\s*)?전화(?:\s*문의)?\s*[:：]?\s*(?=0\d|1[5-9]\d\d)\S|^(?:문의(?:처|\s*사항)?|연락처?|신청\s*문의|담당(?:자|\s*부서)?)\s*[:：]\s*\S|^[☎☏📞✆]\s*\S')


def make_deck(blocks, theme='stage', src=''):
    blocks, hi, bye, nxt = mail_talk(press_head(blocks))
    for i, b in enumerate(blocks[1:3], 1):      # 제목 바로 아래 '학습 목표' + 목록 → 그 목록의 제목
        if b[0] == 'p' and blocks[0][0] == 'h' and isinstance(b[2], str) and len(b[2]) <= 14 and not re.search(r'[.!?:：다요]$|\d', b[2].strip()) and i + 1 < len(blocks) and blocks[i + 1][0] in ('li', 'n', 'table'):
            blocks[i] = ('h', max(2, min([x[1] for x in blocks[1:] if x[0] == 'h'] or [2])), b[2])
    cover = {k: next((b[2] for b in blocks[1:3] if b[0] == k), '') for k in ('sub', 'note')}      # pptx 표지의 부제와 노트
    blocks = [b for i, b in enumerate(blocks) if not (0 < i < 3 and b[0] in cover)]
    title, parts = units_of(blocks)
    slides, why = [], []
    stem = re.sub(r'[_\s]+', ' ', os.path.splitext(os.path.basename(src))[0]).strip()
    title = title or (stem if re.search('[가-힣]{2}', stem) else '') or (parts[0]['name'] if len(parts) == 1 else '') or '발표 제목'
    hello = '\n'.join(filter(None, [cover['note'], hi]))
    tag = re.match(r'^[\[【]\s*([^\]】]{2,12})\s*[\]】]\s*(\S.{3,})$', title)      # '[회의록] 봄 축제 준비' → 표지 윗줄
    kick, title = (tag.group(1), tag.group(2)) if tag else ('', title)
    if len(parts) > 1 and not parts[0]['name']:      # 첫 제목 앞의 인사말은 한 장이 아니라 표지 메모로
        us = parts[0]['units']
        if us and all(not (u['items'] or u['tables'] or u['imgs'] or u['quotes']) for u in us) and re.match(r'안녕하|반갑습니다|바쁘신', ' '.join(us[0]['paras'])):
            hello = '\n'.join(p for u in us for p in u['paras'])
            parts = parts[1:]
    if len(parts) > 1 and not parts[0]['name'] and not cover['sub']:      # 제목 아래 한 문장은 한 장이 아니라 표지 설명
        us = parts[0]['units']
        if len(us) == 1 and not us[0]['head'] and len(us[0]['paras']) == 1 and not (us[0]['items'] or us[0]['tables'] or us[0]['imgs'] or us[0]['quotes']) and len(us[0]['paras'][0]) <= 60 and not nums_in(us[0]['paras'][0]):
            cover['sub'], parts = us[0]['paras'][0].rstrip('.'), parts[1:]
    if len(parts) > 1 and not parts[0]['name'] and not cover['sub']:      # 제목 아래 '> 한 줄 약속' 도
        us = parts[0]['units']
        if len(us) == 1 and not us[0]['head'] and len(us[0]['quotes']) == 1 and len(us[0]['quotes'][0]) <= 60 and not CITE.match(us[0]['quotes'][0]) and not any(us[0][k] for k in ('items', 'tables', 'imgs', 'paras')):
            cover['sub'], parts = us[0]['quotes'][0].strip('"“”').rstrip('.'), parts[1:]
    slides.append({'layout': 'cover', 'kicker': kick, 'title': short(title, 40), 'lead': clip(cover['sub'], 60), 'notes': hello})
    why.append('문서 제목 → cover')
    named = [p for p in parts if p['name']]
    # 맨 끝의 짧은 '문의' 부는 따로 한 장이 아니라 마무리 장의 연락처로
    contact = nxt
    if len(parts) > 1 and not parts[-1]['units'] and CONTACT.match(parts[-1]['name']):      # '6. 문의: 운영팀 02-…' 한 줄로 끝난 글
        contact, parts, named = '\n'.join(filter(None, [nxt, parts[-1]['name']])), parts[:-1], [p for p in named if p is not parts[-1]]
    if len(parts) > 1 and re.fullmatch(r'문의(?:처|\s*사항)?|연락처?|담당(?:자|\s*부서)?', parts[-1]['name'].strip()) and len(parts[-1]['units']) == 1:
        u = parts[-1]['units'][0]
        bits = u['paras'] + [i['text'] for i in u['items']]
        if bits and len(bits) <= 3 and not u['tables'] and sum(map(len, bits)) <= 90:
            contact = '\n'.join(filter(None, [nxt] + bits))
            parts, named = parts[:-1], named[:-1]
    for tail in reversed(parts[-1]['units'][-3:] if parts and not contact else []):      # 마지막 줄의 '문의: …'
        spot = next((t for t in tail['paras'][-1:] + [i['text'] for i in tail['items'][-1:] if len(tail['items']) > 1 and not i['sub']] if CONTACT.match(t) and len(t) <= 80), None)
        if spot:
            contact = spot
            tail['paras'] = [t for t in tail['paras'] if t != spot]
            tail['items'] = [i for i in tail['items'] if i['text'] != spot]
            if not has_body(tail) and not tail['head']:
                parts[-1]['units'].remove(tail)
            break
    if len(named) >= 3:
        slides.append({'layout': 'agenda', 'title': '목차', 'items': [short(re.sub(r'^제?\s*\d{1,2}\s*부\s*[.:：)]?\s+(?=\S)|\s*[:：]\s*(?:총|약)?\s*\d.*$', '', p['name']), 24) for p in named[:8]]})
        why.append(f'큰 제목 {len(named)}개 → agenda(목차)')
    sec_no = 0
    for p in parts:
        if p['name'] and divided(parts):
            sec_no += 1
            slides.append({'layout': 'section', 'no': f'{sec_no:02d}', 'title': short(p['name'], 30)})
            why.append('큰 제목 → section')
        for u in p['units']:
            if not (u['head'] or has_body(u)):
                continue
            lay, sl, reason = plan_unit(u, p['name'])
            if lay == 'stats' and {'원', '만원'} <= {i.get('unit') for i in sl['items']}:      # '4억 5,000만 원' 곁의 '8,000 만원' 은 같은 모양으로
                sl['items'] = [dict(i, value=i['value'] + '만', unit='원') if i.get('unit') == '만원' else i for i in sl['items']]
            aside = next((t for t in u['quotes'] + u['paras'] if len(t) <= 64), '')
            if '→' in aside and all(w.strip() in str(sl.get('items')) for w in aside.split('→')):      # 단계를 그대로 되풀이한 줄
                aside = ''
            if aside and not sl.get('note') and u['items'] and lay in ('cards', 'stats', 'steps', 'chart', 'table', 'plan', 'infographic') and aside not in str({k: v for k, v in sl.items() if k != 'notes'}):
                sl['note'] = aside
            sl = {kk: vv for kk, vv in sl.items() if vv not in (None, '', [])}
            if lay == 'cards' and all(c.get('icon') == 'star' for c in sl['cards']):      # 뜻에 맞는 그림이 하나도 없으면 별만 늘어놓지 않는다
                sl['cards'] = [{kk: vv for kk, vv in c.items() if kk != 'icon'} for c in sl['cards']]
            slides.append(dict([('layout', sl.pop('layout'))] + list(sl.items())))
            why.append(reason)
    # 문서 끝의 인용 한 줄은 맺음말로. 발표자·연락처는 모르는 값이라 지어내지 않는다
    last = parts[-1]['units'][-1] if parts and parts[-1]['units'] else None
    if last and last['quotes'] and len(last['quotes'][-1]) <= 44 and slides[-1]['layout'] != 'quote':
        slides.append({'layout': 'ending', 'title': last['quotes'][-1], 'lead': contact, 'thanks': '감사합니다'})
        why.append('끝맺는 인용 → ending')
    else:
        slides.append({'layout': 'ending', 'title': '감사합니다', 'lead': contact})
        why.append('마무리 → ending')
    if bye:
        slides[-1]['notes'] = bye
    if not re.search(r'[\u3040-\u30ff\u3400-\u9fff가-힣]', ' '.join(str(b[2]) for b in blocks)):      # 영어 문서: 스스로 넣은 말도 영어로
        for s in slides:
            for k in ('title', 'thanks'):
                s[k] = EN_WORDS.get(s.get(k), s.get(k))
            if s.get('columns'):
                s['columns'] = [EN_WORDS.get(x, x) for x in s['columns']]
            if s.get('rows') and isinstance(s['rows'][0], list):
                s['rows'] = [[EN_WORDS.get(x, x) if isinstance(x, str) else x for x in row] for row in s['rows']]
    for s in slides:
        if s.get('kicker') and (s.get('kicker') == s.get('title') or s['kicker'].endswith('…')):      # 되풀이하거나 잘린 윗줄은 뺀다
            s.pop('kicker')
        for k in ('kicker', 'lead', 'notes'):
            if s.get(k) == '':
                s.pop(k)
    deck = {'title': short(title, 40), 'theme': theme, 'steps': 'auto', 'slides': slides}
    return deck, why


def unseen(blocks, deck):
    """원문에는 있는데 화면에는 (거의) 안 나온 문장들. notes 에는 남아 있다."""
    def said(x):
        return ' '.join(map(said, x.values() if isinstance(x, dict) else x)) if isinstance(x, (dict, list, tuple)) else str(x)
    seen = re.sub(r'\s|(?<=\d),(?=\d)', '', ' '.join(said({k: v for k, v in s.items() if k != 'notes'}) for s in deck['slides']))
    out = []
    for kind, _, val in blocks:
        for t in [val] if isinstance(val, str) else [' '.join(r) for r in (val[1:] if any(s['layout'] == 'works' for s in deck['slides']) and works_of(dict(new_unit(), tables=[val])) else val)] if kind == 'table' else []:
            for sent in re.split(r'(?<=[^\d\s][.!?])\s+', t):
                ws = [w.strip('.,') for w in re.findall(r'[가-힣A-Za-z0-9.,%]+', re.sub(r'(?<=\d),(?=\d)', '', sent)) if len(w.strip('.,')) > 1]
                if len(ws) >= 3 and sum(w[:max(2, len(w) - 1)] in seen or bool(re.match(r'\d', w)) and re.match(r'\d[\d.]*', w).group(0) in seen for w in ws) * 2 < len(ws) and not (GREET.match(sent) or BYE.search(sent) or HELLO.match(sent)):
                    out.append(sent)
    return out


# ---------------------------------------------------------------- 4. 내보내기
def dump_yaml(deck, why, src):
    head = (f'# 초안에서 만든 뼈대 원고 — {os.path.basename(src)}\n'
            '# 각 장 notes 에 원문을 남겼습니다. 제목을 한 줄로 다듬고, 장마다 ==강조== 를 한 곳 고르세요.\n'
            '# 숫자는 원문 그대로입니다. 출처·기준(연도·대상)은 note 나 notes 로 밝혀 주세요.\n'
            '# 표지 who: [발표자 이름, 소속] 과 마무리 lead: 연락처 는 아는 값이 있을 때만 넣으세요.\n')
    class D(yaml.SafeDumper):
        pass
    D.add_multi_representer(str, lambda d, v: d.represent_scalar('tag:yaml.org,2002:str', v, style='|' if '\n' in v else None))
    # 짧은 목록·짝(dict)은 한 줄로, 나머지는 펼쳐서
    def flow_list(d, v):
        flat = all(not isinstance(x, (dict, list)) and '\n' not in str(x) for x in v)
        return d.represent_sequence('tag:yaml.org,2002:seq', v, flow_style=flat)
    def flow_map(d, v):
        flat = len(v) <= 4 and all(not isinstance(x, (dict, list)) and '\n' not in str(x) for x in v.values()) and 'layout' not in v
        return d.represent_mapping('tag:yaml.org,2002:map', v.items(), flow_style=flat)
    D.add_representer(list, flow_list)
    D.add_representer(dict, flow_map)
    body = yaml.dump(deck, Dumper=D, allow_unicode=True, sort_keys=False, width=200)
    # 장마다 어떤 판단으로 고른 레이아웃인지 주석으로
    out, k = [], -1
    for line in body.splitlines():
        if line.startswith('- layout:'):
            k += 1
            if 0 <= k < len(why):
                out.append(f'\n# {k + 1}장 · {why[k]}')
        out.append(line)
    return head + '\n'.join(out) + '\n'


def main():
    ap = argparse.ArgumentParser(description='초안 문서 → 발표 원고(YAML) 뼈대')
    ap.add_argument('src', help='초안 (.md .txt .docx .hwp .hwpx .odt .pptx .xlsx .csv .pdf)')
    ap.add_argument('-o', '--out', help='원고 YAML 저장 경로 (없으면 화면에)')
    ap.add_argument('--theme', default=None)
    ap.add_argument('--tailor', action='store_true', help='초안의 성격·분량을 진단해 맞춤 템플릿(<원고>.template.yaml)을 만들고 원고가 그것을 쓰게 함 (scripts/tailor.py)')
    ap.add_argument('--outline', action='store_true', help='원고 대신 구조(어느 내용 → 어느 장)만 보기')
    a = ap.parse_args()
    a.theme_given = a.theme is not None
    a.theme = a.theme or 'stage'
    if yaml is None:
        sys.exit('pyyaml 이 필요합니다: pip install pyyaml')
    media = os.path.splitext(os.path.abspath(a.out))[0] + '-그림' if a.out else None
    blocks = read_any(a.src, media)
    if not blocks:
        sys.exit('글을 찾지 못했습니다')
    here, there = os.path.dirname(os.path.abspath(a.src)), os.path.dirname(os.path.abspath(a.out or 'x'))
    blocks = [('img', 0, (b[2][0], b[2][1] if re.match(r'https?:', b[2][1]) else os.path.relpath(os.path.join(here, b[2][1]), there))) if b[0] == 'img' else b for b in blocks]
    tpl = None
    if a.tailor:
        import tailor
        prof = tailor.profile(blocks)
        tpl = tailor.check_template(tailor.make_template(prof, a.theme if a.theme_given else None))
        print(tailor.report(prof, tpl), file=sys.stderr)
        a.theme = tpl['base']
    deck, why = make_deck(blocks, a.theme, a.src)
    if tpl:
        tpath = os.path.splitext(a.out)[0] + '.template.yaml' if a.out else None
        if tpath:
            os.makedirs(os.path.dirname(os.path.abspath(tpath)), exist_ok=True)
            with open(tpath, 'w', encoding='utf-8') as f:
                f.write(tailor.dump(tpl, a.src))
            deck = dict([('title', deck['title']), ('template', os.path.basename(tpath))] + [(k, v) for k, v in deck.items() if k != 'title'])
            print(f'맞춤 템플릿: {tpath}', file=sys.stderr)
    if a.outline:
        for k, (s, w) in enumerate(zip(deck['slides'], why), 1):
            t = str(s.get('title') or s.get('text') or '').replace('\n', ' ')
            print(f'{k:>2}. {s["layout"]:<12} {t[:40]:<42} ← {w}')
        return
    text = dump_yaml(deck, why, a.src)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(text)
        print(f'뼈대 원고: {a.out} — {len(deck["slides"])}장 (레이아웃: ' + ', '.join(sorted({s["layout"] for s in deck["slides"]})) + ')')
        gone = unseen(blocks, deck)
        if gone:
            print(f'화면에 안 나온 문장 {len(gone)}개 (발표자 노트에는 있음) — 꼭 보여야 하면 장에 넣으세요:')
            for t in gone[:6]:
                print(f'  · {clip(t, 60)}')
    else:
        sys.stdout.write(text)


if __name__ == '__main__':
    main()
