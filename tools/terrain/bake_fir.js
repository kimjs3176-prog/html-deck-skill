// node bake_fir.js 작업폴더  — 작업폴더에 npm/node_modules/three 와 ph/src/fir 가 있어야 함
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), S = process.argv[2];
(async () => { const T = { '.js': 'text/javascript', '.html': 'text/html', '.gltf': 'application/json', '.jpg': 'image/jpeg' };
  const sv = http.createServer((q, r) => { const f = q.url === '/' ? path.join(__dirname, 'fir.html') : path.join(S, decodeURI(q.url)); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0, '127.0.0.1');
  await new Promise(r => sv.on('listening', r)); const b = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] }), p = await b.newPage(); p.on('pageerror', e => console.log(e.message)); p.on('console', m => console.log(m.text().slice(0, 200)));
  await p.goto(`http://127.0.0.1:${sv.address().port}/`); await p.waitForFunction(() => window.ok, null, { timeout: 80000 });
  for (const m of ['a', 'n']) fs.writeFileSync(`${S}/fir_${m}_raw.png`, Buffer.from((await p.evaluate(m => window.shoot(m), m)).split(',')[1], 'base64'));
  await b.close(); sv.close(); })();
