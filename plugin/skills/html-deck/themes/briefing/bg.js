/* 정책 브리핑: 아이보리 종이 + 금색 모서리 장식(표지·마무리) + 바닥 보고서 줄 + 오른쪽 위 '장 번호 / 전체'.
   - 표지·마무리: 오른쪽 위 접힌 모서리와 금색 ㄱ자 테두리가 그어짐, 바닥에 보고서식 가로줄
   - 구분 장: 모서리 장식만, 번호는 세이지 그린 + 금색 마침표
   - 장 바꿈: 서류를 넘기듯 조용히 위로 (연출은 차분하게, 글이 먼저) */
(function () {
  const $ = s => document.querySelector(s);
  let N = 1;
  window.DeckBG = {
    init({ slides }) { N = (slides || document.querySelectorAll('.slide')).length; gsap.set('#bf .corner', { scale: .6 }); },
    anims(A) {
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: .7, ease: 'power3.out' }, t);
    },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      const s = document.querySelector('.slide'), lay = s ? s.dataset.layout : '';
      const deco = lay === 'cover' || lay === 'ending';
      const tl = gsap.timeline();
      tl.fromTo('#bf .paper', { autoAlpha: 0 }, { autoAlpha: 1, duration: .7, ease: 'power1.out' }, 0);
      if (deco || lay === 'section') tl.fromTo('#bf .corner', { autoAlpha: 1, scale: 1, clipPath: 'inset(0 0 100% 100%)' }, { clipPath: 'inset(0 0 0% 0%)', duration: 1.1, ease: 'expo.inOut', clearProps: 'clipPath', overwrite: true }, .2);
      if (deco) {
        tl.fromTo('#bf .fold', { autoAlpha: 0, x: 40, y: -40 }, { autoAlpha: 1, x: 0, y: 0, duration: .7, ease: 'power3.out', overwrite: true }, .5)
          .fromTo('#bf .rule', { autoAlpha: 1, scaleX: 0 }, { scaleX: 1, duration: 1.2, ease: 'expo.inOut', overwrite: true }, .35);
      }
      tl.call(done, null, .9);
      return tl;
    },
    go(i, n, dir, instant) {
      const s = document.querySelectorAll('.slide')[i], lay = s ? s.dataset.layout : '';
      const deco = lay === 'cover' || lay === 'ending', sec = lay === 'section', d = instant ? 0 : .8;
      gsap.to('#bf .corner', { autoAlpha: deco || sec ? 1 : 0, scale: deco || sec ? 1 : .6, duration: d, ease: 'power3.out', overwrite: 'auto' });
      gsap.to('#bf .fold', { autoAlpha: deco ? 1 : 0, duration: d * .8, overwrite: 'auto' });
      gsap.to('#bf .rule', { autoAlpha: deco ? 1 : 0, scaleX: deco ? 1 : 0, duration: d * 1.2, ease: 'expo.inOut', overwrite: 'auto' });
      const tag = $('#bf .tag');
      tag.innerHTML = `<b>${String(i + 1).padStart(2, '0')}</b>/ ${String(N).padStart(2, '0')}`;
      gsap.to(tag, { autoAlpha: deco ? 0 : 1, duration: d * .6, overwrite: 'auto' });
      return instant ? 0 : .45;
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, y: dir > 0 ? -18 : 18, duration: .32, ease: 'power2.in' }, 0);
      T.fromTo(inn, { autoAlpha: 0, y: dir > 0 ? 26 : -26 }, { autoAlpha: 1, y: 0, duration: .65, ease: 'power3.out', clearProps: 'transform' }, tin);
    },
  };
})();
