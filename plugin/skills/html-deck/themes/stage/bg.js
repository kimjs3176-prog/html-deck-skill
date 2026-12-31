/* 3D 무대: 세 가지 색 빛이 드는 전시 홀. 장마다 카메라 자리(0~15)로 옮김.
   처음에는 불 꺼진 무대에 조명이 둥글게 열리고, 장은 카메라가 지나가는 방향(앞뒤 깊이)으로 바뀐다 */
window.DeckBG = {
  init() {
    if (document.documentElement.classList.contains('flat') || !window.bg3d) document.getElementById('bg3d').style.display = 'none';
    const v = document.createElement('div'); v.id = 'stv'; v.className = 'bg-layer'; v.setAttribute('aria-hidden', 'true');
    const c = document.getElementById('bg3d'); c.parentNode.insertBefore(v, c.nextSibling);
  },
  intro(done) {
    if (window.DECK && DECK.intro === false) { done(); return null; }
    if (window.bg3d && bg3d.wake) bg3d.wake(MO.cam);
    return gsap.timeline()
      .set('#stv', { autoAlpha: 1, '--r': 0 }, 0)
      .to('#stv', { '--r': 14, duration: MO.fast, ease: MO.enter }, .15)
      .to('#stv', { '--r': 120, duration: MO.slow, ease: MO.wipe }, .55)
      .set('#stv', { autoAlpha: 0 })
      .call(done, null, 1.05);
  },
  anims(A) {
    /* 카드: 무대 바닥에 누워 있다가 일어섬 */
    A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, rotationX: -58, y: 70, transformPerspective: 1500, transformOrigin: '50% 100%' }, { autoAlpha: 1, rotationX: 0, y: 0, duration: MO.slow, ease: MO.settle }, t);
    A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, z: -500, transformPerspective: 1200 }, { autoAlpha: 1, z: 0, duration: MO.base, ease: MO.settle }, t);
  },
  swap(T, out, inn, dir, tin) {
    T.to(out, { autoAlpha: 0, scale: dir > 0 ? 1.12 : .92, duration: MO.quick, ease: MO.exit }, 0);
    T.fromTo(inn, { autoAlpha: 0, scale: dir > 0 ? .9 : 1.1 }, { autoAlpha: 1, scale: 1, duration: MO.slow, ease: MO.settle, clearProps: 'transform' }, tin);
  },
  go(i, N, dir, instant) { if (instant) gsap.set('#stv', { autoAlpha: 0 }); const k = N > 1 ? Math.round(i * 15 / (N - 1)) : 0; if (window.bg3d && bg3d.go) bg3d.go(k, instant ? 0 : undefined); return instant ? 0 : 1.2; },
};
