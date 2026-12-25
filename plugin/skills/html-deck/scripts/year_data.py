"""연도별 실적판의 원고와 표 자동 변환에 공통으로 쓰는 입력 규칙."""
import re

YEAR = re.compile(r"(?:((?:19|20)[0-9]{2})|['’]([0-9]{2}))\s*년?")
NUMBER = r'(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)'
CELL = re.compile(NUMBER + r'(?:\.[0-9]+)?%?')
VALUE = re.compile(r'[+-]?(?:' + NUMBER + r'(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?')
EMPTY = ('', '-', '–', '—')


def valid_years(years):
    """표시 순서를 바꾸지 않는다. '24와 ’24는 모두 2024년으로 비교한다."""
    if not isinstance(years, list) or not 3 <= len(years) <= 8:
        return False
    previous = 0
    for y in years:
        match = YEAR.fullmatch(str(y).strip())
        if not match:
            return False
        year = int(match[1] or '20' + match[2])
        if year <= previous:
            return False
        previous = year
    return True
