/* 작성 과정: 슬라이드가 '만들어지는 모습'을 그대로 보여 주는 테마.
   - 카드·표·차트 = 마우스로 끌어서 그림 / 제목·글·숫자 = 글자 커서와 자판으로 타이핑 / 아이콘·선 = 펜으로 그림
   - 장마다 할 일(ops)을 차례로 늘어놓고, 시각 t 하나로 모든 모습을 계산한다(render).
     그래서 건너뛰기·되돌아가기·바로 이동을 해도 반쯤 만든 화면이 남지 않는다.
   - 글은 원래 요소를 그대로 두고 clip-path 로 글자 자리까지만 드러낸다 → 줄바꿈이 흔들리지 않는다.
   - 발표 모드에서만. 스크롤·인쇄·?still·움직임 줄이기는 엔진의 기본 등장(완성 상태)을 쓴다. */
(function () {
  const QS = new URLSearchParams(location.search);
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches || QS.has('still') || QS.has('print');
  const live = !RM && !QS.has('scroll') && !QS.has('presenter');
  const BUDGET = 8;                       /* 한 장을 만드는 데 쓰는 시간(초)의 위쪽 한계 */
  const SPECIAL = ['chart', 'graph', 'lottie', 'build', 'versus', 'ring', 'draw', 'bar', 'grow', 'rule'];
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const cl = v => Math.max(0, Math.min(1, v)), io = p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2, mix = (a, b, p) => a + (b - a) * p;
  const O = {}, plans = [];
  let stage, U = null, kinds = [], ring = false;

  /* ---------- 좌표: 화면 → 무대(1920×1080) ---------- */
  const sr = () => { const r = stage.getBoundingClientRect(); return { x: r.left, y: r.top, k: r.width / 1920 || 1 }; };
  const box = el => { const s = sr(), r = el.getBoundingClientRect(); return { x: (r.left - s.x) / s.k, y: (r.top - s.y) / s.k, w: r.width / s.k, h: r.height / s.k }; };

  /* ---------- 앞 층 도구 ---------- */
  function tools() {
    const f = document.createElement('div'); f.id = 'mkf'; f.setAttribute('aria-hidden', 'true');
    f.innerHTML = '<div class="ru x"><i></i></div><div class="ru y"><i></i></div><div class="fr"><b></b><b></b><b></b><b></b></div><div class="ca"></div>' +
      `<div class="kb">${'<i></i>'.repeat(36)}<i class="sp"></i></div>` +
      '<svg class="cu" viewBox="0 0 46 56"><circle cx="4" cy="4" r="20"/><path d="M4 4v38l10-9 7 16 8-4-7-15h14z"/></svg>';
    stage.appendChild(f);
    U = { f, rx: $('.ru.x i', f), ry: $('.ru.y i', f), fr: $('.fr', f), ca: $('.ca', f), kb: $('.kb', f), keys: $$('.kb i', f), cu: $('.cu', f), ck: $('.cu circle', f), dn: null };
  }
  /* 커서: a = 진하기, click = 누름 물결 0~1 */
  function cursor(x, y, a = 1, click = 0) {
    U.cu.style.transform = `translate(${x - 4}px,${y - 4}px) scale(${click > 0 && click < 1 ? .88 : 1})`; U.cu.style.opacity = a;
    U.ck.style.opacity = click > 0 && click < 1 ? 1 - click : 0; U.ck.setAttribute('r', 8 + click * 22);
    U.rx.style.transform = `translateX(${x}px)`; U.ry.style.transform = `translateY(${y}px)`; U.rx.style.opacity = U.ry.style.opacity = a;
  }
  function frame(b, fill) {
    if (!b) { U.fr.style.opacity = 0; return; }
    Object.assign(U.fr.style, { opacity: 1, transform: `translate(${b.x}px,${b.y}px)`, width: b.w + 'px', height: b.h + 'px' }); U.fr.classList.toggle('fill', !!fill);
  }
  function caret(c, on = 1) { if (!c) { U.ca.style.opacity = 0; return; } Object.assign(U.ca.style, { opacity: on, transform: `translate(${c.sx}px,${c.sy}px)`, height: c.sh + 'px' }); }
  function key(n) {                       /* n번째 글자를 칠 때 눌리는 글쇠 (-1 = 모두 뗌) */
    if (U.dn) U.dn.classList.remove('dn'); U.dn = null;
    if (n >= 0) { U.dn = U.keys[n % 6 === 5 ? 36 : (n * 17 + 5) % 36]; U.dn.classList.add('dn'); }
  }
  function rest() { cursor(0, 0, 0); frame(null); caret(null); key(-1); U.kb.classList.remove('on'); }

  /* ---------- 글: 글자마다 '여기까지 보임' 자리를 잰다 ---------- */
  function measure(el) {
    const R = el.getBoundingClientRect(), k = R.width / el.offsetWidth || 1, s = sr(), L = [], st = [];
    const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), rg = document.createRange();
    for (let n = tw.nextNode(); n; n = tw.nextNode()) for (let j = 0; j < n.length; j++) {
      rg.setStart(n, j); rg.setEnd(n, j + 1);
      const r = rg.getClientRects()[0]; if (!r || r.width < .5) continue;
      let ln = L[L.length - 1];
      if (!ln || (r.top > ln.b - r.height * .5) || r.bottom < ln.t + r.height * .3) L.push(ln = { t: r.top, b: r.bottom });
      ln.t = Math.min(ln.t, r.top); ln.b = Math.max(ln.b, r.bottom);
      st.push({ ln, l: r.left, r: r.right });
    }
    L.forEach((l, j) => { l.y0 = j ? ((L[j - 1].b + l.t) / 2 - R.top) / k : -60; l.y1 = j < L.length - 1 ? ((l.b + L[j + 1].t) / 2 - R.top) / k : R.height / k + 60; });
    const W = R.width / k + 80, at = (x, ln) => ({ sx: (x - s.x) / s.k + 3, sy: (ln.t - s.y) / s.k + (ln.b - ln.t) / s.k * .12, sh: (ln.b - ln.t) / s.k * .76 });
    const pts = st.map(c => {
      const x = ((c.r - R.left) / k + 2).toFixed(1), a = c.ln.y0.toFixed(1), b = c.ln.y1.toFixed(1);
      return { clip: `polygon(-80px -60px,${W}px -60px,${W}px ${a}px,${x}px ${a}px,${x}px ${b}px,-80px ${b}px)`, ...at(c.r, c.ln) };
    });
    if (!pts.length) return null;
    const x0 = Math.min(...st.map(c => c.l)), x1 = Math.max(...st.map(c => c.r)), y0 = L[0].t, y1 = L[L.length - 1].b;
    return { pts, first: at(st[0].l - 4, st[0].ln), b: { x: (x0 - s.x) / s.k, y: (y0 - s.y) / s.k, w: (x1 - x0) / s.k, h: (y1 - y0) / s.k } };
  }

  /* ---------- 한 요소 안에서 칠 글과 그릴 그림을 화면 순서로 모음 ---------- */
  const owner = n => { let e = n.closest('[data-a]'); while (e && e.dataset.a === 'count') { const p = e.parentElement.closest('[data-a]'); if (!p) break; e = p; } return e; };
  function parts(E, src) {
    const out = [], seen = new Set();
    const inside = n => { for (let e = n; e && e !== E.parentElement; e = e.parentElement) if (seen.has(e)) return true; return false; };
    const tw = document.createTreeWalker(E, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = tw.currentNode; n; n = tw.nextNode()) {
      const e = n.nodeType === 3 ? n.parentElement : n;
      if (e.closest('.more') || inside(e) || (E === src && owner(e) !== E)) continue;
      if (n.nodeType === 3) {
        if (!n.textContent.trim()) continue;
        let u = e; while (u !== E && getComputedStyle(u).display === 'inline') u = u.parentElement;
        seen.add(u); out.push({ text: u });
      } else if (n !== E && (n.matches('svg,img,video,canvas,picture') || (!n.firstChild && n.offsetWidth > 0))) { seen.add(n); out.push({ pic: n }); }
    }
    /* 글 묶음 안에 든 다른 묶음은 함께 드러나므로 뺌 */
    return out.filter(o => !out.some(q => q !== o && q.text && q.text !== (o.text || o.pic) && q.text.contains(o.text || o.pic)));
  }
  const boxy = (el, b) => { const c = getComputedStyle(el); return b.w > 160 && b.h > 70 && (el.matches('img,figure') || c.backgroundImage !== 'none' || !/, 0\)$|transparent/.test(c.backgroundColor) || (parseFloat(c.borderTopWidth) && parseFloat(c.borderLeftWidth))); };
  const show = (el, on) => { el.style.visibility = on ? 'inherit' : 'hidden'; el.style.opacity = on ? 1 : 0; };

  /* ---------- 장 하나의 작업 순서 ---------- */
  function plan(tl, s) {
    const ops = [], cues = []; let P = { x: 1560, y: 940 }, T = .1, sel = null;
    const add = (d, apply, ui, adv = d) => { ops.push({ d, adv, apply, ui, last: -1 }); };
    const move = (x, y, d = .34) => { const a = P, b = P = { x, y }, f = sel; add(d, null, p => { const q = io(p); cursor(mix(a.x, b.x, q), mix(a.y, b.y, q) - Math.sin(q * Math.PI) * 18); frame(f); caret(null); }); };
    const drag = (b, apply, d = .46, keep = true) => {
      move(b.x, b.y, .3); P = { x: b.x + b.w, y: b.y + b.h }; sel = keep ? b : null;
      add(d, apply, p => { const q = io(p); frame({ x: b.x, y: b.y, w: Math.max(4, b.w * q), h: Math.max(4, b.h * q) }, true); cursor(b.x + b.w * q, b.y + b.h * q, 1, p); caret(null); });
    };
    const type = (u, solo) => {
      const m = measure(u); if (!m) return;
      const n = m.pts.length, C = P, f = sel;
      const el = u, own = u.style.clipPath, apply = p => { const j = p >= 1 ? n : Math.floor(p * n); el.style.clipPath = j >= n ? own : j ? m.pts[j - 1].clip : 'inset(0 0 100% 0)'; };
      add(Math.min(solo ? 1.5 : .75, Math.max(.16, n * (solo ? .062 : .036))), apply, p => {
        const j = Math.min(n - 1, Math.floor(p * n)); cursor(C.x, C.y, .5); frame(f); caret(j ? m.pts[j - 1] : m.first); key(p < 1 ? j : -1);
      });
      ops[ops.length - 1].kb = 1;
    };
    const pic = n => {
      const b = box(n), C = P, f = sel, line = n.matches('svg') && !n.closest('.orb') ? $$('path,line,polyline,circle,rect,ellipse', n).filter(q => q.getTotalLength) : [];
      const len = line.map(q => q.getTotalLength());
      P = { x: b.x + b.w, y: b.y + b.h * .7 };
      const Q = P;
      add(b.w < 30 ? .12 : .3, p => {
        n.style.opacity = p > 0 ? 1 : 0;
        if (line.length) line.forEach((q, j) => { q.style.strokeDasharray = p >= 1 ? '' : len[j]; q.style.strokeDashoffset = p >= 1 ? '' : len[j] * (1 - io(p)); });
        else n.style.scale = p >= 1 ? '' : .4 + .6 * io(p);
      }, p => { cursor(mix(C.x, Q.x, io(cl(p * 2))), mix(C.y, Q.y, io(cl(p * 2))), 1, cl(p * 2 - 1)); frame(f); caret(null); });
    };
    /* 길을 따라 그리기: 막대·고리·선 */
    const trace = (el, kind) => {
      let pt;
      if (kind === 'draw' || kind === 'ring') {
        const q = el.getTotalLength ? el : $('path,line,polyline,circle', el), m = q.getScreenCTM(), S = sr(), L = q.getTotalLength() * (kind === 'ring' ? +(el.dataset.v || 1) : 1);
        pt = p => { const a = q.getPointAtLength(L * p).matrixTransform(m); return { x: (a.x - S.x) / S.k, y: (a.y - S.y) / S.k }; };
      } else { const b = box(el), v = kind === 'bar' ? +(el.dataset.v || 1) : 1; pt = p => ({ x: b.x + b.w * v * p, y: b.y + b.h / 2 }); }
      const a = pt(0); sel = null; move(a.x, a.y, .26); P = pt(1);
      add(kind === 'ring' ? 1.5 : 1.1, null, p => { const c = pt(io(p)); cursor(c.x, c.y); frame(null); caret(null); }, .8);
      ops[ops.length - 1].cue = [kind, el];
    };

    const all = $$('[data-a]', s), steps = Math.max(0, ...all.map(e => +(e.dataset.step || 0))), marks = [], boards = new Set();
    /* 표지·마무리: 오른쪽에 도형 세 개를 먼저 그림 */
    if (!ring && ['cover', 'ending'].includes(s.dataset.layout)) {
      const grow = (el, x, y) => p => { el.style.opacity = p > 0 ? 1 : 0; el.style.transformOrigin = `${x}px ${y}px`; el.style.transform = p >= 1 ? '' : `scale(${Math.max(.01, io(p))})`; };
      const c = $('#mk .a1'), r = $('#mk .a2'), l = $('#mk .a3'), L = l.getTotalLength();
      drag({ x: 1430, y: 240, w: 360, h: 360 }, grow(c, 1430, 240), .5); drag({ x: 1350, y: 540, w: 270, h: 270 }, grow(r, 1350, 540), .45);
      sel = null; move(1300, 430, .3); P = { x: 1810, y: 690 };
      add(.8, p => { l.style.opacity = p > 0 ? 1 : 0; l.style.strokeDasharray = L; l.style.strokeDashoffset = L * (1 - io(p)); }, p => { const q = l.getPointAtLength(L * io(p)); cursor(q.x, q.y); frame(null); caret(null); });
    }
    for (let k = 0; k <= steps; k++) {
      marks.push([k, ops.length]);
      all.filter(e => +(e.dataset.step || 0) === k).forEach(src => {
        const kind = src.dataset.a;
        /* 표·비교 보드처럼 단계 표시가 없는 바깥 판은 첫 줄을 채우기 전에 먼저 끌어서 그림 */
        for (let e = src.parentElement; e && e !== s; e = e.parentElement) {
          if (e.dataset.a || boards.has(e) || !boxy(e, box(e))) continue;
          boards.add(e); drag(box(e), (el => p => show(el, p >= 1))(e), .5, false);
        }
        if (SPECIAL.includes(kind)) {
          if (['ring', 'draw', 'bar', 'grow', 'rule'].includes(kind)) { try { trace(src, kind); } catch (e) { add(.4, null, null); ops[ops.length - 1].cue = [kind, src]; } return; }
          drag(box(src), null, .4, false); add(.3, null, p => { frame(null); caret(null); cursor(P.x, P.y); }); ops[ops.length - 1].cue = [kind, src]; return;
        }
        let E = src;
        if (kind === 'count') { if (owner(src) !== src) return; E = src.closest('.v') || src; }
        const kin = [src, ...$$('[data-a=count]', E)], b = box(E), ps = src instanceof SVGElement ? [] : parts(E, src);
        const reveal = p => kin.forEach(e => show(e, p >= 1));
        if (src instanceof SVGElement || !ps.length) { drag(b, reveal, .34, false); return; }
        if (boxy(E, b)) { drag(b, reveal); ps.forEach(o => o.text ? type(o.text) : pic(o.pic)); }
        else {
          /* 맨바탕의 글: 글상자를 눌러 고르고 친다 */
          const one = ps.length === 1 && ps[0].text; sel = null;
          /* 테두리는 요소 폭이 아니라 글과 그림이 실제로 차지한 자리에 맞춤 */
          const bs = ps.map(o => o.text ? (measure(o.text) || {}).b : box(o.pic)).filter(Boolean);
          if (bs.length) { b.x = Math.min(...bs.map(q => q.x)); b.y = Math.min(...bs.map(q => q.y)); b.w = Math.max(...bs.map(q => q.x + q.w)) - b.x; b.h = Math.max(...bs.map(q => q.y + q.h)) - b.y; }
          move(b.x + Math.min(b.w, 60), b.y + b.h * .6, one ? .3 : .16); sel = { x: b.x - 12, y: b.y - 8, w: b.w + 24, h: b.h + 16 };
          add(.06, p => reveal(p > 0 ? 1 : 0), (c => p => { cursor(c.x, c.y, 1, p); frame(null); })(P)); ps.forEach(o => o.text ? type(o.text, one) : pic(o.pic));
        }
      });
      add(.22, null, (c => () => { cursor(c.x, c.y); frame(null); caret(null); })(P));
    }
    const C = P; add(.3, null, p => { cursor(C.x, C.y, 1 - p); frame(null); caret(null); });

    /* 할 일이 많은 장은 전체를 빠르게 감아 BUDGET 안에 끝냄 */
    const f = Math.min(1, BUDGET / ops.reduce((a, o) => a + o.adv, 0)); let t = T;
    ops.forEach(o => { o.t = t; t += o.adv * f; o.d *= o.cue ? 1 : f; if (o.cue) cues.push([...o.cue, o.t]); });
    tl.clear(true); tl.addLabel('L0', 0);
    cues.forEach(([kind, el, at]) => O[kind](tl, el, at));
    marks.forEach(([k, j], n) => {
      const next = marks[n + 1]; if (k) tl.addLabel('S' + k, ops[j].t - .01);
      tl.addLabel('E' + k, next ? ops[next[1]].t - .02 : Math.max(t, tl.duration()));
    });
    const D = Math.max(t, tl.duration()), pl = { ops, D }, o = { t: 0 };
    tl.fromTo(o, { t: 0 }, { t: D, duration: D, ease: 'none', immediateRender: false, onUpdate: () => render(pl, o.t) }, 0);
    return pl;
  }
  function render(pl, t) {
    let now = null;
    for (const o of pl.ops) {
      const p = t >= pl.D ? 1 : cl((t - o.t) / o.d);
      if (o.apply && p !== o.last) o.apply(p);
      o.last = p;
      if (t >= o.t) now = o;
    }
    if (t >= pl.D || !now) { rest(); return; }
    if (!now.kb && U.dn) key(-1);
    if (now.ui) now.ui(now.last);
    U.kb.classList.toggle('on', !!now.kb);
  }

  window.DeckBG = {
    peak: false,  /* 절정(peak)도 커서가 그리는 차례와 부딪혀 하지 않음 */
    link: false,   /* 글은 커서가 새로 치는 것이 이 테마의 말투라, 앞 장 글이 날아오지 않음 */
    init(o) {
      stage = $('#stage');
      const all = Array.from(o.slides); kinds = all.map(s => s.dataset.layout);
      ring = !!(all[0] && all[0].querySelector('.orb')); $('#mk').classList.toggle('ring', ring);
      if (!o.scroll) { tools(); rest(); }
    },
    anims(A) {
      if (!live) return;
      SPECIAL.forEach(k => { O[k] = A[k]; });
      Object.keys(A).forEach(k => { A[k] = tl => tl; });      /* 순서는 slideTimeline 이 새로 짠다 */
    },
    /* 오프닝: 작업판이 펼쳐지고 눈금자가 밀려 들어오면 커서가 들어와 첫 도형을 그리기 시작 */
    intro(done) {
      if ((window.DECK && DECK.intro === false) || !live || kinds[0] !== 'cover') { done(); return null; }
      const tl = gsap.timeline(), o = { p: 0 };
      tl.fromTo('#mk .dots', { autoAlpha: 0, scale: 1.12 }, { autoAlpha: 1, scale: 1, duration: MO.slow, ease: MO.settle }, 0)
        .fromTo('#mkf .ru.x', { yPercent: -100 }, { yPercent: 0, duration: MO.fast, ease: MO.enter }, .15)
        .fromTo('#mkf .ru.y', { xPercent: -100 }, { xPercent: 0, duration: MO.fast, ease: MO.enter }, .15)
        .to(o, { p: 1, duration: MO.base, ease: MO.move, onUpdate: () => cursor(mix(1980, 1560, o.p), mix(1120, 940, o.p)) }, .35)
        .call(done);
      return tl;
    },
    slideTimeline(tl, i, N, s) { if (live) plans[i] = plan(tl, s); },
    go(i, N, dir, instant) {
      const sec = kinds[i] === 'section', sh = $('#mk .sheet');
      if (U) rest();
      if (plans[i]) render(plans[i], 0), U && rest();
      gsap.killTweensOf(sh);
      if (instant) gsap.set('#mk .dots,#mkf .ru', { autoAlpha: 1, scale: 1, xPercent: 0, yPercent: 0 });   /* 오프닝 도중 바로 이동해도 작업판이 온전하게 */
      if (sec && !instant && live && dir > 0) return 1.3;      /* 색 면은 swap 이 그림 */
      gsap.set(sh, { width: '100%', height: '100%' });
      gsap.to(sh, { opacity: sec ? 1 : 0, duration: instant ? 0 : MO.quick, ease: MO.move });
      return instant ? 0 : .6;
    },
    swap(T, out, inn, dir, tin) {
      const sh = $('#mk .sheet');
      if (inn.dataset.layout === 'section' && dir > 0 && live) {
        const o = { p: 0 };
        T.set(sh, { opacity: 1, width: 0, height: 0 }, 0)
          .to(o, { p: 1, duration: tin - .05, ease: MO.move, onUpdate() { const w = 1920 * o.p, h = 1080 * o.p; sh.style.width = w + 'px'; sh.style.height = h + 'px'; frame(o.p < 1 ? { x: 0, y: 0, w, h } : null); cursor(w, h, o.p < 1 ? 1 : 0); } }, 0)
          .set(out, { autoAlpha: 0 }, tin).set(inn, { autoAlpha: 1, x: 0 }, tin);
        return;
      }
      T.to(out, { autoAlpha: 0, x: dir > 0 ? -140 : 140, duration: MO.quick, ease: MO.exit }, 0);
      if (dir > 0) T.set(inn, { autoAlpha: 1, x: 0 }, tin);
      else T.fromTo(inn, { autoAlpha: 0, x: -90 }, { autoAlpha: 1, x: 0, duration: MO.fast, ease: MO.enter }, tin);
    },
  };
})();
