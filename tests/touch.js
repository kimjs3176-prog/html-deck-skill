/* 휴대전화 흉내: 장이 화면 안에 다 보이는지, 밀어 넘기기·쪽 번호로 여는 목록이 되는지. node tests/touch.js deck.html … */
const { chromium, devices } = require('playwright');
(async () => {
  const b = await chromium.launch(), out = [];
  for (const f of process.argv.slice(2)) {
    const c = await b.newContext({ ...devices['iPhone 13 landscape'], deviceScaleFactor: 1 }), p = await c.newPage(), errors = [];
    p.on('pageerror', e => errors.push(e.message));
    const cdp = await c.newCDPSession(p), touch = (type, x) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: x == null ? [] : [{ x, y: 160 }] });
    const swipe = async (a, z) => { await touch('touchStart', a); for (let i = 1; i <= 4; i++) await touch('touchMove', a + (z - a) * i / 4); await touch('touchEnd'); };
    const cur = () => p.evaluate(() => [...document.querySelectorAll('.slide')].findIndex(s => s.classList.contains('on')));
    const until = async n => { for (let i = 0; i < 40 && await cur() !== n; i++) await p.waitForTimeout(150); return cur(); };
    const idle = () => p.evaluate(() => { Deck.skip(); });
    await p.goto('file://' + f); await p.waitForTimeout(700); await until(0); await idle();
    const box = await p.evaluate(() => { const r = document.getElementById('stage').getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom, w: innerWidth, h: innerHeight }; });
    const r = { fits: box.l >= -1 && box.t >= -1 && box.r <= box.w + 1 && box.b <= box.h + 1 };
    await swipe(600, 200); r.left = await until(1); await idle();
    await swipe(200, 600); r.right = await until(0); await idle();
    await p.evaluate(() => Deck.jump(1)); await until(1); await idle(); await p.waitForTimeout(300);
    const pg = await p.evaluate(() => { const q = document.getElementById('pg').getBoundingClientRect(); return [q.left + q.width / 2, q.top + q.height / 2]; });
    await p.touchscreen.tap(...pg);
    r.menu = await p.evaluate(() => document.getElementById('menu').classList.contains('on'));
    /* B: 화면 끄기 → 다음을 누르면 넘기지 않고 켜기만 */
    r.black = await p.evaluate(() => { const h = document.documentElement.classList, at = Deck.cur; Deck.black(); const a = h.contains('black'); Deck.next(); return a && !h.contains('black') && Deck.cur === at; });
    /* 화면 읽기 프로그램: 바뀐 장의 차례와 제목, 이름 없는 그림이 없는지 */
    r.live = await p.evaluate(() => document.getElementById('live').textContent);
    r.img = /- img(?! ")/.test(await p.locator('.slide.on').ariaSnapshot());
    r.errors = errors;
    out.push(r); await c.close();
  }
  console.log(JSON.stringify(out)); await b.close();
})();
