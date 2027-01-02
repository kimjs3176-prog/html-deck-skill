#!/usr/bin/env node
/* 완성된 HTML 발표자료 점검 (Playwright · Chromium)
   node scripts/check.js out/deck.html [--shots 폴더] [--press]
   - 모든 장을 완성 상태(?still)로 열어 오류 · 화면 밖으로 넘친 글자 · '한 단어만 남은 마지막 줄'을 찾음
   - --shots: 장마다 그림 저장 (scripts/sheet.py 로 한 장에 모아 보기)
   - --press: 실제 발표처럼 키를 눌러 끝까지 넘겨 보고, 누른 횟수를 셈
   - 작은 글자(18px 미만) · 대비 부족(실제 화면을 찍어 글자 뒤 배경을 재서 WCAG 기준: 24px 이상 3:1, 그 밖 4.5:1) · 깨진 그림
   - 자리표시 글(발표자·소속·연락처를 안 채움) · 글 겹침 · 가려진 글 · 도형 밖 글 · 제목 침범 · 빈 화면(본문이 칸 높이의 30% 미만)
   - --motion: 움직임 점검. 오프닝 2.5초 · 장 바꿈(누름 → 새 장 시작) 1.5초 · 장 안 연출 8초(org 건물 제외)를 넘거나, 앞 장에서 이어진 글이 제자리에 앉지 않거나,
     장을 넘기는 도중 두 장의 글자가 겹쳐 보이면 알림. 시간은 GSAP 시계로 재므로 느린 PC에서도 같은 값.
     화면 속도(fps)는 참고로만 찍음. --motion-only: 멈춘 화면 점검은 건너뛰고 이것만
   - --print: 브라우저 인쇄(?print)에서 바탕에 묻혀 사라지는 글을 찾음 (이것만은 --print-only)
   - --only 3,7-9: 고친 장만 다시 점검 (멈춘 화면·인쇄 점검에 적용)
   - --no-contrast: 대비 검사 생략(빠르게) · --jobs N: 나란히 볼 창 수(기본 CPU 절반, 최대 4) */
const path = require('path'), fs = require('fs');
const { pathToFileURL } = require('url');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.error('Playwright가 필요합니다: npm i -D playwright && npx playwright install chromium'); process.exit(2); }
const args = process.argv.slice(2);
const si = args.indexOf('--shots'), ri = args.indexOf('--capture-report'), oi = args.indexOf('--only'), ti = args.indexOf('--texts'), bi = args.indexOf('--bare'), pi = args.indexOf('--parts');
const valuePositions = new Set([si, ri, oi, ti, bi, pi, args.indexOf('--jobs')].filter(i => i >= 0).map(i => i + 1));
const KNOWN = ['--shots', '--capture-report', '--only', '--texts', '--bare', '--parts', '--jobs', '--motion', '--motion-only', '--print', '--print-only', '--press', '--no-contrast'];
const odd = args.find((a, j) => a.startsWith('--') && !valuePositions.has(j) && !KNOWN.includes(a));
if (odd) { console.error(`모르는 옵션: ${odd} (쓸 수 있는 것: ${KNOWN.join(' ')})`); process.exit(2); }
const file = path.resolve(args.find((a, j) => !a.startsWith('--') && !valuePositions.has(j)) || '');
const shots = si >= 0 ? path.resolve(args[si + 1]) : null;
const report = ri >= 0 ? path.resolve(args[ri + 1]) : null;
/* 내보내기용: --texts 파일 → 장마다 글의 자리와 모양(JSON), --bare 폴더 → 그 글을 지운 그림, --parts 폴더 → 등장 요소마다 배경 없는 그림 */
const textsTo = ti >= 0 ? path.resolve(args[ti + 1]) : null, bare = bi >= 0 ? path.resolve(args[bi + 1]) : null, parts = pi >= 0 ? path.resolve(args[pi + 1]) : null, texts = [];
const textmap = textsTo ? require('./textmap.js') : null;
/* --only 3,7-9 → 그 장만 */
const only = oi >= 0 ? String(args[oi + 1] || '').split(',').map(x => x.trim().match(/^(\d+)(?:-(\d+))?$/)) : null;
if (only && only.some(m => !m)) { console.error('--only 는 3 또는 3,7-9 처럼 적습니다'); process.exit(2); }
const wanted = i => !only || only.some(m => i >= +m[1] && i <= +(m[2] || m[1]));
const motionOnly = args.includes('--motion-only'), motion = motionOnly || args.includes('--motion');
const printOnly = args.includes('--print-only'), print = printOnly || args.includes('--print'), press = args.includes('--press'), contrast = !args.includes('--no-contrast');
/* 한꺼번에 여는 창 수: --jobs N, 없으면 CPU 절반(1~4) */
const ji = args.indexOf('--jobs'), JOBS = Math.max(1, ji >= 0 ? parseInt(args[ji + 1], 10) || 1 : Math.min(4, Math.floor(require('os').cpus().length / 2)));
if (!fs.existsSync(file) || !fs.statSync(file).isFile()) { console.error('파일이 없습니다:', file); process.exit(2); }
/* 장 안의 글: 자리·색·크기 (작은 글자·깨진 그림도 함께) */
const gather = sel => {
      const s = document.querySelector(sel), out = { small: [], broken: [], items: [] }, seen = new Set();
      const vis = el => { for (let n = el; n && n !== document.body; n = n.parentElement) { const c = getComputedStyle(n); if (c.display === 'none' || c.visibility === 'hidden' || +c.opacity === 0) return false; } return true; };
      const op = el => { let o = 1; for (let n = el; n && n !== document.body; n = n.parentElement) o *= +getComputedStyle(n).opacity; return o; };
      const walk = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
      let t;
      while ((t = walk.nextNode())) {
        const el = t.parentElement, txt = t.textContent.trim();
        if (!txt || !el || seen.has(el) || el.closest('svg,.more,.mdot,i[aria-hidden=true],.chartbox,.lottie')) continue;
        seen.add(el);
        if (!vis(el)) continue;
        const rg = document.createRange(); rg.selectNodeContents(t); const rc = rg.getBoundingClientRect();
        if (rc.width < 2 || rc.height < 2) continue;
        const cs = getComputedStyle(el), fs = parseFloat(cs.fontSize);
        if (fs < 18) out.small.push(`${Math.round(fs)}px "${txt.slice(0, 24)}"`);
        const fill = cs.webkitTextFillColor || cs.color;
        out.items.push({ x: rc.left, y: rc.top, w: rc.width, h: rc.height, fill, color: cs.color, fs, fw: +cs.fontWeight || 400, op: op(el), txt: txt.slice(0, 24) });
      }
      s.querySelectorAll('img').forEach(im => { if (vis(im) && (!im.getAttribute('src') || (im.complete && !im.naturalWidth))) out.broken.push((im.getAttribute('alt') || im.getAttribute('src') || '(경로 없음)').slice(0, 40)); });
      return out;
};
/* 글자를 지운 화면을 찍어 글자 뒤 바탕과의 대비를 잰다 → 기준에 못 미치는 글 목록 */
async function measure(p, items) {
      /* 색 전환이 걸린 글(배지)이 투명해지는 도중에 재거나, 되돌아오는 도중에 찍히지 않게 */
      await p.addStyleTag({ content: '*,*::before,*::after{transition:none!important}' });
      const st = await p.addStyleTag({ content: '.slide *,#ghost,#hvtip{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;caret-color:transparent!important}' });
      await p.waitForTimeout(120);
      const png = (await p.screenshot({ type: 'png' })).toString('base64');
      const low = await p.evaluate(async ({ png, items }) => {
        const im = new Image(); im.src = 'data:image/png;base64,' + png; await im.decode();
        const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height;
        const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(im, 0, 0);
        const k = im.width / innerWidth;
        const parse = c => { const m = c.match(/[\d.]+/g); if (!m) return null; if (/^color\(srgb/.test(c)) return [m[0] * 255, m[1] * 255, m[2] * 255, m[3] != null ? +m[3] : 1]; return [+m[0], +m[1], +m[2], m[3] != null ? +m[3] : 1]; };
        const L = ([r, g, b]) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
        const out = [];
        items.forEach(it => {
          let c = parse(it.fill); if (!c || c[3] < .05) return;            /* 그라디언트로 칠한 글자는 건너뜀 */
          const pts = [];
          for (let a = 0; a < 5; a++) for (let b = 0; b < 3; b++) {
            const x = Math.round((it.x + it.w * (.1 + .2 * a)) * k), y = Math.round((it.y + it.h * (.25 + .25 * b)) * k);
            if (x < 0 || y < 0 || x >= cv.width || y >= cv.height) continue;
            pts.push(Array.from(cx.getImageData(x, y, 1, 1).data));
          }
          if (!pts.length) return;
          pts.sort((p1, p2) => L(p1) - L(p2));
          const bg = pts[pts.length >> 1], a = c[3] * it.op;
          const rate = q => { const l1 = L([0, 1, 2].map(j => c[j] * a + q[j] * (1 - a))), l2 = L(q); return (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05); };
          const ratio = rate(bg);
          const need = it.fs >= 24 || (it.fs >= 19 && it.fw >= 700) ? 3 : 4.5;
          if (ratio < need) out.push({ ratio, need, txt: it.txt });
          else {                       /* 가운데 값은 괜찮아도 글 한쪽이 밝은 그림 위에 걸친 때 */
            const worst = pts.map(rate).sort((p1, p2) => p1 - p2)[Math.min(3, pts.length - 1)];
            if (worst < need * .9) out.push({ ratio: worst, need, txt: it.txt, part: 1 });
          }
        });
        return out;
      }, { png, items });
      await st.evaluate(n => n.remove());
      return low;
}
/* 인쇄(?print): 장마다 바탕과 함께 찍어 보고, 종이에서 사라지는 글을 찾는다 */
async function checkPrint(p, N) {
  const problems = [];
  await p.emulateMedia({ media: 'print' });
  await p.goto(url('?print')); await p.waitForFunction(() => window.Deck && document.querySelectorAll('#flow .slide').length); await p.waitForTimeout(1500);
  for (let i = 1; i <= N; i++) {
    if (!wanted(i)) continue;
    await p.evaluate(i => document.querySelectorAll('#flow .slide').forEach((s, j) => { s.style.display = j === i - 1 ? '' : 'none'; s.classList.toggle('pcur', j === i - 1); }), i);
    const info = await p.evaluate(gather, '#flow .slide.pcur');
    if (!info.items.length) { problems.push(`${i}장 인쇄: 보이는 글이 없음`); continue; }
    (await measure(p, info.items)).filter(x => x.ratio < 1.6 && !x.part).forEach(x => problems.push(`${i}장 인쇄하면 안 보임: ${x.ratio.toFixed(1)}:1 "${x.txt}"`));
  }
  await p.emulateMedia({ media: null });
  return problems;
}
const LIMIT = { intro: 2.5, turn: 1.5, slide: 8 };
async function checkMotion(p, N) {
  const problems = [];
  await p.goto(url('?nomenu'));
  await p.waitForFunction(() => window.Deck && Deck.cur === 0);
  /* 오프닝: 첫 장의 글이 나오기 시작할 때까지 */
  const hasIntro = await p.evaluate(() => !!(window.DeckBG && DeckBG.intro) && DECK.intro !== false);
  if (hasIntro) await p.waitForFunction(() => Deck.timing.intro > 0, null, { timeout: 120000 }).catch(() => problems.push('오프닝이 끝나지 않음'));
  const intro = await p.evaluate(() => Deck.timing.intro);
  if (intro > LIMIT.intro) problems.push(`오프닝 ${intro.toFixed(1)}초 (기준 ${LIMIT.intro}초)`);
  const rows = [];
  for (let i = 1; i < N; i++) {
    const r = await p.evaluate(async i => {
      Deck.jump(i - 1); await new Promise(f => setTimeout(f, 60));
      Deck.skip();
      Deck.go(i, 1);
      const T = Deck.busy, S = Deck.speed, tin = Deck.timing.tin, tl = Deck.build(i), a = Deck.slides[i - 1], b = Deck.slides[i];
      const out = { turn: tin / S, slide: (Deck.pressed && Deck.pressed(i) ? tl.labels['E' + (Deck.pressed(i) - 1)] : tl.duration()) / S, lay: b.dataset.layout, hit: null };
      /* 줌 계열은 장마다 캔버스의 다른 자리에 있어 겹칠 수 없음 */
      if (T && !Deck.persist) {
        T.pause();
        const seen = el => { let o = 1; for (let n = el; n && n.id !== 'stage'; n = n.parentElement) { const c = getComputedStyle(n); if (c.visibility === 'hidden' || c.display === 'none') return 0; o *= +c.opacity; } return o; };
        const texts = s => {
          const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT), L = [];
          for (let n = w.nextNode(); n; n = w.nextNode()) {
            if (!n.textContent.trim() || n.parentElement.closest('.more,.mdot,i[aria-hidden=true]')) continue;
            const rg = document.createRange(); rg.selectNodeContents(n); const q = rg.getBoundingClientRect();
            if (q.width < 4 || q.height < 4) continue;
            const o = seen(n.parentElement); if (o > .3) L.push({ q, o, t: n.textContent.trim().slice(0, 16) });
          }
          return L;
        };
        for (let k = 1; k <= 16 && !out.hit; k++) {
          const t = T.duration() * k / 16;
          T.time(t, true);
          const u = t - tin - .05;
          b.classList.toggle('on', t >= tin); tl.time(Math.max(0, u), true);
          if (t < tin) continue;
          const A = texts(a), B = texts(b);
          for (const x of A) for (const y of B) {
            const w = Math.min(x.q.right, y.q.right) - Math.max(x.q.left, y.q.left), h = Math.min(x.q.bottom, y.q.bottom) - Math.max(x.q.top, y.q.top);
            if (w > 0 && h > 0 && w * h > .25 * Math.min(x.q.width * x.q.height, y.q.width * y.q.height)) out.hit = [x.t, y.t];
          }
        }
        T.resume();
      }
      return out;
    }, i);
    rows.push(Object.assign(r, { i: i + 1 }));
    if (r.turn > LIMIT.turn) problems.push(`${i + 1}장 장 바꿈 ${r.turn.toFixed(1)}초 (기준 ${LIMIT.turn}초)`);
    if (r.slide > LIMIT.slide && r.lay !== 'org') problems.push(`${i + 1}장 연출 ${r.slide.toFixed(1)}초 (기준 ${LIMIT.slide}초)`);
    if (r.hit) problems.push(`${i + 1}장 넘김 도중 글자 겹침: "${r.hit[0]}" ↔ "${r.hit[1]}"`);
  }
  /* 화면 속도: 고르게 고른 세 장을 실제로 넘기며 재기 */
  const fps = [];
  for (const i of [...new Set([1, N >> 1, N - 1])].filter(i => i > 0 && i < N)) {
    fps.push(await p.evaluate(async i => {
      Deck.jump(i - 1); await new Promise(f => setTimeout(f, 200)); Deck.skip(); Deck.go(i, 1);
      return new Promise(f => { let n = 0; const t0 = performance.now(); const tick = () => { n++; const d = performance.now() - t0; d > 1500 ? f(n / d * 1000) : requestAnimationFrame(tick); }; requestAnimationFrame(tick); });
    }, i));
  }
  /* 앞 장에서 이어진 글: 날아온 뒤 흔적이 남지 않고 진짜 글이 보이는지 */
  const links = await p.evaluate(() => { const m = new Map(); (Deck.timing.links || []).forEach(l => m.set(l[0] + '>' + l[1], l)); return [...m.values()]; });
  for (const [a, b, t] of links.slice(0, 3)) {
    const bad = await p.evaluate(async ([a, b]) => {
      Deck.jump(a - 1); await new Promise(f => setTimeout(f, 100)); Deck.skip(); Deck.go(b - 1, 1);
      const flew = document.querySelectorAll('.lk').length;
      const left = () => document.querySelectorAll('.lk,.lk-pane,.lk-src,.lk-dst').length;
      const t0 = gsap.globalTimeline.time(), r0 = performance.now();
      while (left() && gsap.globalTimeline.time() - t0 < 6 && performance.now() - r0 < 30000) await new Promise(f => setTimeout(f, 60));
      return !flew ? '이어지지 않음' : left() ? '이어진 글이 바꿔치기되지 않고 남음' : '';
    }, [a, b]);
    if (bad) problems.push(`${b}장 "${t}" ${bad}`);
  }
  const max = (k, L = rows) => L.length ? Math.max(...L.map(r => r[k])) : 0, f = v => v.toFixed(1);
  const summary = `오프닝 ${hasIntro ? f(intro) + '초' : '없음'} · 장 바꿈 최대 ${f(max('turn'))}초 · 앞 장과 이어진 글 ${links.length}곳 · 장 안 연출 최대 ${f(max('slide', rows.filter(r => r.lay !== 'org')))}초 · 화면 속도 최저 ${Math.round(Math.min(...fps))}fps(참고: 그래픽카드 없이 잰 값)`;
  return { problems, summary, rows };
}
const url = q => pathToFileURL(file).href + q;
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const errs = [], newPage = async () => {
    const q = await b.newPage({ viewport: { width: 1920, height: 1080 } });
    q.setDefaultNavigationTimeout(240000); q.setDefaultTimeout(120000);      /* 그래픽카드가 없는 PC 에서는 3D 테마 한 장을 여는 데 30초가 넘기도 한다 */
    q.on('pageerror', e => errs.push(e.message)); q.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    return q;
  };
  const p = await newPage();
  await p.goto(url('?still&nomenu'));
  await p.waitForFunction(() => window.Deck && Deck.cur >= 0);
  const N = await p.evaluate(() => Deck.N);
  if (!Number.isSafeInteger(N) || N < 1) throw new Error('슬라이드를 찾지 못했습니다');
  if (shots) fs.mkdirSync(shots, { recursive: true });
  if (bare) fs.mkdirSync(bare, { recursive: true });
  if (parts) fs.mkdirSync(parts, { recursive: true });
  const problems = [], still = [];
  /* 장마다 새로 열고 자리 잡기를 기다리는 일이라, 창 여럿으로 나눠 나란히 본다(결과는 장 순서대로) */
  const todo = motionOnly || printOnly ? [] : Array.from({ length: N }, (_, j) => j + 1).filter(wanted);
  async function look(p, i) {
    const problems = still[i] = [];
    await p.goto(url(`?still&nomenu&s=${i}`));
    await p.waitForFunction(index => window.Deck && Deck.cur === index &&
      Deck.slides[index]?.classList.contains('on'), i - 1);
    await p.waitForTimeout(i === 1 ? 1600 : 1300);
    /* 등장이 아직 도는 중이면 끝날 때까지 기다린다: 느린 PC 는 정한 시간 안에 못 끝내 글이 작고 흐리게 찍힌다(끝없이 도는 장식은 셈하지 않음) */
    await p.waitForFunction(() => !(window.gsap && gsap.globalTimeline.getChildren(false, true, true).some(t => !t.paused() && t.totalDuration() < 60 && t.totalProgress() < 1)), null, { timeout: 60000, polling: 100 }).catch(() => problems.push(`${i}장 등장이 끝나지 않음`));
    const r = await p.evaluate(() => {
      const s = document.querySelector('.slide.on'), out = [];
      const sel = 'h1,h2,h3,p,li,figcaption,blockquote,cite,.kicker,.k,.d,.thanks';
      const nt = s.querySelector(':scope > .note'), bc = nt && s.querySelector(':scope > .bd > *');
      if (bc && bc.getBoundingClientRect().bottom > nt.getBoundingClientRect().top + 6) out.push(['겹침', '본문이 아래 설명을 덮음: ' + nt.textContent.trim().slice(0, 24)]);
      s.querySelectorAll('.tbl').forEach(el => { if (el.scrollHeight > el.clientHeight + 4) out.push(['잘림', '표의 아래쪽 줄']); });
      /* 글이 카드·칸 밖으로 나가 잘리는지: 글자가 차지한 자리를 잘라 내는 상자와 견준다 */
      s.querySelectorAll(sel + ',.v,.td,.lbl,.when,.rv,.fb b,.fl').forEach(el => {
        if (el.closest('svg,.more') || !el.textContent.trim() || getComputedStyle(el).visibility === 'hidden') return;
        const rg = document.createRange(); rg.selectNodeContents(el); const a = rg.getBoundingClientRect(), em = parseFloat(getComputedStyle(el).fontSize) * .35;
        if (!a.width) return;
        for (let b = el; b && b !== s; b = b.parentElement) {
          const cs = getComputedStyle(b);
          if (cs.overflowX === 'visible' && cs.overflowY === 'visible') continue;
          const r = b.getBoundingClientRect();
          if (a.right > r.right + 2 || a.left < r.left - 2 || a.bottom > r.bottom + em || a.top < r.top - em) { out.push(['잘림', el.textContent.trim().slice(0, 30)]); break; }
        }
      });
      s.querySelectorAll(sel).forEach(el => {
        if (el.closest('svg') || !el.textContent.trim()) return;
        const rc = el.getBoundingClientRect(), st = document.getElementById('stage').getBoundingClientRect(), k = st.width / 1920;
        const x = (rc.left - st.left) / k, y = (rc.top - st.top) / k, x2 = (rc.right - st.left) / k, y2 = (rc.bottom - st.top) / k;
        if (rc.width && (x < -2 || y < -2 || x2 > 1922 || y2 > 1082)) out.push(['넘침', el.textContent.trim().slice(0, 30)]);
        /* 마지막 줄에 한 어절만 남았는지 */
        const rg = document.createRange(), words = [];
        const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        let n; while ((n = walk.nextNode())) {
          const t = n.textContent; let m; const re = /\S+/g;
          while ((m = re.exec(t))) { rg.setStart(n, m.index); rg.setEnd(n, m.index + m[0].length); const rs = rg.getClientRects(); if (rs.length) { const q = rs[rs.length - 1]; words.push([q.top + q.height / 2, m[0], q.height]); } }
        }
        if (words.length < 3) return;
        /* 칸을 나눈 상자(flex·grid: 목차 줄 등)는 안쪽 글 요소가 따로 검사되므로 줄 수를 세지 않음 */
        if (/flex|grid/.test(getComputedStyle(el).display) && el.children.length > 1) return;
        const lines = []; words.forEach(([t, w, h]) => { const L = lines.find(l => Math.abs(l.t - t) < Math.max(6, h * .25)); L ? L.w.push(w) : lines.push({ t, w: [w] }); });
        lines.sort((a, c) => a.t - c.t);
        /* <br>로 나눈 줄은 원고가 정한 줄이므로, 원고 한 줄이 두 줄 이상으로 접혔을 때만 본다 */
        if (lines.length >= 2) { const last = lines[lines.length - 1]; const brs = el.dataset.br != null ? +el.dataset.br : el.querySelectorAll('br').length; if (last.w.length === 1 && lines.length > brs + 1 && last.w[0].replace(/[^\p{L}\p{N}]/gu, '').length <= 4) out.push(['외톨이 줄', el.textContent.trim().slice(0, 30) + ' … ' + last.w[0]]); }
      });
      /* '1,250,000' 이 숫자 중간에서 줄이 바뀌었는지 */
      { const w = document.createTreeWalker(document.querySelector('.slide.on'), NodeFilter.SHOW_TEXT), q = document.createRange(); let n;
        while ((n = w.nextNode())) for (const m of n.textContent.matchAll(/\d[\d,.]*\d/g)) {
          if (!n.parentElement.checkVisibility({ visibilityProperty: true, opacityProperty: true })) break;
          q.setStart(n, m.index); q.setEnd(n, m.index + m[0].length);
          const t = [...q.getClientRects()].filter(k => k.width > 1).map(k => k.top);
          if (t.length > 1 && Math.max(...t) - Math.min(...t) > 8) out.push(['끊긴 숫자', m[0]]);
        } }
      /* 차트 그림판 밖으로 나가 잘린 글 */
      document.querySelectorAll('.slide.on svg').forEach(v => {
        if (!v.parentElement.closest('[_echarts_instance_]')) return;
        const b = v.getBoundingClientRect();
        v.querySelectorAll('text').forEach(t => { const r = t.getBoundingClientRect(); if (r.width > 1 && (r.right > b.right + 2 || r.left < b.left - 2 || r.top < b.top - 4 || r.bottom > b.bottom + 4)) out.push(['잘린 차트 글', t.textContent]); });
      });
      /* 글끼리 겹치거나, 다른 상자에 가려지거나, 제 상자·동그라미 밖으로 나갔는지 — 줄마다 글자가 차지한 자리로 본다 */
      const K0 = document.getElementById('stage').getBoundingClientRect().width / 1920, rows = [];
      const inkOf = c => { const m = String(c).match(/^(?:rgba?|color)\(([^)]+)\)/); if (!m) return 1; const v = m[1].replace(/^srgb /, '').split(/[ ,/]+/).map(Number); return v.length > 3 ? v[3] : 1; };
      const tw = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
      for (let n = tw.nextNode(); n; n = tw.nextNode()) {
        const el = n.parentElement, t = n.data.trim();
        if (!t || el.closest('svg,.more,.mdot,[aria-hidden=true],script,style')) continue;
        let o = 1, turn = false; for (let x = el; x && x !== s; x = x.parentElement) { const c = getComputedStyle(x); if (c.visibility === 'hidden' || c.display === 'none') o = 0; o *= +c.opacity; if (c.writingMode !== 'horizontal-tb' || (c.rotate !== 'none' && c.rotate !== '0deg')) turn = true; }
        const c = getComputedStyle(el), clip = /text/.test(c.webkitBackgroundClip || '');
        if (o * (clip ? 1 : inkOf(c.webkitTextFillColor)) < .35 || turn) continue;
        const rg = document.createRange(); rg.selectNodeContents(n);
        const fs = parseFloat(c.fontSize) * K0;
        for (const q of rg.getClientRects()) { if (q.width < 4 || q.height < 4) continue; const pad = Math.max(0, (q.height - fs * .78) / 2); rows.push({ el, ghost: clip && fs > 240 * K0, t: t.slice(0, 24), l: q.left, r: q.right, a: q.top + pad, b: q.bottom - pad }); }
      }
      const told = new Set(), tell = (k, m) => { if (!told.has(k + m)) { told.add(k + m); out.push([k, m]); } };
      s.querySelectorAll('.nd').forEach(g => {      /* 관계도 동그라미 */
        const c = g.querySelector('circle').getBoundingClientRect(), t = g.querySelector('text').getBoundingClientRect();
        if (t.width > c.width - 4 * K0) tell('도형 밖 글', `"${g.textContent.slice(0, 24)}" ${Math.round((t.width - c.width) / 2 / K0)}px`);
      });
      rows.forEach((x, i) => rows.slice(i + 1).forEach(y => {
        if (x.ghost || y.ghost) return;      /* 뒤에 깔린 아주 큰 숫자는 꾸밈 */
        const w = Math.min(x.r, y.r) - Math.max(x.l, y.l), h = Math.min(x.b, y.b) - Math.max(x.a, y.a);
        if (w > 3 * K0 && h > .3 * Math.min(x.b - x.a, y.b - y.a)) tell('글 겹침', `"${x.t}" ↔ "${y.t}"`);
      }));
      rows.forEach(x => {
        const my = (x.a + x.b) / 2;
        for (const f of [.04, .5, .96]) {
          const stack = document.elementsFromPoint(x.l + (x.r - x.l) * f, my).filter(e => s.contains(e) && e !== s), at = stack.findIndex(e => e === x.el || x.el.contains(e));
          if (at < 0) continue;
          const solid = e => inkOf(getComputedStyle(e).backgroundColor) >= .6;
          const lid = stack.slice(0, at).some(e => !e.contains(x.el) && solid(e));
          /* 글자는 보이지만 글이 든 남의 상자(이름표 등)에 걸친 경우. 내 바탕이 먼저 나오면 괜찮다 */
          let sill = false; if (!lid) for (const e of stack.slice(at)) { if (e.contains(x.el)) { if (solid(e)) break; } else if (!x.el.contains(e) && solid(e) && e.textContent.trim()) { sill = true; break; } }
          if (lid || sill) { tell('가려진 글', `"${x.t}" ${lid ? '위에 다른 상자가 겹침' : '이 다른 상자에 걸침'}`); break; }
        }
        for (let e = x.el; e && e !== s; e = e.parentElement) {
          const c = getComputedStyle(e);
          if (c.display === 'inline' || (inkOf(c.backgroundColor) < .3 && (c.backgroundImage === 'none' || /text/.test(c.webkitBackgroundClip)))) continue;
          const q = e.getBoundingClientRect(), round = /^(50|[6-9]\d|100)%/.test(c.borderTopLeftRadius);
          let over = Math.max(q.left - x.l, x.r - q.right, q.top - x.a, x.b - q.bottom);
          if (round) { const dy = (my - (q.top + q.bottom) / 2) / (q.height / 2), half = Math.sqrt(Math.max(0, 1 - dy * dy)) * q.width / 2, cx = (q.left + q.right) / 2; over = Math.max(cx - half - x.l, x.r - cx - half); }
          if (x.l > q.right || x.r < q.left) break;      /* 좁은 막대 옆에 일부러 뺀 숫자 */
          if (over > 3 * K0) tell('도형 밖 글', `"${x.t}" ${Math.round(over / K0)}px`);
          break;
        }
      });
      /* 채우지 않은 자리표시 글 */
      s.querySelectorAll('.who b, .who span, .lead, .thanks').forEach(el => {
        const t = el.textContent.replace(/\s+/g, ' ').trim();
        if (/^(발표자|소속|부서|연락처|(문의|담당 ?부서|부서) · 연락처)$/.test(t)) out.push(['자리표시', `"${t}" 를 실제 값으로 바꾸거나 빼세요`]);
      });
      /* 본문이 제목을 침범하거나, 화면이 비어 보이는지 */
      const tt = s.querySelector(':scope > .title'), bd = s.querySelector(':scope > .bd');
      if (tt && bd) {
        const K = document.getElementById('stage').getBoundingClientRect().width / 1920, TT = tt.getBoundingClientRect(), line = TT.bottom;
        let top = Infinity, bot = -Infinity;
        bd.querySelectorAll('*').forEach(el => {
          if (el.closest('.more,.mdot,.halo') || (el.ownerSVGElement && !el.closest('.pi'))) return;
          const q = el.getBoundingClientRect(); if (q.width < 2 || q.height < 2) return;
          if (q.left < TT.right && q.right > TT.left) top = Math.min(top, q.top);   /* 제목 옆 단(목차 노선도 등)은 침범이 아님 */
          bot = Math.max(bot, q.bottom);
        });
        if (top < line - 2 * K) out.push(['제목 침범', `본문이 제목 아래선보다 ${Math.round((line - top) / K)}px 위에서 시작`]);
        const share = (bot - top) / bd.getBoundingClientRect().height;
        if (share > 0 && share < .3) out.push(['빈 화면', `본문이 칸의 ${Math.round(share * 100)}%만 채움 — 옆 장과 합치거나 big·인포그래픽으로`]);
      }
      return out;
    });
    r.forEach(x => problems.push(`${i}장 ${x[0]}: ${x[1]}`));
    /* ---- 작은 글자 · 깨진 그림 · 대비 ---- */
    const info = await p.evaluate(gather, '.slide.on');
    info.small.forEach(x => problems.push(`${i}장 작은 글자: ${x}`));
    info.broken.forEach(x => problems.push(`${i}장 깨진 그림: ${x}`));
    if (contrast && info.items.length) {
      let low = await measure(p, info.items);
      /* 글이 아직 나타나는 중(반투명)이거나 화면이 움직이는 중이었을 수 있다: 걸린 글이 있으면 조금 뒤 다시 재서 그때도 모자란 것만 */
      for (let again = 0; low.length && again < 2; again++) { await p.waitForTimeout(700); low = await measure(p, (await p.evaluate(gather, '.slide.on')).items); }
      low.forEach(x => problems.push(`${i}장 ${x.part ? '한쪽 ' : ''}대비 부족: ${x.ratio.toFixed(1)}:1 (기준 ${x.need}:1) "${x.txt}"`));
    }
    if (shots) await p.screenshot({ path: path.join(shots, String(i).padStart(2, '0') + '.png') });
    if (textmap) {
      /* 문장 속 알약은 강조색 글자로 풀어 문장 하나로 읽는다(글상자끼리 겹치지 않고 이어서 고칠 수 있게) */
      await p.evaluate(() => document.documentElement.classList.add('flat-tok'));
      const pts = parts ? await p.evaluate(textmap.mark) : 0;
      texts[i - 1] = await p.evaluate(textmap.read);
      if (bare) { await p.evaluate(textmap.hide); await p.waitForTimeout(80); await p.screenshot({ path: path.join(bare, String(i).padStart(2, '0') + '.png') }); }
      if (parts) {                                   /* 배경 없이 등장 요소마다 한 장(투명 PNG) */
        await p.evaluate(() => { window.deckSkip = true; });      /* 안 보이는 3D 배경은 그리지 않음 */
        for (const n of ['rest', 'sig', ...Array.from({ length: pts }, (_, k) => k)]) {
          await p.evaluate(textmap.only, n); await p.waitForTimeout(60);
          await p.screenshot({ omitBackground: true, path: path.join(parts, `${String(i).padStart(2, '0')}-${n}.png`) });
        }
        await p.evaluate(textmap.only, null); await p.evaluate(() => { window.deckSkip = false; });
      }
      await p.evaluate(() => document.documentElement.classList.remove('flat-tok'));
    }
  }
  await Promise.all(Array.from({ length: Math.min(JOBS, todo.length) }, async (_, j) => {
    const q = j ? await newPage() : p;
    while (todo.length) await look(q, todo.shift());
    if (j) await q.close();
  }));
  still.forEach(x => problems.push(...x));
  let pressed = null;
  if (press || motion) await p.addInitScript(() => { window.deckRes = .12; });      /* 누름·움직임은 그림을 보지 않으니 3D 배경을 작게 그림 */
  if (press) {
    await p.goto(url('?nomenu')); await p.waitForFunction(() => window.Deck, null, { timeout: 60000 }); await p.waitForTimeout(1500);
    pressed = 0;
    for (let guard = 0; guard < N * 6; guard++) {
      for (let w = 0; w < 600 && await p.evaluate(() => Deck.animating()); w++) await p.waitForTimeout(100);
      if (await p.evaluate(() => Deck.cur) >= N - 1) break;
      await p.keyboard.press('ArrowRight'); pressed++; await p.waitForTimeout(150);
    }
  }
  if (print) (await checkPrint(p, N)).forEach(x => problems.push(x));
  let mo = null;
  if (motion) {
    mo = await checkMotion(p, N);
    mo.problems.forEach(x => problems.push(x));
  }
  await b.close();
  if (textsTo) fs.writeFileSync(textsTo, JSON.stringify(texts));
  console.log(`장 ${N}개${only ? ` 가운데 ${args[oi + 1]}장만` : ''} · 오류 ${errs.length}개 · 문제 ${problems.length}개` + (press ? ` · 끝까지 ${pressed}번 누름` : ''));
  if (mo) console.log('  움직임: ' + mo.summary);
  errs.forEach(e => console.log('  오류:', e)); problems.forEach(x => console.log('  ' + x));
  // A report only exists after a complete capture and browser close. Exit 1 also
  // covers quality warnings, which are not equivalent to a failed renderer.
  if (report && shots && !only) fs.writeFileSync(report, JSON.stringify({ slides: N, errors: errs, warnings: problems }));
  process.exitCode = errs.length || problems.length ? 1 : 0;
})().catch(e => { console.error(e); process.exit(2); });
