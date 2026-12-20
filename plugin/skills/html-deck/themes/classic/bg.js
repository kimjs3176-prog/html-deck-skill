/* 기본 프레젠테이션: 흰 바탕 + 위쪽 색 띠 + 아래 구분선.
   표지·마무리는 오른쪽 남색 면, 구분 장은 남색 면이 화면 전체로 펼쳐짐.
   제목·설명의 ==강조== 는 Rough Notation 손글씨 밑줄(엔진이 DeckBG.mark 를 보고 그림) */
(function () {
  const W = { cover: 640, ending: 640, section: 1920 };
  window.DeckBG = {
    init() {},
    mark: { type: 'underline', color: 'rgba(31,91,216,.55)', strokeWidth: 5, padding: 3, animationDuration: 650 },
    anims(A) { A.flip = A.up; },
    go(i, N, dir, instant) {
      const s = document.querySelectorAll('.slide')[i], lay = s ? s.dataset.layout : '';
      const w = W[lay] || 0, plain = !W[lay];
      const d = instant ? 0 : .8;
      gsap.to('#cl .panel', { width: w, duration: d, ease: 'power3.inOut', overwrite: 'auto' });
      gsap.to('#cl .foot', { autoAlpha: plain ? 1 : 0, duration: d * .6, overwrite: 'auto' });
      gsap.to('#cl .top', { autoAlpha: lay === 'section' ? 0 : 1, duration: d * .6, overwrite: 'auto' });
      return instant ? 0 : (lay === 'section' ? .9 : .4);
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, x: dir > 0 ? -40 : 40, duration: .35, ease: 'power2.in' }, 0);
      T.fromTo(inn, { autoAlpha: 0, x: dir > 0 ? 50 : -50 }, { autoAlpha: 1, x: 0, duration: .55, ease: 'power3.out', clearProps: 'transform' }, tin);
    },
  };
})();
