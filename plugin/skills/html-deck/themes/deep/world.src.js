/* 심해 탐험(3D) — three.js r170(MIT). 묶는 법: scripts/build_three.sh · 그림 소재(assets.js) 만드는 법: 저장소 tools/deep
   진행도 p = 0→1 이 깊이다: 햇살 드는 산호초 → 절벽을 따라 내려감 → 고래가 지나는 어스름 → 해파리 → 스스로 빛나는 심해 정원(마지막 장)
   - 땅: 계단처럼 깊어지는 바다 절벽(높이 함수 ht). 바위 결과 잔모래는 세 방향에서 입힌다. 깊은 곳에서는 빛나는 산호의 빛이 둘레 바위에 물든다
   - 산호: 여덟 가지 모양을 셈으로 만들어 수천 포기를 심고, 카메라 둘레만 그린다. 얕은 곳은 햇빛과 물빛, 깊은 곳은 스스로 낸 빛
   - 물: 깊이에 따라 붉은빛부터 사라지고 멀수록 푸르게 잠긴다. 빛줄기는 공간을 따라가며 쌓아(1/4 크기) 바위에 가려진다
   - 잠수정: 늘 카메라보다 조금 앞서 내려가며 길을 비춘다
   - 카메라: 미리 고르게 다듬은 길(LINE) 위로만 다닌다. 커서에 밀리지 않고, 장에 닿으면 완전히 멈춘다
   - 커서: 물고기 떼가 비켜 가고, 떠다니는 알갱이가 빛난다 */
import {
  WebGLRenderer, WebGLRenderTarget, Scene, PerspectiveCamera, Mesh, PlaneGeometry, SphereGeometry, ShaderMaterial, BufferGeometry, BufferAttribute, InstancedBufferGeometry, InstancedBufferAttribute, Points, Group,
  DepthTexture, AdditiveBlending, DoubleSide, BackSide, Vector2, Vector3, Matrix4, HalfFloatType, UnsignedIntType, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping,
} from 'three';
import { picture } from '../../engine/baked3d.js';

(function () {
  const cv = document.getElementById('dp3d'), AS = window.DEEP_ASSETS;
  if (!cv) return;
  if (!AS || document.documentElement.classList.contains('flat') || new URLSearchParams(location.search).has('flat')) { cv.style.display = 'none'; return; }
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); }
  catch (e) { console.warn('WebGL 없음 — 평면 배경', e); cv.style.display = 'none'; return; }
  const W = 1920, H = 1080, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, PI = Math.PI;
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), mix = (a, b, k) => a + (b - a) * k, ss = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, rr = (a, b) => a + rnd() * (b - a);
  R.setPixelRatio(1); R.autoClear = false;

  /* ---------- 바다 밑 땅 ---------- */
  const h2 = (x, y) => { let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0; n = Math.imul(n ^ n >>> 13, 1274126177); return ((n ^ n >>> 16) >>> 0) / 4294967296; };
  const vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y); let u = x - i, v = y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); return mix(mix(h2(i, j), h2(i + 1, j), u), mix(h2(i, j + 1), h2(i + 1, j + 1), u), v); };
  const ridge = (x, y) => { let s = 0, a = .55, f = 1; for (let o = 0; o < 4; o++) { s += a * (1 - Math.abs(2 * vn(x * f + o * 17, y * f - o * 9) - 1)); a *= .48; f *= 2.1; } return s; };
  const END = -430, deepAt = z => clamp(-z / -END), floorY = z => { const t = deepAt(z); return -15 - 150 * (t + .022 * Math.sin(t * PI * 10)); };
  const SPIRE = [[24, -46, 17, 7], [-34, -118, 30, 9], [30, -150, 26, 8], [-26, -236, 30, 10], [34, -262, 34, 9], [-44, -345, 30, 11], [40, -388, 30, 10], [-20, -452, 24, 12], [14, -474, 30, 9]];      /* 솟은 바위: x, z, 높이, 폭 */
  function ht(x, z) {
    const g = ss(-330, -400, z), w = x + 16 * (vn(z * .021, 3.3) - .5) + 7 * (vn(z * .07, 9.1) - .5), R_ = 40 * ss(10, 52, w) * (1 - .45 * g), L = -44 * ss(-8, -46, w) * (1 - g) + 20 * g * ss(-34, -80, x);
    let y = floorY(z) + R_ + L + 11 * (ridge(x * .03, z * .03) - .62) * (1 - .5 * g) + 2.6 * (ridge(x * .13 + 5, z * .13) - .6) + .5 * (vn(x * .6, z * .6) - .5);
    for (const s of SPIRE) { const d = Math.hypot(x - s[0], (z - s[1]) * 1.1) / s[3]; if (d < 3) y += s[2] * Math.exp(-d * d * 1.4) * (.75 + .5 * ridge(x * .16, z * .16)); }
    return y;
  }

  /* ---------- 카메라가 다닐 길: 자리(x, 바닥에서 높이, z)와 바라보는 쪽(좌우·위아래 도) ---------- */
  const KEY = [
    [-1, 6, 24, 20, 3], [-3, 5.5, -16, 30, -7], [-8, 8, -58, 10, -14], [-13, 13, -104, -20, -2], [-12, 15, -146, -24, 1], [-9, 13, -192, 6, -9],
    [-9, 12, -244, 22, 5], [-7, 11, -294, -12, 2], [-4, 11, -334, 12, -11], [-2, 13, -364, -4, -12], [0, 20, -372, 0, -17],
  ], LN = 900;
  const blur = (X, w) => { const G = []; let t = 0; for (let k = -3 * w; k <= 3 * w; k++) { const g = Math.exp(-k * k / (2 * w * w)); G.push(g); t += g; } return X.map((_, i) => { let v = 0; for (let k = 0; k < G.length; k++) v += G[k] * X[clamp(i + k - 3 * w, 0, X.length - 1)]; return v / t; }); };
  const cr = (a, b, c, d, t) => .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);
  /* 땅보다 늘 gap 만큼 높은 매끄러운 높이. 부딪힐 때마다 밀어 올리면 덜컥거리므로 미리 구한다 */
  function above(P, y, gap, w) {
    const need = P.map(p => { let h = -1e9; for (let d = 0; d <= 6; d += 3) for (let a = 0; a < 8; a++) h = Math.max(h, ht(p[0] + d * Math.cos(a * .785), p[1] + d * Math.sin(a * .785))); return h + gap; }); let o; y = y.map((v, i) => Math.max(v, need[i]));
    for (let r = 0; r < 40; r++) { o = blur(y, w); let bad = 0; o.forEach((v, i) => { const d = need[i] - v; if (d > 0) { bad = Math.max(bad, d); for (let k = -w; k <= w; k++) { const m = clamp(i + k, 0, y.length - 1); y[m] = Math.max(y[m], o[m] + d * 1.1); } } }); if (bad < .05) break; } return o;
  }
  const LINE = (() => {
    const A = [], n = KEY.length - 1; for (let i = 0; i <= LN; i++) { const f = i / LN * n, k = Math.min(n - 1, Math.floor(f)), t = f - k, q = m => KEY[clamp(m, 0, n)]; A.push([0, 1, 2, 3, 4].map(g => cr(q(k - 1)[g], q(k)[g], q(k + 1)[g], q(k + 2)[g], t))); }
    [0, 1, 2, 3, 4].forEach(g => blur(A.map(v => v[g]), 22).forEach((v, i) => { A[i][g] = v; })); const y = above(A.map(v => [v[0], v[2]]), blur(A.map(v => Math.min(-3.5, floorY(v[2]) + v[1])), 20), 4.5, 22); A.forEach((v, i) => { v[1] = y[i]; }); return A;
  })();
  /* 잠수정의 길: 카메라보다 앞서, 화면 오른쪽 */
  const SUB = (() => { const P = LINE.map((v, i) => { const q = LINE[Math.min(LN, i + 26)], t = i / LN, a = (v[3] + 12 + 5 * Math.sin(t * 17)) * PI / 180, d = 27 + 7 * Math.sin(t * 11 + 1) + 8 * ss(.86, 1, t); return [v[0] + Math.sin(a) * d, v[2] - Math.cos(a) * d, mix(v[1], q[1], .6) + Math.tan(v[4] * PI / 180) * d * .8 + .6 + 2.2 * Math.sin(t * 14)]; }); const x = blur(P.map(p => p[0]), 16), z = blur(P.map(p => p[1]), 16), y = above(x.map((v, i) => [v, z[i]]), blur(P.map(p => p[2]), 16), 2.6, 18); return x.map((v, i) => [v, Math.min(y[i], -2.6), z[i]]); })();

  /* ---------- 모두가 함께 쓰는 물 ---------- */
  let left = 4; const some = () => { if (--left === 0) { cv.style.opacity = 1; if (window.deckHold) again(); } };
  cv.style.opacity = 0; cv.style.transition = 'opacity .8s';
  const tile = { wrapS: RepeatWrapping, wrapT: RepeatWrapping, generateMipmaps: true, minFilter: LinearMipmapLinearFilter, anisotropy: 4 };
  const U = { uT: { value: 0 }, uCa: { value: picture(AS.caustic, some, tile) }, uRo: { value: picture(AS.rock, some, tile) }, uCo: { value: picture(AS.coral, some, tile) }, uFan: { value: picture(AS.fan, some, { generateMipmaps: true, minFilter: LinearMipmapLinearFilter }) },
    uLp: { value: new Vector3() }, uLd: { value: new Vector3(0, -.3, -1) }, uLa: { value: 1 }, uRay: { value: new Vector3(0, 0, -1) }, uPush: { value: 0 }, uG: { value: 0 } };
  const WATER = `
    uniform float uT, uLa, uG; uniform sampler2D uCa; uniform vec3 uLp, uLd;
    const vec3 SUN = vec3(.26, .93, .25);
    /* 그 깊이까지 내려온 햇빛: 붉은빛이 먼저 사라진다 */
    vec3 sunAt(float y){ float d = max(-y, 0.); return vec3(1.25, 1.18, 1.05) * exp(-d * vec3(.034, .0155, .0125)); }
    vec3 water(vec3 rd, float y){ float d = max(-y, 0.), u = clamp(rd.y * .5 + .5, 0., 1.); vec3 k = exp(-d * vec3(.040, .0195, .0135)); vec3 c = vec3(.055, .36, .50) * k * (.2 + 1.5 * u * u * u) ; c += vec3(.20, .55, .60) * k * pow(max(dot(rd, SUN), 0.), 7.) * .8; return c + vec3(.0012, .0052, .0125) * (.5 + u); }
    float caus(vec3 p){ vec2 q = p.xz - SUN.xz / SUN.y * p.y; float a = texture2D(uCa, q * .061 + vec2(uT * .011, uT * .007)).r, b = texture2D(uCa, q.yx * .053 - vec2(uT * .009, -uT * .012) + .37).r; return pow(min(a, b), 1.5) * 4.2; }
    /* 잠수정 앞등 */
    vec3 lamp(vec3 p, vec3 n){ vec3 v = p - uLp; float r = length(v); v /= r; float c = smoothstep(.80, .97, dot(v, uLd)); return vec3(1., .93, .78) * c * max(dot(n, -v) * .8 + .2, 0.) * 190. / (9. + r * r) * exp(-r * .035) * uLa; }
    vec3 shade(vec3 col, vec3 n, vec3 p, float ao){
      vec3 v = cameraPosition - p; float r = length(v); v /= r; vec3 s = sunAt(p.y); float l = max(dot(n, SUN), 0.);
      vec3 c = col * s * (l * (.42 + 1.25 * caus(p) * smoothstep(-105., -30., p.y)) * mix(.55, 1., ao) + (.30 + .24 * n.y) * ao * vec3(.55, .95, 1.1));
      float near = exp(-r * .055) * (.6 + .4 * smoothstep(-25., -70., p.y));      /* 카메라 가까이는 불빛을 비춘 듯 제 색이 산다 */
      c += col * near * 2.3 * (.35 + .65 * max(dot(n, v), 0.)) * ao * vec3(.70, .58, .50); c += col * lamp(p, n) * mix(.5, 1., ao);
      return c; }
    vec3 fog(vec3 c, vec3 p){ vec3 d = p - cameraPosition; float r = length(d); d /= r; vec3 k = exp(-r * vec3(.030, .0175, .0150) * mix(1., .8, smoothstep(-40., -130., p.y))); return c * k + water(d, cameraPosition.y) * (1. - k); }`;
  const PUSH = 'uniform vec3 uRay; uniform float uPush; vec3 shy(vec3 p, float rad){ vec3 v = p - cameraPosition; float t = max(dot(v, uRay), 0.); vec3 o = v - uRay * t; float d = length(o) + .001, k = exp(-d * d / (rad * rad * (.25 + t * .03))) * uPush; return p + o / d * k * rad * 1.3; }';
  const VP = 'gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.);';
  const mat = (vs, fs, o = {}) => new ShaderMaterial({ uniforms: U, vertexShader: vs, fragmentShader: fs, ...o });

  const scene = new Scene(), cam = new PerspectiveCamera(44, W / H, .3, 420), add = m => { m.frustumCulled = false; scene.add(m); return m; };
  const geo = (p, n, c, ix, more = {}) => { const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(p), 3)); if (n) g.setAttribute('normal', new BufferAttribute(new Float32Array(n), 3)); if (c) g.setAttribute('aC', new BufferAttribute(new Float32Array(c), 4)); for (const k in more) g.setAttribute(k, new BufferAttribute(new Float32Array(more[k][0]), more[k][1])); if (ix) g.setIndex(ix); if (!n && ix) g.computeVertexNormals(); return g; };

  /* 사방의 물. 위를 보면 해가 부서지는 수면 */
  const dome = add(new Mesh(new SphereGeometry(200, 48, 32), mat('varying vec3 vD; void main(){ vD = position; vec3 w = position + cameraPosition; ' + VP + ' }', WATER + `varying vec3 vD; void main(){ vec3 d = normalize(vD); gl_FragColor = vec4(water(d, cameraPosition.y), 1.); }`, { side: BackSide, depthWrite: false, depthTest: false }))); dome.renderOrder = -5;
  const face = add(new Mesh(new PlaneGeometry(700, 700), mat('varying vec3 vP; void main(){ vec3 w = vec3(position.x + cameraPosition.x, 0., position.y + cameraPosition.z); vP = w; ' + VP + ' }', WATER + `varying vec3 vP;
    void main(){ vec3 d = vP - cameraPosition; float r = length(d); d /= r; vec2 q = vP.xz; vec2 g = vec2(0.); for (int i = 0; i < 7; i++) { float f = .22 * pow(1.55, float(i)), a = float(i) * 2.4 + .5; vec2 k = vec2(cos(a), sin(a)); g += k * cos(dot(q, k) * f + uT * sqrt(f * 9.) * .6) * .085; } g += (texture2D(uCa, q * .03 + uT * .01).r - .3) * .16;
      vec3 n = normalize(vec3(g.x, 1., g.y)); float c = dot(d, n), win = smoothstep(.60, .74, c); vec3 sky = mix(vec3(.55, .95, 1.05), vec3(1.5, 1.6, 1.5), smoothstep(.7, 1., c)); vec3 rf = refract(d, -n, 1.33); float s = pow(max(dot(normalize(rf + 1e-4), normalize(vec3(.35, .9, .33))), 0.), 60.);
      vec3 col = mix(water(reflect(d, -n), -6.) * 1.15, sky + s * 9., win); gl_FragColor = vec4(fog(col, vP), 1.); }`, { side: DoubleSide })));

  /* ---------- 산호 여덟 가지(크기 1 안팎). aC: 바탕 빛(0 뿌리 → 1 끝) · 가려진 정도 · 흔들림 · 겉면 종류 ---------- */
  const shapes = (() => {
    const mk = () => { const p = [], n = [], c = [], ix = []; return { p, n, c, ix, get count() { return p.length / 3; }, v(a, b, d) { p.push(...a); n.push(...b); c.push(...d); }, get g() { return geo(p, n.length ? n : null, c, ix); } }; };
    const V = (x, y, z) => new Vector3(x, y, z);
    function tube(M, pts, rad, sides, attr, cap = true) {
      const o = M.count; let side = V(1, 0, 0); pts.forEach((q, i) => { const d = (pts[i + 1] || q).clone().sub(pts[i - 1] || q).normalize(); side.sub(d.clone().multiplyScalar(side.dot(d))).normalize(); const up = d.clone().cross(side); for (let s = 0; s < sides; s++) { const a = s / sides * 2 * PI, e = side.clone().multiplyScalar(Math.cos(a)).addScaledVector(up, Math.sin(a)), r = rad(i / (pts.length - 1)); M.v(q.clone().addScaledVector(e, r).toArray(), e.toArray(), attr(i / (pts.length - 1))); } });
      for (let i = 0; i < pts.length - 1; i++) for (let s = 0; s < sides; s++) { const a = o + i * sides + s, b = o + i * sides + (s + 1) % sides; M.ix.push(a, b, a + sides, b, b + sides, a + sides); }
      if (cap) { const q = pts[pts.length - 1], d = q.clone().sub(pts[pts.length - 2]).normalize(), t = M.count; M.v(q.clone().addScaledVector(d, rad(1) * .9).toArray(), d.toArray(), attr(1)); const b = o + (pts.length - 1) * sides; for (let s = 0; s < sides; s++) M.ix.push(b + s, b + (s + 1) % sides, t); }
    }
    const S = {};
    { /* 사슴뿔산호 */ const M = mk(); const grow = (q, d, r, l, k, t) => { const pts = [q.clone()], e = d.clone(); for (let i = 0; i < 3; i++) { e.add(V(rr(-.16, .16), rr(0, .2), rr(-.16, .16))).normalize(); pts.push(pts[i].clone().addScaledVector(e, l / 3)); } const t2 = t + (1 - t) * .42; tube(M, pts, u => r * (1 - .32 * u), k > 1 ? 6 : 5, u => [mix(t, k ? t2 : 1, u), clamp(.25 + mix(t, t2, u) * .95), 0, 0], k === 0); if (k) for (let i = 0, m = k > 2 ? 3 : 2; i < m; i++) { const a = rnd() * 2 * PI; grow(pts[3], e.clone().multiplyScalar(.8).add(V(Math.cos(a) * .75, .25, Math.sin(a) * .75)).normalize(), r * .7, l * .84, k - 1, t2); } };
      for (let i = 0; i < 5; i++) { const a = i / 5 * 2 * PI + rr(-.3, .3); grow(V(Math.cos(a) * .1, -.08, Math.sin(a) * .1), V(Math.cos(a) * .8, .9, Math.sin(a) * .8).normalize(), .052, .36, 3, 0); } S.horn = M.g; }
    { /* 뇌산호 */ const M = mk(), n = 28, m = 15; for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) { const a = i / n * 2 * PI, b = j / m * 1.75, r = .62 * (1 + .1 * Math.sin(a * 3 + 1) * Math.sin(b) + .06 * Math.sin(a * 5) * Math.sin(b)); M.p.push(Math.sin(b) * Math.cos(a) * r, Math.cos(b) * r * .74, Math.sin(b) * Math.sin(a) * r); M.c.push(.55, clamp(1.15 - b * .55), 0, 1); } for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i; M.ix.push(a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1); } S.brain = M.g; }
    { /* 탁자산호 */ const M = mk(), n = 44, m = 7, top = M.count; tube(M, [V(0, -.15, 0), V(.02, .12, 0), V(0, .36, .02)], u => .1 + .07 * u * u, 8, u => [.2, .3 + .2 * u, 0, 0], false);
      for (const f of [1, -1]) { const o = M.count; for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) { const a = i / n * 2 * PI, u = j / m, r = u * (.95 + .1 * Math.sin(a * 3 + 2) + .05 * Math.sin(a * 8) + .018 * Math.sin(a * 17) * u); M.v([Math.cos(a) * r, .36 + u * u * .16 + (f > 0 ? .05 * (1 - u * u) + .016 : 0), Math.sin(a) * r], [-.25 * u * Math.cos(a) * f, f, -.25 * u * Math.sin(a) * f], [f > 0 ? .35 + .65 * u ** 5 : .1, f > 0 ? .95 : .25 + .25 * u, 0, 0]); } for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const a = o + j * (n + 1) + i; M.ix.push(a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1); } } S.table = M.g; }
    { /* 대롱해면 */ const M = mk(); for (let i = 0; i < 7; i++) { const a = i * 2.4, d = .1 + .05 * i, l = rr(.5, 1.15) * (1 - i * .05), r = rr(.075, .115), b = V(Math.cos(a) * d, -.1, Math.sin(a) * d), e = V(Math.cos(a) * .22 + rr(-.1, .1), 1, Math.sin(a) * .22); const pts = [0, .25, .5, .75, 1].map(t => b.clone().addScaledVector(e, l * t).add(V(.03 * Math.sin(t * 5 + i), 0, .03 * Math.cos(t * 4 + i)))); tube(M, pts, u => r * (.72 + .5 * u - .12 * Math.sin(u * 9)), 10, u => [.15 + .8 * u ** 2, .35 + .65 * u, .15 * u, 0], false); tube(M, [4, 3, 2].map(k => pts[k]), u => r * (1.02 - .35 * u), 10, u => [.3 * (1 - u), .5 * (1 - u), .15, 0], false); } S.pipe = M.g; }
    { /* 부채산호: 얇은 판에 그림 */ const M = mk(), n = 8; for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) { const x = i / n - .5, y = j / n; M.v([x * 1.9, y * 1.75 - .08, .28 * x * x * 2 + .07 * Math.sin(y * 4)], [-.5 * x, 0, 1], [i / n, 1 - y, y * y * .7, 3]); } for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i; M.ix.push(a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1); } S.fan = M.g; }
    { /* 잎산호: 물결치는 겹잎 */ const M = mk(); for (let k = 0; k < 5; k++) { const o = M.count, n = 26, m = 5, a0 = k * 2.2, y0 = .02 + k * .11, R_ = .78 - k * .1; for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) { const u = j / m, a = a0 + (i / n - .5) * 4.2, r = .06 + R_ * u * (1 - .25 * Math.pow(Math.abs(i / n - .5) * 2, 4)); M.p.push(Math.cos(a) * r, y0 + .36 * u * u + .07 * u * u * Math.sin(a * 7 + k), Math.sin(a) * r); M.c.push(.2 + .8 * u ** 4, clamp(.25 + .8 * u), .05 * u, 0); } for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const a = o + j * (n + 1) + i; M.ix.push(a, a + n + 1, a + 1, a + 1, a + n + 1, a + n + 2); } } const g = M.g; S.leaf = g; }
    { /* 말미잘 */ const M = mk(); tube(M, [V(0, -.1, 0), V(0, .12, 0), V(0, .2, 0)], u => .24 + .06 * u, 10, u => [.1, .4, 0, 0]); for (let i = 0; i < 46; i++) { const r = Math.sqrt((i + .5) / 46) * .3, a = i * 2.4, l = rr(.36, .56), e = V(Math.cos(a) * r * 2.4, 1, Math.sin(a) * r * 2.4).normalize(), b = V(Math.cos(a) * r, .18, Math.sin(a) * r); tube(M, [0, .35, .7, 1].map(t => b.clone().addScaledVector(e, l * t).add(V(Math.cos(a) * t * t * .12, -t * t * .08, Math.sin(a) * t * t * .12))), u => .021 * (1 - .25 * u) + (u > .95 ? .012 : 0), 4, u => [u ** 3, .3 + .7 * u, u * 1.1, 2]); } S.anem = M.g; }
    { /* 채찍산호: 깊은 곳의 긴 줄기 */ const M = mk(); for (let i = 0; i < 6; i++) { const a = i * 1.9, l = rr(1.3, 2.5), pts = []; for (let k = 0; k <= 7; k++) { const t = k / 7; pts.push(V(Math.cos(a) * (.08 + .5 * t * t), l * t - .1, Math.sin(a) * (.08 + .5 * t * t))); } tube(M, pts, u => .018 + .008 * Math.sin(u * 40) + (u > .99 ? .035 : 0), 5, u => [u, .4 + .6 * u, u * u * 1.2, 2]); } S.whip = M.g; }
    return S;
  })();
  const PAL = { horn: [[.95, .55, .18], [.20, .42, .95], [.95, .36, .42], [.90, .80, .55]], brain: [[.42, .62, .20], [.70, .52, .22], [.30, .55, .45]], table: [[.58, .42, .62], [.72, .55, .30], [.28, .55, .60]], pipe: [[.95, .72, .10], [.72, .22, .80], [.95, .38, .12]], fan: [[.85, .14, .34], [.66, .20, .78], [.98, .50, .12]], leaf: [[.85, .45, .30], [.45, .60, .25], [.80, .40, .62]], anem: [[.98, .55, .62], [.55, .88, .55], [.80, .62, .98]], whip: [[.98, .48, .30], [.85, .85, .95], [.95, .30, .50]] };
  const GLOW = [[.10, .95, 1.], [1., .22, .68], [.28, 1., .48], [.48, .38, 1.], [1., .55, .16]];
  /* 심는다: 얕은 산호초는 빽빽하게, 가운데 절벽은 드문드문, 마지막 정원은 다시 빽빽하게 */
  const plants = {}, lights = []; for (const k in shapes) plants[k] = [];
  for (let i = 0; i < 34000; i++) {
    const z = rr(34, -500), x = rr(-70, 62) * (rnd() < .6 ? .55 : 1), t = deepAt(z), pa = vn(x * .09, z * .09), dens = Math.max((1 - ss(.14, .4, t)) * 1.7, ss(.72, .84, t) * .9, .2); if (rnd() > dens * ss(.25, .62, pa + .15)) continue;
    const y = ht(x, z), sl = Math.hypot(ht(x + .8, z) - y, ht(x, z + .8) - y) / .8; if (y > -3) continue; const li = LINE.reduce((m, v) => Math.min(m, Math.hypot(v[0] - x, v[2] - z, Math.min(0, v[1] - y - 3))), 99); if (li < 2.6) continue;
    const g = rnd(), deep = t > .5; let k = deep ? (g < .3 ? 'whip' : g < .5 ? 'anem' : g < .66 ? 'fan' : g < .82 ? 'pipe' : 'horn') : (g < .3 ? 'horn' : g < .42 ? 'brain' : g < .54 ? 'table' : g < .66 ? 'pipe' : g < .76 ? 'fan' : g < .88 ? 'leaf' : 'anem'); if (sl > 1.5 && (k === 'table' || k === 'brain')) k = 'fan'; if (plants[k].length > 1500) continue;
    const P = PAL[k][Math.floor(vn(x * .16 + 40, z * .16) * 2.99 * 1.0) % PAL[k].length], s = { horn: 1.9, brain: 1.7, table: 2.1, pipe: 1.5, fan: 1.6, leaf: 1.8, anem: 1.5, whip: 1.5 }[k] * (.45 + rnd() ** 2 * 1.1), lit = ss(.58, .8, t) * (rnd() < .62 ? 1 : .12), G = GLOW[Math.floor(vn(x * .07 + 9, z * .07 + 30) * 1.6 * GLOW.length) % GLOW.length], a = rnd() * 6.283, v = rr(.8, 1.15);
    plants[k].push([x, y - .05 * s, z, s, a, rnd(), P[0] * v, P[1] * v, P[2] * v, G[0] * lit, G[1] * lit, G[2] * lit]); if (lit > .5) lights.push([x, y + s * .6, z, s, ...G]);
  }
  const SWAY = `attribute vec4 iP; attribute vec2 iR; attribute vec3 iC, iE; attribute vec4 aC; varying vec3 vW, vN, vL, vC, vE; varying vec4 vA; ${PUSH} uniform float uT;
    void main(){ float c = cos(iR.x), s = sin(iR.x); mat3 m = mat3(c, 0., -s, 0., 1., 0., s, 0., c); vec3 p = position; float h = aC.z; p.xz += h * .16 * vec2(sin(uT * .9 + iP.x * .5 + iR.y * 6. + p.y * 2.), cos(uT * .7 + iP.z * .5 + iR.y * 9. + p.y * 2.)); vec3 w = m * p * iP.w + iP.xyz; w = mix(w, shy(w, 1.), h * .5); vW = w; vN = m * normal; vL = position; vA = aC; vC = iC; vE = iE * (.72 + .28 * sin(uT * .8 + iR.y * 30.)); ${VP} }`;
  const coral = mat(SWAY, WATER + `uniform sampler2D uCo, uFan; varying vec3 vW, vN, vL, vC, vE; varying vec4 vA;
    void main(){ vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n; vec3 col = vC, e = vE * uG; float ao = vA.y;
      if (vA.w > 2.5) { vec4 f = texture2D(uFan, vA.xy); if (f.r < .42) discard; ao = .45 + .55 * (1. - vA.y); col *= .55 + .7 * f.g; n = normalize(n + vec3(0., .25, 0.)); e *= .55 * f.g * f.g; }
      else { vec3 b = abs(normalize(vN)); vec2 q = b.y > .62 ? vL.xz : b.x > b.z ? vL.zy : vL.xy; float tip = vA.x;
        if (vA.w < .5) { float d = texture2D(uCo, q * 1.5).r; col = mix(col * .62, mix(col, vec3(1., .95, .85), .55), smoothstep(.6, 1., tip)) * (.66 + .55 * d); ao *= .7 + .3 * d; e *= pow(tip, 2.) * 1.1 + d * .28 * tip; }
        else if (vA.w < 1.5) { float d = texture2D(uCo, vec2(atan(vL.z, vL.x) * .3, vL.y * .9) * 1.0).g; d = b.y > .62 ? texture2D(uCo, vL.xz * .9).g : d; col *= .42 + .95 * d; ao *= .55 + .45 * d; e *= (1. - d) * .5; }
        else { col = mix(col * .6, mix(col, vec3(1.), .45), tip); e *= .12 + 1.5 * pow(tip, 5.); } }
      gl_FragColor = vec4(fog(shade(col * col * 1.25, n, vW, ao) + e * 1.5, vW), 1.); }`, { side: DoubleSide });
  const kinds = Object.keys(shapes).map(k => {
    const list = plants[k], s = shapes[k], g = new InstancedBufferGeometry(), cap = Math.min(list.length, 560); g.index = s.index; for (const a in s.attributes) g.setAttribute(a, s.attributes[a]);
    const A = { iP: 4, iR: 2, iC: 3, iE: 3 }, B = {}; for (const a in A) { B[a] = new InstancedBufferAttribute(new Float32Array(cap * A[a]), A[a]); g.setAttribute(a, B[a]); } add(new Mesh(g, coral));
    return { g, B, cap, list };
  });
  const seen = new Vector3(1e9, 0, 0), look = new Vector3();
  function plant() {      /* 카메라 둘레에 보이는 것만 */
    if (seen.distanceTo(cam.position) < 3 && look.dot(cam.getWorldDirection(vt)) > .985) return; seen.copy(cam.position); cam.getWorldDirection(look); const far = 92, c = cam.position;
    for (const k of kinds) { const q = []; for (const p of k.list) { const dx = p[0] - c.x, dy = p[1] - c.y, dz = p[2] - c.z, d = Math.sqrt(dx * dx + dy * dy + dz * dz); if (d < far && (d < 9 || (dx * look.x + dy * look.y + dz * look.z) / d > .36)) q.push([d - p[3] * 7, p]); } if (q.length > k.cap) { q.sort((a, b) => a[0] - b[0]); q.length = k.cap; }
      q.forEach(([, p], i) => { k.B.iP.array.set(p.slice(0, 4), i * 4); k.B.iR.array.set(p.slice(4, 6), i * 2); k.B.iC.array.set(p.slice(6, 9), i * 3); k.B.iE.array.set(p.slice(9, 12), i * 3); }); for (const a in k.B) k.B[a].needsUpdate = true; k.g.instanceCount = q.length; }
  }

  /* 땅 */
  (() => {
    const x0 = -110, x1 = 96, z0 = 50, z1 = -530, s = 1.3, nx = Math.round((x1 - x0) / s), nz = Math.round((z0 - z1) / s), n = (nx + 1) * (nz + 1), P = new Float32Array(n * 3), N = new Float32Array(n * 3), L = new Float32Array(n * 4), ix = new Uint32Array(nx * nz * 6);
    for (let j = 0, o = 0; j <= nz; j++) for (let i = 0; i <= nx; i++, o++) { const x = x0 + i * s, z = z0 - j * s; P[o * 3] = x; P[o * 3 + 1] = ht(x, z); P[o * 3 + 2] = z; }
    const at = (i, j) => P[(clamp(j, 0, nz) * (nx + 1) + clamp(i, 0, nx)) * 3 + 1];
    for (let j = 0, o = 0; j <= nz; j++) for (let i = 0; i <= nx; i++, o++) { const a = at(i - 1, j) - at(i + 1, j), b = at(i, j + 1) - at(i, j - 1), l = Math.hypot(a, 2 * s, b); N[o * 3] = a / l; N[o * 3 + 1] = 2 * s / l; N[o * 3 + 2] = b / l; let m = 0; for (const d of [2, 5]) m += (at(i - d, j) + at(i + d, j) + at(i, j - d) + at(i, j + d)) / 4; L[o * 4 + 3] = clamp(.82 - (m / 2 - at(i, j)) * .22, .18, 1); }
    /* 빛나는 산호의 빛이 둘레 바위에 물든다 */
    for (const q of lights) { const r = 7, ci = Math.round((q[0] - x0) / s), cj = Math.round((z0 - q[2]) / s), m = Math.ceil(r / s); for (let j = Math.max(0, cj - m); j <= Math.min(nz, cj + m); j++) for (let i = Math.max(0, ci - m); i <= Math.min(nx, ci + m); i++) { const o = j * (nx + 1) + i, d2 = (P[o * 3] - q[0]) ** 2 + (P[o * 3 + 1] - q[1]) ** 2 + (P[o * 3 + 2] - q[2]) ** 2, f = q[3] * .26 * Math.max(0, 1 - d2 / (r * r)) / (1 + d2 * .9); for (let k = 0; k < 3; k++) L[o * 4 + k] += q[4 + k] * f; } }
    for (let j = 0, o = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i; ix[o++] = a; ix[o++] = a + 1; ix[o++] = a + nx + 1; ix[o++] = a + 1; ix[o++] = a + nx + 2; ix[o++] = a + nx + 1; }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(P, 3)); g.setAttribute('normal', new BufferAttribute(N, 3)); g.setAttribute('aL', new BufferAttribute(L, 4)); g.setIndex(new BufferAttribute(ix, 1));
    add(new Mesh(g, mat('attribute vec4 aL; varying vec3 vW, vN; varying vec4 vL; void main(){ vec3 w = position; vW = w; vN = normal; vL = aL; ' + VP + ' }', WATER + `uniform sampler2D uRo, uCo; varying vec3 vW, vN; varying vec4 vL;
      void main(){ vec3 n = normalize(vN), b = pow(abs(n), vec3(5.)); b /= b.x + b.y + b.z; vec3 h = vec3(0.), g = vec3(0.); float q = 0.;
        for (int i = 0; i < 2; i++) { float f = i == 0 ? .075 : .31, a = i == 0 ? 1. : .6; vec3 x = texture2D(uRo, vW.zy * f).rgb, y = texture2D(uRo, vW.xz * f).rgb, z = texture2D(uRo, vW.xy * f).rgb; x.xy -= .5; y.xy -= .5; z.xy -= .5; g += a * (vec3(0., x.y, x.x) * b.x + vec3(y.x, 0., y.y) * b.y + vec3(z.x, z.y, 0.) * b.z); q += a * (x.z * b.x + y.z * b.y + z.z * b.z); } q /= 1.6;
        float sand = smoothstep(.72, .93, n.y + (q - .5) * -.25) , gr = texture2D(uCo, vW.xz * .5).b; vec3 m = normalize(n + g * 1.7 * (1. - .75 * sand));
        float crust = smoothstep(.45, .7, texture2D(uRo, vW.xz * .021 + .3).b + .25 * (texture2D(uCo, vW.xz * .35).r - .5)) * smoothstep(-95., -40., vW.y);      /* 바위를 덮은 산호말 */
        vec3 c = mix(vec3(.20, .17, .16), vec3(.42, .36, .30), q); c = mix(c, mix(vec3(.52, .18, .26), vec3(.30, .36, .14), smoothstep(.35, .65, texture2D(uRo, vW.zx * .034).b)) * (.5 + q), crust * .75); c = mix(c, vec3(.66, .60, .48) * (.75 + .4 * gr), sand * .85);
        float ao = vL.a * (.45 + .65 * q); vec3 o = shade(c, m, vW, ao) + c * vL.rgb * uG * 2.6 * (.5 + .6 * q); gl_FragColor = vec4(fog(o, vW), 1.); }`)));
  })();

  /* ---------- 물고기 ---------- */
  const fishG = (() => { const p = [], c = [], ix = [], n = 12, m = 8; for (let i = 0; i <= n; i++) { const u = i / n, r = Math.pow(Math.sin(PI * Math.pow(u * .94 + .03, .72)), .85); for (let j = 0; j < m; j++) { const a = j / m * 2 * PI; p.push((.5 - u) * 1, Math.sin(a) * r * .17, Math.cos(a) * r * .075); c.push(u, Math.sin(a) * .5 + .5, u, 0); } } for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i * m + j, b = i * m + (j + 1) % m; ix.push(a, b, a + m, b, b + m, a + m); }
    const f = (...q) => { const o = p.length / 3; q.forEach(([x, y, u]) => { p.push(x, y, 0); c.push(u, .5, u, 1); }); for (let k = 1; k < q.length - 1; k++) ix.push(o, o + k, o + k + 1); }; f([-.44, 0, .95], [-.72, .2, 1.15], [-.62, 0, 1.1], [-.72, -.2, 1.15]); f([.14, .14, .36], [-.06, .25, .55], [-.26, .12, .75]); f([-.02, -.13, .5], [-.2, -.22, .7], [-.26, -.1, .75]); return geo(p, null, c, ix); })();
  /* 떼: 가운데 자리, 도는 반지름, 마리 수, 크기, 빠르기, 등색, 배색, 스스로 내는 빛 */
  const SCH = [[7, -7.5, -14, 9, 3, 420, .75, .5, [.10, .22, .34], [.85, .95, 1.], 0], [10, -11.5, -2, 6, 2, 130, .5, .3, [1., .42, .08], [1., .66, .30], 0], [3, -14, -40, 7, 2.5, 110, .8, .35, [1., .80, .06], [1., .92, .45], 0], [-20, -26, -96, 13, 5, 460, .8, .55, [.08, .18, .30], [.75, .9, 1.], 0], [8, -42, -140, 7, 3, 120, .6, .35, [.16, .30, 1.], [1., .85, .2], 0], [-16, -62, -206, 12, 4, 260, .9, .5, [.10, .16, .26], [.6, .75, .9], 0], [6, -118, -318, 8, 3, 130, .5, .3, [.03, .05, .08], [.06, .1, .14], 1], [-10, -144, -400, 15, 4, 190, .6, .25, [.03, .05, .08], [.06, .1, .14], 1]];
  (() => {
    const n = SCH.reduce((s, q) => s + q[5], 0), g = new InstancedBufferGeometry(); g.index = fishG.index; for (const a in fishG.attributes) g.setAttribute(a, fishG.attributes[a]); const A = new Float32Array(n * 4), B = new Float32Array(n * 4), C = new Float32Array(n * 4), D = new Float32Array(n * 4), E = new Float32Array(n * 4); let o = 0;
    for (const q of SCH) { const y = Math.max(q[1], ht(q[0], q[2]) + 4.5); for (let i = 0; i < q[5]; i++, o++) { const r = Math.pow(rnd(), .6), a = rnd() * 6.283, b = Math.acos(rr(-1, 1)); A.set([q[0], y, q[2], q[3]], o * 4); B.set([Math.sin(b) * Math.cos(a) * r * q[3] * .42, Math.cos(b) * r * q[4], Math.sin(b) * Math.sin(a) * r * q[3] * .42, rnd() * .95], o * 4); C.set([...q[8], q[7] / q[3]], o * 4); D.set([...q[9], q[10]], o * 4); E.set([q[6] * rr(.75, 1.2), rnd() * 6.28, q[5] % 2 ? -1 : 1, rnd()], o * 4); } }
    Object.entries({ iA: A, iB: B, iC: C, iD: D, iE: E }).forEach(([k, v]) => g.setAttribute(k, new InstancedBufferAttribute(v, 4))); g.instanceCount = n;
    add(new Mesh(g, mat(`attribute vec4 aC, iA, iB, iC, iD, iE; varying vec3 vW, vN; varying vec4 vA, vU, vD; uniform float uT; ${PUSH}
      vec3 way(float t){ float a = t * iC.w * 4.; return iA.xyz + vec3(cos(a) * iA.w, sin(a * 2. + 1.) * iA.w * .14, sin(a) * iA.w * .7) + iB.xyz * (1. + .18 * sin(t * .5 + iE.y)) ; }
      void main(){ float t = uT + iB.w * iA.w * .35; vec3 c = way(t), d = normalize(way(t + .12) - c + vec3(0., .012 * sin(uT + iE.y), 0.)); c = shy(c, 3.2); vec3 s = normalize(cross(vec3(0., 1., 0.), d)), u = cross(d, s); vec3 p = position * iE.x; p.z += sin(uT * (7. + iE.w * 3.) + iE.y - aC.x * 4.2) * .075 * aC.x * aC.x * iE.x; vec3 w = c + d * p.x + u * p.y + s * p.z; vW = w; vN = d * normal.x + u * normal.y + s * normal.z; vA = aC; vU = iC; vD = iD; ${VP} }`,
      WATER + `varying vec3 vW, vN; varying vec4 vA, vU, vD; void main(){ vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n; float h = vA.y + n.y * .25; vec3 c = mix(vD.rgb, vU.rgb, smoothstep(.38, .72, h)); c = mix(c, vU.rgb * .8, vA.w * .5); float eye = smoothstep(.035, .025, length(vec2(vA.x - .13, (vA.y - .66) * .32))); c *= 1. - eye; vec3 v = normalize(cameraPosition - vW); float s = pow(max(dot(reflect(-SUN, n), v), 0.), 9.) * (1. - vD.a);
        vec3 o = shade(c, n, vW, 1.) + s * sunAt(vW.y) * 1.3 * c; float ph = smoothstep(.05, .0, abs(vA.y - .28)) * step(.35, fract(vA.x * 9.)) * (1. - vA.w); o += vD.a * (ph + eye * .6) * vec3(.15, .9, 1.) * 2.2 * uG; gl_FragColor = vec4(fog(o, vW), 1.); }`, { side: DoubleSide })));
  })();

  /* ---------- 고래: 깊은 어스름을 천천히 돈다 ---------- */
  const whale = (() => {
    const L = 15, n = 46, m = 22, p = [], c = [], ix = [], K = [[0, .05, .05, -.1], [.03, .42, .34, -.12], [.1, .82, .74, -.1], [.2, 1.14, 1.08, -.05], [.33, 1.32, 1.3, 0], [.47, 1.24, 1.24, .05], [.6, .95, 1.0, .12], [.74, .56, .66, .2], [.87, .26, .38, .26], [.96, .15, .2, .28], [1, .07, .1, .28]];
    const at = u => { let k = 0; while (k < K.length - 2 && u > K[k + 1][0]) k++; const t = clamp((u - K[k][0]) / (K[k + 1][0] - K[k][0])), q = i => K[clamp(i, 0, K.length - 1)]; return [1, 2, 3].map(g => cr(q(k - 1)[g], q(k)[g], q(k + 1)[g], q(k + 2)[g], t)); };
    for (let i = 0; i <= n; i++) { const u = i / n, [w, h, y] = at(u); for (let j = 0; j < m; j++) { const a = j / m * 2 * PI, s = Math.sin(a), q = Math.cos(a); p.push((.5 - u) * L, (y + s * h * (s < 0 ? .95 + .1 * Math.sin(u * PI) : 1)) * 1.05, q * w * 1.05); c.push(u, s * .5 + .5, 0, 0); } } for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i * m + j, b = i * m + (j + 1) % m; ix.push(a, b, a + m, b, b + m, a + m); }
    /* 얇은 날개: 뿌리 · 끝으로 가는 선을 따라 두께를 준 판 */
    const wing = (o, tip, sweep, chord, lift, kind, N = 12) => { for (const f of [1, -1]) { const b = p.length / 3; for (let i = 0; i <= N; i++) { const t = i / N, q = chord * (1 - t) ** .55 * (1 + .9 * t * (1 - t)) + .04; for (let j = 0; j <= 6; j++) { const e = j / 6, th = .13 * Math.sin(PI * Math.pow(e, .6)) * (1 - t * .8); for (const g of [1, -1]) { p.push(o[0] - sweep * t ** 1.3 - q * e, o[1] + lift * t + th * g, f * (o[2] + tip * t)); c.push(.5, g > 0 ? .85 : .2, t, kind); } } } for (let i = 0; i < N; i++) for (let j = 0; j < 6; j++) for (const g of [0, 1]) { const a = b + (i * 7 + j) * 2 + g; ix.push(a, a + 2, a + 14, a + 2, a + 16, a + 14); } } };
    wing([3.1, -.45, 1.05], 4.1, 2.3, 1.25, -1.2, 1); wing([-6.9, .3, .05], 2.3, 1.15, 1.15, 0, 2);
    { const o = p.length / 3; for (let i = 0; i <= 6; i++) { const t = i / 6; p.push(-3.2 - t * 1.1, 1.18 + .55 * Math.sin(t * 1.7), .07 * (1 - t), -3.2 - t * 1.1, 1.18 + .55 * Math.sin(t * 1.7), -.07 * (1 - t), -3.2 - t * 1.25, .7, 0); c.push(.72, .95, 0, 0, .72, .95, 0, 0, .72, .9, 0, 0); } for (let i = 0; i < 6; i++) { const a = o + i * 3; ix.push(a, a + 3, a + 2, a + 3, a + 5, a + 2, a + 1, a + 2, a + 4, a + 4, a + 2, a + 5); } }
    const u = { ...U, uM: { value: new Matrix4() } }, M = add(new Mesh(geo(p, null, c, ix), new ShaderMaterial({ uniforms: u, side: DoubleSide, vertexShader: `attribute vec4 aC; uniform mat4 uM; uniform float uT; varying vec3 vW, vN, vL; varying vec4 vA; void main(){ vec3 p = position; float b = (7.5 - p.x) / 15., s = uT * .85; p.y += sin(s - b * 2.6) * (.05 + 1.15 * b * b * b) ; if (aC.w > .5 && aC.w < 1.5) p.y += sin(s * .8 - aC.z * 1.2) * aC.z * aC.z * 1.1; vL = position; vec3 w = (uM * vec4(p, 1.)).xyz; vW = w; vN = mat3(uM) * normal; vA = aC; ${VP} }`,
      fragmentShader: WATER + `uniform sampler2D uRo, uCo; varying vec3 vW, vN, vL; varying vec4 vA; void main(){ vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n; float be = smoothstep(.47, .30, vA.y + .05 * sin(vL.x * 1.7)) , gv = be * smoothstep(.56, .5, vA.x) * (1. - step(.5, vA.w)), st = sin(vA.y * 150.); vec3 c = mix(vec3(.11, .15, .20), vec3(.72, .76, .78), be * .85); float sp = texture2D(uRo, vL.xy * .12).b, d = texture2D(uCo, vL.xy * .35).r; c *= .75 + .5 * sp; c = mix(c, vec3(.55, .58, .58), smoothstep(.82, .95, d * sp * 1.7) * .35); c *= 1. - gv * .45 * smoothstep(0., .8, st); float eye = smoothstep(.16, .1, length(vL.xy - vec2(5.0, -.28))) * (1. - step(.5, vA.w)); c *= 1. - .85 * eye;
        gl_FragColor = vec4(fog(shade(c, n, vW, 1.) * 1.25, vW), 1.); }` })));
    return { M, u };
  })();

  /* ---------- 해파리 ---------- */
  const JN = 34, jel = []; for (let i = 0; i < JN; i++) { const t = .5 + .36 * (i / JN), v = LINE[Math.floor(t * LN)], big = i % 6 === 2, a = (v[3] + (i % 2 ? 1 : -1) * rr(5, 30)) * PI / 180, d = rr(15, 42); let x = v[0] + Math.sin(a) * d; const z = v[2] - Math.cos(a) * d, lx = LINE.reduce((m, q) => Math.abs(q[2] - z) < Math.abs(m[2] - z) ? q : m)[0]; if (Math.abs(x - lx) < 9) x = lx + (x < lx ? -9 : 9) * rr(1, 1.5);      /* 카메라가 지나는 길은 비운다 */ jel.push([x, Math.max(v[1] + rr(-6, 9), ht(x, z) + 7), z, (big ? 2.2 : 1) * rr(.7, 1.2), rnd() * 6.28, ...[[.35, .75, 1.], [1., .42, .78], [.62, .48, 1.], [1., .68, .40]][i % 4]]); }
  (() => {
    const p = [], c = [], ix = [], n = 40, m = 16; for (let s = 0; s < 2; s++) { const o = p.length / 3; for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) { const a = i / n * 2 * PI, u = j / m, b = u * 1.72, r = Math.sin(b) * (s ? .82 : 1), y = Math.cos(b) * (s ? .5 : .78) + (s ? -.02 : 0); p.push(Math.cos(a) * r, y + .035 * u ** 8 * Math.cos(a * 16), Math.sin(a) * r); c.push(u, i / n, s, 0); } for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const a = o + j * (n + 1) + i; ix.push(a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1); } }
    const rib = (x, z, l, w, k, N, h) => { const o = p.length / 3; for (let i = 0; i <= N; i++) for (const s of [-1, 1]) { p.push(x, -i / N * l, z); c.push(i / N, s * w, h, k); } for (let i = 0; i < N; i++) { const a = o + i * 2; ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } };
    for (let i = 0; i < 22; i++) { const a = i / 22 * 2 * PI; rib(Math.cos(a) * .95, Math.sin(a) * .95, rr(2.6, 4.6), .011, 1, 22, rnd()); } for (let i = 0; i < 5; i++) { const a = i / 5 * 2 * PI + .3; rib(Math.cos(a) * .17, Math.sin(a) * .17, rr(2.2, 3.1), .15, 2, 26, rnd()); }
    const g = geo(p, null, c, ix), I = new InstancedBufferGeometry(); I.index = g.index; for (const a in g.attributes) I.setAttribute(a, g.attributes[a]); I.setAttribute('iP', new InstancedBufferAttribute(new Float32Array(jel.flatMap(q => q.slice(0, 4))), 4)); I.setAttribute('iC', new InstancedBufferAttribute(new Float32Array(jel.flatMap(q => q.slice(4, 8))), 4)); I.instanceCount = JN;
    const J = add(new Mesh(I, mat(`attribute vec4 aC, iP, iC; uniform float uT; varying vec3 vW, vN, vC; varying vec4 vA; ${PUSH}
      void main(){ float ph = uT * 1.25 / sqrt(iP.w) + iC.x, k = sin(ph) * .5 + .5; k = k * k; vec3 p = position, n = normal; float u = aC.x; vec3 o = iP.xyz + vec3(sin(uT * .11 + iC.x) * 1.6, sin(uT * .16 + iC.x * 2.) * 2.2 + .25 * sin(ph - .9), cos(uT * .09 + iC.x) * 1.6); o = shy(o, 2.5);
        if (aC.w < .5) { float q = mix(1.06, .78, k * u * u); p.xz *= q; p.y *= mix(.95, 1.14, k); } else { float a = position.y; float fl = aC.w > 1.5 ? .28 : .16; p.xz *= mix(1.02, .8, k) * (1. - .45 * u); p.y -= .12; p.x += sin(a * 1.9 + ph * .8 + aC.z * 6.) * fl * u * 1.6; p.z += cos(a * 1.6 + ph * .7 + aC.z * 9.) * fl * u * 1.6; if (aC.w > 1.5) p.xz += .07 * vec2(sin(a * 13. + aC.z * 20. + uT), cos(a * 11. + aC.z * 9. + uT)) * sign(aC.y); }
        float tl = .25 * sin(iC.x * 3.); p.xy = mat2(cos(tl), sin(tl), -sin(tl), cos(tl)) * p.xy; n.xy = mat2(cos(tl), sin(tl), -sin(tl), cos(tl)) * n.xy; vec3 w = o + p * iP.w; if (aC.w > .5) { vec3 s = normalize(cross(vec3(0., 1., 0.), cameraPosition - w)); w += s * aC.y * iP.w * (1. - .75 * u); } vW = w; vN = n; vA = aC; vC = iC.yzw; ${VP} }`,
      WATER + `varying vec3 vW, vN, vC; varying vec4 vA; void main(){ vec3 v = normalize(cameraPosition - vW); float a; vec3 c = vC; if (vA.w < .5) { float f = 1. - abs(dot(normalize(vN), v)); f = pow(f, 1.8); float r = pow(abs(cos(vA.y * 50.265)), 30.) * smoothstep(.25, .8, vA.x), rim = smoothstep(.9, 1., vA.x), sp = smoothstep(.34, .0, abs(vA.x - .38)) * pow(abs(sin(vA.y * 12.566)), 3.); a = vA.z < .5 ? .05 + f * .72 + r * .25 + rim * .5 : .07 + sp * .85; c = mix(c, vec3(1.), f * .3 + rim * .25) + (vA.z > .5 ? c * .6 : vec3(0.)); } else { float e = 1. - abs(vA.y) * 0.; a = (vA.w > 1.5 ? .30 : .50) * (1. - vA.x) * e; c = mix(c, vec3(1.), .15); }
        vec3 d = vW - cameraPosition; float k = exp(-length(d) * .017) * smoothstep(3., 9., length(d)); gl_FragColor = vec4(c * a * (.55 + .75 * uG) * k * (1. + .5 * sunAt(vW.y).g), 1.); }`, { side: DoubleSide, transparent: true, depthWrite: false, blending: AdditiveBlending }))); J.renderOrder = 4;
  })();

  /* ---------- 떠다니는 알갱이: 카메라 둘레 상자 안에서 끝없이 되풀이. 깊은 곳과 커서 둘레에서 빛난다 ---------- */
  (() => { const n = 3200, p = new Float32Array(n * 3), q = new Float32Array(n * 4); for (let i = 0; i < n; i++) { p.set([rnd(), rnd(), rnd()], i * 3); q.set([rnd(), rnd(), rnd() < .3 ? 1 : 0, rnd()], i * 4); } const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(p, 3)); g.setAttribute('aQ', new BufferAttribute(q, 4));
    const P = add(new Points(g, mat(`attribute vec4 aQ; uniform float uT, uG; varying vec4 vC; uniform vec3 uRay; uniform float uPush; void main(){ vec3 b = vec3(44., 26., 44.), p = position * b + vec3(sin(uT * .13 + aQ.x * 40.) * .8, -uT * (.1 + .14 * aQ.y), cos(uT * .11 + aQ.y * 40.) * .8); vec3 w = cameraPosition + mod(p - cameraPosition, b) - b * .5; vec3 v = w - cameraPosition; float r = length(v), t = max(dot(v, uRay), 0.), d = length(v - uRay * t), nr = exp(-d * d / (.3 + t * t * .006)) * uPush; float sh = exp(min(cameraPosition.y, 0.) * .02), gl = aQ.z * uG * (.35 + .65 * pow(.5 + .5 * sin(uT * (.5 + aQ.w) + aQ.x * 50.), 3.)); float fd = smoothstep(.8, 3., r) * smoothstep(22., 12., r); vec3 c = mix(vec3(.12, .85, 1.), aQ.y > .7 ? vec3(1., .35, .75) : vec3(.3, 1., .6), step(.55, aQ.y)); vC = vec4((vec3(.5, .8, .85) * (sh * .5 + .035) * (1. - aQ.z * .5) + c * (gl * 1.5 + nr * 1.6)) * fd, 1.); gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.); gl_PointSize = clamp((26. + 50. * aQ.x * aQ.x + 46. * gl + 40. * nr) / r, 1.5, 26.) * ${'uPx'}; }`.replace('uniform vec3 uRay;', 'uniform vec3 uRay; uniform float uPx;'), 'varying vec4 vC; void main(){ float r = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(vC.rgb * pow(max(1. - r, 0.), 1.7), 1.); }', { transparent: true, depthWrite: false, blending: AdditiveBlending }))); P.renderOrder = 6; })();
  U.uPx = { value: 1 };

  /* ---------- 잠수정 ---------- */
  const sub = new Group(); scene.add(sub);
  (() => {
    const hull = (c, e = 0, sp = .5) => new ShaderMaterial({ uniforms: { ...U, uC: { value: c }, uE: { value: e }, uS: { value: sp } }, side: DoubleSide, vertexShader: 'varying vec3 vW, vN, vL; void main(){ vec3 w = (modelMatrix * vec4(position, 1.)).xyz; vW = w; vL = position; vN = mat3(modelMatrix) * normal; ' + VP + ' }',
      fragmentShader: WATER + 'uniform vec3 uC; uniform float uE, uS; varying vec3 vW, vN, vL; void main(){ vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n; vec3 v = normalize(cameraPosition - vW); float f = pow(1. - max(dot(n, v), 0.), 4.); vec3 c = shade(uC, n, vW, 1.) + uC * (.05 + .10 * max(n.y, 0.)) + (f * .5 + pow(max(dot(reflect(-SUN, n), v), 0.), 40.) * 2.) * uS * (sunAt(vW.y) * .5 + .03) + uC * uE; gl_FragColor = vec4(fog(c, vW), 1.); }' });
    const lathe = (q, N = 36) => { const p = [], ix = []; q.forEach(([x, r]) => { for (let j = 0; j < N; j++) { const a = j / N * 2 * PI; p.push(x, Math.sin(a) * r, Math.cos(a) * r); } }); for (let i = 0; i < q.length - 1; i++) for (let j = 0; j < N; j++) { const a = i * N + j, b = i * N + (j + 1) % N; ix.push(a, b, a + N, b, b + N, a + N); } return geo(p, null, null, ix); };
    const put = (g, m, x = 0, y = 0, z = 0, s) => { const o = new Mesh(g, m); o.position.set(x, y, z); if (s) o.scale.set(...s); o.frustumCulled = false; sub.add(o); return o; };
    const Y = hull([.98, .58, .04]), D = hull([.10, .12, .15]), Wt = hull([.85, .88, .9]), B = hull([1, .86, .55], 9), Rd = hull([1, .12, .08], 5); sub.userData = { B, Rd };
    put(lathe([[.55, .98], [.42, 1.06], [.1, 1.1], [-.5, 1.06], [-1.2, .88], [-1.8, .6], [-2.15, .36], [-2.2, 0]]), Y); put(lathe([[.66, .93], [.66, 1.1], [.46, 1.13], [.46, 1.0]]), D);      /* 몸통 · 유리 테 */
    const cabin = put(lathe([[.5, .0], [.5, .88]]), hull([.9, .62, .34], .55)); cabin.position.x = .02; put(lathe([[.3, 0], [.3, .3], [.0, .34], [0, 0]], 14), D, .55, -.35, 0); put(new SphereGeometry(.19, 16, 12), hull([.9, .6, .42], .25), .8, .12, .0); put(new SphereGeometry(.3, 16, 12), hull([.16, .36, .6], .15), .78, -.3, 0, [.8, 1, 1]);      /* 조종석과 사람 */
    for (const s of [1, -1]) { put(lathe([[1.15, 0], [1.05, .2], [-1.35, .2], [-1.55, 0]], 16), D, -.1, -1.12, s * .72); put(lathe([[.3, .34], [.34, .4], [-.3, .4], [-.3, .33]], 24), D, -1.25, .05, s * 1.12); put(lathe([[.12, 0], [.0, .1], [-.2, .06], [-.25, 0]], 12), Wt, -1.25, .05, s * 1.12); put(lathe([[.16, .2], [.0, .2], [-.22, .1], [-.24, 0]], 18), D, .95, .92, s * .5); put(lathe([[.15, 0], [.15, .175]], 18), B, .95, .92, s * .5); put(lathe([[.1, .13], [0, .13], [-.16, 0]], 14), D, 1.2, -.98, s * .62); put(lathe([[.095, 0], [.095, .115]], 14), B, 1.2, -.98, s * .62); }
    put(lathe([[.5, 0], [.4, .32], [-.4, .32], [-.55, 0]], 20), Y, -.35, 1.1, 0, [1, 1, .8]); put(new SphereGeometry(.07, 10, 8), Rd, -.4, 1.72, 0); put(lathe([[.02, .0], [.02, .025], [-.02, .025], [-.02, 0]], 8), D, -.4, 1.55, 0, [1, 7, 1]); for (const [y, z] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) put(lathe([[.28, .0], [.28, .05], [-.3, .05], [-.3, 0]], 4), Y, -2.05, y * .62, z * .62, [1, y ? 9 : 1, z ? 9 : 1]);
    const glass = new ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, vertexShader: 'varying vec3 vW, vN; void main(){ vec3 w = (modelMatrix * vec4(position, 1.)).xyz; vW = w; vN = mat3(modelMatrix) * normal; ' + VP + ' }', fragmentShader: WATER + 'varying vec3 vW, vN; void main(){ vec3 n = normalize(vN), v = normalize(cameraPosition - vW); float f = pow(1. - max(dot(n, v), 0.), 2.5), s = pow(max(dot(reflect(-SUN, n), v), 0.), 60.); vec3 r = water(reflect(-v, n), vW.y) * 1.6 + vec3(.06, .10, .12); gl_FragColor = vec4(fog(r * (.5 + f) + s * 2.5, vW), clamp(.1 + f * .65 + s, 0., 1.)); }' });
    const g = put(new SphereGeometry(.97, 40, 28), glass, .62, 0, 0); g.renderOrder = 3; sub.scale.setScalar(.74);
  })();
  /* 거품: 잠수정 뒤로 오른다 */
  (() => { const n = 90, q = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) q[i] = rnd(); const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(q, 3)); U.uSb = { value: new Vector3() };
    const P = add(new Points(g, mat('uniform float uT, uPx; uniform vec3 uSb; varying float vF; void main(){ float l = fract(position.x + uT * (.10 + .05 * position.y)), a = position.z * 6.283 + l * 9.; vec3 w = uSb + vec3(cos(a) * (.25 + l * .9), l * 9., sin(a) * (.25 + l * .9)); float r = distance(w, cameraPosition); vF = smoothstep(0., .08, l) * smoothstep(1., .6, l) * exp(-r * .03); gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.); gl_PointSize = clamp((60. + 120. * position.y) * (.5 + l) / r, 1.5, 22.) * uPx; }', WATER + 'varying float vF; void main(){ vec2 q = gl_PointCoord * 2. - 1.; float r = length(q); if (r > 1.) discard; float e = smoothstep(.55, .95, r) * smoothstep(1., .95, r), s = smoothstep(.4, .0, length(q - vec2(-.35, -.4))); gl_FragColor = vec4(vec3(.7, .95, 1.) * (e * .5 + s * .8 + .05) * vF * (.18 + sunAt(cameraPosition.y).g), 1.); }', { transparent: true, depthWrite: false, blending: AdditiveBlending }))); P.renderOrder = 5; })();

  /* ---------- 마무리: 빛줄기 · 빛 번짐 · 색 ---------- */
  const RT = (w, h, o = {}) => new WebGLRenderTarget(w, h, { type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false, ...o });
  const main = RT(W, H, { depthBuffer: true, samples: 4, depthTexture: new DepthTexture(W, H, UnsignedIntType) }), vol = RT(480, 270), vo2 = RT(480, 270), b1 = RT(480, 270), b2 = RT(480, 270), c1 = RT(120, 68), c2 = RT(120, 68);
  const quad = new Mesh(new PlaneGeometry(2, 2)), qs = new Scene(), qc = new PerspectiveCamera(); quad.frustumCulled = false; qs.add(quad);
  const pass = (fs, u) => new ShaderMaterial({ uniforms: { ...U, ...u }, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'varying vec2 vUv;' + fs, depthTest: false, depthWrite: false });
  const draw = (m, to) => { quad.material = m; R.setRenderTarget(to); R.render(qs, qc); };
  const INV = { value: new Matrix4() }, CAM = { value: new Vector3() };
  const mVol = pass(WATER.replace(/cameraPosition/g, 'uCam').replace('uniform float uT', 'uniform vec3 uCam; uniform float uT') + `uniform sampler2D uZ; uniform mat4 uI; uniform float uN;
    void main(){ float z = texture2D(uZ, vUv).r; vec4 q = uI * vec4(vUv * 2. - 1., z * 2. - 1., 1.); vec3 d = q.xyz / q.w - uCam; float L = min(length(d), 75.); d = normalize(d); float j = fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))), st = L / uN; vec3 s = vec3(0.); float ph = .35 + 1.5 * pow(max(dot(d, SUN), 0.), 3.);
      for (float i = 0.; i < 40.; i++) { if (i >= uN) break; float t = (i + j) * st; vec3 p = uCam + d * t; if (p.y > 0.) break; vec2 u = p.xz - SUN.xz / SUN.y * p.y; float a = textureLod(uCa, u * .021 + uT * .0035, 2.5).r, b = textureLod(uCa, u.yx * .017 - uT * .0028, 2.5).r; float sh = smoothstep(.30, .62, sqrt(a * b)); vec3 k = exp(-t * vec3(.030, .0175, .015)); s += sunAt(p.y) * vec3(.35, .85, .95) * sh * ph * k * st * .034 * smoothstep(-115., -45., p.y);
        vec3 v = p - uLp; float r = length(v); float c = smoothstep(.86, .985, dot(v / r, uLd)); s += vec3(1., .92, .76) * c * k * st * .62 / (3. + r * r * .4) * uLa; }
      gl_FragColor = vec4(s, 1.); }`, { uZ: { value: main.depthTexture }, uI: INV, uCam: CAM, uN: { value: 26 } });
  const mBlur = pass('uniform sampler2D uA; uniform vec2 uD; void main(){ vec3 c = texture2D(uA, vUv).rgb * .227; c += (texture2D(uA, vUv + uD * 1.385).rgb + texture2D(uA, vUv - uD * 1.385).rgb) * .316; c += (texture2D(uA, vUv + uD * 3.23).rgb + texture2D(uA, vUv - uD * 3.23).rgb) * .0703; gl_FragColor = vec4(c, 1.); }', { uA: { value: null }, uD: { value: new Vector2() } });
  const blurTo = (a, b, x, y) => { mBlur.uniforms.uA.value = a.texture; mBlur.uniforms.uD.value.set(x / a.width, y / a.height); draw(mBlur, b); };
  const mPick = pass('uniform sampler2D uA; void main(){ vec3 c = min(texture2D(uA, vUv).rgb, vec3(6.)); float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(.45, 1.3, l), 1.); }', { uA: { value: main.texture } });
  const mOut = pass(`uniform sampler2D uA, uV, uB, uC; uniform float uT; void main(){ vec3 c = texture2D(uA, vUv).rgb + texture2D(uV, vUv).rgb; c += texture2D(uB, vUv).rgb * .55 + texture2D(uC, vUv).rgb * .55; vec2 q = vUv - .5; c *= 1. - dot(q, q) * .75; c *= 1.18; c = c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14); float l = dot(c, vec3(.3, .59, .11)); c = mix(vec3(l), c, 1.12); c = pow(clamp(c, 0., 1.), vec3(1. / 2.2)); c += (fract(sin(dot(gl_FragCoord.xy, vec2(41.31, 289.13))) * 21341.71) - .5) / 200.; gl_FragColor = vec4(c, 1.); }`, { uA: { value: main.texture }, uV: { value: vol.texture }, uB: { value: b1.texture }, uC: { value: c1.texture } });

  /* ---------- 움직임 ---------- */
  const S = { p: 0, rise: 1 }, pos = new Vector3(), dir = new Vector3(), vt = new Vector3(), vu = new Vector3(), sp = new Vector3(), sq = new Vector3(), wr = new Vector3(), wu = new Vector3();
  let T = 30, last = performance.now(), paused = false, off = 0, offT = 0, px = .5, py = .5, live = 0, liveT = 0, at1 = 0, at2 = 0, up1 = 1, up2 = 1, res = 0;
  const along = (A, f, n) => { f = clamp(f, 0, LN); const m = Math.floor(f), t = f - m, q = k => A[clamp(m + k, 0, LN)][n]; return cr(q(-1), q(0), q(1), q(2), t); };
  function aim(k) {
    at1 += (S.p - at1) * k; at2 += (at1 - at2) * k; up1 += (S.rise - up1) * k; up2 += (up1 - up2) * k; const f = clamp(at2) * LN, u = 1 - up2, g = n => along(LINE, f, n), a = g(3) * PI / 180, e = (g(4) + 26 * u) * PI / 180;
    pos.set(g(0), mix(g(1), -1.6, u), g(2) + 8 * u); dir.set(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)); cam.position.copy(pos); cam.lookAt(vt.copy(pos).add(dir)); cam.setViewOffset(W, H, -W * off, 0, W, H); cam.updateMatrixWorld();
    const d = Math.min(LN, f + 8), s = n => along(SUB, f, n), q = n => along(SUB, d, n); sp.set(s(0), s(1), s(2)); sq.set(q(0) - s(0), q(1) - s(1), q(2) - s(2)); if (sq.lengthSq() < .01) { const b = Math.max(0, f - 8); sq.set(s(0) - along(SUB, b, 0), s(1) - along(SUB, b, 1), s(2) - along(SUB, b, 2)); } sq.normalize();
  }
  function render(now) {
    const dt = clamp((now - last) / 1000, 0, .05); last = now; T += RM ? dt * .2 : dt; U.uT.value = T;
    if (!window.deckLayer) { off += (offT - off) * (1 - Math.exp(-dt * 2.4)); aim(1 - Math.exp(-dt * 6)); }
    live += (liveT - live) * Math.min(1, dt * 2.5); U.uPush.value = live; vt.set(px * 2 - 1, 1 - py * 2, .5).unproject(cam).sub(cam.position).normalize(); U.uRay.value.lerp(vt, Math.min(1, dt * 5)).normalize();
    /* 잠수정: 가는 쪽으로 몸을 돌리고, 제자리에서는 아주 천천히 떠 있는다. 불빛은 아래쪽 앞을 비춘다 */
    const bob = RM ? 0 : Math.sin(T * .6) * .14; sub.position.set(sp.x, sp.y + bob, sp.z); const yw = Math.atan2(-sq.z, sq.x) + .25 + .75 * Math.sin(at2 * 9 + .6), c = Math.cos(yw), s = Math.sin(yw), pt = clamp(sq.y * .55, -.42, .1) + .02 * Math.sin(T * .5); sub.rotation.set(0, yw, pt, 'YZX'); sub.updateMatrixWorld();
    U.uLd.value.set(c * .86, -.42 + pt * .5, -s * .86).normalize(); U.uLp.value.set(1.2, .5, 0).applyMatrix4(sub.matrixWorld); U.uSb.value.set(-1.6, .9, 0).applyMatrix4(sub.matrixWorld);
    const dk = ss(-18, -75, cam.position.y); U.uLa.value = .25 + .95 * dk; U.uG.value = ss(-60, -112, cam.position.y) * 1.1;
    /* 고래: 카메라 길 왼쪽 열린 바다를 크게 돈다 */
    const a = T * .04 - 1.9, wx = -35 + Math.cos(a) * 15, wz = -152 + Math.sin(a) * 17, wy = -44 + 2.5 * Math.sin(a * 2), m = whale.u.uM.value; vt.set(-Math.sin(a) * 15, 5 * .2 * Math.cos(a * 2), Math.cos(a) * 17).normalize(); wr.set(0, 1, 0).cross(vt).normalize().negate(); wu.copy(wr).cross(vt); m.makeBasis(vt, wu, wr); m.scale(vu.setScalar(1.75)); m.setPosition(wx, wy, wz);
    if (!window.deckSkip) paint();
  }
  function size() {
    const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = k; const w = Math.round(W * k), h = Math.round(H * k), q = [Math.max(2, w >> 2), Math.max(2, h >> 2)], e = [Math.max(2, w >> 4), Math.max(2, h >> 4)];
    R.setSize(w, h, false); main.samples = window.deckQ ? 0 : 4; main.setSize(w, h); [vol, vo2, b1, b2].forEach(t => t.setSize(...q)); [c1, c2].forEach(t => t.setSize(...e)); U.uPx.value = k * 1.0;
  }
  function paint() {
    if (left > 0) return; size(); if (window.deckLayer === 'key') { R.setRenderTarget(null); R.setClearColor(0, 1); R.clear(); return; }      /* 따로 떼어 낼 빛 층이 없다 */
    plant(); face.visible = cam.position.y > -60; whale.M.visible = Math.abs(cam.position.z + 152) < 130; R.setRenderTarget(main); R.setClearColor(0, 1); R.clear(); R.render(scene, cam);
    INV.value.multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse); CAM.value.copy(cam.position); mVol.uniforms.uN.value = window.deckQ ? 14 : 26; draw(mVol, vol); blurTo(vol, vo2, 1, 0); blurTo(vo2, vol, 0, 1);
    draw(mPick, b1); blurTo(b1, b2, 1, 0); blurTo(b2, b1, 0, 1); blurTo(b1, c2, 1.5, 0); blurTo(c2, c1, 0, 1.2); blurTo(c1, c2, 1.5, 0); blurTo(c2, c1, 0, 1.5); draw(mOut, null);
  }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(now) { requestAnimationFrame(loop); if (document.hidden || paused || window.deckHold) { last = now; return; } render(now); }
  function snap() { at1 = at2 = S.p; up1 = up2 = S.rise; off = offT; aim(1); }
  addEventListener('deck-quality', () => { res = 0; size(); if (window.deckHold) again(); }); addEventListener('deck-hold', () => again());
  let tw = null;
  window.deepWorld = {
    /* p 진행도 0~1, wide 장면을 크게 보이는 장. 내용 장은 볼거리를 오른쪽으로 조금 민다 */
    go(p, wide, instant, n) {
      offT = wide ? .05 : .13; if (tw) { tw.kill(); tw = null; } const far = Math.abs(p - S.p) * ((n || 16) - 1) > 3.2;
      if (instant || RM || !window.gsap || window.deckHold) { S.p = p; S.rise = 1; snap(); if (left <= 0) cv.style.opacity = 1; if (window.deckHold) again(); return; }
      if (far) { cv.style.transition = 'none'; tw = gsap.timeline().to(cv, { opacity: 0, duration: .4, ease: 'sine.inOut' }).add(() => { S.p = p; snap(); }).to(cv, { opacity: 1, duration: .8, ease: 'sine.inOut' }); return; }
      if (left <= 0) cv.style.opacity = 1; tw = gsap.to(S, { p, duration: 4.8, ease: 'sine.inOut', overwrite: true });
    },
    /* 처음 열 때: 수면 바로 아래에서 가라앉는다 */
    enter(dur) { if (!window.gsap || RM) return null; S.rise = 0; snap(); return gsap.to(S, { rise: 1, duration: dur, ease: 'sine.inOut' }); },
    pointer(x, y) { px = x; py = y; liveT = 1; }, rest() { liveT = 0; }, pause(on) { paused = !!on; },
    put(p, rise = 1) { S.p = p; S.rise = rise; offT = off = .05; snap(); },      /* 녹화용: 길 위의 한 자리에 바로 세운다. rise 0 수면 바로 아래 ~ 1 제자리 */
    step(d) { last = 0; render(d * 1000); },      /* 점검용: d초만큼 흘림 */
    get at() { return { p: S.p, cam: cam.position.toArray(), dir: cam.getWorldDirection(new Vector3()).toArray(), floor: ht(cam.position.x, cam.position.z), sub: sub.position.toArray(), subFloor: ht(sub.position.x, sub.position.z), plants: kinds.reduce((s, k) => s + k.list.length, 0), glow: lights.length, whale: new Vector3().setFromMatrixPosition(whale.u.uM.value).toArray(), whaleAt: new Vector3().setFromMatrixPosition(whale.u.uM.value).project(cam).toArray(), ready: left <= 0 }; },
  };
  snap(); requestAnimationFrame(loop);
})();
