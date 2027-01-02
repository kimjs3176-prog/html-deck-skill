/* 먹과 물: 한지 위의 수묵 산수가 발표와 함께 그려진다.
   - 오프닝: 빈 종이에 떨어진 먹 한 방울이 번져 화면을 덮고, 가운데부터 옅어지며 산수가 드러남
   - 장마다 다른 카메라 구도. 장이 나아갈수록 산이 한 겹씩 그려지고 배와 새가 나타남. 마지막 장에 해가 뜸
   - 내용 장은 올려다봐 여백을 넓히고 먹을 옅게(막으로 덮지 않음). 글은 먹이 스미듯 천천히 나타나고, 카드는 종이를 내려놓듯 */
(function () {
  const WIDE = { cover: 1, section: 1, ending: 1, question: 1 };      // 글 자리를 종이빛으로 받치는 장만 산을 짙게. 인용·큰 숫자 장은 내용 장처럼 여백 위에
  window.DeckBG = {
    init() { if (document.documentElement.classList.contains('flat') || !window.inkWorld) { const c = document.getElementById('ik3d'); if (c) c.style.display = 'none'; } },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      if (!window.inkWorld) return gsap.timeline().call(done, null, .4);
      inkWorld.enter(3.6);
      return gsap.timeline().call(done, null, 2.3);      /* 산수가 드러날 즈음 글이 뒤따른다 */
    },
    anims(A) {
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: -22, scale: 1.03 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.slow, ease: MO.settle }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: .6 }, { autoAlpha: 1, scale: 1, duration: MO.base, ease: MO.settle }, t);
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, scale: 1.015, x: -24 * dir, duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, scale: .985, x: 24 * dir }, { autoAlpha: 1, scale: 1, x: 0, duration: MO.slow, ease: MO.enter, clearProps: 'transform' }, tin);
    },
    go(i, N, dir, instant) {
      const s = document.querySelectorAll('.slide')[i], lay = s ? s.dataset.layout : '';
      if (window.inkWorld) inkWorld.go(i, N, { wide: !!WIDE[lay], instant });
      return instant ? 0 : 1;
    },
  };
})();
