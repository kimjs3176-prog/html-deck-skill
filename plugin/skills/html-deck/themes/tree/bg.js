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
    else { gsap.fromTo(b, { opacity: 0, scale: 1.05 }, { opacity: 1, scale: 1, duration: MO.slow, ease: MO.enter }); gsap.to(a, { opacity: 0, duration: MO.slow }); }
  }
  function stillMode() {
    if (still || !window.STILLS) return; still = true;
    document.getElementById('bgstill').style.display = 'block'; document.getElementById('bg3d').style.display = 'none';
    if (window.W && W.pause) W.pause(true);
  }
  window.DeckBG = {
    init() {
      const v = document.createElement('div'); v.id = 'trv'; v.className = 'bg-layer'; v.setAttribute('aria-hidden', 'true');
      const s = document.getElementById('bgstill'); s.parentNode.insertBefore(v, s.nextSibling);
      const W = window.W, CH = window.CHOREO;
      if (W && CH) { U = W.u; Object.assign(U, CH.S[0]); }
      if (!W || !W.ok || QS.has('flat') || document.documentElement.classList.contains('flat') || window.Deck && Deck.quality === 'still' && !QS.has('still')) stillMode();
      if (W) W.onSlow = () => { if (!QS.has('live')) { stillMode(); stillShow(this._k || 0, true); } };
    },
    anims(A) {
      /* 카드: 줄기에서 새순이 돋듯 아래 왼쪽을 축으로 펴짐 */
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: .72, rotation: -7, transformOrigin: '0% 100%' }, { autoAlpha: 1, scale: 1, rotation: 0, duration: MO.slow, ease: MO.settle }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: 0, rotation: -40 }, { autoAlpha: 1, scale: 1, rotation: 0, duration: MO.base, ease: 'back.out(1.7)' }, t);
    },
    /* 나무를 타고 올라감: 앞 장은 아래로 내려가고 새 장이 위에서 */
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, y: 90 * dir, duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, y: -110 * dir }, { autoAlpha: 1, y: 0, duration: MO.slow, ease: MO.settle, clearProps: 'transform' }, tin);
    },
    /* 씨앗이 묻힌 땅속 어둠에서 시작해 아래에서부터 밝아짐 */
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      return gsap.timeline()
        .set('#trv', { autoAlpha: 1, '--r': 0 }, 0)
        .to('#trv', { '--r': 130, duration: MO.long, ease: MO.move }, .1)
        .set('#trv', { autoAlpha: 0 })
        .call(done, null, .9);
    },
    go(i, N, dir, instant) {
      if (instant) gsap.set('#trv', { autoAlpha: 0 });
      const k = kOf(i, N), CH = window.CHOREO; this._k = k;
      stillShow(k, instant);
      if (!U || !CH) return 0;
      const target = dir > 0 ? CH.E[k] : CH.E[k];
      gsap.killTweensOf(U);
      if (instant) { Object.assign(U, target); return 0; }
      if (i === 0 && dir > 0) { Object.assign(U, CH.S[0]); gsap.to(U, { ...CH.E[0], duration: 3.2, ease: MO.move }); return .2; }
      gsap.to(U, { ...target, duration: MO.cam, ease: MO.move });
      return 1.4;
    },
  };
})();
