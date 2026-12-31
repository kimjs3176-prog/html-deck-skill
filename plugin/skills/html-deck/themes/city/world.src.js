/* 미니어처 도시 — 손바닥만 한 도시를 위에서 내려다본다. 큰길을 따라 동네 여덟 곳이 이어지고, 장을 넘기면 전차가 달려 다음 동네에 선다. three.js r170(MIT), 묶는 법: scripts/build_three.sh
   두 도구가 나눠 만든다: 건물·나무·땅의 모양과 낮은 해의 긴 그림자·벽끼리 물드는 색은 블렌더(tools/city/town.py)가 굽고, 잡티는 C++(tools/stage/air.cpp denoise)가 지운다.
   여기서는 큰길을 달리는 전차(장면을 이어 주는 길잡이)와 그 그림자, 뒤따르는 카메라, 지금 보는 동네를 따라가는 밝은 빛, 먼 땅이 하늘빛으로 옅어지는 공기를 실시간으로.
   - cityWorld.go(i, N, { wide, instant }): 장 i 의 자리로. wide 는 표지·구분처럼 동네를 가까이서 크게 보이는 장
   좌표: 블렌더 (x 길, y 깊이, z 위) → three (x, z, -y). 동네 k 의 가운데는 x = 6 + 12k, 큰길은 z = 0 */
import { WebGLRenderer, Scene, PerspectiveCamera, Mesh, ShaderMaterial, BoxGeometry, PlaneGeometry, Group } from 'three';
import { bakedGeometry, picture } from '../../engine/baked3d.js';

(function () {
  const cv = document.getElementById('ct3d'), AS = window.CITY_ASSETS;
  if (!cv) return;
  if (!AS || new URLSearchParams(location.search).has('flat')) { cv.style.display = 'none'; return; }
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); }
  catch (e) { console.warn('WebGL 없음 — 평면 배경', e); cv.style.display = 'none'; return; }
  const W = 1920, H = 1080, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  /* 동네는 x 6 에서 90 까지 12 간격. 카메라는 동네보다 SIDE 만큼 왼쪽에서 내려다봐 건물을 화면 오른쪽에 둔다. 넓은 장은 낮게 가까이(LOW·NEAR), 내용 장은 높이 멀리(HIGH·FAR) */
  const FIRST = 6, GAP = 12, COUNT = 8, SIDE = 6, XA = FIRST - SIDE, XB = FIRST + GAP * (COUNT - 1) - SIDE, LOW = 10.5, NEAR = 17, HIGH = 17, FAR = 25, AIM = 3.5, SKY = 0xDDE8EE;
  R.setPixelRatio(1); R.setClearColor(SKY, 1);
  let ready = false; cv.style.opacity = 0; cv.style.transition = 'opacity .7s';
  const done = () => { ready = true; cv.style.opacity = 1; if (window.deckHold) again(); };
  const scene = new Scene(), cam = new PerspectiveCamera(30, W / H, 1, 120), U = { uL: { value: picture(AS.town.l, done) }, uX: { value: FIRST }, uOn: { value: 1 } };
  const town = new Mesh(bakedGeometry(AS.town), new ShaderMaterial({
    uniforms: U,
    vertexShader: 'attribute vec3 aC; varying vec3 vC, vW; varying vec2 vU; void main(){ vC = aC; vU = uv; vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
    /* 색 × 구운 빛. 지금 보는 동네는 조금 더 밝고, 먼 뒤쪽 땅은 하늘빛으로 옅어진다 */
    fragmentShader: `uniform sampler2D uL; uniform float uX, uOn; varying vec3 vC, vW; varying vec2 vU;
      void main(){ vec3 l = texture2D(uL, vU).rgb; l = l * l; float d = (vW.x - uX) / 8., f = exp(-d * d);
        l *= mix(1., .9 + .16 * f, uOn); vec3 c = vC * l; c = c / (1. + max(c - .8, 0.) * .9);      /* 가장 밝은 곳이 하얗게 날아가지 않게 */
        c = pow(c, vec3(1. / 2.2)); c = mix(c, vec3(.867, .91, .933), smoothstep(-9., -16., vW.z) * .92);
        c += (fract(sin(dot(gl_FragCoord.xy, vec2(41.31, 289.13))) * 21341.71) - .5) / 255.; gl_FragColor = vec4(c, 1.); }`,
  }));
  town.frustumCulled = false; scene.add(town);
  /* 길잡이 전차: 큰길의 앞쪽 차로를 달려 다음 동네 앞에 선다. 빛은 구운 해와 같은 쪽(왼쪽 앞 위)에서 */
  const TZ = .55, tram = new Group(), flat = (r, g, b) => new ShaderMaterial({ uniforms: { uC: { value: [r, g, b] } },
    vertexShader: 'varying vec3 vN; void main(){ vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'uniform vec3 uC; varying vec3 vN; void main(){ float d = max(dot(normalize(vN), normalize(vec3(-.62, .58, .34))), 0.); vec3 c = uC * (.42 + .2 * (vN.y * .5 + .5) + .56 * d); gl_FragColor = vec4(pow(c, vec3(1. / 2.2)), 1.); }' });
  const part = (w, h, d, x, y, m) => { const b = new Mesh(new BoxGeometry(w, h, d), m); b.position.set(x, y, 0); tram.add(b); };
  const RED = flat(.48, .045, .012), CREAM = flat(.93, .9, .82), GLASS = flat(.16, .24, .3);
  part(2.3, .34, .56, 0, .27, RED); part(2.24, .2, .5, 0, .54, GLASS); part(2.34, .08, .6, 0, .68, CREAM); part(.5, .06, .3, 0, .75, RED);
  const shade = new Mesh(new PlaneGeometry(3.3, 1.3), new ShaderMaterial({ transparent: true, depthWrite: false,
    vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'varying vec2 vU; void main(){ vec2 p = abs(vU - .5) * 2.; float a = (1. - smoothstep(.55, 1., p.x)) * (1. - smoothstep(.3, 1., p.y)); gl_FragColor = vec4(.2, .23, .32, .4 * a); }' }));
  shade.rotation.x = -Math.PI / 2; scene.add(tram, shade);
  let res = 0;
  function size() { const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = k; R.setSize(Math.round(W * k), Math.round(H * k), false); }
  addEventListener('deck-quality', () => { size(); if (window.deckHold) again(); }); addEventListener('deck-hold', () => again());

  const C = { x: XA, y: LOW, d: NEAR, f: FIRST, b: FIRST - 2 }; let T = 0, now = -1, last = performance.now(), tw = null;
  function place() { const s = RM ? 0 : 1; cam.position.set(C.x + Math.sin(T * .19) * .14 * s, C.y + Math.sin(T * .31 + 1.) * .07 * s, C.d); cam.lookAt(C.x, .5, -AIM); cam.updateMatrixWorld(); }
  function paint() {
    if (!ready) return; size();
    if (window.deckLayer === 'key') { R.setClearColor(0, 1); R.clear(); R.setClearColor(SKY, 1); return; }      /* 따로 떼어 낼 빛 층이 없다 */
    U.uX.value = C.f; tram.position.set(C.b, 0, TZ); shade.position.set(C.b + .28, .02, TZ - .2);
    R.render(scene, cam);
  }
  function render(t) { const dt = clamp((t - last) / 1000, 0, .05); last = t; T += dt; if (!window.deckLayer) place(); if (!window.deckSkip) paint(); }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(t) { requestAnimationFrame(loop); if (document.hidden || window.deckHold) { last = t; return; } render(t); }
  /* 장이 여덟 장 이하면 한 장에 동네 하나. 더 많으면 촘촘히 가되, 넓은 장은 가장 가까운 동네 앞에 선다. 전차는 늘 카메라가 보는 곳의 왼쪽 앞에 선다 */
  function seat(i, N, wide) {
    const span = Math.min(XB - XA, GAP * (N - 1)); let x = N > 1 ? XA + span * i / (N - 1) : XA + GAP * 3;
    const k = clamp(Math.round((x - XA) / GAP), 0, COUNT - 1); if (wide) x = XA + GAP * k;
    return { x, y: wide ? LOW : HIGH, d: wide ? NEAR : FAR, f: FIRST + GAP * k, b: x + SIDE - 2 };
  }
  window.cityWorld = {
    go(i, N, { wide, instant } = {}) {
      const to = seat(i, N, wide), far = now >= 0 && Math.abs(to.x - C.x) > GAP * 2.4; now = i;
      if (tw) { tw.kill(); tw = null; } if (window.gsap) gsap.killTweensOf(C);
      if (!window.gsap || instant || RM) { Object.assign(C, to); cv.style.opacity = ready ? 1 : 0; if (window.deckHold) again(); return; }
      /* 멀리 건너뛸 때는 휙 지나가지 않고 부드럽게 바뀐다 */
      if (far) { cv.style.transition = 'none'; tw = gsap.timeline().to(cv, { opacity: 0, duration: .4, ease: 'sine.inOut' }).add(() => Object.assign(C, to)).to(cv, { opacity: 1, duration: .7, ease: 'sine.inOut' }); return; }
      /* 전차가 먼저 떠나고 카메라가 뒤따른다 */
      gsap.to(C, { b: to.b, duration: 1.9, ease: 'power2.inOut', overwrite: true });
      gsap.to(C, { x: to.x, y: to.y, d: to.d, duration: 2.1, ease: 'sine.inOut', delay: .18 }); gsap.to(C, { f: to.f, duration: 1.5, ease: 'power2.inOut', delay: .4 });
    },
    /* 처음 열 때: 높은 곳에서 도시로 내려온다 */
    enter(dur) { if (!window.gsap || RM) return null; const y = C.y, d = C.d; C.y = y + 9; C.d = d + 9; return gsap.to(C, { y, d, duration: dur, ease: 'power3.out' }); },
    get at() { return { i: now, cam: [C.x, C.y, C.d], focus: C.f, tram: C.b, ready }; },
  };
  place(); requestAnimationFrame(loop);
})();
