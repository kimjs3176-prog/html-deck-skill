/* 색면 포스터: 코발트 · 주홍 · 분홍 세 잉크로 찍은 종이.
   - 색면: 표지·구분·질문·한 문장·인용·마무리는 화면 전체가 한 색. 도형이 있던 자리에서 원으로 번져 덮는다
   - 도형: 원 · 반원 · 사분원 세 개가 장마다 자리와 크기를 옮기고, 겹친 곳은 잉크가 섞인 색(multiply)
   - 결: 작은 입자 무늬 한 장을 깔아 인쇄물처럼. 움직이지 않으므로 느린 PC에서도 가볍다 */
(function () {
  const $ = s => document.querySelector(s);
  const INK = { c: '#2B3FE6', v: '#F4562A', p: '#F7A8CB', none: '#F5F5F3' };
  /* 레이아웃 → [색면, 도형 색 셋, 도형 자리 둘(번갈아): [x, y, 크기, 회전] × 3] */
  const LOOK = {
    cover: ['c', 'vpp', [[[1560, 330, 1, 0], [1560, 760, 1.05, 180], [1800, 960, .5, 0]]]],
    ending: ['c', 'vpp', [[[1620, 800, 1.05, 0], [1420, 420, .7, 90], [1840, 180, .55, 180]]]],
    section: ['v', 'cpp', [[[1560, 280, .95, 0], [1400, 640, .8, 180], [1790, 860, .5, 90]], [[1660, 700, 1.1, 0], [1460, 260, .8, 0], [1130, 170, .4, 180]]]],
    question: ['p', 'vcc', [[[1760, 960, .8, 0], [1500, 1010, .7, 0], [1870, 90, .4, 180]], [[1830, 170, .8, 0], [1600, 80, .7, 180], [1860, 1000, .4, 0]]]],
    big: ['p', 'vcc', [[[1700, 250, .85, 0], [1510, 150, .7, 180], [1850, 960, .4, 0]], [[1730, 860, .9, 0], [1500, 1000, .75, 0], [1850, 110, .4, 180]]]],
    quote: ['c', 'vpp', [[[1800, 940, .9, 0], [1580, 1020, .7, 0], [1880, 70, .36, 180]]]],
  };
  const QUIET = ['none', 'vpp', [[[1890, 40, .42, 0], [1760, 14, .28, 180], [1990, 300, .1, 0]], [[1886, 60, .34, 0], [1920, 190, .3, 270], [2000, 300, .1, 0]]]];
  let front = 0, field = 'none';
  const place = q => ({ x: q[0], y: q[1], scale: q[2], rotation: q[3], force3D: false });   /* 3D 층으로 떼어 내면 잉크가 섞이지(multiply) 않는다 */
  const look = i => { const s = document.querySelectorAll('.slide')[i], l = LOOK[s ? s.dataset.layout : ''] || QUIET; return { f: l[0], ink: l[0] === 'v' && s.matches('.wide') ? 'ppp' : l[1], at: l[2][s && s.matches('.wide') ? 0 : i % l[2].length] }; };
  function grain() {
    const c = document.createElement('canvas'); c.width = c.height = 240;
    const g = c.getContext('2d'), d = g.createImageData(240, 240);
    let n = 9;
    for (let k = 0; k < d.data.length; k += 4) { n = (n * 16807) % 2147483647; const v = n / 2147483647; d.data[k] = d.data[k + 1] = d.data[k + 2] = v > .5 ? 255 : 10; d.data[k + 3] = Math.abs(v - .5) * 52; }
    g.putImageData(d, 0, 0);
    $('#po .grain').style.backgroundImage = `url(${c.toDataURL()})`;
  }
  window.DeckBG = {
    init() { grain(); },
    pointer(x, y) { gsap.to('#po .s1', { xPercent: (x - .5) * 5, yPercent: (y - .5) * 5, force3D: false, duration: MO.long, ease: MO.enter, overwrite: 'auto' }); gsap.to('#po .s2', { xPercent: (.5 - x) * 6, force3D: false, duration: MO.cam, ease: MO.enter, overwrite: 'auto' }); },
    anims(A) {
      /* 카드: 색종이가 아래에서 밀려 올라오며 펼쳐짐 */
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 60, clipPath: 'inset(100% 0% 0% 0% round 10px)' }, { autoAlpha: 1, y: 0, clipPath: 'inset(0% 0% 0% 0% round 10px)', duration: MO.base, ease: MO.settle, clearProps: 'clipPath' }, t);
    },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      const k = look(0), els = ['#po .s1', '#po .s2', '#po .s3'], tl = gsap.timeline();
      els.forEach((e, j) => { gsap.killTweensOf(e); gsap.set(e, { backgroundColor: INK[k.ink[j]] }); tl.fromTo(e, { ...place(k.at[j]), scale: 0, autoAlpha: 1 }, { ...place(k.at[j]), duration: MO.slow, ease: MO.settle }, .25 + j * .14); });
      return tl.call(done, null, .9);
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, y: -40 * dir, duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, y: 50 * dir }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.settle, clearProps: 'transform' }, tin);
    },
    go(i, N, dir, instant) {
      const k = look(i), d = instant ? 0 : MO.slow, F = [$('#po .f0'), $('#po .f1')];
      if (k.f !== field) {
        const a = F[front = 1 - front], b = F[1 - front], [x, y] = k.at[0], c = `at ${x}px ${y}px`;
        gsap.killTweensOf(F);
        a.style.zIndex = 1; b.style.zIndex = 0; b.style.clipPath = 'none'; a.style.background = INK[k.f];
        gsap.fromTo(a, { clipPath: `circle(0px ${c})` }, { clipPath: `circle(2300px ${c})`, duration: d, ease: MO.wipe });
        field = k.f;
      }
      ['#po .s1', '#po .s2', '#po .s3'].forEach((e, j) => {
        const q = place(k.at[j]), el = $(e);
        el.style.zIndex = 2;
        gsap.to(e, { ...q, autoAlpha: 1, backgroundColor: INK[k.ink[j]], duration: d, delay: instant ? 0 : j * .05, ease: MO.settle, overwrite: true });
      });
      $('#po .grain').style.zIndex = 3;
      return instant ? 0 : k.f === 'none' ? .4 : .7;
    },
  };
})();
