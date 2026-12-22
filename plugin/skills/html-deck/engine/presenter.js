/* =====================================================================
   발표자 보기 (P 키) — 같은 파일을 ?presenter 로 연 두 번째 창
   - 발표 창: P → 발표자 창을 열고, 장이 바뀔 때마다 알림
   - 발표자 창: 지금 장 · 다음 장(완성 상태 미리보기) · 메모 · 경과 시간 · 시계 · 진행 막대
     → ← Space 등으로 넘기면 발표 창이 따라감. T 시간 다시, B 화면 끄기, + − 메모 글자 크기, Esc 닫기
     원고에 minutes(발표 시간, 분)가 있으면 남은 시간과 빠르기(알맞음·늦음·빠름)를 보여 줌
   - 미리보기 창(?embed): 장 번호를 받아 그 장으로만 이동 (애니메이션 없이 완성 상태)
   두 창은 window.opener 의 postMessage 로 주고받고, 직접 연 경우를 위해 BroadcastChannel 도 함께 씀.
   ===================================================================== */
(function () {
  'use strict';
  const QS = new URLSearchParams(location.search);
  const ID = 'html-deck:' + (document.title || '') + ':' + (document.querySelectorAll('.slide').length);
  let bc = null;
  try { bc = new BroadcastChannel(ID); } catch (e) { bc = null; }
  const send = (win, msg) => { msg.id = ID; try { win && !win.closed && win.postMessage(msg, '*'); } catch (e) {} };
  const cast = msg => { msg.id = ID; try { bc && bc.postMessage(msg); } catch (e) {} };
  const mine = d => d && d.id === ID;

  /* ---------- 미리보기 창 ---------- */
  if (QS.has('embed')) {
    document.documentElement.classList.add('embed');
    addEventListener('message', e => { const d = e.data; if (mine(d) && d.t === 'show' && window.Deck) Deck.jump(d.n); });
    return;
  }

  /* ---------- 발표자 창 ---------- */
  if (QS.has('presenter')) {
    const slides = Array.from(document.querySelectorAll('.slide')), N = slides.length;
    const base = location.href.split(/[?#]/)[0];
    const root = document.createElement('div');
    root.id = 'pv';
    root.innerHTML = `
      <header><b class="cnt">01 / ${String(N).padStart(2, '0')}</b><span class="ttl"></span><span class="pace"></span>
        <button class="tm" title="눌러서 멈춤/계속 · T 다시">00:00</button><span class="clk"></span></header>
      <main>
        <section class="now"><h6>지금</h6><div class="fr"><iframe title="지금 장" src="${base}?still&nomenu&embed&s=1"></iframe></div></section>
        <aside>
          <section class="nx"><h6>다음 <span></span></h6><div class="fr"><iframe title="다음 장" src="${base}?still&nomenu&embed&s=${Math.min(2, N)}"></iframe><p class="end">마지막 장입니다</p></div></section>
          <section class="nt"><h6>메모 <small>+ − 글자 크기</small></h6><div class="tx"></div></section>
        </aside>
      </main>
      <footer><i class="pr"></i><span class="hint">→ Space 다음 · ← 이전 · 숫자+Enter 이동 · B 화면 끄기 · T 시간 다시 · Esc 닫기</span><em class="link"></em></footer>`;
    document.body.appendChild(root);
    document.title = '발표자 보기 — ' + document.title;
    const $ = s => root.querySelector(s);
    const [fNow, fNext] = root.querySelectorAll('iframe');
    let cur = 0, t0 = Date.now(), paused = 0, pauseAt = 0, fs = 34, buf = '', bufT = 0;
    const ready = new Set();
    [fNow, fNext].forEach(f => f.addEventListener('load', () => { ready.add(f); setTimeout(paint, 400); setTimeout(paint, 1500); }));
    function paint() {
      send(fNow.contentWindow, { t: 'show', n: cur });
      if (cur + 1 < N) send(fNext.contentWindow, { t: 'show', n: cur + 1 });
    }
    function show(n) {
      cur = Math.max(0, Math.min(N - 1, n));
      const s = slides[cur];
      $('.cnt').textContent = String(cur + 1).padStart(2, '0') + ' / ' + String(N).padStart(2, '0');
      $('.ttl').textContent = s.dataset.title || '';
      const nx = slides[cur + 1];
      $('.nx h6 span').textContent = nx ? (nx.dataset.title || '') : '';
      root.classList.toggle('last', !nx);
      $('.nt .tx').innerHTML = s.dataset.notes || '<i>메모 없음</i>';
      $('.pr').style.transform = `scaleX(${(cur + 1) / N})`;
      paint();
    }
    const opener = window.opener;
    const cmd = (k, n) => { const m = { t: 'cmd', k, n }; send(opener, m); if (!opener) cast(m); };
    addEventListener('message', e => { const d = e.data; if (mine(d) && d.t === 'state') { $('.link').textContent = ''; root.classList.toggle('black', !!d.black); show(d.n); } });
    if (bc) bc.onmessage = e => { const d = e.data; if (mine(d) && d.t === 'state') { root.classList.toggle('black', !!d.black); show(d.n); } };
    addEventListener('keydown', e => {
      if (/^[0-9]$/.test(e.key)) { buf += e.key; clearTimeout(bufT); bufT = setTimeout(() => { buf = ''; }, 2500); return; }
      if (e.key === 'Enter' && buf) { e.preventDefault(); clearTimeout(bufT); cmd('jump', +buf - 1); buf = ''; return; }
      if (e.key === 'ArrowRight' && e.shiftKey) { e.preventDefault(); cmd('skip'); }
      else if (['ArrowRight', 'PageDown', ' ', 'Enter', 'ArrowDown'].includes(e.key)) { e.preventDefault(); cmd('next'); }
      else if (['ArrowLeft', 'PageUp', 'Backspace', 'ArrowUp'].includes(e.key)) { e.preventDefault(); cmd('prev'); }
      else if (e.key === 'Home') cmd('jump', 0);
      else if (e.key === 'End') cmd('jump', N - 1);
      else if (e.key === 'b' || e.key === 'B' || e.key === '.') cmd('black');
      else if (e.key === 't' || e.key === 'T') { t0 = Date.now(); paused = 0; pauseAt = 0; }
      else if (e.key === '+' || e.key === '=') { fs = Math.min(64, fs + 4); $('.nt .tx').style.fontSize = fs + 'px'; }
      else if (e.key === '-') { fs = Math.max(18, fs - 4); $('.nt .tx').style.fontSize = fs + 'px'; }
      else if (e.key === 'Escape') window.close();
    });
    $('.tm').addEventListener('click', () => { if (pauseAt) { paused += Date.now() - pauseAt; pauseAt = 0; } else pauseAt = Date.now(); root.classList.toggle('paused', !!pauseAt); });
    /* 정해진 발표 시간: 메모가 긴 장에 시간을 더 주고, 지금 장에 있을 때와 견준다 */
    const goal = Math.max(0, +(window.DECK || {}).minutes || 0) * 60;
    const share = slides.map(s => ({ cover: .5, section: .35, ending: .4 }[s.dataset.layout] || 1) + Math.min(400, (s.dataset.notes || '').length) / 160);
    const upto = n => share.slice(0, n).reduce((a, b) => a + b, 0) / share.reduce((a, b) => a + b, 0) * goal;
    const words = v => (v >= 60 ? Math.floor(v / 60) + '분 ' : '') + (v < 600 ? v % 60 + '초' : '');
    function pace(s) {
      if (!goal) return;
      const left = goal - s, late = s - upto(cur + 1), early = upto(cur) - s, slack = Math.max(15, goal * .03);
      const k = left < 0 ? 'over' : late > slack ? 'late' : early > slack ? 'early' : 'ok';
      $('.pace').className = 'pace ' + k;
      $('.pace').textContent = left < 0 ? words(-left).trim() + ' 넘김' : words(left).trim() + ' 남음 · ' + { ok: '알맞음', late: words(Math.round(late)).trim() + ' 늦음', early: words(Math.round(early)).trim() + ' 빠름' }[k];
    }
    const two = v => String(v).padStart(2, '0');
    setInterval(() => {
      const ms = (pauseAt || Date.now()) - t0 - paused, s = Math.floor(ms / 1000);
      $('.tm').textContent = (s >= 3600 ? Math.floor(s / 3600) + ':' : '') + two(Math.floor(s / 60) % 60) + ':' + two(s % 60);
      pace(s);
      const d = new Date(); $('.clk').textContent = two(d.getHours()) + ':' + two(d.getMinutes());
    }, 500);
    if (!opener && !bc) $('.link').textContent = '발표 창과 연결되지 않았습니다 — 발표 창에서 P 키로 여세요';
    const rawS = Number(QS.get('s'));
    show(Number.isFinite(rawS) ? Math.trunc(rawS) - 1 : 0);
    /* 발표 창에 지금 상태를 물어봄 */
    const hello = { t: 'hello' }; send(opener, hello); cast({ t: 'hello' });
    return;
  }

  /* ---------- 발표 창 ---------- */
  if (document.documentElement.dataset.mode !== 'present') return;
  let pv = null, last = -1, dark = false;
  const state = () => { const m = { t: 'state', n: window.Deck ? Deck.cur : 0, black: document.documentElement.classList.contains('black') }; send(pv, m); cast(m); };
  function run(d) {
    if (!window.Deck) return;
    if (d.t === 'hello') { last = -1; state(); return; }
    if (d.t !== 'cmd') return;
    if (d.k === 'next') Deck.next(); else if (d.k === 'prev') Deck.prev(); else if (d.k === 'skip') Deck.skip(); else if (d.k === 'jump') Deck.jump(d.n); else if (d.k === 'black') Deck.black();
  }
  addEventListener('message', e => { if (mine(e.data)) run(e.data); });
  if (bc) bc.onmessage = e => { if (mine(e.data)) run(e.data); };
  addEventListener('keydown', e => {
    if ((e.key === 'p' || e.key === 'P') && !e.metaKey && !e.ctrlKey && !e.altKey) {
      const url = location.href.split(/[?#]/)[0] + '?presenter&s=' + ((window.Deck ? Deck.cur : 0) + 1);
      if (pv && !pv.closed) pv.focus(); else pv = window.open(url, 'deck-presenter', 'width=1280,height=800');
      setTimeout(state, 800);
    }
  });
  setInterval(() => { const b = document.documentElement.classList.contains('black'); if (window.Deck && (Deck.cur !== last || b !== dark) && Deck.cur >= 0) { last = Deck.cur; dark = b; state(); } }, 200);
})();
