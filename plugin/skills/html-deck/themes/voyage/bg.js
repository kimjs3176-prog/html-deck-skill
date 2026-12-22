/* 행성 항해: 움직임은 줌 캔버스(themes/zoom/bg.js, theme.json 의 js)가 맡고,
   행성·별·배는 voyage.js(PZX)가 그림. 여기서는 init 뒤 우주 배경에 표식만 답니다. */
(function () {
  const Z = window.DeckBG;
  if (!Z) return;
  const init = Z.init && Z.init.bind(Z);
  if (init) Z.init = (o) => { const r = init(o); document.body.classList.add('voyage'); return r; };
  /* 카드: 우주선이 궤도를 그리며 들어와 정박하듯 */
  Z.anims = A => {
    A.flip = (tl, el, t) => {
      tl.fromTo(el, { x: 190, rotation: 9, scale: .7, autoAlpha: 0 }, { x: 0, rotation: 0, scale: 1, autoAlpha: 1, duration: MO.slow, ease: MO.settle }, t);
      return tl.fromTo(el, { y: -120 }, { y: 0, duration: MO.slow, ease: MO.enter }, t);
    };
    A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: .2 }, { autoAlpha: 1, scale: 1, duration: MO.base, ease: MO.settle }, t);
  };
  const go = Z.go.bind(Z);
  Z.go = (i, N, dir, instant) => go(i, N, dir, instant);
})();
