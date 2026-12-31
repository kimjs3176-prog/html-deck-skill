/* 미니어처 도시 — 해 질 녘의 작은 도시. 발표가 나아갈수록 동네가 하나씩 솟고 창과 가로등에 불이 켜진다. three.js r170(MIT), 묶는 법: scripts/build_three.sh
   두 도구가 나눠 만든다: 건물·나무·땅의 모양과 그림자는 블렌더(tools/city/town.py)가 굽고, 잡티는 C++(tools/stage/air.cpp denoise)가 지운다.
   여기서는 실시간으로: 동네가 땅에서 솟는 움직임, 창·가로등 불빛, 큰길을 달리는 전차, 장마다 다른 카메라 구도(SHOTS), 먼 곳이 어둠에 잠기는 공기.
   - cityWorld.go(i, N, { wide, instant }): 장 i 의 장면으로. 동네 round(7i/(N-1)) 까지 솟아 있고 카메라는 그 동네를 본다. wide 는 표지·구분처럼 도시를 크게 보이는 장
   좌표: 블렌더 (x 길, y 깊이, z 위) → three (x, z, -y). 동네 k 는 x 12k ~ 12k+12, 큰길은 z = 0 */
import { WebGLRenderer, Scene, PerspectiveCamera, Mesh, Points, BufferGeometry, BufferAttribute, ShaderMaterial, BoxGeometry, PlaneGeometry, Group, AdditiveBlending } from 'three';
import { bakedGeometry, picture } from '../../engine/baked3d.js';

(function () {
  const cv = document.getElementById('ct3d'), AS = window.CITY_ASSETS;
  if (!cv) return;
  if (!AS || new URLSearchParams(location.search).has('flat')) { cv.style.display = 'none'; return; }
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); }
  catch (e) { console.warn('WebGL 없음 — 평면 배경', e); cv.style.display = 'none'; return; }
  const W = 1920, H = 1080, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const FIRST = 6, GAP = 12, COUNT = 8, NIGHT = 0x0B1228;
  /* 장마다 다른 구도. a 도는 각(0 = 큰길 앞에서, − 는 왼쪽으로 돌아감) · r 거리 · y 눈높이 · ty 보는 높이 · tz 보는 깊이 · pan 도시를 화면 오른쪽으로 미는 정도
     차례로: 비스듬한 전경 → 높이 올라 내려다봄 → 큰길 위에서 길을 따라 → 반대쪽에서 → 가까이 → 지도처럼 위에서 → 멀리 낮게 → 뒤편 높은 곳에서 */
  const SHOTS = [
    { a: -30, r: 25, y: 8, ty: 1.4, tz: -3, pan: .2 }, { a: 10, r: 30, y: 24, ty: 0, tz: -2, pan: .16 }, { a: -90, r: 15, y: 1.5, ty: 1.9, tz: .2, pan: .1 }, { a: 38, r: 24, y: 10, ty: 1, tz: -3, pan: .2 },
    { a: -14, r: 15, y: 4.2, ty: 2.2, tz: -3, pan: .22 }, { a: 0, r: 9, y: 40, ty: 0, tz: -2, pan: .18 }, { a: -58, r: 34, y: 5, ty: 2.4, tz: -3, pan: .14 }, { a: 62, r: 30, y: 15, ty: .5, tz: -3, pan: .18 },
  ], LAST = { a: -24, r: 70, y: 20, ty: 0, tz: -2, pan: .1 };      // 마지막 장: 불 켜진 도시 전체
  R.setPixelRatio(1); R.setClearColor(NIGHT, 1);
  let ready = false; cv.style.opacity = 0; cv.style.transition = 'opacity .7s';
  const done = () => { ready = true; cv.style.opacity = 1; if (window.deckHold) again(); };
  const scene = new Scene(), cam = new PerspectiveCamera(30, W / H, .5, 400), U = { uL: { value: picture(AS.town.l, done) }, uX: { value: FIRST }, uG: { value: 1 }, uT: { value: 0 }, uR: { value: 25 } };
  /* 동네 k 가 얼마나 솟았나(vR)와 불이 얼마나 켜졌나(vLit). 도시 밖 숲은 늘 서 있다 */
  const GROW = `uniform float uG; varying float vR, vLit;
    void grow(vec3 p){ float k = clamp(floor(p.x / 12.), 0., 7.), s = clamp(uG - k, 0., 1.), e = s * s * (3. - 2. * s); vR = mix(1., e + sin(e * 3.14159) * .07, step(0., p.x) * step(p.x, 96.)); vLit = clamp((uG - k - .45) * 2.2, 0., 1.); }`;
  const AIR = 'uniform float uR; vec3 air(vec3 c, vec3 w){ return mix(c, vec3(.0035, .006, .021), smoothstep(uR + 4., uR + 70., length(w - cameraPosition))); }';
  const town = new Mesh(bakedGeometry(AS.town), new ShaderMaterial({
    uniforms: U,
    vertexShader: `attribute vec3 aC; varying vec3 vC, vW; varying vec2 vU; varying float vH; ${GROW} void main(){ grow(position); vC = aC; vU = uv; vH = position.y; vec3 p = position; p.y *= vR; vW = p; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
    /* 색 × (해 질 녘의 푸른 빛 + 구운 빛에 남은 노을). 유리 면은 창: 동네에 불이 들어오면 칸칸이 켜진다. 지금 보는 동네는 조금 더 밝다 */
    fragmentShader: `uniform sampler2D uL; uniform float uX, uT; varying vec3 vC, vW; varying vec2 vU; varying float vR, vLit, vH; ${AIR}
      float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      void main(){ if (vR < .02 && vH > .001) discard;      /* 아직 솟지 않은 건물은 땅에 눌린 채 보이지 않게 */
        vec3 l = texture2D(uL, vU).rgb; l = mix(vec3(.7), l * l, vR); float d = (vW.x - uX) / 10., f = exp(-d * d);
        vec3 c = vC * mix(1., .42, smoothstep(.4, .75, min(vC.r, min(vC.g, vC.b)))) * (vec3(.04, .06, .13) + l * vec3(.19, .15, .18)) * (.75 + .6 * f);      /* 옅은 땅과 벽은 더 가라앉히고 지붕·나무의 색은 남긴다 */
        float glass = 1. - smoothstep(.03, .07, distance(vC, vec3(.63, .78, .84))), cell = h21(floor(vW.xz * 1.6) + floor(vW.y * 2.2) * 7.3);
        c += glass * vLit * step(.3, cell) * vec3(1., .72, .34) * (.75 + .25 * sin(uT * .7 + cell * 40.));
        c = air(c, vW); c = pow(c, vec3(1. / 2.2)); c += (fract(sin(dot(gl_FragCoord.xy, vec2(41.31, 289.13))) * 21341.71) - .5) / 255.; gl_FragColor = vec4(c, 1.); }`,
  }));
  town.frustumCulled = false; scene.add(town);
  /* 도시 둘레로 끝없이 이어지는 어두운 들 */
  const land = new Mesh(new PlaneGeometry(900, 900), new ShaderMaterial({ uniforms: U,
    vertexShader: 'varying vec3 vW; void main(){ vW = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }',
    fragmentShader: `varying vec3 vW; ${AIR} void main(){ vec3 c = vec3(.85, .8, .71) * .42 * (vec3(.04, .06, .13) + vec3(.19, .15, .18)) * .75; gl_FragColor = vec4(pow(air(c, vW), vec3(1. / 2.2)), 1.); }` }));
  land.rotation.x = -Math.PI / 2; land.position.set(48, -.03, 0); scene.add(land);
  /* 가로등: 큰길 양쪽에 점으로. 동네에 불이 들어올 때 함께 켜진다 */
  const lp = []; for (let x = 1.8; x < 96; x += 2.4) lp.push(x, .8, 1.5, x + 1.2, .8, -1.5);
  const lg = new BufferGeometry(); lg.setAttribute('position', new BufferAttribute(new Float32Array(lp), 3));
  const lamps = new Points(lg, new ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, blending: AdditiveBlending,
    vertexShader: `${GROW} void main(){ grow(position); vec4 v = viewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * v; gl_PointSize = vLit * clamp(1500. / -v.z, 3., 90.); }`,
    fragmentShader: 'varying float vLit, vR; void main(){ float r = length(gl_PointCoord - .5) * 2.; float a = pow(max(1. - r, 0.), 2.6); gl_FragColor = vec4(vec3(1., .78, .42) * a * vLit, 1.); }' }));
  lamps.frustumCulled = false; scene.add(lamps);
  /* 전차: 큰길의 앞쪽 차로를 달려 새로 솟는 동네 앞에 선다. 창에 불이 켜져 있다 */
  const TZ = .55, tram = new Group(), flat = (r, g, b, e = 0) => new ShaderMaterial({ uniforms: { uC: { value: [r, g, b] }, uE: { value: e } },
    vertexShader: 'varying vec3 vN; void main(){ vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'uniform vec3 uC; uniform float uE; varying vec3 vN; void main(){ vec3 c = uC * mix(vec3(.16, .2, .34) + .3 * max(dot(normalize(vN), normalize(vec3(-.62, .58, .34))), 0.), vec3(1.), uE); gl_FragColor = vec4(pow(c, vec3(1. / 2.2)), 1.); }' });
  const part = (w, h, d, x, y, m) => { const b = new Mesh(new BoxGeometry(w, h, d), m); b.position.set(x, y, 0); tram.add(b); };
  part(2.3, .34, .56, 0, .27, flat(.62, .09, .03)); part(2.24, .2, .5, 0, .54, flat(1, .76, .4, 1)); part(2.34, .08, .6, 0, .68, flat(.9, .86, .78)); part(.12, .12, .4, 1.17, .3, flat(1, .9, .6, 1));
  scene.add(tram);
  let res = 0;
  function size() { const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = k; R.setSize(Math.round(W * k), Math.round(H * k), false); }
  addEventListener('deck-quality', () => { size(); if (window.deckHold) again(); }); addEventListener('deck-hold', () => again());

  /* 장 i 의 장면: 어느 동네까지 솟았나(g), 어디를(x) 어떤 구도로 보나 */
  function seat(i, N, wide) {
    const k = N > 1 ? Math.round((COUNT - 1) * i / (N - 1)) : 3, last = N > 1 && i === N - 1, s = last ? LAST : SHOTS[i % SHOTS.length];
    return { x: last ? 48 : FIRST + GAP * k, a: s.a, r: s.r * (wide || last ? 1 : 1.12), y: s.y, ty: s.ty, tz: s.tz, pan: s.pan + (wide ? .05 : 0), g: k + 1, b: FIRST + GAP * k - 2.5 };
  }
  const C = seat(0, 16, 1); let T = 0, now = -1, last = performance.now(), tw = null;
  function place() {
    const a = (C.a + (RM ? 0 : Math.sin(T * .17) * .9)) * Math.PI / 180;
    cam.position.set(C.x + Math.sin(a) * C.r, C.y + (RM ? 0 : Math.sin(T * .29 + 1.) * .06), C.tz + Math.cos(a) * C.r); cam.lookAt(C.x, C.ty, C.tz);
    cam.setViewOffset(W, H, -C.pan * W, 0, W, H); cam.updateMatrixWorld();
  }
  function paint() {
    if (!ready) return; size();
    if (window.deckLayer === 'key') { R.setClearColor(0, 1); R.clear(); R.setClearColor(NIGHT, 1); return; }      /* 따로 떼어 낼 빛 층이 없다 */
    U.uX.value = C.x; U.uR.value = C.r; U.uG.value = C.g; U.uT.value = T; tram.position.set(C.b, 0, TZ);
    R.render(scene, cam);
  }
  function render(t) { const dt = clamp((t - last) / 1000, 0, .05); last = t; T += RM ? 0 : dt; if (!window.deckLayer) place(); if (!window.deckSkip) paint(); }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(t) { requestAnimationFrame(loop); if (document.hidden || window.deckHold) { last = t; return; } render(t); }
  window.cityWorld = {
    go(i, N, { wide, instant } = {}) {
      const to = seat(i, N, wide), far = now >= 0 && Math.abs(to.x - C.x) > GAP * 2.4 && !(N > 1 && i === N - 1); now = i;
      if (tw) { tw.kill(); tw = null; } if (window.gsap) gsap.killTweensOf(C);
      if (!window.gsap || instant || RM) { Object.assign(C, to); cv.style.opacity = ready ? 1 : 0; if (window.deckHold) again(); return; }
      /* 멀리 건너뛸 때는 휙 지나가지 않고 부드럽게 바뀐다 */
      if (far) { cv.style.transition = 'none'; tw = gsap.timeline().to(cv, { opacity: 0, duration: .4, ease: 'sine.inOut' }).add(() => Object.assign(C, to)).to(cv, { opacity: 1, duration: .7, ease: 'sine.inOut' }); return; }
      /* 카메라가 새 구도로 날아가는 동안 전차가 먼저 달려가고, 도착할 즈음 새 동네가 솟아 불이 켜진다 */
      const { g, b, ...view } = to;
      gsap.to(C, { ...view, duration: 2.4, ease: 'sine.inOut', overwrite: true }); gsap.to(C, { b, duration: 1.9, ease: 'power2.inOut' }); gsap.to(C, { g, duration: g < C.g ? 1 : 2.2, ease: 'power1.out', delay: g < C.g ? 0 : .7 });
    },
    /* 처음 열 때: 어두운 들 위로 멀리서 다가오며 첫 동네가 솟는다 */
    enter(dur) { if (!window.gsap || RM) return null; const r = C.r, y = C.y, g = C.g; C.r = r + 22; C.y = y + 8; C.g = 0; gsap.to(C, { g, duration: dur * 1.2, ease: 'power1.out', delay: .3 }); return gsap.to(C, { r, y, duration: dur, ease: 'power3.out' }); },
    get at() { return { i: now, cam: [C.x, C.a, C.r, C.y], grown: C.g, tram: C.b, ready }; },
  };
  place(); requestAnimationFrame(loop);
})();
