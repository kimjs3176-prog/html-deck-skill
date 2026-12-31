/* 종이 조형: 겹겹이 오린 색종이 풍경을 옆으로 따라간다.
   - 오프닝: 종이 풍경이 아래에서 올라와 자리를 잡음
   - 표지·구분·질문·마무리: 카메라가 내려와 언덕을 크게. 내용 장: 위로 올라가 빈 종이를 넓게 쓰고, 그 위에 옅은 종이 한 장을 덮어 글을 받침
   - 장 바꿈: 풍경이 옆으로 가는 쪽으로 글도 밀려 나가고 들어옴. 카드는 접혀 있던 종이가 위 모서리를 축으로 펴짐 */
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
      return instant ? 0 : .9;
    },
  };
})();
