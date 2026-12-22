/* 키노트 스타일: 장식 없이 검은 무대. 아주 옅은 위쪽 빛만.
   - Motion(motion.dev)의 spring 물리를 GSAP ease 로 바꿔 카드·숫자·그림이 '툭' 자리 잡게
   - 장 바꿈은 디졸브(나가는 장은 살짝 작아지며 흐려지고, 들어오는 장은 살짝 커진 데서 자리) */
(function () {
  /* spring → GSAP ease: 스프링을 1ms 간격으로 미리 계산해 표로 둔다 */
  function springEase(stiffness, damping, mass) {
    if (!window.Motion || !Motion.spring) return { ease: MO.enter, duration: MO.base };
    const g = Motion.spring({ keyframes: [0, 1], stiffness, damping, mass: mass || 1 });
    const v = []; let t = 0, s;
    do { s = g.next(t); v.push(s.value); t += 4; } while (!s.done && t < 3000);
    const n = v.length - 1;
    return { duration: n * .004, ease: p => { const x = p * n, i = Math.floor(x); return i >= n ? 1 : v[i] + (v[i + 1] - v[i]) * (x - i); } };
  }
  const S1 = springEase(170, 19), S2 = springEase(120, 14);
  window.DeckBG = {
    init() {
      const kn = document.getElementById('kn');
      kn.innerHTML = '<i style="position:absolute;inset:0;background:radial-gradient(60% 50% at 50% -10%,rgba(255,255,255,.07),transparent 70%)"></i><i class="kl"></i>';
      this._kl = kn.querySelector('.kl');
      gsap.set(this._kl, { xPercent: -50, x: 960, y: -300 });
      this._q = gsap.quickTo(this._kl, 'x', { duration: MO.cam, ease: MO.enter });
    },
    /* 무대 위 조명이 커서를 따라 천천히 */
    pointer(x) { this._q && this._q(x * 1920); },
    anims(A) {
      const soft = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 26, filter: 'blur(10px)' }, { autoAlpha: 1, y: 0, filter: 'blur(0px)', duration: MO.slow, ease: MO.enter, clearProps: 'filter' }, t);
      const spring = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 60, scale: .94 }, { autoAlpha: 1, y: 0, scale: 1, duration: S1.duration, ease: S1.ease }, t);
      A.up = soft; A.left = soft; A.right = soft;
      A.flip = spring; A.pop = spring;
      A.zoom = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: 1.08, filter: 'blur(12px)' }, { autoAlpha: 1, scale: 1, filter: 'blur(0px)', duration: S2.duration, ease: S2.ease, clearProps: 'filter' }, t);
      A.rise = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: .82, filter: 'blur(20px)' }, { autoAlpha: 1, scale: 1, filter: 'blur(0px)', duration: S2.duration, ease: S2.ease, clearProps: 'filter' }, t);
    },
    /* 어둠 속에서 조명 한 줄기가 좁게 켜졌다가 무대 폭으로 넓어짐 */
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      return gsap.timeline()
        .fromTo(this._kl, { scaleX: .06, scaleY: 1.5, opacity: 0, filter: 'blur(10px) brightness(9)' }, { opacity: 1, duration: MO.quick, ease: MO.soft }, .15)
        .to(this._kl, { scaleX: 1, scaleY: 1, filter: 'blur(10px) brightness(1)', duration: MO.long, ease: MO.settle, clearProps: 'filter' }, .45)
        .call(done, null, .85);
    },
    go(i, N, dir, instant) { if (instant && this._kl) gsap.set(this._kl, { scaleX: 1, scaleY: 1, opacity: 1, clearProps: 'filter' }); return 0; },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, scale: .965, filter: 'blur(8px)', duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, scale: 1.035 }, { autoAlpha: 1, scale: 1, duration: MO.base, ease: MO.enter, clearProps: 'transform' }, tin);
    },
  };
})();
