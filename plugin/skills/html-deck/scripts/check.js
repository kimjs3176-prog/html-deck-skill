#!/usr/bin/env node
/* 완성된 HTML 발표자료 점검 (Playwright · Chromium)
   node scripts/check.js out/deck.html [--shots 폴더] [--press]
   - 모든 장을 완성 상태(?still)로 열어 오류 · 화면 밖으로 넘친 글자 · '한 단어만 남은 마지막 줄'을 찾음
   - --shots: 장마다 그림 저장 (scripts/sheet.py 로 한 장에 모아 보기)
   - --press: 실제 발표처럼 키를 눌러 끝까지 넘겨 보고, 누른 횟수를 셈
   - 작은 글자(18px 미만) · 대비 부족(실제 화면을 찍어 글자 뒤 배경을 재서 WCAG 기준: 24px 이상 3:1, 그 밖 4.5:1) · 깨진 그림
   - 자리표시 글(발표자·소속·연락처를 안 채움) · 제목 침범 · 빈 화면(본문이 칸 높이의 30% 미만)
   - --no-contrast: 대비 검사 생략(빠르게) */
const path = require('path'), fs = require('fs');
const { pathToFileURL } = require('url');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.error('Playwright가 필요합니다: npm i -D playwright && npx playwright install chromium'); process.exit(2); }
const args = process.argv.slice(2);
const si = args.indexOf('--shots'), ri = args.indexOf('--capture-report');
const valuePositions = new Set([si, ri].filter(i => i >= 0).map(i => i + 1));
const file = path.resolve(args.find((a, j) => !a.startsWith('--') && !valuePositions.has(j)) || '');
const shots = si >= 0 ? path.resolve(args[si + 1]) : null;
const report = ri >= 0 ? path.resolve(args[ri + 1]) : null;
const press = args.includes('--press'), contrast = !args.includes('--no-contrast');
if (!fs.existsSync(file) || !fs.statSync(file).isFile()) { console.error('파일이 없습니다:', file); process.exit(2); }
const url = q => pathToFileURL(file).href + q;
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto(url('?still&nomenu'));
  await p.waitForFunction(() => window.Deck && Deck.cur >= 0);
  const N = await p.evaluate(() => Deck.N);
  if (!Number.isSafeInteger(N) || N < 1) throw new Error('슬라이드를 찾지 못했습니다');
  if (shots) fs.mkdirSync(shots, { recursive: true });
  const problems = [];
  for (let i = 1; i <= N; i++) {
    await p.goto(url(`?still&nomenu&s=${i}`));
    await p.waitForFunction(index => window.Deck && Deck.cur === index &&
      Deck.slides[index]?.classList.contains('on'), i - 1);
    await p.waitForTimeout(i === 1 ? 1600 : 1300);
    const r = await p.evaluate(() => {
      const s = document.querySelector('.slide.on'), out = [];
      const sel = 'h1,h2,h3,p,li,figcaption,blockquote,cite,.kicker,.k,.d,.thanks';
      s.querySelectorAll(sel).forEach(el => {
        if (el.closest('svg') || !el.textContent.trim()) return;
        const rc = el.getBoundingClientRect(), st = document.getElementById('stage').getBoundingClientRect(), k = st.width / 1920;
        const x = (rc.left - st.left) / k, y = (rc.top - st.top) / k, x2 = (rc.right - st.left) / k, y2 = (rc.bottom - st.top) / k;
        if (rc.width && (x < -2 || y < -2 || x2 > 1922 || y2 > 1082)) out.push(['넘침', el.textContent.trim().slice(0, 30)]);
        if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflow !== 'visible') out.push(['잘림', el.textContent.trim().slice(0, 30)]);
        /* 마지막 줄에 한 어절만 남았는지 */
        const rg = document.createRange(), words = [];
        const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        let n; while ((n = walk.nextNode())) {
          const t = n.textContent; let m; const re = /\S+/g;
          while ((m = re.exec(t))) { rg.setStart(n, m.index); rg.setEnd(n, m.index + m[0].length); const rs = rg.getClientRects(); if (rs.length) words.push([rs[rs.length - 1].top, m[0]]); }
        }
        if (words.length < 3) return;
        /* 칸을 나눈 상자(flex·grid: 목차 줄 등)는 안쪽 글 요소가 따로 검사되므로 줄 수를 세지 않음 */
        if (/flex|grid/.test(getComputedStyle(el).display) && el.children.length > 1) return;
        const lines = []; words.forEach(([t, w]) => { const L = lines.find(l => Math.abs(l.t - t) < 6); L ? L.w.push(w) : lines.push({ t, w: [w] }); });
        lines.sort((a, c) => a.t - c.t);
        /* <br>로 나눈 줄은 원고가 정한 줄이므로, 원고 한 줄이 두 줄 이상으로 접혔을 때만 본다 */
        if (lines.length >= 2) { const last = lines[lines.length - 1]; const brs = el.dataset.br != null ? +el.dataset.br : el.querySelectorAll('br').length; if (last.w.length === 1 && lines.length > brs + 1 && last.w[0].replace(/[^\p{L}\p{N}]/gu, '').length <= 4) out.push(['외톨이 줄', el.textContent.trim().slice(0, 30) + ' … ' + last.w[0]]); }
      });
      /* 채우지 않은 자리표시 글 */
      s.querySelectorAll('.who b, .who span, .lead, .thanks').forEach(el => {
        const t = el.textContent.replace(/\s+/g, ' ').trim();
        if (/^(발표자|소속|부서|연락처|(문의|담당 ?부서|부서) · 연락처)$/.test(t)) out.push(['자리표시', `"${t}" 를 실제 값으로 바꾸거나 빼세요`]);
      });
      /* 본문이 제목을 침범하거나, 화면이 비어 보이는지 */
      const tt = s.querySelector(':scope > .title'), bd = s.querySelector(':scope > .bd');
      if (tt && bd) {
        const K = document.getElementById('stage').getBoundingClientRect().width / 1920, line = tt.getBoundingClientRect().bottom;
        let top = Infinity, bot = -Infinity;
        bd.querySelectorAll('*').forEach(el => {
          if (el.closest('.more,.mdot,.halo') || (el.ownerSVGElement && !el.closest('.pi'))) return;
          const q = el.getBoundingClientRect(); if (q.width < 2 || q.height < 2) return;
          top = Math.min(top, q.top); bot = Math.max(bot, q.bottom);
        });
        if (top < line - 2 * K) out.push(['제목 침범', `본문이 제목 아래선보다 ${Math.round((line - top) / K)}px 위에서 시작`]);
        const share = (bot - top) / bd.getBoundingClientRect().height;
        if (share > 0 && share < .3) out.push(['빈 화면', `본문이 칸의 ${Math.round(share * 100)}%만 채움 — 옆 장과 합치거나 big·인포그래픽으로`]);
      }
      return out;
    });
    r.forEach(x => problems.push(`${i}장 ${x[0]}: ${x[1]}`));
    /* ---- 작은 글자 · 깨진 그림 · 대비 ---- */
    const info = await p.evaluate(() => {
      const s = document.querySelector('.slide.on'), out = { small: [], broken: [], items: [] }, seen = new Set();
      const vis = el => { for (let n = el; n && n !== document.body; n = n.parentElement) { const c = getComputedStyle(n); if (c.display === 'none' || c.visibility === 'hidden' || +c.opacity === 0) return false; } return true; };
      const op = el => { let o = 1; for (let n = el; n && n !== document.body; n = n.parentElement) o *= +getComputedStyle(n).opacity; return o; };
      const walk = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
      let t;
      while ((t = walk.nextNode())) {
        const el = t.parentElement, txt = t.textContent.trim();
        if (!txt || !el || seen.has(el) || el.closest('svg,.more,.mdot,[aria-hidden=true],.chartbox,.lottie')) continue;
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
    });
    info.small.forEach(x => problems.push(`${i}장 작은 글자: ${x}`));
    info.broken.forEach(x => problems.push(`${i}장 깨진 그림: ${x}`));
    if (contrast && info.items.length) {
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
          const fg = [0, 1, 2].map(j => c[j] * a + bg[j] * (1 - a));
          const l1 = L(fg), l2 = L(bg), ratio = (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05);
          const need = it.fs >= 24 || (it.fs >= 19 && it.fw >= 700) ? 3 : 4.5;
          if (ratio < need) out.push(`${ratio.toFixed(1)}:1 (기준 ${need}:1) "${it.txt}"`);
        });
        return out;
      }, { png, items: info.items });
      low.forEach(x => problems.push(`${i}장 대비 부족: ${x}`));
      await st.evaluate(n => n.remove());
    }
    if (shots) await p.screenshot({ path: path.join(shots, String(i).padStart(2, '0') + '.png') });
  }
  let pressed = null;
  if (press) {
    await p.goto(url('?nomenu')); await p.waitForFunction(() => window.Deck, null, { timeout: 60000 }); await p.waitForTimeout(1500);
    pressed = 0;
    for (let guard = 0; guard < N * 6; guard++) {
      for (let w = 0; w < 600 && await p.evaluate(() => Deck.animating()); w++) await p.waitForTimeout(100);
      if (await p.evaluate(() => Deck.cur) >= N - 1) break;
      await p.keyboard.press('ArrowRight'); pressed++; await p.waitForTimeout(150);
    }
  }
  await b.close();
  console.log(`장 ${N}개 · 오류 ${errs.length}개 · 문제 ${problems.length}개` + (press ? ` · 끝까지 ${pressed}번 누름` : ''));
  errs.forEach(e => console.log('  오류:', e)); problems.forEach(x => console.log('  ' + x));
  // A report only exists after a complete capture and browser close. Exit 1 also
  // covers quality warnings, which are not equivalent to a failed renderer.
  if (report && shots) fs.writeFileSync(report, JSON.stringify({ slides: N, errors: errs, warnings: problems }));
  process.exitCode = errs.length || problems.length ? 1 : 0;
})().catch(e => { console.error(e); process.exit(2); });
