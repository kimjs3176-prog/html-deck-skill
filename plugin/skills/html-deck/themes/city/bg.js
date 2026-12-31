/* 미니어처 도시: 손바닥만 한 도시를 위에서 내려다보며 큰길을 따라 동네를 하나씩 지난다.
   - 오프닝: 높은 곳에서 도시로 내려옴
   - 표지·구분·질문·마무리: 동네 가까이 내려가 건물을 화면 오른쪽에 크게. 내용 장: 높이 올라 도시를 넓게 보고, 옅은 막 한 장이 글을 받침
   - 장 바꿈: 전차가 큰길을 달려 다음 동네로 가고 카메라가 뒤따름. 가는 동안 막이 잠깐 걷힘. 카드는 간판처럼 위 모서리를 축으로 내려옴 */
(function () {
  const WIDE = { cover: 1, section: 1, ending: 1, question: 1, big: 1, quote: 1, statement: 1 };
  window.DeckBG = {
    init() { if (document.documentElement.classList.contains('flat') || !window.cityWorld) { const c = document.getElementById('ct3d'); if (c) c.style.display = 'none'; } },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      if (window.cityWorld) cityWorld.enter(MO.long);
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
      if (window.cityWorld) cityWorld.go(i, N, { wide: !!WIDE[lay], instant });
      /* 가는 동안에는 글을 받치던 막이 잠깐 걷혀 달리는 전차와 도시가 드러나고, 전차가 서면 다시 덮인다 */
      const h = document.documentElement; clearTimeout(this._t); if (instant) { h.classList.remove('ct-move'); return 0; }
      h.classList.add('ct-move'); this._t = setTimeout(() => h.classList.remove('ct-move'), 1250);
      return 1.15;
    },
  };
})();
