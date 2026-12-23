/* =====================================================================
   HTML Deck — 마우스 오버 연출 + 자동 커서 (deck.js 다음에 실린다)
   단계: window.DECK.hover = 'light' | 'full'   ('off' 이면 이 파일이 빠짐)
   light : 올린 항목이 떠오르고 같은 줄의 나머지는 물러남 · more: 풀이 말풍선 · 표·막대 줄 강조
   full  : light + 카드 3D 기울기와 빛 반사 · 커서 조명 · 큰 글씨 시차 · 배경이 커서에 반응(DeckBG.pointer)

   자동 커서 (window.DECK.cursor = 'auto' 기본, 'off' 로 끔)
   - 마우스를 잡지 않아도, 장의 연출이 끝나면 시그니처 선의 머리 점과 같은 모양의 커서가 나타나
     그 장의 핵심 항목(강조 카드 · 풀이가 있는 항목 · 없으면 처음/끝)을 차례로 짚는다.
     짚은 항목은 떠오르고 풀이 말풍선이 뜨며, full 이면 카드가 기울고 배경이 커서를 따라 반응한다.
   - 한 장에 한 번만 돌고 사라진다. 실제 마우스를 움직이면 즉시 물러나고 사람이 우선.
   - 리모컨·키보드로만 발표해도(마우스 없는 기기) 동작한다.

   - 움직임 줄이기 설정, ?still ?print, 스크롤 모드에서는 아무것도 하지 않음
   - 마우스를 2.5초 움직이지 않으면 조명과 커서를 숨김
   ===================================================================== */
(function () {
  'use strict';
  const CFG = window.DECK || {}, QS = new URLSearchParams(location.search);
  const LV = CFG.hover;
  if (!LV || LV === 'off' || QS.has('print') || QS.has('still')) return;
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (RM) return;
  const MOUSE = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const PRESENT = !QS.has('scroll');
  const AUTO = PRESENT && CFG.cursor !== 'off' && !QS.has('nocursor');
  if (!MOUSE && !AUTO) return;
  const FULL = LV === 'full';
  const root = document.documentElement, stage = document.getElementById('stage');
  const BG = window.DeckBG || {};
  root.dataset.hover = FULL ? 'full' : 'light';

  /* 오버 대상: 카드형(떠오름)과 줄형(배경 강조) */
  const LIFT = '.card.deck,.numi,.tline .st,.rg,.py,.cn,.spec,.photos figure,.hero,.ig-ratio .pi,.ig-branch .bn,.ig-hier .hg,.screen .pin';
  const ROW = '.agenda .ag,.tbl .tr:not(.th),.fn,.vr,.side li,.cdesc li,.ig-stairs .sr,.ig-lanes .lr,.ig-gantt .gr,.ig-parts :is(.ap,.an),.screen .how li,.wk,.wl,.rog';
  const SEL = LIFT + ',' + ROW;
  const TILT = '.card.deck,.numi,.rg,.spec,.photos figure,.hero';

  const spot = document.createElement('div');
  spot.id = 'hvspot'; spot.className = 'bg-layer';
  if (FULL) stage.insertBefore(spot, document.getElementById('dim'));
  const tip = document.createElement('div'); tip.id = 'hvtip';

  const sk = () => stage.getBoundingClientRect().width / 1920 || 1;
  const visible = el => { const cs = getComputedStyle(el); return +cs.opacity > .9 && cs.visibility !== 'hidden'; };
  const slideOf = el => el.closest('.slide');
  const busy = () => window.Deck && Deck.mode === 'present' && Deck.animating && Deck.animating();

  /* ---------- 커서 위치 → 조명 · 시차 · 배경 반응 (무대 좌표 0~1920, 0~1080) ---------- */
  let raf = 0, at = null;
  function feed(x, y) { at = [x, y]; if (!raf) raf = requestAnimationFrame(frame); }
  function frame() {
    raf = 0; const [x, y] = at;
    if (FULL) {
      root.style.setProperty('--mx', x + 'px'); root.style.setProperty('--my', y + 'px');
      root.style.setProperty('--px', ((x / 1920) * 2 - 1).toFixed(3));
      root.style.setProperty('--py', ((y / 1080) * 2 - 1).toFixed(3));
    }
    if (BG.pointer) { try { BG.pointer(x / 1920, y / 1080, FULL); } catch (err) { BG.pointer = null; } }
  }
  function live(on) { root.classList.toggle('hv-live', on); if (on) root.classList.remove('hv-idle'); }

  /* ---------- 항목 오버 ---------- */
  let cur = null;
  function peers(el) {
    const p = el.parentElement;
    return p ? Array.from(p.children).filter(c => c !== el && c.matches(SEL)) : [];
  }
  /* 번호로 짝지어진 것(화면의 번호 ↔ 순서, 문서의 칸 ↔ 풀이)은 함께 밝힌다 */
  const mates = el => el.dataset.p ? Array.from(slideOf(el).querySelectorAll(`[data-p="${el.dataset.p}"]`)).filter(c => c !== el) : [];
  function enter(el) {
    if (cur === el) return;
    leave();
    if (busy() || !visible(el)) return;
    cur = el;
    el.classList.add('hv-on');
    /* 작업 목록: 짚은 줄의 그림으로 바꿈 */
    if (el.matches('.wk')) { const w = el.closest('.works'), n = w.querySelector(`.ws[data-k="${el.dataset.k}"]`); if (n) w.querySelectorAll('.ws').forEach(q => q.classList.toggle('on', q === n)); }
    peers(el).forEach(p => p.classList.add('hv-dim'));
    mates(el).forEach(p => p.classList.add('hv-mate'));
    const m = el.querySelector(':scope > .more, :scope .more');
    if (m) showTip(el, m);
  }
  function leave() {
    if (!cur) return;
    const el = cur; cur = null;
    el.classList.remove('hv-on');
    el.style.rotate = ''; el.style.removeProperty('--gx'); el.style.removeProperty('--gy');
    if (el._persp) { el.parentElement.style.perspective = ''; el._persp = false; }
    const s = slideOf(el);
    if (s) s.querySelectorAll('.hv-dim,.hv-mate').forEach(p => p.classList.remove('hv-dim', 'hv-mate'));
    tip.classList.remove('on');
  }
  /* 3D 기울기 + 빛 반사 (full) — 화면 좌표 cx, cy 기준 */
  function tilt(el, cx, cy) {
    if (!FULL || !el.matches(TILT)) return;
    const r = el.getBoundingClientRect();
    const dx = Math.max(-.5, Math.min(.5, (cx - r.left) / r.width - .5)), dy = Math.max(-.5, Math.min(.5, (cy - r.top) / r.height - .5));
    const mag = Math.min(1, Math.hypot(dx, dy) * 2);
    if (!el._persp) { el.parentElement.style.perspective = '1400px'; el._persp = true; }
    el.style.rotate = `${(-dy).toFixed(3)} ${dx.toFixed(3)} 0 ${(mag * 6).toFixed(2)}deg`;
    if (!el.querySelector(':scope > .hv-glare')) { const g = document.createElement('i'); g.className = 'hv-glare'; el.appendChild(g); }
    el.style.setProperty('--gx', ((dx + .5) * 100).toFixed(1) + '%');
    el.style.setProperty('--gy', ((dy + .5) * 100).toFixed(1) + '%');
  }
  /* 풀이 말풍선 (원고의 more:) */
  function showTip(el, m) {
    const s = slideOf(el); if (!s) return;
    tip.innerHTML = m.innerHTML;
    s.appendChild(tip);
    const sr = s.getBoundingClientRect(), er = el.getBoundingClientRect(), z = sr.width / 1920 || sk();
    const W = Math.min(620, Math.max(360, er.width / z));
    tip.style.width = W + 'px';
    let x = (er.left - sr.left) / z + (er.width / z - W) / 2;
    x = Math.max(60, Math.min(1920 - 60 - W, x));
    tip.style.left = x + 'px';
    /* 아래로 연다(제목·시그니처 선을 가리지 않게). 넘치면 아래 끝에 맞춰 올림 */
    const below = (er.bottom - sr.top) / z + 18, h = tip.offsetHeight;
    tip.style.top = Math.max(330, Math.min(below, 1050 - h)) + 'px';
    tip.classList.remove('up');
    requestAnimationFrame(() => tip.classList.add('on'));
  }

  /* ---------- 실제 마우스 ---------- */
  let human = 0, idleT = 0;
  if (MOUSE) {
    addEventListener('pointermove', e => {
      if (e.pointerType && e.pointerType !== 'mouse' && e.pointerType !== 'pen') return;
      human = performance.now();
      if (tour) stopTour();
      live(true);
      clearTimeout(idleT);
      idleT = setTimeout(() => { live(false); root.classList.add('hv-idle'); leave(); }, 2500);
      const r = stage.getBoundingClientRect(), k = r.width / 1920;
      feed((e.clientX - r.left) / k, (e.clientY - r.top) / k);
      if (cur) tilt(cur, e.clientX, e.clientY);
    }, { passive: true });
    document.addEventListener('pointerleave', () => { live(false); leave(); });
    document.addEventListener('pointerover', e => {
      if (tour) return;
      const el = e.target.closest && e.target.closest(SEL);
      if (!el || !slideOf(el) || !slideOf(el).classList.contains('on')) { if (cur && !(el && el === cur)) leave(); return; }
      enter(el);
    });
    document.addEventListener('pointerout', e => {
      if (!cur || tour) return;
      const to = e.relatedTarget;
      if (!to || !cur.contains(to)) leave();
    });
  }
  addEventListener('keydown', () => { stopTour(); leave(); });
  addEventListener('click', () => setTimeout(() => { if (!tour) leave(); }, 0));

  /* ---------- 자동 커서 ---------- */
  let tour = null, ghost = null, seen = -9, readyAt = 0;
  if (AUTO) {
    ghost = document.createElement('div'); ghost.id = 'ghost';
    stage.appendChild(ghost);
    gsap.set(ghost, { x: 960, y: 1000, autoAlpha: 0 });
  }
  const G = { x: 960, y: 1000 };
  /* 무대 좌표의 커서 → 조명·배경·기울기 */
  function ghostAt() {
    gsap.set(ghost, { x: G.x, y: G.y });
    feed(G.x, G.y);
    if (cur) { const r = stage.getBoundingClientRect(), k = r.width / 1920; tilt(cur, r.left + G.x * k, r.top + G.y * k); }
  }
  function center(el) {
    const r = el.getBoundingClientRect(), s = stage.getBoundingClientRect(), k = s.width / 1920;
    return [(r.left + r.width / 2 - s.left) / k, (r.top + r.height / 2 - s.top) / k, r.width / k, r.height / k];
  }
  /* 이 장에서 짚을 곳: 강조(hot)·풀이(more) 항목 → 없으면 처음과 끝 → 항목이 없으면 강조어 */
  function stops(s) {
    const items = Array.from(s.querySelectorAll(SEL)).filter(el => slideOf(el) === s && visible(el) && !el.closest('.th'));
    let pick = items.filter(el => el.matches('.hot,.has-more') || el.querySelector(':scope > .more'));
    if (!pick.length && items.length) pick = items.length <= 2 ? items : [items[0], items[items.length - 1]];
    if (s.dataset.layout === 'works') { const w = items.filter(el => s.querySelector(`.ws[data-k="${el.dataset.k}"]`)); if (w.length > 1) pick = w; }
    pick = pick.slice(0, 3).map(el => ({ el }));
    if (!pick.length) {
      const em = s.querySelector('.title em.hl, .big .v, .L-section .no, blockquote em.hl, .title');
      if (em) pick = [{ el: em, look: true }];
    }
    return pick;
  }
  function stopTour() {
    if (!tour) return;
    tour.kill(); tour = null;
    leave();
    gsap.to(ghost, { autoAlpha: 0, scale: .6, duration: .35, overwrite: 'auto' });
    live(false);
  }
  function startTour() {
    const s = Deck.slides[Deck.cur];
    if (!s) return;
    const list = stops(s);
    if (!list.length) return;
    tour = gsap.timeline({ onComplete() { tour = null; leave(); live(false); } });
    /* 시작 위치: 시그니처 선의 머리 점 근처에서 떠오름 */
    const sig = document.getElementById('sig');
    if (sig && sig.firstChild) {
      const h = sig.querySelector('.h').getBoundingClientRect(), r = stage.getBoundingClientRect(), k = r.width / 1920;
      G.x = (h.left + h.width / 2 - r.left) / k; G.y = (h.top + h.height / 2 - r.top) / k;
    }
    ghostAt();
    tour.call(() => live(true))
      .fromTo(ghost, { autoAlpha: 0, scale: .4 }, { autoAlpha: 1, scale: 1, duration: .45, ease: 'back.out(2)' });
    list.forEach((st, j) => {
      const [x, y, w, hgt] = center(st.el);
      const bend = (j % 2 ? -1 : 1) * 60;
      tour.to(G, { x, y: y - bend * .2, duration: 1.05, ease: 'power2.inOut', onUpdate: ghostAt }, j ? '+=0' : '+=.1')
        .to(G, { y, duration: .25, ease: 'power1.out', onUpdate: ghostAt })
        /* 눌러 보듯 한 번 맥박 */
        .fromTo(ghost, { scale: 1 }, { scale: .78, duration: .12, yoyo: true, repeat: 1, ease: 'power1.inOut' })
        .call(() => { if (!st.look) enter(st.el); });
      /* 항목 위에서 천천히 원을 그리며 머묾 → 카드가 따라 기울고 빛이 미끄러짐 */
      const dwell = st.el.querySelector && st.el.querySelector('.more') ? 3.2 : 2.1;
      const o = { a: 0 }, rx = Math.min(70, w * .22), ry = Math.min(36, hgt * .2);
      tour.to(o, { a: Math.PI * 2, duration: dwell, ease: 'sine.inOut', onUpdate() { G.x = x + Math.sin(o.a) * rx; G.y = y - (1 - Math.cos(o.a)) * ry * .5; ghostAt(); } })
        .call(() => leave());
    });
    tour.to(ghost, { autoAlpha: 0, scale: .6, duration: .5, ease: 'power2.in' }, '+=.1');
  }
  /* 장이 바뀌고 연출이 끝나면 한 번 돈다. 사람이 마우스를 쓴 지 3초가 안 됐으면 사람에게 양보 */
  if (AUTO) setInterval(() => {
    if (!window.Deck || Deck.mode !== 'present') return;
    const c = Deck.cur;
    if (c !== seen) { seen = c; stopTour(); readyAt = 0; return; }
    if (tour || readyAt < 0) return;
    if (busy()) { readyAt = 0; return; }
    const now = performance.now();
    if (!readyAt) { readyAt = now + 700; return; }
    if (now < readyAt) return;
    readyAt = -1;
    if (now - human < 3000) return;
    startTour();
  }, 150);
})();
