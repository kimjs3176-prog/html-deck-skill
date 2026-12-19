/* 기본(파티클): PixiJS로 빛 입자 · 이어지는 선 · 오로라 덩어리. 장이 넘어가면 카메라가 입자 사이로 옆걸음 */
(function () {
  const PAL = [0x3DE0FF, 0x7B61FF, 0xFF4D8D, 0xC8FF3D];
  const cam = { x: 0, y: 0 }; let app = null, P = [], B = [], G = null;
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
    app.ticker.add(t => {
      const d = t.deltaTime;
      for (const s of P) {
        s.wx += s.vx * d; s.wy += s.vy * d;
        let x = s.wx + cam.x * s.z, y = s.wy + cam.y * s.z;
        x = ((x + 240) % 2400 + 2400) % 2400 - 240; y = ((y + 110) % 1300 + 1300) % 1300 - 110;
        s.x = x; s.y = y;
      }
      G.clear();
      for (let a = 0; a < P.length; a++) for (let b = a + 1; b < P.length; b++) {
        const p = P[a], q = P[b], dx = p.x - q.x, dy = p.y - q.y, dd = dx * dx + dy * dy;
        if (dd < 150 * 150 && p.z > .5 && q.z > .5) G.moveTo(p.x, p.y).lineTo(q.x, q.y).stroke({ width: 1, color: 0x9FD8FF, alpha: .22 * (1 - Math.sqrt(dd) / 150) });
      }
    });
  }
  window.DeckBG = {
    init() {
      const el = document.getElementById('bgfx');
      if (!window.PIXI || document.documentElement.classList.contains('flat')) { el.style.display = 'none'; return; }
      start(el).catch(e => { console.warn('pixi', e); el.style.display = 'none'; });
    },
    go(i, N, dir, instant) {
      const tx = -i * 300, ty = (i % 3 - 1) * 90;
      if (instant) { cam.x = tx; cam.y = ty; } else gsap.to(cam, { x: tx, y: ty, duration: 2, ease: 'power2.inOut' });
      B.forEach((s, k) => { const a = i * 1.3 + k * 2.1; const to = { x: 960 + Math.cos(a) * 640, y: 540 + Math.sin(a * 1.4) * 300 }; instant ? Object.assign(s, to) : gsap.to(s, { ...to, duration: 2.4, ease: 'sine.inOut' }); });
      return instant ? 0 : .9;
    },
  };
})();
