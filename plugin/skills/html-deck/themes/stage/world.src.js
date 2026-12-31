/* 3D 무대 — 세 가지 색 빛이 드는 어두운 전시 홀. three.js r170(MIT), vendor/three.bundle.js 를 같이 쓴다 (묶는 법: scripts/build_three.sh)
   세 도구가 나눠 만든다: 홀의 모양과 벽·바닥에 번지는 빛은 블렌더(tools/stage/hall.py), 공기에 닿는 빛줄기와 잡티 지우기는 C++(tools/stage/air.cpp),
   카메라·바닥에 비치는 빛·빛줄기 그리기·먼지·도는 고리는 여기서 실시간으로.
   - bg3d.go(k, 0?): 카메라 자리 0~15 로 옮김. 두 번째 값이 0 이면 바로
   좌표: 블렌더 (x, y 깊이, z 위) → three (x, z, -y). 아래 자리 표는 블렌더 좌표로 적는다 */
import {
  WebGLRenderer, Scene, PerspectiveCamera, OrthographicCamera, Mesh, BufferGeometry, BufferAttribute, ShaderMaterial, Texture, Data3DTexture, WebGLRenderTarget, DepthTexture,
  LinearFilter, ClampToEdgeWrapping, RGBAFormat, UnsignedByteType, UnsignedIntType, HalfFloatType, PlaneGeometry, CircleGeometry, TorusGeometry, Points, AdditiveBlending, DoubleSide, Vector2, Vector3, Matrix4, Group,
} from 'three';
import { unzlibSync } from 'three/examples/jsm/libs/fflate.module.js';

(function () {
  const cv = document.getElementById('bg3d'), AS = window.STAGE_ASSETS;
  if (!cv) return;
  if (!AS || new URLSearchParams(location.search).has('flat')) { cv.style.display = 'none'; return; }
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); }
  catch (e) { console.warn('WebGL 없음 — 평면 배경', e); cv.style.display = 'none'; return; }
  if (!R.capabilities.isWebGL2) { cv.style.display = 'none'; return; }
  const W = 1920, H = 1080, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), EXPO = 1.05;
  const V = (x, y, z) => new Vector3(x, z, -y), un = s => unzlibSync(Uint8Array.from(atob(s), c => c.charCodeAt(0)));
  R.setPixelRatio(1); R.autoClear = true;

  /* 카메라 자리 [x, y, z, 보는 곳 x, y, z]: 연두 빛 창과 기둥(0~3) → 청록 빛이 내리는 둥근 단(4~8) → 보랏빛 계단(9~14) → 홀 끝을 내려다봄(15).
     기둥·단·계단 옆벽에서 1.5 넘게 떨어져 있고, 이웃한 자리끼리는 곧게 이어도 아무것도 지나지 않는다 */
  const SEAT = [[-2, -7, 4.2, 1.5, 30, 4.6], [-4, 2, 3.6, 5, 24, 4.2], [-5.5, 10, 3.2, 7, 26, 4.6], [-2, 18, 4, 7, 36, 4], [1.5, 28, 4.4, -2, 52, 3.6], [4, 38, 4, -3, 58, 3], [6.4, 46, 3.4, -4, 60, 3], [7.4, 54, 5, -6, 64, 2.4],
    [7.2, 62, 4.4, -1, 82, 4], [4, 70, 4, 0, 94, 4.6], [0, 76, 4.4, 0, 110, 6], [-3, 82, 3.8, 1, 110, 6.5], [3, 87, 3.6, -1, 110, 7], [0, 93, 5, 0, 111, 7], [0, 97.5, 6.6, 0, 111, 7.2], [0, 79, 9.2, 0, 111, 5.2]];
  const at = c => ({ x: c[0], y: c[1], z: c[2], lx: c[3], ly: c[4], lz: c[5] }), C = at(SEAT[0]);

  /* ---------- 소재 ---------- */
  let left = 0, ready = false; cv.style.opacity = 0; cv.style.transition = 'opacity .8s';
  const done = () => { if (--left) return; ready = true; cv.style.opacity = 1; if (window.deckHold) again(); };
  const pic = src => { const t = new Texture(), im = new Image(); left++; t.wrapS = t.wrapT = ClampToEdgeWrapping; t.flipY = false; t.minFilter = t.magFilter = LinearFilter; t.generateMipmaps = false; im.onload = () => { t.image = im; t.needsUpdate = true; done(); }; im.src = src; return t; };
  const scene = new Scene(), cam = new PerspectiveCamera(54, W / H, .2, 300), v1 = new Vector3();
  const LN = AS.lights.length, B = AS.box, U = { uT: { value: 0 } };
  /* 빛 판: 가운데·바라보는 쪽·가로 방향·반 크기·색(바닥에 비치는 모습을 셈할 때 쓴다) */
  const LP = [], LD = [], LU = [], LS = [], LC = [];
  AS.lights.forEach(l => { const d = new Vector3(...l.d), up = Math.abs(d.y) < .5 ? new Vector3(0, 1, 0) : new Vector3(0, 0, -1), u = new Vector3().crossVectors(up, d).normalize(); LP.push(new Vector3(...l.p)); LD.push(d); LU.push(u); LS.push(new Vector3(l.s[0] / 2, l.s[1] / 2, l.o)); LC.push(new Vector3(...l.c).multiplyScalar(Math.sqrt(l.e / 15))); });
  const hall = (() => {
    const q = AS.hall, b = un(q.g), n = q.n, g = new BufferGeometry(), P = new Float32Array(n * 3), uv = new Float32Array(n * 2), c = new Float32Array(n * 3), N = new Float32Array(n * 3), o = n * 10;
    for (let k = 0; k < 5; k++) { let a = 0; for (let j = 0; j < n; j++) { a = (a + (b[k * n + j] | b[(k + 5) * n + j] << 8)) & 65535; if (k < 3) P[j * 3 + k] = q.lo[k] + a / 65535 * (q.hi[k] - q.lo[k]); else uv[j * 2 + k - 3] = a / 65535; } }
    for (let k = 0; k < 3; k++) for (let j = 0; j < n; j++) { c[j * 3 + k] = Math.pow(b[o + k * n + j] / 255, 2); N[j * 3 + k] = (b[o + (k + 3) * n + j] - 128) / 127; }
    const e = o + n * 6, wide = n > 65535 ? 4 : 2, ix = new Uint32Array(q.t * 3); for (let k = 0; k < 3; k++) for (let j = 0; j < q.t; j++) { const a = e + (k * q.t + j) * wide; ix[j * 3 + k] = b[a] | b[a + 1] << 8 | (wide > 2 ? b[a + 2] << 16 : 0); }
    g.setAttribute('position', new BufferAttribute(P, 3)); g.setAttribute('uv', new BufferAttribute(uv, 2)); g.setAttribute('aC', new BufferAttribute(c, 3)); g.setAttribute('normal', new BufferAttribute(N, 3)); g.setIndex(new BufferAttribute(ix, 1));
    const m = new Mesh(g, new ShaderMaterial({
      uniforms: { uL: { value: pic(q.l) }, uK: { value: q.k }, uLP: { value: LP }, uLD: { value: LD }, uLU: { value: LU }, uLS: { value: LS }, uLC: { value: LC }, uG: { value: 1 } },
      vertexShader: 'attribute vec3 aC; varying vec3 vC, vW, vN; varying vec2 vU; void main(){ vC = aC; vU = uv; vW = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
      /* 구운 빛 × 색. 위를 보는 면(바닥·단·계단)은 윤이 나서 빛 판이 길게 비친다: 멀리서 온 빛일수록 번진다 */
      fragmentShader: `uniform sampler2D uL; uniform float uK, uG; uniform vec3 uLP[${LN}], uLD[${LN}], uLU[${LN}], uLS[${LN}], uLC[${LN}]; varying vec3 vC, vW, vN; varying vec2 vU;
        void main(){ vec3 l = texture2D(uL, vU).rgb; l = l * l * uK; vec3 c = vC * l, N = normalize(vN);
          if (uG > .5 && N.y > .9) { vec3 v = normalize(vW - cameraPosition), r = reflect(v, N); float f = .035 + .6 * pow(1. - max(dot(-v, N), 0.), 4.);
            for (int i = 0; i < ${LN}; i++) { float dn = dot(r, uLD[i]); if (dn > -.001) continue; float t = dot(uLP[i] - vW, uLD[i]) / dn; if (t < 0.) continue;
              vec3 h = vW + r * t - uLP[i]; vec2 q = vec2(dot(h, uLU[i]), dot(h, cross(uLD[i], uLU[i]))), s = uLS[i].xy; float d = uLS[i].z > .5 ? (length(q / s) - 1.) * min(s.x, s.y) : max(abs(q.x) - s.x, abs(q.y) - s.y), w = .12 + t * .07;
              c += uLC[i] * f * (1. - smoothstep(-w, w * 1.6, d)) * exp(-t * .035); } }
          gl_FragColor = vec4(c, 1.); }`,
    }));
    m.frustumCulled = false; scene.add(m); return m;
  })();
  /* 빛 판 자체: 가운데가 밝고, 큰 창에는 가는 창살 */
  AS.lights.forEach((l, i) => {
    const m = new Mesh(l.o ? new CircleGeometry(.5, 64) : new PlaneGeometry(1, 1), new ShaderMaterial({
      uniforms: { uC: { value: LC[i] }, uS: { value: new Vector2(l.s[0], l.s[1]) } }, side: DoubleSide,
      vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform vec3 uC; uniform vec2 uS; varying vec2 v; void main(){ vec2 p = v - .5; float g = 1. - dot(p, p) * 1.3, bar = uS.x > 12. ? smoothstep(.0, .012, abs(fract(v.x * 13.) - .5) - .47) : 0.;
        gl_FragColor = vec4(uC * (.8 + g * .7) * (1. - bar * .9), 1.); }`,
    }));
    m.position.copy(LP[i]).addScaledVector(LD[i], .02); m.scale.set(l.s[0], l.s[1], 1); m.lookAt(v1.copy(LP[i]).add(LD[i])); scene.add(m);
  });
  /* 공기의 빛: C++ 가 셈한 칸(가로 × 높이 × 깊이) */
  const vol = (() => { const [nx, nz, ny] = AS.vol.s, a = un(AS.vol.g), d = new Uint8Array(nx * nz * ny * 4); for (let i = 0, n = nx * nz * ny; i < n; i++) { d[i * 4] = a[i * 3]; d[i * 4 + 1] = a[i * 3 + 1]; d[i * 4 + 2] = a[i * 3 + 2]; d[i * 4 + 3] = 255; }
    const t = new Data3DTexture(d, nx, nz, ny); t.format = RGBAFormat; t.type = UnsignedByteType; t.minFilter = t.magFilter = LinearFilter; t.wrapS = t.wrapT = t.wrapR = ClampToEdgeWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t; })();
  const VOL = `uniform highp sampler3D uVol; vec3 air(vec3 p){ vec3 q = vec3((p.x - (${B[0].toFixed(1)})) / ${(B[1] - B[0]).toFixed(1)}, p.y / ${B[4].toFixed(1)}, (-p.z - (${B[2].toFixed(1)})) / ${(B[3] - B[2]).toFixed(1)}); vec3 a = texture(uVol, q).rgb; return a * a; }`;
  /* 떠 있는 먼지: 빛이 닿는 곳에서만 그 색으로 반짝인다 */
  const dust = (() => {
    const n = 1300, p = new Float32Array(n * 3), s = new Float32Array(n); let q = 7; const r = () => (q = q * 16807 % 2147483647) / 2147483647;
    for (let i = 0; i < n; i++) { p[i * 3] = B[0] + 1 + r() * (B[1] - B[0] - 2); p[i * 3 + 1] = .3 + r() * (B[4] - 1); p[i * 3 + 2] = -(B[2] + r() * (B[3] - B[2])); s[i] = r(); }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(p, 3)); g.setAttribute('aS', new BufferAttribute(s, 1));
    const m = new Points(g, new ShaderMaterial({ transparent: true, depthWrite: false, blending: AdditiveBlending, uniforms: { uT: U.uT, uVol: { value: vol }, uK: { value: AS.vol.k } },
      vertexShader: `uniform float uT, uK; attribute float aS; varying vec3 vC; ${VOL}
        void main(){ vec3 p = position + vec3(sin(uT * .11 + aS * 40.) * .7, sin(uT * .07 + aS * 23.) * .5 + uT * .02 * (aS - .5), cos(uT * .09 + aS * 31.) * .7);
          vec4 mv = viewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * mv; float d = -mv.z; vC = air(p) * uK * (.5 + .5 * sin(uT * .9 + aS * 60.)) * smoothstep(1.5, 5., d) * smoothstep(70., 30., d); gl_PointSize = clamp((26. + 30. * aS) / d, 1., 4.5); }`,
      fragmentShader: 'varying vec3 vC; void main(){ vec2 c = gl_PointCoord - .5; float a = 1. - dot(c, c) * 4.; if (a < 0.) discard; gl_FragColor = vec4(vC * a * .35, 1.); }' }));
    m.frustumCulled = false; scene.add(m); return m;
  })();
  /* 둥근 단 위에서 천천히 도는 고리 셋 */
  const rings = new Group(); rings.position.copy(V(-3, 58, 2.52));
  [2.25, 2.7, 3.2].forEach((r, k) => { const m = new Mesh(new TorusGeometry(r, .018 + k * .004, 8, 160), new ShaderMaterial({ vertexShader: 'void main(){ gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: `void main(){ gl_FragColor = vec4(vec3(.55, 1.25, 1.5) * ${(1 - k * .22).toFixed(2)}, 1.); }` })); rings.add(m); });
  scene.add(rings);

  /* ---------- 그리기: 장면 → 빛줄기(작게) → 합치기 ---------- */
  const quad = new Mesh(new PlaneGeometry(2, 2)), flat = new OrthographicCamera(-1, 1, 1, -1, 0, 1), post = new Scene(); post.add(quad); quad.frustumCulled = false;
  const main = new WebGLRenderTarget(W, H, { type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthTexture: new DepthTexture(W, H, UnsignedIntType) });
  const fog = new WebGLRenderTarget(W / 4, H / 4, { type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false });
  const PV = new Matrix4(), VS = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }';
  const mFog = new ShaderMaterial({ uniforms: { uD: { value: main.depthTexture }, uVol: { value: vol }, uI: { value: PV }, uCam: { value: cam.position }, uK: { value: AS.vol.k }, uN: { value: 22 } }, vertexShader: VS, depthTest: false,
    fragmentShader: `uniform sampler2D uD; uniform mat4 uI; uniform vec3 uCam; uniform float uK, uN; varying vec2 v; ${VOL}
      void main(){ float z = texture2D(uD, v).r; vec4 h = uI * vec4(v * 2. - 1., z * 2. - 1., 1.); vec3 e = h.xyz / h.w - uCam; float far = min(length(e), 80.); vec3 d = normalize(e);
        float j = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453), st = far / uN; vec3 s = vec3(0.);
        for (float i = 0.; i < 28.; i++) { if (i >= uN) break; float t = (i + j) * st; s += air(uCam + d * t) * exp(-t * .012); }
        gl_FragColor = vec4(s * st * uK, 1.); }` });
  const mOut = new ShaderMaterial({ uniforms: { uA: { value: main.texture }, uF: { value: fog.texture }, uExp: { value: EXPO }, uFog: { value: .0045 }, uPx: { value: new Vector2(4 / W, 4 / H) } }, vertexShader: VS, depthTest: false,
    /* 빛줄기는 작게 그렸으니 둘레 아홉 점을 고르게 섞어 매끈하게. 어두운 색의 띠가 지지 않게 고운 잡티를 얹는다 */
    fragmentShader: `uniform sampler2D uA, uF; uniform float uExp, uFog; uniform vec2 uPx; varying vec2 v;
      void main(){ vec3 f = vec3(0.); for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) f += texture2D(uF, v + vec2(x, y) * uPx * .75).rgb; f /= 9.;
        vec3 c = (texture2D(uA, v).rgb + f * uFog) * uExp; c = 1. - exp(-c * 1.25); c = pow(c, vec3(1.7)); float L = dot(c, vec3(.3, .55, .15)); c = mix(vec3(.5, .6, .95) * L, c, .62 + .38 * smoothstep(.3, .75, L));      /* 어두운 곳은 남색으로 가라앉히고, 색은 빛 판과 그 둘레에만 남긴다(글의 강조색과 섞이지 않게) */ vec2 q = v - .5; c *= 1. - dot(q, q) * .7; c = pow(c, vec3(1. / 2.2));
        c += (fract(sin(dot(gl_FragCoord.xy, vec2(41.31, 289.13))) * 21341.71) - .5) / 255.; gl_FragColor = vec4(c, 1.); }` });
  const draw = (m, to) => { quad.material = m; R.setRenderTarget(to); R.render(post, flat); };
  let res = 0;
  function size() { const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = k; const w = Math.round(W * k), h = Math.round(H * k); R.setSize(w, h, false); main.setSize(w, h); fog.setSize(Math.round(w / 4), Math.round(h / 4)); mFog.uniforms.uN.value = window.deckQ ? 12 : 22; mOut.uniforms.uPx.value.set(4 / w, 4 / h); }
  addEventListener('deck-quality', () => { size(); if (window.deckHold) again(); });
  addEventListener('deck-hold', () => again());

  let T = 0, TP = 0, now = -1, last = performance.now(), tw = null;
  function place() { cam.position.copy(V(C.x, C.y, C.z)); cam.lookAt(V(C.lx, C.ly, C.lz)); cam.updateMatrixWorld(); }
  function paint() {
    if (!ready) return; size(); R.setClearColor(0x04060C, 1);
    if (window.deckLayer === 'key') { R.setRenderTarget(null); R.clear(); return; }      /* 이 테마에는 따로 떼어 낼 구름 층이 없다 */
    rings.children.forEach((m, k) => m.rotation.set(TP * (.21 + k * .08) + k * 1.3, TP * (.17 - k * .06), k)); U.uT.value = TP;
    R.setRenderTarget(main); R.clear(); R.render(scene, cam);
    PV.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).invert(); draw(mFog, fog); draw(mOut, null);
  }
  function render(t) {
    const dt = clamp((t - last) / 1000, 0, .05); last = t; T += RM ? dt * .2 : dt; TP = T;
    if (!window.deckLayer) place();      /* 층 그림끼리는 카메라가 조금도 움직이지 않게 */
    if (!window.deckSkip) paint();
  }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(t) { requestAnimationFrame(loop); if (document.hidden || window.deckHold) { last = t; return; } render(t); }
  /* 멀리 건너뛸 때는 날지 않고 부드럽게 바뀐다(곧게 이으면 기둥을 지나므로) */
  function go(k, dur) {
    k = Math.max(0, Math.min(SEAT.length - 1, k)); if (k === now) return; const to = at(SEAT[k]), far = now >= 0 && Math.abs(k - now) > 2; now = k;
    if (tw) { tw.kill(); tw = null; }
    if (!window.gsap || dur === 0 || RM) { if (window.gsap) gsap.killTweensOf(C); Object.assign(C, to); cv.style.opacity = ready ? 1 : 0; if (window.deckHold) again(); return; }
    if (far) { cv.style.transition = 'none'; tw = gsap.timeline().to(cv, { opacity: 0, duration: .45, ease: 'sine.inOut' }).add(() => { gsap.killTweensOf(C); Object.assign(C, to); }).to(cv, { opacity: 1, duration: .8, ease: 'sine.inOut' }); return; }
    gsap.to(C, { ...to, duration: dur || 2.4, ease: 'sine.inOut', overwrite: true });
  }
  /* 처음 열 때: 꺼져 있던 빛이 천천히 켜진다 */
  function wake(dur) { if (!window.gsap || RM) return null; mOut.uniforms.uExp.value = .02; return gsap.to(mOut.uniforms.uExp, { value: EXPO, duration: dur, ease: 'power2.out' }); }
  window.bg3d = { go, wake, get at() { return { k: now, cam: cam.position.toArray(), ready }; } };
  place(); requestAnimationFrame(loop);
})();
