/* 줌 캔버스: 모든 장을 큰 캔버스 한 장에 늘어놓고 카메라가 장 사이를 날아감.
   - 표지·목차 같은 '부 앞' 장은 가운데, 부(구분 장)는 둘레의 색 원, 그 부의 내용 장은 원 안에 작게
   - 장 사이 이동: 두 장이 함께 보이도록 멀어졌다가(줌 아웃) 다음 장으로 다가감(줌 인) + 살짝 회전
   - 시작: 전체 지도에서 표지로 다가감 · O 키: 전체 보기 / 다시 O 또는 장 선택으로 돌아옴
   - 엔진의 BG.persist: 장을 숨기지 않음(지나간 장·다음 장이 주변에 보임) */
(function () {
  const COLORS = ['#E4572E', '#2E86AB', '#F3A712', '#6A994E', '#8E5BD6', '#D1495B'];
  let first = true, F = [],  world, cam = { x: 960, y: 540, s: 1, r: 0 }, cur = 0, over = false, fly = null, bbox = null;
  const $ = s => document.querySelector(s);
  function apply() {
    /* 화면 가운데(960,540)에 캔버스의 (x,y)가 오도록, 배율 1/s, 회전 -r */
    world.style.transform = `translate(960px,540px) rotate(${-cam.r}deg) scale(${1 / cam.s}) translate(${-cam.x}px,${-cam.y}px)`;
    if (X.frame) X.frame(cam);
  }
  /* 확장(행성 항해 테마 등): window.PZX = { frame(cam), bubble(el, g), ready(F), travel(a, b, dur) } */
  const X = window.PZX || {};
  /* 배치: 표지는 가운데, 마무리는 표지 바로 아래.
     나머지 장은 '묶음'(구분 장마다, 구분 장이 없으면 4~5장씩)으로 나눠 표지 둘레 타원에 시계 방향으로.
     묶음 하나 = 색 원 하나: 가운데에 구분 장(없으면 묶음 번호·이름 글씨), 둘레에 내용 장 고리(최대 6장) */
  const RX = 1350, RY = 880, ZI = .42, ZH = .5;
  function groups(slides) {
    const G = [];
    let g = null;
    slides.forEach((s, i) => {
      const lay = s.dataset.layout;
      if (i === 0 || lay === 'ending') return;
      if (lay === 'section') { g = { head: i, items: [] }; G.push(g); return; }
      if (!g) { g = { head: -1, items: [] }; G.push(g); }
      g.items.push(i);
    });
    /* 6장 넘는 묶음, 구분 장 없이 긴 묶음은 고르게 나눔 */
    const out = [];
    G.forEach(g => {
      const m = g.items.length, per = g.head < 0 ? 5 : 6;
      if (m <= per) { out.push(g); return; }
      const k = Math.ceil(m / per), n = Math.ceil(m / k);
      for (let j = 0; j < k; j++) out.push({ head: j ? -1 : g.head, items: g.items.slice(j * n, (j + 1) * n), cont: j > 0 && g.head >= 0, from: g });
    });
    return out;
  }
  function layout(slides) {
    F = slides.map((s, i) => ({ s, i }));
    const G = groups(slides), n = G.length;
    Object.assign(F[0], { x: 0, y: 0, z: 1, r: 0, big: true });
    const end = slides.findIndex(s => s.dataset.layout === 'ending');
    if (end > 0) Object.assign(F[end], { x: 0, y: 800, z: .36, r: 0 });
    const ERX = Math.max(3500, n * 720), ERY = Math.max(2500, n * 500);
    let colorK = -1;
    G.forEach((g, q) => {
      if (!g.cont) colorK++;
      const PAL = X.colors || COLORS, c = PAL[colorK % PAL.length];
      const a = (-135 + (360 / Math.max(n, 1)) * q) * Math.PI / 180;
      const cx = n === 1 ? 0 : Math.cos(a) * ERX, cy = n === 1 ? -ERY * .9 : Math.sin(a) * ERY;
      g.c = c; g.x = cx; g.y = cy; g.no = colorK + 1;
      if (g.head >= 0) Object.assign(F[g.head], { x: cx, y: cy, z: ZH, r: 0, c, head: true, g });
      const m = g.items.length, step = 360 / Math.max(m, 1);
      g.items.forEach((i, j) => {
        /* 왼쪽 위에서 시작해 시계 방향 — 읽는 순서대로 */
        const b = (-150 + step * j + (m <= 2 ? 30 : 0)) * Math.PI / 180;
        Object.assign(F[i], { x: cx + Math.cos(b) * RX, y: cy + Math.sin(b) * RY, z: ZI, r: (j % 2 ? 1.5 : -1.5), c, g, b });
      });
      F[g.head >= 0 ? g.head : g.items[0]].bub = g;
    });
    return G;
  }
  /* 장 둘레가 조금 보이게(이웃 장이 살짝 비치도록) 6% 물러서서 */
  const ROOM = 1.035;      /* 장 둘레에 남기는 여백 */
  function frameCam(f) { return { x: f.x, y: f.y, s: f.z * ROOM, r: f.r }; }
  function overview() {
    const pad = 500;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    const box = (x, y, w, h) => { x0 = Math.min(x0, x - w); x1 = Math.max(x1, x + w); y0 = Math.min(y0, y - h); y1 = Math.max(y1, y + h); };
    F.forEach(f => { box(f.x, f.y, 960 * f.z, 540 * f.z); if (f.bub) box(f.bub.x, f.bub.y, f.bub.w / 2, f.bub.h / 2); });
    return { x: (x0 + x1) / 2, y: (y0 + y1) / 2, s: Math.max((x1 - x0 + pad) / 1920, (y1 - y0 + pad) / 1080), r: 0 };
  }
  /* ---------- 이동 경로 ----------
     같은 원 안의 이웃 장: 고리를 따라 둥글게(가운데를 가로지르지 않음)
     그 밖: 두 장을 잇는 완만한 곡선 위를, 거리만큼만 물러났다 다가가는 '줌·이동 최적 경로'(van Wijk)로.
     지도에 그린 길 = 카메라가 실제로 지나는 길. 지나온 길은 진하게, 지금 구간은 비행과 함께 그어짐 */
  const ring = (a, b) => a && b && a.g && a.g === b.g && a.b !== undefined && b.b !== undefined;
  function arcAng(a, b) { let a0 = a.b, a1 = b.b; if (b.i > a.i && a1 < a0) a1 += 2 * Math.PI; if (b.i < a.i && a1 > a0) a1 -= 2 * Math.PI; return [a0, a1]; }
  function ctrl(a, b) { const k = .16; return { x: (a.x + b.x) / 2 + (b.y - a.y) * k, y: (a.y + b.y) / 2 - (b.x - a.x) * k }; }
  function routeAt(a, b, u) {
    if (ring(a, b)) { const [a0, a1] = arcAng(a, b), t = a0 + (a1 - a0) * u; return { x: a.g.x + Math.cos(t) * RX, y: a.g.y + Math.sin(t) * RY }; }
    const c = ctrl(a, b), v = 1 - u;
    return { x: v * v * a.x + 2 * v * u * c.x + u * u * b.x, y: v * v * a.y + 2 * v * u * c.y + u * u * b.y };
  }
  function routeD(a, b) {
    if (ring(a, b)) { let d = ''; for (let k = 0; k <= 24; k++) { const p = routeAt(a, b, k / 24); d += (k ? ' L' : 'M') + p.x.toFixed(1) + ' ' + p.y.toFixed(1); } return d; }
    const c = ctrl(a, b); return `M${a.x} ${a.y} Q${c.x} ${c.y} ${b.x} ${b.y}`;
  }
  /* van Wijk & Nuij: 화면 폭 w 를 함께 보간해 '필요한 만큼만' 물러남. u(0~1)=경로 위 위치 */
  function zoomPath(w0, w1, d1) {
    const rho = 1.25, r2 = rho * rho, r4 = r2 * r2;
    if (d1 < 1) { const S = Math.log(w1 / w0) / rho; return { S: Math.abs(S), at: t => ({ u: t, w: w0 * Math.exp(rho * t * S) }) }; }
    const b0 = (w1 * w1 - w0 * w0 + r4 * d1 * d1) / (2 * w0 * r2 * d1), b1 = (w1 * w1 - w0 * w0 - r4 * d1 * d1) / (2 * w1 * r2 * d1);
    const q0 = Math.log(Math.sqrt(b0 * b0 + 1) - b0), q1 = Math.log(Math.sqrt(b1 * b1 + 1) - b1), S = (q1 - q0) / rho;
    return { S, at: t => { const s = t * S, ch = Math.cosh(q0); return { u: w0 / (r2 * d1) * (ch * Math.tanh(rho * s + q0) - Math.sinh(q0)), w: w0 * ch / Math.cosh(rho * s + q0) }; } };
  }
  let segs = [];
  function travel(a, b, dur) {
    if (fly) fly.kill();
    const to = frameCam(b), from = Object.assign({}, cam), o = { t: 0 };
    const near = ring(a, b);
    let len = 0;
    for (let k = 1; k <= 12; k++) { const p = routeAt(a, b, k / 12), q = routeAt(a, b, (k - 1) / 12); len += Math.hypot(p.x - q.x, p.y - q.y); }
    const zp = zoomPath(1920 * from.s, 1920 * to.s, len);
    dur = dur || Math.max(near ? 1.15 : 1.3, Math.min(2.6, zp.S * .55 + (near ? .5 : .6))) * (X.slow || 1);
    if (X.travel) X.travel(a, b, dur, near);
    /* 지금 구간 긋기 (앞으로 갈 때만) */
    const sg = segs[b.i], fwd = b.i === a.i + 1;
    if (sg && fwd) { sg.classList.add('done'); gsap.fromTo(sg, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: dur, ease: MO.move }); }
    fly = gsap.to(o, {
      t: 1, duration: dur, ease: MO.move, onUpdate() {
        const z = zp.at(o.t), u = Math.max(0, Math.min(1, z.u)), p = routeAt(a, b, u);
        /* 출발·도착 틀의 미세한 차이(가운데 맞춤)를 끝에서 흡수 */
        cam.x = p.x + (from.x - a.x) * (1 - o.t) + (to.x - b.x) * o.t;
        cam.y = p.y + (from.y - a.y) * (1 - o.t) + (to.y - b.y) * o.t;
        cam.s = z.w / 1920; cam.r = from.r + (to.r - from.r) * o.t;
        apply();
      },
      onComplete() { Object.assign(cam, to); apply(); },
    });
    return dur;
  }
  /* 전체 보기 ↔ 장: 단순 줌(같은 최적 경로, 곧은 길) */
  /* 멀어졌다 다가가는 비행: 배율은 로그 공간에서 잇고 가운데서 부풀림 */
  function flyTo(to, dur) {
    if (fly) fly.kill();
    const from = Object.assign({}, cam);
    const dist = Math.hypot(to.x - from.x, to.y - from.y);
    const lift = Math.min(2.2, dist / (1920 * Math.max(from.s, to.s)) * .9);
    const o = { p: 0 };
    if (!dur) { Object.assign(cam, to); apply(); return 0; }
    fly = gsap.to(o, {
      p: 1, duration: dur, ease: MO.move, onUpdate() {
        const p = o.p;
        cam.x = from.x + (to.x - from.x) * p; cam.y = from.y + (to.y - from.y) * p;
        cam.r = from.r + (to.r - from.r) * p;
        cam.s = Math.exp(Math.log(from.s) + (Math.log(to.s) - Math.log(from.s)) * p) * (1 + lift * Math.sin(Math.PI * p));
        apply();
      },
    });
    return dur;
  }
  function mark(i) {
    F.forEach(f => {
      f.el.classList.toggle('cur', f.i === i && !over);
      f.el.classList.toggle('pick', over || f.i !== i);
      gsap.to(f.s0, { autoAlpha: over || f.i === i ? 1 : .8, duration: MO.fast, overwrite: 'auto' });
    });
  }
  function setOver(on) {
    over = on;
    document.documentElement.classList.toggle('pz-over', on);
    mark(cur);
    flyTo(on ? overview() : frameCam(F[cur]), 1.4);
  }
  window.DeckBG = {
    inset: 1 / ROOM,
    persist: true,
    anims(A) {
      /* 카드: 지도 위에 스티커를 붙이듯 커다랗게 와서 딱 붙음 */
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: 1.3, rotation: 4 }, { autoAlpha: 1, scale: 1, rotation: 0, duration: MO.fast, ease: 'back.out(1.3)' }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: 1.9 }, { autoAlpha: 1, scale: 1, duration: MO.fast, ease: MO.settle }, t);
    },
    init({ slides, scroll }) {
      if (scroll) { this.persist = false; return; }
      world = $('#world');
      const ss = Array.from(slides);
      layout(ss);
      /* 원과 장 틀 만들기 */
      const svg = $('#pzpath');
      F.filter(f => f.bub).forEach(f => {
        const g = f.bub, w = 2 * (RX + 960 * ZI) + 260, h = 2 * (RY + 540 * ZI) + 300;
        g.w = w; g.h = h;
        const b = document.createElement('div'); b.className = 'pz-bub';
        Object.assign(b.style, { left: g.x - w / 2 + 'px', top: g.y - h / 2 + 'px', width: w + 'px', height: h + 'px' });
        b.style.setProperty('--c', g.c);
        /* 구분 장이 없는 묶음: 가운데에 번호·이름을 캔버스 글씨로 */
        const first = ss[g.items[0]] || {}, name = g.head >= 0 ? '' : ((first.querySelector && (first.querySelector('.kicker') || first.querySelector('.title'))) || {}).textContent || '';
        b.innerHTML = `<b>${String(g.no).padStart(2, '0')}</b>` + (g.head < 0 ? `<span>${name.replace(/[<&]/g, '').split('·')[0].trim().slice(0, 18)}</span>` : '');
        if (g.head >= 0) b.classList.add('has-head');
        world.insertBefore(b, svg);
        if (X.bubble) X.bubble(b, g);
      });
      /* 지나가는 길: 장 순서대로 점선 곡선 */
      svg.innerHTML = F.map((f, j) => j ? `<path class="base" d="${routeD(F[j - 1], f)}"/>` : '').join('') + F.map((f, j) => j ? `<path class="tr" pathLength="1" d="${routeD(F[j - 1], f)}"/>` : '<g></g>').join('');
      segs = [null].concat(Array.from(svg.querySelectorAll('path.tr')));
      F.forEach(f => {
        const w = document.createElement('div'); w.className = 'pz-f' + (f.big ? ' big' : '') + (f.head ? ' head' : '');
        w.style.transform = `translate(${f.x - 960}px,${f.y - 540}px) rotate(${f.r}deg) scale(${f.z})`;
        if (f.c) w.style.setProperty('--c', f.c);
        f.s.parentNode.insertBefore(w, f.s); w.appendChild(f.s);
        world.appendChild(w);
        if (f.c) f.s.style.setProperty('--c', f.c);
        f.el = w; f.s0 = f.s;
        /* 장 틀을 누르면 그 장으로 */
        w.addEventListener('click', e => {
          if (!w.classList.contains('pick')) return;
          e.stopPropagation();
          if (over) { over = false; document.documentElement.classList.remove('pz-over'); }
          if (f.i === Deck.cur) { setOver(false); return; }
          Deck.go(f.i);
        });
      });
      /* 모든 장을 완성 상태로 그려 둠 (주변에 보이도록). 들어갈 때 엔진이 처음부터 다시 재생 */
      ss.forEach((s, i) => { const tl = Deck.build(i); tl.progress(1); s.querySelectorAll('[data-a]').forEach(el => el._finish && el._finish()); gsap.set(s, { autoAlpha: .8 }); });
      if (X.ready) X.ready(F);
      $('#pzhint').textContent = (window.DECK || {}).lang ? 'Overview — click a slide to go there, O to return' : '전체 보기 — 장을 누르면 그곳으로, O 키로 돌아가기';
      Object.assign(cam, overview()); apply();
      addEventListener('keydown', e => { if ((e.key === 'o' || e.key === 'O') && !e.metaKey && !e.ctrlKey) { e.stopImmediatePropagation(); setOver(!over); } }, true);
      /* 휠: 잠깐 둘러보기(커서 쪽으로 확대·축소). 키를 누르면 제자리 */
      document.getElementById('stage').addEventListener('wheel', e => {
        e.preventDefault();
        if (fly) fly.kill();
        const r = document.getElementById('stage').getBoundingClientRect(), k = r.width / 1920;
        const sx = (e.clientX - r.left) / k - 960, sy = (e.clientY - r.top) / k - 540;
        const f = Math.exp(e.deltaY * .0015);
        cam.x += sx * cam.s * (1 - f); cam.y += sy * cam.s * (1 - f); cam.s *= f; apply();
        document.documentElement.classList.add('pz-over'); over = true; mark(cur);
      }, { passive: false });
    },
    intro(done) {
      /* 전체 지도 → 표지 */
      mark(0);
      if (window.DECK && DECK.intro === false) { flyTo(frameCam(F[0]), 0); done(); return null; }
      flyTo(frameCam(F[0]), 2.4);
      return gsap.delayedCall(1.8, done);  /* 한 줄이 먼저 그어지고 글이 뒤따르므로 그만큼 일찍 */
    },
    go(i, N, dir, instant) {
      const prev = cur;
      cur = i;
      if (!world) return 0;
      /* 첫 장은 intro 가 전체 지도에서 날아옴 */
      if (first) { first = false; if (i === 0 && !instant) { mark(0); return 0; } }
      const was = over;
      over = false; document.documentElement.classList.remove('pz-over');
      mark(i);
      segs.forEach((sg, k) => sg && sg.classList.toggle('done', k < i || (k === i && (instant || i < prev || was))));
      segs.forEach((sg, k) => sg && k !== i && gsap.set(sg, { strokeDashoffset: 0 }));
      if (instant && !was) return flyTo(frameCam(F[i]), 0);
      if (was || Math.abs(i - prev) !== 1 || !F[prev]) return flyTo(frameCam(F[i]), F[i].head || was ? 2 : 1.6);
      return travel(F[prev], F[i]);
    },
    swap(T, out, inn, dir, tin) {
      T.set(inn, { autoAlpha: 1 }, 0);
    },
  };
})();
