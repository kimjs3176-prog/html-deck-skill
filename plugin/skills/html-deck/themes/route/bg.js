/* 길 안내 지도: 종이 지도 + 초록 면 위의 점선 길.
   - 구분 장 하나가 길 위의 정류장 하나. 표지에서 길이 그려지고, 구분 장마다 표식이 다음 정류장까지 걸어가며, 마무리에서 길 끝에 닿음
   - 정류장은 누르면 그 구분 장으로 감 (구분 장이 없으면 출발·도착만)
   - 단계(steps)의 곧은 선을 굽이치는 길로 바꿔 그림. 스크롤·인쇄에서는 초록 면을 CSS가 장마다 칠함 */
(function () {
  const QS = new URLSearchParams(location.search);
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const ROAD = 'M150 985C330 880 170 735 385 650S625 465 485 325S300 205 425 105';
  const MAP = { cover: 1, section: 1, ending: 1 };
  let kinds = [], secs = [], map = null, road, len = 1, walk = { p: 0 }, stops = [];

  const place = () => {
    const q = road.getPointAtLength(len * walk.p);
    $('.me', map).setAttribute('transform', `translate(${q.x.toFixed(1)} ${q.y.toFixed(1)})`);
    $('.gone', map).style.strokeDashoffset = 1 - walk.p;
  };
  /* i번째 장에서 표식이 설 자리: 정류장은 길을 고르게 나눈 곳 */
  const spot = j => secs.length ? (j + 1) / (secs.length + 1) : 0;
  function where(i) {
    if (kinds[i] === 'ending') return 1;
    let at = 0; secs.forEach((o, j) => { if (o.i <= i) at = spot(j); });
    return at;
  }
  function mkMap(all) {
    secs = all.map((s, i) => ({ s, i })).filter(o => o.s.dataset.layout === 'section').slice(0, 9);
    map = document.createElement('div'); map.id = 'rtm';
    map.innerHTML = `<svg viewBox="0 0 760 1080" aria-hidden="true"><defs><mask id="rtk" maskUnits="userSpaceOnUse" x="0" y="0" width="760" height="1080"><path class="gone" pathLength="1" d="${ROAD}"/></mask></defs>` +
      `<path class="road" d="${ROAD}"/><path class="lit" mask="url(#rtk)" d="${ROAD}"/><circle class="go" cx="150" cy="985" r="22"/><circle class="end" cx="425" cy="105" r="30"/><g class="me"><circle r="20"/><circle r="8"/></g></svg>`;
    $('#stage').appendChild(map);
    road = $('.road', map); len = road.getTotalLength();
    secs.forEach((o, j) => {
      const q = road.getPointAtLength(len * spot(j)), b = document.createElement('button');
      const t = (o.s.dataset.title || '').replace(/^\d+\s*/, '').trim(), left = q.x > 400;
      b.type = 'button'; b.className = 'stop' + (left ? ' l' : ''); b.title = t;
      b.style.top = q.y + 'px'; b.style[left ? 'right' : 'left'] = (left ? 760 - q.x : q.x) - 27 + 'px';
      const n = document.createElement('b'), s = document.createElement('span');
      n.textContent = j + 1; s.textContent = t.length > 12 ? t.slice(0, 11) + '…' : t;
      b.append(n, s); b.addEventListener('click', e => { e.stopPropagation(); if (window.Deck) Deck.jump(o.i); });
      b.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') e.stopPropagation(); });
      map.appendChild(b); stops.push(b);
    });
    gsap.set(map, { xPercent: 100, autoAlpha: 1 });
    place();
  }
  /* 단계: 곧은 선 → 위아래로 굽이치는 길 */
  function bend(s) {
    const box = $('.tline', s), rail = $('.rail', s); if (!box || !rail) return;
    const st = $$('.st', box), n = st.length, W = 1620, done = $('.done', rail);
    const x = k => W * (k + .5) / n, y = k => k % 2 ? 340 : 240;
    const path = m => { let d = `M${x(0)} ${y(0)}`; for (let k = 1; k <= m; k++) { const c = (x(k - 1) + x(k)) / 2; d += `C${c} ${y(k - 1)} ${c} ${y(k)} ${x(k)} ${y(k)}`; } return d; };
    let last = -1; st.forEach((e, k) => { if (e.matches('.s-done,.s-now')) last = k; });
    rail.setAttribute('viewBox', `0 0 ${W} 580`);
    rail.innerHTML = `<path class="rd" d="${path(n - 1)}"/>` + (done && last > 0 ? `<path class="dn" d="${path(last)}"/>` : '');
    box.classList.add('bent');
  }

  window.DeckBG = {
    ruler: false,      /* 구분 장에 노선도가 있음 */
    init({ slides }) {
      const all = Array.from(slides || document.querySelectorAll('.slide'));
      kinds = all.map(s => s.dataset.layout || '');
      all.filter(s => s.dataset.layout === 'steps').forEach(bend);
      if (!QS.has('scroll') && !QS.has('print')) mkMap(all);
    },
    anims(A) {
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: .6 }, { autoAlpha: 1, scale: 1, duration: MO.fast, ease: 'back.out(1.8)' }, t);
      A.left = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, x: -40 }, { autoAlpha: 1, x: 0, duration: MO.base, ease: MO.settle }, t);
    },
    /* 오프닝: 초록 면이 밀려 들어오고 출발점에서 도착점까지 길이 그려짐 */
    intro(done) {
      if ((window.DECK && DECK.intro === false) || RM || !map || kinds[0] !== 'cover') { done(); return null; }
      const tl = gsap.timeline(), o = { p: 0 }, r = $('.road', map);
      tl.fromTo('#rt .topo', { autoAlpha: 0 }, { autoAlpha: 1, duration: MO.slow, ease: MO.soft }, 0)
        .fromTo(map, { xPercent: 100, autoAlpha: 1 }, { xPercent: 0, duration: MO.slow, ease: MO.wipe }, 0)
        .fromTo($('.go', map), { scale: 0, transformOrigin: '50% 50%' }, { scale: 1, duration: MO.quick, ease: 'back.out(2)' }, .7)
        .fromTo(r, { clipPath: 'inset(100% 0% 0% 0%)' }, { clipPath: 'inset(0% 0% 0% 0%)', duration: MO.slow, ease: MO.move, clearProps: 'clipPath' }, .75)
        .fromTo($('.end', map), { scale: 0, transformOrigin: '50% 50%' }, { scale: 1, duration: MO.fast, ease: 'back.out(2)' }, 1.5);
      if (stops.length) tl.fromTo(stops, { autoAlpha: 0, scale: .5 }, { autoAlpha: 1, scale: 1, duration: MO.quick, stagger: .09, ease: MO.settle }, .95);
      tl.call(done, null, .9);
      return tl;
    },
    go(i, n, dir, instant) {
      const k = kinds[i], on = !!MAP[k], d = v => instant ? 0 : v;
      gsap.to('#rt .top', { scaleX: n > 1 ? i / (n - 1) : 1, duration: d(MO.slow), ease: MO.settle, overwrite: 'auto' });
      gsap.to('#rt .topo', { x: -24 * (i % 5), y: 10 * (i % 3), autoAlpha: on || k === 'question' || k === 'big' || k === 'quote' ? 1 : .45, duration: d(MO.cam), ease: MO.settle, overwrite: 'auto' });
      if (!map) return 0;
      if (instant) { gsap.set(stops, { clearProps: 'transform' }); gsap.set($('.road', map), { clearProps: 'clipPath' }); gsap.set($$('.go,.end', map), { scale: 1 }); gsap.set(stops, { autoAlpha: 1 }); gsap.set('#rt .topo', { autoAlpha: on ? 1 : .45 }); }
      const was = map.classList.contains('on');
      map.classList.toggle('on', on);
      gsap.to(map, { xPercent: on ? 0 : 100, autoAlpha: 1, duration: d(MO.slow), ease: on ? MO.settle : MO.move, overwrite: 'auto' });
      const to = where(i), cur = secs.findIndex(o => o.i === i);
      stops.forEach((b, j) => { b.classList.toggle('now', j === cur); b.classList.toggle('past', to >= spot(j) - .001 && j !== cur); b.tabIndex = on ? 0 : -1; });
      map.dataset.at = k;
      gsap.to(walk, { p: to, duration: d(MO.cam), delay: d(was ? 0 : .3), ease: MO.move, overwrite: true, onUpdate: place, onComplete: place });
      if (instant) { walk.p = to; place(); }
      return instant ? 0 : on && !was ? .7 : .45;
    },
    /* 지도를 옆으로 넘기듯: 나가는 장은 뒤로, 새 장은 앞에서 */
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, x: dir > 0 ? -110 : 110, duration: MO.quick, ease: MO.exit, clearProps: 'transform' }, 0);
      T.fromTo(inn, { autoAlpha: 0, x: dir > 0 ? 90 : -90 }, { autoAlpha: 1, x: 0, duration: MO.base, ease: MO.settle, clearProps: 'transform' }, tin);
    },
  };
})();
