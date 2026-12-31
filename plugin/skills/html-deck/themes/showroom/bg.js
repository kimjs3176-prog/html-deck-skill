/* 쇼룸: 밝은 전시실의 긴 벽을 따라 걸으며 받침대 위 조형물을 하나씩 본다.
   - 오프닝: 멀리서 방 안으로 걸어 들어옴
   - 표지·구분·질문·마무리: 받침대 앞에 서서 조형물을 화면 오른쪽에 크게. 내용 장: 물러서서 방을 넓게 보고, 옅은 막 한 장이 글을 받침
   - 장 바꿈: 걷는 쪽으로 글도 밀려 나가고 들어옴. 카드는 벽에 거는 판처럼 위 모서리를 축으로 내려옴 */
(function () {
  const WIDE = { cover: 1, section: 1, ending: 1, question: 1, big: 1, quote: 1, statement: 1 };
  window.DeckBG = {
    init() { if (document.documentElement.classList.contains('flat') || !window.showroomWorld) { const c = document.getElementById('sr3d'); if (c) c.style.display = 'none'; } },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      if (window.showroomWorld) showroomWorld.enter(MO.long);
      return gsap.timeline().call(done, null, 1.1);
    },
    anims(A) {
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, rotationX: -64, transformPerspective: 1400, transformOrigin: '50% 0%' }, { autoAlpha: 1, rotationX: 0, duration: MO.slow, ease: MO.settle }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 26, rotation: -1.5 }, { autoAlpha: 1, y: 0, rotation: 0, duration: MO.base, ease: MO.settle }, t);
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, x: -90 * dir, duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, x: 90 * dir }, { autoAlpha: 1, x: 0, duration: MO.base, ease: MO.enter, clearProps: 'transform' }, tin);
    },
    go(i, N, dir, instant) {
      const s = document.querySelectorAll('.slide')[i], lay = s ? s.dataset.layout : '';
      if (window.showroomWorld) showroomWorld.go(i, N, { wide: !!WIDE[lay], instant });
      /* 가는 동안에는 글을 받치던 막이 잠깐 걷혀 굴러가는 공과 방이 드러나고, 공이 서면 다시 덮인다 */
      const h = document.documentElement; clearTimeout(this._t); if (instant) { h.classList.remove('sr-move'); return 0; }
      h.classList.add('sr-move'); this._t = setTimeout(() => h.classList.remove('sr-move'), 1250);
      return 1.15;
    },
  };
})();
