/* 인터랙티브 글래스: 빛 덩어리 네 개가 커서를 따라(각기 다른 속도로) 흐르고,
   커서 주변에만 격자가 드러남(--mx/--my, engine/hover.js). 장마다 빛의 배치가 바뀐다.
   마우스가 없으면 빛은 천천히 저절로 떠다닌다. 장 바꿈은 유리판이 옆으로 돌며 넘어가는 느낌. */
(function () {
  const HOME = [[.2, .25], [.8, .7], [.7, .15], [.25, .85]];
  /* 장마다 빛 배치(배경 분위기)를 돌려 가며 */
  const LAY = [
    [[.2, .25], [.8, .7], [.7, .15], [.25, .85]],
    [[.75, .2], [.2, .75], [.35, .1], [.85, .8]],
    [[.5, .1], [.5, .95], [.12, .5], [.9, .45]],
    [[.15, .6], [.85, .3], [.55, .85], [.45, .15]],
  ];
  const FOLLOW = [.10, .06, .14, .08]; // 커서 쪽으로 끌리는 정도
  let q = [], base = HOME.map(p => p.slice()), ptr = [.5, .5], hasPtr = false;
  function place(dur) {
    q.forEach((f, j) => {
      const x = (base[j][0] + (hasPtr ? (ptr[0] - .5) * FOLLOW[j] * 4 : 0)) * 1920;
      const y = (base[j][1] + (hasPtr ? (ptr[1] - .5) * FOLLOW[j] * 4 : 0)) * 1080;
      f.x(x); f.y(y);
    });
  }
  window.DeckBG = {
    init() {
      const bs = Array.from(document.querySelectorAll('#gl .b'));
      q = bs.map((b, j) => {
        gsap.set(b, { x: HOME[j][0] * 1920, y: HOME[j][1] * 1080 });
        /* 혼자서도 천천히 숨쉬듯 */
        gsap.to(b, { scale: 1.18, duration: 6 + j * 1.7, ease: 'sine.inOut', yoyo: true, repeat: -1 });
        return { x: gsap.quickTo(b, 'x', { duration: 2.4 + j * .5, ease: MO.enter }), y: gsap.quickTo(b, 'y', { duration: 2.4 + j * .5, ease: MO.enter }) };
      });
    },
    pointer(x, y) { hasPtr = true; ptr = [x, y]; place(); },
    anims(A) {
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 60, rotateX: 22, scale: .94, transformPerspective: 1400, transformOrigin: '50% 100%' }, { autoAlpha: 1, y: 0, rotateX: 0, scale: 1, duration: MO.slow, ease: MO.settle }, t);
      A.up = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 30, filter: 'blur(8px)' }, { autoAlpha: 1, y: 0, filter: 'blur(0px)', duration: MO.base, ease: MO.enter, clearProps: 'filter' }, t);
    },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      return gsap.timeline()
        .fromTo('#gl .b', { xPercent: j => ((.5 - HOME[j][0]) * 1920) / 9, yPercent: j => ((.5 - HOME[j][1]) * 1080) / 9 }, { xPercent: 0, yPercent: 0, duration: MO.cam, ease: MO.settle }, .1)
        .fromTo('#gl', { scale: .35, rotation: -50, opacity: 0, transformOrigin: '50% 50%' }, { scale: 1, rotation: 0, opacity: 1, duration: MO.long, ease: MO.settle, clearProps: 'transform' }, .1)
        .call(done, null, .8);
    },
    go(i, N, dir, instant) {
      if (instant) { gsap.set('#gl', { opacity: 1, clearProps: 'transform' }); gsap.set('#gl .b', { xPercent: 0, yPercent: 0 }); }
      base = LAY[i % LAY.length].map(p => p.slice());
      place();
      return instant ? 0 : .5;
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, rotateY: dir > 0 ? -6 : 6, x: dir > 0 ? -70 : 70, scale: .97, transformPerspective: 2000, filter: 'blur(6px)', duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, rotateY: dir > 0 ? 6 : -6, x: dir > 0 ? 70 : -70, scale: .97, transformPerspective: 2000 },
        { autoAlpha: 1, rotateY: 0, x: 0, scale: 1, duration: MO.base, ease: MO.settle, clearProps: 'transform' }, tin);
    },
  };
})();
