/* 한 그루 (가벼움): 3D 없이 SVG 선으로 그리는 나무. 장이 넘어갈수록 자람 (성장값 g: 0 → 1)
   0.00 씨앗 · 0.06~0.30 뿌리 · 0.18~0.34 새싹 · 0.30~0.80 줄기와 가지 · 0.55~0.95 잎 · 0.78~1 새벽
   - 가지는 pathLength=1 선을 stroke-dashoffset 으로 '자라게' 그림 (선 수 ~150, 어떤 PC에서도 가벼움)
   - 모양은 고정된 씨앗값으로 매번 같음. 잎은 바람에 흔들리고(CSS), 커서 쪽으로 살짝 기움(pointer) */
(function () {
  const NS = 'http://www.w3.org/2000/svg', X0 = 1440, Y0 = 930;
  let g = { v: 0 }, br = [], rt = [], lf = [], sprout = null, seed = null, svg, crown, dawn, stars;
  const cl = (a, b, v) => Math.max(a, Math.min(b, v));
  const ss = (a, b, v) => { const t = cl(0, 1, (v - a) / (b - a)); return t * t * (3 - 2 * t); };
  function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const R = rng(20260);
  const el = (tag, at, parent) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); parent && parent.appendChild(e); return e; };
  /* 가지: 시작점·각도·길이·굵기·깊이·자라기 시작하는 g */
  function branch(par, x, y, a, len, w, d, t0) {
    const bend = (R() - .5) * .5, x2 = x + Math.cos(a) * len, y2 = y + Math.sin(a) * len;
    const cx = (x + x2) / 2 + Math.cos(a + Math.PI / 2) * len * bend * .3, cy = (y + y2) / 2 + Math.sin(a + Math.PI / 2) * len * bend * .3;
    const dur = d === 0 ? .2 : .11 - d * .008, t1 = t0 + dur;
    const p = el('path', { d: `M${x.toFixed(1)} ${y.toFixed(1)} Q${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`, class: 'br', pathLength: 1, 'stroke-width': w.toFixed(1), stroke: d < 2 ? '#3A2A1E' : d < 4 ? '#4A3626' : '#5A4530' }, par);
    br.push({ p, t0, t1 });
    if (d >= 6 || len < 26) {
      /* 가지 끝: 잎 뭉치 */
      for (let k = 0; k < 3; k++) {
        const r = 16 + R() * 22, lx = x2 + (R() - .5) * 46, ly = y2 + (R() - .5) * 40;
        const hue = R(), col = hue < .45 ? '#9BE15D' : hue < .8 ? '#C8FF3D' : '#5FBF6A';
        const c = el('circle', { cx: lx.toFixed(1), cy: ly.toFixed(1), r: r.toFixed(1), fill: col, 'fill-opacity': (.38 + R() * .3).toFixed(2), class: 'lf' }, par);
        lf.push({ c, t: cl(.38, .9, t1 - .12 + R() * .08) });
      }
      return;
    }
    const n = d < 2 ? 2 : (R() < .35 ? 3 : 2);
    for (let k = 0; k < n; k++) {
      const spread = (d < 1 ? .5 : .42) + R() * .22, da = n === 2 ? (k ? spread : -spread) : (k - 1) * spread;
      branch(par, x2, y2, a + da + (R() - .5) * .15, len * (.7 + R() * .1), Math.max(1.6, w * .66), d + 1, t1 - .01);
    }
  }
  function root(par, x, y, a, len, w, d, t0) {
    const x2 = x + Math.cos(a) * len, y2 = y + Math.sin(a) * len, t1 = t0 + .06;
    const p = el('path', { d: `M${x} ${y} Q${(x + x2) / 2 + (R() - .5) * 30} ${(y + y2) / 2} ${x2} ${y2}`, class: 'rt', pathLength: 1, 'stroke-width': w }, par);
    rt.push({ p, t0, t1: Math.min(.3, t1) });
    if (d < 3) for (let k = 0; k < 2; k++) root(par, x2, y2, a + (k ? .45 : -.45) + (R() - .5) * .3, len * .66, Math.max(1, w * .6), d + 1, t1 - .01);
  }
  function build() {
    svg = document.querySelector('#tl svg'); dawn = document.querySelector('#tl .dawn'); stars = document.querySelector('#tl .stars');
    /* 땅 */
    el('path', { d: `M-1600 ${Y0 + 60} L0 ${Y0 + 6} Q960 ${Y0 - 26} 1920 ${Y0 + 10} L2400 ${Y0 + 22} L2400 1500 L-1600 1500Z`, fill: '#050A10' }, svg);
    el('path', { d: `M-1600 ${Y0 + 60} L0 ${Y0 + 6} Q960 ${Y0 - 26} 1920 ${Y0 + 10} L2400 ${Y0 + 22}`, fill: 'none', stroke: 'rgba(200,255,61,.18)', 'stroke-width': 2 }, svg);
    const under = el('g', {}, svg);
    for (let k = 0; k < 5; k++) root(under, X0, Y0 + 4, Math.PI / 2 + (k - 2) * .45, 70 + R() * 40, 4, 0, .06 + k * .015);
    seed = el('ellipse', { cx: X0, cy: Y0 + 2, rx: 11, ry: 7, fill: '#C8FF3D', opacity: .9 }, svg);
    /* 새싹: 줄기가 자라기 전 두 잎 */
    sprout = el('g', { opacity: 0 }, svg);
    el('path', { d: `M${X0} ${Y0} q-4 -30 0 -54`, stroke: '#9BE15D', 'stroke-width': 5, fill: 'none', 'stroke-linecap': 'round' }, sprout);
    el('ellipse', { cx: X0 - 18, cy: Y0 - 56, rx: 20, ry: 9, fill: '#C8FF3D', transform: `rotate(-25 ${X0 - 18} ${Y0 - 56})` }, sprout);
    el('ellipse', { cx: X0 + 18, cy: Y0 - 60, rx: 20, ry: 9, fill: '#9BE15D', transform: `rotate(25 ${X0 + 18} ${Y0 - 60})` }, sprout);
    crown = el('g', { class: 'crown' }, svg);
    branch(crown, X0, Y0, -Math.PI / 2 + (R() - .5) * .06, 210, 30, 0, .30);
  }
  function render() {
    const v = g.v;
    br.forEach(b => b.p.style.strokeDashoffset = 1 - ss(b.t0, b.t1, v));
    rt.forEach(b => b.p.style.strokeDashoffset = 1 - ss(b.t0, b.t1, v));
    lf.forEach(l => { const s = ss(l.t, l.t + .08, v); l.c.style.opacity = s; l.c.style.scale = .3 + .7 * s; });
    seed.style.opacity = 1 - ss(.16, .3, v);
    sprout.style.opacity = ss(.18, .26, v) * (1 - ss(.34, .42, v));
    dawn.style.opacity = ss(.78, 1, v);
    stars.style.opacity = .7 * (1 - ss(.8, .98, v));
  }
  /* 앞쪽에서 빨리 자라고 뒤에서 천천히 — 발표 중반부터 잎이 보이도록 */
  const gOf = (i, N) => N > 1 ? .04 + .96 * (1 - Math.pow(1 - i / (N - 1), 1.7)) : 1;
  window.DeckBG = {
    init() { build(); render(); },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      const ring = el('ellipse', { cx: X0, cy: Y0 + 2, rx: 12, ry: 4, fill: 'none', stroke: '#C8FF3D', 'stroke-width': 2, opacity: 0 }, svg);
      const tl = gsap.timeline({ onComplete() { ring.remove(); } });
      tl.fromTo(seed, { y: -520 }, { y: 0, duration: MO.slow, ease: 'bounce.out' }, .1)
        .fromTo(ring, { attr: { rx: 12, ry: 4 }, opacity: .9 }, { attr: { rx: 150, ry: 26 }, opacity: 0, duration: MO.slow, ease: MO.settle }, .55);
      tl.call(done, null, 1.0);
      return tl;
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
    pointer(x) { document.documentElement.style.setProperty('--px', ((x - .5) * 2).toFixed(3)); },
    go(i, N, dir, instant) {
      const to = gOf(i, N), sl = document.querySelectorAll('.slide')[i], lay = sl ? sl.dataset.layout : '';
      const open = lay === 'cover' || lay === 'section';
      gsap.to(svg, { opacity: open ? 1 : .4, x: open ? 0 : 170, scale: open ? 1 : .82, transformOrigin: '100% 100%', duration: instant ? 0 : MO.slow, ease: MO.move, overwrite: 'auto' });
      gsap.killTweensOf(g);
      if (instant) { g.v = to; render(); return 0; }
      gsap.to(g, { v: to, duration: i === 0 ? 2.6 : MO.cam, ease: MO.move, onUpdate: render });
      return i === 0 ? .3 : .9;
    },
  };
})();
