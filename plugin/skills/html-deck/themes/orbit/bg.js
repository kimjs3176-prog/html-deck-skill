/* 궤도(은하): 검은 우주 + 빛줄기 + 표지·마무리의 빛 고리. 위쪽 단원 메뉴 막대(단원 장에서 자동으로 만듦).
   - 처음 열 때(intro): 빛 고리가 작게 켜졌다 퍼지며 열리고, 그 뒤 표지 제목이 올라옴
   - 장 이동: 살짝 커졌던 장이 제자리로(원본의 scale 1.035 → 1), 흐림이 걷힘
   - 메뉴: 지금 단원이 흰 알약으로 켜지고, 누르면 그 단원 첫 장으로 감 */
(function () {
  let N = 1, kinds = [], secs = [], nav = null, ring = null;
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function ringTo(on, dur) {
    if (!ring) return;
    gsap.to(ring, { autoAlpha: on ? 1 : 0, scale: on ? 1 : .75, duration: dur, ease: on ? MO.settle : MO.move, overwrite: 'auto' });
  }
  function mkNav(all) {
    secs = [];
    all.forEach((s, i) => { if (s.dataset.layout === 'section') secs.push({ i, t: s.dataset.title || '' }); });
    if (!secs.length) return;
    nav = document.createElement('nav'); nav.id = 'obnav'; nav.setAttribute('aria-label', (window.DECK || {}).lang ? 'Sections' : '단원 메뉴');
    const tt = (document.title || '').trim();
    nav.innerHTML = `<button type="button" class="lg" data-go="0"><i></i>${tt.replace(/[<>&]/g, '').slice(0, 18)}</button><span class="nv">` +
      secs.map((x, j) => `<button type="button" data-go="${x.i}"><em>${j + 1}</em>${x.t.replace(/[<>&]/g, '').replace(/^\d+\s*/, '').slice(0, 14)}</button>`).join('') +
      '</span><span class="live"></span>';
    (document.getElementById('stage') || document.body).appendChild(nav);
    nav.addEventListener('click', e => { const b = e.target.closest('button'); if (!b || !window.Deck) return; e.stopPropagation(); Deck.jump(+b.dataset.go); });
    nav.addEventListener('keydown', e => e.stopPropagation());
  }
  window.DeckBG = {
    ruler: false,      /* 위쪽 줄에 단원 이름이 있음 */
    init({ slides }) {
      const all = Array.from(slides || document.querySelectorAll('.slide'));
      N = all.length; kinds = all.map(s => s.dataset.layout || '');
      ring = document.querySelector('#ob .obring');
      mkNav(all);
      /* 단원 장(원안): 'PART 0N' 꼬리표와 빛나는 막대를 더함 */
      let sn = 0;
      all.forEach(s => {
        if (s.dataset.layout !== 'section') return; sn++;
        const t = s.querySelector('.title'); if (!t || s.querySelector('.k1')) return;
        const k = document.createElement('div'); k.className = 'k1'; k.dataset.a = 'fade'; const no = ((s.querySelector('.no') || {}).textContent || '').trim(); k.textContent = 'PART ' + (/^\d{1,2}$/.test(no) ? no.padStart(2, '0') : String(sn).padStart(2, '0'));
        t.before(k);
        const b = document.createElement('i'); b.className = 'bar1'; b.dataset.a = 'bar'; b.dataset.step = '0';
        (s.querySelector('.lead') || t).after(b);
      });
    },
    anims(A) {
      /* 원안: 표지 큰 글자는 아래에서 위로 드러나고, 단원 번호는 살짝 크게 있다가 제자리로, 막대는 가운데서 뻗음 */
      const L = A.lines;
      A.lines = (tl, el, t) => el.closest('.L-cover') ? tl.fromTo(el, { autoAlpha: 1, clipPath: 'inset(0 0 100% 0)' }, { clipPath: 'inset(0 0 -10% 0)', duration: MO.long, ease: MO.settle, clearProps: 'clipPath' }, t) : L(tl, el, t);
      const C = A.chars;
      A.chars = (tl, el, t) => el.closest('.L-section') ? tl.fromTo(el, { autoAlpha: 0, scale: 1.15 }, { autoAlpha: 1, scale: 1, duration: MO.long, ease: MO.settle }, t) : C(tl, el, t);
      A.bar = (tl, el, t) => tl.fromTo(el, { autoAlpha: 1, scaleX: 0, transformOrigin: '0 50%' }, { scaleX: +(el.dataset.v || 1), duration: MO.long, ease: MO.settle }, t + .6);
    },
    intro(done) {
      if (window.DECK && DECK.intro === false || RM || !ring) { ringTo(kinds[0] === 'cover', 0); done(); return null; }
      const tl = gsap.timeline();
      tl.fromTo(ring, { autoAlpha: 0, scale: .35, rotate: -40 }, { autoAlpha: 1, scale: 1.08, rotate: 0, duration: MO.long, ease: MO.settle }, .15)
        .to(ring, { scale: 1, duration: MO.slow, ease: MO.move }, 1.2)
        .fromTo('#ob .glows', { autoAlpha: 0 }, { autoAlpha: 1, duration: MO.long, ease: MO.soft }, 0);
      if (nav) tl.fromTo(nav, { autoAlpha: 0, y: -24 }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.enter }, .9);
      tl.call(done, null, 1.0);
      return tl;
    },
    go(i, n, dir, instant) {
      const k = kinds[i];
      ringTo(k === 'cover' || k === 'ending', instant ? 0 : MO.slow);
      document.documentElement.style.setProperty('--obp', (N > 1 ? i / (N - 1) * 100 : 100).toFixed(1) + '%');
      if (nav) {
        let cur = -1; secs.forEach((x, j) => { if (x.i <= i) cur = j; });
        nav.querySelectorAll('.nv button').forEach((b, j) => { b.classList.toggle('on', j === cur); b.toggleAttribute('aria-current', j === cur); });
        nav.querySelector('.live').textContent = `${String(i + 1).padStart(2, '0')} / ${String(N).padStart(2, '0')}`;
      }
      return instant ? 0 : .35;
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, filter: 'blur(8px)', duration: MO.quick, ease: MO.exit, clearProps: 'filter' }, 0);
      T.fromTo(inn, { autoAlpha: 0, scale: 1.035, filter: 'blur(10px)' }, { autoAlpha: 1, scale: 1, filter: 'blur(0px)', duration: MO.slow, ease: MO.settle, clearProps: 'transform,filter' }, tin);
    },
  };
})();
