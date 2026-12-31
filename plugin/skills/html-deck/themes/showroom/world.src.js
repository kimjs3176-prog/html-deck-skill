/* 쇼룸 — 밝은 전시실의 긴 벽을 따라 받침대 여덟 개가 서 있고, 장을 넘기면 카메라가 옆으로 걸어가 다음 조형물 앞에 선다. three.js r170(MIT), 묶는 법: scripts/build_three.sh
   두 도구가 나눠 만든다: 방·받침대·조형물의 모양과 천장 빛·받침대 빛·벽에 번지는 색은 블렌더(tools/showroom/room.py)가 굽고, 잡티는 C++(tools/stage/air.cpp denoise)가 지운다.
   여기서는 바닥을 굴러 다음 받침대로 가는 공(장면을 이어 주는 길잡이), 그 공을 따라가는 카메라 걸음, 지금 보는 받침대를 따라가는 밝은 빛, 숨 쉬듯 미세한 흔들림을 실시간으로.
   - showroomWorld.go(i, N, { wide, instant }): 장 i 의 자리로. wide 는 표지·구분처럼 조형물을 크게 보이는 장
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
  /* 받침대는 x 8 에서 92 까지 12 간격. 카메라는 받침대보다 SIDE 만큼 왼쪽에 서서 조형물을 화면 오른쪽에 둔다. 내용 장은 물러서서 방을 넓게 */
  const FIRST = 8, GAP = 12, COUNT = 8, SIDE = 3.5, XA = FIRST - SIDE, XB = FIRST + GAP * (COUNT - 1) - SIDE, DIST = 13, BACK = 15.5, EYE = 2.6, HIGH = 3.6;
  R.setPixelRatio(1); R.setClearColor(0xF3F1EC, 1);
  let ready = false; cv.style.opacity = 0; cv.style.transition = 'opacity .7s';
  const done = () => { ready = true; cv.style.opacity = 1; if (window.deckHold) again(); };
  const scene = new Scene(), cam = new PerspectiveCamera(30, W / H, 1, 90), U = { uL: { value: picture(AS.room.l, done) }, uX: { value: FIRST }, uOn: { value: 1 } };
  const room = new Mesh(bakedGeometry(AS.room), new ShaderMaterial({
    uniforms: U,
    vertexShader: 'attribute vec3 aC; varying vec3 vC, vW; varying vec2 vU; void main(){ vC = aC; vU = uv; vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
    /* 색 × 구운 빛. 지금 보는 받침대 둘레는 조금 더 밝고 나머지는 살짝 가라앉는다: 빛이 걸음을 따라온다 */
    fragmentShader: `uniform sampler2D uL; uniform float uX, uOn; varying vec3 vC, vW; varying vec2 vU;
      void main(){ vec3 l = texture2D(uL, vU).rgb; l = l * l; float d = (vW.x - uX) / 5.2, f = exp(-d * d);
        l *= mix(1., .9 + .2 * f, uOn); vec3 c = vC * l; c = c / (1. + max(c - .82, 0.) * .9);      /* 가장 밝은 곳이 하얗게 날아가지 않게 */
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
  const spot = k => FIRST + GAP * k - 1.75;      // 공이 서는 자리: 받침대 왼쪽 앞
  let res = 0;
  function size() { const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = k; R.setSize(Math.round(W * k), Math.round(H * k), false); }
  addEventListener('deck-quality', () => { size(); if (window.deckHold) again(); }); addEventListener('deck-hold', () => again());

  const C = { x: XA, y: EYE, d: DIST, f: FIRST, b: spot(0), r: ART[0].r, g: ART[0].g, bl: ART[0].b }; let T = 0, now = -1, last = performance.now(), tw = null;
  function place() { const s = RM ? 0 : 1; cam.position.set(C.x + Math.sin(T * .21) * .1 * s, C.y + Math.sin(T * .33 + 1.) * .05 * s, C.d); cam.lookAt(C.x, C.y, -4); cam.updateMatrixWorld(); }
  function paint() {
    if (!ready) return; size();
    if (window.deckLayer === 'key') { R.setClearColor(0, 1); R.clear(); R.setClearColor(0xF3F1EC, 1); return; }      /* 따로 떼어 낼 빛 층이 없다 */
    U.uX.value = C.f; ball.position.set(C.b, BR, BZ); ball.rotation.z = -C.b / BR; shade.position.set(C.b + .12, .012, BZ - .1); BU.uC.value.setRGB(C.r, C.g, C.bl);
    R.render(scene, cam);
  }
  function render(t) { const dt = clamp((t - last) / 1000, 0, .05); last = t; T += dt; if (!window.deckLayer) place(); if (!window.deckSkip) paint(); }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(t) { requestAnimationFrame(loop); if (document.hidden || window.deckHold) { last = t; return; } render(t); }
  /* 공은 늘 카메라가 보는 곳의 왼쪽 앞에 선다: 장이 바뀔 때마다 그만큼 굴러간다 */
  /* 장이 여덟 장 이하면 한 장에 받침대 하나. 더 많으면 촘촘히 걷되, 넓은 장은 가장 가까운 받침대 앞에 선다 */
  function seat(i, N, wide) {
    const span = Math.min(XB - XA, GAP * (N - 1)); let x = N > 1 ? XA + span * i / (N - 1) : XA + GAP * 3;
    const k = clamp(Math.round((x - XA) / GAP), 0, COUNT - 1); if (wide) x = XA + GAP * k;
    return { x, y: wide ? EYE : HIGH, d: wide ? DIST : BACK, f: FIRST + GAP * k, b: x + SIDE - 1.75, r: ART[k].r, g: ART[k].g, bl: ART[k].b };
  }
  window.showroomWorld = {
    go(i, N, { wide, instant } = {}) {
      const to = seat(i, N, wide), far = now >= 0 && Math.abs(to.x - C.x) > GAP * 2.4; now = i;
      if (tw) { tw.kill(); tw = null; } if (window.gsap) gsap.killTweensOf(C);
      if (!window.gsap || instant || RM) { Object.assign(C, to); cv.style.opacity = ready ? 1 : 0; if (window.deckHold) again(); return; }
      /* 멀리 건너뛸 때는 휙 지나가지 않고 부드럽게 바뀐다 */
      if (far) { cv.style.transition = 'none'; tw = gsap.timeline().to(cv, { opacity: 0, duration: .4, ease: 'sine.inOut' }).add(() => Object.assign(C, to)).to(cv, { opacity: 1, duration: .7, ease: 'sine.inOut' }); return; }
      /* 공이 먼저 굴러 나가고 카메라가 뒤따른다. 공은 끝에서 살짝 더 굴렀다 멈춘다 */
      gsap.to(C, { b: to.b, duration: 1.9, ease: 'power2.inOut', overwrite: true }); gsap.to(C, { r: to.r, g: to.g, bl: to.bl, duration: 1.5, ease: 'sine.inOut', delay: .3 });
      gsap.to(C, { x: to.x, y: to.y, d: to.d, duration: 2.1, ease: 'sine.inOut', delay: .18 }); gsap.to(C, { f: to.f, duration: 1.5, ease: 'power2.inOut', delay: .4 });
    },
    /* 처음 열 때: 멀리서 방 안으로 걸어 들어온다 */
    enter(dur) { if (!window.gsap || RM) return null; const d = C.d; C.d = d + 9; return gsap.to(C, { d, duration: dur, ease: 'power3.out' }); },
    get at() { return { i: now, cam: [C.x, C.y, C.d], focus: C.f, ball: C.b, ready }; },
  };
  place(); requestAnimationFrame(loop);
})();
