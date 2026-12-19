/* 우주 발사: 표지 인트로(카운트다운 → 발사 → 궤도 도착) 뒤 장마다 궤도 카메라가 돈다 */
(function () {
  const LAUNCH = 9.5, CD = ['3', '2', '1'];
  const kOf = (i, N) => N > 1 ? Math.round(i * 15 / (N - 1)) : 0;
  const flat = () => document.documentElement.classList.contains('flat') || !window.SW || !SW.ok;
  function hud() {
    const h = document.createElement('div'); h.id = 'launchhud';
    h.innerHTML = '<div class="cd"></div><div class="tel">T+ <b class="t">00:00</b> · 고도 <b class="a">0</b> km · 속도 <b class="v">0</b> km/h</div>';
    document.getElementById('stage').appendChild(h);
    const st = document.createElement('style');
    st.textContent = '#launchhud{position:absolute;inset:0;z-index:15;pointer-events:none}#launchhud .cd{position:absolute;left:0;right:0;top:400px;text-align:center;font-size:220px;font-weight:900;color:#fff;opacity:0;text-shadow:0 0 60px rgba(120,180,255,.6)}#launchhud .tel{position:absolute;right:150px;top:44px;font-size:17px;font-weight:700;letter-spacing:.16em;color:rgba(230,240,255,.78);opacity:0;font-variant-numeric:tabular-nums}#launchhud .tel b{color:#fff;letter-spacing:.04em}';
    document.head.appendChild(st);
    gsap.ticker.add(() => {
      const l = window.SW ? SW.u.launch : 0, a = l < .1 ? 0 : Math.pow((l - .1) / .9, 2.3) * 400;
      h.querySelector('.t').textContent = '00:' + String(Math.floor(l * LAUNCH * 6)).padStart(2, '0');
      h.querySelector('.a').textContent = a.toFixed(a < 10 ? 1 : 0);
      h.querySelector('.v').textContent = Math.round(l < .1 ? 0 : Math.pow((l - .1) / .9, 1.3) * 27600).toLocaleString('en-US');
    });
    return h;
  }
  let H = null;
  window.DeckBG = {
    init() { if (flat()) { const c = document.getElementById('bg3d'); if (c && document.documentElement.classList.contains('flat')) c.style.display = 'none'; } else H = hud(); },
    /* 표지 처음 열 때만: 인트로가 끝나면 done()으로 표지 글자 등장 */
    intro(done) {
      if (flat() || !H || window.DECK.intro === false) { if (window.SW) SW.u.launch = 1; done(); return null; }
      const u = SW.u, tl = gsap.timeline({ onComplete: done });
      u.launch = 0; gsap.set('#dim', { opacity: 0 });
      CD.forEach((n, i) => {
        tl.call(() => { H.querySelector('.cd').textContent = n; }, null, .3 + i * .55);
        tl.fromTo(H.querySelector('.cd'), { opacity: 1, scale: 1.25 }, { opacity: 0, scale: .9, duration: .5, ease: 'power2.in', immediateRender: false }, .3 + i * .55);
      });
      tl.to(H.querySelector('.tel'), { opacity: 1, duration: .4 }, 1.7);
      tl.to(u, { launch: 1, duration: LAUNCH, ease: 'none' }, 1.8);
      tl.to(H.querySelector('.tel'), { opacity: 0, duration: .6 }, 1.8 + LAUNCH - .5);
      return tl;
    },
    go(i, N, dir, instant) {
      if (window.SW && i > 0) SW.u.launch = 1;
      if (instant && window.SW && i === 0) SW.u.launch = 1;
      if (window.bg3d && bg3d.go) bg3d.go(kOf(i, N));
      return instant ? 0 : 1.2;
    },
  };
})();
