/* 종이 조형 — 색종이를 겹겹이 오려 세운 풍경(들판 → 마을 → 바다). 발표가 나아갈수록 앞쪽 풍경이 종이 뒤에서 솟아오르고 하루가 아침에서 저녁으로 간다. three.js r170(MIT), 묶는 법: scripts/build_three.sh
   세 도구가 나눠 만든다: 종이의 모양과 겹 사이의 부드러운 그늘은 블렌더(tools/paper/relief.py), 종이 결과 잡티 지우기는 C++(tools/paper/fibre.cpp · tools/stage/air.cpp),
   여기서는 실시간으로: 장마다 다른 카메라 구도(SHOTS), 아직 가지 않은 쪽 종이가 가라앉아 있다가 솟는 움직임, 하루의 빛, 종이 결 입히기, 날아가는 종이 새.
   - paperWorld.go(i, N, { wide, instant }): 장 i 의 장면으로. wide 는 표지·구분처럼 풍경을 크게 보이는 장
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
  /* 풍경은 x 0~84. 카메라는 5 에서 74 까지, 한 장에 4.6 씩(장이 많으면 더 촘촘히) */
  const XA = 5, XB = 74, STEP = 4.6;
  /* 장마다 다른 구도. a 비껴 보는 각(겹친 종이의 깊이가 드러난다) · r 거리 · y 눈높이 · up 올려다보는 정도(하늘이 넓어진다)
     차례로: 정면 → 왼쪽에서 비껴 → 낮게 가까이 → 높이 멀리 → 오른쪽에서 비껴 → 왼쪽 낮게 가까이 */
  const SHOTS = [{ a: 0, r: 18.7, y: 5.6, up: 0 }, { a: -17, r: 17, y: 6.4, up: .5 }, { a: 12, r: 12.5, y: 4.3, up: .2 }, { a: -6, r: 23, y: 7.4, up: 0 }, { a: 21, r: 16, y: 6, up: .6 }, { a: -23, r: 13.5, y: 4.7, up: .3 }],
    LAST = { a: -10, r: 27, y: 6.6, up: 0 };      // 마지막 장: 저녁빛의 풍경을 넓게
  R.setPixelRatio(1); R.setClearColor(0xF3EBDD, 1);
  let left = 2, ready = false; cv.style.opacity = 0; cv.style.transition = 'opacity .7s';
  const done = () => { if (--left) return; ready = true; cv.style.opacity = 1; if (window.deckHold) again(); };
  const scene = new Scene(), cam = new PerspectiveCamera(30, W / H, 1, 120), U = { uT: { value: 0 }, uF: { value: null }, uL: { value: null }, uX: { value: 20 }, uD: { value: 0 } };
  const fibre = picture(AS.fibre, done, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, generateMipmaps: true, minFilter: LinearMipmapLinearFilter });
  U.uF.value = fibre; U.uL.value = picture(AS.paper.l, done);
  const DAY = 'vec3 day(float d){ return d < .5 ? mix(vec3(1., .95, .93), vec3(1.), d * 2.) : mix(vec3(1.), vec3(1., .88, .8), d * 2. - 1.); }';      // 아침의 옅은 분홍 → 한낮 → 저녁의 살구빛
  const paper = new Mesh(bakedGeometry(AS.paper), new ShaderMaterial({
    uniforms: U,
    /* uX 보다 오른쪽(아직 가지 않은 쪽)의 종이는 앞 겹일수록 깊이 가라앉아 있다가, 카메라가 다가가면 솟아 제자리에 선다. 바탕 종이(z 0)는 그대로 */
    vertexShader: `attribute vec3 aC; uniform float uX; varying vec3 vC, vW; varying vec2 vU;
      void main(){ vC = aC; vU = uv; vW = position; vec3 p = position; p.y -= smoothstep(uX - 5., uX + 6., p.x) * step(.2, p.z) * (1.2 + p.z * 2.4); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
    /* 종이 색 × 구운 빛 × 종이 결. 빛 그림은 가장 밝은 곳이 1 이 되게 담겨 있다 */
    fragmentShader: `uniform sampler2D uL, uF; uniform float uD; varying vec3 vC, vW; varying vec2 vU; ${DAY}
      void main(){ vec3 l = texture2D(uL, vU).rgb; l = l * l; float f = texture2D(uF, vW.xy * .16 + vW.z * .37).r;
        l = min(l * 1.03, vec3(1.)); l = mix(vec3(.5, .47, .55), vec3(1.), l);      /* 그늘은 검지 않고 보랏빛으로 옅게: 종이 색이 탁해지지 않는다 */
        vec3 c = vC * l * (.955 + .09 * f) * day(uD); c = pow(c, vec3(1. / 2.2)); c += (fract(sin(dot(gl_FragCoord.xy, vec2(41.31, 289.13))) * 21341.71) - .5) / 255.; gl_FragColor = vec4(c, 1.); }`,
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

  /* 장 i 의 장면: 어디를 어떤 구도로 보나, 풍경이 어디까지 솟았나(f), 하루가 얼마나 갔나(t) */
  function seat(i, N, wide) {
    const u = N > 1 ? i / (N - 1) : .5, last = N > 1 && i === N - 1, s = last ? LAST : SHOTS[i % SHOTS.length], x = Math.min(N > 1 ? XA + Math.min(XB - XA, STEP * (N - 1)) * u : (XA + XB) / 2, last ? 66 : XB);      // 마지막 넓은 구도에서 종이 끝이 보이지 않게
    return { x, a: s.a, r: s.r * (wide || last ? 1 : 1.08), z: s.y + (wide || last ? 0 : 1.5), up: s.up + (wide || last ? 0 : .5), f: x + 16, t: u };
  }
  const C = seat(0, 16, 1); let T = 0, now = -1, last = performance.now(), tw = null;
  const back = [0xF3, 0xEB, 0xDD].map(v => Math.pow(v / 255, 2.2)), dayOf = d => d < .5 ? [1, .95 + .1 * d, .93 + .14 * d] : [1, 1 - .24 * (d - .5), 1 - .4 * (d - .5)];
  function place() { const a = C.a * Math.PI / 180; cam.position.set(C.x + Math.sin(a) * C.r, C.z, Math.cos(a) * C.r); cam.lookAt(C.x, C.z + C.up, 0); cam.updateMatrixWorld(); }
  function paint() {
    if (!ready) return; size();
    if (window.deckLayer === 'key') { R.setClearColor(0, 1); R.clear(); return; }      /* 이 테마에는 따로 떼어 낼 구름 층이 없다 */
    U.uT.value = T; U.uX.value = C.f; U.uD.value = C.t; const k = dayOf(C.t); R.setClearColor((Math.round(Math.pow(back[0] * k[0], 1 / 2.2) * 255) << 16) | (Math.round(Math.pow(back[1] * k[1], 1 / 2.2) * 255) << 8) | Math.round(Math.pow(back[2] * k[2], 1 / 2.2) * 255), 1);
    birds.children.forEach((m, k) => { const a = T * (.16 + k * .03) + k * 1.9; m.position.set(C.x + 4.6 + Math.cos(a) * (2.4 + k * .5) + k * .4, C.z + 2.6 + Math.sin(a * 1.3) * .7 + k * .22, 2.2 + k * .25); m.rotation.set(0, 0, Math.sin(a * 1.3) * .18); });
    R.render(scene, cam);
  }
  function render(t) { const dt = clamp((t - last) / 1000, 0, .05); last = t; T += RM ? dt * .2 : dt; if (!window.deckLayer) place(); if (!window.deckSkip) paint(); }
  window.deckDraw = paint;
  function again() { last = performance.now(); render(last); }
  function loop(t) { requestAnimationFrame(loop); if (document.hidden || window.deckHold) { last = t; return; } render(t); }
  window.paperWorld = {
    go(i, N, { wide, instant } = {}) {
      const to = seat(i, N, wide), far = now >= 0 && Math.abs(to.x - C.x) > STEP * 2.6 && !(N > 1 && i === N - 1); now = i;
      if (tw) { tw.kill(); tw = null; } if (window.gsap) gsap.killTweensOf(C);
      if (!window.gsap || instant || RM) { Object.assign(C, to); cv.style.opacity = ready ? 1 : 0; if (window.deckHold) again(); return; }
      /* 멀리 건너뛸 때는 휙 지나가지 않고 부드럽게 바뀐다 */
      if (far) { cv.style.transition = 'none'; tw = gsap.timeline().to(cv, { opacity: 0, duration: .4, ease: 'sine.inOut' }).add(() => Object.assign(C, to)).to(cv, { opacity: 1, duration: .7, ease: 'sine.inOut' }); return; }
      /* 카메라가 새 구도로 옮겨 가고, 도착할 즈음 앞쪽 풍경이 솟아오른다 */
      const { f, ...view } = to;
      gsap.to(C, { ...view, duration: 2.3, ease: 'sine.inOut', overwrite: true }); gsap.to(C, { f, duration: f < C.f ? 1 : 2.2, ease: 'power2.out', delay: f < C.f ? 0 : .8 });
    },
    /* 처음 열 때: 종이 풍경이 아래에서 올라온다 */
    rise(dur) { if (!window.gsap || RM) return null; const z = C.z, f = C.f; C.z = z + 7.5; C.f = C.x - 14; gsap.to(C, { f, duration: dur * 1.3, ease: 'power2.out', delay: .5 }); return gsap.to(C, { z, duration: dur, ease: 'power3.out' }); },
    get at() { return { i: now, cam: [C.x, C.a, C.r, C.z], risen: C.f, day: C.t, ready }; },
  };
  place(); requestAnimationFrame(loop);
})();
