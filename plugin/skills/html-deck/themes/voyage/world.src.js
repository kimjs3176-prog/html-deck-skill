/* 행성 항해의 우주: 행성·정거장·별자리·우주선이 한 공간에 있는 3D 장면. three.js r170(MIT), 묶는 법: scripts/build_three.sh
   - 단원 하나 = 항성계 하나. 모두 앞쪽(-z)으로 멀리(GAP) 떨어져 한 줄로 놓여, 카메라는 크게 돌지 않고 앞으로만 난다
   - 단원이 바뀌면 항성간 이동: 천천히 떠나 행성을 스쳐 지나고, 별빛이 길게 늘어난 통로를 지나, 다음 행성이 점에서부터 커진다
   - 같은 단원 안에서는 정거장과 행성 둘레를 조금씩 옮겨 가며(SHOTS) 본다
   - 우주정거장은 표지와 여정 가운데 한 곳에만 있고, 나머지 항성계는 행성과 위성이 주인공이다
   - 별자리는 마지막 장의 연출이다: 하늘을 올려다보면 북두칠성 하나가 별에서 별로 크게 그어진다
   행성의 결은 C++(tools/voyage/planets.cpp → planets.js), 정거장과 우주선은 여기서 도형으로 짜 맞춘다. 커서는 카메라를 움직이지 않는다 */
import {
  WebGLRenderer, Scene, PerspectiveCamera, OrthographicCamera, Mesh, Group, BufferGeometry, BufferAttribute, PlaneGeometry, SphereGeometry, BoxGeometry, CylinderGeometry, TorusGeometry, LatheGeometry, InstancedMesh,
  ShaderMaterial, MeshStandardMaterial, MeshBasicMaterial, DirectionalLight, WebGLRenderTarget, HalfFloatType, CanvasTexture, Texture, RepeatWrapping, LinearFilter, LinearMipmapLinearFilter, SRGBColorSpace, PMREMGenerator, AdditiveBlending, CustomBlending, OneFactor, OneMinusSrcAlphaFactor,
  Vector2, Vector3, Color, Object3D, Points, BackSide, DoubleSide, PCFSoftShadowMap,
} from 'three';

(function () {
  const cv = document.getElementById('vy3d'), AS = window.VOYAGE_ASSETS; if (!cv) return;
  if (!AS || document.documentElement.classList.contains('flat') || new URLSearchParams(location.search).has('flat')) { cv.style.display = 'none'; return; }
  let R; try { R = new WebGLRenderer({ canvas: cv, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); }
  catch (e) { console.warn('WebGL 없음 — 지도 배경', e); cv.style.display = 'none'; return; }
  const W = 1920, H = 1080, GAP = 1400, TAU = Math.PI * 2, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), mix = (a, b, t) => a + (b - a) * t, soft = t => t * t * t * (t * (t * 6 - 15) + 10), ss = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
  let sd = 11; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647, rr = (a, b) => a + rnd() * (b - a);
  R.setPixelRatio(1); R.autoClear = false; R.shadowMap.enabled = true; R.shadowMap.type = PCFSoftShadowMap; cv.style.opacity = 0; cv.style.transition = 'opacity .8s';
  const scene = new Scene(), cam = new PerspectiveCamera(40, W / H, .1, 2600), dome = new Group(); scene.add(dome);

  /* ---------- 여정: 항성계마다 행성의 자리·크기·결, 정거장 자리, 빛, 하늘빛 ---------- */
  /* 항성계마다 구도가 다르다: 0 행성과 정거장 · 1 화면 오른쪽을 가득 채운 거대 행성 · 2 낮은 궤도의 지평선 · 3 고리까지 한눈에 들어오는 먼 행성 · 4 머리 위를 덮은 행성 · 5 가까운 고리 행성과 먼 짝 행성
     b 우주선 자리, t 우주선 자세(위아래·좌우·기울기), m 위성 */
  const KIT = [
    { p: [25, -9, -52], r: 19, k: 1, c: '#3FA9F5', s: [6.2, 2.4, -24], o: [.42, -.72, .16], h: ['#3B5BFF', '#FF7A55'], b: [3.2, -1.85, -8.4], t: [.30, .42, -.14], m: [] },
    { p: [37, 3, -46], r: 33, k: 0, c: '#FF8A4C', s: [-8.5, 4.2, -33], o: [.3, .8, -.2], h: ['#FF6A3D', '#7A4DFF'], b: [2.7, -3.5, -15], t: [.16, 1.05, -.10], m: [[2.4, 4.6, -30, .85, '#D8C3AE']] },
    { p: [10, -76, -66], r: 64, k: 1, c: '#37B6E8', s: [9.6, 3.4, -33], o: [-.35, -1.05, .1], h: ['#1FA7C9', '#5B6BFF'], b: [4.3, -1.7, -11.5], t: [.10, .78, -.06], m: [[-10, 17, -80, 2.2, '#C9D0D6']] },
    { p: [16, 3.5, -70], r: 10.5, k: 0, c: '#D9A7FF', g: 1, s: [6.6, -4.6, -32], o: [.9, -.35, .3], h: ['#9A5BFF', '#FF6FA8'], b: [.9, -2.55, -13.5], t: [.20, -.34, .08], m: [[35, 16, -84, 2.3, '#C7C2D8'], [-3, -9, -78, 1.3, '#E0C9B0']] },
    { p: [22, 31, -48], r: 31, k: 2, c: '#9FC7B6', s: [7.6, -3, -29], o: [.55, -1.15, -.1], h: ['#2FBF8F', '#3A7BFF'], b: [3.9, -1.95, -10.5], t: [.42, .30, -.20], m: [[9, -9, -66, 2.6, '#B7C7D6']] },
    { p: [24, -22, -46], r: 18, k: 0, c: '#C4924A', g: 1, s: [-9, 4.6, -34], o: [.5, .6, .1], h: ['#FFB03A', '#E0526F'], b: [5.0, 1.0, -13.5], t: [.05, -.62, .12], m: [[21, 17, -104, 6.5, '#D98F6B']] },
  ], END = { p: [13, -35, -56], r: 30, k: 1, c: '#4FB2FF', h: ['#5B6BFF', '#FF8A5C'], l: [.62, .40, -.68], up: 7, b: [2.3, -2.95, -17], t: [.24, -.12, -.06], m: [] };
  /* 같은 단원 안의 눈자리. x y z 자리, a 좌우·b 위아래로 보는 각(도) */
  const SHOTS = [{ x: 0, y: 0, z: 0, a: 0, b: 0 }, { x: -3.4, y: 1.4, z: -3, a: -5, b: -3 }, { x: 2.6, y: -1, z: -6, a: 4, b: 2.5 }, { x: -2, y: 3, z: -8, a: -7, b: -5 }, { x: 3.6, y: 2, z: -2, a: 6, b: -2 }, { x: -3.6, y: -1.4, z: -7, a: -4, b: 3.5 }];
  const LIGHT = [-.60, .50, .62];
  let SYS = [];
  /* 마지막 장의 별자리 하나, 길잡이 북두칠성: [적경(시), 적위(도), 밝기] 와 잇는 차례. 실제 하늘의 자리를 옮겨 적었다 */
  const SKY = {
    dipper: { s: [[11.06, 61.8, 1.8], [11.03, 56.4, 2.3], [11.90, 53.7, 2.4], [12.26, 57.0, 3.3], [12.90, 56.0, 1.8], [13.40, 54.9, 2.2], [13.79, 49.3, 1.9]], l: [[0, 1], [1, 2], [2, 3], [3, 0], [3, 4], [4, 5], [5, 6]] },
  };

  /* ---------- 하늘: 은하수와 성운은 처음에 한 번 구워 두고, 항성계마다 빛깔만 바꾼다 ---------- */
  const quadCam = new OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new Mesh(new PlaneGeometry(2, 2)), qs = new Scene(); quad.frustumCulled = false; qs.add(quad);
  const pass = (m, t) => { quad.material = m; R.setRenderTarget(t); R.render(qs, quadCam); };
  const VQ = 'varying vec2 vU; void main(){ vU = uv; gl_Position = vec4(position.xy, 0., 1.); }', rt = (w, h, o = {}) => new WebGLRenderTarget(w, h, { type: HalfFloatType, depthBuffer: false, ...o });
  const N3 = `float h3(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
    float n3(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(mix(h3(i), h3(i+vec3(1,0,0)), f.x), mix(h3(i+vec3(0,1,0)), h3(i+vec3(1,1,0)), f.x), f.y), mix(mix(h3(i+vec3(0,0,1)), h3(i+vec3(1,0,1)), f.x), mix(h3(i+vec3(0,1,1)), h3(i+vec3(1,1,1)), f.x), f.y), f.z); }
    float fbm(vec3 p){ float s = 0., a = .5; for (int i = 0; i < 7; i++) { s += a * n3(p); p = p * 2.03 + 7.1; a *= .5; } return s; }`;
  const tSky = new WebGLRenderTarget(2048, 1024, { depthBuffer: false, generateMipmaps: true, minFilter: LinearMipmapLinearFilter, wrapS: RepeatWrapping });
  pass(new ShaderMaterial({ depthTest: false, vertexShader: VQ, fragmentShader: `varying vec2 vU; ${N3} void main(){ float a = vU.x * 6.28318, b = (vU.y - .5) * 3.14159; vec3 d = vec3(cos(b) * sin(a), sin(b), cos(b) * cos(a)); vec3 w = vec3(fbm(d * 2.1 + 3.), fbm(d * 2.1 + 11.), fbm(d * 2.1 + 19.)) - .5; float lat = dot(d, normalize(vec3(.42, .86, .28))) + w.x * .22;
    float band = exp(-lat * lat * 22.), dust = smoothstep(.42, .68, fbm(d * 6. + w * 2.4)) * exp(-lat * lat * 90.); float n1 = smoothstep(.46, .82, fbm(d * 2.4 + w * 2.8 + 4.)), n2 = smoothstep(.47, .84, fbm(d * 2.2 - w * 3. + 31.)); gl_FragColor = vec4(band * (.45 + .9 * fbm(d * 9. + w)), dust, n1, n2); }` }), tSky);
  const SU = { uS: { value: tSky.texture }, uA: { value: new Color() }, uB: { value: new Color() }, uV: { value: 1 } };
  const sky = new Mesh(new SphereGeometry(1000, 48, 32), new ShaderMaterial({ side: BackSide, depthWrite: false, depthTest: false, uniforms: SU, vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform sampler2D uS; uniform vec3 uA, uB; uniform float uV; varying vec3 vD; void main(){ vec3 d = normalize(vD); vec2 u = vec2(atan(d.x, d.z) / 6.28318 + 1., asin(d.y) / 3.14159 + .5); vec4 s = textureGrad(uS, u, vec2(.0003, 0.), vec2(0., .0003));
      vec3 c = vec3(.0035, .0045, .011) + s.r * mix(vec3(.10, .115, .17), vec3(.19, .14, .10), s.r) * (1. - .78 * s.g) * .55; c += uA * s.b * s.b * .17 + uB * s.a * s.a * .13 + (uA + uB) * s.b * s.a * .12; gl_FragColor = vec4(c * uV, 1.); }` })); sky.renderOrder = -20; dome.add(sky);
  /* 별: 은하수 둘레에 더 많다. 밝은 별은 십자 빛살 */
  const PX = { value: 1 }, UT = { value: 0 }, SV = { value: 1 }, NS = 6500; { const P = new Float32Array(NS * 3), C = new Float32Array(NS * 3), A = new Float32Array(NS * 2), ax = new Vector3(.42, .86, .28).normalize(), v = new Vector3(), c = new Color(), tint = ['#9DB8FF', '#CFDcFF', '#FFFFFF', '#FFF1DC', '#FFD0A0'];
    for (let i = 0; i < NS; i++) { do { v.set(rr(-1, 1), rr(-1, 1), rr(-1, 1)); } while (v.lengthSq() > 1 || v.lengthSq() < .01); v.normalize(); if (i % 5 < 3) v.addScaledVector(ax, -v.dot(ax) * rr(.55, 1)).normalize(); P.set([v.x * 950, v.y * 950, v.z * 950], i * 3); c.set(tint[rnd() * 5 | 0]); C.set([c.r, c.g, c.b], i * 3); const m = Math.pow(rnd(), 9); A.set([m, rnd() * TAU], i * 2); }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(P, 3)); g.setAttribute('aC', new BufferAttribute(C, 3)); g.setAttribute('aM', new BufferAttribute(A, 2));
    const m = new Points(g, new ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, blending: AdditiveBlending, uniforms: { uPx: PX, uT: UT, uV: SV }, vertexShader: 'attribute vec3 aC; attribute vec2 aM; uniform float uPx, uT, uV; varying vec3 vC; varying float vM; void main(){ vM = aM.x; vC = aC * (.16 + 1.5 * aM.x + .12 * fract(aM.y * 7.)) * (1. + .22 * sin(uT * (.6 + fract(aM.y * 3.)) + aM.y)) * uV; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); gl_PointSize = (2.6 + 30. * aM.x) * uPx; }',
      fragmentShader: 'varying vec3 vC; varying float vM; void main(){ vec2 p = gl_PointCoord * 2. - 1.; float r = length(p), k = mix(2.2, 26., vM), a = exp(-r * r * k) + vM * .35 * (exp(-abs(p.x) * 46.) + exp(-abs(p.y) * 46.)) * max(0., 1. - r); gl_FragColor = vec4(vC * a * smoothstep(1., .8, r), 1.); }' })); m.renderOrder = -19; m.frustumCulled = false; dome.add(m); }
  /* 별자리 하나: 빛나는 점과, 차례로 그어지는 가는 선. 하늘(dome)의 정한 방향에 붙는다 */
  function constellation(key, size) {
    const { s, l } = SKY[key], dc = s.reduce((a, q) => a + q[1], 0) / s.length, rc = s.reduce((a, q) => a + q[0], 0) / s.length, k = Math.cos(dc * Math.PI / 180), xy = s.map(q => [-(q[0] - rc) * 15 * k, q[1] - dc]), m = Math.max(...xy.flat().map(Math.abs)), g = new Group(), prog = { value: 0 }, show = { value: 1 }, pts = xy.map(([a, b]) => [a / m * size, b / m * size]);
    const P = [], A = [], I = []; const put = (x, y, q) => { P.push(x, y, 0); A.push(...q); };
    l.forEach(([a, b], i) => { const [x0, y0] = pts[a], [x1, y1] = pts[b], L = Math.hypot(x1 - x0, y1 - y0), nx = -(y1 - y0) / L, ny = (x1 - x0) / L, w = 1.9, c = .055 * size / L, n = P.length / 3; for (const [u, v] of [[0, -1], [0, 1], [1, -1], [1, 1]]) { const t = c + (1 - 2 * c) * u; put(x0 + (x1 - x0) * t + nx * v * w, y0 + (y1 - y0) * t + ny * v * w, [(i + u) / l.length, v, 0]); } I.push(n, n + 1, n + 2, n + 2, n + 1, n + 3); });
    pts.forEach(([x, y], i) => { const first = Math.min(...l.map(([a, b], j) => a === i ? j : b === i ? j + 1 : 99)) / l.length, r = size * (.17 - .024 * Math.min(4, s[i][2])), n = P.length / 3; for (const [u, v] of [[-1, -1], [-1, 1], [1, -1], [1, 1]]) put(x + u * r, y + v * r, [u, v, 1 + first]); I.push(n, n + 1, n + 2, n + 2, n + 1, n + 3); });
    const q = new BufferGeometry(); q.setAttribute('position', new BufferAttribute(new Float32Array(P), 3)); q.setAttribute('aQ', new BufferAttribute(new Float32Array(A), 3)); q.setIndex(I);
    const M = new Mesh(q, new ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, side: DoubleSide, blending: AdditiveBlending, uniforms: { uG: prog, uV: show, uT: UT }, vertexShader: 'attribute vec3 aQ; varying vec3 vQ; void main(){ vQ = aQ; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform float uG, uV, uT; varying vec3 vQ; void main(){ vec3 c; if (vQ.z < .5) { float e = exp(-vQ.y * vQ.y * 9.), on = smoothstep(uG + .002, uG - .01, vQ.x), tip = exp(-pow((vQ.x - uG) * 38., 2.)) * step(.001, uG) * step(uG, .999); c = vec3(.45, .68, 1.) * e * on * (.34 + 2.2 * tip); } else { float r = length(vQ.xy), on = smoothstep(vQ.z - 1. - .01, vQ.z - 1. + .05, uG + .012); c = (vec3(1., .97, .9) * exp(-r * r * 90.) * 2.6 + vec3(.5, .7, 1.) * (exp(-r * r * 9.) * .22 + .5 * (exp(-abs(vQ.x) * 60.) + exp(-abs(vQ.y) * 60.)) * pow(max(0., 1. - r), 2.))) * (.25 + .75 * on); } gl_FragColor = vec4(c * uV, 1.); }` }));
    M.renderOrder = -18; M.frustumCulled = false; g.add(M); return { g, prog, show };
  }
  const facing = (o, yaw, pitch, turn) => { const c = Math.cos(pitch); o.position.set(Math.sin(yaw) * c, Math.sin(pitch), -Math.cos(yaw) * c).multiplyScalar(900); o.lookAt(0, 0, 0); o.rotateZ(turn || 0); };

  /* ---------- 행성: 화면을 보는 판에 공을 그린다(voyage.js 의 행성과 같은 그림). 빛 방향만 장면마다 다르다 ---------- */
  const TX = AS.k.map(src => { const t = new Texture(), im = new Image(); im.onload = () => { t.image = im; t.wrapS = RepeatWrapping; t.generateMipmaps = false; t.minFilter = t.magFilter = LinearFilter; t.flipY = false; t.needsUpdate = true; some(); }; im.src = src; return t; });
  let left = AS.k.length; const some = () => { if (--left === 0) { cv.style.opacity = 1; if (window.deckHold) again(); } };
  const planetFS = window.VOYAGE_FS.replace(/precision highp float;/, '').replace(/const vec3 L = [^;]+;/, 'uniform vec3 uL; uniform float uF;\n#define L uL\n').replace('void main(){', 'void planet_(){') + ' void main(){ planet_(); vec4 o = gl_FragColor; gl_FragColor = vec4(pow(o.rgb / max(o.a, .001), vec3(2.1)) * o.a * 1.05, o.a) * uF; }';
  function planet(q) {
    const ring = !!q.g, ex = ring ? 2.25 : 1.34, ey = ring ? 1.5 : 1.34, m = new Mesh(new PlaneGeometry(2, 2), new ShaderMaterial({ transparent: true, depthWrite: false, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor, uniforms: { uT: { value: TX[q.k] }, uE: { value: new Vector2(ex, ey) }, uC: { value: new Vector3(...new Color(q.c).toArray().map(v => Math.pow(v, .92))) }, uK: { value: q.k }, uR: { value: ring ? 1 : 0 }, uA: { value: rnd() }, uPx: { value: 500 }, uL: { value: new Vector3(...(q.l || LIGHT)).normalize() }, uF: { value: 1 } }, vertexShader: 'varying vec2 v; void main(){ v = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: planetFS }));
    m.scale.set(q.r * ex, q.r * ey, 1); m.renderOrder = -10; m.userData = { spin: m.material.uniforms.uA.value }; scene.add(m); return m;
  }

  /* ---------- 우주정거장: 도는 바퀴, 몸통, 태양 전지판. 겉면의 이음매와 창은 그림판에 그려 쓴다 ---------- */
  const sheet = (w, h, f, srgb) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new CanvasTexture(c); t.wrapS = t.wrapT = RepeatWrapping; t.anisotropy = 8; if (srgb) t.colorSpace = SRGBColorSpace; return t; };
  const hullT = sheet(512, 512, (x, w, h) => { x.fillStyle = '#DDE0E5'; x.fillRect(0, 0, w, h); for (let i = 0; i < 90; i++) { const a = (rnd() * 8 | 0) * 64, b = (rnd() * 16 | 0) * 32, v = rr(196, 236) | 0; x.fillStyle = `rgb(${v},${v + 3},${v + 8})`; x.fillRect(a, b, 64 * (1 + (rnd() * 2 | 0)), 32); } x.strokeStyle = 'rgba(40,46,58,.55)'; x.lineWidth = 2; for (let a = 0; a <= w; a += 64) { x.beginPath(); x.moveTo(a, 0); x.lineTo(a, h); x.stroke(); } for (let b = 0; b <= h; b += 64) { x.beginPath(); x.moveTo(0, b); x.lineTo(w, b); x.stroke(); } for (let i = 0; i < 70; i++) { x.fillStyle = `rgba(40,46,58,${rr(.12, .42)})`; x.fillRect(rnd() * w, rnd() * h, rr(3, 20), rr(2, 7)); } x.fillStyle = '#E58A3C'; x.fillRect(0, 250, w, 9); }, 1);
  const winT = sheet(512, 512, (x, w, h) => { x.fillStyle = '#000'; x.fillRect(0, 0, w, h); for (const b of [64, 150, 236, 322, 408, 480]) for (let a = 8; a < w; a += 22) if (rnd() < .8) { x.fillStyle = ['#FFD79A', '#FFE9C8', '#BFE2FF'][rnd() * 3 | 0]; x.globalAlpha = rr(.45, 1); x.fillRect(a, b, 12, 16); } x.globalAlpha = 1; }, 1);
  const solT = sheet(512, 256, (x, w, h) => { const g = x.createLinearGradient(0, 0, w, h); g.addColorStop(0, '#142A6B'); g.addColorStop(1, '#0B1740'); x.fillStyle = g; x.fillRect(0, 0, w, h); for (let a = 0; a < w; a += 32) for (let b = 0; b < h; b += 32) { x.fillStyle = `rgba(90,130,255,${rr(0, .22)})`; x.fillRect(a + 2, b + 2, 28, 28); } x.strokeStyle = 'rgba(200,180,120,.75)'; x.lineWidth = 1.6; for (let a = 0; a <= w; a += 32) { x.beginPath(); x.moveTo(a, 0); x.lineTo(a, h); x.stroke(); } for (let b = 0; b <= h; b += 32) { x.beginPath(); x.moveTo(0, b); x.lineTo(w, b); x.stroke(); } }, 1);
  const rep = (t, a, b) => { const c = t.clone(); c.repeat.set(a, b); c.needsUpdate = true; return c; };
  const mat = (a, b, o = {}) => new MeshStandardMaterial({ map: rep(hullT, a, b), metalness: .18, roughness: .56, envMapIntensity: .8, ...o }), lit = (a, b, e = 4.2) => mat(a, b, { emissive: 0xffffff, emissiveMap: rep(winT, a, b), emissiveIntensity: e });
  const dark = new MeshStandardMaterial({ color: 0x3A404C, metalness: .8, roughness: .45 }), gold = new MeshStandardMaterial({ color: 0xC9953A, metalness: .9, roughness: .32 }), white = new MeshStandardMaterial({ color: 0xE6E9EE, metalness: .2, roughness: .5, side: DoubleSide }), sol = new MeshStandardMaterial({ map: solT, metalness: .55, roughness: .26, envMapIntensity: 1.5, side: DoubleSide });
  const st = new Group(), wheel = new Group(), add = (to, geo, m, p = [0, 0, 0], r = [0, 0, 0]) => { const q = new Mesh(geo, m); q.position.set(...p); q.rotation.set(...r); q.castShadow = q.receiveShadow = true; to.add(q); return q; }, HP = Math.PI / 2;
  add(wheel, new TorusGeometry(4.3, .5, 28, 180), lit(18, 2)); add(wheel, new TorusGeometry(4.3, .56, 16, 180, TAU), new MeshStandardMaterial({ color: 0x8E96A3, metalness: .7, roughness: .4 })).scale.set(1, 1, .34); add(wheel, new TorusGeometry(3.05, .09, 10, 120), gold);
  for (let i = 0; i < 6; i++) { const a = i / 6 * TAU, g = new Group(); g.rotation.z = a; wheel.add(g); add(g, new CylinderGeometry(.15, .2, 3.4, 16), mat(2, 3), [0, 2.35, 0]); add(g, new CylinderGeometry(.34, .34, .5, 20), dark, [0, 3.7, 0]); for (const d of [-.34, .34]) add(g, new CylinderGeometry(.035, .035, 3.1, 6), dark, [d, 2.4, 0]); add(g, new BoxGeometry(1.1, .5, 1.25), mat(1, 1), [0, 4.34, 0]); }
  { const g = new InstancedMesh(new BoxGeometry(1, 1, 1), dark, 90), o = new Object3D(); for (let i = 0; i < 90; i++) { const a = rnd() * TAU, b = rr(-1, 1) * 1.2 + (rnd() < .5 ? HP : -HP), rad = 4.3 + Math.cos(b) * .5; o.position.set(Math.cos(a) * rad, Math.sin(a) * rad, Math.sin(b) * .5); o.rotation.set(0, 0, a); o.scale.set(rr(.05, .14), rr(.08, .36), rr(.05, .14)); o.updateMatrix(); g.setMatrixAt(i, o.matrix); } g.castShadow = true; wheel.add(g); }
  st.add(wheel);
  const lathe = (pts, m, n = 40) => add(st, new LatheGeometry(pts.map(([a, b]) => new Vector2(a, b)), n), m, [0, 0, 0], [HP, 0, 0]);
  lathe([[0, 3.5], [.35, 3.5], [.38, 3.2], [.62, 3.1], [.62, 2.7], [.95, 2.5], [.98, 1.2], [1.12, 1.1], [1.12, .55], [.9, .45], [.9, -.45], [1.12, -.55], [1.12, -1.1], [.98, -1.2], [.95, -2.6], [.6, -2.85], [.6, -3.3], [0, -3.3]], lit(8, 4, 2.2)); for (const z of [1.15, -1.15, 2.45, -2.5]) add(st, new TorusGeometry(1.06, .07, 10, 60), gold, [0, 0, z]);
  add(st, new CylinderGeometry(.16, .16, 6, 12), dark, [0, 0, -5.6], [HP, 0, 0]); for (const z of [-4.2, -5.4, -6.6, -7.8]) add(st, new TorusGeometry(.42, .05, 8, 24), dark, [0, 0, z]);
  for (const z of [-5, -7.5]) { add(st, new CylinderGeometry(.09, .09, 13, 10), dark, [0, 0, z], [0, 0, HP]); for (const s of [-1, 1]) for (const u of [2.15, 4.85]) { const p = add(st, new BoxGeometry(2.45, 1.95, .05), sol, [s * u, 0, z]); p.rotation.x = .5; } }
  for (const s of [-1, 1]) add(st, new BoxGeometry(.06, 2.8, 1.5), white, [0, s * 1.9, -6.2]);
  const dish = new LatheGeometry([...Array(9).keys()].map(i => new Vector2(i / 8 * .9, Math.pow(i / 8, 2) * .36)), 36); add(st, dish, white, [0, 1.35, 1.9], [-.5, 0, .3]); add(st, new CylinderGeometry(.03, .03, .8, 6), dark, [0, 1.6, 2.1], [1, 0, .3]); add(st, new CylinderGeometry(.05, .05, .5, 8), dark, [0, 1.15, 1.85]);
  for (const s of [-1, 1]) add(st, new CylinderGeometry(.42, .42, 1.7, 24), mat(3, 2), [s * 1.45, 0, 1.85], [HP, 0, 0]);
  st.scale.setScalar(.94); scene.add(st);
  /* 깜박이는 표시등과 엔진 불꽃: 더하는 빛점 */
  const glowM = (c, s) => new ShaderMaterial({ transparent: true, depthWrite: false, blending: AdditiveBlending, uniforms: { uC: { value: new Color(c) }, uI: { value: 1 }, uS: { value: s }, uX: { value: new Vector2(1, 1) } }, vertexShader: 'uniform float uS; uniform vec2 uX; varying vec2 v; void main(){ v = uv * 2. - 1.; vec4 p = modelViewMatrix * vec4(0., 0., 0., 1.); p.xy += v * uS * uX; gl_Position = projectionMatrix * p; }', fragmentShader: 'uniform vec3 uC; uniform float uI; varying vec2 v; void main(){ float r = length(v); gl_FragColor = vec4((uC * exp(-r * r * 9.) + vec3(1.) * exp(-r * r * 70.)) * uI * smoothstep(1., .7, r), 1.); }' });
  const bulb = (to, c, s, p) => { const m = new Mesh(new PlaneGeometry(1, 1), glowM(c, s)); m.position.set(...p); m.frustumCulled = false; to.add(m); return m; };
  const blink = [bulb(st, '#FF4A3A', .34, [0, 0, 3.7]), bulb(wheel, '#7CFFB0', .3, [4.95, 0, 0]), bulb(wheel, '#FF4A3A', .3, [-4.95, 0, 0]), bulb(st, '#FFFFFF', .3, [6.6, 0, -5]), bulb(st, '#FFFFFF', .3, [-6.6, 0, -7.5])];

  /* ---------- 우주선: 늘 카메라 앞에서 길을 이끈다 ---------- */
  const ship = new Group(), body = new Group(); ship.add(body); scene.add(ship);
  { const L = new LatheGeometry([[0, 1.5], [.05, 1.42], [.15, 1.1], [.235, .6], [.26, .1], [.25, -.5], [.19, -.85], [0, -.85]].map(([a, b]) => new Vector2(a, b)), 36), hull = new MeshStandardMaterial({ map: rep(hullT, 2, 2), color: 0xF4F6FA, metalness: .35, roughness: .36 }), m = add(body, L, hull, [0, 0, 0], [-HP, 0, 0]); m.scale.set(1.25, 1, .8);
    const wing = s => { const g = new BufferGeometry(), a = [s * .2, 0, -.35], b = [s * 1.15, -.1, .55], c = [s * 1.15, -.1, .82], d = [s * .2, 0, .75], up = .035; const P = [a, b, c, d].flatMap(p => [p, [p[0], p[1] + up, p[2]]]).flat(); g.setAttribute('position', new BufferAttribute(new Float32Array(P), 3)); g.setIndex([1, 3, 5, 1, 5, 7, 0, 4, 2, 0, 6, 4, 0, 2, 3, 0, 3, 1, 2, 4, 5, 2, 5, 3, 4, 6, 7, 4, 7, 5]); const f = g.toNonIndexed(); f.computeVertexNormals(); add(body, f, new MeshStandardMaterial({ color: 0xE9EDF3, metalness: .35, roughness: .4, side: DoubleSide })); add(body, new BoxGeometry(.035, .2, .34), new MeshStandardMaterial({ color: 0xE8743A, metalness: .3, roughness: .45 }), [s * 1.14, .01, .68]); add(body, new CylinderGeometry(.1, .13, .62, 20), dark, [s * .36, -.03, .62], [HP, 0, 0]); add(body, new TorusGeometry(.125, .02, 8, 24), gold, [s * .36, -.03, .93]); };
    wing(1); wing(-1); add(body, new SphereGeometry(.16, 24, 16), new MeshStandardMaterial({ color: 0x0B1830, metalness: .9, roughness: .08, envMapIntensity: 2 }), [0, .15, -.62]).scale.set(.9, .7, 1.9); }
  const fire = [-.36, .36].map(x => bulb(body, '#57A8FF', .42, [x, -.03, 1.0])), plume = [-.36, .36].map(x => { const m = new Mesh(new CylinderGeometry(.012, .1, 1, 20, 1, true).translate(0, .5, 0).rotateX(HP), new ShaderMaterial({ transparent: true, depthWrite: false, side: DoubleSide, blending: AdditiveBlending, uniforms: { uI: { value: 1 } }, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'uniform float uI; varying vec2 v; void main(){ float a = pow(1. - v.y, 1.6); gl_FragColor = vec4(mix(vec3(.15, .4, 1.), vec3(.8, .92, 1.), a) * a * uI, 1.); }' })); m.position.set(x, -.03, .95); body.add(m); return m; });

  /* ---------- 빛 ---------- */
  const sun = new DirectionalLight(0xFFF3E2, 3.6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 60 }); sun.shadow.bias = -.0006; sun.shadow.normalBias = .03; scene.add(sun, sun.target);
  { const e = new Scene(); e.add(new Mesh(new SphereGeometry(50, 32, 16), new ShaderMaterial({ side: BackSide, vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec3 d; void main(){ vec3 n = normalize(d); vec3 c = mix(vec3(.02, .03, .07), vec3(.10, .16, .30), smoothstep(-.6, .6, n.y)); c += vec3(.9, .75, .6) * pow(max(dot(n, normalize(vec3(-.6, .5, .62))), 0.), 18.) * 2.2 + vec3(.12, .28, .5) * pow(max(dot(n, normalize(vec3(.8, -.5, -.2))), 0.), 3.) * 1.4; gl_FragColor = vec4(c, 1.); }' }))); const p = new PMREMGenerator(R); scene.environment = p.fromScene(e, 0, .1, 100).texture; p.dispose(); }

  /* ---------- 항성간 이동: 별빛이 늘어나는 통로. uW 세기, uP 지나온 만큼 ---------- */
  const WU = { uW: { value: 0 }, uP: { value: 0 }, uS: { value: tSky.texture }, uC: { value: new Vector2() }, uA: SU.uA };
  const warp = new Mesh(new PlaneGeometry(2, 2), new ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, blending: AdditiveBlending, uniforms: WU, vertexShader: VQ, fragmentShader: `uniform float uW, uP; uniform sampler2D uS; uniform vec2 uC; uniform vec3 uA; varying vec2 vU;
    float h1(float n){ return fract(sin(n * 127.1) * 43758.5453); }
    void main(){ vec2 p = (vU - .5) * vec2(1.7778, 1.) - uC; float r = length(p) + 1e-4, a = atan(p.y, p.x) / 6.28318 + .5; vec3 c = vec3(0.);
      for (int k = 0; k < 5; k++) { float fk = float(k), n = 70. + 46. * fk, x = a * n + fk * .37, id = floor(x), s = id + fk * 311.; float h = h1(s), g = h1(s + 71.), z = fract(h + uP * (.55 + .6 * g)), zz = z * z + .018, r0 = .03 / zz, r1 = .03 / (zz + uW * (.05 + .5 * zz + .22 * g * zz)); float off = abs(fract(x) - .5 - (h1(s + 5.) - .5) * .7) * 6.28318 * r / n, w = .0008 + .0026 * g * r; float body = smoothstep(r1, mix(r1, r0, .55), r) * smoothstep(r0 * 1.02 + .002, r0, r);
        c += mix(vec3(.45, .68, 1.), mix(vec3(1., .96, .9), vec3(.72, .55, 1.), step(.62, g)), h1(s + 9.)) * body * exp(-off * off / (w * w)) * (.3 + .9 * g) * smoothstep(.02, .22, r); }
      vec2 q = vec2(a * 2., log(r) * .16 - uP * .22); float f = textureGrad(uS, q + vec2(log(r) * .05, 0.), vec2(.002, 0.), vec2(0., .002)).b * .7 + textureGrad(uS, q * vec2(2., 1.7) + .31, vec2(.002, 0.), vec2(0., .002)).a * .6;
      c += (vec3(.08, .22, .62) + uA * .35) * f * smoothstep(.02, .55, r) * uW * 1.1 + vec3(.5, .7, 1.) * (exp(-r * r * 900.) * .7 + exp(-r * r * 30.) * .10) * uW; gl_FragColor = vec4(c * smoothstep(0., .35, uW), 1.); }` })); warp.renderOrder = -5; warp.frustumCulled = false; scene.add(warp);

  /* ---------- 마무리: 밝은 빛의 번짐, 부드러운 명암 ---------- */
  const main = rt(8, 8, { depthBuffer: true, samples: 4 }), b1 = rt(8, 8), b2 = rt(8, 8), c1 = rt(8, 8), c2 = rt(8, 8);
  const mPick = new ShaderMaterial({ depthTest: false, uniforms: { t: { value: main.texture } }, vertexShader: VQ, fragmentShader: 'uniform sampler2D t; varying vec2 vU; void main(){ vec3 c = min(texture2D(t, vU).rgb, vec3(6.)); float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(.62, 1.5, l), 1.); }' });
  const mBlur = new ShaderMaterial({ depthTest: false, uniforms: { t: { value: null }, d: { value: new Vector2() } }, vertexShader: VQ, fragmentShader: 'uniform sampler2D t; uniform vec2 d; varying vec2 vU; void main(){ vec3 c = texture2D(t, vU).rgb * .227; c += (texture2D(t, vU + d * 1.385).rgb + texture2D(t, vU - d * 1.385).rgb) * .316 + (texture2D(t, vU + d * 3.231).rgb + texture2D(t, vU - d * 3.231).rgb) * .0703; gl_FragColor = vec4(c, 1.); }' });
  const mOut = new ShaderMaterial({ depthTest: false, uniforms: { t: { value: main.texture }, a: { value: b1.texture }, b: { value: c1.texture } }, vertexShader: VQ, fragmentShader: 'uniform sampler2D t, a, b; varying vec2 vU; float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); } void main(){ vec3 c = texture2D(t, vU).rgb + texture2D(a, vU).rgb * .5 + texture2D(b, vU).rgb * .42; vec2 q = vU - .5; c *= 1. - .55 * dot(q, q); c = (c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14); c = pow(clamp(c, 0., 1.), vec3(1. / 2.2)); gl_FragColor = vec4(c + (h(gl_FragCoord.xy) - .5) / 255., 1.); }' });
  const blur = (from, to, x, y) => { mBlur.uniforms.t.value = from.texture; mBlur.uniforms.d.value.set(x / to.width, y / to.height); pass(mBlur, to); };

  /* ---------- 지금 자리 ---------- */
  const C = { q: 0, x: 0, y: 0, z: 0, a: 0, b: 0, yaw: 0, con: 1, w: 0, ph: 0, sx: 3.2, sy: -1.85, sz: -8.4, tp: .30, ty: .42, tr: -.14, roll: 0 }, domeYaw = q => q * .85; let cons = [], T = 0, last = performance.now(), now = -1, res = 0, tw = null, goal = null, seatOf = () => ({ q: 0, j: 0 });
  const colA = new Color(), colB = new Color(), v1 = new Vector3(), v2 = new Vector3();
  /* 항성계를 놓는다: 처음(표지) + 단원들 + 마지막 */
  function plan(units) {
    const n = Math.max(0, units); SYS = [KIT[0], ...[...Array(n).keys()].map(i => KIT[1 + i % (KIT.length - 1)]), END].map((q, i) => ({ ...q, m_: q.m, z: -i * GAP }));
    const mid = n >= 3 ? Math.ceil(n / 2) : -1;
    SYS.forEach((q, i) => { const end = i === SYS.length - 1; q.m = planet(q); q.hub = i === 0 || (i === mid && !end); q.moons = q.m_.map(([x, y, z, r_, c]) => ({ p: [x, y, z], r: r_, m: planet({ r: r_, k: 2, c }) })); });
    /* 마지막 장의 밤하늘: 크게 뜬 별자리 하나 */
    const g = new Group(), last_ = SYS.length - 1, c = constellation('dipper', 255); g.rotation.y = -domeYaw(last_); dome.add(g); facing(c.g, .20, .25, 0); g.add(c.g); cons = [c];
  }
  function seat(q, j) { q = clamp(q, 0, SYS.length - 1); const s = SHOTS[j % SHOTS.length]; return { q, x: s.x, y: s.y, z: SYS[q].z + s.z, a: s.a, b: s.b + (SYS[q].up || 0), yaw: domeYaw(q) }; }
  /* ---------- 우주선의 항로(카메라에서 본 자리) ----------
     항성계 하나에 자리 하나(KIT 의 b·t). 같은 단원 안에서는 그 자리를 지킨다.
     항성간 이동: 앞 42%에 가운데로 들어와, 통로에서는 꼼짝 않고 앞장서고, 뒤 42%에 새 자리로. 되돌거나 출렁이는 마디가 없다 */
  const MID = [0, -.95, -9.6], KEYS = ['sx', 'sy', 'sz', 'tp', 'ty', 'tr'], park = q => [...SYS[q].b, ...SYS[q].t], ramp = (t, a, b) => soft(clamp((t - a) / (b - a)));
  function course(from, to, jump) {
    const mid = [...MID, .10, 0, 0], at = t => from.map((v, k) => jump ? mix(mix(v, mid[k], ramp(t, 0, .42)), to[k], ramp(t, .58, 1)) : mix(v, to[k], soft(t)));
    const e = .004; return t => { const p = at(t), d = (at(clamp(t + e))[0] - at(clamp(t - e))[0]) / (2 * e), o = {}; KEYS.forEach((k, i) => { o[k] = p[i]; }); o.roll = clamp(-d * .016, -.28, .28); return o; };
  }
  function aim() {
    cam.position.set(C.x, C.y, C.z); cam.rotation.set(C.b * Math.PI / 180, -C.a * Math.PI / 180, 0, 'YXZ'); cam.updateMatrixWorld();
    dome.position.copy(cam.position); dome.rotation.y = C.yaw; dome.updateMatrixWorld();
  }
  function pose() {
    const near = SYS.reduce((a, s) => Math.abs(s.z - C.z) < Math.abs(a.z - C.z) ? s : a, SYS[0]), i = SYS.indexOf(near), k = clamp(-C.z / GAP, 0, SYS.length - 1), lo = Math.floor(k), f = ss(.35, .65, k - lo), A = SYS[lo], B = SYS[Math.min(lo + 1, SYS.length - 1)];
    SU.uA.value.set(A.h[0]).lerp(colA.set(B.h[0]), f); SU.uB.value.set(A.h[1]).lerp(colB.set(B.h[1]), f); SU.uV.value = 1 - .6 * C.w; SV.value = 1 - .92 * ss(.15, .7, C.w);
    for (const s of SYS) for (const o of [s, ...s.moons]) { const dist = C.z - (s.z + o.p[2]), u = o.m.material.uniforms; o.m.position.set(o.p[0], o.p[1], s.z + o.p[2]); o.m.quaternion.copy(cam.quaternion); u.uF.value = ss(4, 22, dist) * (1 - ss(330, 760, dist)); o.m.visible = u.uF.value > .002; u.uA.value = o.m.userData.spin + T * .0016; u.uPx.value = Math.max(12, o.r / Math.max(8, dist) / .364 * 540 * res); }
    /* 정거장은 가장 가까운 항성계에 하나 */
    if (near.hub) st.position.set(near.s[0], near.s[1], near.z + near.s[2]); if (near.hub) st.rotation.set(near.o[0], near.o[1] + .05 * Math.sin(T * .05), near.o[2]); wheel.rotation.z = T * .07; st.visible = !!near.hub && C.z - st.position.z > 3 && C.z - st.position.z < 420;
    sun.position.copy(st.position).addScaledVector(v1.set(...(near.l || LIGHT)).normalize(), 30); sun.target.position.copy(st.position);
    sun.intensity = mix(3.6, 1.5, near.l ? 1 : 0);
    blink.forEach((b, j) => { b.material.uniforms.uI.value = .15 + 1.5 * Math.pow(.5 + .5 * Math.sin(T * 2.1 + j * 1.9), 8); });
    /* 우주선: 떠 있을 때는 비스듬히, 나아갈 때는 가는 쪽을 본다 */
    const w = C.w, bob = RM ? 0 : 1, idle = 1 - ss(0, .5, w); sun.target.position.copy(st.visible ? st.position : v1.copy(cam.position).addScaledVector(cam.getWorldDirection(v2), 10)); if (!st.visible) sun.position.copy(sun.target.position).addScaledVector(v2.set(...(near.l || LIGHT)).normalize(), 30);
    v1.set(C.sx, C.sy + Math.sin(T * .42) * .022 * bob * idle, C.sz).applyQuaternion(cam.quaternion).add(cam.position); ship.position.copy(v1); ship.quaternion.copy(cam.quaternion);
    body.rotation.set(C.tp, C.ty, C.tr + C.roll, 'YXZ'); body.scale.setScalar(.7);
    plume.forEach(m => { m.scale.set(1, 1, .5 + 5.5 * w); m.material.uniforms.uI.value = .7 + 1.6 * w; }); fire.forEach(m => { m.material.uniforms.uI.value = .5 + 1.1 * w; });
    warp.visible = C.w > .002; WU.uW.value = C.w; WU.uP.value = C.ph; WU.uC.value.set(Math.tan(C.a * Math.PI / 180) * -1.374, Math.tan(-C.b * Math.PI / 180) * 1.374);
    /* 밤하늘: 마지막 장에서만 */
    const fin = i === SYS.length - 1 && SYS.length > 1 && Math.abs(C.z - SYS[i].z) < 60, vis = fin ? ss(0, .08, C.con) * (1 - ss(.05, .35, C.w)) : 0;
    for (const c of cons) { c.prog.value = fin ? clamp((C.con - .06) / .9) : 0; c.show.value = vis; c.g.visible = vis > 0; }
  }
  function size() {
    const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = k; const w = Math.round(W * k), h = Math.round(H * k); R.setSize(w, h, false); main.samples = window.deckQ ? 0 : 4; main.setSize(w, h); [b1, b2].forEach(t => t.setSize(Math.max(2, w >> 2), Math.max(2, h >> 2))); [c1, c2].forEach(t => t.setSize(Math.max(2, w >> 4), Math.max(2, h >> 4))); PX.value = k;
  }
  function paint() {
    if (left > 0 || !SYS.length) return; size(); if (window.deckLayer === 'key') { R.setRenderTarget(null); R.setClearColor(0, 1); R.clear(); return; }      /* 따로 떼어 낼 빛 층이 없다 */
    pose(); R.setRenderTarget(main); R.setClearColor(0, 1); R.clear(); R.render(scene, cam); pass(mPick, b1); blur(b1, b2, 1, 0); blur(b2, b1, 0, 1); blur(b1, c2, 1.4, 0); blur(c2, c1, 0, 1.4); blur(c1, c2, 1.6, 0); blur(c2, c1, 0, 1.6); pass(mOut, null);
  }
  function render(t) { const dt = clamp((t - last) / 1000, 0, .05); last = t; T += RM ? dt * .15 : dt; UT.value = T; if (!window.deckLayer) aim(); if (!window.deckSkip) paint(); }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(t) { requestAnimationFrame(loop); if (document.hidden || window.deckHold) { last = t; return; } render(t); }
  addEventListener('deck-quality', () => { res = 0; size(); if (window.deckHold) again(); }); addEventListener('deck-hold', () => again());
  /* 떠날 때와 닿을 때는 느리고 가운데에서 아주 빠르다. 양 끝의 빠르기는 0 */
  const KX = 6.2, half = u => (Math.exp(KX * u * u) - 1) / (Math.exp(KX) - 1) / 2, leap = t => t < .5 ? half(t * 2) : 1 - half((1 - t) * 2);
  window.voyageWorld = {
    plan(units, where) { plan(units); seatOf = where; },
    go(i, N, { instant, dur } = {}) {
      const w = seatOf(i, N), to = seat(w.q, w.j), dock = park(to.q); now = i; goal = to; if (tw) { tw.kill(); tw = null; }
      if (instant || RM || !window.gsap || window.deckHold) { Object.assign(C, to, course(dock, dock, false)(1), { con: 1, w: 0 }); if (window.deckHold) again(); return; }
      const from = { ...C }, jump = to.q !== C.q || Math.abs(to.z - C.z) > 200, o = { t: 0 }, D = dur || (jump ? 3 : 1.6), fly = course(KEYS.map(k => C[k]), dock, jump);
      if (jump && from.con) gsap.to(C, { con: 0, duration: .5, ease: 'none', overwrite: 'auto' });
      tw = gsap.timeline().to(o, { t: 1, duration: D, ease: 'none', onUpdate() {
        const t = o.t, e = soft(t); for (const k of ['x', 'y', 'a', 'b']) C[k] = mix(from[k], to[k], e); Object.assign(C, fly(t));
        if (!jump) { C.z = mix(from.z, to.z, e); C.w = mix(from.w, 0, e); return; }
        const g = leap(t); C.z = mix(from.z, to.z, g); C.yaw = mix(from.yaw, to.yaw, ss(.38, .62, t)); C.w = Math.max(from.w * (1 - t * 4), Math.pow(Math.sin(Math.PI * clamp((t - .06) / .88)), 1.6)); C.ph = from.ph + (to.z < from.z ? 1 : -1) * (soft(t) * 3.2);
      } }); C.q = to.q; if (jump) tw.to(C, { con: 1, duration: 4.5, ease: 'sine.inOut' }, D * .88); else if (C.con < 1) tw.to(C, { con: 1, duration: 2 * (1 - C.con), ease: 'sine.inOut' }, 0);
    },
    /* 처음 열 때: 멀리서 천천히 다가가고 우주선이 제자리로 온다 */
    enter(dur) { if (!window.gsap || RM) return null; const z = C.z; C.z = z + 16; const o = { t: 0 }, f = course([.9, -.7, -19, .16, -.1, 0], park(0), false); Object.assign(C, f(0)); gsap.to(o, { t: 1, duration: dur, ease: 'none', onUpdate() { if (C.w < .01) Object.assign(C, f(o.t)); } }); return gsap.to(C, { z, duration: dur, ease: 'sine.inOut' }); },
    put(o) { Object.assign(C, o); aim(); },      /* 점검용: 아무 자리에나 세운다 */
    step(d) { last = 0; render(d * 1000); },
    get at() { return { i: now, q: C.q, cam: [C.x, C.y, C.z], dir: [C.a, C.b], ship: [C.sx, C.sy, C.sz], warp: C.w, con: C.con, systems: SYS.length, ready: left <= 0 && SYS.length > 0 }; },
  };
  aim(); requestAnimationFrame(loop);
})();
