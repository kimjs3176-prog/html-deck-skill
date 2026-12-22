"""원고(YAML) 읽기 — 글자를 쓴 그대로 지킨다.

보통의 YAML 읽기는 10:30 을 630 으로, 3.10 을 3.1 로, +15 를 15 로, 010 을 8 로 바꾼다.
화면에 나오는 글이 바뀌면 안 되므로 숫자는 쓴 모양을 함께 들고 다니고, 시각은 글자로 읽는다.
한 줄 묶음 {title: 시작할까요?, value: 1,250} 의 물음표와 쉼표, '우리의 #1 목표' 의 # 도 글로 읽는다.
"""
import re

import yaml


class DeckYamlError(ValueError):
    pass


class Int(int):
    raw = ''

    def __str__(self):
        return self.raw

    def __format__(self, spec):
        return format(int(self), spec) if spec else self.raw


class Float(float):
    raw = ''

    def __str__(self):
        return self.raw

    def __format__(self, spec):
        return format(float(self), spec) if spec else self.raw


END = '\0 \t\r\n\x85\u2028\u2029'


class Loader(yaml.SafeLoader):
    warn = None
    text = ''

    def _remark(self):
        """'#' 뒤가 빈칸이면 설명, 붙어 있으면('#1' '#해시태그') 글."""
        return self.peek() == '#' and self.peek(1) in END + '#'

    def _hash_text(self):
        """'accent: #FF7A00' · 'title: #1 전략' 처럼 값이 '#' 로 시작하는 자리인가."""
        line = self.text[:self.index].rsplit('\n', 1)[-1]
        return self.peek() == '#' and not self._remark() and bool(re.search(r'(?::|^\s*-|[\[,])\s*$', line)) and line.endswith((' ', '[', ','))

    def scan_to_next_token(self):
        while self.peek() == ' ':
            self.forward()
        if not self._hash_text():
            super().scan_to_next_token()

    def check_plain(self):
        return self._hash_text() or super().check_plain()

    def scan_plain(self):
        """PyYAML 의 것과 같되 { } 안의 '?' 와 낱말 앞의 '#' 을 글로 둔다."""
        chunks, spaces, indent = [], [], self.indent + 1
        start = end = self.get_mark()
        while not self._remark():
            n = 0
            while True:
                ch = self.peek(n)
                if ch in END or ch == ':' and self.peek(n + 1) in END + (',[]{}' if self.flow_level else '') or self.flow_level and ch in ',[]{}':
                    break
                n += 1
            if not n:
                break
            self.allow_simple_key = False
            chunks += spaces + [self.prefix(n)]
            self.forward(n)
            end = self.get_mark()
            spaces = self.scan_plain_spaces(indent, start)
            if not spaces or not self.flow_level and self.column < indent or self.peek() == '#' and '\n' in self.text[end.index:self.index]:      # 줄 앞의 '#' 은 늘 설명
                break
        return yaml.ScalarToken(''.join(chunks), True, start, end)


def _rejoin(loader, node):
    """{value: 1,250, title: 물, 흙} 에서 쉼표 때문에 떨어져 나간 조각을 앞 값에 다시 붙인다."""
    out = []
    for k, v in node.value:
        bare = isinstance(k, yaml.ScalarNode) and k.style is None and isinstance(v, yaml.ScalarNode) and v.value == '' and v.style is None \
            and not loader.text[k.end_mark.index:].lstrip().startswith(':')
        if bare and out and isinstance(out[-1][1], yaml.ScalarNode) and out[-1][1].style is None and out[-1][1].value != '':
            k0, v0 = out[-1]
            t = re.sub(r'\s+', ' ', loader.text[v0.start_mark.index:k.end_mark.index])
            out[-1] = (k0, yaml.ScalarNode('tag:yaml.org,2002:str', t, v0.start_mark, k.end_mark))
        else:
            out.append((k, v))
    node.value = out


def _num(loader, node):
    raw = loader.construct_scalar(node)
    if ':' in raw:                                 # 10:30 · 1:20:05
        return raw
    t = raw.replace('_', '')
    try:
        if re.fullmatch(r'[-+]?\d+', t):
            out = Int(t)
        elif re.fullmatch(r'[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?', t):
            out = Float(t)
        else:                                      # 0x1F · .inf 처럼 원고에 쓸 일이 없는 수
            return raw
    except ValueError:
        return raw
    out.raw = raw
    return out


def _map(loader, node, deep=False):
    if node.flow_style:
        _rejoin(loader, node)
    seen = {}
    for k, _ in node.value:
        name = getattr(k, 'value', None)
        if isinstance(name, str) and name != '<<':
            if name in seen and loader.warn:
                loader.warn(f'원고 {k.start_mark.line + 1}줄: "{name}" 칸을 두 번 썼습니다({seen[name]}줄에도 있음). 뒤에 쓴 것만 나옵니다')
            seen[name] = k.start_mark.line + 1
    out = {}
    yield out
    loader.flatten_mapping(node)
    out.update(loader.construct_mapping(node, deep))


Loader.add_constructor('tag:yaml.org,2002:int', _num)
Loader.add_constructor('tag:yaml.org,2002:float', _num)
Loader.add_constructor('tag:yaml.org,2002:map', _map)


def _why(e, text):
    mark = getattr(e, 'problem_mark', None) or getattr(e, 'context_mark', None)
    if not mark:
        return f'원고를 읽지 못했습니다: {e}'
    lines = text.split('\n')
    n = min(mark.line, len(lines) - 1)
    line, said = lines[n], str(getattr(e, 'problem', '') or '')
    if 'mapping values' in said:
        hint = '글 안에 "콜론+빈칸"이 있으면 글 전체를 따옴표로 감싸세요. 예: title: "제목: 부제"'
    elif '\\t' in said or '\t' in line[:len(line) - len(line.lstrip())]:
        hint = '들여쓰기에 탭이 있습니다. 빈칸으로 바꾸세요'
    elif re.search(r'(:|-)\s+[*&%@`!|>]', line):
        hint = '값이 * & % @ ` ! 로 시작하면 따옴표로 감싸세요. 예: text: "**굵게** 쓴 글"'
    elif 'quoted scalar' in said + str(getattr(e, 'context', '') or '') or line.count('"') % 2 or re.search(r'(:|-)\s+"[^"]*"\s*\S', line):
        hint = '따옴표의 짝을 확인하세요. 따옴표로 시작하는 글은 바깥을 작은따옴표로 감싸세요. 예: text: \'"인용" 뒤의 글\''
    else:
        hint = '들여쓰기와 "- ", "칸: 값" 모양을 확인하세요'
    return f'원고 {n + 1}줄을 읽지 못했습니다: {line.strip()[:70]}\n  → {hint}'


def load(text, warn=None):
    """원고 글 → 묶음. 읽지 못하면 줄 번호와 고치는 법을 담은 DeckYamlError."""
    loader = None
    try:
        loader = Loader(text)
        loader.warn, loader.text = warn, text
        return loader.get_single_data()
    except yaml.YAMLError as e:
        raise DeckYamlError(_why(e, text)) from None
    finally:
        if loader:
            loader.dispose()
