/* 종이 조형: 겹겹이 오린 색종이 풍경이 발표와 함께 펼쳐진다.
   - 오프닝: 종이 풍경이 아래에서 올라와 자리를 잡음
   - 장마다 다른 카메라 구도(정면·비껴서·가까이·멀리). 장이 나아갈수록 앞쪽 풍경이 솟아오르고 빛이 아침에서 저녁으로
   - 내용 장은 올려다봐 하늘(빈 종이)을 넓게 쓴다. 장 바꿈: 가는 동안 받침이 잠깐 걷힘. 카드는 접혀 있던 종이가 위 모서리를 축으로 펴짐 */
(function () {
  const WIDE = { cover: 1, section: 1, ending: 1, question: 1, big: 1, quote: 1, statement: 1 };
  window.DeckBG = {
    init() { if (document.documentElement.classList.contains('flat') || !window.paperWorld) { const c = document.getElementById('pp3d'); if (c) c.style.display = 'none'; } },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      if (window.paperWorld) paperWorld.rise(MO.long);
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
      if (window.paperWorld) paperWorld.go(i, N, { wide: !!WIDE[lay], instant });
      const h = document.documentElement; clearTimeout(this._t); if (instant) { h.classList.remove('pp-move'); return 0; }
      h.classList.add('pp-move'); this._t = setTimeout(() => h.classList.remove('pp-move'), 1250);
      return 1.1;
    },
  };
})();
