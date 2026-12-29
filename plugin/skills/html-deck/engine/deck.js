/* =====================================================================
   HTML Deck runtime
   - 1920x1080 무대를 화면에 맞춰 확대/축소
   - 장(.slide) 안의 [data-a] 요소를 GSAP 타임라인으로 묶어 자동 재생
   - 한 장 = 한 번 누름 (deck.steps === 'auto'), 또는 단계마다 누름('click')
   - 애니메이션 중에는 넘김 입력을 받지 않음 (Shift+→ 로 건너뛰기)
   - 배경은 테마의 DeckBG.go(i, N, dir) 가 맡음
   - 주소 옵션: ?s=3 (3장부터) ?still (모든 장 완성 상태) ?flat (3D 끄기)
               ?scroll (스크롤로 읽기 · Lenis) ?print (인쇄/PDF) ?nomenu
   ===================================================================== */
(function () {
  'use strict';
  const QS = new URLSearchParams(location.search);
  const CFG = window.DECK || {};
  /* 줄바꿈(br)에서 앞뒤 낱말이 붙지 않은 글 */
  const spoken = el => { const c = el.cloneNode(true); c.querySelectorAll('br').forEach(b => b.replaceWith(' ')); return c.textContent.replace(/\s+/g, ' ').trim(); };
  const L = (ko, en) => (CFG.lang ? en : ko);      /* 영어 덱(lang: en)의 안내 글 */
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const stage = $('#stage'), slides = $$('.slide'), N = slides.length;
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches || QS.has('still') || QS.has('print');
  const MODE = QS.has('print') ? 'print' : QS.has('scroll') ? 'scroll' : 'present';
  const HOLD = CFG.hold ?? 0.7, SPEED = CFG.speed ?? 1.1;
  const AUTO = (CFG.steps || 'auto') === 'auto';
  document.documentElement.dataset.mode = MODE;
  if (QS.has('still')) document.documentElement.dataset.still = 1;
  /* 발표자 보기 창(engine/presenter.js): 무대를 돌리지 않음 */
  const PRES = QS.has('presenter');
  if (PRES) document.documentElement.classList.add('presenter');
  if (QS.has('flat')) document.documentElement.classList.add('flat');
  if (QS.has('nomenu')) document.documentElement.classList.add('nomenu');
  gsap.registerPlugin(...[window.ScrollTrigger, window.SplitText].filter(Boolean));
  const BG = window.DeckBG || { init() {}, go() { return 0; } };

  /* ---------- 무대 크기 ---------- */
  function fit() {
    if (MODE !== 'present') {
      const s = Math.min(1, innerWidth / 1920);
      document.documentElement.style.setProperty('--fit', s);
      document.documentElement.style.setProperty('--cover', Math.max(innerWidth / 1920, innerHeight / 1080));
      return;
    }
    const s = Math.min(innerWidth / 1920, innerHeight / 1080);
    stage.style.transform = `translate(-50%,-50%) scale(${s})`;
  }
  addEventListener('resize', fit); fit();

  /* ---------- 애니메이션 종류 ---------- */
  const fmt = (v, el) => {
    const dec = +(el.dataset.dec || 0);
    const n = dec ? v.toFixed(dec) : Math.round(v);
    return el.dataset.sep === '0' ? String(n) : Number(n).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec });
  };
  /* 그라데이션 글자(background-clip:text)를 글자마다 움직이면 크롬이 글자를 한자리에 겹쳐 그린다.
     → 배경을 글자마다 제 위치만큼 어긋나게 나눠 입혀, 이어진 한 그라데이션처럼 보이게 한다. */
  function gradChars(el, chars) {
    const cs = getComputedStyle(el);
    if (cs.backgroundImage === 'none' || !/text/.test(cs.webkitBackgroundClip || cs.backgroundClip)) return;
    const R = el.getBoundingClientRect(), k = R.width / el.offsetWidth || 1, img = cs.backgroundImage;
    const pos = chars.map(c => { const r = c.getBoundingClientRect(); return [(r.left - R.left) / k, (r.top - R.top) / k]; });
    chars.forEach((c, j) => Object.assign(c.style, {
      backgroundImage: img, backgroundRepeat: 'no-repeat', backgroundSize: `${el.offsetWidth}px ${el.offsetHeight}px`,
      backgroundPosition: `${-pos[j][0]}px ${-pos[j][1]}px`, webkitBackgroundClip: 'text', backgroundClip: 'text',
      paddingRight: '.08em', marginRight: '-.08em',   // 자간이 좁아 글자 오른쪽이 잘리지 않게
    }));
    el.style.backgroundImage = 'none';
  }
  const POINT = ['.tline .st', '.agenda .ag', '.ig-parts .ap', '.ig-parts .an', '.cards .card', '.co .pin', '.co-i'];   /* 하나씩 짚을 수 있는 항목 */
  const A = {
    up: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 34 }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.enter }, t),
    down: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: -24 }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.enter }, t),
    left: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, x: -48 }, { autoAlpha: 1, x: 0, duration: MO.base, ease: MO.enter }, t),
    right: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, x: 48 }, { autoAlpha: 1, x: 0, duration: MO.base, ease: MO.enter }, t),
    fade: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0 }, { autoAlpha: 1, duration: MO.base, ease: MO.soft }, t),
    versus: (tl, el, t) => {
      const fills = $$('.vf', el), values = $$('.vv', el);
      tl.fromTo(el, { autoAlpha: 0, y: 9 }, { autoAlpha: 1, y: 0, duration: MO.quick, ease: MO.enter }, t);
      if (fills.length) tl.fromTo(fills, { scaleX: 0 }, { scaleX: 1, duration: MO.fast, ease: MO.enter }, t + .06);
      return tl.fromTo(values, { autoAlpha: 0, y: 6 },
        { autoAlpha: 1, y: 0, duration: MO.quick, ease: MO.enter }, t + (fills.length ? .23 : .08));
    },
    pop: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: .86 }, { autoAlpha: 1, scale: 1, duration: MO.base, ease: 'back.out(1.6)' }, t),
    /* 흐림에서 또렷하게 (키노트풍) */
    blur: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 14, filter: 'blur(14px)' }, { autoAlpha: 1, y: 0, filter: 'blur(0px)', duration: MO.slow, ease: MO.enter }, t),
    /* 큰 글씨가 살짝 커지며 나타남 */
    rise: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: .9, filter: 'blur(18px)' }, { autoAlpha: 1, scale: 1, filter: 'blur(0px)', duration: MO.long, ease: MO.settle }, t),
    zoom: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: 1.12, filter: 'blur(10px)' }, { autoAlpha: 1, scale: 1, filter: 'blur(0px)', duration: MO.slow, ease: MO.enter }, t),
    /* 전·후 비교: 가르는 선이 오른쪽 끝에서 가운데로 */
    sweep: (tl, el, t) => { tl.fromTo(el, { autoAlpha: 0 }, { autoAlpha: 1, duration: MO.quick, ease: MO.soft }, t); return tl.fromTo(el, { '--cut': '100%' }, { '--cut': '50%', duration: MO.slow, ease: MO.move }, t + .2); },
    /* 큰 문단: 어절이 읽는 차례대로 밝아짐 */
    ink: (tl, el, t) => {
      if (!el._ink) {
        const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), nodes = [];
        while (w.nextNode()) if (!w.currentNode.parentNode.closest('.tok')) nodes.push(w.currentNode);
        $$('.tok', el).forEach(t => t.classList.add('iw'));
        nodes.forEach(n => {
          const f = document.createDocumentFragment();
          n.data.split(/(\s+)/).forEach(p => { if (!p) return; if (/^\s/.test(p)) return f.append(p); const s = document.createElement('span'); s.className = 'iw'; s.textContent = p; f.append(s); });
          n.replaceWith(f);
        });
        el._ink = $$('.iw', el);
      }
      tl.set(el, { autoAlpha: 1 }, t);
      return tl.fromTo(el._ink, { opacity: .14 }, { opacity: 1, duration: MO.base, stagger: { amount: Math.min(2.2, .07 * el._ink.length) }, ease: MO.soft }, t);
    },
    /* 배경을 지운 사진(front): 제목이 선 다음 그 앞으로 천천히 들어온다 */
    frontpic: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, y: 46 }, { autoAlpha: 1, y: 0, duration: MO.slow, ease: MO.enter }, .35),
    /* 하나씩 짚기(point): 처음엔 모두 선 그림, 표식(data-k)의 차례가 되면 그 항목만 색이 찬다. 99 = 모두 */
    lit: (tl, el, t) => {
      const s = el.closest('.slide');
      /* 값을 쓰는 순간 화면이 바뀌는 상자: 되감거나 건너뛰어도 그 시각의 모습이 그대로 나온다 */
      const L = s._lit || (s._lit = { n: 0, get v() { return this.n; }, set v(x) { this.n = x = Math.round(x); POINT.forEach(q => $$(q, s).forEach((e, j) => e.classList.toggle('lit', x >= 99 || j + 1 === x))); } });
      L.v = 0;
      return tl.set(L, { v: +el.dataset.k }, t + .01);
    },
    /* 전체 사진: 살짝 크게 들어와 제자리로 */
    backpic: (tl, el, t) => { tl.fromTo(el, { autoAlpha: 0 }, { autoAlpha: 1, duration: MO.base, ease: MO.soft }, 0); return tl.fromTo(el.firstElementChild, { scale: 1.1 }, { scale: 1, duration: MO.cam, ease: MO.enter }, 0); },
    flip: (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, rotateX: -70, y: 30, transformPerspective: 900, transformOrigin: '50% 0%' }, { autoAlpha: 1, rotateX: 0, y: 0, duration: MO.base, ease: MO.enter }, t),
    /* 제목: 줄 단위로 가림막 아래에서 올라옴 (SplitText) */
    lines: (tl, el, t) => {
      if (!window.SplitText || el._split === false) return A.up(tl, el, t);
      if (!el._split) {
        el.dataset.br = el.querySelectorAll('br').length;
        /* reduceWhiteSpace:false — 기본값은 붙임 칸(nbsp)까지 보통 칸으로 바꿔 '외톨이 줄' 방지를 없앤다 */
        const whole = spoken(el);
        try { el._split = SplitText.create(el, { type: 'lines', mask: 'lines', linesClass: 'sl', reduceWhiteSpace: false }); if (el.hasAttribute('aria-label')) el.setAttribute('aria-label', whole); }
        catch (e) { el._split = false; return A.up(tl, el, t); }
      }
      tl.set(el, { autoAlpha: 1 }, t);
      return tl.fromTo(el._split.lines, { yPercent: 110 }, { yPercent: 0, duration: MO.base, stagger: .12, ease: MO.settle }, t);
    },
    /* 글자 단위 (짧은 큰 글씨) */
    chars: (tl, el, t) => {
      if (!window.SplitText) return A.up(tl, el, t);
      if (!el._split) {
        el._split = SplitText.create(el, { type: 'words,chars', charsClass: 'sc' });
        gradChars(el, el._split.chars);
      }
      tl.set(el, { autoAlpha: 1 }, t);
      return tl.fromTo(el._split.chars, { autoAlpha: 0, y: 40, rotateX: -60 }, { autoAlpha: 1, y: 0, rotateX: 0, duration: MO.base, stagger: .035, ease: MO.enter }, t);
    },
    /* 숫자 올라가기 */
    count: (tl, el, t) => {
      const to = +el.dataset.to, o = { v: 0 };
      tl.fromTo(el, { autoAlpha: 0, y: 20 }, { autoAlpha: 1, y: 0, duration: MO.fast, ease: MO.enter }, t);
      /* 세는 동안은 모든 숫자를 같은 폭으로 두고 끝값의 자리를 미리 비워 단위가 흔들리지 않게,
         다 세면 1 처럼 좁은 숫자의 벌어진 틈을 부드럽게 좁힌다 */
      let wide = 0, tight = 0;
      const dur = MO.long, free = () => { el.style.display = el.style.minWidth = el.style.fontVariantNumeric = ''; };
      tl.to(o, { v: to, duration: dur, ease: MO.enter, onUpdate: () => { el.textContent = fmt(o.v, el); },
        onStart: () => {
          el.textContent = fmt(to, el);
          tight = el.offsetWidth;
          el.style.fontVariantNumeric = 'tabular-nums';
          wide = el.offsetWidth;
          if (wide) { el.style.display = 'inline-block'; el.style.minWidth = wide + 'px'; }
          el.textContent = fmt(0, el);
        } }, t);
      return tl.to({ k: 0 }, { k: 1, duration: MO.fast, ease: MO.settle, onStart: () => { el.style.fontVariantNumeric = ''; },
        onUpdate: function () { if (wide) el.style.minWidth = wide + (tight - wide) * this.ratio + 'px'; }, onComplete: free }, t + dur);
    },
    /* 막대 채우기 */
    bar: (tl, el, t) => { tl.set(el, { autoAlpha: 1 }, t); return tl.fromTo(el, { scaleX: 0, transformOrigin: '0 50%' }, { scaleX: +(el.dataset.v || 1), duration: MO.slow, ease: MO.enter }, t); },
    /* 연도별 막대: 첫해부터 차례로 바닥에서 자란다 */
    bars: (tl, el, t) => { tl.set(el, { autoAlpha: 1 }, t); return tl.fromTo($$('.yh i', el), { scaleY: 0, transformOrigin: '50% 100%' }, { scaleY: 1, duration: MO.base, ease: MO.enter, stagger: .06 }, t); },
    /* 가운데(또는 data-o 기준)에서 양옆으로 자라는 막대 — 깔때기·맞대기 */
    grow: (tl, el, t) => { tl.set(el, { autoAlpha: 1 }, t); return tl.fromTo(el, { scaleX: 0, transformOrigin: el.dataset.o || '50% 50%' }, { scaleX: 1, duration: MO.slow, ease: MO.enter }, t); },
    /* 원형 진행 고리: <circle data-v="0.72"> 를 0에서 그 비율까지 */
    ring: (tl, el, t) => {
      const C = 2 * Math.PI * (+el.getAttribute('r')), v = Math.max(0, Math.min(1, +(el.dataset.v || 0)));
      tl.set(el, { autoAlpha: 1, strokeDasharray: C }, t);
      el._finish = () => gsap.set(el, { strokeDashoffset: C * (1 - v) });
      return tl.fromTo(el, { strokeDashoffset: C }, { strokeDashoffset: C * (1 - v), duration: MO.long, ease: MO.draw }, t);
    },
    /* 가로선 긋기 */
    rule: (tl, el, t) => { tl.set(el, { autoAlpha: 1 }, t); return tl.fromTo(el, { scaleX: 0, transformOrigin: '0 50%' }, { scaleX: 1, duration: MO.slow, ease: MO.move }, t); },
    /* SVG 선 그리기 — Anime.js가 없을 때의 대체 */
    draw: (tl, el, t) => {
      const paths = el.matches('path,line,polyline,circle') ? [el] : $$('path,line,polyline,circle', el);
      tl.set(el, { autoAlpha: 1 }, t);
      paths.forEach(p => { const L = p.getTotalLength ? p.getTotalLength() : 600; p.style.strokeDasharray = L; p.style.strokeDashoffset = L; });
      return tl.to(paths, { strokeDashoffset: 0, duration: MO.slow, ease: MO.move, stagger: .09 }, t);
    },
    /* 글자 타이핑 (검색창) */
    type: (tl, el, t) => {
      const full = el.dataset.text || el.textContent; const o = { n: 0 };
      tl.set(el, { autoAlpha: 1 }, t);
      return tl.to(o, { n: full.length, duration: Math.min(2.2, .09 * full.length + .3), ease: 'none', onUpdate: () => { el.textContent = full.slice(0, Math.round(o.n)); }, onStart: () => { el.textContent = ''; } }, t);
    },
    /* ECharts: 보일 때 데이터 넣기 */
    chart: (tl, el, t) => {
      tl.set(el, { autoAlpha: 1 }, t);
      tl.call(() => Deck.charts.play(el), null, t);
      return tl.to({}, { duration: MO.long }, t);
    },
    /* D3 관계도 */
    graph: (tl, el, t) => {
      tl.set(el, { autoAlpha: 1 }, t);
      tl.call(() => Deck.graphs.play(el), null, t);
      return tl.to({}, { duration: MO.cam }, t);
    },
    /* Lottie */
    lottie: (tl, el, t) => {
      tl.fromTo(el, { autoAlpha: 0, scale: .9 }, { autoAlpha: 1, scale: 1, duration: MO.fast }, t);
      tl.call(() => { const a = Deck.lotties.get(el); if (a) { a.goToAndPlay(0, true); } }, null, t);
      return tl;
    },
  };
  /* ---------- 표지 제목 ----------
     theme.json "cover" 의 motion(또는 원고의 cover_motion)이 고른다. 모두 1.5초 안팎에서 끝나고, 제목 밑 한 줄은 그대로 이어진다. */
  function pieces(el, type) {
    if (!window.SplitText || el._split === false) return null;
    if (!el._split) {
      el._span = inkSpan(el.closest('.slide'), el);          /* 옆으로 흩어지기 전의 글자 폭 — 밑줄이 이 자리에 선다 */
      const whole = spoken(el);
      try {
        el._split = SplitText.create(el, { type: type === 'chars' ? 'words,chars' : 'words', wordsClass: 'cw', charsClass: 'sc', reduceWhiteSpace: false });
        if (el.hasAttribute('aria-label')) el.setAttribute('aria-label', whole);
      } catch (e) { el._split = false; return null; }
      const all = el._split[type];
      $$('.hl', el).forEach(h => gradChars(h, all.filter(p => h.contains(p))));
    }
    return el._split[type];
  }
  Object.assign(A, {
    /* 마무리: 표지의 제목이 첫 화면만 하게 돌아왔다가, 작아지며 제자리에 놓인다 */
    echo: (tl, el, t) => {
      const h = $(':scope > .title', el.closest('.slide')), mid = getComputedStyle(el).textAlign === 'center';
      const k = Math.min(4, 1500 / Math.max(1, el.offsetWidth)), y = h ? h.offsetTop + h.offsetHeight / 2 - el.offsetTop - el.offsetHeight * k / 2 : 0;
      tl.fromTo(el, { autoAlpha: 0, scale: k * 1.03, y, transformOrigin: mid ? '50% 0%' : '0% 0%' }, { autoAlpha: 1, scale: k, duration: MO.quick, ease: MO.soft }, 0);
      return tl.to(el, { scale: 1, y: 0, duration: MO.slow, ease: MO.move }, '>.05');
    },
    'rule-y': (tl, el, t) => { tl.set(el, { autoAlpha: 1 }, t); return tl.fromTo(el, { scaleY: 0, transformOrigin: '50% 0%' }, { scaleY: 1, duration: MO.slow, ease: MO.draw }, t); },
    /* 초점: 흐린 글자가 제자리에서 또렷해짐 */
    'cv-focus': (tl, el, t) => (el._span = el._span || inkSpan(el.closest('.slide'), el), tl).fromTo(el, { autoAlpha: 0, scale: 1.05, filter: 'blur(22px)' }, { autoAlpha: 1, scale: 1, filter: 'blur(0px)', duration: MO.long, ease: MO.enter, clearProps: 'filter' }, t),
    /* 모임: 벌어져 있던 글자가 가운데로 모여 낱말이 됨 */
    'cv-gather': (tl, el, t) => {
      const c = pieces(el, 'chars'); if (!c) return A.lines(tl, el, t);
      const R = el.getBoundingClientRect(), k = R.width / el.offsetWidth || 1, mid = R.left + R.width / 2;
      const off = c.map(e => { const r = e.getBoundingClientRect(); return Math.max(-260, Math.min(260, ((r.left + r.width / 2 - mid) / k) * .32)); });
      tl.set(el, { autoAlpha: 1 }, t);
      return tl.fromTo(c, { autoAlpha: 0, x: j => off[j] }, { autoAlpha: 1, x: 0, duration: MO.long, ease: MO.settle }, t);
    },
    /* 낱말: 읽는 차례대로 하나씩 올라섬 */
    'cv-words': (tl, el, t) => {
      const w = pieces(el, 'words'); if (!w) return A.lines(tl, el, t);
      tl.set(el, { autoAlpha: 1 }, t);
      return tl.fromTo(w, { autoAlpha: 0, y: 72 }, { autoAlpha: 1, y: 0, duration: MO.base, ease: MO.settle, stagger: { amount: Math.min(.8, .13 * w.length) } }, t);
    },
    /* 엇갈림: 첫 줄은 왼쪽, 다음 줄은 오른쪽에서 들어와 제자리에 */
    'cv-cross': (tl, el, t) => {
      const l = $$('.ln', el); if (!l.length) return A.lines(tl, el, t);
      if (!el._span) el._span = inkSpan(el.closest('.slide'), el);
      tl.set(el, { autoAlpha: 1 }, t);
      return tl.fromTo(l, { autoAlpha: 0, x: j => j % 2 ? 220 : -220 }, { autoAlpha: 1, x: 0, duration: MO.long, ease: MO.settle, stagger: .14 }, t);
    },
    /* 드러남: 밑줄이 그어지는 방향을 따라 왼쪽부터 열림 */
    'cv-wipe': (tl, el, t) => { tl.set(el, { autoAlpha: 1 }, t); return tl.fromTo(el, { clipPath: 'inset(-10% 100% -14% -2%)' }, { clipPath: 'inset(-10% -4% -14% -2%)', duration: MO.long, ease: MO.draw, clearProps: 'clipPath' }, t); },
    /* 입력: 글자가 차례로 켜짐 */
    'cv-scan': (tl, el, t) => {
      const c = pieces(el, 'chars'); if (!c) return A.lines(tl, el, t);
      tl.set(el, { autoAlpha: 1 }, t);
      return tl.fromTo(c, { autoAlpha: 0 }, { autoAlpha: 1, duration: .12, ease: MO.soft, stagger: { amount: Math.min(1.1, .06 * c.length) } }, t);
    },
  });
  /* Anime.js가 있으면 선 그리기를 Anime.js로 (스태거 포함) */
  if (window.anime) {
    A.draw = (tl, el, t) => {
      const paths = el.matches('path,line,polyline,circle') ? [el] : $$('path,line,polyline,circle', el);
      tl.set(el, { autoAlpha: 1 }, t);
      /* 화면 폭에 맞춰 늘인 선(non-scaling-stroke)은 점선 길이도 화면 기준이라 실제 폭만큼 늘려 잡고,
         다 그리면 점선을 없애 선이 중간에 끊기지 않게 한다 */
      const hide = () => paths.forEach(p => {
        const svg = p.ownerSVGElement, vw = svg && svg.viewBox.baseVal.width, L0 = p.getTotalLength ? p.getTotalLength() : 600;
        const L = L0 * (p.getAttribute('vector-effect') && vw ? Math.max(1, svg.clientWidth / vw) : 1);
        p.style.strokeDasharray = L; p.style.strokeDashoffset = L;
      });
      const done = () => paths.forEach(p => { p.style.strokeDasharray = 'none'; p.style.strokeDashoffset = 0; });
      let inst = null;
      tl.call(() => {
        if (inst) inst.pause();
        hide();
        inst = anime({ targets: paths, strokeDashoffset: 0, easing: 'easeInOutCubic', duration: 1300, delay: anime.stagger(90), complete: done });
      }, null, t);
      const prevRev = tl.eventCallback('onReverseComplete');
      tl.eventCallback('onReverseComplete', () => { if (prevRev) prevRev(); if (inst) { inst.pause(); hide(); } });
      hide();
      el._finish = () => { if (inst) inst.pause(); done(); };
      return tl.to({}, { duration: MO.long + paths.length * .09 }, t);
    };
  }

  /* ---------- 뜻이 있는 움직임: data-fx ----------
     data-a(기본 등장)를 그 그림에 맞는 움직임으로 바꾼다. 모르는 이름이면 data-a 그대로. */
  /* flow: 선이 그어진 뒤 빛 한 점이 길을 따라 한 번 달린다 — 어디서 시작해 어디로 가는지 보여 줌 */
  A.flow = (tl, el, t) => {
    if (!el._cmt) {
      el._cmt = $$('path,line', el).filter(p => !p.closest('defs,marker') && p.getTotalLength).map(p => {
        const c = p.cloneNode(false), L = p.getTotalLength(), n = Math.max(26, Math.min(90, L * .16));
        ['marker-end', 'marker-start', 'marker-mid', 'style'].forEach(k => c.removeAttribute(k));
        c.setAttribute('class', 'cmt'); c.style.strokeDasharray = `${n} ${L * 3}`; c._from = n; c._to = -L - 4;
        return c;
      });
      A.draw(tl, el, t);                       /* 빛 점을 넣기 전에 불러야 선 긋기가 진짜 선만 잡는다 */
      el._cmt.forEach(c => el.appendChild(c));
      gsap.set(el._cmt, { autoAlpha: 0 });
    }
    const C = el._cmt, at = t + MO.slow;       /* 길이 거의 다 그어졌을 때 출발 */
    tl.fromTo(C, { strokeDashoffset: j => C[j]._from }, { strokeDashoffset: j => C[j]._to, duration: MO.slow, ease: MO.move, stagger: .1 }, at);
    tl.fromTo(C, { autoAlpha: 0 }, { autoAlpha: 1, duration: .12, stagger: .1 }, at);
    tl.to(C, { autoAlpha: 0, duration: .15, stagger: .1 }, at + MO.slow - .15);
    const fin = el._finish;
    el._finish = () => { if (fin) fin(); gsap.set(C, { autoAlpha: 0 }); };
    return tl;
  };
  /* stair: 바닥에서 솟아오른다. 꼭대기의 깃발은 다 오른 뒤 펼쳐짐 */
  A.stair = (tl, el, t) => {
    const pole = $('.fl', el), f = $('.f', el);
    tl.set(el, { autoAlpha: 1 }, t);
    tl.fromTo(el, { clipPath: 'inset(100% 0% 0% 0%)' }, { clipPath: 'inset(0% 0% 0% 0%)', duration: MO.base, ease: MO.settle }, t);
    tl.set(el, { clipPath: 'none' }, t + MO.base);
    if (pole) tl.fromTo(pole, { autoAlpha: 0, y: 40 }, { autoAlpha: 1, y: 0, duration: MO.quick, ease: MO.enter }, t + MO.base);
    if (f) tl.fromTo(f, { scaleX: 0, skewY: -14, transformOrigin: '0% 50%' }, { scaleX: 1, skewY: 0, duration: MO.base, ease: 'back.out(2.2)' }, t + MO.base + .2);
    return tl;
  };
  /* drop: 위에서 내려꽂히고 닿은 자리에 물결 한 겹 — 여기를 누르라는 표시 */
  A.drop = (tl, el, t) => {
    if (!el._rip) { el._rip = document.createElement('u'); el._rip.className = 'rip'; el._rip.setAttribute('aria-hidden', 'true'); el.appendChild(el._rip); gsap.set(el._rip, { autoAlpha: 0 }); }
    tl.fromTo(el, { autoAlpha: 0, y: -54, scale: 1.5 }, { autoAlpha: 1, y: 0, scale: 1, duration: MO.quick, ease: MO.exit }, t);
    tl.fromTo(el._rip, { autoAlpha: .9, scale: 1 }, { autoAlpha: 0, scale: 2.7, duration: MO.base, ease: MO.enter, immediateRender: false }, t + MO.quick - .02);
    return tl;
  };

  /* ---------- 절정: 원고의 peak: true ----------
     나머지가 점점 빠르게 놓이고 → 한 번 숨을 고른 뒤 → 핵심 하나가 화면 가운데에 크게 떴다가 → 비워 둔 제자리에 앉는다.
     마무리 장의 echo(크게 왔다가 작아지며 놓임) · 표지의 초점(흐림에서 또렷하게) · 숫자 세기를 한 순간에 엮은 것. */
  const PEAK = { big: '.big', cards: '.cards .card', steps: '.tline .st', stats: '.nums .numi', agenda: '.agenda .ag', photos: '.photos figure' };
  function peakOf(s) {
    const it = s.dataset.peak && BG.peak !== false ? $$(PEAK[s.dataset.layout] || '.none', s) : [], el = it[+s.dataset.peak - 1];
    if (!el) return null;
    /* 자리는 움직이기 전에 잰다. 바탕이 없는 항목(숫자·단계)은 글자가 차지한 자리를 기준으로 */
    const S = s.getBoundingClientRect(), k = S.width / 1920 || 1, r = el.getBoundingClientRect(), z = r.width / el.offsetWidth / k || 1;
    let q = r;
    const pic = el.matches('.photos figure') && $('.frame', el);
    if (pic) q = pic.getBoundingClientRect();
    else if (!el.matches('.card, .ag')) {
      const g = document.createRange(); g.selectNodeContents(el);
      const L = Array.from(g.getClientRects()).filter(a => a.width > 1 && a.height > 1);
      if (L.length) { const x = Math.min(...L.map(a => a.left)), y = Math.min(...L.map(a => a.top)); q = { left: x, top: y, width: Math.max(...L.map(a => a.right)) - x, height: Math.max(...L.map(a => a.bottom)) - y }; }
    }
    const big = el.matches('.big'), w = q.width / k, h = q.height / k, cx = q.left + q.width / 2, cy = q.top + q.height / 2;
    const dim = [];
    for (let n = el; n !== s; n = n.parentElement) dim.push(...Array.from(n.parentElement.children).filter(e => e !== n && !e.matches('.mk,.backpic') && +(e.dataset.step || 0) <= +(el.dataset.step || 0) && (e.dataset.a || getComputedStyle(e).opacity === '1')));
    /* 사진은 화면을 끝까지 채운다(둥근 모서리가 보이지 않게 조금 넘친다). 장을 작게 놓는 테마는 그만큼 더 */
    const full = 1 / (BG.inset || 1);
    return { el, pic, items: it, dim, step: big ? 0 : +(el.dataset.step || 0), k: pic ? Math.max(1920 / w, 1080 / h) * 1.05 * full : Math.max(1.12, Math.min(big ? 2.6 : 2.2, (big ? 1640 : 1240) / w, (big ? 760 : 680) / h)),
      x: (960 - (cx - S.left) / k) / z, y: (540 - (cy - S.top) / k) / z, o: `${(cx - r.left) / k / z}px ${(cy - r.top) / k / z}px` };
  }
  function peak(tl, P, group, t) {
    const own = e => P.items.find(i => i.contains(e)), run = (e, at) => (A[e.dataset.fx] || A[e.dataset.a] || A.up)(tl, e, at);
    let at = t, gap = .36, last = t - MO.base;
    P.items.filter(i => i !== P.el).forEach(i => {
      group.filter(e => own(e) === i).forEach((e, j) => run(e, at + j * .08));
      last = at; at += gap; gap = Math.max(.1, gap * .66);                      /* 점점 빠르게 */
    });
    group.filter(e => !own(e)).forEach((e, j) => run(e, t + j * .12));
    const T = P.items.length > 1 ? last + MO.base + .2 : t + .45;               /* 숨 고르기 */
    const parts = group.filter(e => e !== P.el && P.el.contains(e)), num = parts.some(e => e.dataset.a === 'count');
    tl.set(P.el, { zIndex: 5, transition: 'none' }, Math.max(0, T - .02));          /* 카드의 CSS transition 이 흐림을 뒤늦게 따라오지 않게 */
    tl.to(P.dim, { opacity: .07, duration: MO.fast, ease: MO.soft }, T - .1);
    tl.fromTo(P.el, { autoAlpha: 0, x: P.x, y: P.y, scale: P.k * (P.pic ? .62 : .84), transformOrigin: P.o, filter: P.pic ? 'none' : 'blur(16px)' }, { scale: P.k, filter: P.pic ? 'none' : 'blur(0px)', duration: MO.slow, ease: P.pic ? MO.move : MO.settle }, T);
    tl.to(P.el, { autoAlpha: 1, duration: P.pic ? MO.quick : MO.slow, ease: MO.soft }, T);
    parts.forEach((e, j) => run(e, T + .05 + j * .06));
    const H = T + (num ? MO.long + .45 : MO.slow + (P.pic ? 1 : .5));                    /* 큰 채로 머무는 동안이 있어야 본다 */
    tl.to(P.el, { x: 0, y: 0, scale: 1, duration: MO.slow, ease: MO.move }, H);
    tl.to(P.dim, { opacity: 1, duration: MO.base, ease: MO.soft }, H + MO.slow * .7);
    if (P.pic && sig) {                                                         /* 꽉 찬 사진 위로 선이 지나가지 않게. 한 움직임으로 끄고 켜야 되감아도 제값으로 돌아온다 */
      const D = H + MO.slow - T + .3, f = MO.fast / D;
      tl.fromTo(stage, { '--sig-on': 1 }, { '--sig-on': 0, duration: D, ease: p => Math.max(0, Math.min(1, p / f, (1 - p) / f)) }, T - .1);
    }
    tl.set(P.el, { clearProps: 'zIndex,filter,transition' }, H + MO.slow);
    P.at = [T, H];                                                              /* 점검·시험이 읽는 시각 */
  }

  /* 기관 소개(org): 3D 건물이 기초 → 골조 → 슬래브 → 외피 → 지붕 → 간판·조경 순서로 지어짐(engine/org3d.src.js).
     진행도 하나(p 0→1)로 3D 장면과 진행 판을 함께 그려 되감기·바로 완성·인쇄가 어긋나지 않는다.
     WebGL 이 없으면 건물 사진(있으면)을 보여 준다. */
  A.build = (tl, el, t) => {
    const S = el.closest('.slide'), q = (r, sel) => r ? Array.from(r.querySelectorAll(sel)) : [];
    const ph = q(S, '.bui .phases > div'), pct = S && S.querySelector('.bui .pct'), ui = S && S.querySelector('.bui');
    const P = ph.length || 1, PH = window.ORG3D && P === 6 ? ORG3D.PH : null;
    let gl = null;
    function draw(p) {
      if (gl === null) { gl = el.classList.contains('is3d') && window.ORG3D ? ORG3D.set(el, p) : false; if (!gl) el.classList.add('nogl'); }
      else if (gl) ORG3D.set(el, p);
      if (!gl) el.style.opacity = Math.min(1, p * 4).toFixed(3);
      ph.forEach((d, j) => {
        const k = PH ? Math.max(0, Math.min(1, (p - PH[j]) / (PH[j + 1] - PH[j]))) : Math.max(0, Math.min(1, p * P - j));
        d.style.setProperty('--p', (k * 100).toFixed(1) + '%'); d.classList.toggle('on', k > 0);
      });
      if (pct) pct.textContent = Math.round(p * 100) + '%';
      if (ui) ui.classList.toggle('done', p >= 1);
    }
    const o = { p: 0 };
    tl.set(el, { autoAlpha: 1 }, t);
    if (ui) tl.fromTo(ui, { autoAlpha: 0, y: 20 }, { autoAlpha: 1, y: 0, duration: MO.fast, ease: MO.enter }, t);
    tl.fromTo(o, { p: 0 }, { p: 1, duration: 12, ease: 'none', onUpdate: () => draw(o.p), onStart: () => draw(o.p) }, t + .1);
    el._finish = () => draw(1);
  };
  /* 테마가 등장 효과를 바꿀 수 있음: DeckBG.anims(A) 안에서 A.lines = A.blur 처럼 */
  const up0 = A.up;
  if (BG.anims) { try { BG.anims(A); } catch (e) { console.warn(e); } }
  /* 피라미드 층은 모양이 clip-path 라서, 등장에 clip-path 를 쓰고 지우는 테마(editorial)에서도 기본 등장을 쓴다 */
  if (A.up !== up0) { const own = A.up; A.up = (tl, el, t) => (el.matches('.ps') ? up0 : own)(tl, el, t); }
  if (MODE !== 'present') BG.persist = false;

  /* ---------- 손글씨 강조 ----------
     SplitText 줄 가림막(overflow:hidden) 밖에 대리 상자를 두고 그 상자에 그린다.
     무대가 transform 으로 확대·축소돼 있어 그린 SVG를 1/k 로 되돌린다. */
  function unmark(B) { (B._marks || []).forEach(m => m.remove ? m.remove() : 0); B._marks = []; }
  function mark(B) {
    unmark(B);
    const br = B.getBoundingClientRect(), k = br.width / 1920 || 1;
    $$('.title em.hl, .lead em.hl, blockquote em.hl', B).forEach((em, j) => {
      Array.from(em.getClientRects()).forEach(r => {
        const d = document.createElement('i'); d.className = 'mk';
        Object.assign(d.style, { position: 'absolute', left: (r.left - br.left) / k + 'px', top: (r.top - br.top) / k + 'px', width: r.width / k + 'px', height: r.height / k + 'px', pointerEvents: 'none' });
        B.appendChild(d);
        const cfg = Object.assign({ type: 'underline', animate: !RM, animationDuration: 700, padding: 2, strokeWidth: 4, iterations: 1 }, typeof BG.mark === 'function' ? BG.mark(em, j) : BG.mark);
        const a = RoughNotation.annotate(d, cfg); a.show(); (a._svg || d.parentNode.querySelector('.rough-annotation'))?.setAttribute('aria-hidden', 'true');
        if (a._svg) { a._svg.style.transform = `scale(${1 / k})`; a._svg.style.transformOrigin = '0 0'; }
        B._marks.push(a, d);
      });
    });
  }

  /* ---------- 시그니처: 이어지는 한 줄 ----------
     모든 테마에 같은 문법으로 들어가는 선 하나. 내용 장에서는 제목 밑줄, 표지·구분·마무리에서는
     제목 글자 폭만큼, 제목이 없는 장(큰 숫자·인용·질문·제품)에서는 아래 여백 선이 된다.
     장을 넘기면 오른쪽으로 빠져나가고 다음 장에서 왼쪽부터 다시 그어진다.
     진한 부분(머리 점까지)의 길이 = 발표가 얼마나 왔는지. 테마는 색(--sig, --sig-base)만 바꾼다.
     발표 모드에서만 (스크롤·인쇄 모드는 진행 막대). 원고의 signature: false 로 끔. */
  const SIG = MODE === 'present' && CFG.signature !== false && !QS.has('nosig');
  let sig = null;
  if (SIG) {
    sig = document.createElement('div'); sig.id = 'sig';
    sig.innerHTML = '<i class="b"></i><i class="a"></i><i class="h"></i><i class="r"></i>';
    stage.appendChild(sig);
    document.documentElement.classList.add('sig');
  }
  const SIG_OWN = { cover: 1, ending: 1, section: 1 }, SIG_FOOT = { question: 1, big: 1, quote: 1, statement: 1, spotlight: 1, embed: 1 };
  /* 구분 장이 2~8개면 구분 장에서는 선이 화면 아래의 눈금선이 된다: 단원마다 눈금과 이름, 점은 지금 단원에.
     테마에 단원 이름 줄이 이미 있으면 DeckBG.ruler = false, 오른쪽 아래를 다른 것으로 쓰면 선이 끝날 자리(숫자). 원고의 signature: false 로 끔 */
  const CHAP = slides.map((s, j) => j).filter(j => slides[j].dataset.layout === 'section');
  /* 화면을 채우는 제목(wide)이나 글이 아래까지 내려온 장에서는 겹치므로 제목 밑줄 그대로 */
  const roomy = s => !s.classList.contains('wide') && Array.from(s.querySelectorAll(':scope > :is(.title,.lead)')).every(e => e.offsetTop + e.offsetHeight < 905);
  const ruled = n => !!sig && BG.ruler !== false && !slides[n].querySelector(':scope > .frontpic:not(.f-right)') && CHAP.length > 1 && CHAP.length <= 8 && CHAP.includes(n) && roomy(slides[n]);
  /* 제목 글자가 실제로 차지한 가로 폭 [왼쪽, 오른쪽] (1920 기준) */
  function inkSpan(s, t) {
    const sr = s.getBoundingClientRect(), k = sr.width / 1920 || 1, r = document.createRange();
    let a = Infinity, b = -Infinity;
    /* 글자(텍스트 노드)만 잰다 — SplitText 줄 상자는 가로 전체라 빼야 함 */
    const tw = document.createTreeWalker(t, NodeFilter.SHOW_TEXT);
    for (let nd = tw.nextNode(); nd; nd = tw.nextNode()) {
      if (!nd.textContent.trim()) continue;
      r.selectNodeContents(nd);
      Array.from(r.getClientRects()).forEach(q => { if (q.width > 1) { a = Math.min(a, q.left); b = Math.max(b, q.right); } });
    }
    return isFinite(a) ? [(a - sr.left) / k, (b - sr.left) / k] : null;
  }
  /* 장을 화면보다 조금 작게 놓는 테마(zoom·voyage)는 선도 같은 비율로 옮겨야 제목과 왼쪽 끝이 맞는다 */
  function sigTarget(n) {
    const T = sigAt(n), k = BG.inset || 1;
    if (k === 1 || T.foot || T.rule) return T;
    return { x0: 960 + (T.x0 - 960) * k, x1: 960 + (T.x1 - 960) * k, y: 540 + (T.y - 540) * k };
  }
  function sigAt(n) {
    /* 앞에 선 사진(front)과 겹치지 않게 오른쪽 끝을 사진 앞에서 멈춘다 */
    const fp = slides[n].querySelector(':scope > .frontpic.f-right img'), k0 = stage.getBoundingClientRect(), stop = fp ? Math.min(1770, (fp.getBoundingClientRect().left - k0.left) / (k0.width / 1920 || 1) - 40) : BG.ruler > 0 ? BG.ruler : 1770;
    if (ruled(n)) return { x0: 150, x1: Math.max(900, stop), y: 930, rule: 1 };
    const s = slides[n], lay = s.dataset.layout;
    const t = s.querySelector(':scope > .title');
    if (!t || lay in SIG_FOOT) return { x0: 150, x1: 1770, y: 986, foot: 1 };
    const y = t.offsetTop + t.offsetHeight;
    if (!(lay in SIG_OWN)) return { x0: t.offsetLeft, x1: t.offsetLeft + t.offsetWidth, y: y + 2 };
    /* 표지·구분·마무리: 글자가 실제로 차지한 가로 폭 */
    const sp = t._span || inkSpan(s, t);
    if (!sp) return { x0: t.offsetLeft, x1: t.offsetLeft + t.offsetWidth, y: y + 18 };
    const [x0, x1] = sp;
    return { x0, x1: Math.max(x1, x0 + 360), y: y + 18 };
  }
  let sigP = 0;
  /* 구분 장: 지금까지 지나온 구분 장마다 선 위에 점 하나 (자리 = 발표에서의 위치) */
  function sigDots(n, w) {
    $$('.d', sig).forEach(d => d.remove());
    $$('.t', sig).forEach(d => d.remove());
    if (slides[n].dataset.layout !== 'section') return [];
    if (ruled(n)) {
      const at = CHAP.indexOf(n), gap = w / CHAP.length, tt = slides[n].querySelector(':scope > .title');
      if (tt) sig.style.setProperty('--rl', getComputedStyle(tt).color);      /* 이름은 그 장 제목과 같은 색 */
      return CHAP.map((j, k) => {
        const d = document.createElement('i'); d.className = 't' + (k === at ? ' now' : k < at ? ' past' : ''); d.style.left = gap * k + 'px'; d.style.width = gap - 24 + 'px';
        const b = document.createElement('b'); b.textContent = (slides[j].dataset.title || '').trim(); d.append(b);
        return sig.appendChild(d);
      });
    }
    return slides.map((s, j) => j).filter(j => j < n && slides[j].dataset.layout === 'section').map(j => {
      const d = document.createElement('i'); d.className = 'd'; d.style.left = w * j / (N - 1) + 'px';
      return sig.appendChild(d);
    });
  }
  const s_ = n => slides[n].dataset.layout;
  function sigGo(n, mode, delay) {
    if (!sig) return;
    stage.style.setProperty('--sig-on', 1);                                     /* 사진 절정 도중에 넘겨도 선은 돌아온다 */
    const T = sigTarget(n), w = T.x1 - T.x0, p1 = N > 1 ? n / (N - 1) : 1, p = T.rule ? CHAP.indexOf(n) / CHAP.length : p1;
    const acc = Math.max(14, w * p);
    const [b, a, h, r] = sig.children;
    gsap.killTweensOf([sig, b, a, h, r]);
    gsap.set(r, { autoAlpha: 0 });
    const dots = sigDots(n, w);
    sig.classList.toggle('foot', !!T.foot);
    if (mode === 'instant') {
      gsap.set(sig, { x: T.x0, y: T.y, width: w, autoAlpha: 1 }); gsap.set(b, { scaleX: 1 }); gsap.set(a, { width: acc, scaleX: 1 }); gsap.set(h, { x: acc, autoAlpha: 1 });
      gsap.set(dots, { autoAlpha: 1 });
      sigP = p1;
      return;
    }
    const tl = gsap.timeline();
    if (mode === 'first') {
      /* 처음 한 번만: 왼쪽부터 그어지고, 진한 부분이 지금 위치까지 */
      tl.set(sig, { x: T.x0, y: T.y, width: w, autoAlpha: 1 }, delay)
        .set([b, a], { transformOrigin: '0% 50%' })
        .set(a, { width: 0, scaleX: 1 }).set(h, { x: 0, autoAlpha: 0 })
        .fromTo(b, { scaleX: 0 }, { scaleX: 1, duration: MO.base, ease: MO.draw })
        .to(h, { autoAlpha: 1, duration: MO.quick }, '<.15')
        .to(a, { width: acc, duration: MO.slow, ease: MO.draw }, '<')
        .to(h, { x: acc, duration: MO.slow, ease: MO.draw }, '<');
    } else if (n === N - 1 && s_(n) === 'ending') {
      /* 마무리: 화면을 가로지르는 선이 끝까지 차오른 뒤, 제목 밑으로 모이며 고리로 닫힘 */
      const W = 1620, prev = Math.max(0, Math.min(1, sigP));
      tl.to(sig, { autoAlpha: 0, duration: .22, ease: MO.soft }, 0)
        .set(sig, { x: 150, y: T.y, width: W }, Math.max(delay, .24))
        .set([b, a], { transformOrigin: '0% 50%', scaleX: 1 })
        .set(a, { width: W * prev }).set(h, { x: W * prev, autoAlpha: 1 })
        .to(sig, { autoAlpha: 1, duration: MO.quick, ease: MO.soft })
        .to(a, { width: W, duration: MO.slow, ease: MO.draw }, '<.1')
        .to(h, { x: W, duration: MO.slow, ease: MO.draw }, '<')
        .to(sig, { x: T.x0, width: w, duration: MO.slow, ease: MO.wipe }, '>.1')
        .to(a, { width: w, duration: MO.slow, ease: MO.wipe }, '<')
        .to(h, { x: w, duration: MO.slow, ease: MO.wipe }, '<')
        .set(r, { x: w }, '>-.12')
        .fromTo(r, { autoAlpha: .9, scale: .4 }, { autoAlpha: 0, scale: 5, duration: MO.slow, ease: MO.settle }, '<');
    } else {
      /* 장을 옮길 때: 다시 긋지 않는다. 조용히 사라졌다가 새 자리에 그대로 나타나고,
         진한 부분만 이전 진행 위치에서 한 칸 더 자란다 — 끊기지 않고 이어지는 한 줄 */
      const prev = T.rule ? Math.max(0, p - 1 / CHAP.length) : Math.max(0, Math.min(1, sigP));   /* 눈금선: 앞 단원 눈금에서 이 단원 눈금으로 */
      tl.to(sig, { autoAlpha: 0, duration: .22, ease: MO.soft }, 0)
        .set(sig, { x: T.x0, y: T.y, width: w }, Math.max(delay, .24))
        .set([b, a], { transformOrigin: '0% 50%', scaleX: 1 })
        .set(a, { width: Math.max(14, w * prev) }).set(h, { x: Math.max(14, w * prev), autoAlpha: 1 })
        .to(sig, { autoAlpha: 1, duration: MO.quick, ease: MO.soft })
        .to(a, { width: acc, duration: MO.base, ease: MO.move }, '<.1')
        .to(h, { x: acc, duration: MO.base, ease: MO.move }, '<');
    }
    if (dots.length && T.rule) tl.fromTo(dots, { autoAlpha: 0 }, { autoAlpha: 1, duration: MO.fast, stagger: .06, ease: MO.soft }, '>-.7');
    else if (dots.length) tl.fromTo(dots, { autoAlpha: 0, scale: 0 }, { autoAlpha: 1, scale: 1, duration: MO.quick, stagger: .1, ease: MO.settle }, '>-.5');
    sigP = p1;
    tl.timeScale(SPEED);
  }

  /* ---------- 본문 크기 맞춤 ----------
     내용이 적으면 본문을 키워 화면을 채우고, 넘치면 줄인다. 제목·여백은 그대로.
     테마가 글자 크기를 바꿔도 비율이 유지되도록 본문 묶음 하나에 zoom 을 준다.
     크기는 offset* (확대 전 값) × 배율로 재므로 무대 확대·축소와 무관하다. 원고의 fit: false 로 끔. */
  const FIT_LAYOUTS = ['agenda', 'cards', 'steps', 'compare', 'stats', 'table', 'plan', 'infographic'];
  const FIT_MAX = { airy: 1.4, normal: 1.3, dense: 1.15 }[document.documentElement.dataset.density] || 1.3;
  /* 제목 맞춤: 본문 장은 조금 넘쳐 한 줄이 더 생길 때만 줄여서 줄 수를 지키고(본문 자리가 남게),
     표지·구분·마무리처럼 제목이 주인공인 장은 내용이 화면을 벗어날 때 줄인다 */
  const OWN = ['cover', 'section', 'ending', 'question', 'big', 'spotlight'];
  function fitTitle(s) {
    if (s.matches('.wide')) return fitWide(s);
    const t = $(':scope > .title', s);
    if (!t || CFG.fit === false || s.dataset.layout === 'org') return;
    const f0 = parseFloat(getComputedStyle(t).fontSize), size = k => { t.style.fontSize = k === 1 ? '' : Math.floor(f0 * k) + 'px'; };
    let bad, low;
    if (OWN.includes(s.dataset.layout)) {
      const kids = Array.from(s.children).filter(c => c.offsetHeight && !/absolute|fixed/.test(getComputedStyle(c).position));
      /* 마무리 장 구석의 표지 제목(.echo)과 닿지 않는 자리까지 */
      const e = $(':scope > .echo', s), out = e && getComputedStyle(e).position === 'absolute', low_ = out && s.dataset.end === 'center';
      const top = () => out && !low_ ? e.offsetTop + e.offsetHeight + 22 : 56, end = () => low_ ? e.offsetTop - 18 : 1030;
      bad = () => Math.min(...kids.map(c => c.offsetTop)) < top() || Math.max(...kids.map(c => c.offsetTop + c.offsetHeight)) > end();
      low = .5;
      /* 넓게 쓰는 표지 짜임: 원고에서 나눈 줄이 다시 꺾이지 않게 먼저 조금 줄여 본다(안 되면 원래 크기로 두고 꺾는다) */
      const plan = s.dataset.cover || (s.dataset.end !== 'side' && s.dataset.end);
      if (plan) {
        /* 글 자리가 좁은 side 는 한 줄이 두 줄로 꺾이는 것까지는 둔다 */
        const want = Math.max($$('.ln', t).length, $$('br', t).length + 1) * (plan === 'side' ? 2 : 1), rows = () => Math.round(t.offsetHeight / parseFloat(getComputedStyle(t).lineHeight));
        let k = 1;
        while (k > .6 && rows() > want) { k -= .04; size(k); }
        if (rows() > want) size(1);
        else if (!bad()) return;
      }
    } else {
      const want = $$('br', t).length + 1;
      bad = () => { const c = getComputedStyle(t); return Math.round((t.offsetHeight - parseFloat(c.paddingTop) - parseFloat(c.paddingBottom)) / parseFloat(c.lineHeight)) > want; };
      low = Math.max(.66, Math.min(.775, 56 / f0));
    }
    if (!bad()) return;
    for (let k = .95; k >= low; k -= .05) { size(k); if (!bad()) return; }
    if (low > .6) size(1);                    /* 줄여도 두 줄이면 원래 크기로 */
  }
  /* 큰 숫자가 제 칸보다 길면 네 칸을 같은 비율로 줄인다(칸마다 크기가 달라 보이지 않게) */
  function fitNums(s) {
    const vs = $$('.nums .v, .L-big .big .v', s.parentNode).filter(v => s.contains(v)), r = document.createRange();
    if (!vs.length) return;
    const z = s.getBoundingClientRect().width / s.offsetWidth || 1;
    const fit = () => Math.min(1, ...vs.map(v => { r.selectNodeContents(v); const w = r.getBoundingClientRect().width / z; return w > 0 ? (v.closest('.big') ? 1560 : v.clientWidth) / (w + 4) : 1; }));
    /* 길이가 달라 크기가 들쭉날쭉한 숫자들은 한 크기로 맞춘다. 너무 작아지면 원래대로 둔다 */
    const f0 = vs.map(v => parseFloat(getComputedStyle(v).fontSize)), top = Math.max(...f0);
    if (Math.min(...f0) < top) {
      vs.forEach(v => { v.style.fontSize = top + 'px'; });
      const f = Math.floor(top * fit());
      const even = f >= top * .42;
      vs.forEach(v => { v.style.fontSize = even ? f + 'px' : ''; v.style.lineHeight = even ? 1.08 : ''; });
    }
    const k = fit();
    if (k < 1) vs.map(v => parseFloat(getComputedStyle(v).fontSize)).forEach((f, j) => { vs[j].style.fontSize = Math.max(34, Math.floor(f * k)) + 'px'; });
    /* 숫자가 작아진 만큼 윗줄을 긋고 이름표를 키워 장이 비어 보이지 않게 */
    const box = vs[0].closest('.nums');
    if (box && box.matches('.yrs')) return;                /* 실적판은 칸의 짜임이 정해져 있다 */
    /* 셋 이상이고 값이 길어('4조 2,000억원') 많이 작아졌으면 옆으로 나누지 않고 한 줄에 하나씩 크게 놓는다 */
    const size = () => Math.min(...vs.map(v => parseFloat(getComputedStyle(v).fontSize)));
    if (box && vs.length > 2 && size() < 96 && vs.some(v => v.textContent.trim().length > 5) && !$('.meter, .spark, .gauge', box)) {
      box.classList.add('list');
      vs.forEach(v => { v.style.fontSize = '116px'; v.style.lineHeight = 1.08; });
      const q = fit();
      if (q < 1) vs.forEach(v => { v.style.fontSize = Math.max(34, Math.floor(116 * q)) + 'px'; });
      return;
    }
    if (box) box.classList.toggle('low', Math.max(...vs.map(v => parseFloat(getComputedStyle(v).fontSize))) < Math.max(top * .9, 101));
  }
  /* 견줌 표의 수와 고리 안의 수: 자리보다 길면 줄을 바꾸거나 고리에 닿지 않고 작아진다 */
  function fitCells(s) {
    if (CFG.fit === false) return;
    const r = document.createRange();
    $$('.ig-versus .vb .vv, .ig-rings .rv', s).forEach(v => {
      const ring = v.matches('.rv'), z = v.offsetWidth ? v.getBoundingClientRect().width / v.offsetWidth : 1;
      const room = ring ? v.clientWidth * .66 : v.clientWidth;
      for (let k = 0; k < 4 && room > 0; k++) {      /* 단위 글자는 덜 줄어 한 번에 맞지 않는다 */
        r.selectNodeContents(v);
        const w = r.getBoundingClientRect().width / z;
        if (w <= room) break;
        v.style.fontSize = Math.max(22, Math.floor(parseFloat(getComputedStyle(v).fontSize) * room / w * .98)) + 'px';
      }
    });
  }
  /* 벤토: 칸의 높이는 정해져 있으므로, 글이 넘치는 칸만 그 안의 글을 함께 줄인다 */
  /* wide: 가장 긴 줄이 화면 폭에 닿을 때까지 키우되, 다른 글이 들어갈 높이는 남긴다 */
  function fitWide(s) {
    const t = $(':scope > .title', s); if (!t) return;
    const r = document.createRange(), k = s.getBoundingClientRect().width / 1920 || 1;
    t.style.fontSize = '100px'; r.selectNodeContents(t);
    const w = r.getBoundingClientRect().width / k, n = Math.max(1, Math.round(t.offsetHeight / 102));
    t.style.fontSize = Math.floor(Math.min(172800 / w, (s.querySelector(':scope > .big') ? 300 : 640) / n / 1.02)) + 'px';
  }
  function fitTiles(s) {
    if (CFG.fit === false) return;
    const r = document.createRange(), scale = el => el.getBoundingClientRect().width / el.offsetWidth || 1, width = v => { r.selectNodeContents(v); return r.getBoundingClientRect().width / scale(v); };
    $$('.tile:not(.pic)', s).forEach(t => {
      const v = $('.v', t), side = v && [$('.gauge', t), $('.spark', t)].find(g => g && getComputedStyle(g).position === 'absolute');
      const room = v && v.clientWidth - (side ? side.getBoundingClientRect().width / scale(t) + 12 : 0);
      /* 숫자가 칸보다 길면 숫자만, 높이가 넘치면 칸의 글을 함께 줄인다 */
      for (let k = .95; v && width(v) > room && k >= .3; k -= .05) t.style.setProperty('--kv', k.toFixed(2));
      for (let k = .95; (t.scrollHeight > t.clientHeight + 1 || t.scrollWidth > t.clientWidth + 1) && k >= .7; k -= .05) t.style.setProperty('--k', k.toFixed(2));
    });
  }
  function fitBody(s) {
    if (s.dataset.layout === 'bento') return fitTiles(s);
    if (CFG.fit !== false && s.dataset.layout === 'spotlight') {      /* 제목이 두 줄이면 가운데 그림을 남은 높이에 맞춰 줄인다 */
      const b = $(':scope > .bd', s), h = b && $('.hero', b), left = b && b.clientHeight - parseFloat(getComputedStyle(b).paddingTop);
      if (h && h.offsetHeight > left && left > 320) h.style.height = Math.floor(left) + 'px';
      return;
    }
    if (CFG.fit === false || !FIT_LAYOUTS.includes(s.dataset.layout)) return;
    const bd = $(':scope > .bd', s), el = bd && bd.firstElementChild;
    if (!el) return;
    const yrs = el.matches('.yrs'), H = bd.clientHeight - parseFloat(getComputedStyle(bd).paddingTop) - (yrs ? 18 : 0), W = bd.clientWidth;
    /* 키웠을 때 줄이 늘면 안 되는 짧은 글(제목·이름표·표 칸) */
    const heads = $$('h3, .when, .k, .lbl, .td, .sk, .v, .vl, .vn', el);
    const lines = () => heads.map(h => Math.round(h.scrollHeight / (parseFloat(getComputedStyle(h).lineHeight) || 1)));
    const mt = parseFloat(getComputedStyle(el).marginTop) || 0;
    const high = z => (Math.max(el.offsetHeight, el.scrollHeight) + mt) * z;
    const wide = z => Math.max(el.offsetWidth, el.scrollWidth) * z;
    /* 큰 숫자가 칸을 밀어 열 너비가 들쭉날쭉해지는지 */
    const kids = Array.from(el.children).filter(c => c.matches('.numi, .card, .st, .rg'));
    const uneven = () => { const w = kids.map(c => c.offsetWidth); return w.length ? Math.max(...w) - Math.min(...w) : 0; };
    const cut = () => $$('.numi .v', el).some(v => v.scrollWidth > v.clientWidth + 2);
    /* 단계 제목은 칸이 좁아 두 줄까지 허용 */
    /* 실적판: 글자를 줄이기 전에 막대부터 낮춘다 */
    if (yrs && el.matches('.r2')) for (let y = 88; high(1) > H && y >= 60; y -= 4) el.style.setProperty('--yh', y + 'px');
    const base = lines().map((n, j) => heads[j].matches('.tline h3') ? Math.max(n, 2) : n), h1 = high(1), u1 = uneven();
    const set = z => { el.style.zoom = z === 1 ? '' : z; };
    if (h1 > H + 1) {
      if (el.matches('.tbl')) { el.classList.add('tight'); if (high(1) <= H) return; }     /* 표는 글자보다 줄 간격을 먼저 줄인다 */
      for (let z = .95; z >= .795; z -= .05) { set(+z.toFixed(2)); if (high(z) <= H) return; }
      return;                                  /* 더 줄이면 못 읽으니 여기까지 — check.js 가 제목 침범·넘침으로 알림 */
    }
    for (let z = FIT_MAX; z > 1.01; z -= .05) {
      set(+z.toFixed(2));
      if (high(z) <= H * .86 && wide(z) <= W + 2 && uneven() <= u1 + 2 && !cut() && lines().every((n, j) => n <= base[j])) return;
    }
    set(1);
  }

  /* 마지막 두 어절은 빌드가 붙임 칸(nbsp)으로 묶는다. 칸이 좁아 그 묶음이 한 줄에 안 들어가면 낱말 가운데가 갈라지므로 풀어 준다 */
  const NB = String.fromCharCode(160);
  /* 풀기 전에: 나란한 카드·단계의 제목이면 형제들과 함께 조금(18%까지) 줄여 묶음째 들어가게 한다 */
  function shrink(el, nodes, room) {
    const row = el.matches('h3') && el.closest('.cards, .tline');
    if (!row || CFG.fit === false) return false;
    const r = document.createRange(), z = el.getBoundingClientRect().width / el.offsetWidth || 1, keep = el.style.whiteSpace;
    el.style.whiteSpace = 'nowrap';
    const w = Math.max(...nodes.map(n => { r.setStart(n, n.data.lastIndexOf(' ', n.data.indexOf(NB)) + 1); r.setEnd(n, n.data.length); return r.getBoundingClientRect().width / z; }));
    el.style.whiteSpace = keep;
    const q = room / w * .985, fs = parseFloat(getComputedStyle(el).fontSize) * q;
    if (!(q > .82 && q < 1 && fs >= 24)) return false;
    $$('h3', row).forEach(h => { h.style.fontSize = Math.min(fs, parseFloat(getComputedStyle(h).fontSize)).toFixed(1) + 'px'; });
    return true;
  }
  function unglue(s) {
    const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT), boxes = new Map();
    while (w.nextNode()) {
      if (!w.currentNode.data.includes(NB)) continue;
      let el = w.currentNode.parentElement;
      while (el !== s && getComputedStyle(el).display === 'inline') el = el.parentElement;
      boxes.has(el) ? boxes.get(el).push(w.currentNode) : boxes.set(el, [w.currentNode]);
    }
    boxes.forEach((nodes, el) => {
      el.style.overflowWrap = 'normal';
      /* 상자의 장식이 아니라 글이 차지한 자리만 잰다 */
      const r = document.createRange(), cs = getComputedStyle(el), b = el.getBoundingClientRect(), z = b.width / el.offsetWidth || 1;
      const right = b.right - parseFloat(cs.paddingRight) * z, left = b.left + parseFloat(cs.paddingLeft) * z;
      const over = nodes.some(n => { r.selectNodeContents(n); return Array.from(r.getClientRects()).some(q => q.right > right + 1.5 || q.left < left - 1.5); });
      el.style.overflowWrap = '';
      if (over && !el.style.textWrap && shrink(el, nodes, (right - left) / z)) return;
      if (over) {
        nodes.forEach(n => { n.data = n.data.split(NB).join(' '); });
        el.style.textWrap = 'balance';   /* 풀고 나면 마지막 낱말만 남기 쉽다 */
      }
    });
  }

  /* ---------- 장마다 타임라인 ---------- */
  const tls = [];
  /* point: 번호 — 그 항목만 색을 채워 둔 장 */
  $$('.slide[data-lit]').forEach(s => POINT.forEach(q => { const e = $$(q, s)[+s.dataset.lit - 1]; if (e) e.classList.add('lit'); }));
  function build(i) {
    if (tls[i]) return tls[i];
    /* 가운데 맞춤(-50%)은 비율로 못 박는다: 높이가 소수점이면 GSAP 이 픽셀로 읽었다가 움직임이 끝날 때 0 으로 되돌려 상자가 처진다 */
    [['.ig-branch :is(.bn,.bt.r),.ig-cycle .cc', -50], ['.ig-branch .bl', -100], ['.ig-branch .bt:not(.r)', 0]].forEach(([q, y]) => { const el = $$(q, slides[i]); if (el.length) gsap.set(el, { xPercent: -50, yPercent: y, x: 0, y: 0 }); });
    const s = slides[i], tl = plain(gsap.timeline({ paused: true })), P = peakOf(s);
    const els = $$('[data-a]', s);
    els.forEach(el => gsap.set(el, { autoAlpha: 0 }));
    const steps = Math.max(0, ...els.map(e => +(e.dataset.step || 0)));
    let t = .15;
    tl.addLabel('L0', 0);
    for (let k = 0; k <= steps; k++) {
      /* 제목 → 본문은 거의 붙여서(제목은 이미 자리를 잡았으므로 빈 화면으로 기다리지 않게), 그다음 단계부터 hold 만큼 쉼 */
      if (k > 0) { t = tl.duration() + (AUTO ? (k === 1 ? HOLD * .2 : HOLD) : .05); tl.addLabel('S' + k, t - .01); }
      const group = els.filter(e => +(e.dataset.step || 0) === k);
      let at = t;
      if (P && k === P.step) peak(tl, P, group, t);
      else group.forEach((el, j) => {
        const fn = A[el.dataset.fx] || A[el.dataset.a] || A.up;
        const start = at + (+(el.dataset.d || 0));
        fn(tl, el, start);
        at += +(el.dataset.gap ?? .12);
      });
      tl.addLabel('E' + k, tl.duration());
    }
    /* 손글씨 강조(Rough Notation): 테마가 DeckBG.mark 를 주면 제목·설명의 ==강조== 에 밑줄·동그라미 */
    if (BG.mark && window.RoughNotation) { tl.call(() => unmark(s), null, 0); tl.call(() => mark(s), null, 'E0'); }
    /* 테마가 장 안의 연출을 더할 수 있음 */
    if (BG.slideTimeline) BG.slideTimeline(tl, i, N, s);
    tl._steps = steps; tl._peak = P;
    tls[i] = tl;
    return tl;
  }

  /* ---------- 장과 장 잇기 ----------
     앞 장의 말(목차 항목·카드 제목·이름표·숫자)이 다음 장의 제목이나 큰 숫자로 그대로 나오면,
     사라졌다 다시 나오지 않고 그 자리에서 날아가 새 자리에 앉는다. 원고에 쓸 것은 없고 글이 같으면 자동.
     앞으로 넘길 때만. 줌 계열은 카메라가 두 장을 잇고 있어 하지 않는다. 제 방식이 따로 있는 테마는 DeckBG.link = false. 원고의 link: false 로 끔. */
  const LINK_FROM = '.title, h3, .k, .v, .rv, .when', LINK_TO = ':scope > .title, .big .v';
  let unlink = null;
  const wordOf = el => {
    const c = el.cloneNode(true); c.querySelectorAll('.more,.mdot,i[aria-hidden=true]').forEach(x => x.remove());
    const n = el.querySelector('[data-to]'), m = c.querySelector('[data-to]');
    if (n) m.textContent = fmt(+n.dataset.to, n);
    return c.textContent.replace(/[\s"'“”‘’.,!?·:]+/g, m => /[.,]/.test(m) && n ? m.trim() : '').toLowerCase();
  };
  /* 글자가 차지한 상자(무대 좌표) */
  function textBox(el) {
    const S = stage.getBoundingClientRect(), k = S.width / 1920 || 1, g = document.createRange();
    g.selectNodeContents(el);
    const q = Array.from(g.getClientRects()).filter(r => r.width > 1 && r.height > 1);
    if (!q.length) return null;
    const x = Math.min(...q.map(r => r.left)), y = Math.min(...q.map(r => r.top)), X = Math.max(...q.map(r => r.right)), Y = Math.max(...q.map(r => r.bottom));
    return { x: (x - S.left) / k, y: (y - S.top) / k, w: (X - x) / k, h: (Y - y) / k };
  }
  function eachText(el, fn) {
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) if (t.textContent.trim() && !t.parentElement.closest('.more,.mdot,i[aria-hidden=true]')) fn(t);
  }
  function linesOf(el) {
    const L = [];
    eachText(el, t => { const g = document.createRange(); g.selectNodeContents(t); Array.from(g.getClientRects()).forEach(r => { if (r.width > 1 && !L.some(l => r.top < l.bottom - 2 && r.bottom > l.top + 2)) L.push(r); }); });
    return L.length;
  }
  /* 글자 모양을 그대로 베낀 한 줄 */
  function ghostOf(el) {
    const g = document.createElement('div'); g.className = 'lk';
    eachText(el, t => {
      const p = t.parentElement, c = getComputedStyle(p), sp = document.createElement('span'), cnt = p.closest('[data-to]');
      sp.textContent = cnt && el.contains(cnt) ? fmt(+cnt.dataset.to, cnt) : t.textContent.replace(/\s+/g, ' ');
      ['fontFamily', 'fontSize', 'fontWeight', 'fontStyle', 'letterSpacing', 'fontVariantNumeric', 'color', 'marginLeft', 'marginRight'].forEach(k => { sp.style[k] = c[k]; });
      for (let n = p; n; n = n.parentElement) {
        const q = getComputedStyle(n);
        if (/text/.test(q.webkitBackgroundClip) && q.backgroundImage !== 'none') { Object.assign(sp.style, { backgroundImage: q.backgroundImage, webkitBackgroundClip: 'text', backgroundClip: 'text', webkitTextFillColor: 'transparent' }); break; }
        if (n === el) break;
      }
      g.appendChild(sp);
    });
    stage.appendChild(g);
    return g;
  }
  /* 글을 담고 있던 카드: 바탕이나 테두리가 보이는 것만. 글과 함께 펼쳐져 다음 장이 된다 */
  function paneOf(el) {
    const c = el.closest('.card, .ag, .numi, .st'); if (!c) return null;
    const q = getComputedStyle(c), clear = /^(transparent|rgba\(.*, 0\))$/;
    if (clear.test(q.backgroundColor) && q.backgroundImage === 'none' && !(parseFloat(q.borderTopWidth) && parseFloat(q.borderLeftWidth) && !clear.test(q.borderTopColor))) return null;
    const S = stage.getBoundingClientRect(), k = S.width / 1920 || 1, r = c.getBoundingClientRect(), g = document.createElement('div');
    g.className = 'lk-pane';
    Object.assign(g.style, { backgroundColor: q.backgroundColor, backgroundImage: q.backgroundImage, border: `${q.borderLeftWidth} solid ${q.borderLeftColor}` });
    const f = { g, x: (r.left - S.left) / k, y: (r.top - S.top) / k, w: r.width / k, h: r.height / k, r: parseFloat(q.borderTopLeftRadius) || 0 };
    stage.appendChild(g);
    return f;
  }
  function link(T, a, b, tl, tin) {
    if (unlink) unlink();
    if (CFG.link === false || BG.link === false || BG.persist || MODE !== 'present' || b.dataset.peak) return;      /* 절정 장은 핵심이 스스로 나타나는 것이 연출 */
    const src = $$(LINK_FROM, a).filter(el => !el.closest('.more')), used = new Set(), pairs = [];
    $$(LINK_TO, b).forEach(to => {
      const own = to.closest('[data-step]');
      if (!AUTO && own && +own.dataset.step > 0) return;
      const w = wordOf(to); if (w.length < 2) return;
      const hit = src.filter(el => !used.has(el) && wordOf(el) === w);
      if (hit.length !== 1) return;           /* 같은 말이 둘 이상이면 어느 것인지 알 수 없으니 잇지 않음 */
      used.add(hit[0]); pairs.push([hit[0], to]);
    });
    if (!pairs.length) return;
    tl.time(tl.duration(), true);
    const flights = [];
    pairs.forEach(([from, to]) => {
      if (linesOf(from) !== 1 || linesOf(to) !== 1) return;
      const p = textBox(from), q = textBox(to); if (!p || !q) return;
      const gs = [from, to].map(ghostOf), box = gs.map(g => { const z = textBox(g); return { g, w: z.w, h: z.h, dx: z.x - g.offsetLeft, dy: z.y - g.offsetTop }; });
      flights.push({ from, to, p, q, box, end: 0, pane: paneOf(from) });
    });
    tl.time(0, true);
    if (!flights.length) return;
    flights.forEach(f => {
      const near = [f.to, ...$$('*', f.to)]; for (let n = f.to.parentElement; n && n !== b; n = n.parentElement) near.push(n);
      f.end = Math.max(0, ...tl.getTweensOf(near).map(t => t.startTime() + t.totalDuration()));
      if ($('[data-to]', f.to)) f.end += MO.long;
      f.from.classList.add('lk-src'); f.to.classList.add('lk-dst');
      const o = { p: 0, u: 0 }, draw = () => {
        /* 카드가 함께 갈 때는 다 펼쳐진 뒤에 녹는다: 새 장의 바탕이 늦게 오는 테마에서도 글이 바탕에 묻히지 않게 */
        const e = o.p, n = f.pane, m = n ? Math.max(0, Math.min(1, (o.u - .76) / .22)) : 0;
        if (n) Object.assign(n.g.style, { left: n.x * (1 - e) + 'px', top: n.y * (1 - e) + 'px', width: n.w + (1920 - n.w) * e + 'px', height: n.h + (1080 - n.h) * e + 'px', borderRadius: n.r * (1 - e) + 'px', opacity: Math.min(1, e / .06) * (1 - m) });
        const x = f.p.x + (f.q.x - f.p.x) * e, w = f.p.w + (f.q.w - f.p.w) * e, cy = f.p.y + f.p.h / 2 + (f.q.y + f.q.h / 2 - f.p.y - f.p.h / 2) * e;
        f.box.forEach(({ g, w: gw, h, dx, dy }, j) => {
          const s = w / gw;
          g.style.transform = `translate(${x - dx * s}px,${cy - (dy + h / 2) * s}px) scale(${s})`;
          g.style.opacity = n ? (j ? m : 1 - m) : j ? Math.max(0, Math.min(1, (e - .4) / .15)) : 1 - Math.max(0, Math.min(1, (e - .47) / .15));
        });
      };
      draw();
      T.to(o, { u: 1, duration: tin + MO.base, ease: 'none' }, 0);
      T.to(o, { p: 1, duration: tin + MO.base, ease: MO.move, onUpdate: draw }, 0);
      timing.links.push([slides.indexOf(a) + 1, slides.indexOf(b) + 1, f.to.textContent.trim().slice(0, 20)]);
    });
    /* 새 자리의 진짜 글자가 다 나온 뒤에 바꿔치기 */
    const watch = () => { if (T._done && (tl.time() >= Math.max(...flights.map(f => f.end)) - .01 || tl.progress() === 1)) unlink(); };
    unlink = () => {
      unlink = null; gsap.ticker.remove(watch);
      flights.forEach(f => { f.from.classList.remove('lk-src'); f.to.classList.remove('lk-dst'); f.box.forEach(x => x.g.remove()); if (f.pane) f.pane.g.remove(); });
    };
    gsap.ticker.add(watch);
  }

  /* 원고의 speed 하나로 전체 리듬: 테마가 go()·intro() 에서 새로 만든 움직임(카메라·배경)에도 같은 빠르기를 건다.
     끝없이 도는 배경(repeat: -1)은 건드리지 않는다. */
  function paced(fn) {
    const had = new Set(gsap.globalTimeline.getChildren(false, true, true));
    const r = fn();
    if (SPEED !== 1) gsap.globalTimeline.getChildren(false, true, true).forEach(a => {
      if (had.has(a) || a.repeat() < 0) return;
      a.timeScale(SPEED);   /* 남은 지연(delay)도 GSAP 이 함께 줄임 */
    });
    return r;
  }

  /* ---------- 진행 ---------- */
  let cur = -1, step = 0, busy = null, drive = null;
  let introLock = false;
  /* 연출 점검(check.js --motion)이 읽는 값. 시각은 GSAP 시계라 느린 PC에서도 설계한 길이가 그대로 나온다 */
  const timing = { intro: 0, tin: 0, links: [] };
  /* 막 만든 tween은 첫 틱 전까지 isActive()가 false라, 직접 끝남 표시(_done)로 판단 */
  /* 누를 때마다 하나씩 짚는 장(point: each): 자동 재생 덱에서도 이 장에서만 누름을 기다린다. 값 = 처음 기다리는 단계 */
  const pressed = i => AUTO && slides[i] && slides[i].dataset.press ? +slides[i].dataset.press : 0;
  const left = () => cur >= 0 && (!AUTO || pressed(cur)) ? Math.max(0, build(cur)._steps - step) : 0;      /* 이 장에서 더 눌러야 하는 횟수 */
  const animating = () => introLock || (busy && !busy._done && busy.progress() < 1) || (drive && !drive._done);
  function playStep(k) {
    const tl = build(cur);
    const from = k === 0 ? 0 : tl.labels['S' + k];
    const P = pressed(cur), upto = !AUTO ? k : !P ? tl._steps : k === 0 ? P - 1 : k;
    const to = AUTO && !P ? tl.duration() : tl.labels['E' + upto];
    if (drive) drive.kill();
    drive = tl.tweenFromTo(from, to, { ease: 'none', onStart() { this.timeScale(SPEED); }, onComplete() { this._done = true; step = upto; ui(); } });
    if (RM) { drive.progress(1); }
    step = P ? upto : k; ui();
  }
  /* 처음 열 때: 한 줄이 먼저 그어지기 시작하고, 그 위로 표지 글이 올라옴 */
  function opening(n, t0) {
    const start = () => { if (cur !== n || !introLock) return; introLock = false; timing.intro = gsap.globalTimeline.time() - t0; playStep(0); };
    if (!sig) return start();
    sigGo(n, 'first', 0);
    gsap.delayedCall(.35 / SPEED, start);
  }
  /* 화질 세 단계. 화면 속도를 재서 스스로 내려가고, 다시 올라가지는 않는다(왔다 갔다 하면 더 어수선함).
     0 그대로 → 1 가볍게(초당 25장 아래가 이어지면: 배경을 작게·적게 그리고 흐림 효과를 뺌. window.deckQ, html.lite, 'deck-quality' 이벤트)
     → 멈춤(그래도 초당 14장 아래면: 배경은 장이 바뀔 때 새 자리만 그리고 멈춤. window.deckHold, 'deck-hold' 이벤트. ?still 도 같다)
     원고 quality: full | light | still, 주소 ?quality= 로 못 박으면 재지 않는다 */
  const QUAL = QS.has('still') ? 'still' : (/^(full|light|still)$/.exec(QS.get('quality') || CFG.quality || '') || ['auto'])[0];
  function lighten() {
    if (window.deckQ) return;
    window.deckQ = 1; Deck.quality = 'light'; document.documentElement.classList.add('lite');
    dispatchEvent(new CustomEvent('deck-quality', { detail: 1 }));
  }
  /* 가볍게: 등장·장 바꿈에서 흐림(filter)만 빼고 나머지 움직임은 그대로 */
  function plain(tl) {
    if (!window.deckQ) return tl;
    const cut = v => { if (!v || !v.filter) return v; const { filter, ...o } = v; return o; };
    ['to', 'from', 'fromTo', 'set'].forEach(m => { const f = tl[m]; tl[m] = (el, a, b, c) => m === 'fromTo' ? f.call(tl, el, cut(a), cut(b), c) : f.call(tl, el, cut(a), b); });
    return tl;
  }
  const heavy = () => !!(window.fieldWorld || window.bg3d && window.bg3d.go || BG.heavy);
  let slow = QUAL === 'still', holdT = 0;
  const hold = on => { if (window.deckHold === on) return; window.deckHold = on; dispatchEvent(new CustomEvent('deck-hold', { detail: on })); };
  function rest() {
    if (!slow || !heavy()) return;
    hold(false); const id = ++holdT, t0 = performance.now(); let k = 0;
    const tick = () => { if (id !== holdT) return; if (++k >= 4 && performance.now() - t0 > 500) hold(true); else requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  }
  function watchSpeed() {
    if (QUAL !== 'auto' || PRES) return;
    let bad = 0, from = 0, last = 0, gaps = [];
    const tick = t => {
      if (document.hidden) { from = 0; gaps = []; return void setTimeout(() => requestAnimationFrame(tick), 1000); }
      if (!from) from = t; else gaps.push(t - last);
      last = t;
      if (t - from > 1400 && gaps.length > 2) {
        const mid = gaps.sort((a, b) => a - b)[gaps.length >> 1];
        bad = mid > (window.deckQ ? 70 : 40) ? bad + 1 : 0; from = 0; gaps = [];
        if (bad >= 2 && !window.deckQ) { lighten(); bad = 0; if (!heavy()) return; }
        else if (bad >= 2) { slow = true; Deck.slow = true; Deck.quality = 'still'; return rest(); }
        if (!bad && t > 30000) return;                       /* 반 분 동안 괜찮으면 그만 잰다 */
      }
      requestAnimationFrame(tick);
    };
    setTimeout(() => requestAnimationFrame(tick), 2500);     /* 처음 여는 동안의 끊김은 세지 않음 */
  }
  function enter(n, dir, instant) {
    const prev = cur; cur = n;
    rest();
    if (unlink) unlink();
    /* BG.persist: 모든 장이 한 캔버스에 늘 보이는 테마(줌 캔버스) — 장을 숨기지 않고 테마가 맡음 */
    if (!BG.persist) slides.forEach((s, j) => { if (j !== n && j !== prev) { s.classList.remove('on'); gsap.set(s, { autoAlpha: 0 }); } });
    else slides.forEach((s, j) => { if (j !== n) s.classList.remove('on'); });
    const B = slides[n];
    const tl = build(n); tl.pause(0);
    let travel = 0;
    try { travel = paced(() => BG.go(n, N, dir, instant || RM || slow && heavy())) || 0; } catch (e) { console.warn(e); }
    document.documentElement.dataset.slide = n + 1;
    document.documentElement.dataset.layout = B.dataset.layout;
    document.documentElement.classList.toggle('on-pic', B.classList.contains('on-pic'));
    if (instant || RM || prev < 0) {
      if (prev >= 0) { slides[prev].classList.remove('on'); if (!BG.persist) gsap.set(slides[prev], { autoAlpha: 0 }); }
      B.classList.add('on'); gsap.set(B, { autoAlpha: 1, y: 0 });
      if (RM || prev === -2 || instant) sigGo(n, 'instant');
      if (RM) { tl.progress(1); step = tl._steps; $$('[data-a]', B).forEach(el => el._finish && el._finish()); ui(); return; }
      if (n === 0 && prev === -1 && BG.intro) {
        const t0 = gsap.globalTimeline.time();
        introLock = true;
        busy = paced(() => BG.intro(() => opening(n, t0)));
        ui(); return;
      }
      if (n === 0 && prev === -1 && !instant) { introLock = true; opening(n, gsap.globalTimeline.time()); ui(); return; }
      if (prev === -1 && !instant) sigGo(n, 'first', .3);
      gsap.delayedCall(0, () => playStep(0));
      ui(); return;
    }
    const Aold = slides[prev];
    const T = gsap.timeline({ onComplete() { this._done = true; Aold.classList.remove('on'); if (!BG.persist) gsap.set(Aold, { autoAlpha: 0, clearProps: 'transform,filter' }); } });
    plain(T);
    const tin = Math.max(.35, Math.min(travel * .55, 1.6));
    T.call(() => { B.classList.add('on'); }, null, tin);
    if (dir > 0) link(T, Aold, B, tl, tin);
    sigGo(n, 'move', BG.persist ? travel : tin);
    /* 장 바꿈: 테마의 DeckBG.swap(T, 나가는 장, 들어오는 장, 방향, 들어올 시각)이 있으면 그것으로 */
    if (BG.swap) BG.swap(T, Aold, B, dir, tin);
    else {
      T.to(Aold, { autoAlpha: 0, y: dir > 0 ? -30 : 30, duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(B, { autoAlpha: 0, y: dir > 0 ? 24 : -24 }, { autoAlpha: 1, y: 0, duration: MO.fast, ease: MO.enter }, tin);
    }
    if (dir > 0) T.call(() => playStep(0), null, tin + .05);
    else T.call(() => { tl.progress(1); step = tl._steps; $$('[data-a]', B).forEach(el => el._finish && el._finish()); ui(); }, null, tin);
    T.timeScale(SPEED);
    timing.tin = tin;
    busy = T; ui();
  }
  function go(n, dir) {
    if (n < 0 || n >= N || n === cur) return;
    if (drive) { drive.kill(); drive = null; }
    enter(n, dir ?? (n > cur ? 1 : -1));
  }
  function jump(n) {
    n = Math.max(0, Math.min(N - 1, n));
    if (busy) busy.kill(); if (drive) drive.kill(); busy = drive = null; introLock = false;
    slides.forEach(s => { s.classList.remove('on'); if (!BG.persist) gsap.set(s, { autoAlpha: 0, y: 0 }); });
    cur = -2; enter(n, 1, true);
  }
  /* B: 화면을 잠깐 검게(청중의 눈을 발표자에게). 다시 B 나 넘김 키를 누르면 그 장 그대로 돌아온다 */
  const black = on => document.documentElement.classList.toggle('black', on);
  const lit = () => document.documentElement.classList.contains('black') && !black(false);
  function next() {
    if (lit()) return;
    if (animating()) return;
    const tl = build(cur);
    if ((!AUTO || pressed(cur)) && step < tl._steps) { playStep(step + 1); return; }
    if (cur < N - 1) go(cur + 1, 1);
  }
  function prev() { if (lit() || animating()) return; if (cur > 0) go(cur - 1, -1); }
  function skip() {
    if (cur < 0) return;                   // 아직 첫 장을 열기 전
    if (busy && busy.progress() < 1) busy.progress(1);
    if (drive) drive.progress(1);
    introLock = false;                     // 오프닝 도중이면 뒤따라 올 첫 재생도 취소
    if (unlink) unlink();
    const tl = build(cur); tl.progress(1); step = tl._steps;
    $$('[data-a]', slides[cur]).forEach(el => el._finish && el._finish());
    ui();
  }

  /* ---------- 화면 표시 (쪽 번호 · 진행 막대 · 빠른 이동) ---------- */
  const pg = $('#pg'), bar = $('#bar i'), menu = $('#menu'), notes = $('#notes');
  let buf = '', bufT = 0;
  /* 화면 읽기 프로그램: 장마다 이름을 달고, 장이 바뀌면 '3 / 16 제목' 을 읽어 준다. 꾸밈 그림은 건너뛴다 */
  const live = document.createElement('div'); live.id = 'live'; live.setAttribute('role', 'status');
  const bgw = $('#bgwrap'); if (bgw) bgw.setAttribute('aria-hidden', 'true');
  slides.forEach((s, j) => {
    s.setAttribute('role', 'group'); s.setAttribute('aria-roledescription', L('슬라이드', 'slide'));
    s.setAttribute('aria-label', `${j + 1} / ${N}` + (s.dataset.title ? ' ' + s.dataset.title : ''));
  });
  if (MODE === 'present' && !QS.has('embed')) document.body.append(live);
  let said = -1;
  function speak() {
    if (said === cur || !slides[cur]) return;
    $$('svg:not([aria-hidden]):not([role])', slides[cur]).forEach(x => x.setAttribute('aria-hidden', 'true'));
    if (said >= 0) live.textContent = slides[cur].getAttribute('aria-label');      /* 처음 장은 문서 제목과 함께 읽힌다 */
    said = cur;
  }
  function ui() {
    speak();
    if (pg) pg.innerHTML = buf ? `<b>${buf}</b> ▸ Enter` : `<b>${String(cur + 1).padStart(2, '0')}</b> / ${String(N).padStart(2, '0')}`;
    if (bar) bar.style.transform = `scaleX(${(cur + 1) / N})`;
    if (notes && notes.classList.contains('on')) notes.innerHTML = slides[cur]?.dataset.notes || `<i>${L('메모 없음', 'No notes')}</i>`;
    $$('#menu li').forEach((li, j) => li.classList.toggle('cur', j === cur));
  }
  if (menu) {
    const h4 = document.createElement('h4');
    const kbd = document.createElement('kbd'); kbd.className = 'kbd kbd-sm'; kbd.textContent = 'M';
    h4.append(L('빠른 이동 ', 'Go to slide '), kbd);
    const ol = document.createElement('ol');
    slides.forEach((s, j) => {
      const li = document.createElement('li'), b = document.createElement('b');
      li.dataset.n = j; b.textContent = String(j + 1).padStart(2, '0');
      li.append(b, s.dataset.title || '');
      ol.appendChild(li);
    });
    menu.replaceChildren(h4, ol);
    menu.addEventListener('click', e => { const li = e.target.closest('li'); if (li) { menu.classList.remove('on'); jump(+li.dataset.n); } e.stopPropagation(); });
  }
  addEventListener('keydown', e => {
    if (MODE !== 'present' || PRES) return;
    if (/^[0-9]$/.test(e.key)) { buf += e.key; clearTimeout(bufT); bufT = setTimeout(() => { buf = ''; ui(); }, 2500); ui(); return; }
    if (e.key === 'Enter' && buf) { e.preventDefault(); const n = +buf; buf = ''; if (n >= 1 && n <= N) jump(n - 1); ui(); return; }
    if (e.key === 'ArrowRight' && e.shiftKey) { e.preventDefault(); skip(); return; }
    if (['ArrowRight', 'PageDown', ' ', 'Enter', 'ArrowDown'].includes(e.key)) { e.preventDefault(); next(); }
    else if (['ArrowLeft', 'PageUp', 'Backspace', 'ArrowUp'].includes(e.key)) { e.preventDefault(); prev(); }
    else if (e.key === 'Home') { e.preventDefault(); if (!animating()) go(0, -1); }
    else if (e.key === 'End') { e.preventDefault(); if (!animating()) go(N - 1, 1); }
    else if (e.key === 'b' || e.key === 'B' || e.key === '.') black();
    else if (e.key === 'm' || e.key === 'M') menu && menu.classList.toggle('on');
    else if (e.key === 'n' || e.key === 'N') { notes && notes.classList.toggle('on'); ui(); }
    else if (e.key === 'f' || e.key === 'F') { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen && document.documentElement.requestFullscreen(); }
    else if (e.key === 'Escape') { menu && menu.classList.remove('on'); black(false); }
  });
  addEventListener('click', e => {
    if (MODE !== 'present' || PRES || e.target.closest('#menu,#hud a,button')) return;
    if (e.target.closest('#pg') && menu) { menu.classList.toggle('on'); return; }      // 쪽 번호를 누르면 빠른 이동(키보드 없는 기기)
    if (menu && menu.classList.contains('on')) { menu.classList.remove('on'); return; }
    e.clientX < innerWidth * .25 ? prev() : next();
  });

  /* ---------- 손가락: 옆으로 밀어 넘기기 ---------- */
  if (MODE === 'present' && !PRES && 'ontouchstart' in window) {
    document.documentElement.classList.add('touch');
    let t0 = null;
    const zoomed = () => window.visualViewport && visualViewport.scale > 1.05;      // 두 손가락으로 키워 보는 중에는 넘기지 않음
    addEventListener('touchstart', e => { t0 = e.touches.length === 1 && !zoomed() && !e.target.closest('#menu,.bld.is3d') ? e.touches[0] : null; }, { passive: true });
    addEventListener('touchend', e => {
      if (!t0 || e.touches.length) return;
      const t = e.changedTouches[0], dx = t.clientX - t0.clientX, dy = t.clientY - t0.clientY; t0 = null;
      if (Math.abs(dx) > 44 && Math.abs(dx) > Math.abs(dy) * 1.4) dx < 0 ? next() : prev();
    }, { passive: true });
    /* 세로로 든 휴대전화: 장이 작게 보이므로 돌려 보라고 한 번 알림 */
    if (!QS.has('still') && innerHeight > innerWidth && innerWidth < 900) {
      const tip = document.createElement('button'); tip.id = 'turn'; tip.type = 'button'; tip.textContent = L('가로로 돌리면 크게 보입니다 · 옆으로 밀어 넘기기', 'Rotate for a larger view · Swipe to move');
      const off = () => tip.remove();
      tip.onclick = () => {
        off();
        const el = document.documentElement;
        if (el.requestFullscreen) el.requestFullscreen().then(() => screen.orientation && screen.orientation.lock && screen.orientation.lock('landscape')).catch(() => {});
      };
      document.body.append(tip); setTimeout(off, 7000); addEventListener('orientationchange', off, { once: true });
    }
  }

  /* ---------- 차트 (ECharts) ---------- */
  const charts = {
    inst: new Map(),
    play(el) {
      if (!window.echarts) return;
      let c = this.inst.get(el);
      const spec = JSON.parse(el.dataset.chart);
      if (!c) { c = echarts.init(el, null, { renderer: 'svg', width: el.clientWidth, height: el.clientHeight }); this.inst.set(el, c); }
      c.clear(); c.setOption(Deck.chartOption(spec, el), true);
    },
  };
  /* ---------- 관계도 (D3) ---------- */
  const graphs = {
    play(el) {
      if (!window.d3) return;
      const spec = JSON.parse(el.dataset.graph);
      el.innerHTML = '';
      Deck.drawGraph(el, spec);
    },
  };
  /* ---------- Lottie ---------- */
  const lotties = {
    m: new Map(),
    get(el) {
      if (!window.lottie) return null;
      if (!this.m.has(el)) {
        const data = window.LOTTIE && window.LOTTIE[el.dataset.lottie];
        if (!data) return null;
        this.m.set(el, lottie.loadAnimation({ container: el, renderer: 'svg', loop: el.dataset.loop !== '0', autoplay: false, animationData: data }));
      }
      return this.m.get(el);
    },
  };

  /* ---------- 공개 API ---------- */
  const Deck = window.Deck = Object.assign(window.Deck || {}, { slides, N, go, jump, next, prev, skip, left, pressed, black, charts, graphs, lotties, build, animating, timing, speed: SPEED, mode: MODE, quality: QUAL === 'auto' ? 'full' : QUAL });
  if (QUAL === 'light' || QUAL === 'still' && !QS.has('still')) { lighten(); Deck.quality = QUAL; }
  Object.defineProperties(Deck, { busy: { get: () => busy, configurable: true }, persist: { get: () => !!BG.persist, configurable: true }, cur: { get: () => cur, configurable: true }, step: { get: () => step, configurable: true } });

  /* ---------- 시작 ---------- */
  function startPresent() {
    try { BG.init && BG.init({ N, slides, stage }); } catch (e) { console.warn('bg init', e); }
    const rawS = Number(QS.get('s'));
    const s0 = QS.get('s') && Number.isFinite(rawS) ? Math.max(0, Math.min(N - 1, Math.trunc(rawS) - 1)) : 0;
    watchSpeed();
    if (QS.has('still')) { cur = -1; enter(s0, 1, true); return; }
    if (s0 > 0) { cur = -1; enter(s0, 1, true); /* 바로 시작한 장도 연출 재생 */ const tl = build(s0); tl.pause(0); playStep(0); }
    else enter(0, 1);
  }
  /* 스크롤 모드: 장을 세로로 쌓고 Lenis로 부드럽게, ScrollTrigger로 등장 */
  function startScroll() {
    try { BG.init && BG.init({ N, slides, stage, scroll: true }); } catch (e) { console.warn(e); }
    let lastBG = -1;
    function setBG(j, d) { if (j === lastBG) return; const first = lastBG < 0; lastBG = j; cur = j; try { BG.go(j, N, d, first); } catch (e) {} ui(); }
    /* 확대·축소한 흐름의 실제 높이만큼 문서 높이를 잡음 */
    const flow = document.getElementById('flow');
    const size = () => { const k = Math.min(1, innerWidth / 1920); document.body.style.height = (1080 * N * k) + 'px'; if (flow) flow.style.height = 1080 * N + 'px'; };
    size(); addEventListener('resize', size);
    setBG(0, 1);
    slides.forEach((s, j) => {
      s.classList.add('on'); gsap.set(s, { autoAlpha: 1 });
      const tl = build(j);
      if (MODE === 'print') { tl.progress(1); $$('[data-a]', s).forEach(el => el._finish && el._finish()); return; }
      ScrollTrigger.create({
        trigger: s.parentElement.classList.contains('sw') ? s.parentElement : s, start: 'top 65%', end: 'bottom 35%',
        onEnter: () => { tl.timeScale(1.2).play(); setBG(j, 1); },
        onEnterBack: () => { setBG(j, -1); },
      });
    });
    if (MODE === 'scroll' && window.Lenis) {
      const lenis = new Lenis({ lerp: .09, smoothWheel: true });
      lenis.on('scroll', ScrollTrigger.update);
      gsap.ticker.add(t => lenis.raf(t * 1000)); gsap.ticker.lagSmoothing(0);
      Deck.lenis = lenis;
    }
    if (MODE === 'print') {
      charts && slides.forEach(s => $$('[data-a=chart]', s).forEach(el => { if (!charts.inst.has(el)) charts.play(el); }));
      $$('[data-a=graph]').forEach(el => { if (!el.firstChild) graphs.play(el); });
    }
  }
  /* 전·후 비교: 마우스를 올리면 가르는 선이 따라온다 */
  if (MODE !== 'print') $$('.cshot.ba').forEach(el => el.addEventListener('pointermove', e => {
    if (e.pointerType === 'touch') return;
    const b = el.getBoundingClientRect(); el.style.setProperty('--cut', Math.max(2, Math.min(98, (e.clientX - b.left) / b.width * 100)).toFixed(1) + '%');
  }));
  function boot() {
    if (PRES) return;
    slides.forEach(unglue); slides.forEach(fitTitle); slides.forEach(fitNums); slides.forEach(fitBody); slides.forEach(fitCells); slides.forEach(unglue);
    MODE === 'present' ? startPresent() : startScroll();
  }
  (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(() => requestAnimationFrame(boot));
})();
