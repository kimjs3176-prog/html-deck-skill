/* build_three.sh 가 부르는 묶음 스크립트 */
const fs = require('fs'), esbuild = require('esbuild'), path = require('path');
const APPS = { 'themes/stage/world': 1, 'themes/tree/tree-world': 1, 'themes/field/world': 1, 'themes/terrain/world': 1, 'themes/spaces/world': 1, 'themes/smartfarm/world': 1, 'themes/paper/world': 1, 'themes/showroom/world': 1, 'themes/city/world': 1, 'themes/ink/world': 1, 'themes/deep/world': 1, 'themes/cave/world': 1, 'themes/clockwork/world': 1, 'themes/leaf/world': 1, 'themes/meadow/world': 1, 'themes/voyage/world': 1, 'engine/org3d': 1 };
const dir = path.resolve(path.dirname(require.resolve('three')), '..'), ver = JSON.parse(fs.readFileSync(path.join(dir, 'package.json'))).version;
if (ver !== '0.170.0') { console.error(`three ${ver} — 0.170.0 이 필요합니다(판이 다르면 빛과 그림자가 달라짐)`); process.exit(1); }
const names = new Set();
for (const a in APPS) {
  const own = fs.readFileSync(a + '.src.js', 'utf8'), s = own + [...own.matchAll(/from '(\.[^']+)'/g)].map(x => fs.readFileSync(path.join(path.dirname(a), x[1]), 'utf8')).join('');      /* 함께 쓰는 엔진(engine/rooms3d.js)이 부르는 이름도 */
  const m = [...s.matchAll(/import \{([^}]+)\} from 'three'/g)].map(x => x[1]).join(',');
  (m ? m.split(',').map(x => x.trim()) : [...s.matchAll(/\bTHREE\.(\w+)/g)].map(x => x[1])).forEach(n => n && names.add(n));
}
const list = [...names].sort(), opt = { bundle: true, minify: true, format: 'iife', target: 'es2020', logLevel: 'warning' };
(async () => {
  await esbuild.build({ ...opt, stdin: { contents: `import {${list}} from 'three'; window.THREE3 = {${list}};`, resolveDir: path.dirname(dir) }, alias: { three: path.join(dir, 'build/three.module.js') }, legalComments: 'inline', outfile: 'vendor/three.bundle.js' });
  const shared = { name: 'shared', setup(b) {
    b.onResolve({ filter: /^three\/examples\// }, q => ({ path: path.join(dir, q.path.slice(6)) }));
    b.onResolve({ filter: /^three$/ }, () => ({ path: 'three', namespace: 'shared' }));
    b.onLoad({ filter: /.*/, namespace: 'shared' }, () => ({ contents: `const T = window.THREE3;\n` + list.map(n => `export const ${n} = T.${n};`).join('\n') }));
  } };
  for (const a in APPS) await esbuild.build({ ...opt, entryPoints: [a + '.src.js'], plugins: [shared], outfile: a + '.bundle.js' });
  ['vendor/three', ...Object.keys(APPS)].forEach(f => console.log(f + '.bundle.js', Math.round(fs.statSync(f + '.bundle.js').size / 1024) + 'KB'));
})();
