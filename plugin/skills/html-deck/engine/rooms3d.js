/* 방 여섯 개를 문으로 이은 3D 공간의 공용 엔진 — three.js r170(MIT). 테마의 world.src.js 가 불러 쓰고 esbuild 가 한 파일로 묶는다(scripts/build_three.sh)
   쓰는 테마: spaces(색의 방) · smartfarm(스마트팜). 여기가 맡는 일: 구운 방 풀기, 반사, 물, 쏟아지는 공, 카메라, 화면 다듬기, 내보내기 깃발
   테마가 주는 것(cfg): assets 소재 · hole 천장 구멍 · expo 방마다 밝기 · seat 카메라 자리 · sky · ground 바깥 땅(GLSL) · pile 쏟아지는 것 · build(ctx) → 매 장면 부를 함수
   좌표: 블렌더 (x, y, z위) → three (x, z, -y). 표는 블렌더 좌표로 적는다 */
import {
  WebGLRenderer, Scene, PerspectiveCamera, Mesh, BufferGeometry, BufferAttribute, ShaderMaterial, Texture, WebGLRenderTarget, WebGLCubeRenderTarget, CubeCamera, HalfFloatType, LinearFilter, LinearMipmapLinearFilter,
  ClampToEdgeWrapping, BackSide, SphereGeometry, TorusGeometry, PlaneGeometry, MeshStandardMaterial, InstancedMesh, Object3D, Color, Vector2, Vector3, Group, OrthographicCamera, Points, DynamicDrawUsage, QuadraticBezierCurve3, CubicBezierCurve3, Raycaster, Matrix4,
} from 'three';
import { unzlibSync } from 'three/examples/jsm/libs/fflate.module.js';

/* 방마다 두 자리: 첫 바퀴와 둘째 바퀴의 시점이 다르다. 둘 다 나갈 문 쪽을 보아야 다음 방으로 갈 때 고개를 크게 돌리지 않는다 [카메라 x y z, 보는 곳 x y z] */
const SEAT = [
  [[-5.4, 1.9, 2.3, 5, -2.2, 2.5], [-4.6, 3, 4, 5.5, -3.4, 1.6]], [[10.1, 1.7, 2.5, 20.6, -2.5, 2.2], [10, 1.4, 4.4, 22, -1.2, .8]], [[28.6, -5.2, 2.2, 34.6, 2.5, 3], [29.6, -6.3, 1.8, 35.4, 2, 3.6]],
  [[38, 13, 2.6, 30.3, 17.4, 2.2], [38.3, 14, 4.4, 29, 19, 1.2]], [[22.3, 13.4, 2.2, 12.3, 18, 3], [22.4, 14.4, 2, 12, 18.6, 3.2]], [[3.6, 21.8, 2.4, -3, 13.6, 2.4], [5.8, 20.4, 4.2, -4.6, 14.6, 1.8]],
];

export function rooms3d(cfg) {
  const cv = document.getElementById('sp3d'), AS = cfg.assets;
  if (!cv || !AS || /[?&]flat\b/.test(location.search)) return;
  let R; try { R = new WebGLRenderer({ canvas: cv, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); } catch (e) { console.warn('WebGL 없음 — 평면 배경', e); return; }
  R.autoClear = true;
  const W = 1920, H = 1080, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), mix = (a, b, k) => a + (b - a) * k, sm = (a, b, v) => { v = clamp((v - a) / (b - a)); return v * v * (3 - 2 * v); };
  const V = (x, y, z) => new Vector3(x, z, -y), un = s => unzlibSync(Uint8Array.from(atob(s), c => c.charCodeAt(0)));
  const CELL = [[0, 0], [16, 0], [32, 0], [32, 16], [16, 16], [0, 16]], DOOR = [[8, 0, 1, 0], [24, 0, 1, 0], [32, 8, 0, 1], [24, 16, -1, 0], [8, 16, -1, 0], [0, 8, 0, -1]];
  const HOLE = cfg.hole, EXPO = cfg.expo;
  const AIR = [-15, -27, 33, 14, 6.5, 0], LEAD = .13;

  /* ---------- 소재 ---------- */
  let left = 0; cv.style.opacity = 0; const slow = () => { cv.style.transition = 'filter .9s, scale .9s'; };      /* 처음 켜질 때만 CSS 로 떠오르고, 그 뒤 투명도는 GSAP 이 맡는다 */
  const pic = (src, o) => { const t = new Texture(), im = new Image(); left++; t.wrapS = t.wrapT = ClampToEdgeWrapping; t.flipY = false; t.minFilter = LinearFilter; t.generateMipmaps = false; Object.assign(t, o); im.onload = () => { t.image = im; t.needsUpdate = true; if (!--left) { probe(); cv.style.opacity = 1; if (window.deckHold) again(); } }; im.src = src; return t; };
  const U = { uT: { value: 0 }, uCau: { value: pic(AS.caustics) }, uRip: { value: Array.from({ length: 5 }, () => new Vector3(0, 0, -99)) } };
  const scene = new Scene(), cam = new PerspectiveCamera(50, W / H, .1, 400), v1 = new Vector3(), v2 = new Vector3(), v3 = new Vector3();
  const SKY = cfg.sky;
  const CAU = `uniform sampler2D uCau; uniform float uT; float cau1(vec2 p, float f){ f = mod(f, 16.); vec2 c = vec2(mod(f, 4.), floor(f * .25 + .001)); vec2 q = fract(p) * .984 + .008; vec2 u = (c + q) * .25; return texture2D(uCau, u).r; } float cau(vec2 p){ float f = uT * 5., k = floor(f); return mix(cau1(p, k), cau1(p, k + 1.), f - k); }`;
  /* 구운 방: 색 × 빛. 바닥은 방을 살짝 비춘다(방 상자에 맞춰 반사 방향을 고침) */
  const BOX = `vec3 boxed(vec3 p, vec3 r, vec3 c){ vec3 a = (c + vec3(7., 8., 7.) * 1. - p) / r, b = (c - vec3(7., 0., 7.) - p) / r, m = max(a, b); float t = min(min(m.x, m.y), m.z); return p + r * t - (c + vec3(0., 2.4, 0.)); }`;
  const cubes = CELL.map(() => new WebGLCubeRenderTarget(256, { type: HalfFloatType, generateMipmaps: true, minFilter: LinearMipmapLinearFilter }));
  const geo = q => {
    const b = un(q.g), n = q.n, g = new BufferGeometry(), P = new Float32Array(n * 3), uv = new Float32Array(n * 2), c = new Float32Array(n * 3), N = new Float32Array(n * 3), o = n * 10;
    for (let k = 0; k < 5; k++) { let a = 0; for (let j = 0; j < n; j++) { a = (a + (b[k * n + j] | b[(k + 5) * n + j] << 8)) & 65535; if (k < 3) P[j * 3 + k] = q.lo[k] + a / 65535 * (q.hi[k] - q.lo[k]); else uv[j * 2 + k - 3] = a / 65535; } }
    for (let k = 0; k < 3; k++) for (let j = 0; j < n; j++) { c[j * 3 + k] = Math.pow(b[o + k * n + j] / 255, 2); N[j * 3 + k] = (b[o + (k + 3) * n + j] - 128) / 127; }
    const e = o + n * 6, wide = n > 65535 ? 4 : 2, ix = new Uint32Array(q.t * 3); for (let k = 0; k < 3; k++) for (let j = 0; j < q.t; j++) { const a = e + (k * q.t + j) * wide; ix[j * 3 + k] = b[a] | b[a + 1] << 8 | (wide > 2 ? b[a + 2] << 16 : 0); }
    g.setAttribute('position', new BufferAttribute(P, 3)); g.setAttribute('uv', new BufferAttribute(uv, 2)); g.setAttribute('aC', new BufferAttribute(c, 3)); g.setAttribute('normal', new BufferAttribute(N, 3)); g.setIndex(new BufferAttribute(ix, 1)); g.computeBoundingSphere(); return g;
  };
  const rooms = AS.rooms.map((q, i) => {
    const g = geo(q);
    const ce = CELL[i] || [0, 0];
    const m = new Mesh(g, new ShaderMaterial({ uniforms: Object.assign({ uL: { value: pic(q.l) }, uK: { value: q.k }, uE: { value: i < 6 ? cubes[i].texture : null }, uC: { value: new Vector3(ce[0], 0, -ce[1]) }, uG: { value: 0 } }, U),
      vertexShader: 'attribute vec3 aC; varying vec3 vC, vW, vN; varying vec2 vU; void main(){ vC = aC; vU = uv; vW = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform sampler2D uL; uniform float uK, uG; uniform vec3 uC; varying vec3 vC, vW, vN; varying vec2 vU; ${SKY} ${CAU} ${BOX} ${i < 6 ? 'uniform samplerCube uE;' : ''}
        void main(){ vec3 l = texture2D(uL, vec2(vU.x, vU.y)).rgb; l = l * l * uK; vec3 c = vC * l, N = normalize(vN), v = normalize(vW - cameraPosition);
          ${i === 1 ? `{ vec3 q = vW - uC; float in_ = step(abs(q.x), 7.02) * step(abs(q.z), 7.02) * step(q.y, 7.9); float dp = smoothstep(.1, -.5, q.y), up = exp(-max(q.y, 0.) * .55) * (1. - abs(N.y)); vec2 p = N.y > .5 ? q.xz * .30 : vec2(dot(q.xz, vec2(-N.z, N.x)), q.y * .8) * .26; float k = cau(p + sin(uT * .15) * .05); k = k * k; c += vC * k * in_ * (dp * 2.4 + up * .9) * vec3(.7, 1., 1.15); }` : ''}
          ${i < 6 ? `if (uG > .5 && N.y > .9 && vW.y < 5.2 && vW.y > -.05) { vec3 r = reflect(v, N); float f = .05 + .55 * pow(1. - max(dot(-v, N), 0.), 4.); c += textureLod(uE, boxed(vW, r, uC) * vec3(-1., 1., 1.) , 2.).rgb * f * .75; }` : `float d = length(vW.xz - vec2(16., -8.)); ${cfg.ground || ''} c = mix(c, skyC(normalize(vec3(v.x, .0, v.z))), smoothstep(${(cfg.haze || [24, 58]).map(v => v.toFixed(1)).join(', ')}, d));`}
          gl_FragColor = vec4(c, 1.); }` }));
    m.frustumCulled = false; scene.add(m); return m;
  });
  const sky = new Mesh(new SphereGeometry(300, 32, 16), new ShaderMaterial({ side: BackSide, depthWrite: false, vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: `varying vec3 vP; ${SKY} void main(){ gl_FragColor = vec4(skyC(normalize(vP)), 1.); }` })); sky.renderOrder = -1; scene.add(sky);

  /* ---------- 움직이는 것들: 방의 빛을 비추는 매끈한 재질 ---------- */
  const hex = h => new Color(h), live = CELL.map(() => new Group()); live.forEach(g => scene.add(g));
  const shine = (i, c, o) => new MeshStandardMaterial(Object.assign({ color: hex(c), emissive: hex(c), emissiveIntensity: o && o.metalness ? .04 : .46, roughness: .16, metalness: 0, envMap: cubes[i].texture, envMapIntensity: 1.25 }, o));
  const ball = new SphereGeometry(1, 48, 32), blobT = new ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, vertexShader: 'varying vec2 v; void main(){ v = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 v; uniform float uA; void main(){ float r = length(v); gl_FragColor = vec4(.03, 0., .06, uA * pow(max(1. - r, 0.), 1.6)); }', uniforms: { uA: { value: .62 } } });
  const add = (i, geo, mat, x, y, z, s = 1) => { const m = new Mesh(geo, mat); m.position.copy(V(x, y, z)); m.scale.setScalar(s); live[i].add(m); return m; };
  const blob = (i, x, y, z, r) => { const m = new Mesh(new PlaneGeometry(2, 2), blobT.clone()); m.rotation.x = -Math.PI / 2; m.position.copy(V(x, y, z + .012)); m.scale.setScalar(r); live[i].add(m); return m; };
  /* 물(1번 방) */
  const water = new Mesh(new PlaneGeometry(12, 8.2, 1, 1), new ShaderMaterial({ transparent: true, depthWrite: false, uniforms: Object.assign({ uE: { value: cubes[1].texture }, uC: { value: new Vector3(16, 0, 0) } }, U), vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `varying vec3 vW; uniform samplerCube uE; uniform vec3 uC; uniform vec3 uRip[5]; ${CAU} ${BOX} void main(){ vec2 p = vW.xz; vec2 g = vec2(0.); for (int i = 0; i < 7; i++) { float a = float(i) * 2.4 + .6, k = 1.3 + float(i) * 1.15; vec2 d = vec2(cos(a), sin(a)); g += d * cos(dot(p, d) * k + uT * (.9 + float(i) * .22)) * .030; }
      for (int i = 0; i < 5; i++) { float t = uT - uRip[i].z; if (t > 0. && t < 5.) { vec2 d = p - uRip[i].xy; float r = length(d) + .001; g += d / r * cos((r - t * 1.5) * 7.) * exp(-abs(r - t * 1.5) * 2.2) * exp(-t * .9) * .34; } }
      vec3 N = normalize(vec3(-g.x, 1., -g.y)), v = normalize(vW - cameraPosition), r = reflect(v, N); r.y = abs(r.y); float f = .03 + .97 * pow(1. - max(dot(-v, N), 0.), 5.); vec3 c = textureLod(uE, boxed(vW, r, uC) * vec3(-1., 1., 1.), .5).rgb; vec3 h = normalize(vec3(-.45, .92, -.38) - v); float s = pow(max(dot(N, h), 0.), 260.) * 5.;
      gl_FragColor = vec4(c * f * 1.25 + vec3(.05, .42, .95) * .16 + s, clamp(f + .30 + s, 0., 1.)); }` })); water.rotation.x = -Math.PI / 2; water.position.copy(V(16, -1.9, -.16)); live[1].add(water);
  if (cfg.prepare) cfg.prepare({ geo, cubes, U });
  /* 3번 방에 쏟아지는 것 */
  const BN = AS.balls.n, BF = AS.balls.f, bq = (() => { const b = un(AS.balls.g), d = new Int16Array(b.buffer, b.byteOffset, BN * BF * 3), o = new Float32Array(BN * BF * 3); for (let a = 0; a < 3; a++) for (let i = 0; i < BN; i++) { let s = 0; for (let f = 0; f < BF; f++) { s = s + d[(a * BN + i) * BF + f]; s = (s << 16) >> 16; o[(f * BN + i) * 3 + a] = s / 1000; } } return o; })();
  const pile = cfg.pile({ shine, hex, BN, live }), kick = new Float32Array(BN * 2), O = new Object3D(); pile.instanceMatrix.setUsage(DynamicDrawUsage); pile.frustumCulled = false; live[3].add(pile);
  let pour = BF - 1;
  const tick = cfg.build({ geo, add, blob, shine, ball, live, cubes, rooms, scene, U, V, hex, un, clamp, mix, sm, SKY, BOX, CAU, cam, ray: new Raycaster(), CELL });

  /* 빛줄기 속의 먼지 */
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const dg = new BufferGeometry(), dp = new Float32Array(900 * 3), ds = new Float32Array(900); for (let i = 0; i < 900; i++) { const c = CELL[i % 6]; dp.set([c[0] + (rnd() - .5) * 13, .4 + rnd() * 7, -c[1] - (rnd() - .5) * 13], i * 3); ds[i] = rnd(); } dg.setAttribute('position', new BufferAttribute(dp, 3)); dg.setAttribute('aS', new BufferAttribute(ds, 1));
  const dust = new Points(dg, new ShaderMaterial({ transparent: true, depthWrite: false, uniforms: Object.assign({ uP: { value: 1 } }, U), vertexShader: 'attribute float aS; uniform float uT, uP; varying float vA; void main(){ vec3 p = position + vec3(sin(uT * .2 + aS * 40.), sin(uT * .13 + aS * 90.), cos(uT * .17 + aS * 60.)) * .5; vec4 m = viewMatrix * vec4(p, 1.); vA = (.35 + .65 * aS) * smoothstep(.6, 2., -m.z) * smoothstep(16., 7., -m.z); gl_PointSize = uP * (14. + 22. * aS) / max(-m.z, .5); gl_Position = projectionMatrix * m; }', fragmentShader: 'varying float vA; void main(){ float r = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(1., .97, .9, vA * .5 * smoothstep(1., .2, r)); }' })); dust.frustumCulled = false; scene.add(dust);

  /* 방 가운데에서 여섯 면을 찍어 반사에 쓴다 */
  const cc = cubes.map(t => new CubeCamera(.1, 200, t)); let probed = false;
  function probe() { live.forEach(g => { g.visible = false; }); dust.visible = false; cc.forEach((c, i) => { c.position.copy(V(CELL[i][0], CELL[i][1], 2.4)); c.update(R, scene); }); live.forEach(g => { g.visible = true; }); dust.visible = true; rooms.forEach(r => { r.material.uniforms.uG.value = 1; }); probed = true; }

  /* ---------- 화면 다듬기: 번짐, 날아갈 때의 속도감, 색 ---------- */
  const rt = (o) => new WebGLRenderTarget(8, 8, Object.assign({ type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false }, o)), main = rt({ depthBuffer: true, samples: 4 }), b1 = rt(), b2 = rt(), c1 = rt(), c2 = rt();
  const qc = new OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new Mesh(new PlaneGeometry(2, 2)), qs = new Scene(); quad.frustumCulled = false; qs.add(quad);
  const pass = (fs, u) => new ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: u, vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'varying vec2 vU; ' + fs }), draw = (m, t) => { quad.material = m; R.setRenderTarget(t); R.render(qs, qc); };
  const mBlur = pass('uniform sampler2D uA; uniform vec2 uV; uniform float uCut; void main(){ vec3 c = vec3(0.); float s = 0.; for (int i = -5; i <= 5; i++) { float w = exp(-float(i * i) / 11.); vec3 q = min(texture2D(uA, vU + uV * float(i)).rgb, vec3(8.)); if (uCut > 0.) q = max(q - uCut, 0.); c += q * w; s += w; } gl_FragColor = vec4(c / s, 1.); }', { uA: { value: null }, uV: { value: new Vector2() }, uCut: { value: 0 } });
  const blur = (a, b, x, y, cut) => { mBlur.uniforms.uA.value = a.texture; mBlur.uniforms.uV.value.set(x / b.width, y / b.height); mBlur.uniforms.uCut.value = cut || 0; draw(mBlur, b); };
  const mOut = pass(`uniform sampler2D uA, uB, uC; uniform float uExp, uT; void main(){ vec3 c = texture2D(uA, vU).rgb;
      c += texture2D(uB, vU).rgb * .16 + texture2D(uC, vU).rgb * .20; c *= uExp; float m = max(c.r, max(c.g, c.b)) + 1e-5, t = m < .5 ? m : .5 + .5 * (1. - exp(-(m - .5) * 1.7)); c = mix(c * t / m, vec3(t), .02 + .30 * smoothstep(.6, 2.8, m)); vec2 e = vU - .5; c *= 1. - dot(e, e) * .28; c = pow(c, vec3(1. / 2.2)); c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - .5) * .008; gl_FragColor = vec4(c, 1.); }`,
    { uA: { value: main.texture }, uB: { value: b2.texture }, uC: { value: c2.texture }, uExp: { value: 1 }, uT: U.uT });
  let RW = 0; function size() { const k = (window.deckQ ? .5 : 1) * (window.deckRes || 1), w = Math.round(W * k), h = Math.round(H * k); if (w === RW) return; RW = w; R.setPixelRatio(1); R.setSize(w, h, false); main.samples = window.deckQ ? 0 : 4; main.setSize(w, h); [[b1, 4], [b2, 4], [c1, 12], [c2, 12]].forEach(([t, d]) => t.setSize(Math.max(8, Math.round(w / d)), Math.max(8, Math.round(h / d)))); dust.material.uniforms.uP.value = h / 1080; }
  size(); addEventListener('deck-quality', () => { RW = 0; size(); });

  /* ---------- 카메라 ---------- */
  const S = { t: 1 }; let cur = 0, room = 0, off = 0, path = null, from = null, to = null, seatN = 0, px = .5, py = .5, yaw = 0, pit = 0, yawT = 0, pitT = 0, on = false, tw = null, expo = 1, high = 0;
  const seat = (i, air) => { const q = air ? AIR : SEAT[i % 6][Math.floor(i / 6) % 2], p = V(q[0], q[1], q[2]), t = V(q[3], q[4], q[5]).sub(p); return { p, az: Math.atan2(t.x, -t.z), el: Math.asin(t.y / t.length()), room: i % 6, air: !!air }; };
  const near = (a, b) => { while (b - a > Math.PI) b -= 2 * Math.PI; while (a - b > Math.PI) b += 2 * Math.PI; return b; };
  /* 길은 멈추는 곳 없이 곡선 하나. 이웃 방으로 갈 때는 문 한가운데를 거의 똑바로 지나는 곡선 가운데 가장 덜 휘는 것을 고르고, 하늘로 드나들 때는 천장 구멍 쪽으로 휜다 */
  const ease5 = (a, b, v) => { v = clamp((v - a) / (b - a)); return v * v * v * (v * (v * 6 - 15) + 10); };
  function gate(a, b, q) {      /* a → 문 q → b */
    const d = V(q[0], q[1], 2.45), az = Math.atan2(q[2], q[3]), A = new Vector3(), B = new Vector3(), g = new Vector3(), p = new Vector3(), p1 = new Vector3(), p2 = new Vector3(), len = a.p.distanceTo(d) + b.p.distanceTo(d); let best = null, low = 1e9;
    for (let s = .3; s < .86; s += .05) for (let k = .7; k < 2.3; k += .2) for (let w = -.24; w < .25; w += .08) {
      g.set(Math.sin(az + w), 0, -Math.cos(az + w)).multiplyScalar(k * len); const r = 1 - s;      /* B(s) = d, B'(s) = g 를 풀면 조절점 둘이 정해진다 */
      A.copy(d).addScaledVector(a.p, -r * r * r).addScaledVector(b.p, -s * s * s).divideScalar(3 * r * s); B.copy(g).addScaledVector(a.p, 3 * r * r).addScaledVector(b.p, -3 * s * s).divideScalar(3);
      /* A = r·p1 + s·p2,  B = (r² − 2rs)·p1 + (2rs − s²)·p2 */
      const m = r * r - 2 * r * s, n = 2 * r * s - s * s, D = r * n - s * m; if (Math.abs(D) < 1e-4) continue;
      p1.copy(A).multiplyScalar(n).addScaledVector(B, -s).divideScalar(D); p2.copy(B).multiplyScalar(r).addScaledVector(A, -m).divideScalar(D);
      let e = w * w * 6, px0 = a.p.x, pz0 = a.p.z, ux = 0, uz = 0;
      for (let i = 1; i <= 24; i++) { const t = i / 24, o = 1 - t; p.copy(a.p).multiplyScalar(o * o * o).addScaledVector(p1, 3 * o * o * t).addScaledVector(p2, 3 * o * t * t).addScaledVector(b.p, t * t * t); const x = p.x - px0, z = p.z - pz0, l = Math.hypot(x, z) + 1e-6; if (i > 1) { const c = Math.hypot(x / l - ux, z / l - uz); e += c * c / l; } e += l * .02; ux = x / l; uz = z / l; px0 = p.x; pz0 = p.z; }
      if (e < low) { low = e; best = [p1.clone(), p2.clone(), s]; }
    }
    const c = new CubicBezierCurve3(a.p, best[0], best[1], b.p), L = c.getLengths(200); const td = L[Math.round(best[2] * 200)] / L[200], slow = clamp(Math.log(1 - td) / Math.log(.58), 1, 2.4), ud = 1 - Math.pow(1 - td, 1 / slow);      /* slow: 문을 지난 뒤에 시간을 더 써서 고개를 천천히 돌린다 */
    return { c, slow, xd: Math.acos(1 - 2 * ud) / Math.PI, turn: Math.abs(near(az, b.az) - az), az, far: d.clone().add(new Vector3(q[2], 0, -q[3]).multiplyScalar(5)), a, b };
  }
  function route(a, b, i, j) {
    let step = !a.air && !b.air && i !== j ? ((j - i + 6) % 6 === 1 ? 1 : (i - j + 6) % 6 === 1 ? -1 : 0) : 0;
    if (step) { const q = DOOR[step > 0 ? a.room : b.room], back = r => (r.p.x - q[0]) * q[2] + (-r.p.z - q[1]) * q[3]; if (back(step > 0 ? a : b) > -.8 || back(step > 0 ? b : a) < .8) step = 0; else return { step, g: step > 0 ? gate(a, b, q) : gate(b, a, q) }; }      /* 뒤로 갈 때는 온 길을 그대로 되감는다 */
    const c = new Vector3().addVectors(a.p, b.p).multiplyScalar(.5); if (a.air !== b.air) { const h = HOLE[a.air ? b.room : a.room], r = a.air ? b : a; c.set(mix(r.p.x, h[0], 1.7), 15, mix(r.p.z, -h[1], 1.7)); }
    return { step: 0, c: new QuadraticBezierCurve3(a.p, c, b.p) };
  }
  /* 카메라는 길 위의 자리를 부드럽게 뒤따른다. 이동 중에 또 넘겨도 멈칫하거나 꺾이지 않는다 */
  const F1 = { p: new Vector3(), az: 0, el: 0 }, F2 = { p: new Vector3(), az: 0, el: 0 }; let snap = true, dtc = 0;
  function follow(az, el) {
    const k = snap ? 1 : 1 - Math.exp(-dtc * 8); snap = false; az = near(F2.az, az);
    F1.p.lerp(v1, k); F1.az += (near(F1.az, az) - F1.az) * k; F1.el += (el - F1.el) * k; F2.p.lerp(F1.p, k); F2.az += (near(F2.az, F1.az) - F2.az) * k; F2.el += (F1.el - F2.el) * k; v1.copy(F2.p);
  }
  function place() {
    const t = clamp(S.t); let az = to.az, el = to.el;
    if (path && t < 1) {
      if (path.g) {      /* 다가가며 문 너머 정면을 보고, 문을 지난 뒤에 다음 구도로 돈다 */
        const g = path.g, u = path.step < 0 ? 1 - t : t, x = Math.acos(1 - 2 * u) / Math.PI; g.c.getPointAt(1 - Math.pow(1 - u, g.slow), v1); const i = ease5(0, g.xd * .92, x), o = ease5(g.xd - LEAD, 1, x), f = g.az + (near(g.az, Math.atan2(g.far.x - v1.x, v1.z - g.far.z)) - g.az) * (1 - ease5(g.xd * .3, g.xd, x));
        const A = near(f, g.a.az), B = near(f, g.b.az); az = A + (f - A) * i + (B - f) * o; el = g.a.el * (1 - i) + g.b.el * o;
      } else { path.c.getPointAt(t, v1); az = mix(from.az, near(from.az, to.az), t); el = mix(from.el, to.el, t); }
    } else { v1.copy(to.p); }
    follow(az, el); az = F2.az; el = F2.el; high = v1.y;
    if (S.t >= 1) room = to.room; else if (high < 9) { let k = 0, best = 1e9; CELL.forEach((c, q) => { const d = Math.max(Math.abs(v1.x - c[0]), Math.abs(-v1.z - c[1])); if (d < best) { best = d; k = q; } }); room = k; }
    /* 도착하면 멈춰 있다. 커서를 따라 흔들리지 않고, 빈 곳을 끌 때만 고개를 돌린다 */
    az += yaw; el = clamp(el + pit, -1.35, 1.2); cam.position.copy(v1);
    cam.fov = (to.air ? mix(50, 40, sm(.5, 1, S.t)) : 50); cam.lookAt(v2.set(cam.position.x + Math.sin(az) * Math.cos(el), cam.position.y + Math.sin(el), cam.position.z - Math.cos(az) * Math.cos(el))); cam.setViewOffset(W, H, -W * off, 0, W, H); cam.updateMatrixWorld();
  }
  /* ---------- 장면 ---------- */
  let T = 6, TP = 6, ri = 0, lastR = 0; const ray = new Raycaster(), M4 = new Matrix4(), hitP = new Vector3();
  const splash = (x, z) => { U.uRip.value[ri].set(x, z, T); ri = (ri + 1) % 5; lastR = T; };
  function props(dt) {
    if (!window.deckLoop) TP = T;      /* 그림 몇 장으로 나눠 담을 때(--pptx-motion)는 물만 흐르고 떠다니는 것은 멈춘다. 안 그러면 여러 개로 겹쳐 보인다 */
    tick(TP, dt, { room, t: S.t, to: to.room, out: high > 7.5, aim: on && S.t >= 1 && !to.air ? [px * 2 - 1, 1 - py * 2] : null });
    if (pour < BF - 1 && S.t > .3) pour = Math.min(BF - 1, pour + dt * 20); const f = Math.floor(pour), g = Math.min(BF - 1, f + 1), w = pour - f;
    for (let i = 0; i < BN; i++) { kick[i * 2 + 1] -= dt * 14; kick[i * 2] += kick[i * 2 + 1] * dt; if (kick[i * 2] < 0) { kick[i * 2] = 0; kick[i * 2 + 1] = kick[i * 2 + 1] < -1.4 ? -kick[i * 2 + 1] * .42 : 0; } const a = (f * BN + i) * 3, b = (g * BN + i) * 3; O.position.set(32 + mix(bq[a], bq[b], w), mix(bq[a + 2], bq[b + 2], w) + kick[i * 2], -16 - mix(bq[a + 1], bq[b + 1], w)); O.scale.setScalar(AS.balls.r[i] / 1000); if (cfg.tumble) O.rotation.set(i * 1.7 + (BF - 1 - pour) * .13 * (1 + i % 3), i * 2.3, i * .9 + (BF - 1 - pour) * .09); O.updateMatrix(); pile.setMatrixAt(i, O.matrix); } pile.visible = pour > 0; pile.instanceMatrix.needsUpdate = true;
    /* 커서: 물 위를 지나면 물결, 공 위를 지나면 튀어 오름 */
    if (on && S.t >= 1 && !to.air) { ray.setFromCamera({ x: px * 2 - 1, y: 1 - py * 2 }, cam); if (room === 1) { const o = ray.ray.origin, d = ray.ray.direction, k = (-.16 - o.y) / d.y; if (k > 0) { hitP.copy(o).addScaledVector(d, k); if (Math.abs(hitP.x - 16) < 6 && hitP.z > -2.2 && hitP.z < 6 && T - lastR > .28) splash(hitP.x, hitP.z); } }
      if (room === 3 && pour >= BF - 1) { for (let i = 0; i < BN; i++) { if (kick[i * 2] > 0) continue; pile.getMatrixAt(i, M4); hitP.setFromMatrixPosition(M4); if (ray.ray.distanceSqToPoint(hitP) < Math.pow(AS.balls.r[i] / 1000 * .8, 2) && hitP.y > .9) { kick[i * 2 + 1] = 3.4 + (i % 5) * .5; kick[i * 2] = .001; } } } }
    else if (room === 1 && T - lastR > 2.6) splash(12.5 + rnd() * 7, 1 + rnd() * 3.5);
  }
  let last = performance.now(), paused = false;
  function render(now) {
    const dt = clamp((now - last) / 1000, 0, .05); last = now; T += RM ? dt * .2 : dt; U.uT.value = T;
    yaw += (yawT - yaw) * Math.min(1, dt * 6); pit += (pitT - pit) * Math.min(1, dt * 6);
    dtc = dt; if (!window.deckLayer) place();      /* 층 그림끼리는 카메라가 조금도 움직이지 않게 */
    const e = high > 8.5 ? .40 : EXPO[room]; expo += (e - expo) * (S.t >= 1 && window.deckHold ? 1 : Math.min(1, dt * 3.4)); props(dt);
    if (!window.deckSkip) paint();
  }
  function paint() {
    if (left || !probed) return; size(); if (window.deckLayer === 'key') { R.setRenderTarget(null); R.setClearColor(0, 1); R.clear(); return; }      /* 이 테마에는 구름 층이 없다 */
    const out = high > 7.5; live.forEach((g, i) => { g.visible = out || S.t < 1 || i === room || Math.hypot(CELL[i][0] - CELL[room][0], CELL[i][1] - CELL[room][1]) < 17; }); dust.visible = !out; sky.position.copy(cam.position);
    R.setRenderTarget(main); R.clear(); R.render(scene, cam); if (!window.deckQ || !b1.done) { blur(main, b1, 1, 0, .75); blur(b1, b2, 0, 1); blur(b2, c1, 1.2, 0); blur(c1, c2, 0, 1.2); }
    mOut.uniforms.uExp.value = expo; draw(mOut, null);
  }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(now) { requestAnimationFrame(loop); if (document.hidden || paused || window.deckHold) { last = now; return; } render(now); }
  const land = () => { S.t = 1; path = null; from = to; };
  window.spacesWorld = {
    /* 장 i 의 방으로. wide 글이 가운데인 장 · air 집 전체를 내려다봄 */
    go(i, { wide, air, instant, cut } = {}) {
      const b = seat(i, air), o = wide || air ? 0 : .07; yawT = pitT = 0; if (!cut) { if (tw) tw.kill(); if (window.gsap) gsap.killTweensOf(cv); }
      const near6 = !to || air || to.air || [0, 1, 5].includes(((i % 6) - room + 6) % 6);
      if (to && !instant && !RM && window.gsap && !near6) {      /* 멀리 건너뛸 때: 날지 않고 부드럽게 바뀐다 */
        slow(); tw = gsap.timeline().to(cv, { opacity: 0, duration: .55, ease: 'sine.inOut' }).add(() => this.go(i, { wide, air, instant: true, cut: true })).to(cv, { opacity: 1, duration: .9, ease: 'sine.inOut' }); return;
      }
      if (cut) ; else if (window.gsap && !instant && !left && +cv.style.opacity < 1) gsap.to(cv, { opacity: 1, duration: .5 }); else cv.style.opacity = left ? 0 : 1;
      if (!to || instant || !window.gsap || RM) { to = b; land(); snap = true; cur = i; off = o; yaw = pit = 0; room = b.room; expo = air ? .40 : EXPO[room]; pour = BF - 1; if (window.deckHold) again(); return; }
      from = S.t < 1 ? { p: F2.p.clone(), az: F2.az, el: F2.el, room, air: high > 8 } : to; const lone = S.t < 1 && from.room !== cur % 6; to = b; path = route(from, b, lone ? from.room : cur, i); cur = i; S.t = 0; if (b.room === 3 && !air) pour = 0;
      tw = gsap.to(S, { t: 1, duration: path.g ? (path.g.turn > .7 ? 7.6 : 6.4) : 5.8, ease: 'sine.inOut', onComplete: land }); const w = { v: off }; gsap.to(w, { v: o, duration: 5.8, ease: 'sine.inOut', onUpdate() { off = w.v; } });
    },
    pause(v) { paused = !!v; },
    /* 처음 열 때: 하늘에서 집을 내려다보다 천장으로 내려앉음 */
    intro(dur) { const b = to || seat(0); from = seat(cur, true); from.room = b.room; to = b; path = route(from, b, 0, 0); S.t = 0; snap = true; if (tw) tw.kill(); return (tw = gsap.to(S, { t: 1, duration: dur, ease: 'sine.inOut', onComplete: land })); },
    /* 넘기는 길의 k(0–1) 지점에 세움(점검·그림용) */
    seek(k) { if (tw) tw.kill(); S.t = k; snap = true; const h = window.deckHold; again(); expo = high > 8.5 ? .40 : EXPO[room]; window.deckHold = h; },
    step(d) { dtc = d; place(); },
    pointer(x, y) { px = x; py = y; on = true; }, rest() { on = false; px = py = .5; },
    look(dx, dy) { yawT = clamp(yawT - dx * 1.6, -1.3, 1.3); pitT = clamp(pitT + dy * .9, -.5, .5); },
    get at() { return { cur, room, t: S.t, fov: cam.fov, dir: cam.getWorldDirection(v2).toArray(), cam: cam.position.toArray(), yaw: yawT, pour, ready: !left && probed, air: !!(to && to.air), rip: ri }; },
  };
  to = seat(0); land(); requestAnimationFrame(loop);
}
