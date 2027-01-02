// 산과 호수(terrain)·심해 탐험(deep)의 카메라를  node steady.js deck.html [이름=terrainWorld]
// 1/30초씩 흘리며 잰다: 커서를 휘저을 때 움직인 거리, 도착한 뒤 남은 움직임, 이동 중 가장 센 가속·회전, 땅과의 거리. 결과는 JSON
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader'] }), p = await b.newPage({ viewport: { width: 640, height: 360 } });
  await p.addInitScript(() => { window.deckRes = .1; window.deckSkip = true; });
  await p.goto('file://' + process.argv[2] + '?nomenu&still'); await p.waitForFunction(n => window[n] && window[n].at.ready, process.argv[3] || 'terrainWorld', { timeout: 60000 });
  console.log(JSON.stringify(await p.evaluate(name => {
    const W = window[name], N = 12, out = { cursor: 0, rest: 0, accel: 0, spin: 0, floor: 1e9 }, far = (a, b) => Math.hypot(...a.map((v, i) => v - b[i])); gsap.ticker.sleep(); window.deckHold = false; window.requestAnimationFrame = () => 0;
    for (let i = 0; i < N; i++) {
      W.go(i / (N - 1), i % 2, true, N); W.step(1 / 30); const s = W.at; for (let k = 0; k < 30; k++) { W.pointer(k % 2, (k * .37) % 1); W.step(1 / 30); out.cursor = Math.max(out.cursor, far(W.at.cam, s.cam), far(W.at.dir, s.dir)); } W.rest();
      if (i === N - 1) break;
      W.go((i + 1) / (N - 1), i % 2, false, N); const tw = gsap.globalTimeline.getChildren(false).filter(t => t.vars.p !== undefined).pop(), D = tw.duration(); let q = W.at, v = [0, 0, 0];
      for (let k = 1; k <= (D + 2.5) * 30; k++) { tw.time(Math.min(D, k / 30)); W.step(1 / 30); const n = W.at, w = n.cam.map((x, j) => (x - q.cam[j]) * 30); out.accel = Math.max(out.accel, far(w, v) * 30); out.spin = Math.max(out.spin, far(n.dir, q.dir) * 57.3 * 30); out.floor = Math.min(out.floor, n.cam[1] - n.floor); if (k > (D + 2.4) * 30) out.rest = Math.max(out.rest, Math.hypot(...w)); v = w; q = n; }
    }
    return out;
  }, process.argv[3] || 'terrainWorld'))); await b.close();
})().catch(e => { console.error(e); process.exit(1); });
