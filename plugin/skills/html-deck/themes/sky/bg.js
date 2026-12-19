/* 하늘: PixiJS 구름 세 겹 + 해. 장마다 고도가 올라가 구름이 아래로 지나가고, 마지막엔 구름 바다 위 */
(function () {
  const cam = { h: 0 }; let app = null, C = [], low = null, high = null, sea = [], sun = null, wipe = [];
  const rnd = (s => () => (s = (s * 16807) % 2147483647) / 2147483647)(11);
  function grad(stops) {
    const c = document.createElement('canvas'); c.width = 8; c.height = 1080; const g = c.getContext('2d');
    const gr = g.createLinearGradient(0, 0, 0, 1080); stops.forEach(([o, col]) => gr.addColorStop(o, col)); g.fillStyle = gr; g.fillRect(0, 0, 8, 1080);
    const s = new PIXI.Sprite(PIXI.Texture.from(c)); s.width = 1920; s.height = 1080; return s;
  }
  function cloud(w, h, seed) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
    let s = seed; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let k = 0; k < 26; k++) {
      const x = w * (.15 + r() * .7), y = h * (.45 + r() * .3), rr = h * (.18 + r() * .22);
      const gr = g.createRadialGradient(x, y - rr * .2, 0, x, y, rr);
      gr.addColorStop(0, 'rgba(255,255,255,.95)'); gr.addColorStop(.6, 'rgba(246,250,255,.75)'); gr.addColorStop(1, 'rgba(225,236,250,0)');
      g.fillStyle = gr; g.beginPath(); g.arc(x, y, rr, 0, 7); g.fill();
    }
    return PIXI.Texture.from(c);
  }
  function glow(r, col) {
    const c = document.createElement('canvas'); c.width = c.height = r * 2; const g = c.getContext('2d');
    const gr = g.createRadialGradient(r, r, 0, r, r, r); gr.addColorStop(0, col); gr.addColorStop(.12, col); gr.addColorStop(.35, 'rgba(255,240,210,.35)'); gr.addColorStop(1, 'rgba(255,240,210,0)');
    g.fillStyle = gr; g.fillRect(0, 0, r * 2, r * 2); return PIXI.Texture.from(c);
  }
  async function start(el) {
    app = new PIXI.Application();
    await app.init({ canvas: el, width: 1920, height: 1080, backgroundAlpha: 0, antialias: true, resolution: 1, preference: 'webgl' });
    low = grad([[0, '#7DB6F0'], [.55, '#B9DAF8'], [1, '#EAF4FF']]); high = grad([[0, '#2D6CC9'], [.6, '#79B0EE'], [1, '#D6E9FC']]);
    app.stage.addChild(low, high);
    sun = new PIXI.Sprite(glow(320, 'rgba(255,253,240,1)')); sun.anchor.set(.5); sun.x = 1560; sun.y = 210; sun.blendMode = 'add'; app.stage.addChild(sun);
    const tex = [cloud(900, 360, 3), cloud(700, 300, 5), cloud(1100, 420, 9), cloud(600, 240, 13)];
    const L = [{ n: 9, s: .35, a: .7, sp: .18 }, { n: 7, s: .7, a: .85, sp: .35 }, { n: 5, s: 1.2, a: .95, sp: .7 }];
    L.forEach((l, li) => { for (let k = 0; k < l.n; k++) {
      const s = new PIXI.Sprite(tex[(k + li) % 4]); s.anchor.set(.5); s.scale.set(l.s * (.8 + rnd() * .5)); s.alpha = l.a;
      s.wx = rnd() * 2600 - 340; s.wy = rnd() * 2200 - 600; s.L = l; app.stage.addChild(s); C.push(s); } });
    for (let k = 0; k < 7; k++) { const s = new PIXI.Sprite(tex[k % 4]); s.anchor.set(.5, .3); s.scale.set(1.6 + rnd() * .5); s.x = k * 330 - 40; s.base = 980 + rnd() * 60; app.stage.addChild(s); sea.push(s); }
    for (let k = 0; k < 4; k++) { const s = new PIXI.Sprite(tex[k]); s.anchor.set(.5); s.scale.set(2.4); s.alpha = 0; s.y = 200 + k * 230; app.stage.addChild(s); wipe.push(s); }
    app.ticker.add(t => {
      const h = cam.h, d = t.deltaTime;
      high.alpha = Math.min(1, h * 1.1); sun.y = 210 + h * 60; sun.scale.set(1 + h * .3);
      for (const s of C) {
        s.wx -= s.L.sp * d * .6;
        let x = ((s.wx + 340) % 2600 + 2600) % 2600 - 340, y = s.wy + h * 2600 * s.L.sp;
        y = ((y + 600) % 2200 + 2200) % 2200 - 600;
        s.x = x; s.y = y; s.visible = !(h > .85 && s.L.s > 1);
      }
      const k = Math.max(0, (h - .6) / .4);
      sea.forEach(s => { s.y = s.base + 420 * (1 - k); s.alpha = k; });
    });
  }
  window.DeckBG = {
    init() {
      const el = document.getElementById('bgfx');
      document.getElementById('stage').style.background = 'linear-gradient(#7DB6F0,#EAF4FF)';
      if (!window.PIXI || document.documentElement.classList.contains('flat')) { el.style.display = 'none'; return; }
      start(el).catch(e => { console.warn('pixi', e); el.style.display = 'none'; });
    },
    go(i, N, dir, instant) {
      const h = N > 1 ? i / (N - 1) : 0;
      if (instant || !app) { cam.h = h; return 0; }
      gsap.to(cam, { h, duration: 2.2, ease: 'power2.inOut' });
      if (dir > 0) wipe.forEach((s, k) => gsap.fromTo(s, { x: 2500 + k * 200, alpha: .95 }, { x: -700 - k * 150, alpha: .95, duration: 1.6, delay: k * .06, ease: 'power1.inOut', onComplete: () => { s.alpha = 0; } }));
      return dir > 0 ? 1.1 : .6;
    },
  };
})();
