/* 장마다 연출을 MP4 로 녹화한다(export.py --pptx-video 가 부름).
   node scripts/record.js deck.html out폴더 [--fps 24] [--only 3,7-9] [--jobs N] [--light: 흐림·입자를 줄여 빨리]
   장 k 의 영상 = 앞 장이 다 보인 화면 → 장 바꿈 → 등장 연출이 끝난 화면. out/k.mp4 · k-first.jpg(첫 화면) · k-last.jpg(끝 화면) · record.json
   화면을 실시간으로 찍지 않고 시계를 한 칸(1/fps초)씩 넘겨 가며 한 장씩 찍는다 — 느린 PC 에서도 끊김 없는 영상이 나온다. */
const path = require('path'), fs = require('fs'), { spawn, spawnSync } = require('child_process'), { pathToFileURL } = require('url');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.error('Playwright가 필요합니다: npm i -D playwright && npx playwright install chromium'); process.exit(2); }
const args = process.argv.slice(2), opt = (k, d) => { const i = args.indexOf(k); return i < 0 ? d : args.splice(i, 2)[1]; };
const FPS = Math.max(10, Math.min(60, +opt('--fps', 24) || 24)), only = opt('--only', ''), JOBS = Math.max(1, +opt('--jobs', 0) || Math.min(3, Math.floor(require('os').cpus().length * .75)));
const QUAL = args.includes('--light') ? (args.splice(args.indexOf('--light'), 1), 'light') : 'full';
/* --bg: 글과 카드를 지운 배경만 찍고, 등장 요소마다 언제 어디서 나오는지 재 둔다(export.py --pptx-live). --min 한 장 최소 길이(초) · --loop 뒤에 이어 되풀이할 영상 길이(초) → k-loop.mp4 · --scale 찍는 배율 */
const BG = args.includes('--bg') && !!args.splice(args.indexOf('--bg'), 1), MIN = +opt('--min', 0) || 0, LOOP = +opt('--loop', 0) || 0, XF = 1, SCALE = Math.max(.3, Math.min(1, +opt('--scale', 1) || 1));
const [file, out] = args, STEP = 1000 / FPS, CAP = 25;   /* CAP: 한 장 최대 길이(초) */
if (!file || !out || !fs.existsSync(file)) { console.error('쓰는 법: node scripts/record.js deck.html out폴더'); process.exit(2); }
const FF = process.env.FFMPEG || 'ffmpeg';
if (spawnSync(FF, ['-version']).status !== 0) { console.error('ffmpeg 가 필요합니다(영상으로 묶는 프로그램): https://ffmpeg.org 에서 받아 설치하거나 FFMPEG 환경변수로 위치를 알려 주세요'); process.exit(2); }
fs.mkdirSync(out, { recursive: true });
const errs = [];

/* 시계를 한 칸 넘김: 스크립트(GSAP·WebGL)는 Playwright 가짜 시계로, CSS·Web Animations 는 currentTime 을 직접 옮김 */
async function tick(p, ms, blind) {      /* 한 칸 안의 여러 프레임은 계산만 하고 마지막에 한 번 그린다(deckSkip·deckDraw 를 갖춘 3D 배경). blind: 찍지 않을 칸 */
  await p.evaluate(() => { window.deckSkip = true; }); await p.clock.runFor(ms);
  if (!blind) await p.evaluate(() => { if (window.deckDraw) window.deckDraw(); });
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
async function settle(p) { for (let k = 0; k < CAP * 10 && (await moving(p) || k < 6); k++) await tick(p, 100, true); await tick(p, 40); }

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

async function record(p, k) {
  const log = [];
  const base = path.join(out, String(k).padStart(2, '0')), shot = () => p.screenshot({ type: 'jpeg', quality: 93 });
  const ff = spawn(FF, ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', '-', '-an',
    '-vf', 'scale=1920:1080:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', base + '.mp4'], { stdio: ['pipe', 'ignore', 'pipe'] });
  let why = ''; ff.stderr.on('data', d => { why += d; }); ff.stdin.on('error', () => {});
  const done = new Promise((ok, no) => { ff.on('error', no); ff.on('close', c => c ? no(new Error('ffmpeg: ' + why.trim().slice(0, 300))) : ok()); });
  done.catch(() => {});
  let n = 0, img = null, tail = Math.round(.4 * FPS);
  const push = async () => { img = await shot(); if (!n) fs.writeFileSync(base + '-first.jpg', img); n++; if (!ff.stdin.write(img)) await Promise.race([new Promise(r => ff.stdin.once('drain', r)), done]); };
  /* 첫 장은 처음 여는 오프닝부터, 나머지는 앞 장이 다 보인 화면에서 넘기는 순간부터 */
  await p.evaluate(() => { window.deckLoop = false; });
  if (k > 1) { await push(); await p.evaluate(() => Deck.next()); }
  let steps = await p.evaluate(k => Deck.cur === k - 1 && ((window.DECK.steps || 'auto') !== 'auto' || Deck.pressed(k - 1)) ? Deck.left() : 0, k);
  while (n < CAP * FPS) {
    await tick(p, STEP); await push(); if (BG) log.push(await probe(p, k));
    if (await moving(p)) continue;
    if (steps > 0) { steps--; await p.evaluate(() => Deck.next()); continue; }   /* 누를 때마다 나오는 장: 이어서 보여 줌 */
    if (n >= MIN * FPS && !tail--) break;
  }
  /* 되풀이 영상: L+XF 초를 더 찍어 앞 XF 초는 본 영상 끝에 붙이고, 나머지는 끝을 그 앞머리와 겹쳐 녹여 이음매를 없앤다 */
  const seg = base + '-seg';
  if (LOOP) {
    fs.mkdirSync(seg, { recursive: true }); await p.evaluate(() => { window.deckLoop = true; });
    for (let i = 0; i < (LOOP + XF) * FPS; i++) { await tick(p, STEP); if (i < XF * FPS) await push(); fs.writeFileSync(path.join(seg, String(i).padStart(4, '0') + '.jpg'), i < XF * FPS ? img : await shot()); }
  }
  ff.stdin.end(); await done;
  if (LOOP) {
    const src = path.join(seg, '%04d.jpg'), r = spawnSync(FF, ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-start_number', String(XF * FPS), '-i', src, '-framerate', String(FPS), '-i', src,
      '-filter_complex', `[0:v]settb=AVTB,trim=end_frame=${LOOP * FPS}[a];[1:v]settb=AVTB,trim=end_frame=${XF * FPS}[b];[a][b]xfade=transition=fade:duration=${XF}:offset=${LOOP - XF},scale=1920:1080:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p`,
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', base + '-loop.mp4']);
    if (r.status) throw new Error('ffmpeg: ' + String(r.stderr).trim().slice(0, 300));
    fs.rmSync(seg, { recursive: true, force: true });
  }
  fs.writeFileSync(base + '-last.jpg', img);
  if (await p.evaluate(() => Deck.cur) !== k - 1) throw new Error(`${k}장으로 넘어가지 못했습니다`);
  const row = { slide: k, seconds: +(n / FPS).toFixed(3) };
  if (LOOP) row.loop = LOOP;
  if (BG) row.parts = timesOf(log, await p.evaluate(k => [...document.querySelectorAll('.slide')[k - 1].querySelectorAll('[data-a]')].filter(e => !e.parentElement.closest('[data-a]')).map(e => e.dataset.a), k));
  return row;
}

(async () => {
  /* 그래픽카드가 있으면 쓰고, 없으면 소프트웨어로. 그리는 일은 브라우저마다 한 줄로 서므로 창이 아니라 브라우저를 여럿 띄운다 */
  const bs = [], launch = async () => { const b = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] }); bs.push(b); return b; };
  try {
    const open = async (b, s) => {
      const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: SCALE });
      p.on('pageerror', e => errs.push(e.message));
      if (SCALE < 1) await p.addInitScript(k => { window.deckRes = k; }, SCALE);      /* 3D 배경도 그 크기로 그림 */
      await p.clock.install({ time: new Date('2026-01-01T09:00:00') });
      await p.goto(pathToFileURL(path.resolve(file)).href + `?nomenu&quality=${QUAL}${s > 1 ? '&s=' + s : ''}`);
      if (BG) await p.addStyleTag({ content: '#ghost{display:none!important}.slide,#sig,#hud{clip-path:inset(100%)!important}' });
      await p.clock.pauseAt(new Date('2026-01-01T09:01:00')).catch(() => {});
      return p;
    };
    const b0 = await launch(), p0 = await open(b0, 1), N = await p0.evaluate(() => document.querySelectorAll('.slide').length); await p0.close();
    const want = new Set(); for (const x of only.split(',').filter(Boolean)) { const m = x.match(/^(\d+)(?:-(\d+))?$/); if (m) for (let i = +m[1]; i <= +(m[2] || m[1]); i++) want.add(i); }
    const todo = Array.from({ length: N }, (_, i) => i + 1).filter(i => !want.size || want.has(i)), rows = [];
    /* 이어진 장끼리 한 묶음: 한 화면에서 계속 찍어야 앞 영상의 끝과 다음 영상의 첫 화면이 똑같다(배경까지) */
    const size = Math.ceil(todo.length / JOBS), parts = Array.from({ length: Math.ceil(todo.length / size) }, (_, j) => todo.slice(j * size, (j + 1) * size));
    await Promise.all(parts.map(async (part, j) => {
      const b = j ? await launch() : b0; let p = null, last = -1;
      for (const k of part) {
        if (k !== last + 1 || !p) {
          if (p) await p.close();
          p = await open(b, k - 1);
          if (k > 1) { for (let j = 0; j < 100 && !await p.evaluate(s => window.Deck && Deck.cur === s, k - 2); j++) await tick(p, 50, true); await settle(p); }
        }
        const t = Date.now(), r = await record(p, k); rows.push(r); last = k;
        console.log(`  ${k}장 ${r.seconds.toFixed(1)}초 (${Math.round((Date.now() - t) / 1000)}초 걸림)`);
      }
    }));
    rows.sort((a, b) => a.slide - b.slide);
    fs.writeFileSync(path.join(out, 'record.json'), JSON.stringify({ slides: N, fps: FPS, rows, errors: errs }));
    if (errs.length) { console.error('브라우저 오류:', errs[0]); process.exitCode = 1; }
  } finally { await Promise.all(bs.map(b => b.close().catch(() => {}))); }
})().catch(e => { console.error(e.message || e); process.exit(1); });
