/* 기본 프레젠테이션: 흰 바탕의 보고용 정석을 조금 더 '만든' 느낌으로.
   - 표지·마무리: 오른쪽에 비스듬히 잘린 남색 면 + 앞쪽의 파란 띠 두 겹 (clip-path 로 열고 닫음)
   - 구분 장: 남색 면이 화면 전체로 펼쳐지고, 아래에 '전체 몇 부 중 몇 부'인지 부 목록이 켜짐
   - 내용 장: 오른쪽 위에 지금 부 이름 (제목 밑줄은 엔진의 시그니처 선)
   - 장 바꿈: 나가는 장은 위로 살짝, 들어오는 장은 오른쪽에서. 구분 장으로 갈 때는 면이 먼저 덮음
   - 제목·설명의 ==강조== 는 Rough Notation 손글씨 밑줄(엔진이 DeckBG.mark 를 보고 그림) */
(function () {
  const P = {
    none: 'polygon(100% 0%,100% 0%,100% 100%,100% 100%)',
    side: 'polygon(64% 0%,100% 0%,100% 100%,59% 100%)',
    full: 'polygon(0% 0%,100% 0%,100% 100%,0% 100%)',
  };
  const B = {
    none: 'polygon(100% 0%,100% 0%,100% 100%,100% 100%)',
    side: 'polygon(61.2% 0%,64% 0%,59% 100%,56.2% 100%)',
    full: 'polygon(0% 0%,0% 0%,0% 100%,0% 100%)',
  };
  const PLAIN = { cover: 0, ending: 0, section: 0 };
  let secs = [], crumbs = [];
  const $ = s => document.querySelector(s);
  window.DeckBG = {
    ruler: false,      /* 구분 장 아래에 제 단원 줄이 있음 */
    init({ slides }) {
      const all = Array.from(slides || document.querySelectorAll('.slide'));
      secs = all.map((s, i) => ({ s, i })).filter(o => o.s.dataset.layout === 'section');
      /* 장마다 속한 부(구분 장) */
      let k = -1;
      crumbs = all.map(s => { if (s.dataset.layout === 'section') k++; return k; });
      const parts = $('#cl .parts');
      if (parts && secs.length >= 2) {
        parts.textContent = '';
        secs.forEach((o, j) => {
          const no = (o.s.querySelector('.no') || {}).textContent || String(j + 1).padStart(2, '0');
          const t = (o.s.querySelector('.title') || {}).textContent || o.s.dataset.title || '';
          const li = document.createElement('li'), b = document.createElement('b'), sp = document.createElement('span');
          b.textContent = no.trim(); sp.textContent = t.trim();
          li.append(b, sp); parts.appendChild(li);
        });
      }
      gsap.set('#cl .panel', { clipPath: P.none });
      gsap.set('#cl .band', { clipPath: B.none });
    },
    mark: { type: 'underline', color: 'rgba(31,91,216,.55)', strokeWidth: 5, padding: 3, animationDuration: 650 },
    anims(A) {
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 36, scale: .98 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.base, ease: MO.enter }, t);
    },
    intro(done) {
      const s = document.querySelector('.slide');
      if ((window.DECK && DECK.intro === false) || !s || s.dataset.layout !== 'cover') { done(); return null; }
      gsap.killTweensOf(['#cl .panel', '#cl .band']);
      return gsap.timeline()
        .fromTo('#cl .panel', { clipPath: P.full }, { clipPath: P.side, duration: MO.slow, ease: MO.wipe }, .1)
        .fromTo('#cl .band', { clipPath: B.full }, { clipPath: B.side, duration: MO.slow, ease: MO.wipe }, .24)
        .call(done, null, .85);
    },
    go(i, N, dir, instant) {
      const s = document.querySelectorAll('.slide')[i], lay = s ? s.dataset.layout : '';
      const m = lay === 'section' ? 'full' : (lay === 'cover' || lay === 'ending') ? 'side' : 'none';
      const d = instant ? 0 : 1;
      gsap.to('#cl .panel', { clipPath: P[m], duration: d, ease: MO.wipe, overwrite: 'auto' });
      gsap.to('#cl .band', { clipPath: B[m], duration: d, delay: instant ? 0 : (m === 'none' ? 0 : .12), ease: MO.wipe, overwrite: 'auto' });
      const plain = !(lay in PLAIN);
      gsap.to('#cl .top', { autoAlpha: lay === 'section' ? 0 : 1, duration: d * .5, overwrite: 'auto' });
      /* 오른쪽 위: 지금 부 */
      const cr = $('#cl .crumb'), k = crumbs[i];
      if (cr) {
        const sec = secs[k];
        const show = plain && sec && lay !== 'question';
        if (show) {
          const no = (sec.s.querySelector('.no') || {}).textContent || '';
          const b = document.createElement('b');
          b.textContent = no.trim();
          cr.replaceChildren(b, (sec.s.querySelector('.title') || {}).textContent || '');
        }
        gsap.to(cr, { autoAlpha: show ? 1 : 0, x: show ? 0 : 20, duration: d * .6, delay: show ? d * .4 : 0, overwrite: 'auto' });
      }
      /* 구분 장: 부 목록 */
      const parts = $('#cl .parts');
      if (parts && parts.children.length) {
        const on = lay === 'section';
        Array.from(parts.children).forEach((li, j) => li.classList.toggle('cur', on && j === k));
        gsap.to(parts, { autoAlpha: on ? 1 : 0, y: on ? 0 : 30, duration: d * .7, delay: on ? d * .55 : 0, ease: MO.enter, overwrite: 'auto' });
        if (on && !instant) gsap.fromTo(parts.querySelector('.cur'), { '--p': '0%' }, { '--p': '100%', duration: MO.slow, delay: d * .8, ease: MO.move });
        else if (on) gsap.set(parts.querySelector('.cur'), { '--p': '100%' });
      }
      return instant ? 0 : (lay === 'section' ? 1 : .45);
    },
    swap(T, out, inn, dir, tin) {
      T.to(out, { autoAlpha: 0, y: dir > 0 ? -24 : 24, duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, x: dir > 0 ? 60 : -60 }, { autoAlpha: 1, x: 0, duration: MO.base, ease: MO.settle, clearProps: 'transform' }, tin);
    },
  };
})();
