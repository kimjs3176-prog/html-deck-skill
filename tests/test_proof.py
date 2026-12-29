"""한글 글 점검(proof.py): 틀린 것은 알리고, 맞는 글은 건드리지 않는다"""
import glob
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402
import deckyaml  # noqa: E402
import proof  # noqa: E402


@pytest.mark.parametrize('bad, good', [
    ('이제 안되요', '안돼요'), ('성과가 됬다', '됐다'), ('몇일 걸림', '며칠'), ('제가 할께요', '할게요'), ('핵심 역활', '역할'), ('메세지 전달', '메시지'),
    ('컨텐츠 제작', '콘텐츠'), ('파트너쉽', '파트너십'), ('워크샵 운영', '워크숍'), ('타겟 고객', '타깃'), ('자료 없슴', '없음'), ('잘 보여지는 화면', '보이는'),
])
def test_misspelling_is_named_with_its_fix(bad, good):
    assert any(good in b for _, b in proof.spelling(bad)), proof.spelling(bad)


@pytest.mark.parametrize('t', ['지역활동 지원', '역활성 촉매', '잘 되고 있습니다', '안 되는 이유', '받아들이는 자세', '받아드리겠습니다', '그렇게 돼요', '며칠 뒤', '할게요', '콘텐츠', '잊힌 기술', '있음'])
def test_correct_korean_is_left_alone(t):
    assert proof.spelling(t) == []


def test_note_to_the_writer():
    say = lambda t: proof.check([{'layout': 'statement', 'text': t}])
    for t in ('시장 규모는 출처 확인 후 추가', '(주소를 입력해 주세요)', 'TODO 표 넣기', '추후 작성'):
        assert any('만드는 사람' in w for w in say(t)), t
    for t in ('자료 확인 절차', '신청서를 입력해 주세요', '일정 조정이 필요한 농가', '현장 확인 뒤 설치'):
        assert not say(t), t


def test_mixed_endings():
    L = lambda *a: proof.check([{'layout': 'cards', 'title': '할 일', 'cards': [{'title': '가', 'text': t} for t in a]}])
    assert any('"물을 아낍니다" 만 문장' in w for w in L('설치 하루', '점검 매달', '물을 아낍니다'))
    assert any('~요' in w for w in L('물을 아낍니다', '돈도 아껴요', '품도 줄어요'))
    assert not L('설치 하루', '분기마다', '점검 필요') and not L('물을 아낍니다', '품을 줄입니다', '값을 낮춥니다')
    assert not L('설치 하루', '물을 아낍니다')                      # 둘뿐이면 견줄 것이 없다


def test_same_figure_in_three_separate_places():
    S = [{'layout': 'statement', 'text': t} for t in ('물 38% 절감', '다른 말', '물 38%', '또 다른 말', '결국 38%')]
    assert any('"38%" 가 1·3·5장' in w for w in proof.check(S))
    assert not proof.check(S[:4]) and not proof.check([S[0], S[2], S[4]])          # 이어진 장은 한 곳으로 센다


def test_build_says_it_and_can_be_silenced(tmp_path):
    def said(top='', word='컨텐츠'):
        w, y = [], tmp_path / 'd.yaml'
        y.write_text(f'title: 시험\n{top}slides:\n  - {{layout: statement, text: {word} 제작}}\n', encoding='utf-8')
        build.build(str(y), str(tmp_path / 'd.html'), warn=w.append)
        return w
    assert any(x.startswith('글: 1장 맞춤법') for x in said()) and not said('proof: false\n') and not said(word='콘텐츠')


@pytest.mark.parametrize('f', sorted(glob.glob(os.path.join(ROOT, 'examples', '*.yaml'))), ids=os.path.basename)
def test_our_own_examples_are_clean(f):
    with open(f, encoding='utf-8') as h:
        assert proof.check(deckyaml.load(h.read(), print)['slides']) == []
