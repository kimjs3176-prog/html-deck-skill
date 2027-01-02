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
  /* 장을 옮기면 3D 장면의 카메라도 난다. 글판은 이동하는 동안 옅어졌다가 닿을 즈음 나타난다 */
  let t = null;
  Z.go = (i, N, dir, instant) => {
    const d = go(i, N, dir, instant), h = document.documentElement; if (!window.voyageWorld) return d;
    voyageWorld.go(i, N, { instant, dur: d ? Math.max(d, 1.6) : 0 }); clearTimeout(t); if (instant || !d) { h.classList.remove('vy-move'); return d; }
    h.classList.add('vy-move'); t = setTimeout(() => h.classList.remove('vy-move'), d * 1000 + 300); return d;
  };
  const intro = Z.intro.bind(Z); Z.intro = done => { if (window.voyageWorld && !(window.DECK && DECK.intro === false)) voyageWorld.enter(3.4); return intro(done); };
})();
