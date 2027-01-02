/* 먹과 물 — 한지 위의 수묵 산수. 발표가 나아갈수록 먼 산부터 한 겹씩 먹이 번져 그려지고, 마지막 장에 붉은 해가 뜬다. three.js r170(MIT), 묶는 법: scripts/build_three.sh
   종이 섬유·먹 번짐·마른 붓 결은 C++(tools/ink/wash.cpp)로 만든 그림 한 장(assets.js)에서 읽는다. 블렌더는 쓰지 않았다: 빛을 구울 입체가 없다.
   여기서는 실시간으로: 산 능선 일곱 겹(깊이가 달라 카메라가 움직이면 어긋나 보인다), 먹이 얼룩지며 피어나는 그리기, 물에 비친 그림자, 산허리를 흐르는 구름바다, 시냇물과 기슭, 붓질로 그린 소나무·정자·바위·갈대·학, 나룻배, 장마다 다른 카메라 구도(SHOTS).
   - inkWorld.go(i, N, { wide, instant }): 장 i 의 장면으로. wide 는 표지·구분처럼 산을 짙고 크게 보이는 장. 내용 장은 올려다봐 여백(빈 종이)을 넓히고 먹을 옅게 한다
   좌표: x 두루마리가 펼쳐지는 쪽(0~100), y 위(물은 0), z 깊이(가장 먼 산 -18, 가장 가까운 산 0) */
import { WebGLRenderer, Scene, PerspectiveCamera, Mesh, BufferGeometry, BufferAttribute, ShaderMaterial, PlaneGeometry, CircleGeometry, RepeatWrapping, LinearMipmapLinearFilter, DoubleSide, Group, Texture, LinearFilter, Vector3 } from 'three';
import { picture } from '../../engine/baked3d.js';

(function () {
  const cv = document.getElementById('ik3d'), AS = window.INK_ASSETS;
  if (!cv) return;
  if (!AS || new URLSearchParams(location.search).has('flat')) { cv.style.display = 'none'; return; }
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); }
  catch (e) { console.warn('WebGL 없음 — 평면 배경', e); cv.style.display = 'none'; return; }
  const W = 1920, H = 1080, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const LAYERS = 7, XA = 14, XB = 86, DEEP = -9, PAPER = 0xF1ECE0;
  /* 장마다 다른 구도. a 비껴 보는 각 · r 거리 · y 눈높이 · ty 보는 높이
     차례로: 정면 넓게 → 왼쪽에서 비껴 → 물 가까이 낮게 → 높이 올라 멀리 → 오른쪽에서 비껴 가까이 → 왼쪽 높은 곳에서 */
  const SHOTS = [{ a: 0, r: 30, y: 4, ty: 4.2 }, { a: -15, r: 24, y: 5.6, ty: 4.6 }, { a: 9, r: 16, y: 1.5, ty: 3.4 }, { a: -5, r: 36, y: 9, ty: 4 }, { a: 17, r: 20, y: 3, ty: 4 }, { a: -19, r: 19, y: 6.6, ty: 3.6 }],
    LAST = { a: 0, r: 40, y: 5, ty: 5.2 };      // 마지막 장: 다 그려진 산수와 해
  R.setPixelRatio(1); R.setClearColor(PAPER, 1);
  let ready = false; cv.style.opacity = 0; cv.style.transition = 'opacity .7s';
  const done = () => { ready = true; cv.style.opacity = 1; if (window.deckHold) again(); };
  const scene = new Scene(), cam = new PerspectiveCamera(30, W / H, 1, 400);
  const U = { uW: { value: picture(AS.wash, done, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, generateMipmaps: true, minFilter: LinearMipmapLinearFilter }) }, uG: { value: 1 }, uSoft: { value: 1 }, uT: { value: 0 } };
  /* 바탕 한지: 섬유의 올이 엷게 비친다 */
  const sheet = new Mesh(new PlaneGeometry(700, 300), new ShaderMaterial({ uniforms: U,
    vertexShader: 'varying vec2 vP; void main(){ vP = (modelMatrix * vec4(position, 1.)).xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'uniform sampler2D uW; varying vec2 vP; void main(){ float f = texture2D(uW, vP * .05).r; gl_FragColor = vec4(vec3(.945, .925, .878) * (.955 + .07 * f), 1.); }' }));
  sheet.position.set(50, 20, -24); scene.add(sheet);
  /* 능선: 겹마다 봉우리의 자리·높이·생김새가 모두 다르다. 앞 겹의 봉우리는 뒤 겹의 골짜기 쪽에 서서 높이만 다른 같은 산이 겹쳐 보이지 않는다.
     w 봉우리 사이 · h 높이 · p 뾰족함(클수록 가파름) · r 바위 거칠기 · v 낮은 골이 생기는 비율 */
  const hash = n => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
  const vn = (x, s) => { const c = Math.floor(x), f = x - c, u = f * f * (3 - 2 * f); return hash(c + s * 57.3) * (1 - u) + hash(c + 1 + s * 57.3) * u; };
  const RANGE = [{ w: 17, h: 9.6, p: 1.55, r: .5, v: .2 }, { w: 10.5, h: 6.6, p: 2.3, r: .75, v: .35 }, { w: 22, h: 7.4, p: 1.15, r: .8, v: .3 }, { w: 8.2, h: 5.2, p: 2.7, r: .6, v: .45 }, { w: 26, h: 4.9, p: 1.05, r: .7, v: .35 }, { w: 13, h: 2.9, p: 1.3, r: .5, v: .4 }, { w: 19, h: 1.7, p: .9, r: .3, v: .4 }];
  const PEAKS = RANGE.map((R_, k) => { const L = []; for (let n = -6; n < 190 / R_.w; n++) { const a = hash(n * 3.7 + k * 91), b = hash(n * 5.3 + k * 47 + 9), c = hash(n * 7.9 + k * 23 + 4), low = a < R_.v; L.push({ x: (n + .5 * (k & 1) + (b - .5) * .55) * R_.w - 8 + k * 3.1, h: R_.h * (low ? .28 + .2 * c : .62 + .38 * c), l: R_.w * (.62 + .5 * a), r: R_.w * (.62 + .5 * c) }); if (!low && b > .35) L.push({ x: L[L.length - 1].x + R_.w * (.2 + .16 * a) * (c > .5 ? 1 : -1), h: L[L.length - 1].h * (.6 + .22 * b), l: R_.w * .3, r: R_.w * .34 }); } return L; });
  function ridge(k, x) {
    const q = RANGE[k]; let y = .35;
    for (const m of PEAKS[k]) { const d = x - m.x, u = Math.abs(d) / (d < 0 ? m.l : m.r); if (u < 1.6) { const e = m.h * Math.pow(Math.max(0, 1 - u / 1.6), q.p) * (1 - .16 * Math.exp(-u * u * 90)); y = Math.log(Math.exp(y * 2.6) + Math.exp(e * 2.6)) / 2.6; } }
    const s = q.r * Math.min(1, y / 2.6); y += s * ((vn(x * .8, k) - .5) * 1.1 + (vn(x * 2.1, k + 9) - .5) * .6 + (vn(x * 5.3, k + 17) - .5) * .26);
    if (k >= 4) { const t = x * 6, c = Math.floor(t), f = t - c; y += Math.max(0, 1 - Math.abs(f * 2 - 1) * 1.6) * (.1 + .28 * hash(c + k * 31)) * (hash(c * 1.7 + k) > .25 ? 1 : 0); }
    return y;
  }
  /* 먹: 능선에서 가장 짙고 아래로 갈수록 안개처럼 사라진다. 번짐 그림으로 농담을 흔들고, 아래쪽은 마른 붓 결. 차례(uK)가 오면 얼룩지며 피어난다 */
  const INK = { vertexShader: 'attribute float aV, aS; varying float vV, vS; varying vec2 vP; void main(){ vV = aV; vS = aS; vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform sampler2D uW; uniform float uG, uK, uTone, uSoft, uT, uMir; varying float vV, vS; varying vec2 vP;
      void main(){ vec3 w = texture2D(uW, vP * .045 + uK * .173).rgb; float d = uTone * pow(1. - vV, 1.7) * (.68 + .55 * w.g) + uTone * .5 * (1. - smoothstep(0., .1, vV)) * (1. - uMir);
        /* 볕 드는 비탈은 비우고 그늘진 비탈은 짙게. 비탈을 따라 마른 붓으로 주름을 긋는다 */
        float fold = texture2D(uW, vec2(vP.x * .17 + vP.y * .11 * sign(vS), vP.y * .035 + uK * .41)).b, sh = clamp(vS, -1., 1.); d *= 1. + .55 * sh * (1. - vV); d += uTone * (1. - uMir) * .42 * smoothstep(.52, .78, fold) * (.45 + .55 * sh) * smoothstep(.02, .12, vV) * smoothstep(.75, .2, vV);
        d *= mix(1., .5 + .65 * w.b, smoothstep(.12, .6, vV)) * smoothstep(0., .015 + .05 * w.g, vV);
        d *= .86 + .28 * texture2D(uW, vec2(vP.x * .011 + uT * .004, vP.y * .02 + uK * .3)).g;      /* 안개가 천천히 흐른다 */
        float a = clamp(uG - uK, 0., 1.), bloom = texture2D(uW, vP * .021 + .31 + uK * .07).g; d *= smoothstep(0., .3, a * 1.3 - bloom) * mix(uSoft, uSoft * .3, uMir);
        gl_FragColor = vec4(.1, .105, .125, clamp(d, 0., .95)); }` };
  const hills = [];
  for (let k = 0; k < LAYERS; k++) {
    const n = Math.round(170 / .12), Q = 7, P = new Float32Array(n * Q * 3), V = new Float32Array(n * Q), Sl = new Float32Array(n * Q), I = [], deep = 6.2 - k * .42, z = -18 + k * 3, Y = x => ridge(k, x);
    for (let j = 0; j < n; j++) { const x = -35 + j * .12, y = Y(x); for (let q = 0; q < Q; q++) { const v = q / (Q - 1), i = j * Q + q, d = .35 + v * 1.6, bend = (vn(x * .9 + v * 3, k + 31) - .5) * 1.6 * v; P.set([x, y - deep * v, z], i * 3); V[i] = v; Sl[i] = clamp(-(Y(x + bend + d) - Y(x + bend - d)) / (2 * d) * 1.5, -1, 1); if (j < n - 1 && q < Q - 1) I.push(i, i + 1, i + Q, i + Q, i + 1, i + Q + 1); } }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(P, 3)); g.setAttribute('aV', new BufferAttribute(V, 1)); g.setAttribute('aS', new BufferAttribute(Sl, 1)); g.setIndex(I);
    for (const mir of [1, 0]) {      // 물에 비친 그림자를 먼저, 그 위에 산
      const m = new Mesh(g, new ShaderMaterial({ ...INK, transparent: true, depthWrite: false, depthTest: false, side: DoubleSide, uniforms: { uW: U.uW, uG: U.uG, uSoft: U.uSoft, uT: U.uT, uK: { value: k }, uTone: { value: .2 + .72 * Math.pow(k / (LAYERS - 1), 1.35) }, uMir: { value: mir } } }));
      if (mir) { m.scale.y = -.34; m.visible = k > 3; } m.renderOrder = k * 2 + 1 - mir; m.frustumCulled = false; scene.add(m); hills.push(m);
    }
  }
  /* 해: 인주빛 둥근 점. 마지막 장에서 가장 먼 산 뒤로 떠오른다 */
  const SU = { uW: U.uW, uA: { value: 0 } };
  const sun = new Mesh(new CircleGeometry(1.9, 64), new ShaderMaterial({ uniforms: SU, transparent: true, depthWrite: false, depthTest: false,
    vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'uniform sampler2D uW; uniform float uA; varying vec2 vU; void main(){ float r = length(vU - .5) * 2., b = texture2D(uW, vU * .6).g; gl_FragColor = vec4(.72, .16, .11, uA * (1. - smoothstep(.8 + .16 * b, .94 + .06 * b, r)) * (.8 + .2 * b)); }' }));
  sun.renderOrder = -1; scene.add(sun);
  /* 나룻배(삿대를 든 사람)와 새 몇 마리: 붓으로 찍은 작은 먹점 */
  const dot = (pts, tone) => { const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(pts), 3));
    return new Mesh(g, new ShaderMaterial({ uniforms: { uA: { value: 0 }, uC: { value: tone } }, transparent: true, depthWrite: false, depthTest: false, side: DoubleSide,
      vertexShader: 'void main(){ gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'uniform float uA, uC; void main(){ gl_FragColor = vec4(.1, .105, .125, uA * uC); }' })); };
  const boat = dot([-1, .18, 0, 1.1, .18, 0, .7, -.06, 0, -1, .18, 0, .7, -.06, 0, -.65, -.06, 0, -.2, .18, 0, .02, .18, 0, -.09, .78, 0, -.16, .86, 0, -.02, .86, 0, -.09, .74, 0, .1, .95, 0, .14, .95, 0, .52, -.02, 0], .82);
  boat.renderOrder = 16.5; scene.add(boat);

  /* ---------- 붓질로 그린 것들: 처음 열 때 그림판에 붓으로 그려 무늬로 쓴다. 남의 그림을 쓰지 않는다 ---------- */
  let sd = 5; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647, rr = (a, b) => a + rnd() * (b - a), TAU = Math.PI * 2;
  function paper(w, h, draw) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.lineCap = x.lineJoin = 'round';
    /* 붓 한 획: 털 여러 가닥이 나란히 지나가고, 끝으로 갈수록 마르며 갈라진다. w0→w1 굵기 */
    x.brush = (pts, w0, w1, tone = .8, dry = .3) => {
      const n = pts.length, L = []; for (let i = 0; i < n - 1; i++) { const q = k => pts[Math.max(0, Math.min(n - 1, k))], [a, b, d, e] = [q(i - 1), q(i), q(i + 1), q(i + 2)]; for (let t = 0; t < 1; t += .1) L.push([0, 1].map(k => .5 * (2 * b[k] + (d[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * d[k] - e[k]) * t * t + (3 * b[k] - a[k] - 3 * d[k] + e[k]) * t * t * t))); } L.push(pts[n - 1]);
      /* 털 하나는 가늘어지는 띠 하나. 마른 곳에서 끊긴다. 겹쳐 칠한 마디가 생기지 않게 한 번에 채운다 */
      const N = L.map((p, i) => { const a = L[Math.max(0, i - 1)], b = L[Math.min(L.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l]; }), m = Math.max(3, Math.round(Math.max(w0, w1) * .8));
      for (let b = 0; b < m; b++) { const o = (b + .5) / m * 2 - 1; x.fillStyle = `rgba(26,27,32,${tone * rr(.4, 1) * (1 - .3 * o * o)})`; let from = 0; const run = to => { if (to - from < 2) return; const E1 = [], E2 = []; for (let i = from; i <= to; i++) { const u = i / L.length, w = w0 + (w1 - w0) * u, c = o * w / 2, h = Math.max(.45, w / m * .95) * Math.min(1, (i - from + 1) / 3, (to - i + 1) / 3); E1.push([L[i][0] + N[i][0] * (c + h), L[i][1] + N[i][1] * (c + h)]); E2.unshift([L[i][0] + N[i][0] * (c - h), L[i][1] + N[i][1] * (c - h)]); } x.beginPath(); [...E1, ...E2].forEach((p, i) => i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1])); x.fill(); };
        for (let i = 2; i < L.length; i++) if (dry && rnd() < dry * .09 * (1 + 2.5 * i / L.length)) { run(i); i += Math.round(rr(1, 4)); from = Math.min(i, L.length - 1); } run(L.length - 1); }
    };
    x.wash = (cx, cy, r, tone, sy = 1) => { x.save(); x.translate(cx, cy); x.scale(1, sy); const g = x.createRadialGradient(0, 0, 0, 0, 0, r); g.addColorStop(0, `rgba(26,27,32,${tone})`); g.addColorStop(.7, `rgba(26,27,32,${tone * .55})`); g.addColorStop(1, 'rgba(26,27,32,0)'); x.fillStyle = g; x.fillRect(-r, -r, r * 2, r * 2); x.restore(); };
    x.shape = (pts, fill, line, lw = 2) => { x.beginPath(); pts.forEach((p, i) => { if (!i) x.moveTo(p[0], p[1]); else if (p.length > 2) x.quadraticCurveTo(...p); else x.lineTo(p[0], p[1]); }); x.closePath(); if (fill) { x.fillStyle = fill; x.fill(); } if (line) { x.strokeStyle = line; x.lineWidth = lw; x.stroke(); } };
    draw(x, w, h); const t = new Texture(c); t.generateMipmaps = true; t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t;
  }
  const LINEN = 'rgba(247,243,232,1)', SUMI = 'rgba(26,27,32,.9)', CROWN = 'rgba(178,42,30,.95)';
  /* 노송: 굽은 줄기, 층층이 벌어진 가지, 부채꼴 솔잎 */
  const pine = paper(1024, 1024, x => {
    const tuft = (cx, cy, r) => { x.wash(cx, cy - r * .1, r * 1.05, .2, .62); for (let i = 0; i < 46; i++) { const a = -Math.PI * (.02 + .96 * rnd()), l = r * rr(.55, 1); x.strokeStyle = `rgba(24,27,30,${rr(.35, .9)})`; x.lineWidth = rr(.8, 1.9); x.beginPath(); x.moveTo(cx, cy); x.quadraticCurveTo(cx + Math.cos(a) * l * .5, cy + Math.sin(a) * l * .45, cx + Math.cos(a) * l, cy + Math.sin(a) * l * .68 + r * .08); x.stroke(); } };
    const pad = (cx, cy, w) => { for (let i = 0, n = Math.round(w / 15); i < n; i++) { const u = rr(-1, 1); tuft(cx + u * w * .5, cy + Math.abs(u) * w * .07 + rr(-10, 8), rr(26, 42)); } };
    const T_ = [[640, 1010], [610, 900], [520, 800], [500, 690], [570, 590], [560, 470], [470, 380], [450, 270], [500, 170]];
    const limbs = [[[505, 690], [400, 650], [290, 660], [180, 620]], [[565, 590], [680, 560], [790, 580], [900, 540]], [[560, 480], [650, 430], [740, 430]], [[470, 385], [370, 350], [260, 370], [190, 340]], [[455, 290], [560, 250], [640, 260]], [[495, 180], [420, 130], [360, 140]]];
    limbs.forEach((l, i) => { x.brush(l, 22 - i * 2, 5, .85, .35); }); x.brush(T_, 74, 14, .62, .3); x.brush(T_.map(([a, b]) => [a + 15, b]), 26, 5, .9, .4);
    for (let i = 0; i < 90; i++) { const u = rnd() * 7.6, k = Math.floor(u), f = u - k, a = T_[k], b = T_[k + 1], w = 30 * (1 - u / 9), cx = a[0] + (b[0] - a[0]) * f + rr(-w, w * .7), cy = a[1] + (b[1] - a[1]) * f; x.strokeStyle = `rgba(20,21,26,${rr(.3, .8)})`; x.lineWidth = rr(1, 2.4); x.beginPath(); x.arc(cx, cy, rr(5, 12), rr(0, 2), rr(2.4, 4.4)); x.stroke(); }
    pad(200, 612, 230); pad(330, 640, 150); pad(860, 536, 240); pad(730, 560, 150); pad(715, 420, 190); pad(215, 336, 210); pad(340, 348, 120); pad(620, 250, 180); pad(385, 132, 180); pad(510, 150, 150);
  });
  /* 기슭: 바위와 갈대 */
  const rocks = paper(1024, 512, x => {
    const rock = (cx, by, w, h) => { const P = [[cx - w, by], [cx - w * .85, by - h * .5], [cx - w * .45, by - h * .92], [cx + w * .05, by - h], [cx + w * .5, by - h * .72], [cx + w * .9, by - h * .3], [cx + w, by]].map(([a, b]) => [a + rr(-.06, .06) * w, b + rr(-.05, .05) * h]); x.shape(P, 'rgba(232,225,210,1)'); x.save(); x.beginPath(); P.forEach((p, i) => i ? x.lineTo(...p) : x.moveTo(...p)); x.clip(); x.wash(cx + w * .5, by, w * 1.1, .55, h / w * 1.1); for (let i = 0; i < 24; i++) { const a = cx + rr(-.5, .95) * w, b = by - rr(.05, .9) * h; x.brush([[a, b], [a + w * .06, b + h * .12], [a + w * .04, b + h * .3]], rr(4, 11), 2, rr(.15, .45), .6); } x.restore(); x.brush([...P], 7, 5, .85, .3); for (let i = 0; i < 9; i++) { x.fillStyle = `rgba(20,22,24,${rr(.5, .9)})`; x.beginPath(); x.ellipse(cx + rr(-.7, .5) * w, by - h * rr(.72, 1), rr(3, 7), rr(2, 5), 0, 0, TAU); x.fill(); } };
    const reed = (bx, by, h, n) => { for (let i = 0; i < n; i++) { const a = rr(-.5, .5), l = h * rr(.55, 1), tx = bx + Math.sin(a) * l + rr(10, 60), ty = by - Math.cos(a) * l; x.brush([[bx + rr(-22, 22), by], [bx + Math.sin(a) * l * .45, by - l * .55], [tx, ty]], rr(4, 7), 1, rr(.5, .9), .15); if (rnd() < .4) for (let k = 0; k < 16; k++) { x.strokeStyle = `rgba(30,30,34,${rr(.25, .6)})`; x.lineWidth = 1.2; x.beginPath(); x.moveTo(tx - k * 1.5, ty + k * 3); x.lineTo(tx + rr(4, 16), ty + k * 3 - rr(2, 12)); x.stroke(); } } };
    reed(170, 480, 300, 13); rock(330, 490, 170, 190); rock(560, 495, 120, 110); reed(690, 486, 230, 10); rock(830, 496, 90, 80); reed(930, 490, 180, 8);
  });
  /* 정자: 바위 위 기와지붕 */
  const pavilion = paper(640, 640, x => {
    x.shape([[60, 640], [95, 560], [200, 520], [330, 508], [470, 520], [560, 570], [600, 640]], 'rgba(228,221,205,1)'); x.wash(420, 640, 260, .5, .55); x.brush([[60, 636], [95, 560], [200, 520], [330, 508], [470, 520], [560, 570], [600, 636]], 9, 6, .85, .35); for (let i = 0; i < 26; i++) { const a = rr(110, 560), b = rr(530, 600); x.brush([[a, b], [a + 8, b + 22], [a + 2, b + 46]], rr(4, 9), 2, rr(.2, .5), .5); }
    for (const a of [190, 265, 365, 440]) x.brush([[a, 512], [a, 322]], 11, 10, .88, .1); x.brush([[168, 490], [462, 490]], 9, 9, .85, .2); x.brush([[172, 456], [458, 456]], 5, 5, .7, .2); for (let a = 200; a < 440; a += 22) x.brush([[a, 456], [a, 490]], 3, 3, .6, 0);
    x.shape([[90, 322], [190, 262, 240, 190], [315, 168], [390, 190], [440, 262, 540, 322], [430, 306, 315, 306], [200, 306, 90, 322]], 'rgba(70,72,80,.92)'); for (let i = -9; i <= 9; i++) { const u = i / 9; x.brush([[315 + u * 74, 190 - (1 - Math.abs(u)) * 14], [315 + u * 130, 258], [315 + u * 205, 312 - Math.abs(u) * -6]], 4, 6, .85, .15); } x.brush([[72, 330], [190, 312], [315, 308], [440, 312], [558, 330]], 10, 10, .95, .1); x.brush([[238, 190], [315, 166], [392, 190]], 13, 11, .95, .1); x.brush([[315, 168], [315, 140]], 12, 6, .95, 0);
    for (let i = 0; i < 60; i++) { const a = -Math.PI * rnd(), l = rr(30, 74); x.strokeStyle = `rgba(24,27,30,${rr(.3, .8)})`; x.lineWidth = 1.5; x.beginPath(); x.moveTo(545, 520); x.lineTo(545 + Math.cos(a) * l, 520 + Math.sin(a) * l * .8); x.stroke(); }
  });
  /* 학: 나는 몸(목을 뻗고 다리를 뒤로), 날개 한 짝, 물가에 선 학 */
  const body = paper(1024, 256, x => {
    for (const d of [0, 9]) x.brush([[330, 150 + d], [180, 158 + d * 1.3], [30, 152 + d * 1.6]], 6, 4, .85, .1); x.shape([[300, 128], [400, 92, 520, 96], [610, 100, 668, 118], [600, 168, 500, 172], [380, 178, 300, 150]], LINEN, SUMI, 4); x.brush([[330, 126], [285, 134], [236, 146]], 26, 8, .92, .35); x.brush([[330, 140], [290, 152], [250, 164]], 18, 5, .85, .4);
    x.brush([[640, 126], [720, 128], [800, 112], [872, 104]], 27, 15, .9, .04); x.shape([[856, 92], [884, 84, 906, 98], [912, 106], [900, 116, 868, 116]], LINEN, SUMI, 3); x.shape([[868, 94], [886, 84, 902, 95], [888, 98, 868, 98]], CROWN); x.shape([[906, 98], [1000, 112], [906, 110]], 'rgba(60,58,52,.95)'); x.fillStyle = SUMI; x.beginPath(); x.arc(893, 102, 3.4, 0, TAU); x.fill(); x.wash(500, 168, 110, .22, .3);
  });
  const wing = paper(768, 1024, x => {      // 아래가 어깨, 위가 날개 끝. 왼쪽이 꼬리 쪽. 안쪽 깃은 검고 바깥 깃은 희다
    const arm = u => [600 - 150 * u * u + 60 * Math.sin(u * 2.6), 985 - 800 * u];
    for (let i = 0; i < 19; i++) { const u = i / 18, [bx, by] = arm(u), l = 395 - 120 * u - 60 * Math.sin(u * 3.1), a = Math.PI * (.97 + .42 * u * u + .06 * u), dark = u < .42, tx = bx + Math.cos(a) * l, ty = by + Math.sin(a) * l, nx = Math.sin(a) * 34, ny = -Math.cos(a) * 34; x.shape([[bx, by - 34], [(bx + tx) / 2 + nx * 1.1, (by + ty) / 2 + ny * 1.1, tx, ty], [(bx + tx) / 2 - nx, (by + ty) / 2 - ny, bx, by + 38]], dark ? 'rgba(33,34,41,.96)' : LINEN, dark ? 'rgba(18,18,24,1)' : 'rgba(52,53,60,.85)', 3.5); if (!dark) x.brush([[bx, by], [(bx + tx) / 2, (by + ty) / 2], [tx, ty]], 3, 1.5, .4, .2); else x.brush([[bx, by], [(bx + tx) / 2, (by + ty) / 2]], 4, 2, .5, .2); }
    const F = [], B = []; for (let k = 0; k <= 12; k++) { const u = k / 12, [a, b] = arm(u), w = 150 * (1 - u * .72); F.push([a + 26 * (1 - u * .6), b]); B.unshift([a - w, b + 8]); } x.shape([...F, ...B], LINEN); x.brush(F, 7, 4, .9, .1);
    for (let row = 0; row < 3; row++) for (let k = 0; k < 15; k++) { const u = (k + .5 * (row & 1)) / 15, [a, b] = arm(u), w = 150 * (1 - u * .72); x.strokeStyle = `rgba(60,62,70,${.5 - row * .1})`; x.lineWidth = 2.4; x.beginPath(); x.arc(a - w * (.9 - row * .32) + 16, b, 19, 2.1, 4.2); x.stroke(); }
  });
  const standing = paper(512, 768, x => {
    x.brush([[262, 470], [256, 600], [262, 742]], 8, 6, .9, .05); x.brush([[290, 470], [318, 560], [286, 600]], 8, 5, .9, .05); for (const d of [-26, 0, 24]) x.brush([[262, 742], [262 + d, 756]], 5, 2, .9, 0);
    x.shape([[350, 330], [300, 300, 230, 330], [160, 370, 112, 452], [170, 500, 260, 486], [340, 466, 372, 400], [380, 350, 350, 330]], LINEN, SUMI, 4); for (let i = 0; i < 7; i++) x.brush([[226 - i * 8, 400 + i * 9], [150 - i * 5, 452 + i * 8], [84 + i * 4, 520 + i * 3]], 17, 4, .92, .35); for (let i = 0; i < 20; i++) { x.strokeStyle = 'rgba(60,62,70,.42)'; x.lineWidth = 2; x.beginPath(); x.arc(rr(210, 340), rr(340, 450), rr(12, 22), 1.6, 3.5); x.stroke(); }
    x.brush([[356, 356], [404, 300], [372, 226], [350, 160], [384, 108]], 34, 16, .9, .04); x.shape([[368, 92], [392, 74, 416, 90], [424, 102], [410, 116, 376, 114]], LINEN, SUMI, 3); x.shape([[376, 88], [394, 72, 414, 88], [398, 92, 376, 94]], CROWN); x.shape([[420, 94], [500, 122], [416, 108]], 'rgba(60,58,52,.95)'); x.fillStyle = SUMI; x.beginPath(); x.arc(404, 98, 3.4, 0, TAU); x.fill();
  });
  /* 그림을 종이에 얹는다: 차례(uK)가 오면 먹이 얼룩지며 피어난다. uSoft 로 내용 장에서 옅어짐 */
  const put = (tex, w, h, k, order, x, y, z, o = {}) => {
    const g = new PlaneGeometry(w, h, 1, o.seg || 1); g.translate(0, o.mid ? 0 : h / 2, 0); const m = new Mesh(g, new ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, side: DoubleSide, uniforms: { uW: U.uW, uG: U.uG, uSoft: U.uSoft, uT: U.uT, uP: { value: tex }, uK: { value: k }, uA: { value: 1 }, uF: { value: 0 }, uB: { value: 0 }, uTone: { value: o.tone || 1 }, uSway: { value: o.sway || 0 } },
      vertexShader: o.wing ? `varying vec2 vU; uniform float uF, uB; void main(){ vU = uv; float s = uv.y * ${h.toFixed(3)}, a1 = uF, a2 = uF + uB, h1 = ${(h * .42).toFixed(3)}; vec2 e = s < h1 ? s * vec2(sin(a1), cos(a1)) : h1 * vec2(sin(a1), cos(a1)) + (s - h1) * vec2(sin(a2), cos(a2)); gl_Position = projectionMatrix * modelViewMatrix * vec4(position.x - s * s * .1, e.x, e.y * ${o.wing.toFixed(1)}, 1.); }` : 'varying vec2 vU; uniform float uSway, uT; void main(){ vU = uv; vec3 p = position; p.x += uSway * uv.y * uv.y * sin(uT * .7 + p.x); gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }',
      fragmentShader: 'uniform sampler2D uP, uW; uniform float uG, uK, uSoft, uA, uTone; varying vec2 vU; void main(){ vec4 c = texture2D(uP, vU); float b = texture2D(uW, vU * .7 + uK * .31).g, a = clamp((uG - uK) / .15, 0., 1.); c.rgb /= max(c.a, .001); gl_FragColor = vec4(c.rgb, c.a * smoothstep(0., .25, a * 1.25 - b) * mix(.55, 1., smoothstep(.55, 1., uSoft)) * uA * uTone); }' }));
    m.material.premultipliedAlpha = false; m.position.set(x, y, z); m.renderOrder = order; m.frustumCulled = false; if (o.add !== false) scene.add(m); return m;
  };
  /* 구름바다: 산과 산 사이를 종이빛 구름이 흐르고, 가장자리에 옅은 먹선이 돈다 */
  for (let k = 1; k < LAYERS; k++) {
    const g = new PlaneGeometry(190, 5.6), m = new Mesh(g, new ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, uniforms: { uW: U.uW, uG: U.uG, uT: U.uT, uSoft: U.uSoft, uK: { value: k } }, vertexShader: 'varying vec2 vU, vP; void main(){ vU = uv; vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform sampler2D uW; uniform float uG, uT, uK, uSoft; varying vec2 vU, vP; void main(){ float t = uT * (.006 + .0012 * uK) * (mod(uK, 2.) < .5 ? 1. : -1.); vec2 p = vec2(vP.x * .021 + t * 1.4 + uK * .37, vP.y * .055 + uK * .21); float n = texture2D(uW, p).g * .6 + texture2D(uW, p * vec2(2.3, 2.1) + t).g * .28 + texture2D(uW, p * 5.1 - t).g * .12; float e = smoothstep(0., .42, vU.y) * smoothstep(1., .5, vU.y), d = n * e; float a = smoothstep(.34, .52, d), line = smoothstep(.335, .37, d) * smoothstep(.44, .385, d) * smoothstep(.45, .8, vU.y); vec3 c = mix(vec3(.957, .939, .897), vec3(.16, .165, .19), line * .7); gl_FragColor = vec4(c, max(a * .9, line * .6) * clamp(uG - uK + 1., 0., 1.) * mix(.7, 1., uSoft)); }` }));
    m.position.set(50, [0, 4.1, 3.2, 3.6, 2.2, 1.9, .95][k], -18 + k * 3 - 1.4); m.renderOrder = k * 2 - .2; m.frustumCulled = false; scene.add(m);
  }
  /* 시냇가: 산에서 내려온 물이 굽이쳐 앞으로 흐른다. 물길은 빈 종이로 두고 흐르는 결만 그리며, 기슭은 마른 붓으로 */
  const CELL = 26, mouth = (c, z) => c * CELL + 9 + 2.6 * Math.sin(z * .42 + c * 1.9) + z * .22;
  const brook = new Mesh(new PlaneGeometry(190, 15, 1, 1), new ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, uniforms: { uW: U.uW, uG: U.uG, uT: U.uT, uSoft: U.uSoft }, vertexShader: 'varying vec2 vP; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vP = w.xz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform sampler2D uW; uniform float uG, uT, uSoft; varying vec2 vP; void main(){ float z = vP.y, c = floor((vP.x + 4.) / ${CELL}.), x0 = c * ${CELL}. + 9. + 2.6 * sin(z * .42 + c * 1.9) + z * .22, u = vP.x - x0, w = 1.1 + .16 * (z + 6.), q = abs(u) - w; vec3 n = texture2D(uW, vP * .07).rgb, m = texture2D(uW, vP * vec2(.35, .09)).rgb; q += (n.g - .5) * 1.1;
      float ext = 7.4 + 3. * (n.g - .5) - .25 * z, land = smoothstep(0., .12, q) * smoothstep(ext, ext - 1.6, abs(u)) * smoothstep(-6.8, -5., z + n.g); float edge = smoothstep(.0, .06, q) * smoothstep(.34, .05, q), shore = smoothstep(ext - 1.9, ext - .9, abs(u)) * land;
      float flow = texture2D(uW, vec2(u * .34 / w, z * .045 - uT * .035 + c * .3)).b * .5 + texture2D(uW, vec2(u * .6 / w + .4, z * .07 - uT * .055)).b * .5, ln = smoothstep(.60, .72, flow) * smoothstep(-.05, -.5, q) * step(-90., -abs(u));
      float ink = edge * .75 + land * (.06 + .34 * smoothstep(.5, .8, m.b) * (.4 + n.g) + .22 * exp(-max(q, 0.) * 1.3)) + shore * .25 + ln * .34 * smoothstep(-6.5, -4., z); float a = clamp((uG - 1.2) / .3, 0., 1.), rv = smoothstep(0., .3, a * 1.3 - n.g);
      vec3 col = mix(vec3(.930, .908, .858), vec3(.1, .105, .125), clamp(ink, 0., .9)); gl_FragColor = vec4(col, max(land * .96, clamp(ink, 0., 1.)) * rv * mix(.45, 1., smoothstep(.55, 1., uSoft)) * smoothstep(7.5, 5., z)); }` }));
  brook.rotation.x = -Math.PI / 2; brook.position.set(50, .02, 0); brook.renderOrder = 16; brook.frustumCulled = false; scene.add(brook);
  const pines = []; for (let c = -1; c < 5; c++) { const flip = m => { m.scale.x = -1; return m; }, at = (dx, z) => mouth(c, z) + dx;
    put(pavilion, 3.6, 3.6, 4.1, 17, at(-5.4, -4.4), 0, -4.4); put(rocks, 5.6, 2.8, 1.7, 18, at(3.9, -1.5), -.1, -1.5, { sway: .05 }); const pn = put(pine, 7.6, 7.6, 2.6, 19, at(6.4, -.6), -.12, -.6, { sway: .07 }); pines.push(pn); if (c & 1) flip(pn); flip(put(rocks, 5, 2.5, 2.1, 20, at(-4.1, 1.2), -.1, 1.2, { sway: .05 }));
    put(standing, 1.25, 1.88, 3.1, 21, at(-2.7, .6), 0, .6); flip(put(standing, 1.1, 1.65, 3.5, 21, at(1.7, -.9), 0, -.9)); put(rocks, 6.4, 3.2, 1.9, 24, at(4.4, 3.4), -.3, 3.4, { sway: .07 }); }
  /* 나는 학 다섯: 비껴 날며 천천히 날개를 친다 */
  const birds = new Group(); for (let k = 0; k < 5; k++) { const q = new Group(), s = [1, .84, .9, .7, .62][k], far = put(wing, 1.5, 2, 2, 31, -.28, .05, -.05, { wing: -1, seg: 10, add: false }), b = put(body, 3.3, .825, 2, 32, 0, 0, 0, { mid: 1, add: false }), near = put(wing, 1.5, 2, 2, 33, -.28, .05, .05, { wing: 1, seg: 10, add: false }); q.add(far, b, near); q.scale.setScalar(s); q.userData = { far, near, b, ph: k * 1.3 }; birds.add(q); } scene.add(birds);
  /* 오프닝: 빈 종이에 먹 한 방울이 떨어져 번진다. 먹이 화면 끝까지 퍼지고, 가운데부터 옅어지며 산수가 드러난다. uI 흐른 정도(0~1) */
  const IN = { uW: U.uW, uI: { value: 1 } }, drop = new Mesh(new PlaneGeometry(2, 2), new ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, uniforms: IN, vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: `uniform sampler2D uW; uniform float uI; varying vec2 vU; float rise(float a, float b){ float t = clamp((uI - a) / (b - a), 0., 1.); return t * t * (3. - 2. * t); }
      void main(){ vec2 p = (vU - vec2(.5, .52)) * vec2(1.7778, 1.); float r = length(p); vec2 e = p / max(r, .001); float fib = texture2D(uW, p * .9).r;
        float big = texture2D(uW, p * .33 + .2).g - .5, mid = texture2D(uW, p * 1.1 + .6).g - .5, fine = texture2D(uW, p * 3.4).g - .5, vein = texture2D(uW, vec2(atan(e.y, e.x) * .95, r * .22 + .3)).g - .5;
        float n = big * .55 + mid * .22 + fine * .09 + vein * .24, m = big * .9 + mid * .5 + fine * .16;
        /* 방울이 닿아 둥글게 맺힘 → 잠시 머묾 → 결을 따라 퍼져 나감 */
        float R = .020 * rise(.02, .07) + .085 * rise(.07, .30) + .22 * rise(.22, .50) + 1.9 * pow(rise(.36, .98), 1.5), f = R * (1. + n * (.25 + .75 * rise(.10, .5))) - r;
        float q = mix(.004, .05, rise(.2, .7)), ink = smoothstep(0., q, f), halo = smoothstep(-.09 - .10 * rise(.3, .8), 0., f) * (.16 + .5 * (n + .2)) * (1. - ink), rim = exp(-abs(f) / (.008 + .02 * rise(.3, .8))) * .25;
        float R2 = 2.1 * pow(rise(.46, 1.), 1.25), g = R2 * (1. + m * .9) - r, open = smoothstep(-.03, .62, g);
        float tone = clamp(ink * (.97 - .10 * fib - .16 * mid) + rim * ink, 0., 1.); vec3 paper = vec3(.945, .925, .878) * (.955 + .07 * texture2D(uW, vU * vec2(1.7, .95)).r), black = vec3(.085, .09, .11) + .05 * (mid + .3);
        float wet = clamp(halo, 0., .6); vec3 c = mix(mix(paper, black, wet), black, tone); float a = mix(1., (1. - open) * (1. - .55 * open), ink); gl_FragColor = vec4(c, a * (1. - rise(.94, 1.))); }` })); drop.renderOrder = 99; drop.frustumCulled = false; drop.visible = false; scene.add(drop);
  const V3 = new Vector3(); let res = 0;
  function size() { const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = k; R.setSize(Math.round(W * k), Math.round(H * k), false); }
  addEventListener('deck-quality', () => { size(); if (window.deckHold) again(); }); addEventListener('deck-hold', () => again());

  /* 장 i 의 장면: 두루마리의 어디를(x) 어떤 구도로 보나, 몇 겹까지 그려졌나(g), 먹의 짙기(soft), 해(sun) */
  /* 반쯤 그려진 채 멈추지 않게: 그려지는 도중(k ~ k+w)에 걸리면 다 그려진 데까지 민다 */
  const whole = g => { for (const [k, w] of [[1.2, .3], [1.7, .15], [1.9, .15], [2.1, .15], [2.6, .15], [3.1, .15], [3.5, .15], [4.1, .15]]) if (g > k && g < k + w) return k + w; return g; };
  function seat(i, N, wide) {
    const u = N > 1 ? i / (N - 1) : 1, last = N > 1 && i === N - 1, s = last ? LAST : SHOTS[i % SHOTS.length], full = wide || last;
    return { x: XA + (XB - XA) * (N > 1 ? u : .5), a: s.a, r: s.r * (full ? 1 : 1.06), y: s.y, ty: s.ty + (full ? 0 : 2.6), soft: full ? 1 : .6, g: whole(3.3 + (LAYERS - 3.3) * u + (last ? 1 : 0)), sun: last || N === 1 ? 1 : 0 };
  }
  const C = seat(0, 16, 1); let T = 0, now = -1, last = performance.now(), tw = null;
  function place() { const a = C.a * Math.PI / 180; cam.position.set(C.x + Math.sin(a) * C.r, C.y, DEEP + Math.cos(a) * C.r); cam.lookAt(C.x, C.ty, DEEP); cam.updateMatrixWorld(); }
  function paint() {
    if (!ready) return; size();
    if (window.deckLayer === 'key') { R.setClearColor(0, 1); R.clear(); R.setClearColor(PAPER, 1); return; }      /* 따로 떼어 낼 빛 층이 없다 */
    U.uG.value = C.g; U.uSoft.value = C.soft; U.uT.value = T; SU.uA.value = C.sun * .9; sun.position.set(C.x + 9, 6.5 + C.sun * 4.2, -21);
    boat.position.set(C.x - 5 + Math.sin(T * .05) * 1.5, .1 + Math.sin(T * .7) * .03, -5); boat.material.uniforms.uA.value = clamp(C.g - 3.5) * C.soft;
    birds.children.forEach((q, k) => {      /* 떼 지어 화면을 가로지르고, 지나가면 다시 왼쪽에서 들어온다 */
      const d = q.userData, span = 46, u = ((T * .62 + 29 + [0, -3.1, -3.6, -6.4, -7.4][k]) % span + span) % span - span / 2, t = T * 1.5 + d.ph, f = Math.sin(t), rest = .5 + .5 * Math.sin(T * .23 + d.ph);
      q.position.set(C.x + u, 9.4 + [0, 1.5, -1.2, 2.3, -.3][k] + Math.sin(T * .2 + k) * .5 + u * .05, -6 - k); q.rotation.set(-.62, .5, .07 + .03 * Math.sin(T * .3 + k), 'ZYX');
      const a = .3 + .5 * f * (.45 + .55 * rest), b = -.2 - .42 * Math.cos(t) * (.45 + .55 * rest); for (const w of [d.far, d.near]) { w.material.uniforms.uF.value = a; w.material.uniforms.uB.value = b; } q.position.y -= f * .09; const al = clamp(1 - (Math.abs(u) - 17) / 5); for (const w of [d.far, d.near, d.b]) w.material.uniforms.uA.value = al; });
    /* 가까이 선 소나무는 화면 가장자리에 있을 때만 짙게: 가운데를 가로막지 않는다 */
    for (const m of pines) { const v = V3.set(m.position.x, 3, m.position.z).applyMatrix4(cam.matrixWorldInverse), d = -v.z, n = Math.abs(v.x / (d * .476)), e = clamp((n - .42) / .3), k = clamp((d - 15) / 7); m.material.uniforms.uA.value = d < 3 ? 0 : Math.max(k, e * e * (3 - 2 * e)); }
    R.render(scene, cam);
  }
  function render(t) { const dt = clamp((t - last) / 1000, 0, .05); last = t; T += RM ? 0 : dt; if (!window.deckLayer) place(); if (!window.deckSkip) paint(); }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(t) { requestAnimationFrame(loop); if (document.hidden || window.deckHold) { last = t; return; } render(t); }
  window.inkWorld = {
    go(i, N, { wide, instant } = {}) {
      const to = seat(i, N, wide), far = now >= 0 && Math.abs(to.x - C.x) > 22 && !(N > 1 && i === N - 1); now = i;
      if (tw) { tw.kill(); tw = null; } if (window.gsap) gsap.killTweensOf(C);
      if (!window.gsap || instant || RM) { Object.assign(C, to); cv.style.opacity = ready ? 1 : 0; if (window.deckHold) again(); return; }
      /* 멀리 건너뛸 때는 휙 지나가지 않고 부드럽게 바뀐다 */
      if (far) { cv.style.transition = 'none'; tw = gsap.timeline().to(cv, { opacity: 0, duration: .4, ease: 'sine.inOut' }).add(() => Object.assign(C, to)).to(cv, { opacity: 1, duration: .7, ease: 'sine.inOut' }); return; }
      /* 카메라가 새 구도로 옮겨 가는 동안 먹이 짙어지거나 옅어지고, 도착할 즈음 다음 산이 번져 나온다. 해는 맨 나중에 */
      const { g, sun: su, ...view } = to;
      gsap.to(C, { ...view, duration: 2.4, ease: 'sine.inOut', overwrite: true }); gsap.to(C, { g, duration: g < C.g ? 1 : 2.6, ease: 'sine.out', delay: g < C.g ? 0 : .6 }); gsap.to(C, { sun: su, duration: su ? 2.4 : .6, ease: 'power2.out', delay: su ? 1.6 : 0 });
    },
    /* 처음 열 때: 먹 한 방울이 번져 화면이 열린다. 카메라는 그동안 천천히 다가간다 */
    enter(dur) { if (!window.gsap || RM) return null; const r = C.r; C.r = r + 7; IN.uI.value = 0; drop.visible = true; gsap.to(C, { r, duration: dur * 1.25, ease: 'sine.inOut' }); return gsap.to(IN.uI, { value: 1, duration: dur, ease: 'none', onComplete() { drop.visible = false; } }); },
    drop(v) { IN.uI.value = v; drop.visible = v < 1; },      /* 점검용: 오프닝의 한 순간 */
    get at() { return { i: now, cam: [C.x, C.a, C.r, C.y], painted: C.g, soft: C.soft, sun: C.sun, ready }; },
  };
  place(); requestAnimationFrame(loop);
})();
