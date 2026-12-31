/* 먹과 물 — 한지 위의 수묵 산수. 발표가 나아갈수록 먼 산부터 한 겹씩 먹이 번져 그려지고, 마지막 장에 붉은 해가 뜬다. three.js r170(MIT), 묶는 법: scripts/build_three.sh
   종이 섬유·먹 번짐·마른 붓 결은 C++(tools/ink/wash.cpp)로 만든 그림 한 장(assets.js)에서 읽는다. 블렌더는 쓰지 않았다: 빛을 구울 입체가 없다.
   여기서는 실시간으로: 산 능선 일곱 겹(깊이가 달라 카메라가 움직이면 어긋나 보인다), 먹이 얼룩지며 피어나는 그리기, 물에 비친 그림자, 나룻배와 새, 장마다 다른 카메라 구도(SHOTS).
   - inkWorld.go(i, N, { wide, instant }): 장 i 의 장면으로. wide 는 표지·구분처럼 산을 짙고 크게 보이는 장. 내용 장은 올려다봐 여백(빈 종이)을 넓히고 먹을 옅게 한다
   좌표: x 두루마리가 펼쳐지는 쪽(0~100), y 위(물은 0), z 깊이(가장 먼 산 -18, 가장 가까운 산 0) */
import { WebGLRenderer, Scene, PerspectiveCamera, Mesh, BufferGeometry, BufferAttribute, ShaderMaterial, PlaneGeometry, CircleGeometry, RepeatWrapping, LinearMipmapLinearFilter, DoubleSide, Group } from 'three';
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
  /* 능선: 먼 산은 높고 뾰족하게, 가까운 산은 낮고 둥글게. 가까운 세 겹에는 소나무 숲의 톱니가 선다 */
  const hash = n => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
  function ridge(k, x) {
    const h = 9.2 - k * 1.05, n1 = 1 - Math.abs(Math.sin(x * (.105 + .017 * k) + k * 2.1)), n2 = 1 - Math.abs(Math.sin(x * (.262 + .031 * k) + k * 4.7));
    let y = h * (.34 + .66 * (Math.pow(n1, 1.7 - k * .12) * .62 + Math.pow(n2, 2.3 - k * .15) * .38)) + Math.sin(x * 1.3 + k) * .06;
    if (k >= 4) { const t = x * 6, c = Math.floor(t), f = t - c; y += Math.max(0, 1 - Math.abs(f * 2 - 1) * 1.6) * (.1 + .28 * hash(c + k * 31)) * (hash(c * 1.7 + k) > .25 ? 1 : 0); }
    return y;
  }
  /* 먹: 능선에서 가장 짙고 아래로 갈수록 안개처럼 사라진다. 번짐 그림으로 농담을 흔들고, 아래쪽은 마른 붓 결. 차례(uK)가 오면 얼룩지며 피어난다 */
  const INK = { vertexShader: 'attribute float aV; varying float vV; varying vec2 vP; void main(){ vV = aV; vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform sampler2D uW; uniform float uG, uK, uTone, uSoft, uT, uMir; varying float vV; varying vec2 vP;
      void main(){ vec3 w = texture2D(uW, vP * .045 + uK * .173).rgb; float d = uTone * pow(1. - vV, 1.7) * (.68 + .55 * w.g) + uTone * .5 * (1. - smoothstep(0., .1, vV));
        d *= mix(1., .5 + .65 * w.b, smoothstep(.12, .6, vV)) * smoothstep(0., .015 + .05 * w.g, vV);
        d *= .86 + .28 * texture2D(uW, vec2(vP.x * .011 + uT * .004, vP.y * .02 + uK * .3)).g;      /* 안개가 천천히 흐른다 */
        float a = clamp(uG - uK, 0., 1.), bloom = texture2D(uW, vP * .021 + .31 + uK * .07).g; d *= smoothstep(0., .3, a * 1.3 - bloom) * mix(uSoft, uSoft * .3, uMir);
        gl_FragColor = vec4(.1, .105, .125, clamp(d, 0., .95)); }` };
  const hills = [];
  for (let k = 0; k < LAYERS; k++) {
    const n = Math.round(170 / .16), P = new Float32Array(n * 6), V = new Float32Array(n * 2), I = new Uint32Array((n - 1) * 6), deep = 6.2 - k * .42, z = -18 + k * 3;
    for (let j = 0; j < n; j++) { const x = -35 + j * .16, y = ridge(k, x); P.set([x, y, z, x, y - deep, z], j * 6); V[j * 2 + 1] = 1; if (j < n - 1) I.set([j * 2, j * 2 + 1, j * 2 + 2, j * 2 + 2, j * 2 + 1, j * 2 + 3], j * 6); }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(P, 3)); g.setAttribute('aV', new BufferAttribute(V, 1)); g.setIndex(new BufferAttribute(I, 1));
    for (const mir of [1, 0]) {      // 물에 비친 그림자를 먼저, 그 위에 산
      const m = new Mesh(g, new ShaderMaterial({ ...INK, transparent: true, depthWrite: false, depthTest: false, side: DoubleSide, uniforms: { uW: U.uW, uG: U.uG, uSoft: U.uSoft, uT: U.uT, uK: { value: k }, uTone: { value: .2 + .72 * Math.pow(k / (LAYERS - 1), 1.35) }, uMir: { value: mir } } }));
      if (mir) m.scale.y = -.4; m.renderOrder = k * 2 + 1 - mir; m.frustumCulled = false; scene.add(m); hills.push(m);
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
  boat.renderOrder = 30; scene.add(boat);
  const birds = new Group(); for (let k = 0; k < 5; k++) { const b = dot([-.3, .1, 0, 0, 0, 0, -.02, .07, 0, .3, .1, 0, 0, 0, 0, .02, .07, 0], .7); b.scale.setScalar(.8 - k * .07); b.renderOrder = 31; birds.add(b); } scene.add(birds);
  let res = 0;
  function size() { const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = k; R.setSize(Math.round(W * k), Math.round(H * k), false); }
  addEventListener('deck-quality', () => { size(); if (window.deckHold) again(); }); addEventListener('deck-hold', () => again());

  /* 장 i 의 장면: 두루마리의 어디를(x) 어떤 구도로 보나, 몇 겹까지 그려졌나(g), 먹의 짙기(soft), 해(sun) */
  function seat(i, N, wide) {
    const u = N > 1 ? i / (N - 1) : 1, last = N > 1 && i === N - 1, s = last ? LAST : SHOTS[i % SHOTS.length], full = wide || last;
    return { x: XA + (XB - XA) * (N > 1 ? u : .5), a: s.a, r: s.r * (full ? 1 : 1.06), y: s.y, ty: s.ty + (full ? 0 : 2.6), soft: full ? 1 : .6, g: 1 + (LAYERS - 1) * u + (last ? 1 : 0), sun: last || N === 1 ? 1 : 0 };
  }
  const C = seat(0, 16, 1); let T = 0, now = -1, last = performance.now(), tw = null;
  function place() { const a = C.a * Math.PI / 180; cam.position.set(C.x + Math.sin(a) * C.r, C.y, DEEP + Math.cos(a) * C.r); cam.lookAt(C.x, C.ty, DEEP); cam.updateMatrixWorld(); }
  function paint() {
    if (!ready) return; size();
    if (window.deckLayer === 'key') { R.setClearColor(0, 1); R.clear(); R.setClearColor(PAPER, 1); return; }      /* 따로 떼어 낼 빛 층이 없다 */
    U.uG.value = C.g; U.uSoft.value = C.soft; U.uT.value = T; SU.uA.value = C.sun * .9; sun.position.set(C.x + 9, 6.5 + C.sun * 4.2, -21);
    boat.position.set(C.x - 5 + Math.sin(T * .05) * 1.5, .1 + Math.sin(T * .7) * .03, -5); boat.material.uniforms.uA.value = clamp(C.g - 3.5) * C.soft;
    birds.children.forEach((b, k) => { const t = T * (.11 + k * .013) + k * 1.7; b.position.set(C.x + 3 + Math.cos(t) * (5 + k) + k * .8, 9.5 + Math.sin(t * 1.3) * .9 + k * .35, -12); b.rotation.z = Math.sin(t * 1.3) * .2; b.material.uniforms.uA.value = clamp(C.g - 2.2) * C.soft; });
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
    /* 처음 열 때: 빈 종이에 첫 산이 번져 나온다 */
    enter(dur) { if (!window.gsap || RM) return null; const g = C.g, r = C.r; C.g = 0; C.r = r + 6; gsap.to(C, { r, duration: dur * 1.4, ease: 'power2.out' }); return gsap.to(C, { g, duration: dur * 1.4, ease: 'sine.out', delay: .2 }); },
    get at() { return { i: now, cam: [C.x, C.a, C.r, C.y], painted: C.g, soft: C.soft, sun: C.sun, ready }; },
  };
  place(); requestAnimationFrame(loop);
})();
