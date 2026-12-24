/* 기본(파티클): PixiJS로 빛 입자 · 이어지는 선 · 오로라 덩어리. 장이 넘어가면 카메라가 입자 사이로 옆걸음 */
(function () {
  const PAL = [0x3DE0FF, 0x7B61FF, 0xFF4D8D, 0xC8FF3D];
  const cam = { x: 0, y: 0 }, FX = { k: 0, warp: 0 }, M = { x: -999, y: -999, on: 0, px: 0, py: 0 }; let app = null, P = [], B = [], G = null;
  const rnd = (s => () => (s = (s * 16807) % 2147483647) / 2147483647)(7);
  function glow(r) {
    const c = document.createElement('canvas'); c.width = c.height = r * 2; const g = c.getContext('2d');
    const gr = g.createRadialGradient(r, r, 0, r, r, r); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.22, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.fillRect(0, 0, r * 2, r * 2); return PIXI.Texture.from(c);
  }
  async function start(el) {
    app = new PIXI.Application();
    await app.init({ canvas: el, width: 1920, height: 1080, backgroundAlpha: 0, antialias: true, resolution: 1, preference: 'webgl' });
    const big = glow(256), dot = glow(24);
    for (let k = 0; k < 3; k++) { const s = new PIXI.Sprite(big); s.anchor.set(.5); s.tint = PAL[k]; s.alpha = .2; s.scale.set(5 + k); s.blendMode = 'add'; s.x = 400 + k * 600; s.y = 300 + k * 200; app.stage.addChild(s); B.push(s); }
    G = new PIXI.Graphics(); app.stage.addChild(G);
    for (let k = 0; k < 120; k++) {
      const s = new PIXI.Sprite(dot); s.anchor.set(.5); const z = .25 + rnd() * .75;
      s.tint = PAL[k % 4]; s.alpha = .35 + z * .55; s.scale.set(.18 + z * .45); s.blendMode = 'add';
      s.wx = rnd() * 2400 - 240; s.wy = rnd() * 1300 - 110; s.z = z; s.vx = (rnd() - .5) * .25; s.vy = (rnd() - .5) * .18;
      app.stage.addChild(s); P.push(s);
    }
    /* 느린 PC: 장이 자리 잡으면 배경을 멈춰 둠(engine/deck.js 의 deckHold) */
    const hold = on => on ? app.ticker.stop() : app.ticker.start();
    addEventListener('deck-hold', e => hold(e.detail));
    if (window.deckHold) setTimeout(() => hold(window.deckHold), 300);
    /* 느린 PC 첫 단계(deckQ 1): 작게 그리고, 입자를 반으로, 초당 30장 */
    const light = () => { if (!window.deckQ) return; app.renderer.resize(1920, 1080, .6); el.style.width = '1920px'; el.style.height = '1080px'; app.ticker.maxFPS = 30; P.splice(60).forEach(s => s.destroy()); };
    light(); addEventListener('deck-quality', light);
    app.ticker.add(t => {
      const d = t.deltaTime;
      for (const s of P) {
        s.wx += s.vx * d; s.wy += s.vy * d;
        let x = s.wx + (cam.x + M.px * 60) * s.z, y = s.wy + (cam.y + M.py * 40) * s.z;
        x = ((x + 240) % 2400 + 2400) % 2400 - 240; y = ((y + 110) % 1300 + 1300) % 1300 - 110;
        /* 커서 가까운 입자는 밀려남 (부드럽게 되돌아옴) */
        const ex = x - M.x, ey = y - M.y, e2 = ex * ex + ey * ey, R = 220;
        const push = M.on && e2 < R * R ? (1 - Math.sqrt(e2) / R) * 90 * s.z : 0, el = Math.sqrt(e2) || 1;
        s.ox = (s.ox || 0) + ((push ? ex / el * push : 0) - (s.ox || 0)) * .12;
        s.oy = (s.oy || 0) + ((push ? ey / el * push : 0) - (s.oy || 0)) * .12;
        s.x = x + s.ox; s.y = y + s.oy;
        /* 오프닝: 화면 가운데 한 점(k=1)에서 제자리(k=0)로 · 장 바꿈: 가까운 입자일수록 길게 늘어남 */
        if (FX.k) { const a = FX.k * 5 * s.z, dx = s.x - 960, dy = s.y - 540, c = Math.cos(a), n = Math.sin(a), q = 1 - FX.k; s.x = 960 + (dx * c - dy * n) * q; s.y = 540 + (dx * n + dy * c) * q; }
        const z = .18 + s.z * .45; s.scale.set(z * (1 + FX.warp * s.z * 7), z * (1 - FX.warp * .35));
      }
      G.clear();
      for (let a = 0; a < P.length; a++) for (let b = a + 1; b < P.length; b++) {
        const p = P[a], q = P[b], dx = p.x - q.x, dy = p.y - q.y, dd = dx * dx + dy * dy;
        if (dd < 150 * 150 && p.z > .5 && q.z > .5) G.moveTo(p.x, p.y).lineTo(q.x, q.y).stroke({ width: 1, color: 0x9FD8FF, alpha: .22 * (1 - Math.sqrt(dd) / 150) });
      }
      /* 커서와 가까운 입자를 잇는 별자리 선 */
      if (M.on) for (const p of P) { const dx = p.x - M.x, dy = p.y - M.y, dd = dx * dx + dy * dy; if (dd < 260 * 260) G.moveTo(M.x, M.y).lineTo(p.x, p.y).stroke({ width: 1.2, color: 0xC8F0FF, alpha: .35 * (1 - Math.sqrt(dd) / 260) }); }
    });
  }
  let idle = 0;
  window.DeckBG = {
    heavy: true,
    pointer(x, y, full) {
      M.x = x * 1920; M.y = y * 1080; M.on = 1; M.px = x * 2 - 1; M.py = y * 2 - 1;
      clearTimeout(idle); idle = setTimeout(() => { M.on = 0; }, 2500);
    },
    init() {
      const el = document.getElementById('bgfx');
      if (!window.PIXI || document.documentElement.classList.contains('flat')) { el.style.display = 'none'; return; }
      start(el).catch(e => { console.warn('pixi', e); el.style.display = 'none'; });
    },
    anims(A) {
      /* 카드: 흩어진 빛이 모이듯 밝고 흐린 데서 또렷하게 */
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 40, scale: .9, filter: 'blur(14px) brightness(2)' }, { autoAlpha: 1, y: 0, scale: 1, filter: 'blur(0px) brightness(1)', duration: MO.base, ease: MO.settle, clearProps: 'filter' }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: .3 }, { autoAlpha: 1, scale: 1, duration: MO.fast, ease: 'back.out(2)' }, t);
    },
    intro(done) {
      if ((window.DECK && DECK.intro === false) || !app && !window.PIXI) { done(); return null; }
      return gsap.timeline()
        .fromTo(FX, { k: 1 }, { k: 0, duration: MO.long, ease: MO.settle }, .1)
        .fromTo('#bgfx', { opacity: 0 }, { opacity: 1, duration: MO.quick, ease: MO.soft }, .1)
        .call(done, null, .8);
    },
    swap(T, out, inn, dir, tin) {
      T.to(FX, { warp: 1, duration: MO.quick, ease: MO.exit }, 0).to(FX, { warp: 0, duration: MO.slow, ease: MO.enter }, tin);
      T.to(out, { autoAlpha: 0, x: -130 * dir, duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, x: 170 * dir }, { autoAlpha: 1, x: 0, duration: MO.slow, ease: MO.settle, clearProps: 'transform' }, tin);
    },
    go(i, N, dir, instant) {
      if (instant) { gsap.killTweensOf(FX); FX.k = FX.warp = 0; gsap.set('#bgfx', { opacity: 1 }); }
      const tx = -i * 300, ty = (i % 3 - 1) * 90;
      if (instant) { cam.x = tx; cam.y = ty; } else gsap.to(cam, { x: tx, y: ty, duration: MO.cam, ease: MO.move });
      B.forEach((s, k) => { const a = i * 1.3 + k * 2.1; const to = { x: 960 + Math.cos(a) * 640, y: 540 + Math.sin(a * 1.4) * 300 }; instant ? Object.assign(s, to) : gsap.to(s, { ...to, duration: 2.4, ease: 'sine.inOut' }); });
      return instant ? 0 : .9;
    },
  };
})();
