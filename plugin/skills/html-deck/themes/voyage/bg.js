/* 행성 항해: 움직임은 줌 캔버스(themes/zoom/bg.js, theme.json 의 js)가 맡고,
   행성·별·배는 voyage.js(PZX)가 그림. 여기서는 init 뒤 우주 배경에 표식만 답니다. */
(function () {
  const Z = window.DeckBG;
  if (!Z) return;
  const init = Z.init && Z.init.bind(Z);
  if (init) Z.init = (o) => { const r = init(o); document.body.classList.add('voyage'); return r; };
  const go = Z.go.bind(Z);
  Z.go = (i, N, dir, instant) => go(i, N, dir, instant);
})();
