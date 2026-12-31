// 방에서 방으로 가는 카메라를 1/30초씩 밀어 가며 잰다: 문을 지날 때 옆으로 벗어난 거리·시선, 가장 빠른 회전. 결과는 JSON
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader'] }), p = await b.newPage({ viewport: { width: 640, height: 360 } });
  await p.addInitScript(() => { window.deckRes = .1; window.deckSkip = true; });
  await p.goto('file://' + process.argv[2] + '?nomenu&still'); await p.waitForFunction(() => window.spacesWorld && spacesWorld.at.ready, null, { timeout: 60000 });
  console.log(JSON.stringify(await p.evaluate(() => {
    const DOOR = [[8, 0, 1, 0], [24, 0, 1, 0], [32, 8, 0, 1], [24, 16, -1, 0], [8, 16, -1, 0], [0, 8, 0, -1]], W = spacesWorld, out = {}; gsap.ticker.sleep();
    for (const [a, c] of [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 8], [8, 9], [9, 10], [1, 0], [4, 3]]) {
      W.go(a, { instant: true }); W.go(c, {});
      const q = DOOR[Math.min(a, c) % 6], tw = gsap.globalTimeline.getChildren(false).filter(t => t.vars.t === 1).pop(), D = tw.duration(), n = Math.round(D * 30), az = Math.atan2(q[2], q[3]); let side = 0, turn = 0, spin = 0, pd;
      for (let i = 0; i <= n; i++) {
        tw.time(D * i / n); W.step(1 / 30); const s = W.at, x = s.cam[0] - q[0], y = -s.cam[2] - q[1], along = x * q[2] + y * q[3], d = s.dir;
        if (Math.abs(along) < 1.05) side = Math.max(side, Math.abs(y * q[2] - x * q[3]));
        if (along > -2 && along < .1) { const g = Math.atan2(d[0], -d[2]) - az; turn = Math.max(turn, Math.abs(Math.atan2(Math.sin(g), Math.cos(g))) * 57.3); }
        if (pd) spin = Math.max(spin, Math.acos(Math.min(1, d[0] * pd[0] + d[1] * pd[1] + d[2] * pd[2])) * 57.3 * 30); pd = d;
      }
      out[a + '>' + c] = { side: +side.toFixed(2), turn: +turn.toFixed(1), spin: +spin.toFixed(1) };
    }
    return out;
  }))); await b.close();
})().catch(e => { console.error(e); process.exit(1); });
