"""벤토·작업 목록·전체 사진 (브라우저 없이)"""
import os
import re
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), '..', 'plugin', 'skills', 'html-deck')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build  # noqa: E402

PIC = os.path.join(os.path.abspath(ROOT), 'examples', 'assets', 'photo_1.jpg')


def make(body, tmp_path, warn=lambda m: None):
    p = tmp_path / 'd.yaml'
    p.write_text('slides:\n  - ' + body + '\n', encoding='utf-8')
    return open(build.build(str(p), str(tmp_path / 'd.html'), 'classic', warn=warn)[0], encoding='utf-8').read()


@pytest.mark.parametrize('n', build.BENTO)
def test_every_bento_plan_fills_the_grid(n):
    spots = build.BENTO[n]
    cells = [(x, y) for cx, cy, w, h in spots for x in range(cx, cx + w) for y in range(cy, cy + h)]
    rows = max(y for _, y in cells)
    assert len(spots) == n and sorted(cells) == sorted((x, y) for x in range(1, 5) for y in range(1, rows + 1))


def test_bento_keeps_every_tile_and_seats_long_ones_wide():
    it = [{'title': '첫째'}, {'title': '짧음'}, {'title': '사진', 'src': 'a.jpg'}, {'title': '작음'}]
    got = build.bento_order(it, build.BENTO[4])
    assert [x['title'] for x in got] == ['첫째', '사진', '짧음', '작음']
    it[3]['size'] = 'big'
    assert build.bento_order(it, build.BENTO[4])[0]['title'] == '작음'


def test_bento_kinds_and_errors(tmp_path):
    h = make('{layout: bento, title: t, items: [{value: 42, unit: 명, title: 참여}, 접수: 하루 평균 9건, {quote: 좋아요, cite: 이용자}, {title: 할 일, points: [가, 나]}]}', tmp_path)
    assert h.count('card deck tile') == 4 and 'data-to="42.0"' in h and 'data-to="9.0"' in h and '하루 평균' in h and '<blockquote>' in h
    chart = 'chart: {type: bar, labels: [a, b], series: [{name: s, data: [1, 2]}]}'
    assert 'tile plot big' in make('{layout: bento, items: [가, 나, {title: 그림, ' + chart + '}]}', tmp_path)
    for bad, why in (('items: [가, 나]', '3~7개'), ('items: [{title: 가, size: huge}, 나, 다]', 'size'), ('items: [{title: 가, size: big}, {title: 나, ' + chart + '}, 다]', '큰 칸에만')):
        with pytest.raises(build.DeckError, match=why):
            make('{layout: bento, ' + bad + '}', tmp_path)


def test_works_shows_the_marked_picture_first(tmp_path):
    h = make(f'{{layout: works, items: [{{when: 2026, title: 가, src: "{PIC}"}}, {{when: 2025, title: 나, src: "{PIC}", hot: true}}, 2024: 다]}}', tmp_path)
    assert re.findall(r'class="ws( on)?" data-k="(\d)"', h) == [('', '0'), (' on', '1')]
    assert '>2024</span>' in h and '<h3>다</h3>' in h
    assert '<div class="wshots"' not in make('{layout: works, items: [가, 나]}', tmp_path)


def test_full_photo_only_where_words_are_few(tmp_path):
    h = make(f'{{layout: big, title: 한 문장, photo: "{PIC}"}}', tmp_path)
    assert 'L-big on-pic"' in h and '<div class="backpic"' in h
    got = []
    h = make(f'{{layout: table, title: t, columns: [a, b], rows: [[1, 2]], photo: "{PIC}"}}', tmp_path, got.append)
    assert '<div class="backpic"' not in h and any('"photo"' in m for m in got)
    h = make('{layout: big, title: 한 문장, photo: 없음.jpg}', tmp_path, got.append)
    assert 'L-big on-pic' not in h and any('없음.jpg' in m for m in got)


def test_case_reads_short_facts_and_needs_both_pictures(tmp_path):
    h = make(f'{{layout: case, title: t, before: "{PIC}", after: "{PIC}", labels: [2024년], facts: {{기간: 2026, 역할: 설계}}, stats: [참여: 1200명], items: [{{title: 문제, text: 글}}]}}', tmp_path)
    assert '<dt>역할</dt><dd>설계</dd>' in h and 'data-to="1200.0"' in h and '<p>참여</p>' in h
    assert '<span class="bl">2024년</span><span class="al">후</span>' in h
    for bad, why in ((f'before: "{PIC}", items: [가]', '둘 다'), ('items: [가]', 'src'), (f'src: "{PIC}"', 'stats')):
        with pytest.raises(build.DeckError, match=why):
            make('{layout: case, title: t, ' + bad + '}', tmp_path)


def test_wide_title_only_where_the_theme_leaves_room(tmp_path):
    got = []
    assert 'L-big wide"' in make('{layout: big, title: 한 문장, wide: true}', tmp_path, got.append) and not got
    assert 'L-cover"' in make('{layout: cover, title: 표지, wide: true}', tmp_path, got.append) and 'poster' in got[0]
    assert 'L-cover on-pic wide"' in make(f'{{layout: cover, title: 표지, wide: true, photo: "{PIC}"}}', tmp_path)


def test_film_takes_three_to_eight(tmp_path):
    many = ', '.join([f'{{src: "{PIC}"}}'] * 5)
    assert '<div class="reel" style="--n:5">' in make(f'{{layout: photos, title: t, film: true, photos: [{many}]}}', tmp_path)
    with pytest.raises(build.DeckError, match='film: true'):
        make(f'{{layout: photos, title: t, photos: [{many}]}}', tmp_path)


def test_wall_needs_a_picture_for_every_work(tmp_path):
    row = f'{{title: 가, when: 2025, src: "{PIC}"}}'
    h = make(f'{{layout: works, wall: true, items: [{", ".join([row] * 5)}]}}', tmp_path)
    assert re.findall(r'class="wl" style="grid-column:span (\d)"', h) == ['6', '6', '4', '4', '4']
    for items, why in ((f'{row}, {row}', '3~8'), (f'{row}, {row}, {{title: 나}}', 'src')):
        with pytest.raises(build.DeckError, match=why):
            make(f'{{layout: works, wall: true, items: [{items}]}}', tmp_path)


def test_statement_joins_label_and_text_and_limits_length(tmp_path):
    h = make('{layout: statement, label: 하는 일, text: "길을 ==냅니다==", facts: [시작: 2019년, {label: 사람, text: 열둘}]}', tmp_path)
    assert '<span class="lab">하는 일</span> 길을' in h and 'class="stmt l"' in h and '<span>시작</span><b>2019년</b>' in h and 'data-title="하는 일"' in h
    for body, why in (('{layout: statement, label: 가}', 'text'), (f'{{layout: statement, text: {"가" * 191}}}', '190자')):
        with pytest.raises(build.DeckError, match=why):
            make(body, tmp_path)


def test_roster_shrinks_names_to_fit(tmp_path):
    def px(n):
        h = make(f'{{layout: roster, title: t, unit: 곳, groups: [{{name: 가, items: [{", ".join(["시립 도서관"] * n)}]}}, 나: [x, y]]}}', tmp_path)
        assert h.count('data-gap="0.03"') == n + 2 and f'<em>{n}곳</em>' in h
        return int(re.search(r'--px:(\d+)px', h).group(1))
    assert px(3) == 58 > px(44) >= 27
    with pytest.raises(build.DeckError, match='48개'):
        px(60)


def test_two_tone_title_and_loose_photos(tmp_path):
    ps = lambda n: ', '.join([f'{{src: "{PIC}", caption: 가}}'] * n)   # noqa: E731
    h = make(f'{{layout: photos, spread: true, title: 이름, tail: 뜻, text: 글, photos: [{ps(3)}]}}', tmp_path)
    assert '이름<br><span class="ttl2">뜻</span></h2>' in h and h.count('<figure style="grid-column') == 3 and 'class="ltx"' in h
    for body, why in ((f'photos: [{ps(5)}]', '2~4장'), (f'text: {"가" * 91}, photos: [{ps(2)}]', '90자')):
        with pytest.raises(build.DeckError, match=why):
            make(f'{{layout: photos, spread: true, title: t, {body}}}', tmp_path)


def test_new_layout_classes_do_not_restyle_the_rings():
    css = open(os.path.join(ROOT, 'engine', 'deck.src.css'), encoding='utf-8').read()
    assert not re.search(r'^\.rg \{[^}]*grid-template-columns: 300px', css, re.M) and '.rog {' in css
