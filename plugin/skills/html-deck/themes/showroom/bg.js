/* 쇼룸: 밝은 전시실에 작품이 하나씩 놓여 간다.
   - 오프닝: 멀리서 다가오며 첫 작품이 솟음
   - 장마다 다른 카메라 구도, 장이 나아갈수록 받침대에 조형물이 솟고 조명이 켜짐. 마지막 장은 전시실 전체
   - 장 바꿈: 가는 동안 받침이 잠깐 걷혀 굴러가는 공과 장면이 드러남. 카드는 벽에 거는 판처럼 위 모서리를 축으로 내려옴 */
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
      /* 가는 동안에는 받침이 잠깐 걷혀 굴러가는 공과 솟는 작품이 드러나고, 공이 서면 다시 덮인다 */
      const h = document.documentElement; clearTimeout(this._t); if (instant) { h.classList.remove('sr-move'); return 0; }
      h.classList.add('sr-move'); this._t = setTimeout(() => h.classList.remove('sr-move'), 1250);
      return 1.15;
    },
  };
})();
