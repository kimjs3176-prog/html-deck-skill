/* HTML 화면을 찍는다 (screens.py 가 부름): node shoot.js jobs.json report.json
   jobs: [{url, out, w, h, scale, wait, do:[{click|fill|press|hover|scroll}], pick, clear}]
   움직임이 멈출 때까지 기다렸다 찍고, 오류·못 읽은 파일·잘린 높이·글자 크기·함께 읽은 파일을 적어 둔다. */
const fs = require('fs');
const { fileURLToPath, pathToFileURL } = require('url');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.error('Playwright가 필요합니다: npm i -D playwright && npx playwright install chromium'); process.exit(2); }
const [jobsFile, reportFile] = process.argv.slice(2);
const jobs = JSON.parse(fs.readFileSync(jobsFile, 'utf8'));
const font = pathToFileURL(require('path').join(__dirname, '..', 'vendor', 'PretendardVariable.woff2')).href;
const plain = u => u.split(/[?#]/)[0];
const sleep = ms => new Promise(f => setTimeout(f, ms));

/* 두 번 이어서 같은 화면이면 멈춘 것. 끝없이 도는 화면은 cap 까지만 기다린다 */
async function settle(p, cap = 6000) {
  const t0 = Date.now(); let old = null;
  while (Date.now() - t0 < cap) {
    await sleep(300);
    const now = await p.screenshot({ type: 'jpeg', quality: 40, scale: 'css' });
    if (old && now.equals(old)) return;
    old = now;
  }
}

async function shoot(browser, j) {
  const r = { errors: [], missing: [], files: [], web: [], links: [], cut: 0, wide: 0, small: [] };
  const ctx = await browser.newContext({ viewport: { width: j.w, height: j.h }, deviceScaleFactor: j.scale, locale: 'ko-KR' });
  try {
    const p = await ctx.newPage();
    p.setDefaultTimeout(8000);
    p.on('pageerror', e => r.errors.push(String(e.message || e).split('\n')[0]));
    p.on('request', q => { const u = q.url(); if (u.startsWith('file:')) r.files.push(fileURLToPath(plain(u))); else if (/^https?:/.test(u)) r.web.push(u); });
    p.on('requestfailed', q => r.missing.push(decodeURI(plain(q.url()))));
    p.on('response', q => { if (q.status() >= 400) r.missing.push(plain(q.url())); });
    await p.goto(j.url, { waitUntil: 'load', timeout: 30000 });
    /* Pretendard 를 쓴다고 적었는데 이 PC 에 없으면 스킬에 든 것을 빌려 쓴다 (file: 화면만) */
    if (j.url.startsWith('file:')) await p.evaluate(async src => {
      if ([...document.fonts].some(f => /pretendard/i.test(f.family)) || ![...document.querySelectorAll('body, body *')].some(e => /pretendard/i.test(getComputedStyle(e).fontFamily))) return;
      for (const name of ['Pretendard', 'Pretendard Variable']) try { document.fonts.add(await new FontFace(name, `url("${src}")`, { weight: '45 920' }).load()); } catch (e) { /* 없으면 PC 글꼴로 */ }
    }, font);
    r.files = r.files.filter(f => f !== fileURLToPath(font));
    await p.evaluate(() => document.fonts.ready.then(() => 0));
    for (const d of j.do || []) {
      const [k, v] = Object.entries(d)[0];
      if (k === 'click') await p.click(v);
      else if (k === 'hover') await p.hover(v);
      else if (k === 'fill') await p.fill(v[0], String(v[1]));
      else if (k === 'press') await p.keyboard.press(v);
      else if (k === 'scroll') await p.evaluate(s => document.querySelector(s).scrollIntoView({ block: 'start', behavior: 'instant' }), v);
      await sleep(80);
    }
    await settle(p);
    if (j.wait) await sleep(j.wait * 1000);
    const el = j.pick ? p.locator(j.pick).first() : null;
    if (el) await el.waitFor({ state: 'visible' });
    Object.assign(r, await p.evaluate(sel => {
      const d = document.documentElement, root = sel ? document.querySelector(sel) : document.body, seen = {};
      const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      for (let n; (n = w.nextNode());) {
        const t = n.nodeValue.trim(), e = n.parentElement; if (!t || !e || /^(script|style|noscript|template|title)$/i.test(e.tagName)) continue;
        if (!e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
        const g = document.createRange(); g.selectNodeContents(n);
        const b = g.getBoundingClientRect(); if (!b.width || !sel && (b.top >= innerHeight || b.bottom <= 0)) continue;
        /* SVG 는 viewBox 로 늘거나 줄므로 실제 배율을 곱한다 */
        const m = e.ownerSVGElement && e.getScreenCTM ? e.getScreenCTM() : null;
        const px = +(parseFloat(getComputedStyle(e).fontSize) * (m ? Math.hypot(m.a, m.b) : 1)).toFixed(1);
        seen[px] = seen[px] || t.slice(0, 24);
      }
      return { small: Object.entries(seen).map(([px, t]) => [+px, t]).sort((a, b) => a[0] - b[0]),
        cut: sel ? 0 : Math.max(0, d.scrollHeight - innerHeight - Math.round(scrollY)), wide: sel ? 0 : Math.max(0, d.scrollWidth - innerWidth),
        title: document.title.trim(), links: [...document.querySelectorAll('a[href]')].map(a => a.href).filter(h => h.startsWith('file:')) };
    }, j.pick || null));
    r.links = r.links.map(h => { try { return fileURLToPath(plain(h)); } catch (e) { return ''; } }).filter(Boolean);
    const o = { path: j.out, omitBackground: !!j.clear, animations: 'allow' };
    if (el) { r.box = await el.boundingBox(); await el.screenshot(o); } else { r.box = { width: j.w, height: j.h }; await p.screenshot(o); }
  } catch (e) { r.fatal = String(e.message || e).split('\n')[0]; }
  await ctx.close();
  for (const k of ['errors', 'missing', 'files', 'web', 'links']) r[k] = [...new Set(r[k])];
  return r;
}

(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--font-render-hinting=none'] });
  const out = []; let next = 0;
  await Promise.all([0, 1, 2].map(async () => { for (let k; (k = next++) < jobs.length;) out[k] = await shoot(browser, jobs[k]); }));
  await browser.close();
  fs.writeFileSync(reportFile, JSON.stringify(out));
})().catch(e => { console.error(String(e.message || e)); process.exit(2); });
