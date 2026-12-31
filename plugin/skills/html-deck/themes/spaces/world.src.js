/* 색의 방(3D) — three.js r170(MIT). 묶는 법: scripts/build_three.sh
   세 도구가 나눠 만든다: 방의 모양과 벽에 번지는 빛은 블렌더(tools/spaces/rooms.py), 공이 쌓이는 움직임과 물빛은 C++(tools/spaces/sim.cpp),
   카메라·반사·물결·커서 반응은 여기서 실시간으로.
   좌표: 블렌더 (x, y, z위) → three (x, z, -y). 아래 표는 블렌더 좌표로 적는다 */
import {
  WebGLRenderer, Scene, PerspectiveCamera, Mesh, BufferGeometry, BufferAttribute, ShaderMaterial, Texture, WebGLRenderTarget, WebGLCubeRenderTarget, CubeCamera, HalfFloatType, LinearFilter, LinearMipmapLinearFilter,
  ClampToEdgeWrapping, BackSide, SphereGeometry, TorusGeometry, PlaneGeometry, MeshStandardMaterial, InstancedMesh, Object3D, Color, Vector2, Vector3, Group, OrthographicCamera, Points, DynamicDrawUsage, QuadraticBezierCurve3, Raycaster, Matrix4,
} from 'three';
import { unzlibSync } from 'three/examples/jsm/libs/fflate.module.js';

(function () {
  const cv = document.getElementById('sp3d'), AS = window.SPACES_ASSETS;
  if (!cv || !AS || /[?&]flat\b/.test(location.search)) return;
  let R; try { R = new WebGLRenderer({ canvas: cv, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); } catch (e) { console.warn('WebGL 없음 — 평면 배경', e); return; }
  R.autoClear = true;
  const W = 1920, H = 1080, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), mix = (a, b, k) => a + (b - a) * k, sm = (a, b, v) => { v = clamp((v - a) / (b - a)); return v * v * (3 - 2 * v); };
  const V = (x, y, z) => new Vector3(x, z, -y), un = s => unzlibSync(Uint8Array.from(atob(s), c => c.charCodeAt(0)));
  const CELL = [[0, 0], [16, 0], [32, 0], [32, 16], [16, 16], [0, 16]], DOOR = [[8, 0, 1, 0], [24, 0, 1, 0], [32, 8, 0, 1], [24, 16, -1, 0], [8, 16, -1, 0], [0, 8, 0, -1]];
  const HOLE = [[.5, -.5], [16, 0], [31.4, .6], [33.6, 17.1], [16, 17], [-3.3, 19.3]], EXPO = [.76, .92, 1.12, .74, 1.0, 1.2];
  /* 방마다 두 자리: 첫 바퀴와 둘째 바퀴의 시점이 다르다. 둘 다 나갈 문 쪽을 보아야 다음 방으로 갈 때 고개를 크게 돌리지 않는다 [카메라 x y z, 보는 곳 x y z] */
  const SEAT = [
    [[-5.4, 1.9, 2.3, 5, -2.2, 2.5], [-4.6, 3, 4, 5.5, -3.4, 1.6]], [[10.1, 1.7, 2.5, 20.6, -2.5, 2.2], [10, 1.4, 4.4, 22, -1.2, .8]], [[28.6, -5.2, 2.2, 34.6, 2.5, 3], [29.6, -6.3, 1.8, 35.4, 2, 3.6]],
    [[38, 13, 2.6, 30.3, 17.4, 2.2], [38.3, 14, 4.4, 29, 19, 1.2]], [[22.3, 13.4, 2.2, 12.3, 18, 3], [22.4, 14.4, 2, 12, 18.6, 3.2]], [[3.6, 21.8, 2.4, -3, 13.6, 2.4], [5.8, 20.4, 4.2, -4.6, 14.6, 1.8]],
  ];
  const AIR = [-15, -27, 33, 14, 6.5, 0];

  /* ---------- 소재 ---------- */
  let left = 0; cv.style.opacity = 0; const slow = () => { cv.style.transition = 'filter .9s, scale .9s'; };      /* 처음 켜질 때만 CSS 로 떠오르고, 그 뒤 투명도는 GSAP 이 맡는다 */
  const pic = (src, o) => { const t = new Texture(), im = new Image(); left++; t.wrapS = t.wrapT = ClampToEdgeWrapping; t.flipY = false; t.minFilter = LinearFilter; t.generateMipmaps = false; Object.assign(t, o); im.onload = () => { t.image = im; t.needsUpdate = true; if (!--left) { probe(); cv.style.opacity = 1; if (window.deckHold) again(); } }; im.src = src; return t; };
  const U = { uT: { value: 0 }, uCau: { value: pic(AS.caustics) }, uRip: { value: Array.from({ length: 5 }, () => new Vector3(0, 0, -99)) } };
  const scene = new Scene(), cam = new PerspectiveCamera(50, W / H, .1, 400), v1 = new Vector3(), v2 = new Vector3(), v3 = new Vector3();
  const SKY = `vec3 skyC(vec3 d){ float h = clamp(d.y, 0., 1.); vec3 c = mix(vec3(1.05, .92, 1.12), vec3(.36, .66, 1.25), smoothstep(-.02, .35, h)); return mix(c, vec3(.16, .36, .95), smoothstep(.3, 1., h)); }`;
  const CAU = `uniform sampler2D uCau; uniform float uT; float cau1(vec2 p, float f){ f = mod(f, 16.); vec2 c = vec2(mod(f, 4.), floor(f * .25 + .001)); vec2 q = fract(p) * .984 + .008; vec2 u = (c + q) * .25; return texture2D(uCau, u).r; } float cau(vec2 p){ float f = uT * 5., k = floor(f); return mix(cau1(p, k), cau1(p, k + 1.), f - k); }`;
  /* 구운 방: 색 × 빛. 바닥은 방을 살짝 비춘다(방 상자에 맞춰 반사 방향을 고침) */
  const BOX = `vec3 boxed(vec3 p, vec3 r, vec3 c){ vec3 a = (c + vec3(7., 8., 7.) * 1. - p) / r, b = (c - vec3(7., 0., 7.) - p) / r, m = max(a, b); float t = min(min(m.x, m.y), m.z); return p + r * t - (c + vec3(0., 2.4, 0.)); }`;
  const cubes = CELL.map(() => new WebGLCubeRenderTarget(256, { type: HalfFloatType, generateMipmaps: true, minFilter: LinearMipmapLinearFilter }));
  const rooms = AS.rooms.map((q, i) => {
    const b = un(q.g), n = q.n, g = new BufferGeometry(), P = new Float32Array(n * 3), uv = new Float32Array(n * 2), c = new Float32Array(n * 3), N = new Float32Array(n * 3), o = n * 10;
    for (let k = 0; k < 5; k++) { let a = 0; for (let j = 0; j < n; j++) { a = (a + (b[k * n + j] | b[(k + 5) * n + j] << 8)) & 65535; if (k < 3) P[j * 3 + k] = q.lo[k] + a / 65535 * (q.hi[k] - q.lo[k]); else uv[j * 2 + k - 3] = a / 65535; } }
    for (let k = 0; k < 3; k++) for (let j = 0; j < n; j++) { c[j * 3 + k] = Math.pow(b[o + k * n + j] / 255, 2); N[j * 3 + k] = (b[o + (k + 3) * n + j] - 128) / 127; }
    const e = o + n * 6, wide = n > 65535 ? 4 : 2, ix = new Uint32Array(q.t * 3); for (let k = 0; k < 3; k++) for (let j = 0; j < q.t; j++) { const a = e + (k * q.t + j) * wide; ix[j * 3 + k] = b[a] | b[a + 1] << 8 | (wide > 2 ? b[a + 2] << 16 : 0); }
    g.setAttribute('position', new BufferAttribute(P, 3)); g.setAttribute('uv', new BufferAttribute(uv, 2)); g.setAttribute('aC', new BufferAttribute(c, 3)); g.setAttribute('normal', new BufferAttribute(N, 3)); g.setIndex(new BufferAttribute(ix, 1)); g.computeBoundingSphere();
    const ce = CELL[i] || [0, 0];
    const m = new Mesh(g, new ShaderMaterial({ uniforms: Object.assign({ uL: { value: pic(q.l) }, uK: { value: q.k }, uE: { value: i < 6 ? cubes[i].texture : null }, uC: { value: new Vector3(ce[0], 0, -ce[1]) }, uG: { value: 0 } }, U),
      vertexShader: 'attribute vec3 aC; varying vec3 vC, vW, vN; varying vec2 vU; void main(){ vC = aC; vU = uv; vW = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform sampler2D uL; uniform float uK, uG; uniform vec3 uC; varying vec3 vC, vW, vN; varying vec2 vU; ${SKY} ${CAU} ${BOX} ${i < 6 ? 'uniform samplerCube uE;' : ''}
        void main(){ vec3 l = texture2D(uL, vec2(vU.x, vU.y)).rgb; l = l * l * uK; vec3 c = vC * l, N = normalize(vN), v = normalize(vW - cameraPosition);
          ${i === 1 ? `{ vec3 q = vW - uC; float in_ = step(abs(q.x), 7.02) * step(abs(q.z), 7.02) * step(q.y, 7.9); float dp = smoothstep(.1, -.5, q.y), up = exp(-max(q.y, 0.) * .55) * (1. - abs(N.y)); vec2 p = N.y > .5 ? q.xz * .30 : vec2(dot(q.xz, vec2(-N.z, N.x)), q.y * .8) * .26; float k = cau(p + sin(uT * .15) * .05); k = k * k; c += vC * k * in_ * (dp * 2.4 + up * .9) * vec3(.7, 1., 1.15); }` : ''}
          ${i < 6 ? `if (uG > .5 && N.y > .9 && vW.y < 5.2 && vW.y > -.05) { vec3 r = reflect(v, N); float f = .05 + .55 * pow(1. - max(dot(-v, N), 0.), 4.); c += textureLod(uE, boxed(vW, r, uC) * vec3(-1., 1., 1.) , 2.).rgb * f * .75; }` : `float d = length(vW.xz - vec2(16., -8.)); c = mix(c, skyC(normalize(vec3(v.x, .0, v.z))), smoothstep(24., 58., d));`}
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
  /* 0 산호: 계단을 통통 내려오는 공 */
  const hop = add(0, ball, shine(0, '#FFC21A'), 0, 0, 0, .34), hopS = blob(0, 0, 0, 0, .7); add(0, ball, shine(0, '#FF4FA0'), 5.2, 5.2, 2.0, .9); add(0, ball, shine(0, '#FFFFFF', { metalness: 1, roughness: .06 }), -5.9, -5.7, 5.32, .7); blob(0, -5.9, -5.7, 4.62, 1.1); blob(0, 5.2, 5.2, 1.1, 1.15);
  /* 1 코발트: 물 + 튜브 */
  const water = new Mesh(new PlaneGeometry(12, 8.2, 1, 1), new ShaderMaterial({ transparent: true, depthWrite: false, uniforms: Object.assign({ uE: { value: cubes[1].texture }, uC: { value: new Vector3(16, 0, 0) } }, U), vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `varying vec3 vW; uniform samplerCube uE; uniform vec3 uC; uniform vec3 uRip[5]; ${CAU} ${BOX} void main(){ vec2 p = vW.xz; vec2 g = vec2(0.); for (int i = 0; i < 7; i++) { float a = float(i) * 2.4 + .6, k = 1.3 + float(i) * 1.15; vec2 d = vec2(cos(a), sin(a)); g += d * cos(dot(p, d) * k + uT * (.9 + float(i) * .22)) * .030; }
      for (int i = 0; i < 5; i++) { float t = uT - uRip[i].z; if (t > 0. && t < 5.) { vec2 d = p - uRip[i].xy; float r = length(d) + .001; g += d / r * cos((r - t * 1.5) * 7.) * exp(-abs(r - t * 1.5) * 2.2) * exp(-t * .9) * .34; } }
      vec3 N = normalize(vec3(-g.x, 1., -g.y)), v = normalize(vW - cameraPosition), r = reflect(v, N); r.y = abs(r.y); float f = .03 + .97 * pow(1. - max(dot(-v, N), 0.), 5.); vec3 c = textureLod(uE, boxed(vW, r, uC) * vec3(-1., 1., 1.), .5).rgb; vec3 h = normalize(vec3(-.45, .92, -.38) - v); float s = pow(max(dot(N, h), 0.), 260.) * 5.;
      gl_FragColor = vec4(c * f * 1.25 + vec3(.05, .42, .95) * .16 + s, clamp(f + .30 + s, 0., 1.)); }` })); water.rotation.x = -Math.PI / 2; water.position.copy(V(16, -1.9, -.16)); live[1].add(water);
  const tube = new TorusGeometry(.62, .25, 24, 64), floats = [['#FF4F7B', 12.3, -3.6], ['#FFE04A', 19.9, -3.2], ['#FFFFFF', 15.4, -4.4]].map(([c, x, y], k) => { const m = add(1, tube, shine(1, c), x, y, -.02); m.rotation.x = Math.PI / 2; m.userData = { x, y, k }; return m; });
  /* 2 자홍: 나선을 따라 오르는 공 */
  const climb = [0, 1, 2].map(k => add(2, ball, shine(2, ['#FFD23F', '#FFFFFF', '#5B2BFF'][k], k === 1 ? { metalness: 1, roughness: .05 } : {}), 0, 0, 0, .3));
  add(2, ball, shine(2, '#5B2BFF'), 27.2, 4.9, 1.05, 1.05); blob(2, 27.2, 4.9, 0, 1.5);
  /* 3 노랑: 쏟아지는 공 */
  const BN = AS.balls.n, BF = AS.balls.f, bq = (() => { const b = un(AS.balls.g), d = new Int16Array(b.buffer, b.byteOffset, BN * BF * 3), o = new Float32Array(BN * BF * 3); for (let a = 0; a < 3; a++) for (let i = 0; i < BN; i++) { let s = 0; for (let f = 0; f < BF; f++) { s = s + d[(a * BN + i) * BF + f]; s = (s << 16) >> 16; o[(f * BN + i) * 3 + a] = s / 1000; } } return o; })();
  const PAL = ['#FFE04A', '#FF3D6E', '#2F6BFF', '#FFFFFF', '#17C98B', '#8A3BFF', '#FF8A1F'].map(hex), pile = new InstancedMesh(new SphereGeometry(1, 32, 20), Object.assign(shine(3, '#ffffff', { envMapIntensity: .75, emissiveIntensity: .62 }), { onBeforeCompile(s) { s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance *= vColor;'); } }), BN), kick = new Float32Array(BN * 2), O = new Object3D(); pile.instanceMatrix.setUsage(DynamicDrawUsage); pile.frustumCulled = false; for (let i = 0; i < BN; i++) pile.setColorAt(i, PAL[(i * 5 + (i >> 2)) % 7]); live[3].add(pile);
  let pour = BF - 1;
  /* 4 에메랄드: 겹고리 */
  const ring = [1.55, 1.2, .86].map((r, k) => { const m = new Mesh(new TorusGeometry(r, .075, 20, 120), shine(4, ['#FFD23F', '#FFFFFF', '#FF6A3D'][k], { metalness: .9, roughness: .14 })); m.position.copy(V(16, 17.6, 2.75)); live[4].add(m); return m; }), core = add(4, ball, shine(4, '#FF4F7B'), 16, 17.6, 2.75, .42); blob(4, 16, 17.6, .5, 1.45);
  /* 5 보라: 제단 위의 공과 위성 */
  const orb = add(5, ball, shine(5, '#FFFFFF', { metalness: 1, roughness: .07 }), -2.8, 18.8, 3.5, 1.0), moons = ['#FF4FA0', '#FFE04A', '#19D3E6', '#FF6A3D'].map((c, k) => add(5, ball, shine(5, c), 0, 0, 0, .2 + .05 * k)); blob(5, -2.8, 18.8, 2.1, 1.1);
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
  /* 길은 중간 목표 없이 곡선 하나. 이웃 방은 그 곡선이 문 가운데를 지나도록 휘는 정도만 정하고, 하늘로 드나들 때는 천장 구멍 쪽으로 휜다 */
  function route(a, b, i, j) {
    const step = !a.air && !b.air && i !== j ? ((j - i + 6) % 6 === 1 ? 1 : (i - j + 6) % 6 === 1 ? -1 : 0) : 0, c = new Vector3().addVectors(a.p, b.p).multiplyScalar(.5); let late = 1, u = .5;
    if (step) { const q = DOOR[step > 0 ? a.room : b.room], d = V(q[0], q[1], 2.5), da = a.p.distanceTo(d); u = clamp(da / (da + b.p.distanceTo(d)), .2, .8); c.copy(d).addScaledVector(a.p, -(1 - u) * (1 - u)).addScaledVector(b.p, -u * u).multiplyScalar(1 / (2 * u * (1 - u))); }
    else if (a.air !== b.air) { const h = HOLE[a.air ? b.room : a.room], r = a.air ? b : a; c.set(mix(r.p.x, h[0], 1.7), 15, mix(r.p.z, -h[1], 1.7)); }
    const q = new QuadraticBezierCurve3(a.p, c, b.p);
    if (step) {      /* 고개는 한 번에 돌되, 문을 지날 때 가는 쪽을 보도록 도는 때만 늦추거나 당긴다. 뒤로 갈 때는 온 길을 그대로 되감는다 */
      const g = q.getTangent(u), all = near(a.az, b.az) - a.az, part = near(a.az, Math.atan2(g.x * step, -g.z * step)) - a.az, L = q.getLengths(100), td = L[Math.round(u * 100)] / L[100];
      if (Math.abs(all) > .5) { const f = clamp(part / all, .05, .95); late = clamp(step > 0 ? Math.log(f) / Math.log(td) : Math.log(1 - f) / Math.log(1 - td), .7, 2.4); }
    }
    return { c: q, step, late };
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
      path.c.getPointAt(t, v1); az = mix(from.az, near(from.az, to.az), path.step < 0 ? 1 - Math.pow(1 - t, path.late) : Math.pow(t, path.late)); el = mix(from.el, to.el, t);      /* 고개는 가까운 쪽으로 한 번에, 고르게 */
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
    { const n = 11, u = (TP * 1.35) % (n + 3), k = Math.floor(u), f = u - k, step = j => j < 0 ? [-5.6, 4.62] : j < n ? [-4.4 + j * .95, .42 * (n - j)] : [5.6 + (j - n + .4) * .9, 0], a = step(k - 1), b = step(k), y = mix(a[1], b[1], f) + 4 * f * (1 - f) * .62, q = u > n + 1.6 ? clamp((n + 2.4 - u) * 1.3) : clamp(u * 3); hop.position.copy(V(Math.min(mix(a[0], b[0], f), 6.5), -5.6, y + .34)); hop.scale.setScalar(.34 * q + .001); const g = f < .5 ? a : b; hopS.position.copy(V(Math.min(mix(a[0], b[0], f), 6.5), -5.6, g[1] + .015)); hopS.scale.setScalar((.75 - .3 * 4 * f * (1 - f)) * q + .001); }
    floats.forEach(m => { const { x, y, k } = m.userData; m.position.copy(V(x + Math.sin(TP * .16 + k * 2) * .5, y + Math.cos(TP * .13 + k) * .35, -.03 + Math.sin(TP * 1.1 + k * 2) * .035)); m.rotation.set(Math.PI / 2 + Math.sin(TP * .9 + k) * .05, Math.sin(TP * .7 + k) * .05, TP * .12 + k); });
    climb.forEach((m, k) => { const u = (TP * .055 + k / 3) % 1, a = 2.6 + .2 + u * 23 * .33; m.position.copy(V(35.1 + 1.9 * Math.cos(a), -3.3 + 1.9 * Math.sin(a), .28 * (u * 23 + 1) + .3 + Math.abs(Math.sin(u * 23 * Math.PI)) * .22)); m.scale.setScalar(.3 * sm(0, .03, u) * sm(1, .96, u) + .001); });
    ring.forEach((m, k) => m.rotation.set(TP * (.35 + k * .13) + k, TP * (.28 - k * .17), k)); core.position.y = 2.75 + Math.sin(TP * .9) * .06;
    orb.position.y = 3.45 + Math.sin(TP * .7) * .10; moons.forEach((m, k) => { const a = TP * (.5 - k * .07) + k * 1.7, r = 1.7 + k * .42; m.position.copy(V(-2.8 + Math.cos(a) * r, 18.8 + Math.sin(a) * r, 3.45 + Math.sin(a * 1.3 + k) * .5)); });
    if (pour < BF - 1 && S.t > .3) pour = Math.min(BF - 1, pour + dt * 20); const f = Math.floor(pour), g = Math.min(BF - 1, f + 1), w = pour - f;
    for (let i = 0; i < BN; i++) { kick[i * 2 + 1] -= dt * 14; kick[i * 2] += kick[i * 2 + 1] * dt; if (kick[i * 2] < 0) { kick[i * 2] = 0; kick[i * 2 + 1] = kick[i * 2 + 1] < -1.4 ? -kick[i * 2 + 1] * .42 : 0; } const a = (f * BN + i) * 3, b = (g * BN + i) * 3; O.position.set(32 + mix(bq[a], bq[b], w), mix(bq[a + 2], bq[b + 2], w) + kick[i * 2], -16 - mix(bq[a + 1], bq[b + 1], w)); O.scale.setScalar(AS.balls.r[i] / 1000); O.updateMatrix(); pile.setMatrixAt(i, O.matrix); } pile.visible = pour > 0; pile.instanceMatrix.needsUpdate = true;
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
      tw = gsap.to(S, { t: 1, duration: path.step ? 5 : 5.8, ease: 'sine.inOut', onComplete: land }); const w = { v: off }; gsap.to(w, { v: o, duration: 5, ease: 'sine.inOut', onUpdate() { off = w.v; } });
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
})();
