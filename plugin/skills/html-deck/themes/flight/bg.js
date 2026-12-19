/* 비행: 장마다 고도가 올라감(활주로 → 저공 → 구름 통과 → 구름 위). 고도·속도 계기 표시 */
(function () {
  const ALT = [1.6, 30, 70, 120, 180, 250, 320, 380, 720, 950, 1250, 1550, 1900, 2300, 2750, 3200];
  const altAt = (i, N) => { const x = N > 1 ? i * 15 / (N - 1) : 0, a = Math.floor(x), b = Math.min(15, a + 1); return ALT[a] + (ALT[b] - ALT[a]) * (x - a); };
  let u = { alt: 1.6 };
  window.DeckBG = {
    init() {
      if (window.FW && FW.u) u = FW.u;
      if (!window.FW || !FW.ok || document.documentElement.classList.contains('flat')) document.getElementById('fly').style.display = 'none';
      const h = document.createElement('div'); h.id = 'flyhud';
      h.innerHTML = 'ALT <b class="a">0</b> m<span></span>SPD <b class="s">0</b> km/h<i><u></u></i>';
      document.getElementById('stage').appendChild(h);
      const st = document.createElement('style');
      st.textContent = '#flyhud{position:absolute;right:64px;top:44px;z-index:15;display:flex;align-items:center;gap:12px;font-size:16px;font-weight:700;letter-spacing:.14em;color:#2A3E5C;font-variant-numeric:tabular-nums;padding:10px 18px;border-radius:999px;background:rgba(255,255,255,.66);backdrop-filter:blur(8px)}#flyhud b{color:#0E2240;letter-spacing:.02em;min-width:46px;text-align:right}#flyhud span{width:1px;height:16px;background:rgba(14,34,64,.25)}#flyhud i{width:90px;height:4px;border-radius:4px;background:rgba(14,34,64,.15);overflow:hidden}#flyhud u{display:block;height:100%;background:#1E6FE6;transform-origin:0 50%}';
      document.head.appendChild(st);
      gsap.ticker.add(() => { const a = u.alt; h.querySelector('.a').textContent = Math.round(a < 3 ? 0 : a).toLocaleString('en-US'); h.querySelector('.s').textContent = Math.round(a < 3 ? 80 : 250 + Math.min(a, 3200) * .12); h.querySelector('u').style.transform = 'scaleX(' + Math.min(1, a / 3200) + ')'; });
    },
    go(i, N, dir, instant) {
      const t = altAt(i, N); gsap.killTweensOf(u);
      if (instant) { u.alt = t; return 0; }
      const d = Math.min(3.2, 1.4 + Math.abs(t - u.alt) / 450);
      gsap.to(u, { alt: t, duration: d, ease: 'power1.inOut' }); return d * .6;
    },
  };
})();
