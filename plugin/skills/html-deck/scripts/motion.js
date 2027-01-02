/* 파워포인트 애니메이션에 쓸 재료를 만든다(export.py --pptx-motion 이 부름). 영상은 만들지 않는다.
   node scripts/motion.js deck.html out폴더 [--only 3,7-9] [--jobs N]
   장마다 ① 등장 요소가 언제 어디서 나오는지 잰 값(motion.json) ② 글과 카드를 지운 배경 그림(NN-full.jpg)
   ③ 배경이 층을 나눠 그릴 줄 알면(window.deckDraw·deckLayer) 층 그림: NN-base.jpg(구름 뺀 풍경) · NN-w1.png · NN-w2.png(물결이 달라진 곳만) · NN-air.png(구름)
   시계를 한 칸(1/24초)씩 넘겨 가며 재므로 느린 PC 에서도 값이 같다. */
const path = require('path'), fs = require('fs'), { pathToFileURL } = require('url');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.error('Playwright가 필요합니다: npm i -D playwright && npx playwright install chromium'); process.exit(2); }
const args = process.argv.slice(2), opt = (k, d) => { const i = args.indexOf(k); return i < 0 ? d : args.splice(i, 2)[1]; };
const FPS = 24, only = opt('--only', ''), JOBS = Math.max(1, +opt('--jobs', 0) || Math.min(4, require('os').cpus().length));
const [file, out] = args, STEP = 1000 / FPS, CAP = 25;   /* CAP: 한 장 최대 길이(초) */
if (!file || !out || !fs.existsSync(file)) { console.error('쓰는 법: node scripts/motion.js deck.html out폴더'); process.exit(2); }
fs.mkdirSync(out, { recursive: true });
const errs = [];

/* 시계를 한 칸 넘김: 스크립트(GSAP·WebGL)는 Playwright 가짜 시계로, CSS·Web Animations 는 currentTime 을 직접 옮김 */
async function tick(p, ms) {      /* deckSkip 을 아는 3D 배경은 계산만 하고 그리지 않음 */
  await p.evaluate(() => { window.deckSkip = true; }); await p.clock.runFor(ms);
  await p.evaluate(ms => {
    const S = window.__anims || (window.__anims = new WeakMap());
    for (const a of document.getAnimations()) {
      try {
        if (!S.has(a)) { a.pause(); S.set(a, +a.currentTime || 0); }
        const t = S.get(a) + ms * a.playbackRate, end = a.effect ? a.effect.getComputedTiming().endTime : Infinity;
        S.set(a, t); if (t >= end) a.finish(); else a.currentTime = t;
      } catch (e) { /* 사라진 연출 */ }
    }
  }, ms);
}
const moving = p => p.evaluate(() => Deck.animating());
async function settle(p) { for (let k = 0; k < CAP * 10 && (await moving(p) || k < 6); k++) await tick(p, 100); }

/* 등장 요소(가장 바깥 [data-a])마다 지금의 [불투명도, x, y]. 번호는 check.js --parts 와 같은 차례 */
const probe = (p, k) => p.evaluate(k => {
  const s = document.querySelectorAll('.slide')[k - 1];
  return [...s.querySelectorAll('[data-a]')].filter(e => !e.parentElement.closest('[data-a]')).map(e => {
    const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let n = w.nextNode(); while (n && !n.data.trim()) n = w.nextNode();
    const t = n ? n.parentElement : e, q = t.getBoundingClientRect(); let o = 1;
    for (let x = t; x && x !== s.parentElement; x = x.parentElement) { const c = getComputedStyle(x); if (c.visibility === 'hidden') { o = 0; break; } o *= +c.opacity; }
    return [o, q.left, q.top];
  });
}, k);
/* 잰 값 → {start, end(초), dx, dy(시작할 때 비켜난 거리), kind} */
function timesOf(log, kinds) {
  return kinds.map((kind, j) => {
    const at = log.map(r => r[j]), z = at[at.length - 1], seen = at.findIndex(v => v[0] > .03);
    if (seen < 0) return { start: 0, end: .5, dx: 0, dy: 0, kind };
    let e = at.length - 1; while (e > seen && at[e - 1][0] > z[0] - .03 && Math.hypot(at[e - 1][1] - z[1], at[e - 1][2] - z[2]) < 8) e--;
    const cap = v => Math.round(Math.max(-120, Math.min(120, v)));
    return { start: +(seen / FPS).toFixed(3), end: +(Math.max(e, seen + 4) / FPS).toFixed(3), dx: cap(at[seen][1] - z[1]), dy: cap(at[seen][2] - z[2]), kind };
  });
}

/* 층 나누기(브라우저 캔버스에서 계산): 구름 색 F = (구름 있는 그림 − (1−a)·구름 뺀 그림) / a, 물결은 구름 뺀 그림끼리 달라진 곳만 */
const split = (p, d) => p.evaluate(async d => {
  const W = 1920, H = 1080, get = async (u, w, h) => { const i = new Image(); i.src = u; await i.decode(); const c = new OffscreenCanvas(w, h), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(i, 0, 0, w, h); return g.getImageData(0, 0, w, h); };
  const url = async (px, w, h, blur) => { const c = new OffscreenCanvas(w, h), g = c.getContext('2d'); g.putImageData(px, 0, 0); if (blur) return c; const b = await c.convertToBlob({ type: 'image/png' }); return new Promise(r => { const f = new FileReader(); f.onload = () => r(f.result); f.readAsDataURL(b); }); };
  const w = W / 2, h = H / 2, A = await get(d.full, w, h), B = await get(d.base, w, h), K = await get(d.key, w, h), F = new ImageData(w, h), P = new ImageData(w, h);
  /* 색에 뒤 풍경의 무늬가 남으면 구름이 흐를 때 어긋나 보이므로, 색만 넓게 흐려 고르게 하고 짙기는 그대로 둔다 */
  for (let i = 0; i < F.data.length; i += 4) {
    let a = K.data[i] / 255; if (a > .004) for (let c = 0; c < 3; c++) { const x = A.data[i + c], y = B.data[i + c]; a = Math.max(a, x > y ? (x - y) / (256 - y) : (y - x) / (y + 1)); }
    F.data[i + 3] = Math.round(a * 255); P.data[i + 3] = 255; K.data[i] = K.data[i + 1] = K.data[i + 2] = a * 255; for (let c = 0; c < 3; c++) P.data[i + c] = A.data[i + c] - (1 - a) * B.data[i + c];
  }
  const soft = async px => { const c = new OffscreenCanvas(w, h), g = c.getContext('2d', { willReadFrequently: true }); g.filter = 'blur(30px)'; g.drawImage(await url(px, w, h, 1), 0, 0); return g.getImageData(0, 0, w, h); };
  const P2 = await soft(P), K2 = await soft(K);
  for (let i = 0; i < F.data.length; i += 4) for (let c = 0; c < 3; c++) F.data[i + c] = Math.min(255, P2.data[i + c] / Math.max(1, K2.data[i]) * 255);
  const r = { air: await url(F, w, h) }, B1 = await get(d.base, W, H);
  for (const n of ['w1', 'w2']) {
    const Q = await get(d[n], W, H), M = new ImageData(W, H);
    for (let i = 0; i < M.data.length; i += 4) { const v = Math.max(Math.abs(Q.data[i] - B1.data[i]), Math.abs(Q.data[i + 1] - B1.data[i + 1]), Math.abs(Q.data[i + 2] - B1.data[i + 2])); M.data[i] = M.data[i + 1] = M.data[i + 2] = 255; M.data[i + 3] = v > 9 ? 255 : 0; }
    const m = await url(M, W, H, 1), c = new OffscreenCanvas(W, H), g = c.getContext('2d', { willReadFrequently: true }); g.filter = 'blur(5px)'; g.drawImage(m, 0, 0);
    const a = g.getImageData(0, 0, W, H); for (let i = 3; i < Q.data.length; i += 4) { const v = Math.max(0, Math.min(1, (a.data[i] / 255 - .12) * 2.4)); Q.data[i] = Math.round(v * 255); if (!v) Q.data[i - 1] = Q.data[i - 2] = Q.data[i - 3] = 0; }
    r[n] = await url(Q, W, H);
  }
  return r;
}, d);

async function measure(p, k, lab) {
  const log = [], base = path.join(out, String(k).padStart(2, '0'));
  await p.evaluate(() => { window.deckLoop = false; window.deckLayer = ''; });
  if (k > 1) await p.evaluate(() => Deck.next());
  let n = 0, tail = Math.round(.4 * FPS), steps = await p.evaluate(k => Deck.cur === k - 1 && ((window.DECK.steps || 'auto') !== 'auto' || Deck.pressed(k - 1)) ? Deck.left() : 0, k);
  while (n++ < CAP * FPS) {
    await tick(p, STEP); log.push(await probe(p, k));
    if (await moving(p)) continue;
    if (steps > 0) { steps--; await p.evaluate(() => Deck.next()); continue; }   /* 누를 때마다 나오는 장: 이어서 보여 줌 */
    if (!tail--) break;
  }
  if (await p.evaluate(() => Deck.cur) !== k - 1) throw new Error(`${k}장으로 넘어가지 못했습니다`);
  /* 카메라를 세운 뒤 배경을 찍는다 */
  await p.evaluate(() => { window.deckLoop = true; }); for (let i = 0; i < 30; i++) await tick(p, 100);
  const draw = l => p.evaluate(l => { window.deckLayer = l; document.documentElement.classList.toggle('mo-key', l === 'key'); if (window.deckDraw) window.deckDraw(); return !!window.deckDraw; }, l);
  const shot = async type => { const b = await p.screenshot(type === 'png' ? { type } : { type: 'jpeg', quality: 93 }); return b; }, uri = b => 'data:image/png;base64,' + b.toString('base64');
  const layered = await draw(''); fs.writeFileSync(base + '-full.jpg', await shot());
  if (layered) {
    const d = { full: uri(await shot('png')) };
    await draw('clear'); d.base = uri(await shot('png')); fs.writeFileSync(base + '-base.jpg', await shot());
    await draw('key'); d.key = uri(await shot('png'));
    for (const n of ['w1', 'w2']) { for (let i = 0; i < 6; i++) await tick(p, 100); await draw('clear'); d[n] = uri(await shot('png')); }
    const r = await split(lab, d); for (const n in r) fs.writeFileSync(`${base}-${n}.png`, Buffer.from(r[n].split(',')[1], 'base64'));
    await draw('');
  }
  return { slide: k, layers: layered, parts: timesOf(log, await p.evaluate(k => [...document.querySelectorAll('.slide')[k - 1].querySelectorAll('[data-a]')].filter(e => !e.parentElement.closest('[data-a]')).map(e => e.dataset.a), k)) };
}

(async () => {
  /* 그래픽카드가 있으면 쓰고, 없으면 소프트웨어로. 그리는 일은 브라우저마다 한 줄로 서므로 창이 아니라 브라우저를 여럿 띄운다 */
  const bs = [], launch = async () => { const b = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] }); bs.push(b); return b; };
  try {
    const open = async (b, s) => {
      const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
      p.setDefaultNavigationTimeout(240000); p.setDefaultTimeout(120000);      /* 그래픽카드가 없으면 3D 테마를 여는 데 30초가 넘기도 한다 */
      p.on('pageerror', e => errs.push(e.message));
      await p.clock.install({ time: new Date('2026-01-01T09:00:00') });
      await p.goto(pathToFileURL(path.resolve(file)).href + `?nomenu&quality=full${s > 1 ? '&s=' + s : ''}`);
      await p.addStyleTag({ content: '.mo-key .veil,.mo-key #dim{visibility:hidden!important}#ghost,#hvspot{display:none!important}#bgwrap{translate:none!important;transition:none!important}.slide,#sig,#hud{clip-path:inset(100%)!important}' });
      await p.clock.pauseAt(new Date('2026-01-01T09:01:00')).catch(() => {});
      return p;
    };
    const b0 = await launch(), p0 = await open(b0, 1), N = await p0.evaluate(() => document.querySelectorAll('.slide').length); await p0.close();
    const want = new Set(); for (const x of only.split(',').filter(Boolean)) { const m = x.match(/^(\d+)(?:-(\d+))?$/); if (m) for (let i = +m[1]; i <= +(m[2] || m[1]); i++) want.add(i); }
    const todo = Array.from({ length: N }, (_, i) => i + 1).filter(i => !want.size || want.has(i)), rows = [];
    /* 이어진 장끼리 한 묶음: 한 화면에서 계속 재야 장 바꿈 뒤에 나오는 때가 맞다 */
    const size = Math.ceil(todo.length / JOBS), parts = Array.from({ length: Math.ceil(todo.length / size) }, (_, j) => todo.slice(j * size, (j + 1) * size));
    await Promise.all(parts.map(async (part, j) => {
      const b = j ? await launch() : b0; let p = null, last = -1; const lab = await b.newPage();
      for (const k of part) {
        if (k !== last + 1 || !p) {
          if (p) await p.close();
          p = await open(b, k - 1);
          if (k > 1) { for (let j = 0; j < 100 && !await p.evaluate(s => window.Deck && Deck.cur === s, k - 2); j++) await tick(p, 50); await settle(p); }
        }
        const t = Date.now(), r = await measure(p, k, lab); rows.push(r); last = k;
        console.log(`  ${k}장 (${Math.round((Date.now() - t) / 1000)}초)`);
      }
    }));
    rows.sort((a, b) => a.slide - b.slide);
    fs.writeFileSync(path.join(out, 'motion.json'), JSON.stringify({ slides: N, rows, errors: errs }));
    if (errs.length) { console.error('브라우저 오류:', errs[0]); process.exitCode = 1; }
  } finally { await Promise.all(bs.map(b => b.close().catch(() => {}))); }
})().catch(e => { console.error(e.message || e); process.exit(1); });
