/* 색의 방(3D): 장마다 방 하나. 넘기면 카메라가 아치문을 지나 옆방으로, 멀리 건너뛰면 부드럽게 바뀐다.
   표지는 하늘에서 내려오며 시작하고, 마무리(ending) 장은 집 전체를 내려다본다.
   마우스: 물결과 공이 반응하고, 빈 곳을 끌면 둘러본다. 카메라는 도착하면 가만히 서 있는다.
   WebGL 이 없거나 ?flat 이면 방 색의 평면 배경만 남는다. */
(function () {
  const WIDE = { cover: 1, ending: 1, section: 1, big: 1, question: 1, quote: 1, statement: 1, spotlight: 1 };
  let kinds = [];
  const F = () => window.spacesWorld;
  window.DeckBG = {
    heavy: true,
    init({ slides }) {
      kinds = Array.from(slides || document.querySelectorAll('.slide')).map(s => s.dataset.layout || '');
      (slides ? Array.from(slides) : [...document.querySelectorAll('.slide')]).forEach((s, i) => { s.dataset.room = i % 6; });      /* 방마다 글과 카드의 색 한 벌 */
      if (!F()) { document.getElementById('sp3d').style.display = 'none'; return; }
      const st = document.getElementById('stage') || document.body, k = () => st.getBoundingClientRect().width || innerWidth;
      let at = null, far = 0;
      addEventListener('pointerdown', e => {
        if (e.pointerType !== 'mouse' || e.button || e.target.closest('a,button,input,video,iframe,#menu,.bld,.cshot,[contenteditable]')) return;
        if (window.DECK && DECK.hover === 'off') return;
        at = [e.clientX, e.clientY]; far = 0;
      });
      addEventListener('pointermove', e => {
        if (!at) return;
        const dx = e.clientX - at[0], dy = e.clientY - at[1]; far += Math.hypot(dx, dy); at = [e.clientX, e.clientY];
        if (far > 8) { document.documentElement.classList.add('sp-drag'); F().look(dx / k(), dy / k()); }
      });
      const up = () => { at = null; document.documentElement.classList.remove('sp-drag'); };
      addEventListener('pointerup', up); addEventListener('pointercancel', up);
      addEventListener('click', e => { if (far > 8) { e.stopImmediatePropagation(); e.preventDefault(); } far = 0; }, true);
      document.addEventListener('pointerleave', () => F().rest());
    },
    go(i, n, dir, instant) {
      const k = kinds[i], room = i % 6, h = document.documentElement;
      h.dataset.room = room; if (!F()) return 0;
      F().pause(k === 'org'); F().go(i, { wide: !!WIDE[k], air: k === 'ending', instant });
      return instant ? 0 : 1.2;      /* 문을 지날 즈음 글이 나온다 */
    },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      if (F()) F().intro(4.6);
      return gsap.delayedCall(2.2, done);
    },
    anims(A) {
      /* 카드·숫자: 앞에서 날아와 제자리에 섬 */
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 60, scale: 1.12 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.slow, ease: MO.settle }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 26, scale: .8 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.base, ease: MO.settle }, t);
    },
    pointer(x, y) { if (F()) F().pointer(x, y); },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, scale: dir > 0 ? 1.14 : .9, duration: MO.quick, ease: MO.exit, clearProps: 'transform' }, 0);
      T.fromTo(inn, { autoAlpha: 0, scale: dir > 0 ? .93 : 1.07 }, { autoAlpha: 1, scale: 1, duration: MO.base, ease: MO.settle, clearProps: 'transform' }, tin);
    },
  };
})();
