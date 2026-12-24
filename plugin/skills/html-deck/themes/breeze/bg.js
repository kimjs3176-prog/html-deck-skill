/* 맑은 유리: 흰 바탕에 옅은 빛 + 반투명 단원 메뉴 막대 + 오른쪽 위 옅은 큰 번호.
   - 처음 열 때(intro): 동심원이 퍼지고 문서·물방울이 차례로 떠오르며 메뉴 막대가 내려옴
   - 동심원: 표지에서는 오른쪽 그림 뒤, 구분·질문 장에서는 가운데로 옮겨 가고 내용 장에서는 물러남
   - 마무리: 바탕이 어두운 숲빛으로 바뀜 (스크롤·인쇄에서는 CSS가 그 장만 칠함)
   - 메뉴: 구분 장에서 자동으로 만들고, 누르면 그 단원 첫 장으로 감. 단원이 많으면 지금 단원만 이름을 보임 */
(function () {
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = s => document.querySelector(s);
  const PLAIN = { cover: 1, section: 1, question: 1, ending: 1, big: 1, quote: 1, spotlight: 1, embed: 1 };
  const two = n => String(n).padStart(2, '0');
  let kinds = [], secs = [], nav = null, art = false;

  function button(cls, to) {
    const b = document.createElement('button');
    b.type = 'button'; b.className = cls; b.dataset.go = to;
    return b;
  }
  function mkNav(all) {
    secs = all.map((s, i) => ({ s, i })).filter(o => o.s.dataset.layout === 'section');
    if (!secs.length) return;
    nav = document.createElement('nav'); nav.id = 'bznav'; nav.setAttribute('aria-label', (window.DECK || {}).lang ? 'Sections' : '단원 메뉴');
    const lg = button('lg', 0), nv = document.createElement('span'), live = document.createElement('span');
    const name = document.title.trim();
    lg.append(document.createElement('i'), name.length > 16 ? name.slice(0, 15) + '…' : name);
    nv.className = 'nv'; live.className = 'live';
    let len = 0;
    secs.forEach((o, j) => {
      const b = button('', o.i), em = document.createElement('em');
      const t = (o.s.dataset.title || '').replace(/^\d+\s*/, '').trim();
      em.textContent = two(j + 1); b.title = t;
      b.append(em, t.length > 14 ? t.slice(0, 13) + '…' : t);
      len += Math.min(t.length, 14) + 4;
      nv.appendChild(b);
    });
    nav.classList.toggle('many', len > 62);
    nav.append(lg, nv, live);
    ($('#stage') || document.body).appendChild(nav);
    nav.addEventListener('click', e => {
      const b = e.target.closest('button'); e.stopPropagation();
      if (b && window.Deck) Deck.jump(+b.dataset.go);
    });
    nav.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') e.stopPropagation(); });
  }

  window.DeckBG = {
    ruler: false,      /* 위쪽 줄에 단원 이름이 있음 */
    init({ slides }) {
      const all = Array.from(slides || document.querySelectorAll('.slide'));
      kinds = all.map(s => s.dataset.layout || '');
      /* 표지에 고리 글자(ring)가 있으면 그림 대신 그 고리를 씀 */
      art = !document.querySelector('.L-cover .orb');
      mkNav(all);
    },
    anims(A) {
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 34, scale: .965 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.slow, ease: MO.settle }, t);
    },
    intro(done) {
      if ((window.DECK && DECK.intro === false) || RM || kinds[0] !== 'cover') { done(); return null; }
      const tl = gsap.timeline();
      tl.fromTo('#bz .halo i', { scale: .3, autoAlpha: 0 }, { scale: 1, autoAlpha: (j) => [.5, .8, 1][j], duration: MO.long, stagger: -.12, ease: MO.settle }, .1);
      if (art) tl.fromTo('#bz .hero>*', { y: 70, autoAlpha: 0 }, { y: 0, autoAlpha: j => j ? 1 : .75, duration: MO.slow, stagger: .14, ease: MO.settle }, .35);
      if (nav) tl.fromTo(nav, { autoAlpha: 0, y: -24 }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.enter }, .6);
      tl.call(done, null, .9);
      return tl;
    },
    go(i, n, dir, instant) {
      const k = kinds[i], d = instant ? 0 : MO.slow, mid = k === 'section' || k === 'question', cover = k === 'cover';
      gsap.to('#bz .halo', { x: mid ? -570 : 0, scale: mid ? 1.12 : cover ? 1 : .8, autoAlpha: cover || mid ? 1 : 0, duration: d, ease: MO.wipe, overwrite: 'auto' });
      gsap.to('#bz .hero', { autoAlpha: cover && art ? 1 : 0, scale: cover ? 1 : .94, duration: d * .6, ease: MO.move, overwrite: 'auto' });
      gsap.to('#bz .night', { autoAlpha: k === 'ending' ? 1 : 0, duration: d * .8, ease: MO.move, overwrite: 'auto' });
      gsap.to('#bz .top', { scaleX: n > 1 ? i / (n - 1) : 1, duration: d, ease: MO.settle, overwrite: 'auto' });
      const g = $('#bz .gno'), on = !PLAIN[k];
      if (on) g.textContent = two(i + 1);
      if (on && !instant) gsap.fromTo(g, { autoAlpha: 0, x: 90 * (dir < 0 ? -1 : 1) }, { autoAlpha: 1, x: 0, duration: MO.long, delay: .25, ease: MO.settle, overwrite: true });
      else gsap.to(g, { autoAlpha: on ? 1 : 0, x: 0, duration: d * .4, overwrite: true });
      if (nav) {
        let cur = -1; secs.forEach((o, j) => { if (o.i <= i) cur = j; });
        nav.querySelectorAll('.nv button').forEach((b, j) => {
          b.classList.toggle('on', j === cur);
          if (j === cur) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current');
        });
        nav.querySelector('.live').textContent = `${two(i + 1)} / ${two(n)}`;
      }
      return instant ? 0 : k === 'ending' ? .7 : .4;
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, scale: .985, duration: MO.quick, ease: MO.exit, clearProps: 'scale' }, 0);
      T.fromTo(inn, { autoAlpha: 0, scale: 1.018 }, { autoAlpha: 1, scale: 1, duration: MO.slow, ease: MO.settle, clearProps: 'transform' }, tin);
    },
    pointer(x, y) {
      const h = $('#bz .hero');
      if (h) { h.style.setProperty('--px', (x * 2 - 1).toFixed(3)); h.style.setProperty('--py', (y * 2 - 1).toFixed(3)); }
    },
  };
})();
