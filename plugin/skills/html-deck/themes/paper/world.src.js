/* 종이 조형 — 색종이를 겹겹이 오려 세운 풍경(들판 → 마을 → 바다)을 카메라가 옆으로 따라간다. three.js r170(MIT), 묶는 법: scripts/build_three.sh
   세 도구가 나눠 만든다: 종이의 모양과 겹 사이의 부드러운 그늘은 블렌더(tools/paper/relief.py), 종이 결과 잡티 지우기는 C++(tools/paper/fibre.cpp · tools/stage/air.cpp),
   카메라·종이 결 입히기·날아가는 종이 새는 여기서 실시간으로.
   - paperWorld.go(i, N, { wide, instant }): 장 i 의 자리로. wide 는 표지·구분처럼 풍경을 크게 보이는 장
   좌표: 블렌더 (x 좌우, y 깊이, z 위) → three (x, z, -y). 종이는 y 0(바탕)부터 카메라 쪽으로 0.5 씩 겹친다 */
import { WebGLRenderer, Scene, PerspectiveCamera, Mesh, BufferGeometry, BufferAttribute, ShaderMaterial, RepeatWrapping, LinearMipmapLinearFilter, DoubleSide, Group } from 'three';
import { bakedGeometry, picture } from '../../engine/baked3d.js';

(function () {
  const cv = document.getElementById('pp3d'), AS = window.PAPER_ASSETS;
  if (!cv) return;
  if (!AS || new URLSearchParams(location.search).has('flat')) { cv.style.display = 'none'; return; }
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); }
  catch (e) { console.warn('WebGL 없음 — 평면 배경', e); cv.style.display = 'none'; return; }
  const W = 1920, H = 1080, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  /* 풍경은 x 0~84. 카메라는 5 에서 74 까지, 한 장에 4.6 씩(장이 많으면 더 촘촘히). 내용 장은 높이 떠서 하늘(빈 종이)을 넓게, 넓은 장은 내려와 언덕을 크게 */
  const XA = 5, XB = 74, STEP = 4.6, DIST = 18.7, HIGH = 7.2, LOW = 5.6;
  R.setPixelRatio(1); R.setClearColor(0xF3EBDD, 1);
  let left = 2, ready = false; cv.style.opacity = 0; cv.style.transition = 'opacity .7s';
  const done = () => { if (--left) return; ready = true; cv.style.opacity = 1; if (window.deckHold) again(); };
  const scene = new Scene(), cam = new PerspectiveCamera(30, W / H, 1, 80), U = { uT: { value: 0 } };
  const fibre = picture(AS.fibre, done, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, generateMipmaps: true, minFilter: LinearMipmapLinearFilter });
  const paper = new Mesh(bakedGeometry(AS.paper), new ShaderMaterial({
    uniforms: { uL: { value: picture(AS.paper.l, done) }, uF: { value: fibre } },
    vertexShader: 'attribute vec3 aC; varying vec3 vC, vW; varying vec2 vU; void main(){ vC = aC; vU = uv; vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
    /* 종이 색 × 구운 빛 × 종이 결. 빛 그림은 가장 밝은 곳이 1 이 되게 담겨 있다 */
    fragmentShader: `uniform sampler2D uL, uF; varying vec3 vC, vW; varying vec2 vU;
      void main(){ vec3 l = texture2D(uL, vU).rgb; l = l * l; float f = texture2D(uF, vW.xy * .16 + vW.z * .37).r;
        l = min(l * 1.03, vec3(1.)); l = mix(vec3(.5, .47, .55), vec3(1.), l);      /* 그늘은 검지 않고 보랏빛으로 옅게: 종이 색이 탁해지지 않는다 */
        vec3 c = vC * l * (.955 + .09 * f); c = pow(c, vec3(1. / 2.2)); c += (fract(sin(dot(gl_FragCoord.xy, vec2(41.31, 289.13))) * 21341.71) - .5) / 255.; gl_FragColor = vec4(c, 1.); }`,
  }));
  paper.frustumCulled = false; scene.add(paper);
  /* 종이 새: 접은 날개 두 장. 카메라를 따라 화면 오른쪽 위를 천천히 맴돈다 */
  const birds = new Group(); scene.add(birds);
  for (let k = 0; k < 4; k++) {
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array([0, 0, 0, -.34, .05, .16, -.06, .0, -.1, 0, 0, 0, .34, .05, .16, .06, .0, -.1]), 3)); g.setAttribute('aW', new BufferAttribute(new Float32Array([0, 1, 0, 0, -1, 0]), 1));
    const m = new Mesh(g, new ShaderMaterial({ side: DoubleSide, uniforms: { uT: U.uT, uK: { value: k } },
      vertexShader: 'uniform float uT, uK; attribute float aW; varying float vS; void main(){ vec3 p = position; float a = sin(uT * 5.2 + uK * 1.7) * .55; p.y += abs(aW) * sin(a) * .26; p.x *= 1. - abs(aW) * (1. - cos(a)) * .35; vS = aW; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }',
      fragmentShader: 'varying float vS; void main(){ vec3 c = mix(vec3(.957, .66, .56), vec3(.985, .80, .72), step(0., vS)); gl_FragColor = vec4(pow(c, vec3(1. / 2.2)) , 1.); }' }));
    m.scale.setScalar(.8 - k * .08); birds.add(m);
  }
  let res = 0;
  function size() { const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = k; R.setSize(Math.round(W * k), Math.round(H * k), false); }
  addEventListener('deck-quality', () => { size(); if (window.deckHold) again(); }); addEventListener('deck-hold', () => again());

  const C = { x: XA, z: LOW, d: DIST }; let T = 0, now = -1, last = performance.now(), tw = null;
  function place() { cam.position.set(C.x, C.z, C.d); cam.lookAt(C.x, C.z, 0); cam.updateMatrixWorld(); }
  function paint() {
    if (!ready) return; size();
    if (window.deckLayer === 'key') { R.setClearColor(0, 1); R.clear(); R.setClearColor(0xF3EBDD, 1); return; }      /* 이 테마에는 따로 떼어 낼 구름 층이 없다 */
    U.uT.value = T;
    birds.children.forEach((m, k) => { const a = T * (.16 + k * .03) + k * 1.9; m.position.set(C.x + 4.6 + Math.cos(a) * (2.4 + k * .5) + k * .4, C.z + 2.6 + Math.sin(a * 1.3) * .7 + k * .22, 2.2 + k * .25); m.rotation.set(0, 0, Math.sin(a * 1.3) * .18); });
    R.render(scene, cam);
  }
  function render(t) { const dt = clamp((t - last) / 1000, 0, .05); last = t; T += RM ? dt * .2 : dt; if (!window.deckLayer) place(); if (!window.deckSkip) paint(); }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(t) { requestAnimationFrame(loop); if (document.hidden || window.deckHold) { last = t; return; } render(t); }
  const seat = (i, N, wide) => ({ x: N > 1 ? XA + Math.min(XB - XA, STEP * (N - 1)) * i / (N - 1) : (XA + XB) / 2, z: wide ? LOW : HIGH, d: DIST });
  window.paperWorld = {
    go(i, N, { wide, instant } = {}) {
      const to = seat(i, N, wide), far = now >= 0 && Math.abs(to.x - C.x) > STEP * 2.6; now = i;
      if (tw) { tw.kill(); tw = null; } if (window.gsap) gsap.killTweensOf(C);
      if (!window.gsap || instant || RM) { Object.assign(C, to); cv.style.opacity = ready ? 1 : 0; if (window.deckHold) again(); return; }
      /* 멀리 건너뛸 때는 휙 지나가지 않고 부드럽게 바뀐다 */
      if (far) { cv.style.transition = 'none'; tw = gsap.timeline().to(cv, { opacity: 0, duration: .4, ease: 'sine.inOut' }).add(() => Object.assign(C, to)).to(cv, { opacity: 1, duration: .7, ease: 'sine.inOut' }); return; }
      gsap.to(C, { ...to, duration: 2.2, ease: 'sine.inOut', overwrite: true });
    },
    /* 처음 열 때: 종이 풍경이 아래에서 올라온다 */
    rise(dur) { if (!window.gsap || RM) return null; const z = C.z; C.z = z + 7.5; return gsap.to(C, { z, duration: dur, ease: 'power3.out' }); },
    get at() { return { i: now, cam: [C.x, C.z, C.d], ready }; },
  };
  place(); requestAnimationFrame(loop);
})();
