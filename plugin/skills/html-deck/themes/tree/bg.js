/* 한 그루: 장 i → 나무 장면 k(0~15). 나무 상태와 카메라는 W.u 값을 GSAP으로 움직여 바꾼다. */
(function () {
  const QS = new URLSearchParams(location.search);
  let U = null, still = false, sk = 0;
  const kOf = (i, N) => N > 1 ? Math.round(i * 15 / (N - 1)) : 0;
  function stillShow(k, instant) {
    if (!still || !window.STILLS) return;
    const els = document.querySelectorAll('#bgstill i'), a = els[sk], b = els[sk ^= 1];
    b.style.backgroundImage = 'url(' + STILLS[k] + ')';
    gsap.killTweensOf(els);
    if (instant) { gsap.set(b, { opacity: 1, scale: 1 }); gsap.set(a, { opacity: 0 }); }
    else { gsap.fromTo(b, { opacity: 0, scale: 1.05 }, { opacity: 1, scale: 1, duration: 1.2, ease: 'power2.out' }); gsap.to(a, { opacity: 0, duration: 1.2 }); }
  }
  function stillMode() {
    if (still || !window.STILLS) return; still = true;
    document.getElementById('bgstill').style.display = 'block'; document.getElementById('bg3d').style.display = 'none';
    if (window.W && W.pause) W.pause(true);
  }
  window.DeckBG = {
    init() {
      const W = window.W, CH = window.CHOREO;
      if (W && CH) { U = W.u; Object.assign(U, CH.S[0]); }
      if (!W || !W.ok || QS.has('flat') || document.documentElement.classList.contains('flat')) stillMode();
      if (W) W.onSlow = () => { if (!QS.has('live')) { stillMode(); stillShow(this._k || 0, true); } };
    },
    go(i, N, dir, instant) {
      const k = kOf(i, N), CH = window.CHOREO; this._k = k;
      stillShow(k, instant);
      if (!U || !CH) return 0;
      const target = dir > 0 ? CH.E[k] : CH.E[k];
      gsap.killTweensOf(U);
      if (instant) { Object.assign(U, target); return 0; }
      if (i === 0 && dir > 0) { Object.assign(U, CH.S[0]); gsap.to(U, { ...CH.E[0], duration: 3.2, ease: 'power2.inOut' }); return .2; }
      gsap.to(U, { ...target, duration: 2.0, ease: 'power2.inOut' });
      return 1.4;
    },
  };
})();
