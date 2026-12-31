/* 미니어처 도시: 해 질 녘의 작은 도시가 발표와 함께 자란다.
   - 오프닝: 어두운 들 위로 다가오며 첫 동네가 솟음
   - 장마다 다른 카메라 구도, 장이 나아갈수록 동네가 하나씩 솟고 불이 켜짐. 마지막 장은 불 켜진 도시 전체
   - 장 바꿈: 가는 동안 어둠이 잠깐 걷혀 장면이 드러남. 글은 위로 솟아 들어오고, 카드는 건물처럼 아래를 축으로 일어섬 */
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
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scaleY: .2, y: 30, transformOrigin: '50% 100%' }, { autoAlpha: 1, scaleY: 1, y: 0, duration: MO.slow, ease: MO.settle }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 26, scale: .8 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.base, ease: 'back.out(1.6)' }, t);
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, y: -60 * dir, duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, y: 80 * dir }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.enter, clearProps: 'transform' }, tin);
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
