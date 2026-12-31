/* 쇼룸 — 밝은 전시실에 작품이 하나씩 놓여 간다. 발표가 나아갈수록 받침대 위에 조형물이 솟고 그 칸의 조명이 켜진다. three.js r170(MIT), 묶는 법: scripts/build_three.sh
   두 도구가 나눠 만든다: 방·받침대·조형물의 모양과 천장 빛·받침대 빛·벽에 번지는 색은 블렌더(tools/showroom/room.py)가 굽고, 잡티는 C++(tools/stage/air.cpp denoise)가 지운다.
   여기서는 실시간으로: 조형물이 받침대에서 솟는 움직임, 칸마다 켜지는 조명, 다음 받침대로 굴러가는 공, 장마다 다른 카메라 구도(SHOTS).
   - showroomWorld.go(i, N, { wide, instant }): 장 i 의 장면으로. 받침대 round(7i/(N-1)) 까지 작품이 놓여 있고 카메라는 그 받침대를 본다
   좌표: 블렌더 (x 길이, y 깊이, z 위) → three (x, z, -y). 받침대 k 는 x = 8 + 12k, 뒷벽은 z = -4 */
import { WebGLRenderer, Scene, PerspectiveCamera, Mesh, ShaderMaterial, SphereGeometry, CircleGeometry, Color } from 'three';
import { bakedGeometry, picture } from '../../engine/baked3d.js';

(function () {
  const cv = document.getElementById('sr3d'), AS = window.SHOWROOM_ASSETS;
  if (!cv) return;
  if (!AS || new URLSearchParams(location.search).has('flat')) { cv.style.display = 'none'; return; }
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); }
  catch (e) { console.warn('WebGL 없음 — 평면 배경', e); cv.style.display = 'none'; return; }
  const W = 1920, H = 1080, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const FIRST = 8, GAP = 12, COUNT = 8;
  /* 장마다 다른 구도. a 받침대를 도는 각(0 = 정면, − 는 왼쪽으로) · r 거리 · y 눈높이 · ty 보는 높이 · pan 조형물을 화면 오른쪽으로 미는 정도. 방 안(앞벽 z 16, 천장 8)을 벗어나지 않는다
     차례로: 왼쪽 앞에서 → 오른쪽 높은 곳에서 → 벽을 따라 낮게(받침대가 줄지어 보임) → 가까이 → 오른쪽에서 벽을 따라 → 왼쪽 높은 곳에서 → 정면 멀리 → 낮게 올려다봄 */
  const SHOTS = [
    { a: -18, r: 13, y: 2.6, ty: 2.4, pan: .2 }, { a: 35, r: 16, y: 5.6, ty: 2, pan: .16 }, { a: -62, r: 11, y: 1.5, ty: 2.2, pan: .12 }, { a: 8, r: 8, y: 2.2, ty: 2.3, pan: .24 },
    { a: 58, r: 13, y: 2.4, ty: 2.3, pan: .14 }, { a: -30, r: 15.5, y: 6.6, ty: 1.6, pan: .18 }, { a: 0, r: 13.8, y: 3, ty: 3, pan: .2 }, { a: 22, r: 10, y: 1.3, ty: 2.6, pan: .2 },
  ], LAST = { a: -87, r: 60, y: 4.2, ty: 2.4, pan: .2 };      // 마지막 장: 작품이 다 놓인 전시실을 끝에서 끝까지
  R.setPixelRatio(1); R.setClearColor(0xF3F1EC, 1);
  let ready = false; cv.style.opacity = 0; cv.style.transition = 'opacity .7s';
  const done = () => { ready = true; cv.style.opacity = 1; if (window.deckHold) again(); };
  const scene = new Scene(), cam = new PerspectiveCamera(30, W / H, .5, 220), U = { uL: { value: picture(AS.room.l, done) }, uX: { value: FIRST }, uG: { value: 1 } };
  const room = new Mesh(bakedGeometry(AS.room), new ShaderMaterial({
    uniforms: U,
    /* 받침대 위의 것(조형물)은 그 받침대 차례가 오면 윗면에서 솟는다 */
    vertexShader: `attribute vec3 aC; uniform float uG; varying vec3 vC, vW; varying vec2 vU; varying float vA;
      void main(){ vC = aC; vU = uv; vec3 p = position; float k = clamp(floor((p.x - 2.) / 12.), 0., 7.), px = 8. + 12. * k, art = step(1.13, p.y) * step(abs(p.x - px), 2.4) * step(abs(p.z), 2.4);
        float s = clamp(uG - k, 0., 1.), e = s * s * (3. - 2. * s); e += sin(e * 3.14159) * .09; vec3 o = vec3(px, 1.1, 0.); p = mix(p, o + (p - o) * e, art); vA = art * (1. - step(.02, e));
        vW = p; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
    /* 색 × 구운 빛. 작품이 놓인 칸은 조명이 켜져 밝고 아직인 칸은 가라앉아 있다. 지금 보는 받침대 둘레는 조금 더 밝다 */
    fragmentShader: `uniform sampler2D uL; uniform float uX, uG; varying vec3 vC, vW; varying vec2 vU; varying float vA;
      void main(){ if (vA > .5) discard; vec3 l = texture2D(uL, vU).rgb; l = l * l; float d = (vW.x - uX) / 5.2, f = exp(-d * d), k = clamp(floor((vW.x - 2.) / 12.), 0., 7.), on = clamp((uG - k) * 1.6, 0., 1.);
        l *= mix(.56, 1., on) * (.92 + .16 * f); vec3 c = vC * l; c = c / (1. + max(c - .82, 0.) * .9);      /* 가장 밝은 곳이 하얗게 날아가지 않게 */
        c = pow(c, vec3(1. / 2.2)); c += (fract(sin(dot(gl_FragCoord.xy, vec2(41.31, 289.13))) * 21341.71) - .5) / 255.; gl_FragColor = vec4(c, 1.); }`,
  }));
  room.frustumCulled = false; scene.add(room);
  /* 길잡이 공: 받침대 앞 바닥을 굴러 다음 조형물 앞에 가서 선다. 굴러간 만큼 돌고(줄무늬로 보인다), 가는 동안 그 조형물의 색으로 물든다 */
  const BR = .46, BZ = 2.3, ART = ['#D9694A', '#2F8F8A', '#E2B13C', '#4B55B8', '#C9577E', '#3F9A5B', '#E08A3C', '#5E7FD0'].map(h => new Color(h).convertSRGBToLinear());
  const BU = { uC: { value: ART[0].clone() } };
  const ball = new Mesh(new SphereGeometry(BR, 48, 32), new ShaderMaterial({ uniforms: BU,
    vertexShader: 'varying vec3 vN, vP; void main(){ vP = position; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform vec3 uC; varying vec3 vN, vP;
      void main(){ vec3 n = normalize(vN); float d = max(dot(n, normalize(vec3(-.36, 1., .72))), 0.), band = smoothstep(.07, .1, abs(vP.x / ${BR.toFixed(2)})) * smoothstep(.07, .1, abs(vP.y / ${BR.toFixed(2)}));
        vec3 c = mix(vec3(.96), uC, band) * (.34 + .16 * (n.y * .5 + .5) + .62 * d); c = pow(c, vec3(1. / 2.2)); gl_FragColor = vec4(c, 1.); }` }));
  const shade = new Mesh(new CircleGeometry(BR * 1.7, 40), new ShaderMaterial({ transparent: true, depthWrite: false,
    vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'varying vec2 vU; void main(){ float r = length(vU - .5) * 2.; gl_FragColor = vec4(.16, .14, .12, .42 * pow(1. - smoothstep(0., 1., r), 1.6)); }' }));
  shade.rotation.x = -Math.PI / 2; scene.add(ball, shade);
  let res = 0;
  function size() { const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = k; R.setSize(Math.round(W * k), Math.round(H * k), false); }
  addEventListener('deck-quality', () => { size(); if (window.deckHold) again(); }); addEventListener('deck-hold', () => again());

  /* 장 i 의 장면: 어느 받침대까지 작품이 놓였나(g), 어느 받침대를 어떤 구도로 보나 */
  function seat(i, N, wide) {
    const k = N > 1 ? Math.round((COUNT - 1) * i / (N - 1)) : 3, last = N > 1 && i === N - 1, s = last ? LAST : SHOTS[i % SHOTS.length];
    return { x: last ? 50 : FIRST + GAP * k, a: s.a, r: s.r * (wide || last ? 1 : 1.1), y: s.y, ty: s.ty, pan: s.pan + (wide || last ? .04 : .1), g: k + 1, b: FIRST + GAP * k - 1.75, cr: ART[k].r, cg: ART[k].g, cb: ART[k].b };
  }
  const C = seat(0, 16, 1); let T = 0, now = -1, last = performance.now(), tw = null;
  function place() {
    const a = (C.a + (RM ? 0 : Math.sin(T * .19) * .8)) * Math.PI / 180;
    cam.position.set(C.x + Math.sin(a) * C.r, C.y + (RM ? 0 : Math.sin(T * .31 + 1.) * .04), Math.cos(a) * C.r); cam.lookAt(C.x, C.ty, 0);
    cam.setViewOffset(W, H, -C.pan * W, 0, W, H); cam.updateMatrixWorld();
  }
  function paint() {
    if (!ready) return; size();
    if (window.deckLayer === 'key') { R.setClearColor(0, 1); R.clear(); R.setClearColor(0xF3F1EC, 1); return; }      /* 따로 떼어 낼 빛 층이 없다 */
    U.uX.value = C.x; U.uG.value = C.g; ball.position.set(C.b, BR, BZ); ball.rotation.z = -C.b / BR; shade.position.set(C.b + .12, .012, BZ - .1); BU.uC.value.setRGB(C.cr, C.cg, C.cb);
    R.render(scene, cam);
  }
  function render(t) { const dt = clamp((t - last) / 1000, 0, .05); last = t; T += dt; if (!window.deckLayer) place(); if (!window.deckSkip) paint(); }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(t) { requestAnimationFrame(loop); if (document.hidden || window.deckHold) { last = t; return; } render(t); }
  window.showroomWorld = {
    go(i, N, { wide, instant } = {}) {
      const to = seat(i, N, wide), far = now >= 0 && Math.abs(to.x - C.x) > GAP * 2.4 && !(N > 1 && i === N - 1); now = i;
      if (tw) { tw.kill(); tw = null; } if (window.gsap) gsap.killTweensOf(C);
      if (!window.gsap || instant || RM) { Object.assign(C, to); cv.style.opacity = ready ? 1 : 0; if (window.deckHold) again(); return; }
      /* 멀리 건너뛸 때는 휙 지나가지 않고 부드럽게 바뀐다 */
      if (far) { cv.style.transition = 'none'; tw = gsap.timeline().to(cv, { opacity: 0, duration: .4, ease: 'sine.inOut' }).add(() => Object.assign(C, to)).to(cv, { opacity: 1, duration: .7, ease: 'sine.inOut' }); return; }
      /* 공이 먼저 굴러가고 카메라가 새 구도로 돌아 들어간다. 도착할 즈음 새 작품이 솟고 조명이 켜진다 */
      const { g, b, cr, cg, cb, ...view } = to;
      gsap.to(C, { ...view, duration: 2.4, ease: 'sine.inOut', overwrite: true }); gsap.to(C, { b, duration: 1.9, ease: 'power2.inOut' }); gsap.to(C, { cr, cg, cb, duration: 1.5, ease: 'sine.inOut', delay: .3 });
      gsap.to(C, { g, duration: g < C.g ? .9 : 1.8, ease: 'power1.out', delay: g < C.g ? 0 : .9 });
    },
    /* 처음 열 때: 멀리서 다가오며 첫 작품이 솟는다 */
    enter(dur) { if (!window.gsap || RM) return null; const r = C.r, g = C.g; C.r = r + 9; C.g = 0; gsap.to(C, { g, duration: dur, ease: 'power1.out', delay: .4 }); return gsap.to(C, { r, duration: dur, ease: 'power3.out' }); },
    get at() { return { i: now, cam: [C.x, C.a, C.r, C.y], grown: C.g, ball: C.b, ready }; },
  };
  place(); requestAnimationFrame(loop);
})();
