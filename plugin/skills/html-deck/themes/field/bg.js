/* 데이터 들판(3D): 장 i → 진행도 p=i/(N-1). 카메라가 들판을 따라 한 방향으로 이어서 돈다.
   표지는 처음 열 때 기둥이 바닥에서 솟고, 마무리는 카메라가 물러나며 라임 기둥이 늘어난다.
   WebGL 이 없거나 ?flat 이면 짙은 숲색 그라디언트만 남는다. */
(function () {
  let N = 1, kinds = [];
  const F = () => window.fieldWorld;
  window.DeckBG = {
    init({ slides }) {
      const all = Array.from(slides || document.querySelectorAll('.slide'));
      N = all.length; kinds = all.map(s => s.dataset.layout || '');
      if (!F() || document.documentElement.classList.contains('flat')) document.getElementById('fd3d').style.display = 'none';
    },
    go(i, n, dir, instant) {
      const p = N > 1 ? i / (N - 1) : 0, k = kinds[i] === 'cover' || kinds[i] === 'ending' ? kinds[i] : '';
      if (F()) { F().go(p, k, instant, N); F().pause && F().pause(kinds[i] === 'org'); }
      return instant ? 0 : .5;
    },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      if (F()) F().intro(2.4);
      return gsap.delayedCall(.9, done);
    },
    anims(A) {
      /* 카드·숫자: 들판의 기둥처럼 바닥에서 솟음 */
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 150, scaleY: .55, transformOrigin: '50% 100%' }, { autoAlpha: 1, y: 0, scaleY: 1, duration: MO.slow, ease: MO.settle }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 60, scaleY: .2, transformOrigin: '50% 100%' }, { autoAlpha: 1, y: 0, scaleY: 1, duration: MO.base, ease: MO.settle }, t);
    },
    pointer(x, y) { if (F()) F().pointer(x, y); },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, y: -18, duration: MO.quick, ease: MO.exit, clearProps: 'transform' }, 0);
      T.fromTo(inn, { autoAlpha: 0, y: 26 }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.settle, clearProps: 'transform' }, tin);
    },
  };
})();
