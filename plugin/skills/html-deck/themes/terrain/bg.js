/* 산과 호수(3D): 장 i → 진행도 p=i/(N-1). 물과 구름이 흐르고 카메라가 호수에서 폭포와 능선으로 날아가며 하루가 새벽에서 밤으로 흐른다.
   마우스: 움직이면 물결·숲·새떼·빛 알갱이가 반응하고, 빈 곳을 끌면 둘러본다(놓은 뒤의 클릭은 장을 넘기지 않음).
   WebGL 이 없거나 ?flat 이면 CSS 노을 하늘만 남는다. */
(function () {
  const WIDE = { cover: 1, ending: 1, section: 1, big: 1, question: 1, quote: 1, statement: 1, spotlight: 1 };
  let kinds = [];
  const F = () => window.terrainWorld;
  window.DeckBG = {
    heavy: true,
    init({ slides }) {
      kinds = Array.from(slides || document.querySelectorAll('.slide')).map(s => s.dataset.layout || '');
      if (!F()) { document.getElementById('tr3d').style.display = 'none'; return; }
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
        if (far > 8) { document.documentElement.classList.add('tr-drag'); F().look(dx / k(), dy / k()); }
      });
      const up = () => { at = null; document.documentElement.classList.remove('tr-drag'); };
      addEventListener('pointerup', up); addEventListener('pointercancel', up);
      addEventListener('click', e => { if (far > 8) { e.stopImmediatePropagation(); e.preventDefault(); } far = 0; }, true);
      document.addEventListener('pointerleave', () => F().rest());
    },
    go(i, n, dir, instant) {
      if (F()) { F().go(n > 1 ? i / (n - 1) : 0, !!WIDE[kinds[i]], instant, n); F().pause(kinds[i] === 'org'); }
      return instant ? 0 : .6;
    },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      if (F()) F().intro(2.4);
      return gsap.delayedCall(1, done);
    },
    anims(A) {
      /* 카드·숫자: 안개가 걷히듯 아래에서 떠오름 */
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 70, scale: .97 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.slow, ease: MO.settle }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 26, scale: .8 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.base, ease: MO.settle }, t);
    },
    pointer(x, y) { if (F()) F().pointer(x, y); },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, y: 34 * dir, duration: MO.quick, ease: MO.exit, clearProps: 'transform' }, 0);
      T.fromTo(inn, { autoAlpha: 0, y: -30 * dir }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.settle, clearProps: 'transform' }, tin);
    },
  };
})();
