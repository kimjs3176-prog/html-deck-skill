/* 데이터 대시보드: 남색 격자(캔버스 2D) + 표지·마무리의 빛나는 연결망 + 위쪽 고정폭 색인 + 네 모서리 표식.
   - 격자: 장이 바뀔 때마다 한 줄기 빛(스캔)이 지나가고, 커서 주변 격자가 밝아짐(pointer)
   - 연결망: 표지·마무리에서 오른쪽에 육각 연결망이 천천히 돌고 점들이 청록·호박색으로 깜빡임
   - 장 바꿈: 짧게 옆으로 밀리며 흐림이 걷힘 */
(function () {
  let cv, cx, W = 1920, H = 1080, net = 0, netT = 0, scan = -1, px = -1, py = -1, raf = 0, nodes = [], N = 1, labels = [];
  const $ = s => document.querySelector(s);
  function mkNet() {
    nodes = [];
    const R = 250, cxn = 1420, cyn = 520;
    for (let k = 0; k < 3; k++) for (let j = 0; j < 6; j++) {
      const a = (Math.PI / 3) * j + (k % 2 ? Math.PI / 6 : 0), r = R * (k + 1) / 3;
      nodes.push({ a, r, cx: cxn, cy: cyn, amber: (j + k) % 5 === 0, ph: Math.random() * 6 });
    }
    nodes.push({ a: 0, r: 0, cx: cxn, cy: cyn, amber: false, ph: 0 });
  }
  function draw(t) {
    raf = requestAnimationFrame(draw);
    cx.clearRect(0, 0, W, H);
    /* 격자 */
    const G = 80;
    cx.lineWidth = 1;
    for (let x = 0; x <= W; x += G) { cx.strokeStyle = 'rgba(120,160,210,.07)'; cx.beginPath(); cx.moveTo(x + .5, 0); cx.lineTo(x + .5, H); cx.stroke(); }
    for (let y = 0; y <= H; y += G) { cx.beginPath(); cx.moveTo(0, y + .5); cx.lineTo(W, y + .5); cx.stroke(); }
    if (px >= 0) {
      const g = cx.createRadialGradient(px, py, 0, px, py, 260);
      g.addColorStop(0, 'rgba(34,211,238,.10)'); g.addColorStop(1, 'rgba(34,211,238,0)');
      cx.fillStyle = g; cx.fillRect(px - 260, py - 260, 520, 520);
    }
    /* 스캔 한 줄기 */
    if (scan >= 0) {
      const y = scan;
      const g = cx.createLinearGradient(0, y - 120, 0, y);
      g.addColorStop(0, 'rgba(34,211,238,0)'); g.addColorStop(1, 'rgba(34,211,238,.10)');
      cx.fillStyle = g; cx.fillRect(0, y - 120, W, 120);
      cx.fillStyle = 'rgba(34,211,238,.35)'; cx.fillRect(0, y, W, 1.5);
    }
    /* 연결망 */
    if (net > .01) {
      const rot = t * .00006;
      const P = nodes.map(n => ({ x: n.cx + Math.cos(n.a + rot) * n.r, y: n.cy + Math.sin(n.a + rot) * n.r * .92, n }));
      cx.globalAlpha = net;
      for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) {
        const d = Math.hypot(P[i].x - P[j].x, P[i].y - P[j].y);
        if (d < 150) { cx.strokeStyle = `rgba(120,200,240,${.35 * (1 - d / 150)})`; cx.lineWidth = 1.5; cx.beginPath(); cx.moveTo(P[i].x, P[i].y); cx.lineTo(P[j].x, P[j].y); cx.stroke(); }
      }
      P.forEach(p => {
        const tw = .6 + .4 * Math.sin(t * .002 + p.n.ph), c = p.n.amber ? '245,184,61' : '34,211,238';
        cx.fillStyle = `rgba(${c},${.25 * tw})`; cx.beginPath(); cx.arc(p.x, p.y, 16, 0, 7); cx.fill();
        cx.fillStyle = `rgba(${c},${.95})`; cx.beginPath(); cx.arc(p.x, p.y, 6, 0, 7); cx.fill();
      });
      cx.globalAlpha = 1;
    }
  }
  window.DeckBG = {
    init({ slides }) {
      const all = Array.from(slides || document.querySelectorAll('.slide'));
      N = all.length;
      labels = all.map(s => (s.dataset.layout || '').toUpperCase());
      cv = $('#dt canvas'); cv.width = W; cv.height = H; cx = cv.getContext('2d');
      mkNet();
      const title = (document.title || '').slice(0, 40);
      $('#dt .hud .l').textContent = title;
      if (matchMedia('(prefers-reduced-motion: reduce)').matches || new URLSearchParams(location.search).has('print')) { draw(0); cancelAnimationFrame(raf); return; }
      raf = requestAnimationFrame(draw);
    },
    anims(A) {
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 24, filter: 'blur(6px)' }, { autoAlpha: 1, y: 0, filter: 'blur(0px)', duration: MO.fast, ease: MO.enter, clearProps: 'filter' }, t);
    },
    pointer(x, y) { px = x * W; py = y * H; },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      const tl = gsap.timeline();
      tl.fromTo('#dt canvas', { autoAlpha: 0 }, { keyframes: [{ autoAlpha: .5, duration: .08 }, { autoAlpha: .1, duration: .08 }, { autoAlpha: .8, duration: .1 }, { autoAlpha: .3, duration: .06 }, { autoAlpha: 1, duration: MO.quick }], ease: 'none' }, .1)
        .fromTo('#dt .br', { autoAlpha: 0, scale: 2.2 }, { autoAlpha: 1, scale: 1, duration: MO.base, ease: MO.settle, stagger: .06 }, 0)
        .fromTo('#dt .hud span', { autoAlpha: 0, clipPath: 'inset(0 100% 0 0)' }, { autoAlpha: 1, clipPath: 'inset(0 0% 0 0)', duration: MO.base, ease: 'steps(14)', stagger: .15, clearProps: 'clipPath' }, .45);
      const o = { y: -10 };
      tl.to(o, { y: H + 130, duration: MO.slow, ease: MO.move, onUpdate() { scan = o.y; }, onComplete() { scan = -1; } }, .35);
      tl.call(done, null, 1.0);
      return tl;
    },
    go(i, n, dir, instant) {
      const s = document.querySelectorAll('.slide')[i], lay = s ? s.dataset.layout : '';
      const on = lay === 'cover' || lay === 'ending';
      gsap.to({ v: net }, { v: on ? 1 : 0, duration: instant ? 0 : MO.slow, ease: MO.move, onUpdate() { net = this.targets()[0].v; }, overwrite: 'auto' });
      $('#dt .hud .r').innerHTML = `<b>${String(i + 1).padStart(2, '0')}</b> / ${String(N).padStart(2, '0')} &nbsp; ${labels[i] || ''}`;
      if (!instant) { const o = { y: -10 }; gsap.to(o, { y: H + 130, duration: MO.long, ease: MO.move, onUpdate() { scan = o.y; }, onComplete() { scan = -1; } }); }
      return instant ? 0 : .4;
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, x: dir > 0 ? -36 : 36, filter: 'blur(6px)', duration: MO.quick, ease: MO.exit, clearProps: 'filter' }, 0);
      T.fromTo(inn, { autoAlpha: 0, x: dir > 0 ? 44 : -44, filter: 'blur(8px)' }, { autoAlpha: 1, x: 0, filter: 'blur(0px)', duration: MO.fast, ease: MO.enter, clearProps: 'transform,filter' }, tin);
    },
  };
})();
