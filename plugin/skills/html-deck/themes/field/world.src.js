/* 데이터 들판(3D) — three.js r170(MIT) 필요한 부분만 묶음: esbuild 로 world.bundle.js 생성
   npx esbuild themes/field/world.src.js --bundle --minify --format=iife --outfile=themes/field/world.bundle.js
   - 들판: 64×36 기둥이 물결처럼 오르내리고, 큰 기둥일수록 민트로 밝아짐(드물게 라임)
   - 씨앗: 빛 알갱이가 천천히 떠오름
   - 장 이동: 카메라가 들판을 따라 한 방향으로 이어서 돌아감(진행도 p=0→1)
   - 표지: 바닥에서 기둥이 솟아오름 · 마무리: 카메라가 물러나며 라임 기둥이 늘어남 */
import {
  WebGLRenderer, Scene, PerspectiveCamera, Color, Fog, Mesh, SphereGeometry, ShaderMaterial, BackSide,
  HemisphereLight, DirectionalLight, PointLight, BoxGeometry, MeshStandardMaterial, InstancedMesh, DynamicDrawUsage,
  Object3D, PlaneGeometry, BufferGeometry, BufferAttribute, Points, PointsMaterial, AdditiveBlending, Vector3,
  ACESFilmicToneMapping, SRGBColorSpace,
} from 'three';

(function () {
  const cv = document.getElementById('fd3d');
  if (!cv) return;
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: true }); }
  catch (e) { console.warn('WebGL 없음 — 평면 배경', e); return; }
  const W = 1920, H = 1080;
  R.setPixelRatio(1); R.setSize(W, H, false);
  R.toneMapping = ACESFilmicToneMapping; R.toneMappingExposure = 1; R.outputColorSpace = SRGBColorSpace;
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const scene = new Scene();
  const cam = new PerspectiveCamera(36, W / H, .5, 3000);
  const clamp = k => Math.max(0, Math.min(1, k));

  /* 하늘 돔 */
  const sky = new Mesh(new SphereGeometry(1400, 32, 16), new ShaderMaterial({
    side: BackSide, depthWrite: false,
    uniforms: { top: { value: new Color(0x020a07) }, mid: { value: new Color(0x0a2a1f) }, bot: { value: new Color(0x020a07) } },
    vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: 'uniform vec3 top,mid,bot; varying vec3 vP; void main(){ float h = normalize(vP).y; vec3 c = h > 0. ? mix(mid, top, pow(clamp(h*1.6,0.,1.), .7)) : mix(mid, bot, clamp(-h*5.,0.,1.)); gl_FragColor = vec4(c,1.); }',
  }));
  scene.add(sky);
  scene.fog = new Fog(0x04110c, 60, 330);

  const hemi = new HemisphereLight(0xe6fff2, 0x2f4a2c, .35); scene.add(hemi);
  const sun = new DirectionalLight(0xfff0d8, .8); sun.position.set(110, 160, 90); scene.add(sun);
  const rim = new PointLight(0x5ef2a8, 900, 400); rim.position.set(-60, 40, 60); scene.add(rim);

  /* 들판 */
  let seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const COLS = 64, ROWS = 36, SP = 3.4, NN = COLS * ROWS;
  const g = new BoxGeometry(2.7, 1, 2.7); g.translate(0, .5, 0);
  const cols = new InstancedMesh(g, new MeshStandardMaterial({ roughness: .5, metalness: .25 }), NN);
  cols.instanceMatrix.setUsage(DynamicDrawUsage);
  const cA = new Color(0x0b3325), cB = new Color(0x5ef2a8), cC = new Color(0xc8f26b), tc = new Color();
  for (let i = 0; i < NN; i++) cols.setColorAt(i, cA);
  scene.add(cols);
  const r2 = new Float32Array(NN); for (let i = 0; i < NN; i++) r2[i] = rnd();
  const floor = new Mesh(new PlaneGeometry(800, 800), new MeshStandardMaterial({ color: 0x03100b, roughness: 1 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -.01; scene.add(floor);
  const PN = 1400, pp = new Float32Array(PN * 3), pv = new Float32Array(PN);
  for (let i = 0; i < PN; i++) { pp[i * 3] = (rnd() - .5) * 240; pp[i * 3 + 1] = rnd() * 70; pp[i * 3 + 2] = (rnd() - .5) * 150; pv[i] = .6 + rnd() * 1.6; }
  const pg = new BufferGeometry(); pg.setAttribute('position', new BufferAttribute(pp, 3));
  const seedsM = new PointsMaterial({ color: 0x9dffcf, size: .55, transparent: true, opacity: .75, depthWrite: false, blending: AdditiveBlending });
  scene.add(new Points(pg, seedsM));

  const dm = new Object3D();
  /* 상태(트윈 대상): rise 기둥 키(0~1) · lime 라임 비율 · p 진행도 · kind 0=보통 1=표지 2=마무리 */
  const S = { rise: 0, lime: 0, p: 0, wide: 0 };
  let px = .5, py = .5, mx = 0, my = 0;
  function field(t, dt) {
    let i = 0;
    const lim = .985 - .05 * S.lime;
    for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++, i++) {
      const x = (c - COLS / 2) * SP, z = (r - ROWS / 2) * SP;
      const w = Math.sin(x * .07 + t * .5) * Math.cos(z * .09 - t * .35) + .6 * Math.sin((x + z) * .045 + t * .25);
      /* 솟아오름: 가운데에서 바깥으로 번지며 오름 */
      const d = Math.hypot(x, z) / 120, k = clamp(S.rise * 1.6 - d * .6);
      const h = .05 + k * (.35 + Math.max(0, w + 1.2) * 3.4 * (.55 + r2[i] * .9));
      dm.position.set(x, 0, z); dm.scale.set(1, h, 1); dm.updateMatrix(); cols.setMatrixAt(i, dm.matrix);
      const q = Math.min(1, h / 11);
      tc.copy(cA).lerp(cB, q * q); if (r2[i] > lim) tc.lerp(cC, .8); cols.setColorAt(i, tc);
    }
    cols.instanceMatrix.needsUpdate = true; cols.instanceColor.needsUpdate = true;
    for (let j = 0; j < PN; j++) { pp[j * 3 + 1] += pv[j] * dt * 1.2; pp[j * 3] += Math.sin(t * .3 + j) * dt * .3; if (pp[j * 3 + 1] > 70) pp[j * 3 + 1] = 0; }
    pg.attributes.position.needsUpdate = true;
  }
  const want = new Vector3(), wantT = new Vector3(), pos = new Vector3(), tgt = new Vector3();
  let off = .12;
  function aim() {
    /* 원안 그대로: 장마다 (i%7)·(i%3)·(i%4) 로 카메라 자리가 바뀌고 천천히(.035) 따라감.
       표지는 높이 떠 있다가 기둥이 솟으며 내려오고, 마무리는 조금 물러남 */
    const i = Math.round(S.p * (NS - 1));
    const a = -.55 + (i % 7) * .16, r = 96 + (i % 3) * 10 + 40 * S.wide;
    wantT.set((i % 4 - 1.5) * 8, 2, -6);
    want.set(Math.sin(a) * r + (mx - .5) * 8, 30 + (i % 3) * 7 + 50 * (1 - S.rise) + 16 * S.wide - (my - .5) * 5, Math.cos(a) * r);
  }
  let NS = 16;
  let last = performance.now(), T = 0, raf = 0, still = false, paused = false;
  function render(now) {
    const dt = Math.min(.05, (now - last) / 1000); last = now; T += RM ? dt * .2 : dt;
    mx += (px - mx) * .04; my += (py - my) * .04;
    field(T, dt); aim();
    pos.lerp(want, .035); tgt.lerp(wantT, .035);
    cam.position.copy(pos); cam.lookAt(tgt);
    cam.setViewOffset(W, H, -W * off, 0, W, H);
    sky.position.copy(cam.position);
    R.render(scene, cam);
  }
  /* 느린 PC: 처음 몇 초의 평균 프레임이 길면 해상도를 절반으로 */
  let fc = 0, ft = 0, low = false;
  function loop(now) {
    raf = requestAnimationFrame(loop);
    if (document.hidden || paused || window.deckHold) { last = now; return; }
    const d = now - last; render(now);
    if (!low && fc < 90) { fc++; ft += d; if (fc === 90 && ft / fc > 40) { low = true; R.setSize(W / 2, H / 2, false); } }
  }
  function snap() { aim(); pos.copy(want); tgt.copy(wantT); }
  let tw = null;
  window.fieldWorld = {
    /* p 진행도 0~1, kind 'cover'|'ending'|'', instant 바로 */
    go(p, kind, instant, n) {
      if (n) NS = n;
      const to = { p, lime: kind === 'ending' ? 1 : 0, wide: kind === 'ending' ? 1 : 0 };
      off = kind === 'cover' || kind === 'ending' ? .17 : .12;
      if (tw) tw.kill && tw.kill();
      if (instant || !window.gsap) { Object.assign(S, to); if (S.rise < 1) S.rise = 1; snap(); if (still) render(performance.now()); return; }
      tw = gsap.to(S, Object.assign({ duration: 2, ease: 'power2.inOut', overwrite: true }, to));
    },
    /* 기관 소개(3D 건물) 장처럼 자기 3D 를 그리는 장에서는 쉼 */
    pause(on) { paused = !!on;
    },
    /* 처음 열 때: 바닥에서 솟아오름 */
    intro(dur) { S.rise = 0; snap(); if (window.gsap) gsap.to(S, { rise: 1, duration: dur || 2.6, ease: 'power3.out' }); else S.rise = 1; },
    pointer(x, y) { px = x; py = y; },
    still() { still = true; cancelAnimationFrame(raf); S.rise = 1; snap(); render(performance.now()); },
  };
  S.rise = 1; snap();
  raf = requestAnimationFrame(loop);
})();
