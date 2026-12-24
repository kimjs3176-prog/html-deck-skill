/* 기관 소개(org) — 3D 건물 시공 인트로. three.js r170(MIT) 필요한 부분만 묶음:
   묶는 법: scripts/build_three.sh (three 는 vendor/three.bundle.js 를 같이 씀)
   - 건물 사진을 보고 고른 값(building:)으로 본관·옆 동·지붕·간판·조경을 만든다(원안: 사진을 보고 3D로 모델링)
   - 진행도 p(0→1)로 기초 → 골조 → 슬래브 → 외피 → 지붕 → 간판·조경 순서로 지어지고, 카메라가 한 바퀴 돈다
   - 다 지은 뒤에는 천천히 공중에서 돌고, 드래그하면 360° 항공 시점을 바꿀 수 있다(좌우 회전 · 위아래 높이)
   - ORG3D.set(fig, p) 한 함수로 그려서 되감기·바로 완성·인쇄가 어긋나지 않는다 */
import {
  WebGLRenderer, Scene, PerspectiveCamera, Color, Fog, Mesh, SphereGeometry, ShaderMaterial, BackSide,
  HemisphereLight, DirectionalLight, BoxGeometry, MeshStandardMaterial, MeshBasicMaterial, Group, PlaneGeometry,
  BufferGeometry, Vector3, Line, LineBasicMaterial, LineSegments, EdgesGeometry, GridHelper, CylinderGeometry,
  ConeGeometry, IcosahedronGeometry, RingGeometry, CircleGeometry, CanvasTexture, InstancedMesh, Object3D,
  PCFSoftShadowMap, ACESFilmicToneMapping, SRGBColorSpace,
} from 'three';

const W = 1920, H = 1080, TOTAL = 14.8;
/* 단계 경계(초): 기초 · 골조 · 슬래브 · 외피 · 지붕 · 간판·조경 */
export const PH = [0, 1.4, 3.6, 5.4, 8.6, 10.2, TOTAL];
const ease = k => 1 - Math.pow(1 - k, 3), easeIO = k => -(Math.cos(Math.PI * k) - 1) / 2;
const clamp = k => Math.max(0, Math.min(1, k));
const num = (v, d, a, b) => { v = +v; return isFinite(v) ? Math.max(a, Math.min(b, v)) : d; };
const col = (v, d) => (typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v)) ? v : d;

function make(fig, spec) {
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H; cv.className = 'b3d';
  fig.prepend(cv);
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: true }); }
  catch (e) { cv.remove(); return null; }
  R.setPixelRatio(1);
  const size = () => { const k = window.deckQ ? .6 : 1; R.setSize(W * k, H * k, false); };
  size(); addEventListener('deck-quality', () => { size(); render(); });
  R.shadowMap.enabled = true; R.shadowMap.type = PCFSoftShadowMap;
  R.toneMapping = ACESFilmicToneMapping; R.outputColorSpace = SRGBColorSpace;

  const B = spec || {};
  const FL = Math.round(num(B.floors, 4, 1, 10)), BW = num(B.width, 80, 30, 140), BD = num(B.depth, 20, 10, 40);
  const GL = num(B.glass, .65, 0, 1), FH = 4.2, HH = FH * FL, X0 = -BW / 2, X1 = BW / 2, Z0 = -BD / 2, Z1 = BD / 2;
  const style = ['float', 'flat', 'gable'].includes(B.roof_style) ? B.roof_style : 'float';
  const ROOFY = style === 'float' ? HH + 4 : HH + .6;
  const sc = BW / 80;

  const scene = new Scene();
  const cam = new PerspectiveCamera(36, W / H, .5, 3000);
  const sky = new Mesh(new SphereGeometry(1400, 32, 16), new ShaderMaterial({
    side: BackSide, depthWrite: false,
    uniforms: { top: { value: new Color(col(B.sky_top, '#0d3b2f')) }, mid: { value: new Color(col(B.sky, '#8cc3a8')) }, bot: { value: new Color('#2c4a33') } },
    vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: 'uniform vec3 top,mid,bot; varying vec3 vP; void main(){ float h = normalize(vP).y; vec3 c = h > 0. ? mix(mid, top, pow(clamp(h*1.6,0.,1.), .7)) : mix(mid, bot, clamp(-h*5.,0.,1.)); gl_FragColor = vec4(c,1.); }',
  }));
  scene.add(sky);
  scene.fog = new Fog(col(B.sky, '#8cc3a8'), 260 * sc, 1100 * sc);
  scene.add(new HemisphereLight(0xe6fff2, 0x2f4a2c, 1.1));
  const sun = new DirectionalLight(0xfff0d8, 2.6);
  sun.position.set(110 * sc, 160, 90 * sc); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -170 * sc, right: 170 * sc, top: 170 * sc, bottom: -170 * sc, near: 10, far: 600 });
  sun.shadow.bias = -.0005; sun.shadow.normalBias = .4;
  scene.add(sun);

  const root = new Group(); scene.add(root);
  const M = (c, o = {}) => new MeshStandardMaterial(Object.assign({ color: c, roughness: .75, metalness: .05 }, o));
  const ac = col(B.accent, getComputedStyle(fig).getPropertyValue('--ac1').trim() || '#5ef2a8');
  const mat = {
    lawn: M(col(B.ground, '#5c8f46'), { roughness: 1 }), lawn2: M(0x6ea653, { roughness: 1 }),
    brick: M(0x9a5848, { roughness: .95 }), road: M(0x3a3f3e, { roughness: .95 }), line: M(0xe9c64a),
    steel: M(col(ac, '#9ff0cf'), { emissive: col(ac, '#1f7a58'), emissiveIntensity: .35, metalness: .5, roughness: .35 }),
    slab: M(0xc8cdc6, { roughness: .9 }),
    glass: M(col(B.glass_color, '#2f6fb4'), { metalness: .6, roughness: .12, emissive: 0x0a2440, emissiveIntensity: .35 }),
    glass2: M(new Color(col(B.glass_color, '#2f6fb4')).offsetHSL(0, 0, .06), { metalness: .6, roughness: .1, emissive: 0x0c2c50, emissiveIntensity: .35 }),
    wall: M(col(B.wall, '#ddd5c4'), { roughness: .85 }), wall2: M(new Color(col(B.wall, '#ddd5c4')).offsetHSL(0, 0, -.05), { roughness: .9 }),
    white: M(0xf3f4f0, { roughness: .45 }), roof: M(col(B.roof, '#c2582f'), { roughness: .7 }), roofU: M(0xe9e3d8),
    trunk: M(0x6b4b34), pine: M(0x24553c, { roughness: .9 }), pine2: M(0x2f6b47, { roughness: .9 }), leaf: M(0x6c9d4a, { roughness: .9 }),
    apt: M(0xe7e3da, { roughness: .9 }),
  };
  const lineMat = new LineBasicMaterial({ color: ac, transparent: true, opacity: .95 });
  function box(w, h, d, m, x, y, z, parent = root) {
    const g = new BoxGeometry(w, h, d); g.translate(0, h / 2, 0);
    const o = new Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; parent.add(o); return o;
  }
  const steps = [];
  const at = (o, t0, d, kind, extra = {}) => { steps.push(Object.assign({ o, t0, d, kind }, extra)); return o; };

  /* 지면 · 설계 격자 · 기초 윤곽선 */
  const ground = new Mesh(new PlaneGeometry(2400 * sc, 2400 * sc), mat.lawn); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; root.add(ground);
  const grid = new GridHelper(260 * sc, 52, ac, ac); grid.material.transparent = true; grid.material.opacity = 0; grid.position.set(20 * sc, .06, 10); root.add(grid);
  function outline(pts, y = .12) {
    const g = new BufferGeometry().setFromPoints(pts.map(p => new Vector3(p[0], y, p[1])));
    const l = new Line(g, lineMat); root.add(l); return l;
  }
  at(outline([[X0, Z0], [X1, Z0], [X1, Z1], [X0, Z1], [X0, Z0]]), 0, 1.3, 'draw', { n: 5 });
  at(box(BW + 2, .6, BD + 2, mat.slab, 0, 0, 0), .5, 1, 'rise');

  /* 골조: 철골 기둥 · 층별 보 */
  let ci = 0; const bay = BW / Math.max(4, Math.round(BW / 8));
  for (let x = X0; x <= X1 + .01; x += bay) for (const z of [Z0, 0, Z1]) { at(box(.7, HH, .7, mat.steel, x, .6, z), 1.4 + ci * (1.1 / ((BW / bay + 1) * 3)), .9, 'rise'); ci++; }
  for (let f = 1; f <= FL; f++) {
    const g = new EdgesGeometry(new BoxGeometry(BW, .01, BD)); g.translate(0, f * FH + .6, 0);
    const l = new LineSegments(g, lineMat); root.add(l); at(l, 2.6 + f * (.9 / FL), .6, 'draw', { n: g.attributes.position.count });
  }
  /* 슬래브 */
  for (let f = 1; f <= FL; f++) at(box(BW + .6, .45, BD + .6, mat.slab, 0, f * FH + .4, 0), 3.6 + f * (1.6 / FL), .7, 'slide', { y: f * FH + .4 });

  /* 외피: 왼쪽부터 유리 커튼월(glass 비율), 나머지는 벽 + 세로 창 */
  const gx = X0 + BW * GL, panes = [];
  for (let f = 0; f < FL; f++) for (let x = X0; x < gx - .01; x += 4) {
    const w = Math.min(4, gx - x) - .14;
    panes.push([box(w, FH - .25, .3, (Math.round(x / 4) + f) % 3 ? mat.glass : mat.glass2, x + w / 2 + .07, .6 + f * FH + .12, Z1 + .2), f, x]);
  }
  panes.push([box(BW, HH, .4, mat.wall2, 0, .6, Z0 - .2), 1, 0]);
  panes.push([box(.4, HH, BD, GL > .3 ? mat.glass : mat.wall, X0 - .2, .6, 0), 1, X0]);
  panes.forEach(([p, f, x]) => at(p, 5.4 + f * (1.6 / FL) + (x - X0) / BW * .8, .55, 'sx'));
  if (gx < X1 - 1) {
    const ww = X1 - gx;
    at(box(ww, HH, .7, mat.wall, gx + ww / 2, .6, Z1 + .35), 6.3, 1.1, 'rise');
    for (let x = gx + 3; x < X1 - 2; x += 5) for (let f = 0; f < FL; f++) at(box(2.4, FH - 1.2, .3, mat.glass, x, .6 + f * FH + .6, Z1 + .78), 7 + f * .1 + (x - gx) * .004, .4, 'sx');
  }
  if (B.tower !== false) at(box(5, HH + 1.5, BD * .6, mat.glass2, X1 + 2.5, .6, Z1 * .3), 6.8, 1, 'rise');
  if (B.fins !== false && GL > 0) {
    let fi = 0;
    for (let x = X0 + .4; x <= gx; x += 2.6) { at(box(.45, ROOFY - .6, 1.5, mat.white, x, .6, Z1 + 1.3), 7.2 + fi * .04, .9, 'rise'); fi++; }
  }
  /* 지붕 */
  const roof = new Group(); root.add(roof);
  if (style === 'gable') {
    const g = new ConeGeometry(Math.hypot(BW, BD) / 2 * 1.02, 7, 4, 1); g.rotateY(Math.PI / 4); g.scale(BW / Math.hypot(BW, BD) * 1.42, 1, BD / Math.hypot(BW, BD) * 1.42); g.translate(0, 3.5, 0);
    const m = new Mesh(g, mat.roof); m.castShadow = true; roof.add(m);
  } else {
    const k = style === 'float' ? 1 : 0;
    box(BW + 10 * k + 1, .55, BD + 8 * k + 1, mat.roof, 0, .45, 0, roof); box(BW + 9 * k + 1, .45, BD + 7 * k + 1, mat.roofU, 0, 0, 0, roof);
    if (k) for (let x = X0 + 4; x <= X1; x += 8) { box(.5, ROOFY - HH - .6, .5, mat.white, x, -(ROOFY - HH - .6), Z1 - .4, roof); box(.5, ROOFY - HH - .6, .5, mat.white, x, -(ROOFY - HH - .6), Z0 + .4, roof); }
  }
  roof.position.y = ROOFY; at(roof, 8.6, 1.6, 'drop', { y: ROOFY, from: ROOFY + 50 });

  /* 간판(기관 이름) */
  const KR = '"Pretendard", "Pretendard Variable", "Apple SD Gothic Neo", "Noto Sans KR", sans-serif';
  function signTex(parts, w = 2048, h = 256) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
    let x = 20; for (const [t, f, cl] of parts) { g.font = f; g.fillStyle = cl; g.textBaseline = 'middle'; g.fillText(t, x, h / 2 + 6); x += g.measureText(t).width + 34; }
    const tx = new CanvasTexture(c); tx.colorSpace = SRGBColorSpace; tx.anisotropy = 8; return tx;
  }
  const signs = [];
  function makeSign() {
    const parts = [];
    if (B.sign_mark) parts.push([String(B.sign_mark).slice(0, 8), `900 170px ${KR}`, col(B.sign_color, '#16a89c')]);
    if (B.sign) parts.push([String(B.sign).slice(0, 18), `800 150px ${KR}`, '#f4f6f2']);
    if (!parts.length) return;
    const sw = Math.min(BW * .45, 34);
    const m = new Mesh(new PlaneGeometry(sw, sw / 8), new MeshBasicMaterial({ map: signTex(parts), transparent: true }));
    m.position.set(X0 + BW * .42, HH + 2.25, Z1 + 2.2); root.add(m); signs.push(at(m, 10.2, .8, 'pop'));
  }
  (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(() => { makeSign(); apply(lastT); });

  /* 입구 · 퍼걸러 */
  at(box(14, 4.8, 6, mat.white, X0 + BW * .39, .6, Z1 + 3), 9.4, .8, 'rise');
  at(box(10, 3.6, .2, mat.glass2, X0 + BW * .39, .6, Z1 + 6.05), 9.6, .6, 'sx');
  let wing = null;
  const WG = B.wing && typeof B.wing === 'object' ? B.wing : null;
  const WW = WG ? num(WG.width, 60, 20, 120) : 0, WF = WG ? Math.round(num(WG.floors, 3, 1, 8)) : 0;
  if (B.canopy !== false) {
    const len = WG ? BW + 28 + WW * .4 : BW * .8;
    const perg = new Group(); perg.position.set(X0 - 8, 0, Z1 + 7); root.add(perg);
    const n = Math.round(len / 1.15);
    const slats = new InstancedMesh(new BoxGeometry(.22, .35, 5.2), mat.white, n); const dm = new Object3D();
    for (let i = 0; i < n; i++) { dm.position.set(i * 1.15, 5.6, 0); dm.updateMatrix(); slats.setMatrixAt(i, dm.matrix); }
    slats.castShadow = true; perg.add(slats);
    box(len, .45, .5, mat.white, len / 2, 5.2, -2.5, perg); box(len, .45, .5, mat.white, len / 2, 5.2, 2.5, perg);
    for (let x = 0; x <= len; x += 8) box(.5, 5.2, .5, mat.white, x, 0, 2.5, perg);
    at(perg, 9.8, 1.6, 'gx');
  }
  /* 옆 동 */
  if (WG) {
    const h = FH * WF * .78;
    wing = new Group(); wing.position.set(X1 + WW / 2 + 28, 0, Z1 + 8); wing.rotation.y = WG.side === 'left' ? .42 : -.42; root.add(wing);
    if (WG.side === 'left') wing.position.x = X0 - WW / 2 - 28;
    box(WW, h, 26, mat.wall, 0, 0, 0, wing);
    box(WW * .36, h * .8, .4, mat.glass, -WW * .28, 1.2, 13.1, wing);
    for (let f = 0; f < WF; f++) for (let x = -WW * .07; x < WW * .46; x += 3.4) box(2.4, 2.6, .3, mat.glass2, x, 1.6 + f * h / WF, 13.15, wing);
    box(WW + 2, .5, 28, mat.roof, 0, h + 1.6, 0, wing);
    at(wing, 9.6, 2, 'rise');
  }
  /* 포장 · 도로 · 광장 */
  const flat = (geo, m, x, z, y = .04) => { const o = new Mesh(geo, m); o.rotation.x = -Math.PI / 2; o.position.set(x, y, z); o.receiveShadow = true; root.add(o); return o; };
  at(flat(new PlaneGeometry(BW * 1.9, 10), mat.brick, 14 * sc, Z1 + 7, .05), 11, .8, 'gx');
  const RC = new Vector3(8 * sc, 0, Z1 + 46);
  if (B.plaza !== false) {
    at(flat(new RingGeometry(19, 28, 72), mat.road, RC.x, RC.z, .06), 11.2, 1, 'pop');
    at(flat(new CircleGeometry(19, 64), mat.lawn2, RC.x, RC.z, .07), 11.4, 1, 'pop');
    at(flat(new PlaneGeometry(12, 36), mat.road, RC.x, RC.z + 19, .055), 11.3, .8, 'pop');
  }
  at(flat(new PlaneGeometry(900 * sc, 15), mat.road, 0, RC.z + 36), 11, 1.2, 'gx');
  at(flat(new PlaneGeometry(900 * sc, .35), mat.line, 0, RC.z + 36, .08), 11.4, 1.2, 'gx');

  /* 나무 */
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  function tree(x, z, s, t0, pine) {
    const g = new Group(); g.position.set(x, 0, z); root.add(g);
    const tr = new Mesh(new CylinderGeometry(.25, .4, 4, 6), mat.trunk); tr.position.y = 2; tr.castShadow = true; g.add(tr);
    if (pine) for (let i = 0; i < 3; i++) { const c = new Mesh(new ConeGeometry(3 - i * .7, 3.6, 7), i % 2 ? mat.pine2 : mat.pine); c.position.y = 4.4 + i * 2.1; c.castShadow = true; g.add(c); }
    else { const c = new Mesh(new IcosahedronGeometry(3, 0), mat.leaf); c.position.y = 6; c.scale.set(1, 1.15, 1); c.castShadow = true; g.add(c); }
    g.scale.setScalar(.0001); at(g, t0, .9, 'grow', { s });
  }
  const NT = Math.round(num(B.trees, 50, 0, 120));
  for (let i = 0; i < NT; i++) {
    const k = i % 4;
    if (k === 0 && B.plaza !== false) { const a = (i / NT) * Math.PI * 8 + rnd() * .2, r = 32 + rnd() * 8; tree(RC.x + Math.cos(a) * r, RC.z + Math.sin(a) * r, .8 + rnd() * .5, 12.2 + i * .03, rnd() > .45); }
    else if (k === 1) tree(X0 - 20 + rnd() * (BW + 40), Z1 + 16 + rnd() * 5, .7 + rnd() * .5, 12.4 + i * .03, rnd() > .5);
    else if (k === 2) tree(X0 - 35 - rnd() * 40, -30 + rnd() * 90, .9 + rnd() * .5, 12.6 + i * .02, true);
    else tree(X0 + rnd() * (BW * 2), Z0 - 22 - rnd() * 30, .9 + rnd() * .4, 12.8 + i * .02, rnd() > .3);
  }
  seed = 3;
  for (let i = 0; i < 16; i++) box(16, 40 + rnd() * 30, 13, mat.apt, -260 + i * 34 + rnd() * 8, 0, -470 - rnd() * 80);

  let lastT = 0;
  function apply(t) {
    lastT = t;
    grid.material.opacity = t < 12 ? .3 * clamp(t / .8) : .3 * (1 - clamp((t - 12) / 1.6));
    for (const s of steps) {
      const k = clamp((t - s.t0) / s.d), e = ease(k), o = s.o; o.visible = k > 0; if (!o.visible) continue;
      switch (s.kind) {
        case 'rise': o.scale.y = Math.max(.001, e); break;
        case 'sx': case 'gx': o.scale.x = Math.max(.001, e); break;
        case 'pop': o.scale.setScalar(Math.max(.001, e)); break;
        case 'grow': o.scale.setScalar(Math.max(.001, e * s.s)); break;
        case 'slide': o.position.y = s.y - 5 * (1 - e); break;
        case 'drop': o.position.y = s.from + (s.y - s.from) * e; break;
        case 'draw': o.geometry.setDrawRange(0, Math.max(2, Math.floor(e * s.n))); break;
      }
    }
  }

  /* 카메라: 짓는 동안 한 바퀴(원안 그대로), 다 지으면 천천히 공중 회전. 드래그로 360° 항공 시점 */
  const tgt = new Vector3(), want = new Vector3(), wantT = new Vector3(), pos = new Vector3();
  const st = { t: 0, orbit: 0, yaw: 0, pitch: 0, drag: false, lastUser: -1e9 };
  const off = .17;
  function aim(dt) {
    const k = clamp(st.t / (TOTAL + .6));
    const a = -.55 + Math.PI * 2 * easeIO(k) + st.orbit + st.yaw;
    const r = (230 - 45 * easeIO(k)) * sc, h = Math.max(14, (105 - 50 * easeIO(k)) * sc + st.pitch);
    wantT.set(28 * sc, 6 + 3 * k, 18);
    want.set(wantT.x + Math.sin(a) * r, h, wantT.z + Math.cos(a) * r);
  }
  function snap() { aim(0); pos.copy(want); tgt.copy(wantT); }
  const tags = Array.from(fig.querySelectorAll('.otag'));
  const tagAt = [new Vector3(X0 + BW * .42, ROOFY + 6, Z1), wing ? new Vector3().setFromMatrixPosition(wing.matrixWorld) : null];
  const v3 = new Vector3();
  function place(done) {
    root.updateMatrixWorld();
    if (wing) tagAt[1] = new Vector3(0, FH * WF * .78 + 8, 6).applyMatrix4(wing.matrixWorld);
    tags.forEach((el, i) => {
      const p = tagAt[i]; if (!p) { el.style.display = 'none'; return; }
      v3.copy(p).project(cam);
      el.style.left = ((v3.x * .5 + .5 + off) * 100).toFixed(2) + '%'; el.style.top = ((-v3.y * .5 + .5) * 100).toFixed(2) + '%';
      el.style.display = done && v3.z < 1 ? 'block' : 'none';
    });
  }
  function render() {
    cam.position.copy(pos); cam.lookAt(tgt);
    cam.setViewOffset(W, H, -W * off, 0, W, H);
    sky.position.copy(cam.position);
    R.render(scene, cam);
    place(st.t >= TOTAL - .4);
  }
  /* 드래그: 좌우 = 회전(360°), 위아래 = 높이 */
  let px = 0, py = 0, moved = 0;
  fig.addEventListener('pointerdown', e => { st.drag = true; moved = 0; px = e.clientX; py = e.clientY; fig.setPointerCapture && fig.setPointerCapture(e.pointerId); fig.classList.add('grab'); });
  fig.addEventListener('pointermove', e => {
    if (!st.drag) return;
    const k = 1920 / (fig.closest('.slide').getBoundingClientRect().width || 1920);
    const dx = (e.clientX - px) * k, dy = (e.clientY - py) * k; px = e.clientX; py = e.clientY; moved += Math.abs(dx) + Math.abs(dy);
    st.yaw -= dx * .006; st.pitch = Math.max(-18 * sc, Math.min(170 * sc, st.pitch + dy * .25 * sc)); st.lastUser = performance.now();
  });
  const up = () => { st.drag = false; fig.classList.remove('grab'); };
  fig.addEventListener('pointerup', up); fig.addEventListener('pointercancel', up);
  fig.addEventListener('click', e => { if (moved > 6) { e.stopPropagation(); e.preventDefault(); } }, true);
  fig.addEventListener('click', e => e.stopPropagation());

  let last = performance.now();
  function loop(now) {
    requestAnimationFrame(loop);
    const S = fig.closest('.slide');
    if (document.hidden || !S || !S.classList.contains('on')) { last = now; return; }
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    if (st.t >= TOTAL && !st.drag && now - st.lastUser > 2500) st.orbit += dt * .045;
    aim(dt); pos.lerp(want, st.t >= TOTAL || st.drag ? .08 : .12); tgt.lerp(wantT, .12);
    render();
  }
  snap(); apply(0);
  requestAnimationFrame(loop);
  return {
    set(p) { st.t = clamp(p) * TOTAL; apply(st.t); if (p <= 0) { st.orbit = 0; st.yaw = 0; st.pitch = 0; snap(); } if (p >= 1) { aim(0); } render(); },
  };
}

window.ORG3D = {
  PH: PH.map(x => x / TOTAL),
  set(fig, p) {
    if (!fig._o3) {
      let spec = {};
      try { spec = JSON.parse(fig.dataset.building || '{}'); } catch (e) {}
      fig._o3 = make(fig, spec) || 'none';
    }
    if (fig._o3 === 'none') return false;
    fig._o3.set(p);
    return true;
  },
};
