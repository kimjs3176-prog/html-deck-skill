/* 태엽 기계(3D): 장 i → 진행도 p = i/(N-1). 카메라는 한 길을 따라가고 커서에 흔들리지 않는다.
   WebGL 이 없거나 ?flat 이면 CSS 바탕색만 남는다. */
(function () {
  const WIDE = { cover: 1, ending: 1, section: 1, big: 1, question: 1, quote: 1, statement: 1 };
  let kinds = []; const F = () => window.clockworkWorld;
  window.DeckBG = {
    heavy: true,
    init({ slides }) { kinds = Array.from(slides || document.querySelectorAll('.slide')).map(s => s.dataset.layout || ''); if (!F()) { document.getElementById('ck3d').style.display = 'none'; return; } document.addEventListener('pointerleave', () => F().rest()); },
    intro(done) { if (window.DECK && DECK.intro === false) { done(); return null; } if (F()) F().enter(3.2); return gsap.delayedCall(1.2, done); },
    go(i, n, dir, instant) {
      if (F()) { F().go(n > 1 ? i / (n - 1) : 0, !!WIDE[kinds[i]], instant, n); F().pause(kinds[i] === 'org'); }
      /* 나아가는 동안에는 글을 받치던 어둠이 걷혀 장면이 드러난다 */
      const h = document.documentElement; clearTimeout(this._t); if (instant) { h.classList.remove('ck-move'); return 0; }
      h.classList.add('ck-move'); this._t = setTimeout(() => h.classList.remove('ck-move'), 1300); return .9;
    },
    anims(A) {
      /* 카드·숫자: 아래에서 떠오른다 */
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 80, scale: .95 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.slow, ease: MO.settle }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 34, scale: .7 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.base, ease: MO.settle }, t);
    },
    pointer(x, y) { if (F()) F().pointer(x, y); },
    /* 앞 장은 위로 비켜나고 다음 장이 올라온다 */
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, y: -60 * dir, duration: MO.quick, ease: MO.exit, clearProps: 'transform' }, 0);
      T.fromTo(inn, { autoAlpha: 0, y: 60 * dir }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.settle, clearProps: 'transform' }, tin);
    },
  };
})();
