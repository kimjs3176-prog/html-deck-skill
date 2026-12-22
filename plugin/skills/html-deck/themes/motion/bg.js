/* 카메라 워크: 발표 전체를 하나의 촬영처럼 다룸.
   - 샷: 레이아웃마다 카메라 움직임이 정해져 있고(SHOT), 배경(원근 바닥·빛 알갱이)과 장 바꿈이 같은 방향으로 움직임
   - 처음 열 때: 위아래 띠와 조리개가 함께 열림
   - 구분 장: 색 띠 세 줄이 화면을 쓸고 지나감 · 한 문장 장: 화면 전체가 강조색
   - 장 안: 카드는 깊은 곳에서 날아오고, 강조 카드는 빛이 테두리를 한 바퀴, 큰 숫자는 선이 터짐 (모두 한 번)
   카메라 자리는 장 번호로 미리 계산해 두어 되돌아가거나 건너뛰어도 같은 화면이 나온다. */
(function () {
  const QS = new URLSearchParams(location.search);
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches || QS.has('still') || QS.has('print');
  const $ = s => document.querySelector(s), two = n => String(n).padStart(2, '0');
  const SVG = 'http://www.w3.org/2000/svg';
  /* 샷 = [앞뒤(z), 옆(x), 높이(h)] */
  const SHOTS = {
    in: [5, 0, 0], out: [-4, 0, .5], right: [1, 5, 0], left: [1, -5, 0],
    up: [2, 0, .9], dutch: [2, 2, 0], whip: [7, 0, 0], focus: [1, 0, 0],
  };
  const SHOT = {
    cover: 'out', section: 'whip', ending: 'out', big: 'in', spotlight: 'in', quote: 'focus', question: 'focus', stats: 'out', agenda: 'up',
    cards: 'up', plan: 'right', steps: 'right', compare: 'dutch', table: 'up', photos: 'left', search: 'in', network: 'out', embed: 'in', org: 'out',
  };
  const BARS = { cover: 78, section: 78, question: 78, ending: 78 };
  const cam = { x: 0, z: 0, h: 1.5, roll: 0, focus: 9 };
  const iris = { a: 0, r: 0 };
  let kinds = [], shots = [], spots = [], front = null, blades = [], ctx = null, dust = [], accent = '#FFB000', live = false, last = 0;

  /* ---------- 배경: 원근 바닥 + 초점이 맞거나 흐린 빛 알갱이 ---------- */
  function draw(time) {
    if (!ctx) return;
    const W = 1920, H = 1080, F = 1050, hy = 600;
    const drift = live ? Math.sin(time * .25) * .18 : 0, cx = cam.x + drift, far = 34;
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, W, H);
    ctx.translate(W / 2, hy); ctx.rotate(cam.roll); ctx.lineWidth = 1.6;
    const px = (x, z) => (x - cx) * F / z, py = z => cam.h * F / z;
    const floor = ctx.createLinearGradient(0, py(far), 0, H - hy + 60);
    floor.addColorStop(0, 'rgba(170,182,210,0)'); floor.addColorStop(.35, 'rgba(170,182,210,.26)'); floor.addColorStop(1, 'rgba(170,182,210,.34)');
    ctx.strokeStyle = floor; ctx.beginPath();
    const x0 = Math.round(cx / 2) * 2;
    for (let j = -17; j <= 17; j++) { const x = x0 + j * 2; ctx.moveTo(px(x, 2), py(2)); ctx.lineTo(px(x, far), py(far)); }
    const off = ((cam.z % 2) + 2) % 2;
    for (let z = 2 - off; z < far; z += 2) if (z > 1.4) { ctx.moveTo(-1200, py(z)); ctx.lineTo(1200, py(z)); }
    ctx.stroke();
    for (const d of dust) {
      const z = 1.2 + ((d.z - cam.z) % far + far) % far;
      const x = (((d.x - cx) + 15) % 30 + 30) % 30 - 15, X = x * F / z, Y = (cam.h - d.y) * F / z;
      if (Math.abs(X) > 1050 || Y < -700 || Y > 560) continue;
      const soft = Math.min(1, Math.abs(z - cam.focus) / 9), r = Math.min(46, (d.r * F / z) * (1 + soft * 2.4));
      ctx.globalAlpha = (d.hot ? .75 : .5) * (1 - soft * .86) * Math.min(1, (far - z) / 8);
      ctx.fillStyle = d.hot ? accent : '#C9D2E6';
      ctx.beginPath(); ctx.arc(X, Y, r, 0, 6.2832); ctx.fill();
    }
    ctx.globalAlpha = 1;
  }
  function setIris() { blades.forEach((g, j) => g.setAttribute('transform', `rotate(${(iris.r + j * 45).toFixed(2)}) translate(${iris.a.toFixed(2)} 0)`)); }
  function mkLens() {
    const tk = $('#mo .tk'), bl = $('#mo .bl');
    for (let j = 0; j < 72; j++) {
      const l = document.createElementNS(SVG, 'line'), m = j % 9 === 0;
      l.setAttribute('x1', 268); l.setAttribute('x2', m ? 298 : 282); l.setAttribute('transform', `rotate(${j * 5})`);
      if (j % 18 === 0) l.setAttribute('class', 'm');
      tk.appendChild(l);
    }
    for (let j = 0; j < 8; j++) {
      const g = document.createElementNS(SVG, 'g'), r = document.createElementNS(SVG, 'rect');
      r.setAttribute('y', -420); r.setAttribute('width', 420); r.setAttribute('height', 840);
      g.appendChild(r); bl.appendChild(g); blades.push(g);
    }
    setIris();
  }
  function mkBurst(host) {
    const s = document.createElementNS(SVG, 'svg'); s.setAttribute('class', 'burst'); s.setAttribute('viewBox', '-750 -750 1500 1500'); s.setAttribute('aria-hidden', 'true');
    for (let j = 0; j < 20; j++) {
      const g = document.createElementNS(SVG, 'g'), l = document.createElementNS(SVG, 'line');
      g.setAttribute('transform', `rotate(${j * 18 + 9})`); l.setAttribute('x1', 0); l.setAttribute('x2', j % 2 ? 70 : 130);
      g.appendChild(l); s.appendChild(g);
    }
    const c = document.createElementNS(SVG, 'circle'); c.setAttribute('r', 300); s.appendChild(c);
    host.appendChild(s); return s;
  }
  const bars = (h, d, ease) => { gsap.to('#mof .bar.t', { y: h, duration: d, ease, overwrite: 'auto' }); gsap.to('#mof .bar.b', { y: -h, duration: d, ease, overwrite: 'auto' }); };

  window.DeckBG = {
    init({ slides }) {
      const all = Array.from(slides || document.querySelectorAll('.slide'));
      kinds = all.map(s => s.dataset.layout || '');
      let alt = 0; const p = { x: 0, z: 0, h: 1.5 };
      shots = kinds.map(k => SHOT[k] || ['left', 'in', 'right', 'out'][alt++ % 4]);
      spots = shots.map(s => { const [z, x, h] = SHOTS[s]; p.x += x; p.z += z; p.h = 1.5 + h; return { ...p }; });
      const cv = $('#mo canvas'); ctx = document.documentElement.classList.contains('flat') ? null : cv.getContext('2d');
      accent = getComputedStyle(document.documentElement).getPropertyValue('--ac1').trim() || accent;
      let s = 7; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647;
      dust = Array.from({ length: 90 }, (_, j) => ({ x: rnd() * 30, y: rnd() * 6 - .6, z: rnd() * 34, r: .014 + rnd() * .03, hot: j % 9 === 0 }));
      mkLens();
      if (all[0] && all[0].querySelector('.orb')) $('#mo').classList.add('ring');
      front = document.createElement('div'); front.id = 'mof'; front.setAttribute('aria-hidden', 'true');
      front.innerHTML = '<div class="bar t"></div><div class="bar b"></div><section class="st"></section><section class="st"></section><section class="st"></section><div class="cn"><i></i><i></i><i></i><i></i></div>';
      ($('#stage') || document.body).appendChild(front);
      /* 강조 카드의 테두리 빛, 큰 숫자의 터지는 선 */
      all.forEach(el => {
        el.querySelectorAll('.card.deck.hot').forEach(c => { const t = document.createElement('i'); t.className = 'tr'; c.appendChild(t); });
        if (el.dataset.layout === 'big') { const b = el.querySelector('.big'); if (b) mkBurst(b); }
      });
      live = !RM && document.documentElement.dataset.mode === 'present';
      if (live) gsap.ticker.add(t => { if (t - last > .03) { last = t; draw(t); } });
      else draw(0);
    },
    anims(A) {
      const count = A.count;
      A.up = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 56 }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.settle }, t);
      /* 카드: 깊은 곳에서 좌우 번갈아 날아와 제자리에 */
      A.flip = (tl, el, t) => {
        const j = el.parentElement ? Array.from(el.parentElement.children).indexOf(el) : 0;
        return tl.fromTo(el, { autoAlpha: 0, z: -700, y: 130, rotationX: -24, rotationY: j % 2 ? -22 : 22, transformPerspective: 1300 },
          { autoAlpha: 1, z: 0, y: 0, rotationX: 0, rotationY: 0, duration: MO.slow, ease: MO.settle }, t);
      };
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: .4 }, { autoAlpha: 1, scale: 1, duration: MO.base, ease: 'back.out(2.2)' }, t);
      /* 숫자: 세는 동안 화면 쪽으로 다가왔다가 자리 잡음 */
      A.count = (tl, el, t) => {
        const v = el.closest('.v');
        if (v && !v.dataset.a) tl.fromTo(v, { scale: .72, transformOrigin: el.closest('.L-big') ? '50% 60%' : '0% 60%' }, { scale: 1, duration: MO.long, ease: MO.settle }, t);
        return count(tl, el, t);
      };
    },
    slideTimeline(tl, i, N, s) {
      s.querySelectorAll('.card.deck>.tr').forEach(r => {
        const at = (tl.labels['S' + (r.parentElement.dataset.step || 0)] ?? 0) + .9;
        tl.fromTo(r, { '--a': '0deg', autoAlpha: 1 }, { '--a': '360deg', duration: MO.long, ease: MO.move, immediateRender: false }, at)
          .to(r, { autoAlpha: 0, duration: MO.quick }, at + 1.2);
      });
      const b = s.querySelector('.burst');
      if (b) {
        const at = .75, L = b.querySelectorAll('line');
        tl.fromTo(b, { autoAlpha: 1 }, { autoAlpha: 0, duration: MO.fast, ease: MO.exit, immediateRender: false }, at + .55)
          .set(b, { autoAlpha: 1 }, at)
          .fromTo(L, { x: 300, scaleX: 0 }, { x: 610, scaleX: 1, duration: MO.slow, ease: MO.settle }, at)
          .fromTo(b.querySelector('circle'), { attr: { r: 240 } }, { attr: { r: 620 }, duration: MO.slow, ease: MO.settle }, at);
      }
    },
    intro(done) {
      if ((window.DECK && DECK.intro === false) || RM || kinds[0] !== 'cover') { done(); return null; }
      const tl = gsap.timeline(), to = spots[0];
      gsap.killTweensOf(['#mof .bar.t', '#mof .bar.b', '#mo .lens', cam, iris]);
      tl.fromTo('#mof .bar.t', { y: 540 }, { y: 78, duration: MO.slow, ease: MO.wipe }, 0)
        .fromTo('#mof .bar.b', { y: -540 }, { y: -78, duration: MO.slow, ease: MO.wipe }, 0)
        .fromTo(cam, { x: to.x, z: to.z + 9, h: 3.2, roll: -.05 }, { ...to, roll: 0, duration: MO.cam, ease: MO.settle }, .2)
        .fromTo('#mo .lens', { autoAlpha: 0, scale: .7, rotation: -60 }, { autoAlpha: 1, scale: 1, rotation: 0, duration: MO.long, ease: MO.settle, transformOrigin: '50% 50%' }, .45)
        .fromTo(iris, { a: 0, r: -70 }, { a: 104, r: 20, duration: MO.long, ease: MO.wipe, onUpdate: setIris }, .5)
        .fromTo('#mof .cn', { autoAlpha: 0 }, { autoAlpha: 1, duration: MO.fast }, 1.1)
        .call(done, null, 1.15);
      return tl;
    },
    go(i, n, dir, instant) {
      const k = kinds[i], sh = shots[i], to = spots[i], d = instant ? 0 : 1, at = v => instant ? 0 : v, whip = sh === 'whip';
      if (instant) {                       /* 건너뛰면 도중에 멈춘 띠·장 위치를 되돌림 */
        gsap.killTweensOf([cam, iris]); gsap.set('#mof .st', { autoAlpha: 0 }); gsap.set('#mof .cn', { autoAlpha: 1, scale: 1 }); gsap.set('.slide', { x: 0, y: 0, scale: 1, rotation: 0 });
      }
      gsap.to(cam, { ...to, duration: at(MO.long), ease: whip ? MO.wipe : MO.settle, overwrite: 'auto', onUpdate: live ? null : () => draw(0) });
      if (d && sh === 'dutch') gsap.fromTo(cam, { roll: -.07 * dir }, { roll: 0, duration: MO.long, ease: MO.settle });
      if (d && sh === 'focus') gsap.fromTo(cam, { focus: 1 }, { focus: 9, duration: MO.cam, ease: MO.move });
      if (instant) { Object.assign(cam, to, { roll: 0, focus: 9 }); draw(0); }
      bars(BARS[k] || 0, at(MO.slow), MO.wipe);
      /* 조리개: 표지에서 열리고, 마무리에서 오른쪽 끝에서 닫힘 */
      const lens = k === 'cover' || k === 'ending', end = k === 'ending';
      gsap.to('#mo .lens', { autoAlpha: lens ? (end ? .5 : 1) : 0, x: end ? 200 : 0, scale: lens ? 1 : 1.5, rotation: 0, transformOrigin: '50% 50%', duration: at(MO.base), ease: MO.enter, overwrite: 'auto' });
      gsap.to(iris, { a: end ? 26 : lens ? 104 : 160, r: end ? 110 : 20, duration: at(MO.cam), ease: MO.wipe, onUpdate: setIris, overwrite: 'auto' });
      if (instant) { iris.a = end ? 26 : 104; iris.r = end ? 110 : 20; setIris(); }
      gsap.to('#mo .flood', { autoAlpha: k === 'quote' ? 1 : 0, duration: at(MO.quick), ease: MO.move, overwrite: 'auto' });
      const g = $('#mo .gh'), on = !BARS[k] && !['big', 'quote', 'spotlight', 'org', 'embed'].includes(k);
      if (on) g.textContent = two(i + 1);
      if (on && d) gsap.fromTo(g, { autoAlpha: 0, scale: 1.25 }, { autoAlpha: 1, scale: 1, duration: MO.long, delay: .2, ease: MO.settle, overwrite: true });
      else gsap.to(g, { autoAlpha: on ? 1 : 0, scale: 1, duration: at(MO.quick), overwrite: true });
      if (d) gsap.fromTo('#mof .cn', { scale: sh === 'out' ? .965 : 1.035 }, { scale: 1, duration: MO.slow, ease: MO.settle, overwrite: 'auto' });
      return instant ? 0 : whip ? 1.05 : .65;
    },
    swap(T, out, inn, dir, tin) {
      const sh = shots[Array.from(document.querySelectorAll('.slide')).indexOf(dir > 0 ? inn : out)], s = dir;
      if (sh === 'whip') {
        T.set('#mof .st', { autoAlpha: 1, transformOrigin: s > 0 ? '0% 50%' : '100% 50%' }, 0)
          .fromTo('#mof .st', { scaleX: 0 }, { scaleX: 1, duration: MO.quick, stagger: .06, ease: MO.draw }, 0)
          .set(out, { autoAlpha: 0 }, tin).set(inn, { autoAlpha: 1 }, tin)
          .set('#mof .st', { transformOrigin: s > 0 ? '100% 50%' : '0% 50%' }, tin + .02)
          .to('#mof .st', { scaleX: 0, duration: MO.fast, stagger: .06, ease: MO.draw }, tin + .04)
          .set('#mof .st', { autoAlpha: 0 });
        return;
      }
      /* 나가는 장과 들어오는 장이 카메라와 같은 방향으로 지나감 */
      const M = {
        in: [{ scale: 1 + .16 * s }, { scale: 1 - .16 * s }], out: [{ scale: 1 - .13 * s }, { scale: 1 + .15 * s }], focus: [{ scale: 1.04 }, { scale: 1.07 }],
        right: [{ x: -300 * s }, { x: 380 * s }], left: [{ x: 300 * s }, { x: -380 * s }],
        up: [{ y: -150 * s }, { y: 190 * s }], dutch: [{ rotation: 2 * s, scale: .96 }, { rotation: -3 * s, scale: 1.08, y: 40 }],
      }[sh] || [{}, {}];
      T.to(out, { ...M[0], autoAlpha: 0, duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, x: 0, y: 0, scale: 1, rotation: 0, ...M[1] }, { autoAlpha: 1, x: 0, y: 0, scale: 1, rotation: 0, duration: MO.slow, ease: MO.settle, clearProps: 'transform' }, tin);
    },
    pointer(x, y) {
      if (!live) return;
      gsap.to('#mo .lens,#mo .gh', { xPercent: (x - .5) * -4, yPercent: (y - .5) * -4, duration: MO.long, ease: MO.enter, overwrite: false });
    },
  };
})();
