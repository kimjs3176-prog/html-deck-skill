// 행성 항해의 카메라: node voyage.js deck.html → 커서에 움직인 거리, 옮겨 간 뒤 남은 통로 빛, 가는 길이 되돌아간 횟수, 통로의 가장 센 빛
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader'] }), p = await b.newPage({ viewport: { width: 640, height: 360 } });
  await p.addInitScript(() => { window.deckRes = .1; window.deckSkip = true; }); await p.goto('file://' + process.argv[2] + '?nomenu&still'); await p.waitForFunction(() => window.voyageWorld && voyageWorld.at.ready, null, { timeout: 60000 });
  console.log(JSON.stringify(await p.evaluate(() => {
    const W = voyageWorld, out = { cursor: 0, left: 0, back: 0, peak: 0, turn: 0, jumps: 0, ship: 0, bends: 0, systems: W.at.systems }, n = document.querySelectorAll('.slide').length; gsap.ticker.sleep(); window.deckHold = false; window.requestAnimationFrame = () => 0;
    for (let i = 0; i < n - 1; i++) {
      W.go(i, n, { instant: true }); W.step(1 / 30); const s = W.at; for (let k = 0; k < 10; k++) { document.dispatchEvent(new PointerEvent('pointermove', { clientX: k * 60, clientY: k * 30, bubbles: true })); W.step(1 / 30); out.cursor = Math.max(out.cursor, ...W.at.cam.map((v, j) => Math.abs(v - s.cam[j]))); }
      const q = s.q; W.go(i + 1, n, { dur: 2 }); const jump = W.at.q !== q; out.jumps += jump; const tl = gsap.globalTimeline.getChildren(false, false, true).pop(); let z = s.cam[2], d = s.dir, h = s.ship, sign = 0, bends = 0;
      for (let k = 1; k <= 60; k++) { tl.time(k / 30); W.step(1 / 30); const a = W.at; if (jump && a.cam[2] > z + 1e-6) out.back++; z = a.cam[2]; const vx = a.ship[0] - h[0]; if (jump) { const m = Math.abs(vx) < 1e-3 ? 0 : Math.sign(vx); if (m !== sign) { if (m) bends++; sign = m; } } else out.ship = Math.max(out.ship, Math.hypot(...a.ship.map((v, j) => v - h[j]))); h = a.ship; out.turn = Math.max(out.turn, Math.hypot(a.dir[0] - d[0], a.dir[1] - d[1]) * 30); d = a.dir; out.peak = Math.max(out.peak, a.warp); }
      out.bends = Math.max(out.bends, bends); out.left = Math.max(out.left, W.at.warp);
    }
    return out;
  }))); await b.close();
})().catch(e => { console.error(e); process.exit(1); });
