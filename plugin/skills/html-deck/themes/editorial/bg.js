/* 라이트 에디토리얼: 종이 결(SVG 노이즈)과 장 번호 표시만. 가장 가볍다 */
window.DeckBG = {
  mark: { type: 'underline', color: 'rgba(176,68,31,.6)', strokeWidth: 4, padding: 2, animationDuration: 700 },
  init() {
    const p = document.getElementById('paper');
    p.style.background = "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 .35 0 0 0 0 .3 0 0 0 0 .2 0 0 0 .09 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>\"),radial-gradient(120% 90% at 20% 0%,#FBF8F0,#EEE8DA)";
    const r = document.createElement('div'); r.id = 'erule';
    r.innerHTML = '<i></i><b></b>';
    document.getElementById('stage').appendChild(r);
    const st = document.createElement('style');
    st.textContent = '#erule{position:absolute;left:150px;right:150px;top:64px;z-index:4;display:flex;align-items:center;gap:18px;pointer-events:none}#erule i{flex:1;height:1px;background:#1A1C19;opacity:.55;transform-origin:0 50%}#erule b{font-family:SerifEmb,serif;font-size:18px;color:#6F6C63;letter-spacing:.12em}';
    document.head.appendChild(st);
  },
  go(i, N, dir, instant) {
    document.querySelector('#erule b').textContent = 'No. ' + String(i + 1).padStart(2, '0');
    if (!instant) gsap.fromTo('#erule i', { scaleX: 0 }, { scaleX: 1, duration: 1.1, ease: 'power2.inOut' });
    return instant ? 0 : .5;
  },
};
