/* 미니멀 럭셔리: 회색 벽과 전등 하나. 그림은 모두 CSS 라 가장 가볍다.
   - 오프닝: 어두운 방에 전등이 두 번 깜박이고 켜지며 벽과 물건이 드러남
   - 표지·구분·질문·마무리: 전등이 오른쪽에 내려와 물건 자리를 비춤. 내용 장: 전등은 위로 올라가고 제목 쪽에 옅은 빛만
   - 장 바꿈: 불빛이 잠깐 낮아졌다가 새 장에서 돌아옴 */
(function () {
  const LAMP = { cover: 1, section: 1, ending: 1, question: 1 };
  const q = s => document.querySelector(s);
  let on = null;
  window.DeckBG = {
    init() { gsap.set('#mn .night', { autoAlpha: 0 }); gsap.set('#mn .lamp,#mn .cone,#mn .pool', { x: 1440 }); },
    anims(A) {
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 14 }, { autoAlpha: 1, y: 0, duration: MO.slow, ease: MO.enter }, t);
      A.up = A.flip;
    },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      return gsap.timeline()
        .set('#mn .night', { autoAlpha: .94 }, 0).set('#mn .cone,#mn .bulb', { autoAlpha: 0 }, 0)
        .to('#mn .bulb,#mn .cone', { keyframes: [{ autoAlpha: .7, duration: .06 }, { autoAlpha: .05, duration: .12 }, { autoAlpha: .9, duration: .06 }, { autoAlpha: .3, duration: .12 }, { autoAlpha: 1, duration: MO.fast }], ease: 'none' }, .35)
        .to('#mn .night', { autoAlpha: 0, duration: MO.long, ease: MO.soft }, .72)
        .call(done, null, 1.25);
    },
    /* 불이 잠깐 낮아지는 사이에 글이 바뀐다 */
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, duration: MO.quick, ease: MO.soft }, 0);
      T.fromTo('#mn .night', { autoAlpha: 0 }, { autoAlpha: .16, duration: MO.quick, ease: MO.soft }, 0);
      T.to('#mn .night', { autoAlpha: 0, duration: MO.base, ease: MO.soft }, tin);
      T.fromTo(inn, { autoAlpha: 0 }, { autoAlpha: 1, duration: MO.fast, ease: MO.soft }, tin);
    },
    go(i, n, dir, instant) {
      const s = document.querySelectorAll('.slide')[i], lay = s ? s.dataset.layout : '';
      const lit = !!LAMP[lay] && !s.classList.contains('on-pic'), d = instant ? 0 : MO.slow;
      if (instant) gsap.set('#mn .night', { autoAlpha: 0 });
      if (lit !== on) {
        gsap.to('#mn .lamp', { y: lit ? 0 : -330, duration: d, ease: MO.move, overwrite: 'auto' });
        gsap.to('#mn .floor', { autoAlpha: lit ? 1 : 0, duration: d, ease: MO.soft, overwrite: 'auto' });
        gsap.to('#mn .cone', { autoAlpha: lit ? 1 : 0, duration: d, ease: MO.soft, overwrite: 'auto' });
        gsap.to('#mn .pool', { x: lit ? 1440 : 520, y: lit ? 0 : -560, opacity: lit ? 1 : .6, duration: d, ease: MO.move, overwrite: 'auto' });
      }
      on = lit;
      return instant ? 0 : .3;
    },
  };
})();
