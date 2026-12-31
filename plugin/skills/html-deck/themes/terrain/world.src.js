/* 산과 호수(3D) — three.js r170(MIT). 묶는 법: scripts/build_three.sh · 소재(assets.js) 굽는 법: 저장소 tools/terrain
   - 땅: 하천 침식을 계산해 구운 높이 격자 + 결(법선) 지도. 바위·풀·눈은 스캔 소재(CC0)의 결을 세 방향에서 입힘. 격자를 셰이더가 읽어 해의 방향대로 산그늘
   - 물: 두 단 폭포와 강이 호수로 흘러든다. 호수는 거울 카메라로 한 번 더 그려 비치고, 커서가 지나간 자리에 물결이 번짐
   - 구름: 산허리를 넘어 흐르는 입체 구름과 골짜기 안개(반의 반 크기로 광선을 따라가며 쌓아 산에 가려짐)
   - 하루: 진행도 p=0→1 이 새벽 → 아침 → 한낮 → 노을 → 밤. 하늘은 실제 하늘 사진(CC0)을 이어 붙임
   - 마무리: 빛 번짐 · 빛줄기 · 가까운 것의 초점 흐림 · 필름 색
   - 커서: 숲과 풀이 눕고, 새떼가 비켜 날고, 빛 알갱이(낮엔 꽃가루, 밤엔 반딧불이)가 모임. 끌면 둘러봄 */
import {
  WebGLRenderer, WebGLRenderTarget, Scene, PerspectiveCamera, Color, Mesh, SphereGeometry, PlaneGeometry, ShaderMaterial, IcosahedronGeometry,
  BackSide, DoubleSide, BufferGeometry, BufferAttribute, InstancedBufferGeometry, InstancedBufferAttribute, Points, Texture, Data3DTexture, DepthTexture, DataUtils,
  AdditiveBlending, Vector2, Vector3, Matrix4, DataTexture, RedFormat, RGBAFormat, HalfFloatType, UnsignedIntType, UnsignedByteType, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, ClampToEdgeWrapping,
} from 'three';
import { unzlibSync } from 'three/examples/jsm/libs/fflate.module.js';

(function () {
  const cv = document.getElementById('tr3d'), AS = window.TERRAIN_ASSETS;
  if (!cv || !AS || document.documentElement.classList.contains('flat') || new URLSearchParams(location.search).has('flat')) return;
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); }
  catch (e) { console.warn('WebGL 없음 — 평면 배경', e); return; }
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), mix = (a, b, k) => a + (b - a) * k;
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const W = 1920, H = 1080;

  /* ---------- 소재 ---------- */
  const SZ = 1200, SG = 512, G = SG + 1, CELL = SZ / SG, hs = new Float32Array(G * G);
  { const b = unzlibSync(Uint8Array.from(atob(AS.h), c => c.charCodeAt(0))), n = G * G, q = new Uint16Array(n);
    for (let k = 0; k < n; k++) q[k] = b[k] | b[n + k] << 8;
    for (let k = G; k < n; k++) q[k] += q[k - G];
    for (let j = 0; j < G; j++) for (let i = 1; i < G; i++) q[j * G + i] += q[j * G + i - 1];
    for (let k = 0; k < n; k++) hs[k] = q[k] / 100 - 20; }
  function ht(x, z) {
    const u = clamp((x + SZ / 2) / CELL, 0, SG - .001), v = clamp((z + SZ / 2) / CELL, 0, SG - .001), i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, k = j * G + i;
    return mix(mix(hs[k], hs[k + 1], a), mix(hs[k + G], hs[k + G + 1], a), b);
  }
  const hT = new DataTexture(Uint16Array.from(hs, v => DataUtils.toHalfFloat(v)), G, G, RedFormat, HalfFloatType); hT.magFilter = hT.minFilter = LinearFilter; hT.needsUpdate = true;
  let left = 0;
  const pic = (src, o) => { const t = new Texture(), im = new Image(); left++; t.wrapS = t.wrapT = RepeatWrapping; t.minFilter = LinearMipmapLinearFilter; t.anisotropy = 8; Object.assign(t, o);
    im.onload = () => { t.image = im; t.needsUpdate = true; if (!--left) { cv.style.opacity = 1; if (window.deckHold) again(); } }; im.src = src; return t; };
  cv.style.cssText += ';opacity:0;transition:opacity .5s';
  const SKY = AS.sky.map(s => pic(s.img, { wrapT: ClampToEdgeWrapping })), nT = pic(AS.nor, { wrapS: ClampToEdgeWrapping, wrapT: ClampToEdgeWrapping, flipY: false }), horT = pic(AS.hor, { wrapS: ClampToEdgeWrapping, wrapT: ClampToEdgeWrapping, flipY: false, minFilter: LinearFilter }), rock = pic(AS.rock), turf = pic(AS.grass), snowT = pic(AS.snow), firA = pic(AS.fir_a, { wrapS: ClampToEdgeWrapping, wrapT: ClampToEdgeWrapping, premultiplyAlpha: false }), firN = pic(AS.fir_n, { wrapS: ClampToEdgeWrapping, wrapT: ClampToEdgeWrapping });
  /* 구름 결: 이음매 없는 3D 잡음 (R 큰 뭉치, G 잔 뭉치) */
  const n3 = (() => {
    const n = 48, d = new Uint8Array(n * n * n * 4), cell = c => { const p = new Float32Array(c * c * c * 3).map(rnd); return (x, y, z) => { x *= c; y *= c; z *= c; const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z); let m = 9;
      for (let k = -1; k < 2; k++) for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) { const q = (((Z + k + c) % c * c + (Y + j + c) % c) * c + (X + i + c) % c) * 3, a = X + i + p[q] - x, b = Y + j + p[q + 1] - y, e = Z + k + p[q + 2] - z, l = a * a + b * b + e * e; if (l < m) m = l; } return 1 - Math.min(1, Math.sqrt(m)); }; };
    const val = c => { const p = new Float32Array(c * c * c).map(rnd), f = t => t * t * (3 - 2 * t); return (x, y, z) => { x *= c; y *= c; z *= c; const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), a = f(x - X), b = f(y - Y), e = f(z - Z), g = (i, j, k) => p[(((Z + k) % c) * c + (Y + j) % c) * c + (X + i) % c];
      return mix(mix(mix(g(0, 0, 0), g(1, 0, 0), a), mix(g(0, 1, 0), g(1, 1, 0), a), b), mix(mix(g(0, 0, 1), g(1, 0, 1), a), mix(g(0, 1, 1), g(1, 1, 1), a), b), e); }; };
    const v = [val(4), val(8), val(16)], w = [cell(4), cell(8), cell(14)];
    for (let k = 0, o = 0; k < n; k++) for (let j = 0; j < n; j++) for (let i = 0; i < n; i++, o += 4) { const x = i / n, y = j / n, z = k / n, a = v[0](x, y, z) * .55 + v[1](x, y, z) * .3 + v[2](x, y, z) * .15, b = w[0](x, y, z), c = w[1](x, y, z), e = w[2](x, y, z);
      d[o] = 255 * clamp(a * .5 + (b * .6 + c * .4) * .5); d[o + 1] = 255 * clamp(c * .6 + e * .4); d[o + 2] = 255 * v[1](x, y, z); d[o + 3] = 255; }
    const t = new Data3DTexture(d, n, n, n); t.format = RGBAFormat; t.type = UnsignedByteType; t.minFilter = t.magFilter = LinearFilter; t.wrapS = t.wrapT = t.wrapR = RepeatWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t;
  })();
  /* 물결 결: 여러 방향의 잔물결을 더한 이음매 없는 그림 (기울기 x·z, 높이) */
  const wT = (() => {
    const n = 256, d = new Uint8Array(n * n * 4), ws = Array.from({ length: 34 }, () => { const k = 2 + Math.floor(Math.pow(rnd(), 1.6) * 26), a = (rnd() - .5) * 2.6 + .5; return [Math.round(Math.cos(a) * k) || 1, Math.round(Math.sin(a) * k), rnd() * 6.3, 1 / (k + 1.5)]; });
    const sn = Float32Array.from({ length: 1024 }, (_, i) => Math.sin(i / 1024 * Math.PI * 2));
    for (let j = 0, o = 0; j < n; j++) for (let i = 0; i < n; i++, o += 4) { let gx = 0, gz = 0, h = 0; for (const w of ws) { const f = Math.round((w[0] * i + w[1] * j) / n * 1024 + w[2] * 163) & 1023, c = sn[(f + 256) & 1023] * w[3]; gx += c * w[0]; gz += c * w[1]; h += sn[f] * w[3]; } d[o] = clamp(128 + gx * 17, 0, 255); d[o + 1] = clamp(128 + gz * 17, 0, 255); d[o + 2] = clamp(128 + h * 60, 0, 255); d[o + 3] = 255; }
    const t = new DataTexture(d, n, n, RGBAFormat); t.wrapS = t.wrapT = RepeatWrapping; t.magFilter = LinearFilter; t.minFilter = LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
  })();

  /* ---------- 하루의 빛 ---------- */
  const C = h => new Color(h);
  /* p, 하늘 위, 지평선, 해 빛, 세기, 해 방위(북=0, 동=+)°, 높이°, 그늘 빛, 안개, 별, 구름, 하늘 사진, 사진 밝기, 노출 */
  const DAY = [
    [0, C(0x3a5690), C(0xe8b094), C(0xffb27c), 5.4, 92, 17, C(0x7280b4), .45, .04, .5, 0, 1.0, 1.0],
    [.2, C(0x2a68b4), C(0xc9dfea), C(0xffdcae), 5.0, 70, 32, C(0x86a4cc), .4, 0, .5, 1, .92, .84],
    [.46, C(0x1f63b0), C(0xb5d5e8), C(0xfff0da), 5.0, 122, 46, C(0x8fb0d6), .2, 0, .56, 1, 1, .78],
    [.7, C(0x2f4d8c), C(0xecbf90), C(0xffa863), 5.4, -88, 17, C(0x7a7fae), .42, 0, .6, 2, 1.0, 1.0],
    [.85, C(0x2b2c66), C(0xb88592), C(0xff9c80), 2.7, -50, 9, C(0x666c9c), .6, .4, .5, 3, .62, 1.05],
    [1, C(0x050b1e), C(0x24406e), C(0xb4ccff), 2.1, 8, 26, C(0x50699c), .5, 1, .36, 3, .1, 1.25],
  ];
  const v2n = () => new Vector2();
  const U = {
    uT: { value: 0 }, uTs: { value: 0 }, uZen: { value: C(0) }, uHor: { value: C(0) }, uSunC: { value: C(0) }, uSun: { value: new Vector3(0, 1, 0) }, uAmb: { value: C(0) }, uExp: { value: 1 },
    uMist: { value: 0 }, uStar: { value: 0 }, uCloud: { value: 0 }, uH: { value: hT }, uPtr: { value: new Vector3(0, -99, 0) }, uGust: { value: 0 }, uSoft: { value: 0 },
    uSkA: { value: SKY[0] }, uSkB: { value: SKY[0] }, uSkM: { value: 0 }, uPA: { value: new Vector3() }, uPB: { value: new Vector3() }, uN3: { value: n3 }, uHz: { value: horT }, uAz: { value: 0 },
  };
  function light(p) {
    let k = 0; while (k < DAY.length - 2 && p > DAY[k + 1][0]) k++;
    const a = DAY[k], b = DAY[k + 1], f = clamp((p - a[0]) / (b[0] - a[0])), m = i => mix(a[i], b[i], f);
    U.uZen.value.copy(a[1]).lerp(b[1], f); U.uHor.value.copy(a[2]).lerp(b[2], f); U.uSunC.value.copy(a[3]).lerp(b[3], f).multiplyScalar(m(4)); U.uAmb.value.copy(a[7]).lerp(b[7], f);
    const az = m(5) * Math.PI / 180, el = m(6) * Math.PI / 180;
    U.uSun.value.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el));
    U.uAz.value = clamp((m(5) + 90) / 14.4, 0, 15);
    U.uMist.value = m(8); U.uStar.value = m(9); U.uCloud.value = m(10); U.uExp.value = m(13);
    U.uSkA.value = SKY[a[11]]; U.uSkB.value = SKY[b[11]]; U.uSkM.value = f;
    U.uPA.value.set(AS.sky[a[11]].u, a[5] * Math.PI / 180, a[12]); U.uPB.value.set(AS.sky[b[11]].u, b[5] * Math.PI / 180, b[12]);
  }

  const COMMON = `
    precision highp float; precision highp sampler3D;
    uniform float uT, uTs, uMist, uStar, uCloud, uGust, uSoft, uSkM; uniform vec3 uZen, uHor, uSunC, uSun, uAmb, uPtr, uPA, uPB; uniform float uAz; uniform sampler2D uH, uHz, uSkA, uSkB; uniform sampler3D uN3;
    float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
    float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
    float fb(vec2 p){ float s = 0., a = .5; for(int i=0;i<4;i++){ s += a*vn(p); p = p*2.03 + 17.; a *= .5; } return s; }
    float hAt(vec2 w){ return textureLod(uH, ((w / ${SZ}. + .5) * ${SG}. + .5) / ${G}., 0.).r; }
    /* 산그늘: 미리 잰 산마루 높이각(해가 지나는 방위 16곳, tools/terrain/light.cpp)과 해 높이를 견줌 */
    float hz1(vec2 u, float k){ return textureLod(uHz, (vec2(mod(k, 4.), floor(k * .25 + .001)) + clamp(u, .002, .998)) * .25, 0.).r * 1.2; }
    float shade(vec3 w){ vec2 u = w.xz / ${SZ}. + .5; float k = floor(uAz), e = mix(hz1(u, k), hz1(u, min(k + 1., 15.)), uAz - k) - max(w.y - hAt(w.xz) - .5, 0.) * .022, s = asin(uSun.y); return smoothstep(e - .012, e + .035, s); }
    /* 흘러가는 구름 그림자 */
    float cs(vec3 w){ vec2 p = w.xz + uSun.xz / max(uSun.y, .25) * (95. - w.y); return 1. - .62 * uCloud * 1.6 * smoothstep(.42, .62, texture(uN3, vec3(p * .0021 + vec2(uTs * .0035, 0.), .3)).r); }
    vec3 sk1(sampler2D t, vec3 d, vec3 P, float lod){ float az = atan(d.x, -d.z); vec2 uv = vec2(P.x + (az - P.y) / 6.28318, 1. - (90. - degrees(asin(clamp(d.y, -.02, 1.)))) / 91.4); vec3 c = pow(textureLod(t, uv, lod).rgb, vec3(2.2)); return -log(1. - min(c, .985)) * P.z; }
    vec3 skyC(vec3 d, float lod){ vec3 c = sk1(uSkA, d, uPA, lod); if (uSkM > .001) c = mix(c, sk1(uSkB, d, uPB, lod), uSkM); return mix(c, mix(uHor, uZen, pow(clamp(d.y * 1.7, 0., 1.), .55)) * .55, uStar * uStar); }
    vec3 haze(vec3 d){ float g = max(dot(normalize(vec3(d.x, max(d.y, 0.), d.z)), uSun), 0.); return mix(skyC(normalize(vec3(d.x, .06, d.z)), 6.), uHor, .35) * .92 + uSunC * (pow(g, 6.) * .025 + pow(g, 30.) * .05); }
    vec3 fogged(vec3 c, vec3 w){
      vec3 v = w - cameraPosition; float d = length(v); v /= d;
      float f = (1. - exp(-pow(d * .00135, 1.6))) * mix(1., .55, smoothstep(40., 190., w.y));
      return mix(c, haze(v), clamp(f, 0., 1.));
    }`;
  const mat = (vs, fs, o) => new ShaderMaterial(Object.assign({ uniforms: Object.assign({}, U, o && o.u), vertexShader: COMMON + vs, fragmentShader: COMMON + fs }, o && o.p));
  const scene = new Scene(), cam = new PerspectiveCamera(42, W / H, .6, 3000);

  /* 하늘 */
  const sky = new Mesh(new SphereGeometry(1500, 48, 24), mat(
    `varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
    `varying vec3 vP; void main(){
      vec3 d = normalize(vP); float g = max(dot(d, uSun), 0.); vec3 c = skyC(d, 0.);
      if (uStar > .01 && d.y > 0.) { vec2 q = vec2(atan(d.x, -d.z) * 90., asin(d.y) * 90.); for (int k = 0; k < 2; k++) { vec2 i = floor(q); float r = hash(i); vec2 o = vec2(hash(i + 3.1), hash(i + 7.7)) * .7 + .15;
          c += uStar * step(.9, r) * smoothstep(.13, .0, length(fract(q) - o)) * (.6 + .4 * sin(uT * (1. + r * 3.) + r * 90.)) * pow(hash(i + 1.7), 3.) * 3.2 * mix(vec3(1., .85, .7), vec3(.75, .87, 1.), hash(i + 9.)) * smoothstep(.02, .2, d.y); q = q * 2.3 + 31.; }
        vec3 ax = normalize(vec3(.55, .5, .66)); float b = dot(d, ax); vec3 e = d * 3.; float n = texture(uN3, e * .16).r, n1 = texture(uN3, e * .43).r; c += uStar * exp(-b * b * 22.) * vec3(.20, .23, .36) * smoothstep(.3, .85, n * .7 + n1 * .5) * .9; }
      float mo = smoothstep(.99962, .99972, g); c += uStar * mo * vec3(1.6, 1.7, 1.9) * (.75 + .4 * texture(uN3, d * 9.).r) + uSunC * (pow(g, 700.) * .35 + pow(g, 60.) * .04);
      gl_FragColor = vec4(c, 1.); }`, { p: { side: BackSide, depthWrite: false } }));
  sky.renderOrder = 5; sky.frustumCulled = false; scene.add(sky);

  /* 스캔 소재를 세 방향에서 입힘: xy 결, z 밝기 */
  const TRI = `vec3 tri(sampler2D t, vec3 p, vec3 w){ return texture2D(t, p.zy).xyz * w.x + texture2D(t, p.xz).xyz * w.y + texture2D(t, p.xy).xyz * w.z; }`;
  /* 땅 */
  const lp = new Float32Array(G * G * 3), grid = st => { const m = SG / st, a = new Uint32Array(m * m * 6); let o = 0; for (let j = 0; j < SG; j += st) for (let i = 0; i < SG; i += st) { const q = j * G + i; a.set([q, q + st * G, q + st, q + st, q + st * G, q + st * G + st], o); o += 6; } return new BufferAttribute(a, 1); };
  for (let k = 0; k < G * G; k++) lp.set([(k % G) * CELL - SZ / 2, hs[k], Math.floor(k / G) * CELL - SZ / 2], k * 3);
  const lpA = new BufferAttribute(lp, 3), geoOf = st => { const g = new BufferGeometry(); g.setAttribute('position', lpA); g.setIndex(grid(st)); return g; }, fine = geoOf(1), rough = geoOf(4);
  const land = new Mesh(fine, mat(
    `varying vec3 vW; varying float vS; void main(){ vW = position; vS = 1.; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }`,
    `uniform float uClip; uniform sampler2D uNor, uRock, uTurf, uSnow; varying vec3 vW; varying float vS; ${TRI} void main(){
      if (uClip > .5 && vW.y < -.05) discard;
      vec3 nm = texture2D(uNor, vW.xz / ${SZ}. + .5).xyz; vec2 nx = nm.xy * 2. - 1.; vec3 N0 = normalize(vec3(nx.x, sqrt(max(1. - dot(nx, nx), .02)), nx.y)); float ao = nm.z * 1.1, up = N0.y, dist = length(vW - cameraPosition);
      float n1 = fb(vW.xz * .035), n2 = vn(vW.xz * .5 + vW.y * .3), near = smoothstep(150., 20., dist);
      vec3 w = pow(abs(N0), vec3(5.)); w /= w.x + w.y + w.z;
      vec3 r1 = tri(uRock, vW * .026, w), r2 = tri(uRock, vW * .11 + .37, w), t1 = texture2D(uTurf, vW.xz * .05).xyz, t2 = texture2D(uTurf, vW.xz * .23).xyz, s1 = texture2D(uSnow, vW.xz * .04).xyz;
      vec2 dR = (r1.xy - .5) * 1.5 + (r2.xy - .5) * mix(.5, 1.5, near), dT = (t1.xy - .5) * .6 + (t2.xy - .5) * near * 1.3, dS = (s1.xy - .5) * .7;
      float lR = r1.z * .6 + r2.z * .4, lT = t1.z * .5 + t2.z * .5;
      vec3 rockC = mix(vec3(.105, .10, .105), vec3(.40, .375, .35), lR) * mix(vec3(.86, .93, 1.06), vec3(1.1, 1., .87), n1 * 1.3) * (.75 + .5 * vn(vec2(vW.y * .16 + n1 * 5., n1 * 3.)));
      vec3 turfC = mix(vec3(.035, .062, .018), vec3(.17, .185, .06), lT * .75 + n1 * .5) * mix(vec3(1.), vec3(1.35, 1.0, .62), smoothstep(48., 92., vW.y + n1 * 30.));
      float kT = smoothstep(.70, .84, up + (lR - .5) * .16 + (n1 - .47) * .2) * smoothstep(112., 74., vW.y + n1 * 34.);
      float kS = smoothstep(82., 122., vW.y + n1 * 62. - 26. + (1. - ao) * 26.) * smoothstep(.46, .66, up + (lR - .5) * .22 + (n2 - .5) * .1);
      vec3 c = mix(rockC, turfC, kT); vec2 dn = mix(dR, dT, kT);
      float sh = smoothstep(2.4, .3, vW.y + (n2 - .5) * 1.6); c = mix(c, mix(vec3(.20, .17, .13), vec3(.38, .34, .28), lR) * (.55 + .45 * smoothstep(.1, 1.2, vW.y)), sh);
      c = mix(c, vec3(.80, .85, .92) * (.86 + .18 * s1.z), kS); dn = mix(dn, dS, kS);
      vec3 N = normalize(N0 + vec3(dn.x, 0., dn.y) * (1. - w.y * .3) + vec3(0., (dn.x + dn.y) * .35 * (1. - w.y), 0.));
      float sun = shade(vW), dif = max(dot(N, uSun), 0.) * sun * cs(vW);
      vec3 V = normalize(cameraPosition - vW), Hf = normalize(V + uSun);
      vec3 col = c * (uSunC * dif * .62 + uAmb * ao * (.50 + .40 * N.y) + uSunC * .075 * ao * (1. - N.y * .5));
      col += uSunC * kS * pow(max(dot(N, Hf), 0.), 40.) * .10 * sun + c * uSunC * kS * .05 * sun;
      gl_FragColor = vec4(fogged(col, vW), 1.); }`, { u: { uClip: { value: 0 }, uNor: { value: nT }, uRock: { value: rock }, uTurf: { value: turf }, uSnow: { value: snowT } } }));
  land.frustumCulled = false; scene.add(land);
  const uClip = land.material.uniforms.uClip;

  /* 강 길: [x, z, 물높이, 길이] */
  const RV = AS.river, nearRiver = (x, z) => { let m = 1e9; for (let i = 0; i < RV.length; i += 3) { const a = RV[i][0] - x, b = RV[i][1] - z, l = a * a + b * b; if (l < m) m = l; } return Math.sqrt(m); };
  const slope = (x, z) => Math.hypot(ht(x + 2, z) - ht(x - 2, z), ht(x, z + 2) - ht(x, z - 2)) / 4;
  const patch = (x, z) => Math.sin(x * .021 + 1.3) * Math.cos(z * .024 - .6) + .6 * Math.sin(x * .053 + z * .041) + .35 * Math.sin(z * .11 - x * .07);
  const BEND = `vec2 lean(vec3 o){ vec2 d = o.xz - uPtr.xz; float r = length(d) + .001; return vec2(sin(uT * 1.3 + o.x * .08 + o.z * .05), cos(uT * 1.1 + o.z * .09)) * .014 + d / r * exp(-r * r / 420.) * (.08 + uGust * .3); }`;

  /* 숲: 전나무 모델을 찍은 그림(색·투명·결) 여섯 가지. 늘 카메라를 보고 서며 결로 빛을 받음 */
  const trees = [];
  for (let q = 0; q < 260000 && trees.length < 22000; q++) {
    const x = (rnd() - .5) * 860, z = (rnd() - .5) * 860, y = ht(x, z), r = Math.hypot(x, z);
    if (y < 1.3 || y > 96 - rnd() * 34) continue;
    if (slope(x, z) > 1.15 - y * .002 || patch(x, z) < -.8 + y * .010 - rnd() * .5) continue;
    if (nearRiver(x, z) < 9 || x > -60 && x < 60 && z > 52 && z < 210 && r > 60 && Math.abs(x + 6) < 26 + (z - 60) * .2) continue;
    trees.push([x, y - .25, z, (4.6 + rnd() * 4.8) * (y > 60 ? .72 : 1), Math.floor(rnd() * 6), rnd(), rnd() < .5 ? -1 : 1]);
  }
  /* 물가의 큰 나무 몇 그루: 화면 앞을 액자처럼 잡아 깊이를 만든다 */
  [[-31, 74, 17], [-37, 66, 14], [34, 70, 13], [-70, 34, 16], [78, 20, 15], [-24, 96, 13]].forEach(([x, z, s], i) => trees.push([x, Math.max(.2, ht(x, z)) - .3, z, s, i % 6, .4, i % 2 ? 1 : -1]));
  const fg = new InstancedBufferGeometry(); fg.setAttribute('position', new BufferAttribute(new Float32Array([-.5, 0, 0, .5, 0, 0, .5, 1, 0, -.5, 0, 0, .5, 1, 0, -.5, 1, 0]), 3));
  fg.setAttribute('aO', new InstancedBufferAttribute(new Float32Array(trees.flatMap(t => t.slice(0, 4))), 4)); fg.setAttribute('aV', new InstancedBufferAttribute(new Float32Array(trees.flatMap(t => t.slice(4))), 3)); fg.instanceCount = trees.length;
  const forest = new Mesh(fg, mat(`attribute vec4 aO; attribute vec3 aV; varying vec2 vU; varying vec3 vW, vR, vUp, vF; varying float vS, vC, vK; ${BEND}
    void main(){ vec3 to = cameraPosition - aO.xyz; float dn = clamp(to.y / (length(to) + .01), 0., 1.); vF = normalize(vec3(to.x, 0., to.z)); vR = normalize(cross(vec3(0., 1., 0.), vF)); vUp = normalize(vec3(0., 1., 0.) - vF * dn * .55);
      vec3 p = aO.xyz + vR * position.x * aO.w * .58 + vUp * position.y * aO.w; p.xz += lean(aO.xyz) * position.y * position.y * aO.w;
      vU = vec2((aV.x + .5 + position.x * aV.z * .985) / 6., position.y); vW = p; vC = aV.y; vK = aV.z; vS = shade(aO.xyz + vec3(0., aO.w * .55, 0.)) * cs(aO.xyz); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
    `uniform sampler2D uA, uB; varying vec2 vU; varying vec3 vW, vR, vUp, vF; varying float vS, vC, vK;
    void main(){ vec4 t = texture2D(uA, vU); float lod = max(0., log2(max(length(dFdx(vU * vec2(1536., 512.))), length(dFdy(vU * vec2(1536., 512.)))))); float a = t.a * (1. + lod * .42); if (a < .38) discard;
      vec3 q = texture2D(uB, vU).xyz * 2. - 1.; vec3 N = normalize(vR * q.x * vK + vec3(0., 1., 0.) * (q.y + .25) + vF * max(q.z, .15)); float x = abs(vU.x * 6. - floor(vU.x * 6.) - .5) * 2., in_ = clamp(.35 + x * .9 + vU.y * .35, 0., 1.);
      vec3 al = pow(t.rgb, vec3(2.2)) * mix(vec3(.85, 1.05, .9), vec3(1.45, 1.25, .7), vC * vC) * 1.15; al = mix(al, vec3(.72, .78, .86), smoothstep(62., 100., vW.y + vC * 22.) * smoothstep(.15, .7, N.y) * .8);
      vec3 v = -normalize(cameraPosition - vW); float back = pow(max(dot(v, uSun), 0.), 5.) * (1. - in_ * .4);
      vec3 col = al * (uSunC * vS * (max(dot(N, uSun) * .75 + .25, 0.) * .72 * in_ + back * .9) + uAmb * in_ * (.40 + .32 * N.y));
      gl_FragColor = vec4(fogged(col, vW), 1.); }`, { u: { uA: { value: firA }, uB: { value: firN } }, p: { side: DoubleSide } }));
  forest.frustumCulled = false; scene.add(forest);

  /* 바위: 물가와 강가 */
  const stones = [];
  for (let q = 0; q < 60000 && stones.length < 620; q++) { const x = (rnd() - .5) * 300, z = -170 + rnd() * 300, y = ht(x, z), d = nearRiver(x, z); if (!(y > -.7 && y < 1.5 && rnd() < .5 || d > 5.5 && d < 12 && y > 1) || slope(x, z) > .55) continue; stones.push([x, y, z, .35 + Math.pow(rnd(), 5) * 3.4, rnd() * 6.3, rnd()]); }
  const ig = new IcosahedronGeometry(1, 4), sg = new InstancedBufferGeometry(); { const P = ig.attributes.position; for (let k = 0; k < P.count; k++) { const x = P.getX(k), y = P.getY(k), z = P.getZ(k), n = 1 + .22 * Math.sin(x * 3.1 + 1) * Math.cos(z * 2.7) + .13 * Math.sin(y * 6.3 + x * 4.1) + .07 * Math.sin(z * 11 + y * 9), f = Math.max(.66, Math.abs(x) + Math.abs(y) + Math.abs(z)) / 1.35; P.setXYZ(k, x * n / f, y * n * .68 / f, z * n / f); } ig.computeVertexNormals(); }
  sg.setAttribute('position', ig.attributes.position); sg.setAttribute('normal', ig.attributes.normal); sg.setAttribute('aO', new InstancedBufferAttribute(new Float32Array(stones.flatMap(s => s.slice(0, 4))), 4)); sg.setAttribute('aV', new InstancedBufferAttribute(new Float32Array(stones.flatMap(s => [Math.cos(s[4]), Math.sin(s[4]), s[5]])), 3)); sg.instanceCount = stones.length;
  const boulders = new Mesh(sg, mat(`attribute vec4 aO; attribute vec3 aV; varying vec3 vW, vN, vL; varying float vS; void main(){ mat2 m = mat2(aV.x, aV.y, -aV.y, aV.x); vec3 p = position * vec3(1., .75 + aV.z * .5, .8 + aV.z * .4), n = normal; p.xz = m * p.xz; n.xz = m * n.xz; vL = p * aO.w + aV.z * 30.; vW = p * aO.w + aO.xyz; vN = n; vS = shade(aO.xyz + vec3(0., aO.w + .5, 0.)) * cs(aO.xyz); gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }`,
    `uniform sampler2D uRock; varying vec3 vW, vN, vL; varying float vS; ${TRI} void main(){ vec3 N = normalize(vN), w = pow(abs(N), vec3(4.)); w /= w.x + w.y + w.z; vec3 r = tri(uRock, vL * .22, w), r2 = tri(uRock, vL * .8, w); N = normalize(N + (vec3(r.x, r.y, r.x) - .5) * 1.3 + (vec3(r2.y, r2.x, r2.y) - .5) * .7);
      vec3 c = mix(vec3(.10, .10, .105), vec3(.42, .40, .37), r.z * .6 + r2.z * .4); c = mix(c, vec3(.07, .095, .025), smoothstep(.55, .9, N.y + (r2.z - .5) * .5) * .75 * smoothstep(.5, 1.4, vW.y)); float wet = smoothstep(.75, .1, vW.y); c *= 1. - wet * .55;
      vec3 V = normalize(cameraPosition - vW); vec3 col = c * (uSunC * max(dot(N, uSun), 0.) * vS * .62 + uAmb * (.34 + .34 * N.y) * smoothstep(-.6, .5, vN.y + .4)) + uSunC * wet * vS * pow(max(dot(N, normalize(V + uSun)), 0.), 60.) * .25;
      gl_FragColor = vec4(fogged(col, vW), 1.); }`, { u: { uRock: { value: rock } } }));
  boulders.frustumCulled = false; scene.add(boulders);

  /* 풀과 들꽃 */
  const blades = [];
  for (let q = 0; q < 90000 && blades.length < 16000; q++) { const x = -75 + rnd() * 150, z = 40 + rnd() * 90, y = ht(x, z); if (y < .55 || y > 9 || Math.sin(x * .19) * Math.cos(z * .23) + .5 * Math.sin(x * .47 + z * .39) < -.45) continue; blades.push([x, y - .08, z, .55 + rnd() * .95, rnd() * 6.3, rnd()]); }
  const gg = new InstancedBufferGeometry(); gg.setAttribute('position', new BufferAttribute(new Float32Array([-.045, 0, 0, .045, 0, 0, .035, .7, .06, -.045, 0, 0, .035, .7, .06, -.02, .7, .06, -.02, .7, .06, .035, .7, .06, .03, 1.35, .28]), 3)); gg.setAttribute('aS', new BufferAttribute(new Float32Array([.2, .2, .7, .2, .7, .7, .7, .7, 1.25]), 1));
  gg.setAttribute('aO', new InstancedBufferAttribute(new Float32Array(blades.flatMap(b => b.slice(0, 4))), 4)); gg.setAttribute('aV', new InstancedBufferAttribute(new Float32Array(blades.flatMap(b => [Math.cos(b[4]), Math.sin(b[4]), b[5]])), 3)); gg.instanceCount = blades.length;
  const grass = new Mesh(gg, mat(`attribute float aS; attribute vec4 aO; attribute vec3 aV; varying vec3 vW; varying float vS, vK, vC; ${BEND} void main(){ vec3 p = position; p.xz = mat2(aV.x, aV.y, -aV.y, aV.x) * p.xz; p = p * aO.w + aO.xyz; p.xz += lean(aO.xyz) * 3.2 * position.y * position.y * aO.w; vW = p; vK = aS; vC = aV.z; vS = shade(aO.xyz + vec3(0., 1., 0.)) * cs(aO.xyz); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
    `varying vec3 vW; varying float vS, vK, vC; void main(){ vec3 c = mix(vec3(.045, .085, .02), vec3(.24, .22, .07), vC * vC) * vK; if (vC > .955 && vK > .95) c = mix(vec3(.62, .30, .55), vec3(.85, .62, .22), step(.978, vC)); vec3 v = normalize(vW - cameraPosition); float back = pow(max(dot(v, uSun), 0.), 3.); gl_FragColor = vec4(fogged(c * (uSunC * vS * (.34 + back * .9) + uAmb * .5), vW), 1.); }`, { p: { side: DoubleSide } }));
  grass.frustumCulled = false; scene.add(grass);

  /* 호수 */
  const RT = new WebGLRenderTarget(960, 540, { type: HalfFloatType }), refM = new Matrix4(), RIP = 14, rip = new Float32Array(RIP * 4).fill(-99), FB = [RV.find(r => r[3] > AS.falls[0] - 3), RV.find(r => r[3] > AS.falls[1] - 3)].map(r => new Vector3(r[0], r[2], r[1]));
  const uFall = { value: FB };
  const lake = new Mesh(new PlaneGeometry(300, 300, 1, 1), mat(
    `uniform mat4 uRef; varying vec3 vW; varying vec4 vR; void main(){ vW = vec3(position.x, 0., -position.y); vR = uRef * vec4(vW, 1.); gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }`,
    `uniform sampler2D uTex, uWav; uniform vec4 uRip[${RIP}]; uniform vec3 uFall[2]; uniform float uMir; varying vec3 vW; varying vec4 vR;
     void main(){
      float dep = -hAt(vW.xz); if (dep < -.12) discard;
      vec3 v = vW - cameraPosition; float d = length(v); v /= d; vec2 p = vW.xz;
      vec4 a = texture2D(uWav, p * .021 + uT * vec2(.0055, .0035)), b = texture2D(uWav, p.yx * .057 - uT * vec2(.009, .012)), e = texture2D(uWav, p * .19 + uT * vec2(.03, -.02));
      vec2 q = p - uFall[0].xz; float fd = length(q) + .001, nf = exp(-fd * .045);
      float wind = .35 + .9 * smoothstep(.35, .65, texture(uN3, vec3(p * .006 + uT * .004, .7)).b);
      vec2 g = ((a.xy - .5) * .16 + (b.xy - .5) * .15 + (e.xy - .5) * .10) * wind * (.55 + 1.9 * nf) * mix(.45, 1., smoothstep(260., 20., d));
      g += q / fd * sin(fd * 1.25 - uT * 4.2) * nf * .07;
      float cr = 0.;
      for (int i = 0; i < ${RIP}; i++) { vec4 r = uRip[i]; float t = uT - r.z; if (t < 0. || t > 4.5) continue; vec2 k = p - r.xy; float l = length(k) + .001, x = l - t * 6.5; float w = exp(-x * x * .16) * exp(-t * .95) * r.w; g += k / l * cos(x * 1.5) * w * .30; cr += max(sin(x * 1.5), 0.) * w; }
      vec3 N = normalize(vec3(-g.x, 1., -g.y)); vec2 uv = vR.xy / vR.w + N.xz * vec2(.16, .30); vec3 rd = reflect(v, N); rd.y = abs(rd.y);
      vec3 ref = uMir > .5 ? texture2D(uTex, clamp(uv, .002, .998)).rgb : skyC(rd, 3.);
      float fr = .03 + .97 * pow(1. - max(dot(-v, N), 0.), 4.);
      vec3 deep = mix(vec3(.10, .22, .17), vec3(.006, .040, .052), 1. - exp(-max(dep, 0.) * .55)) * (uSunC * .16 + uAmb * .6);
      vec3 c = mix(deep, ref, fr);
      c += uSunC * (pow(max(dot(rd, uSun), 0.), 420.) * 5. + pow(max(dot(rd, uSun), 0.), 60.) * .06) + (skyC(vec3(0., 1., 0.), 5.) + uSunC * .12) * cr * .14;
      float fo = smoothstep(.30, .0, dep + (a.z + e.z - 1.) * .35) * .5 + smoothstep(20., 2., fd + (a.z + b.z - 1.) * 16.) * (.45 + .55 * e.z);
      c = mix(c, (uSunC * .26 + uAmb * .75) * .9, clamp(fo, 0., .9));
      gl_FragColor = vec4(fogged(c, vW), 1.); }`, { u: { uTex: { value: RT.texture }, uWav: { value: wT }, uRef: { value: refM }, uRip: { value: rip }, uMir: { value: 1 }, uFall } }));
  lake.frustumCulled = false; scene.add(lake);

  /* 강과 폭포: 길을 따라 놓은 띠. 가파를수록 희게 부서져 떨어진다 */
  { const n = RV.length, m = 9, P = [], A = [], I = [];
    for (let i = 0; i < n; i++) { const a = RV[Math.max(0, i - 1)], b = RV[Math.min(n - 1, i + 1)], r = RV[i], dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1, st = clamp((b[2] - a[2]) / l / 5), aw = st > .04 ? 3.4 * Math.min(1, st * 2.4) : 0, w = (5.6 + Math.sin(r[3] * .21) * .9 + st * Math.sin(r[2] * .3) * .5) * (1 + .28 * st * (r[3] < AS.falls[0] + 10 ? 1 : .6)) * (r[3] > RV[n - 1][3] - 60 ? .7 : 1);
      for (let k = 0; k < m; k++) { const u = k / (m - 1) * 2 - 1; P.push(r[0] - dz / l * u * w - dx / l * (aw + st * 1.6 * (1 - u * u)), r[2] + .12, r[1] + dx / l * u * w - dz / l * (aw + st * 1.6 * (1 - u * u))); A.push(u, r[3], st); if (i < n - 1 && k < m - 1) { const q = i * m + k; I.push(q, q + 1, q + m, q + 1, q + m + 1, q + m); } } }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(P), 3)); g.setAttribute('aU', new BufferAttribute(new Float32Array(A), 3)); g.setIndex(I);
    const river = new Mesh(g, mat(`attribute vec3 aU; varying vec3 vW, vA; varying float vS; void main(){ vW = position; vA = aU; vS = shade(position + vec3(0., 2., 0.)) * cs(position); gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }`,
      `uniform sampler2D uWav; varying vec3 vW, vA; varying float vS; void main(){
        float st = smoothstep(.03, .3, vA.z), L = vA.y * 1. + vW.y * .55, f = uT;
        /* 떨어지는 결: 세로로 길게 늘인 잡음 세 겹이 서로 다른 빠르기로 흐름 */
        float a = vn(vec2(vA.x * 9., L * .22 + f * 2.6)), b = vn(vec2(vA.x * 23. + 7., L * .5 + f * 4.4)), c = vn(vec2(vA.x * 52. + 3., L * 1.1 + f * 7.)), s = a * .45 + b * .33 + c * .22;
        vec4 w1 = texture2D(uWav, vec2(vA.x * .16, vA.y * .035 + f * .11)), w2 = texture2D(uWav, vec2(vA.x * .4 + .3, vA.y * .09 + f * .23)); vec2 g = (w1.xy + w2.xy - 1.) * .55;
        vec3 v = normalize(vW - cameraPosition), N = normalize(vec3(g.x, 1., g.y)), rd = reflect(v, N); rd.y = abs(rd.y); float fr = .04 + .96 * pow(1. - max(dot(-v, N), 0.), 4.);
        vec3 flat_ = mix(vec3(.05, .13, .12) * (uSunC * .16 + uAmb * .7), skyC(rd, 3.), fr) + uSunC * pow(max(dot(rd, uSun), 0.), 200.) * vS * 2.;
        float rap = smoothstep(.56, .8, w1.z * .5 + w2.z * .5 + st * .3), fo = max(rap * .55, st);
        float sp = vn(vec2(vA.x * 3.2 + 1.7, vW.y * .035 + f * .12)) * .75 + vn(vec2(vA.x * 8. + 5., vW.y * .06 + f * .5)) * .45;
        vec3 white = (uSunC * vS * .27 + uAmb * .75) * mix(vec3(.22, .33, .38), vec3(1.), smoothstep(.28, .74, s * .8 + sp * .2));
        vec3 col = mix(flat_, white, fo); float ed = 1. - abs(vA.x), al = mix(smoothstep(.0, .22, ed + (w1.z - .5) * .2), smoothstep(.34, .72, min(ed * 1.6, .55) + s * .46 + sp * .5 - .28), st);
        gl_FragColor = vec4(fogged(col, vW), al * mix(.92, 1., st)); }`, { u: { uWav: { value: wT } }, p: { transparent: true, side: DoubleSide, depthWrite: false } }));
    river.frustumCulled = false; river.renderOrder = 6; scene.add(river); }
  /* 물보라 */
  { const n = 150, a = new Float32Array(n * 4), g = new BufferGeometry(), p = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const f = FB[i % 3 ? 0 : 1]; p.set([f.x, f.y, f.z], i * 3); a.set([rnd(), rnd() * 6.3, rnd(), i % 3 ? 1 : .7], i * 4); } g.setAttribute('position', new BufferAttribute(p, 3)); g.setAttribute('aV', new BufferAttribute(a, 4));
    const spray = new Points(g, mat(`attribute vec4 aV; uniform float uPx; varying float vA, vS; void main(){ float t = fract(uT * (.10 + .08 * aV.z) + aV.x), k = 2. + t * 11.; vec3 p = position + vec3(cos(aV.y) * k * .9, .6 + t * (5. + 9. * aV.z) - t * t * 4., sin(aV.y) * k * .6 + 3.5 * t) * aV.w; vS = shade(p); vec4 q = viewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * q; vA = sin(t * 3.1416) * .10 * (1.2 - t); gl_PointSize = min(uPx * (3.2 + t * 7.5) * aV.w / -q.z, 420.); }`,
      `varying float vA, vS; void main(){ vec2 p = gl_PointCoord - .5; float r = length(p) * 2.; float n = texture(uN3, vec3(gl_PointCoord * .5, vA * 3.)).r; float a = smoothstep(1., .1, r) * smoothstep(.2, .7, n + (1. - r) * .35) * vA; gl_FragColor = vec4(uSunC * vS * .32 + uAmb * .85, a); }`, { u: { uPx: { value: 1400 } }, p: { transparent: true, depthWrite: false } }));
    spray.frustumCulled = false; spray.renderOrder = 7; scene.add(spray); }

  /* 새떼 */
  const BN = 26, bp = new Float32Array(BN * 18), bg = new BufferGeometry(); bg.setAttribute('position', new BufferAttribute(bp, 3));
  const birds = new Mesh(bg, mat(`varying vec3 vW; void main(){ vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }`, `varying vec3 vW; void main(){ gl_FragColor = vec4(fogged(uAmb * .10 + uSunC * .02, vW), 1.); }`, { p: { side: DoubleSide } }));
  birds.frustumCulled = false; scene.add(birds);
  const bird = Array.from({ length: BN }, (_, i) => ({ r: Math.ceil(i / 2) * 2.4 + rnd() * 1.4, s: i % 2 ? 1 : -1, ph: rnd() * 6, dx: 0, dy: 0 }));

  /* 빛 알갱이: 카메라 앞 공간에 떠 있어 어느 장에서나 커서에 모인다 */
  const MN = 240, mp = new Float32Array(MN * 3), ms = new Float32Array(MN), mb = new Float32Array(MN * 3), mg = new BufferGeometry();
  for (let i = 0; i < MN; i++) { const z = 9 + rnd() * 30; mb[i * 3] = (rnd() - .5) * z * 1.6; mb[i * 3 + 1] = (rnd() - .55) * z * .85; mb[i * 3 + 2] = -z; ms[i] = rnd(); } mp.set(mb);
  mg.setAttribute('position', new BufferAttribute(mp, 3)); mg.setAttribute('aS', new BufferAttribute(ms, 1));
  const motes = new Points(mg, mat(
    `attribute float aS; uniform float uPx; varying float vA; void main(){ gl_Position = projectionMatrix * vec4(position, 1.); float n = clamp(uStar, 0., 1.); vA = (.35 + .65 * pow(.5 + .5 * sin(uT * (.7 + aS * 1.6) + aS * 80.), 2.)) * mix(.16, 1.3, n); gl_PointSize = mix(.026, .085, n) * uPx * (.6 + aS * .8) / -position.z * 1.4; }`,
    `varying float vA; void main(){ float r = length(gl_PointCoord - .5) * 2.; if (r > 1.) discard; float k = pow(1. - r, 2.4) * .9 + smoothstep(.26, .0, r) * 1.6; vec3 c = mix(vec3(1., .85, .6), vec3(.86, 1., .36), clamp(uStar, 0., 1.)); gl_FragColor = vec4(c * k * vA, 1.); }`,
    { u: { uPx: { value: 1400 } }, p: { transparent: true, depthWrite: false, depthTest: false, blending: AdditiveBlending } }));
  motes.frustumCulled = false; motes.renderOrder = 10; scene.add(motes);

  /* ---------- 마무리 단계 ---------- */
  const PC = new PerspectiveCamera(), PS = new Scene(), PM = new Mesh(new PlaneGeometry(2, 2)); PM.frustumCulled = false; PS.add(PM);
  const pass = (fs, u) => new ShaderMaterial({ uniforms: Object.assign({}, U, u), vertexShader: `varying vec2 vU; void main(){ vU = uv; gl_Position = vec4(position.xy, 0., 1.); }`, fragmentShader: COMMON + `varying vec2 vU;\n` + fs, depthTest: false, depthWrite: false });
  const draw = (m, t) => { PM.material = m; R.setRenderTarget(t); R.render(PS, PC); };
  const rt = o => new WebGLRenderTarget(4, 4, Object.assign({ type: HalfFloatType, depthBuffer: false }, o));
  const main = new WebGLRenderTarget(4, 4, { type: HalfFloatType, samples: 4, depthTexture: new DepthTexture(4, 4, UnsignedIntType) }), cloud = rt(), raw = rt(), b1 = rt(), b2 = rt(), c1 = rt(), c2 = rt(), ray = rt();
  const INV = { value: new Matrix4() }, CAMP = { value: new Vector3() }, PXS = { value: v2n() }, SUNP = { value: new Vector3() };
  const DEPTH = `uniform sampler2D uD; uniform mat4 uInv; uniform vec3 uCam; vec3 wAt(vec2 u, float z){ vec4 p = uInv * vec4(vec3(u, z) * 2. - 1., 1.); return p.xyz / p.w; }`;
  const mCloud = pass(`${DEPTH} uniform vec3 uFall[2]; uniform int uN;
    /* 짙기: 산허리(60~150)를 감는 구름 띠 + 골짜기와 물 위에 깔린 안개 + 폭포 물보라 */
    float dens(vec3 p, bool det){ float d = 0.; vec3 wd = vec3(uT * 2.1, 0., uT * .5);
      float band = smoothstep(70., 95., p.y) * smoothstep(136., 104., p.y);
      if (band > .001) { float n = texture(uN3, (p + wd) * vec3(.0036, .0062, .0036)).r, cling = exp(-max(p.y - hAt(p.xz), 0.) * .05) * .07; float r = smoothstep(210., 330., length(p.xz - vec2(20., -40.)));
        d = smoothstep(.60 - uCloud * .22, .86 - uCloud * .22, n + cling + r * .05 - (1. - band) * .22); if (det && d > .0) { float e = texture(uN3, (p + wd * 1.7) * .019).g * .65 + texture(uN3, (p + wd * 2.4) * .055).g * .35; d = clamp(d - (1. - d * .7) * e * .85, 0., 1.) * 1.5; } d *= .062; }
      if (p.y < 46.) { float n = texture(uN3, (p + wd * .8) * vec3(.0085, .02, .0085)).r, g = max(p.y - max(hAt(p.xz), 0.) * .82, 0.); d += uMist * exp(-g * .15) * smoothstep(46., 12., p.y) * smoothstep(.40, .66, n) * .011; }
      for (int i = 0; i < 2; i++) { vec3 q = (p - uFall[i] - vec3(0., 3., 4.)) / vec3(13., 8., 12.); d += exp(-dot(q, q) * 1.6) * (.03 + .05 * texture(uN3, vec3(p.x, p.y - uT * 1.6, p.z) * .03).g); }
      return d; }
    float hg(float c, float g){ return (1. - g * g) / pow(1. + g * g - 2. * g * c, 1.5) * .25; }
    void main(){ float z = texture2D(uD, vU).r; vec3 w = wAt(vU, z), rd = normalize(wAt(vU, 1.) - uCam); float L = z >= 1. ? 1e5 : length(w - uCam), t1 = min(L, 760.);
      if (rd.y > .001) t1 = min(t1, max((136. - uCam.y) / rd.y, 0.)); if (rd.y < -.001) t1 = min(t1, uCam.y / -rd.y + 1.);
      float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))), T = 1., c = dot(rd, uSun), ph = min(hg(c, .55), 1.1) * .55 + hg(c, -.15) * .55 + .12; vec3 S = vec3(0.), hz = haze(rd), sky = uAmb * .62 + uHor * .16; float dd = 0., tw = 0., pt = 2.;
      for (int i = 0; i < 64; i++) { if (i >= uN || T < .02) break; float k = (float(i) + j) / float(uN), t = 2. + (t1 - 2.) * pow(k, 1.45), dt = t - pt; pt = t; vec3 p = uCam + rd * t; float d = dens(p, true) * smoothstep(4., 75., t);      /* 구름 속을 지나도 화면이 하얗게 막히지 않게 */
         if (d < .0004) continue;
        float o = 0.; if (p.y > 40.) { o = dens(p + uSun * 7., false) * 9. + dens(p + uSun * 19., false) * 15. + dens(p + uSun * 42., false) * 28.; } float li = exp(-o * 1.0) * .8 + exp(-o * .25) * .2; li *= clamp(.5 + (p.y + 6. + uSun.y * 60. - hAt(p.xz + uSun.xz * 60.)) * .05, .12, 1.);
        float a = 1. - exp(-d * dt); vec3 s = uSunC * li * ph * .95 + sky * (.55 + .45 * smoothstep(40., 130., p.y)); S += T * a * mix(s, hz, 1. - exp(-t * .0011)); T *= 1. - a; }
      gl_FragColor = vec4(S, T); }`, { uD: { value: main.depthTexture }, uInv: INV, uCam: CAMP, uFall, uN: { value: 44 } });
  const mSoft = pass(`uniform sampler2D uA, uD; uniform vec2 uP; void main(){ float z0 = texture2D(uD, vU).r, s = 0.; vec4 c = vec4(0.); for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) { vec2 q = vU + (vec2(float(i), float(j)) - 1.5) * uP; float w = exp(-abs(texture2D(uD, q).r - z0) * 900.) + .001; c += texture2D(uA, q) * w; s += w; } gl_FragColor = c / s; }`, { uA: { value: raw.texture }, uD: { value: main.depthTexture }, uP: { value: v2n() } });
  /* 장면 + 구름 → 반 크기. 밝은 곳만 남긴 것은 번짐에, 전체는 초점 흐림에 */
  const mDown = pass(`uniform sampler2D uA, uB; uniform vec2 uP; void main(){ vec3 c = vec3(0.); for (int i = 0; i < 4; i++) { vec2 o = vec2(float(i & 1) - .5, float(i >> 1) - .5) * uP; c += min(texture2D(uA, vU + o).rgb, vec3(14.)); } vec4 k = texture2D(uB, vU); gl_FragColor = vec4(c * .25 * k.a + k.rgb, 1.); }`, { uA: { value: main.texture }, uB: { value: cloud.texture }, uP: PXS });
  const mBlur = pass(`uniform sampler2D uA; uniform vec2 uV; uniform float uCut; void main(){ vec3 c = vec3(0.); float s = 0.; for (int i = -5; i <= 5; i++) { float w = exp(-float(i * i) / 11.); vec3 q = texture2D(uA, vU + uV * float(i)).rgb; if (uCut > 0.) { float l = max(q.r, max(q.g, q.b)); q *= smoothstep(uCut, uCut * 2.6, l); } c += q * w; s += w; } gl_FragColor = vec4(c / s, 1.); }`, { uA: { value: null }, uV: { value: v2n() }, uCut: { value: 0 } });
  const blur = (a, b, x, y, cut) => { mBlur.uniforms.uA.value = a.texture; mBlur.uniforms.uV.value.set(x / b.width, y / b.height); mBlur.uniforms.uCut.value = cut || 0; draw(mBlur, b); };
  const mRay = pass(`uniform sampler2D uA, uD, uB; uniform vec3 uS; void main(){ vec2 d = (uS.xy - vU) / 30. * .9; float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); vec2 p = vU + d * j; vec3 c = vec3(0.); float w = 1.; for (int i = 0; i < 30; i++) { vec3 q = min(texture2D(uA, clamp(p, .001, .999)).rgb, vec3(4.)); float s = step(.99999, texture2D(uD, clamp(p, .001, .999)).r) * exp(-dot((p - uS.xy) * vec2(1.78, 1.), (p - uS.xy) * vec2(1.78, 1.)) * 5.); c += q * s * w; w *= .955; p += d; } gl_FragColor = vec4(c / 18. * uS.z, 1.); }`, { uA: { value: b1.texture }, uD: { value: main.depthTexture }, uB: { value: null }, uS: SUNP });
  const mOut = pass(`${DEPTH} uniform sampler2D uA, uB, uC1, uB1, uC2, uR; uniform vec2 uP; uniform float uExp, uDof;
    vec3 aces(vec3 x){ x *= .72; return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
    void main(){ vec2 e = vU - .5; float r2 = dot(e, e); vec2 ca = e * r2 * .0045; vec3 c = vec3(texture2D(uA, vU + ca).r, texture2D(uA, vU).g, texture2D(uA, vU - ca).b); vec4 k = texture2D(uB, vU); c = c * k.a + k.rgb;
      float d = length(wAt(vU, texture2D(uD, vU).r) - uCam); vec3 soft = texture2D(uB1, vU).rgb; c = mix(c, soft, smoothstep(26., 7., d) * uDof);
      c += texture2D(uC1, vU).rgb * .20 + texture2D(uC2, vU).rgb * .26 + texture2D(uR, vU).rgb * uSunC * .10;
      c = aces(c * uExp); float l = dot(c, vec3(.3, .59, .11)); c = mix(vec3(l), c, 1.04); c += (vec3(-.012, .004, .022) * (1. - l) + vec3(.020, .006, -.018) * l) * (1. - uStar * .6); c = mix(c, c * c * (3. - 2. * c), .28);
      c *= 1. - smoothstep(.12, .62, r2) * .42; c = pow(max(c, 0.), vec3(1. / 2.2)); c += (hash(gl_FragCoord.xy + fract(uT) * 61.) - .5) * .018; gl_FragColor = vec4(c, 1.); }`,
    { uA: { value: main.texture }, uB: { value: cloud.texture }, uB1: { value: b2.texture }, uC1: { value: c1.texture }, uC2: { value: null }, uR: { value: ray.texture }, uD: { value: main.depthTexture }, uInv: INV, uCam: CAMP, uP: PXS, uExp: U.uExp, uDof: { value: 1 } });
  /* window.deckLayer(파워포인트용 층 그림): 'clear' 구름을 뺀 풍경 · 'key' 구름의 짙기만 */
  const none = rt(), mKey = pass(`uniform sampler2D uB; void main(){ gl_FragColor = vec4(vec3(1. - texture2D(uB, vU).a), 1.); }`, { uB: { value: cloud.texture } });
  const wide = rt(), wide2 = rt(); mOut.uniforms.uC2.value = wide.texture;
  let RW = 0, RH = 0;
  /* window.deckRes: 녹화할 때 그리는 크기(0~1) */
  function size() { const k = (window.deckQ ? .5 : 1) * (window.deckRes || 1), w = Math.round(W * k), h = Math.round(H * k); if (w === RW && h === RH) return; RW = w; RH = h; R.setPixelRatio(1); R.setSize(w, h, false); main.samples = window.deckQ ? 0 : 4; main.setSize(w, h);
    const t = (q, d) => q.setSize(Math.max(8, Math.round(w / d)), Math.max(8, Math.round(h / d))); t(cloud, 3); t(raw, 3); mSoft.uniforms.uP.value.set(3 / w, 3 / h); t(b1, 2); t(b2, 2); t(c1, 4); t(c2, 4); t(ray, 4); t(wide, 12); t(wide2, 12); PXS.value.set(1 / w, 1 / h); motes.material.uniforms.uPx.value = h * 1.3; scene.traverse(o => { if (o.material && o.material.uniforms.uPx) o.material.uniforms.uPx.value = h * 1.3; }); }
  size(); addEventListener('deck-quality', () => { RW = 0; size(); });

  /* ---------- 카메라 길 ---------- */
  const KEY = [[-10, 5.2, 88, -8, 31, -150], [-34, 8, 46, 34, 27, -110], [2, 12, 14, 36, 27, -96], [53, 51, -102, 42, 62, -172], [-46, 146, 40, 34, 84, -250], [-4, 66, 150, -14, 34, -130]];
  const S = { p: 0, rise: 1 };
  let NS = 16, off = .12, px = .5, py = .5, mx = .5, my = .5, yaw = 0, pit = 0, yawT = 0, pitT = 0, gust = 0;
  const pos = new Vector3(), tgt = new Vector3(), v1 = new Vector3(), v2 = new Vector3(), v3 = new Vector3();
  const cr = (a, b, c, d, t) => .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);
  /* 카메라가 다닐 길을 미리 고르게 다듬어 둔다. 땅에 걸리는 곳에서 그때그때 밀어 올리면 덜컥거리므로, 둘레 땅보다 넉넉히 높은 매끄러운 높이를 먼저 구한다 */
  const LN = 720, LINE = (() => {
    const A = [], n = KEY.length - 1, blur = (X, w) => { const G = []; let t = 0; for (let k = -3 * w; k <= 3 * w; k++) { const g = Math.exp(-k * k / (2 * w * w)); G.push(g); t += g; } return X.map((_, i) => { let v = 0; for (let k = 0; k < G.length; k++) v += G[k] * X[clamp(i + k - 3 * w, 0, X.length - 1)]; return v / t; }); };
    for (let i = 0; i <= LN; i++) { const f = i / LN * n, k = Math.min(n - 1, Math.floor(f)), t = f - k, q = m => KEY[clamp(m, 0, n)]; A.push([0, 1, 2, 3, 4, 5].map(g => cr(q(k - 1)[g], q(k)[g], q(k + 1)[g], q(k + 2)[g], t))); }
    [0, 2, 3, 4, 5].forEach(g => { const x = blur(A.map(v => v[g]), 14); A.forEach((v, i) => { v[g] = x[i]; }); });
    const need = A.map(v => { let h = 0; for (let d = 0; d <= 8; d += 4) for (let a = 0; a < 8; a++) h = Math.max(h, ht(v[0] + d * Math.cos(a * .785), v[2] + d * Math.sin(a * .785))); return h + 4.6; }), y = A.map((v, i) => Math.max(v[1], need[i])); let o = y;
    for (let r = 0; r < 30; r++) { o = blur(y, 16); let bad = 0; o.forEach((v, i) => { const d = need[i] - v; if (d > 0) { bad = Math.max(bad, d); for (let k = -20; k <= 20; k++) { const m = clamp(i + k, 0, LN); y[m] = Math.max(y[m], o[m] + d * 1.1); } } }); if (bad < .05) break; }
    A.forEach((v, i) => { v[1] = o[i]; }); return A;
  })();
  /* 카메라는 늘 그 길 위에만 있다: 커서를 따라 밀리지 않고, 장에 닿으면 완전히 멈춘다 */
  let at1 = 0, at2 = 0, up1 = 1, up2 = 1;
  function aim(k = 1) {
    at1 += (S.p - at1) * k; at2 += (at1 - at2) * k; up1 += (S.rise - up1) * k; up2 += (up1 - up2) * k;
    const f = clamp(at2) * LN, m = Math.floor(f), t = f - m, q = n => LINE[clamp(n, 0, LN)], g = n => cr(q(m - 1)[n], q(m)[n], q(m + 1)[n], q(m + 2)[n], t), u = 1 - up2;
    pos.set(g(0), g(1) + 46 * u, g(2) + 40 * u); tgt.set(g(3), g(4) + 18 * u, g(5));
  }
  const pcam = new PerspectiveCamera(42, W / H, .6, 3000), bias = new Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
  function mirror() {
    pcam.position.set(cam.position.x, -cam.position.y, cam.position.z); pcam.up.set(0, -1, 0);
    cam.getWorldDirection(v1); v2.set(cam.position.x + v1.x, -(cam.position.y + v1.y), cam.position.z + v1.z); pcam.lookAt(v2);
    pcam.projectionMatrix.copy(cam.projectionMatrix); pcam.projectionMatrix.elements[8] *= -1; pcam.projectionMatrixInverse.copy(pcam.projectionMatrix).invert(); pcam.updateMatrixWorld();      /* 뒤집힌 카메라는 좌우도 반대라 화면을 옆으로 민 값의 부호를 바꿈 */
    refM.copy(bias).multiply(pcam.projectionMatrix).multiply(pcam.matrixWorldInverse);
    const hide = [lake, birds, motes, grass, boulders]; hide.forEach(o => { o.visible = false; }); uClip.value = 1; land.geometry = rough; sky.position.copy(pcam.position);
    R.setRenderTarget(RT); R.clear(); R.render(scene, pcam);
    hide.forEach(o => { o.visible = true; }); uClip.value = 0; land.geometry = fine;
  }
  /* 화면의 한 점 → 땅이나 물이 닿는 자리 */
  function hit(sx, sy) {
    v1.set(sx * 2 - 1, 1 - sy * 2, .5).unproject(cam).sub(cam.position).normalize();
    let t = 1, a = 1;
    for (let i = 0; i < 90; i++) { a = t; t += Math.max(.8, t * .055); v2.copy(cam.position).addScaledVector(v1, t); if (v2.y < Math.max(0, ht(v2.x, v2.z))) break; if (t > 700) return null; }
    for (let i = 0; i < 7; i++) { const m = (a + t) / 2; v2.copy(cam.position).addScaledVector(v1, m); if (v2.y < Math.max(0, ht(v2.x, v2.z))) t = m; else a = m; }
    return v2;
  }
  let ri = 0, lx = 1e9, lz = 1e9, lastR = 0;
  function ripple(x, z, amp) { rip.set([x, z, T, amp], ri * 4); ri = (ri + 1) % RIP; lastR = T; lx = x; lz = z; }

  function fly(t, dt) {
    const a = t * .05 + S.p * 5; v1.set(Math.sin(a) * 74, 40 + S.p * 72 + 6 * Math.sin(t * .21), -92 + Math.cos(a) * 52); v2.set(Math.cos(a), 0, -Math.sin(a) * .7).normalize(); v3.set(-v2.z, 0, v2.x);
    const cx = (mx * 2 - 1), cy = 1 - my * 2, e = cam.matrixWorld.elements, q = new Vector3();
    bird.forEach((b, i) => {
      const x = v1.x - v2.x * b.r * 1.15 + v3.x * b.r * b.s * .8, z = v1.z - v2.z * b.r * 1.15 + v3.z * b.r * b.s * .8, y = v1.y + Math.sin(t * .9 + b.ph) * .9;
      q.set(x, y, z).project(cam); const ax = (q.x - cx) * 1.78, ay = q.y - cy, l = Math.hypot(ax, ay) + .001, f = q.z < 1 ? Math.max(0, 1 - l / .38) : 0;
      b.dx += ((ax / l) * f * 34 - b.dx) * Math.min(1, dt * 2.2); b.dy += ((ay / l) * f * 26 - b.dy) * Math.min(1, dt * 2.2);
      const X = x + e[0] * b.dx + e[4] * b.dy, Y = y + e[1] * b.dx + e[5] * b.dy, Z = z + e[2] * b.dx + e[6] * b.dy, w = Math.sin(t * (5 + f * 7) + b.ph) * .85 * (.35 + .65 * (Math.sin(t * .5 + b.ph) > -.3)), o = i * 18, s = .8;
      for (let k = 0; k < 2; k++) { const m = k ? 1 : -1, h = o + k * 9; bp.set([X + v2.x * .7 * s, Y, Z + v2.z * .7 * s, X - v2.x * .5 * s, Y, Z - v2.z * .5 * s, X + v3.x * m * 2 * s - v2.x * .5 * s, Y + w * s, Z + v3.z * m * 2 * s - v2.z * .5 * s], h); }
    });
    bg.attributes.position.needsUpdate = true;
    const th = Math.tan(21 * Math.PI / 180), pull = live ? 1 : 0;
    for (let i = 0; i < MN; i++) {
      const j = i * 3, z = -mb[j + 2], s = ms[i], tx = mb[j] + Math.sin(t * .23 + s * 60) * 1.6, ty = mb[j + 1] + Math.sin(t * .31 + s * 90) * 1.1;
      const wx = (cx + off * 2) * th * 1.778 * z, wy = cy * th * z, dx = wx - tx, dy = wy - ty, l = Math.hypot(dx, dy) / z, k = pull * Math.exp(-l * l * 26) * (.45 + .4 * s), a2 = t * (1 + s) + s * 50, or = z * .035 * k;
      mp[j] += (tx + dx * k + Math.cos(a2) * or - mp[j]) * Math.min(1, dt * 2.4); mp[j + 1] += (ty + dy * k + Math.sin(a2) * or - mp[j + 1]) * Math.min(1, dt * 2.4);
    }
    mg.attributes.position.needsUpdate = true;
  }
  let last = performance.now(), T = 20, raf = 0, paused = false, live = false, moved = 0;
  function render(now) {
    const dt = clamp((now - last) / 1000, 0, .05); last = now; T += RM ? dt * .2 : dt; U.uT.value = T; if (!window.deckLayer) U.uTs.value = T;      /* 층 그림끼리는 구름 그림자를 멈춰 물만 달라지게 */
   
    mx += (px - mx) * Math.min(1, dt * 3.2); my += (py - my) * Math.min(1, dt * 3.2); yaw += (yawT - yaw) * Math.min(1, dt * 6); pit += (pitT - pit) * Math.min(1, dt * 6);
    light(S.p);
    if (!window.deckLayer) {      /* 층 그림끼리는 카메라가 조금도 움직이지 않게 */
    aim(1 - Math.exp(-dt * 6));      /* 도착하면 스스로 멈추므로 층 그림을 찍을 때(deckLoop)도 물과 구름만 흐른다 */
    /* 빈 곳을 끌 때만 고개를 돌린다 */
    v1.copy(tgt).sub(pos); const L = v1.length(), az = Math.atan2(v1.x, -v1.z) + yaw, el = clamp(Math.asin(v1.y / L) + pit, -.9, .9); cam.position.copy(pos);
    cam.lookAt(v2.set(cam.position.x + Math.sin(az) * Math.cos(el), cam.position.y + Math.sin(el), cam.position.z - Math.cos(az) * Math.cos(el)));
    cam.setViewOffset(W, H, -W * off, 0, W, H); cam.updateMatrixWorld();
    }
    if (live) {
      const h = hit(px, py); gust = Math.min(1, gust * Math.pow(.12, dt) + moved * 3); moved = 0;
      if (h) { U.uPtr.value.lerp(h, Math.min(1, dt * 7)); if (h.y < .05 && ht(h.x, h.z) < 0 && Math.hypot(h.x - lx, h.z - lz) > 2.4 && T - lastR > .13) ripple(h.x, h.z, .9); }
    } else { gust *= Math.pow(.12, dt); if (T - lastR > 3.4) ripple(-20 + rnd() * 60, -10 + rnd() * 50, .5); }      /* 아무도 만지지 않아도 가끔 물고기가 뛴 듯한 물결 */
    U.uGust.value = gust; U.uSoft.value = window.deckQ ? 1 : 0;
    fly(T, dt);
    if (!window.deckSkip) paint();      /* 재는 동안(deckSkip)에는 계산만 하고, 찍을 때 motion.js 가 deckDraw 로 한 번 그림 */
  }
  function paint() {
    if (left) return;      /* 소재를 푸는 중 */
    size();
    const low = !!window.deckQ, mir = cam.position.y < 400; lake.material.uniforms.uMir.value = mir ? 1 : 0; fg.instanceCount = low ? trees.length >> 1 : trees.length; mCloud.uniforms.uN.value = low ? 20 : 44;
    if (mir && (!low || (tick_++ & 1) === 0)) mirror();
    birds.visible = !window.deckLayer; sky.position.copy(cam.position); R.setRenderTarget(main); R.clear(); R.render(scene, cam);
    INV.value.multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse); CAMP.value.copy(cam.position);
    draw(mCloud, raw); draw(mSoft, cloud); if (window.deckLayer === 'key') { draw(mKey, null); return; }
    const air = window.deckLayer === 'clear' ? none : cloud; if (air === none) { R.setRenderTarget(none); R.setClearColor(0, 1); R.clear(); } mDown.uniforms.uB.value = mOut.uniforms.uB.value = air.texture;
    draw(mDown, b1);
    blur(b1, c2, 1, 0, 1.15); blur(c2, c1, 0, 1); blur(c1, wide2, 1.1, 0); blur(wide2, wide, 0, 1.1); blur(b1, c2, 1, 0); blur(c2, b2, 0, 1.6);
    v1.copy(U.uSun.value).multiplyScalar(1000).add(cam.position).project(cam); cam.getWorldDirection(v2); const fc = v2.dot(U.uSun.value); SUNP.value.set(v1.x * .5 + .5, v1.y * .5 + .5, clamp(fc * 1.6) * (fc > 0 ? 1 : 0)); draw(mRay, ray);
    draw(mOut, null);
  }
  let tick_ = 0; window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(now) { raf = requestAnimationFrame(loop); if (document.hidden || paused || window.deckHold) { last = now; return; } render(now); }
  function snap() { at1 = at2 = S.p; up1 = up2 = S.rise; aim(); }
  let tw = null;

  window.terrainWorld = {
    /* p 진행도 0~1, wide 글이 가운데에 놓이는 장 */
    go(p, wide_, instant, n) {
      NS = n || NS; yawT = pitT = 0;
      if (tw) tw.kill();
      if (instant || !window.gsap || window.deckHold) { S.p = p; off = wide_ ? 0 : .1; if (S.rise < 1) S.rise = 1; yaw = pit = 0; snap(); if (window.deckHold) again(); return; }
      tw = gsap.to(S, { p, duration: 4.6, ease: 'sine.inOut', overwrite: true }); const o = { v: off }; gsap.to(o, { v: wide_ ? 0 : .1, duration: 4.4, ease: 'sine.inOut', onUpdate() { off = o.v; } });
    },
    pause(on) { paused = !!on; },
    /* 처음 열 때: 구름 위에서 물가로 내려앉음 */
    intro(dur) { S.rise = 0; snap(); return gsap.to(S, { rise: 1, duration: dur, ease: 'power2.out' }); },
    pointer(x, y) { moved += Math.hypot(x - px, y - py); px = x; py = y; live = true; },
    rest() { live = false; px = py = .5; },
    step(d) { last = 0; render(d * 1000); },      /* 점검용: d초만큼 흘림 */
    look(dx, dy) { yawT = clamp(yawT - dx * 1.5, -1.1, 1.1); pitT = clamp(pitT + dy * .8, -.32, .4); },
    get at() { return { p: S.p, dir: cam.getWorldDirection(new Vector3()).toArray(), floor: ht(cam.position.x, cam.position.z), yaw: yawT, pitch: pitT, live, rip: ri, ptr: U.uPtr.value.toArray(), cam: cam.position.toArray(), trees: trees.length, blades: blades.length, ready: !left, S }; },
  };
  snap(); raf = requestAnimationFrame(loop);
})();
