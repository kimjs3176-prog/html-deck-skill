/* 건축 그리드: 아이보리 / 검정 두 면 + 빨간 띠 + 가는 제도선 테두리.
   - 표지·마무리: 오른쪽 38%를 검정 면이 가르고, 경계에 빨간 띠
   - 구분·인용·질문: 검정 면이 무대 전체를 덮고, 오른쪽 아래에 큰 번호와 빨간 밑줄
   - 내용 장: 아이보리 격자 위, 왼쪽 위에 '03 / 부 이름' 색인
   - 장 바꿈: 면이 칼같이 밀고 들어오고(clip-path), 글은 짧게 미끄러짐 */
(function () {
  const $ = s => document.querySelector(s);
  const DARK = { section: 1, quote: 1, question: 1 };
  let secOf = [], secName = [];
  window.DeckBG = {
    ruler: 1500,      /* 오른쪽 아래에 큰 번호가 있음 */
    init({ slides }) {
      const all = Array.from(slides || document.querySelectorAll('.slide'));
      let k = -1;
      secOf = all.map(s => { if (s.dataset.layout === 'section') { k++; secName[k] = ((s.querySelector('.title') || {}).textContent || '').trim(); } return k; });
    },
    anims(A) {
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, clipPath: 'inset(0 0 100% 0)' }, { autoAlpha: 1, clipPath: 'inset(0 0 0% 0)', duration: MO.fast, ease: MO.settle, clearProps: 'clipPath' }, t);
    },
    intro(done) {
      if (window.DECK && DECK.intro === false) { done(); return null; }
      const s = document.querySelector('.slide'), lay = s ? s.dataset.layout : '';
      const side = lay === 'cover' || lay === 'ending', full = lay in DARK;
      const tl = gsap.timeline();
      tl.fromTo('#gd .lines', { autoAlpha: 0, scale: 1.04 }, { autoAlpha: 1, scale: 1, duration: MO.slow, ease: MO.settle }, 0);
      if (side || full) {
        tl.fromTo('#gd .ink', { clipPath: 'inset(0 0 0 100%)' }, { clipPath: full ? 'inset(0 0 0 0%)' : 'inset(0 0 0 62%)', duration: MO.slow, ease: MO.wipe, overwrite: true }, .15);
        if (side) tl.fromTo('#gd .red', { scaleY: 0, transformOrigin: '50% 0' }, { scaleY: 1, duration: MO.base, ease: MO.wipe, overwrite: true }, .75);
      }
      tl.call(done, null, side || full ? 1.1 : .6);
      return tl;
    },
    go(i, N, dir, instant) {
      const all = document.querySelectorAll('.slide'), s = all[i], lay = s ? s.dataset.layout : '';
      const side = lay === 'cover' || lay === 'ending', full = lay in DARK, d = instant ? 0 : MO.base;
      gsap.to('#gd .ink', { clipPath: full ? 'inset(0 0 0 0%)' : side ? 'inset(0 0 0 62%)' : 'inset(0 0 0 100%)', duration: d, ease: MO.wipe, overwrite: 'auto' });
      gsap.set('#gd .red', { left: side ? 'calc(62% - 20px)' : 0 });
      gsap.to('#gd .red', { scaleY: side ? 1 : 0, transformOrigin: dir > 0 ? '50% 0' : '50% 100%', duration: d * .8, delay: side ? d * .35 : 0, ease: MO.wipe, overwrite: 'auto' });
      const big = $('#gd .big'), no = s && s.querySelector('.L-section .no, .no');
      big.textContent = lay === 'section' ? ((s.querySelector('.no') || {}).textContent || '').trim() : String(i + 1).padStart(2, '0');
      gsap.to(big, { autoAlpha: full ? 1 : 0, y: full ? 0 : 30, duration: d * .7, delay: full ? d * .5 : 0, ease: MO.enter, overwrite: 'auto' });
      const idx = $('#gd .idx'), k = secOf[i];
      idx.textContent = String(i + 1).padStart(2, '0') + ' / ' + (k >= 0 && secName[k] ? secName[k] : (s ? s.dataset.title : '')).slice(0, 30);
      gsap.to(idx, { autoAlpha: side || full ? 0 : 1, duration: d * .5, overwrite: 'auto' });
      return instant ? 0 : (full || side ? .7 : .35);
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, x: dir > 0 ? -40 : 40, duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, x: dir > 0 ? 50 : -50 }, { autoAlpha: 1, x: 0, duration: MO.fast, ease: MO.settle, clearProps: 'transform' }, tin);
    },
  };
})();
