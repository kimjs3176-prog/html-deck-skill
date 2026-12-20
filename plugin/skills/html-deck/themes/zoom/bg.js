/* 줌 캔버스: 모든 장을 큰 캔버스 한 장에 늘어놓고 카메라가 장 사이를 날아감.
   - 표지·목차 같은 '부 앞' 장은 가운데, 부(구분 장)는 둘레의 색 원, 그 부의 내용 장은 원 안에 작게
   - 장 사이 이동: 두 장이 함께 보이도록 멀어졌다가(줌 아웃) 다음 장으로 다가감(줌 인) + 살짝 회전
   - 시작: 전체 지도에서 표지로 다가감 · O 키: 전체 보기 / 다시 O 또는 장 선택으로 돌아옴
   - 엔진의 BG.persist: 장을 숨기지 않음(지나간 장·다음 장이 주변에 보임) */
(function () {
  const COLORS = ['#E4572E', '#2E86AB', '#F3A712', '#6A994E', '#8E5BD6', '#D1495B'];
  let first = true, F = [], world, cam = { x: 960, y: 540, s: 1, r: 0 }, cur = 0, over = false, fly = null, bbox = null;
  const $ = s => document.querySelector(s);
  function apply() {
    /* 화면 가운데(960,540)에 캔버스의 (x,y)가 오도록, 배율 1/s, 회전 -r */
    world.style.transform = `translate(960px,540px) rotate(${-cam.r}deg) scale(${1 / cam.s}) translate(${-cam.x}px,${-cam.y}px)`;
  }
  function layout(slides) {
    const secIdx = slides.map(s => s.dataset.layout === 'section');
    const nsec = secIdx.filter(Boolean).length;
    const R = nsec ? 3400 + nsec * 260 : 0;
    let k = -1, inSec = [], pre = [];
    F = slides.map((s, i) => ({ s, i, sec: -1 }));
    slides.forEach((s, i) => { if (secIdx[i]) { k++; inSec[k] = []; F[i].sec = k; F[i].head = true; } else if (k < 0 || s.dataset.layout === 'ending') pre.push(i); else { inSec[k].push(i); F[i].sec = k; } });
    /* 가운데: 표지·목차·마무리 — 위에서 아래로 */
    pre.forEach((i, j) => { const lay = slides[i].dataset.layout; Object.assign(F[i], { x: 0, y: j === 0 ? 0 : 1150 + (j - 1) * 820, z: j === 0 ? 1.25 : .62, r: 0, big: lay === 'cover' }); });
    /* 둘레: 부마다 원 하나, 원 안에 구분 장(크게) + 내용 장(작게, 고리 모양) */
    for (let q = 0; q < nsec; q++) {
      const a = -Math.PI / 2 + Math.PI / Math.max(nsec, 2) * .5 + (2 * Math.PI * q) / nsec;
      const cx = Math.cos(a) * R, cy = Math.sin(a) * R * .78;
      const items = inSec[q], m = items.length;
      const head = F.find(f => f.head && f.sec === q);
      const ring = m ? 980 + m * 70 : 0;
      Object.assign(head, { x: cx, y: cy, z: .72, r: (q % 2 ? 4 : -4), c: COLORS[q % COLORS.length] });
      items.forEach((i, j) => {
        const b = a + Math.PI + (j - (m - 1) / 2) * (Math.PI * 1.45 / Math.max(m, 2)) + Math.PI;
        Object.assign(F[i], { x: cx + Math.cos(b) * ring, y: cy + Math.sin(b) * ring * .8, z: .44, r: ((i * 37) % 11) - 5, c: head.c });
      });
      head.bub = { x: cx, y: cy, R: ring + 620 };
    }
  }
  /* 장 둘레가 조금 보이게(이웃 장이 살짝 비치도록) 6% 물러서서 */
  function frameCam(f) { return { x: f.x, y: f.y, s: f.z * 1.06, r: f.r }; }
  function overview() {
    const pad = 900;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    F.forEach(f => { const w = f.bub ? Math.max(f.bub.R, 960 * f.z) : 960 * f.z, h = f.bub ? Math.max(f.bub.R, 540 * f.z) : 540 * f.z; x0 = Math.min(x0, f.x - w); x1 = Math.max(x1, f.x + w); y0 = Math.min(y0, f.y - h); y1 = Math.max(y1, f.y + h); });
    return { x: (x0 + x1) / 2, y: (y0 + y1) / 2, s: Math.max((x1 - x0 + pad) / 1920, (y1 - y0 + pad) / 1080), r: 0 };
  }
  /* 멀어졌다 다가가는 비행: 배율은 로그 공간에서 잇고 가운데서 부풀림 */
  function flyTo(to, dur) {
    if (fly) fly.kill();
    const from = Object.assign({}, cam);
    const dist = Math.hypot(to.x - from.x, to.y - from.y);
    const lift = Math.min(2.2, dist / (1920 * Math.max(from.s, to.s)) * .9);
    const o = { p: 0 };
    if (!dur) { Object.assign(cam, to); apply(); return 0; }
    fly = gsap.to(o, {
      p: 1, duration: dur, ease: 'power2.inOut', onUpdate() {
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
      gsap.to(f.s0, { autoAlpha: over || f.i === i ? 1 : .55, duration: .6, overwrite: 'auto' });
    });
  }
  function setOver(on) {
    over = on;
    document.documentElement.classList.toggle('pz-over', on);
    mark(cur);
    flyTo(on ? overview() : frameCam(F[cur]), 1.4);
  }
  window.DeckBG = {
    persist: true,
    init({ slides, scroll }) {
      if (scroll) { this.persist = false; return; }
      world = $('#world');
      const ss = Array.from(slides);
      layout(ss);
      /* 원과 장 틀 만들기 */
      const svg = $('#pzpath');
      F.filter(f => f.bub).forEach(f => {
        const b = document.createElement('div'); b.className = 'pz-bub';
        Object.assign(b.style, { left: f.bub.x - f.bub.R + 'px', top: f.bub.y - f.bub.R + 'px', width: 2 * f.bub.R + 'px', height: 2 * f.bub.R + 'px' });
        b.style.setProperty('--c', f.c);
        world.insertBefore(b, svg.nextSibling);
      });
      /* 지나가는 길: 장 순서대로 점선 곡선 */
      let d = '';
      F.forEach((f, j) => { if (!j) { d = `M${f.x} ${f.y}`; return; } const p = F[j - 1], mx = (p.x + f.x) / 2 + (f.y - p.y) * .18, my = (p.y + f.y) / 2 - (f.x - p.x) * .18; d += ` Q${mx} ${my} ${f.x} ${f.y}`; });
      svg.innerHTML = `<path d="${d}"/>`;
      F.forEach(f => {
        const w = document.createElement('div'); w.className = 'pz-f' + (f.big ? ' big' : '');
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
      ss.forEach((s, i) => { const tl = Deck.build(i); tl.progress(1); s.querySelectorAll('[data-a]').forEach(el => el._finish && el._finish()); gsap.set(s, { autoAlpha: .55 }); });
      $('#pzhint').textContent = '전체 보기 — 장을 누르면 그곳으로, O 키로 돌아가기';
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
      flyTo(frameCam(F[0]), 2.4);
      return gsap.delayedCall(2.1, done);
    },
    go(i, N, dir, instant) {
      cur = i;
      if (!world) return 0;
      /* 첫 장은 intro 가 전체 지도에서 날아옴 */
      if (first) { first = false; if (i === 0 && !instant) { mark(0); return 0; } }
      const was = over;
      over = false; document.documentElement.classList.remove('pz-over');
      mark(i);
      if (instant && !was) return flyTo(frameCam(F[i]), 0);
      return flyTo(frameCam(F[i]), F[i].head || was ? 2 : 1.6);
    },
    swap(T, out, inn, dir, tin) {
      T.set(inn, { autoAlpha: 1 }, 0);
    },
  };
})();
