"""scripts/facts.py: 장에 쓴 숫자를 원문과 맞춰 본다."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'plugin', 'skills', 'html-deck', 'scripts'))
import facts  # noqa: E402

SRC = '전체 시장은 4조 2,000억원이다.\n사업비 850백만원, 만족도 72.5%로 12곳에서 38팀을 뽑았다.\n구분 | 예산(백만원)\n인건비 | 1,250'


@pytest.mark.parametrize('v,u,want', [('4조 2,000억', '원', 4200000000000), ('850', '백만원', 850000000), ('8.5억', '원', 850000000), ('5천만', '원', 50000000), ('3억 5천만', '원', 350000000), ('9,900', '원', 9900), ('38', '팀', None)])
def test_won(v, u, want):
    assert facts.won(v, u) == want


@pytest.mark.parametrize('slide,bad', [
    ({'items': [{'value': '4조 2,000억', 'unit': '원', 'label': '시장'}]}, []),
    ({'items': [{'value': '2,000억', 'unit': '원', 'label': '시장'}]}, ['2,000억원']),      # 앞자리를 빠뜨림
    ({'title': '사업비 8.5억원'}, []),                                                       # 같은 돈
    ({'title': '사업비 ==850억원=='}, ['850억원']),                                          # 단위를 잘못 옮김
    ({'title': '만족도 75.2%'}, ['75.2%']),
    ({'title': '38개 팀'}, ['38개']),                                                        # 팀 → 개
    ({'chart': {'labels': ['인건비'], 'unit': '백만원', 'series': [{'data': [1250]}]}}, []),
    ({'chart': {'labels': ['인건비'], 'unit': '백만원', 'series': [{'data': [1520]}]}}, ['1520']),
    ({'title': '3단계로 추진', 'notes': '메모의 999명은 보지 않음'}, []),
])
def test_compare(slide, bad):
    assert [n for _, n, _ in facts.compare({'slides': [slide]}, SRC)[0]] == bad


def test_missing_numbers_are_listed():
    lost = facts.compare({'slides': [{'title': '사업비 850백만원'}]}, SRC)[1]
    assert [n for n, _ in lost] == ['4조 2,000억원', '72.5%']
