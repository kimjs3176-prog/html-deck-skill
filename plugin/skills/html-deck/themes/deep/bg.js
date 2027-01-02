/* 심해 탐험(3D): 장 i → 진행도 p = i/(N-1) 가 깊이가 된다. 잠수정이 앞서고 카메라가 뒤따라 내려간다.
   마우스: 물고기 떼가 비켜 가고 떠다니는 알갱이가 빛난다. 카메라는 커서에 흔들리지 않는다.
   WebGL 이 없거나 ?flat 이면 CSS 바다색만 남는다. */
(function () {
  const WIDE = { cover: 1, ending: 1, section: 1, big: 1, question: 1, quote: 1, statement: 1 };
  let kinds = []; const F = () => window.deepWorld;
  window.DeckBG = {
    heavy: true,
    init({ slides }) { kinds = Array.from(slides || document.querySelectorAll('.slide')).map(s => s.dataset.layout || ''); if (!F()) { document.getElementById('dp3d').style.display = 'none'; return; } document.addEventListener('pointerleave', () => F().rest()); },
    intro(done) { if (window.DECK && DECK.intro === false) { done(); return null; } if (F()) F().enter(3.2); return gsap.delayedCall(1.2, done); },
    go(i, n, dir, instant) {
      if (F()) { F().go(n > 1 ? i / (n - 1) : 0, !!WIDE[kinds[i]], instant, n); F().pause(kinds[i] === 'org'); }
      /* 내려가는 동안에는 글을 받치던 어둠이 걷혀 바닷속이 드러난다 */
      const h = document.documentElement; clearTimeout(this._t); if (instant) { h.classList.remove('dp-move'); return 0; }
      h.classList.add('dp-move'); this._t = setTimeout(() => h.classList.remove('dp-move'), 1300); return .9;
    },
    anims(A) {
      /* 카드·숫자: 거품처럼 아래에서 떠오른다 */
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 80, scale: .95 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.slow, ease: MO.settle }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 34, scale: .7 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.base, ease: MO.settle }, t);
    },
    pointer(x, y) { if (F()) F().pointer(x, y); },
    /* 내려갈수록 글은 위로 지나간다 */
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, y: -60 * dir, duration: MO.quick, ease: MO.exit, clearProps: 'transform' }, 0);
      T.fromTo(inn, { autoAlpha: 0, y: 60 * dir }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.settle, clearProps: 'transform' }, tin);
    },
  };
})();
