/* 라이트 에디토리얼: 종이 결(SVG 노이즈)과 장 번호 표시만. 가장 가볍다 (선은 엔진의 시그니처 한 줄) */
window.DeckBG = {
  mark: { type: 'underline', color: 'rgba(176,68,31,.6)', strokeWidth: 4, padding: 2, animationDuration: 700 },
  init() {
    const p = document.getElementById('paper');
    p.style.background = "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 .35 0 0 0 0 .3 0 0 0 0 .2 0 0 0 .09 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>\"),radial-gradient(120% 90% at 20% 0%,#FBF8F0,#EEE8DA)";
    const r = document.createElement('div'); r.id = 'erule';
    r.innerHTML = '<b></b>';
    document.getElementById('stage').appendChild(r);
    const st = document.createElement('style');
    st.textContent = '#erule{position:absolute;left:150px;right:150px;top:64px;z-index:4;display:flex;justify-content:flex-end;pointer-events:none}#erule b{font-family:SerifEmb,serif;font-size:18px;color:#6F6C63;letter-spacing:.12em}';
    document.head.appendChild(st);
    const cv = document.createElement('div'); cv.id = 'ecover'; cv.innerHTML = '<i></i>';
    document.getElementById('stage').appendChild(cv);
    st.textContent += '#ecover{position:absolute;inset:0;z-index:30;background:var(--ac1);visibility:hidden;pointer-events:none}#ecover i{position:absolute;left:150px;right:150px;top:50%;height:3px;background:var(--bg);transform-origin:0 50%}#epage{position:absolute;top:0;bottom:0;left:0;width:90px;margin-left:-90px;z-index:6;visibility:hidden;pointer-events:none;background:linear-gradient(90deg,transparent,rgba(60,48,30,.16))}';
    const pg = document.createElement('div'); pg.id = 'epage'; document.getElementById('stage').appendChild(pg);
  },
  /* 색 표지에 줄 하나가 그어지고, 표지가 위로 걷히며 종이가 드러남 */
  intro(done) {
    if (window.DECK && DECK.intro === false) { done(); return null; }
    return gsap.timeline()
      .set('#ecover', { autoAlpha: 1, yPercent: 0 }, 0)
      .fromTo('#ecover i', { scaleX: 0 }, { scaleX: 1, duration: MO.fast, ease: MO.draw }, .1)
      .to('#ecover', { yPercent: -101, duration: MO.slow, ease: MO.wipe }, .45)
      .set('#ecover', { autoAlpha: 0 })
      .call(done, null, 1.05);
  },
  anims(A) {
    const print = y => (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y, clipPath: 'inset(0% -4% 100% -4%)' }, { autoAlpha: 1, y: 0, clipPath: 'inset(0% -4% -12% -4%)', duration: MO.base, ease: MO.enter, clearProps: 'clipPath' }, t);
    A.up = print(16); A.flip = print(26);
  },
  /* 종이 넘기기: 새 장이 오른쪽(뒤로 갈 때는 왼쪽)에서 펼쳐지고, 넘어가는 모서리에 그늘이 따라감 */
  swap(T, out, inn, dir, tin) {
    const f = dir > 0;
    T.to(out, { autoAlpha: 0, x: f ? -50 : 50, duration: MO.quick, ease: MO.exit }, 0);
    T.fromTo(inn, { autoAlpha: 1, clipPath: f ? 'inset(0% 0% 0% 100%)' : 'inset(0% 100% 0% 0%)' }, { clipPath: 'inset(0% 0% 0% 0%)', duration: MO.base, ease: MO.move, clearProps: 'clipPath' }, tin);
    T.set('#epage', { autoAlpha: 1, scaleX: f ? 1 : -1, transformOrigin: '100% 50%' }, tin)
      .fromTo('#epage', { x: f ? 1920 : 0 }, { x: f ? 0 : 1920, duration: MO.base, ease: MO.move }, tin)
      .set('#epage', { autoAlpha: 0 }, tin + MO.base);
  },
  go(i, N, dir, instant) {
    if (instant) gsap.set('#ecover,#epage', { autoAlpha: 0 });
    document.querySelector('#erule b').textContent = 'No. ' + String(i + 1).padStart(2, '0');
    return instant ? 0 : .5;
  },
};
