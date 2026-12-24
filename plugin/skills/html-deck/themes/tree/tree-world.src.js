// 한 그루의 나무 — 씨앗 → 뿌리 → 새싹 → 줄기 → 세 가지 → 수관 → 새벽
// 모든 연출 값은 W.u(숫자 묶음)에 있고, 페이지의 GSAP 타임라인이 이 값을 움직인다. 여기서는 매 프레임 읽어 그리기만 한다.
// 묶는 법: scripts/build_three.sh (three 는 vendor/three.bundle.js 를 같이 씀)
import * as THREE from 'three';

const QS = new URLSearchParams(location.search);
const W = (window.W = { ok: false, u: {}, CAM: [], P3: {} });
Object.assign(W.u, {
  a: -110, r: 30, y: 3, ty: 5, pan: -8, sway: 1,                // 카메라(나선 궤도): 방위각·거리·높이·바라보는 높이·좌우 치우침
  lum: 0.5, sd: 0, sy: 14, rp: 0, shc: 0, shv: 0,               // 밝기 · 씨앗 · 물결 · 특허 낱장
  r1: 0, r2: 0, r3: 0, tk: 0, la: 0, lb: 0, lc: 0, kw: 0, fu: 0, // 자람: 뿌리 3층 · 줄기 · 가지 A/B/C · 수관 · 새순
  fa: 0, fb: 0, fc: 0, fk: 0, ff: 0,                            // 잎
  q1: 0, q2: 0, q3: 0, q4: 0, q5: 0,                            // 열매
  hit: 0, form: 0, ffd: 0, dawn: 0, sun: 0, rsv: 0, rsa: 0,     // 검색 · 새벽 · 내규 낱장
  bf: 0                                                         // 엔딩의 나비
});
// 장별 카메라 자리 (0부터). pan<0 이면 나무가 화면 오른쪽.
W.CAM = /*CAM*/[
  { a: -110, r: 30, y: 3, ty: 5, pan: -8 }
]/*CAM*/;
W.AZ_ROOT = -110;   // 땅속 단면을 보는 방위
W.AZ_SUN = 338;     // 마지막 장에서 해를 등지는 방위

function boot() {
  const canvas = document.getElementById('bg3d');
  if (!canvas || QS.has('flat')) { if (canvas) canvas.style.display = 'none'; return; }
  let soft = false;
  try {
    const t = document.createElement('canvas').getContext('webgl2');
    if (!t) throw new Error('no webgl2');
    const ex = t.getExtension('WEBGL_debug_renderer_info');
    const name = ex ? String(t.getParameter(ex.UNMASKED_RENDERER_WEBGL)) : '';
    soft = /swiftshader|llvmpipe|software|basic render/i.test(name);
  } catch (e) { canvas.style.display = 'none'; return; }

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: !soft, alpha: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  let scale = parseFloat(QS.get('res')) || (soft ? 0.5 : 1);
  const FOV = 40, TANH = Math.tan((FOV / 2) * Math.PI / 180);
  const scene = new THREE.Scene();
  const HIDE = (QS.get('hide') || '').split(',');
  const addS = (k, o) => { if (!HIDE.includes(k)) scene.add(o); return o; };
  const camera = new THREE.PerspectiveCamera(FOV, 16 / 9, 0.1, 700);
  const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
  function rng(a) { return function () { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  let rnd = rng(parseInt(QS.get('seed')) || 20261114);

  const P = { R1: 0, R2: 1, R3: 2, T: 3, A: 4, B: 5, C: 6, K: 7, F: 8 };
  const COL = ['#F2A45A', '#FFC56B', '#FFE3A3', '#DDF7B0', '#C8FF3D', '#3DE0FF', '#FF4D8D', '#F3F8D2', '#FFD27A'].map(c => new THREE.Color(c));
  const uG = { value: new Array(9).fill(0) }, uL = { value: new Array(9).fill(0) }, uQ = { value: new Array(5).fill(0) };
  const U = {
    uTime: { value: 0 }, uG, uL, uQ, uCol: { value: COL }, uPx: { value: scale }, uProj: { value: 1 }, uLum: { value: 1 },
    uHit: { value: 0 }, uForm: { value: 0 }, uFfd: { value: 0 }, uUnder: { value: 0 }, uDawn: { value: 0 }, uAge: { value: 1 },
    uSeed: { value: 0 }, uTip: { value: V3(0, 0, 0) }, uRight: { value: V3(1, 0, 0) }, uGlow: { value: new THREE.Color(0, 0, 0) }, uRip: { value: 0 },
    uLight: { value: V3(-0.4, 0.8, 0.3) }, uRim: { value: new THREE.Color(0.35, 0.5, 0.85) }, uFog: { value: new THREE.Color(0x070b14) }
  };
  const WIND = `vec3 wind(vec3 p,float f){return vec3(sin(uTime*.7+p.y*.21+p.z*.13)*.34,sin(uTime*.9+p.x*.17)*.08,cos(uTime*.55+p.y*.17+p.x*.11)*.28)*f;}`;
  const NOISE = `float h3(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
    float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
      return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),
                 mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}`;

  // ================= 나무 만들기 =================
  const RAD = 8;
  const G = { pos: [], cen: [], prv: [], t0: [], t1: [], part: [], flex: [], idx: [] };
  const LF = { pos: [], tgt: [], t: [], part: [], seed: [], hit: [], flex: [], shade: [], kind: [] };
  const PF = { pos: [], t: [], part: [], seed: [], flex: [] };
  let hdr = null;
  const begin = () => (hdr = { v0: G.t1.length, l0: LF.t.length, p0: PF.t.length, maxL: 0, sites: [], tips: [] });
  function end(h, forceMax) {
    const m = forceMax || h.maxL || 1;
    for (let i = h.v0; i < G.t1.length; i++) { G.t0[i] /= m; G.t1[i] /= m; }
    for (let i = h.l0; i < LF.t.length; i++) LF.t[i] = Math.min(LF.t[i] / m, 0.965);
    for (let i = h.p0; i < PF.t.length; i++) PF.t[i] = Math.min(PF.t[i] / m, 0.965);
    h.m = m; h.l1 = LF.t.length; return h;
  }
  function basis(d) { const up = Math.abs(d.y) < 0.95 ? V3(0, 1, 0) : V3(1, 0, 0); const u = V3().crossVectors(d, up).normalize(); return [u, V3().crossVectors(d, u).normalize()]; }
  function deviate(d, ang, az) { const [u, v] = basis(d); return d.clone().multiplyScalar(Math.cos(ang)).addScaledVector(u, Math.cos(az) * Math.sin(ang)).addScaledVector(v, Math.sin(az) * Math.sin(ang)).normalize(); }
  function addBranch(pts, rs, Ls, part, fls) {
    const base = G.pos.length / 3; let u = null;
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i], pv = pts[Math.max(0, i - 1)], nx = pts[Math.min(pts.length - 1, i + 1)];
      const tan = nx.clone().sub(pv).normalize();
      if (!u) u = basis(tan)[0]; else u = u.clone().addScaledVector(tan, -u.dot(tan)).normalize();
      const v = V3().crossVectors(tan, u).normalize();
      for (let k = 0; k < RAD; k++) {
        const ph = (k / RAD) * Math.PI * 2, cx = Math.cos(ph) * rs[i], sx = Math.sin(ph) * rs[i];
        G.pos.push(p.x + u.x * cx + v.x * sx, p.y + u.y * cx + v.y * sx, p.z + u.z * cx + v.z * sx);
        G.cen.push(p.x, p.y, p.z); G.prv.push(pv.x, pv.y, pv.z);
        G.t0.push(i ? Ls[i - 1] : Ls[0] - 0.35); G.t1.push(Ls[i]); G.part.push(part); G.flex.push(fls[i]);
      }
      if (i > 0) for (let k = 0; k < RAD; k++) {
        const a = base + (i - 1) * RAD + k, b = base + (i - 1) * RAD + ((k + 1) % RAD), c = base + i * RAD + k, d = base + i * RAD + ((k + 1) % RAD);
        G.idx.push(a, c, b, b, c, d);
      }
      if (hdr && Ls[i] > hdr.maxL) hdr.maxL = Ls[i];
    }
  }
  const flexOf = Lg => Math.pow(Math.min(Math.max((Lg - 8) / 26, 0), 1), 1.4) * 0.9;
  function twig(start, dir, len, rad, depth, maxD, part, L0, Lg, cf) {
    const N = depth === 0 ? 12 : depth <= 2 ? 6 : 4;
    const pts = [start.clone()], rs = [rad], Ls = [L0], fl = [cf.rigid ? 0 : flexOf(Lg)];
    let p = start.clone(); const d = dir.clone();
    const endRad = rad * (depth === maxD ? 0.2 : 0.6), wg = cf.wig * (depth === 0 ? 0.55 : 0.8);
    for (let i = 1; i <= N; i++) {
      d.x += (rnd() - 0.5) * wg; d.z += (rnd() - 0.5) * wg; d.y += (rnd() - 0.5) * wg * 0.5 + cf.up * (depth === 0 ? 0.5 : 1); d.normalize();
      const seg = len / N; p = p.clone().addScaledVector(d, seg);
      pts.push(p); rs.push(rad + (endRad - rad) * Math.pow(i / N, 0.8)); Ls.push(L0 + seg * i); fl.push(cf.rigid ? 0 : flexOf(Lg + seg * i));
    }
    addBranch(pts, rs, Ls, part, fl);
    if (depth >= cf.leafFrom) for (let i = 1; i <= N; i++) hdr.sites.push({ p: pts[i], L: Ls[i], fl: fl[i], w: depth - cf.leafFrom + 1 });
    if (depth === maxD) hdr.tips.push({ p: pts[N], L: Ls[N], fl: fl[N] });
    if (depth < maxD) {
      const n = cf.kids[depth];
      for (let k = 0; k < n; k++) {
        const at = k === 0 ? N : Math.max(2, Math.round(N * (0.4 + 0.55 * rnd())));
        const nd = deviate(d, cf.spread * (0.55 + 0.65 * rnd()) * (k === 0 ? 0.45 : 1), rnd() * Math.PI * 2);
        nd.y += cf.lift; nd.normalize();
        twig(pts[at], nd, len * cf.shrink * (0.85 + 0.3 * rnd()), rs[at] * 0.72, depth + 1, maxD, part, Ls[at], Lg + (Ls[at] - L0), cf);
      }
    }
    return { pts, Ls };
  }
  function leaves(h, part, count, spread, up, puffs) {
    const tw = h.sites.reduce((s, x) => s + x.w, 0);
    const pick = () => { let r = rnd() * tw; for (const x of h.sites) { r -= x.w; if (r <= 0) return x; } return h.sites[0]; };
    const cen = V3(); h.sites.forEach(s => cen.addScaledVector(s.p, s.w / tw)); h.cen = cen;
    let rad = 0; h.sites.forEach(s => { rad = Math.max(rad, s.p.distanceTo(cen)); }); h.rad = rad;
    for (let i = 0; i < count; i++) {
      const s = pick(), rr = spread * Math.pow(rnd(), 0.6), th = rnd() * 6.283, ph = Math.acos(2 * rnd() - 1);
      const nx = Math.sin(ph) * Math.cos(th), ny = Math.cos(ph), nz = Math.sin(ph) * Math.sin(th);
      const x = s.p.x + nx * rr, y = s.p.y + ny * rr * 0.72 + up, z = s.p.z + nz * rr;
      const oy = (y - cen.y) / Math.max(rad, 1), od = Math.hypot(x - cen.x, y - cen.y, z - cen.z) / Math.max(rad, 1);
      LF.pos.push(x, y, z); LF.tgt.push(x, y, z); LF.t.push(s.L + 0.2 + rnd() * 0.5); LF.part.push(part); LF.seed.push(rnd()); LF.hit.push(0); LF.flex.push(s.fl);
      LF.shade.push(Math.min(Math.max(0.42 + 0.3 * ny + 0.32 * oy + 0.22 * od, 0.22), 1)); LF.kind.push(0);
    }
    for (let i = 0; i < (puffs || 0); i++) { const s = pick(); PF.pos.push(s.p.x + (rnd() - 0.5) * 2, s.p.y + (rnd() - 0.5) * 1.6 + up, s.p.z + (rnd() - 0.5) * 2); PF.t.push(s.L + 0.4); PF.part.push(part); PF.seed.push(rnd()); PF.flex.push(s.fl); }
  }

  // --- 줄기 ---
  const TH = 16.5, trunk = { pts: [], Ls: [] };
  const trunkRad = y => 0.52 + 0.58 * (1 - y / TH) + 0.42 * Math.exp(-y * 0.7);
  const hT = begin();
  {
    let p = V3(0, -0.4, 0); const d = V3(0, 1, 0), N = 26, pts = [p.clone()], rs = [trunkRad(0)], Ls = [0], fl = [0];
    for (let i = 1; i <= N; i++) {
      d.x += (rnd() - 0.5) * 0.07; d.z += (rnd() - 0.5) * 0.07; d.y = 1; d.normalize();
      p = p.clone().addScaledVector(d, (TH + 0.4) / N); pts.push(p); const y = Math.max(p.y, 0);
      rs.push(trunkRad(y)); Ls.push(y); fl.push(Math.min(Math.max((y - 8) / 40, 0), 1) * 0.3);
    }
    addBranch(pts, rs, Ls, P.T, fl); trunk.pts = pts; trunk.Ls = Ls;
  }
  end(hT, TH);
  function trunkAt(y) { const ps = trunk.pts; for (let i = 1; i < ps.length; i++) if (ps[i].y >= y) { const a = ps[i - 1], b = ps[i], k = (y - a.y) / Math.max(b.y - a.y, 1e-4); return a.clone().lerp(b, Math.min(Math.max(k, 0), 1)); } return ps[ps.length - 1].clone(); }

  // --- 세 가지: 성과 1·2·3 (느티나무처럼 비스듬히 올라가 넓게 퍼진다) ---
  const limbCf = { wig: 0.2, up: 0.03, kids: [3, 3, 2, 2, 2], spread: 0.74, lift: 0.15, shrink: 0.69, leafFrom: 2 };
  const LIMB = [[P.A, 200, 6.3, 5000, 0.44, 12, 0.7], [P.B, 330, 9.3, 4200, 0.52, 11.4, 0.63], [P.C, 95, 12.1, 4200, 0.6, 10.8, 0.57]], limbAxis = {}, limbH = {};
  for (const [part, az, hgt, nLeaf, el, len, rad] of LIMB) {
    const h = begin(), a = (az * Math.PI) / 180;
    const dir = V3(Math.sin(a) * Math.cos(el), Math.sin(el), Math.cos(a) * Math.cos(el));
    limbAxis[part] = twig(trunkAt(hgt), dir, len, rad, 0, 5, part, 0, hgt, limbCf);
    leaves(h, part, nLeaf, 1.75, 0.15, 150); end(h); limbH[part] = h;
    limbAxis[part].Ls = limbAxis[part].Ls.map(v => v / h.m);
  }
  // 검색에 걸리는 잎(성과 1)
  const hits = [];
  { const h = limbH[P.A]; for (let i = h.l0; i < h.l1; i++) if ((i - h.l0) % 34 === 7) { LF.hit[i] = 1; hits.push(i); } }

  // --- 수관 ---
  const hK = begin();
  {
    const top = trunk.pts[trunk.pts.length - 1], cf = { wig: 0.2, up: 0.02, kids: [3, 3, 2, 2], spread: 0.78, lift: 0.1, shrink: 0.7, leafFrom: 1 };
    for (let k = 0; k < 5; k++) { const a = (k / 5) * 6.283 + 0.9, el = k === 0 ? 1.45 : 0.72 + rnd() * 0.3; twig(top, V3(Math.sin(a) * Math.cos(el), Math.sin(el), Math.cos(a) * Math.cos(el)), k === 0 ? 7.4 : 8.2, 0.4, 0, 4, P.K, 0, TH, cf); }
    leaves(hK, P.K, 6500, 1.8, 0.15, 190);
  }
  end(hK);
  // --- 새순(앞으로) ---
  const hF = begin();
  {
    const tops = hK.tips.slice().sort((a, b) => b.p.y - a.p.y).filter((t, i, arr) => arr.slice(0, i).every(o => o.p.distanceTo(t.p) > 4.2)).slice(0, 3);
    const cf = { wig: 0.1, up: 0.2, kids: [], spread: 0, lift: 0, shrink: 1, leafFrom: 0 };
    tops.forEach((t, i) => twig(t.p, V3((rnd() - 0.5) * 0.3, 1, (rnd() - 0.5) * 0.3).normalize(), 3 + i * 0.5, 0.15, 0, 0, P.F, 0, 30, cf));
    leaves(hF, P.F, 460, 1.55, 0.1, 30);
    W.P3.F = tops.map(t => [t.p.x, t.p.y + 3, t.p.z]);
  }
  end(hF);

  // --- 뿌리: 지층 3개(단면에서 좌우로 퍼진다) ---
  const camR = (W.AZ_ROOT * Math.PI) / 180, RX = V3(Math.cos(camR), 0, -Math.sin(camR)), RZ = V3(Math.sin(camR), 0, Math.cos(camR));
  {
    const tap = [V3(0, -0.3, 0)]; const d = V3(0, -1, 0);
    for (let i = 1; i <= 12; i++) { d.x += (rnd() - 0.5) * 0.12; d.z += (rnd() - 0.5) * 0.12; d.y = -1; d.normalize(); tap.push(tap[i - 1].clone().addScaledVector(d, 1.22)); }
    const cf = { wig: 0.34, up: -0.05, kids: [3, 2], spread: 0.6, lift: -0.08, shrink: 0.62, leafFrom: 1, rigid: true };
    [P.R1, P.R2, P.R3].forEach((part, s) => {
      const h = begin(), i0 = s * 4, pts = tap.slice(i0, i0 + 5);
      addBranch(pts, pts.map((_, i) => 0.56 - (i0 + i) * 0.032), pts.map((_, i) => i * 1.22), part, pts.map(() => 0));
      let side = s % 2 ? 1 : -1;
      for (let k = 0; k < 4; k++) {
        const o = pts[1 + (k % 4)], az = (rnd() - 0.5) * 0.9, el = 0.2 + rnd() * 0.3;
        const dir = RX.clone().multiplyScalar(side * Math.cos(az)).addScaledVector(RZ, Math.sin(az) * 0.6).multiplyScalar(Math.cos(el)); dir.y = -Math.sin(el); dir.normalize();
        twig(o, dir, 6.2 - s * 0.6 + rnd() * 1.2, 0.24, 0, 2, part, (1 + (k % 4)) * 1.22 * 0.5, 0, cf); side = -side;
      }
      leaves(h, part, 300, 0.4, 0, 0); end(h);
    });
  }
  // --- 새싹 떡잎 두 장(줄기 끝을 따라다닌다) ---
  for (let i = 0; i < 90; i++) { const th = rnd() * 6.283, ph = Math.acos(2 * rnd() - 1), r = Math.pow(rnd(), 0.5); LF.pos.push(Math.sin(ph) * Math.cos(th) * r, Math.cos(ph) * r * 0.8 + 0.35, Math.sin(ph) * Math.sin(th) * r); LF.tgt.push(0, 0, 0); LF.t.push(0); LF.part.push(P.T); LF.seed.push(rnd()); LF.hit.push(0); LF.flex.push(0); LF.shade.push(0.45 + 0.55 * rnd()); LF.kind.push(2); }
  for (const s of [-1, 1]) { LF.pos.push(s, 0, 0); LF.tgt.push(0, 0, 0); LF.t.push(0); LF.part.push(P.T); LF.seed.push(0.5); LF.hit.push(0); LF.flex.push(0); LF.shade.push(1); LF.kind.push(1); }

  for (const [k, h] of [['A', limbH[P.A]], ['B', limbH[P.B]], ['C', limbH[P.C]], ['K', hK]]) W.P3[k] = [h.cen.x, h.cen.y, h.cen.z, h.rad];

  // ---- 목재 ----
  const wg = new THREE.BufferGeometry();
  wg.setAttribute('position', new THREE.Float32BufferAttribute(G.pos, 3));
  wg.setAttribute('aCen', new THREE.Float32BufferAttribute(G.cen, 3));
  wg.setAttribute('aPrv', new THREE.Float32BufferAttribute(G.prv, 3));
  wg.setAttribute('aT0', new THREE.Float32BufferAttribute(G.t0, 1));
  wg.setAttribute('aT1', new THREE.Float32BufferAttribute(G.t1, 1));
  wg.setAttribute('aPart', new THREE.Float32BufferAttribute(G.part, 1));
  wg.setAttribute('aFlex', new THREE.Float32BufferAttribute(G.flex, 1));
  wg.setIndex(G.idx);
  const wood = new THREE.Mesh(wg, new THREE.ShaderMaterial({
    uniforms: U, side: THREE.DoubleSide,
    vertexShader: `uniform float uG[9];uniform float uL[9];uniform float uTime;uniform float uAge;attribute vec3 aCen;attribute vec3 aPrv;attribute float aT0;attribute float aT1;attribute float aPart;attribute float aFlex;
      varying vec3 vN;varying vec3 vW;varying vec3 vO;varying float vT;varying float vP;varying float vVis;varying float vFront;varying float vBl;${WIND}
      void main(){int pi=int(aPart+.5);float g=uG[pi];
        float vis=clamp((g-aT0)/max(aT1-aT0,1e-4),0.,1.)*smoothstep(0.,.012,g);
        float thick=mix(.4,1.,max(clamp((g-aT1)/.3,0.,1.),smoothstep(.85,1.,g)));
        if(pi==3)thick=mix(.6,1.,clamp((g-aT1)/.14,0.,1.));if(pi>2)thick*=uAge;
        vec3 c=mix(aPrv,aCen,vis);vec3 n=position-aCen;vec3 p=c+n*vis*thick+wind(c,aFlex);
        vN=n;vW=p;vO=position;vT=aT1;vP=aPart;vVis=vis;vBl=uL[pi];vFront=(1.-smoothstep(0.,.1,g-aT1))*(1.-step(.995,g));
        gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
    fragmentShader: `uniform vec3 uCol[9];uniform float uTime;uniform vec3 uLight;uniform vec3 uRim;uniform vec3 uFog;uniform float uLum;uniform float uDawn;
      varying vec3 vN;varying vec3 vW;varying vec3 vO;varying float vT;varying float vP;varying float vVis;varying float vFront;varying float vBl;${NOISE}
      void main(){if(vVis<.002)discard;vec3 N=normalize(vN+1e-5);vec3 V=normalize(cameraPosition-vW);
        float bk=n3(vec3(vO.x*3.2,vO.y*.55,vO.z*3.2))*.6+n3(vec3(vO.x*9.,vO.y*1.6,vO.z*9.))*.4;
        float ndl=max(dot(N,normalize(uLight)),0.);float rim=pow(1.-max(dot(N,V),0.),2.2);
        int pi=int(vP+.5);vec3 gc=uCol[pi];bool root=pi<3;
        vec3 lit=mix(vec3(.11,.135,.15),vec3(.42,.27,.17),uDawn);
        vec3 bark=mix(vec3(.018,.024,.032),lit,ndl*(.55+.45*bk))*(.72+.5*bk);
        float pulse=pow(max(0.,sin(vT*15.-uTime*1.5)),10.);
        vec3 col=bark+uRim*rim*(.42+.3*bk)+gc*(.04+.16*rim+.07*vBl+(root?.9:.45)*pulse*(.25+.75*vT)+(root?.2:0.))*(1.-.55*uDawn)+gc*vFront*1.15;
        float d=length(cameraPosition-vW);col=mix(col,uFog,1.-exp(-d*.0058));
        gl_FragColor=vec4(col*uLum,1.);}`
  }));
  wood.frustumCulled = false; addS('wood', wood);

  // ---- 잎 ----
  const lg = new THREE.BufferGeometry();
  lg.setAttribute('position', new THREE.Float32BufferAttribute(LF.pos, 3));
  const tgtAttr = new THREE.Float32BufferAttribute(LF.tgt, 3); lg.setAttribute('aTgt', tgtAttr);
  lg.setAttribute('aT', new THREE.Float32BufferAttribute(LF.t, 1));
  lg.setAttribute('aPart', new THREE.Float32BufferAttribute(LF.part, 1));
  lg.setAttribute('aSeed', new THREE.Float32BufferAttribute(LF.seed, 1));
  lg.setAttribute('aHit', new THREE.Float32BufferAttribute(LF.hit, 1));
  lg.setAttribute('aFlex', new THREE.Float32BufferAttribute(LF.flex, 1));
  lg.setAttribute('aShade', new THREE.Float32BufferAttribute(LF.shade, 1));
  lg.setAttribute('aKind', new THREE.Float32BufferAttribute(LF.kind, 1));
  const PRE = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor };
  const leafMat = new THREE.ShaderMaterial({
    uniforms: U, ...PRE,
    vertexShader: `uniform float uG[9];uniform float uL[9];uniform vec3 uCol[9];uniform float uTime;uniform float uHit;uniform float uForm;uniform float uFfd;uniform float uPx;uniform float uProj;uniform float uLum;uniform float uDawn;uniform vec3 uTip;uniform vec3 uRight;
      attribute vec3 aTgt;attribute float aT;attribute float aPart;attribute float aSeed;attribute float aHit;attribute float aFlex;attribute float aShade;attribute float aKind;
      varying vec3 vC;varying float vA;varying float vRot;varying float vOcc;varying float vK;varying float vH;${WIND}
      void main(){int pi=int(aPart+.5);float g=uG[pi];
        float bl=smoothstep(aSeed*.72,aSeed*.72+.28,uL[pi])*smoothstep(aT,aT+.035,g);
        vec3 p=position+wind(position,aFlex)+vec3(sin(uTime*1.3+aSeed*50.),cos(uTime*1.1+aSeed*37.),sin(uTime*.9+aSeed*23.))*.05;
        float ws=(pi<3?.075:.17+.25*aSeed);float rot=aSeed*6.283;
        if(aKind>1.5){float k=smoothstep(.2,.36,g)*(1.-smoothstep(.9,1.,g));bl=k*smoothstep(aSeed*.7,aSeed*.7+.3,k);float sc=.7+1.5*g;
          p=uTip+position*sc+vec3(sin(uTime*1.1+aSeed*30.),0.,cos(uTime*.9+aSeed*20.))*.06;}
        else if(aKind>.5){bl=smoothstep(.04,.085,g)*(1.-smoothstep(.2,.34,g));float s=position.x;float sw=sin(uTime*1.4)*.04;
          p=uTip+uRight*s*(.62+sw)+vec3(0.,.3,0.);ws=1.55;rot=s*(.62+sw*1.5);}
        float hit=aHit*uHit;float fe=aHit*smoothstep(0.,1.,clamp(uForm*1.45-aSeed*.45,0.,1.));
        p=mix(p,aTgt,fe);vec4 mv=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;
        float tw=.7+.3*sin(uTime*(1.1+aSeed*2.2)+aSeed*40.);
        ws*=(1.+1.9*hit)*mix(1.,.36,fe)*(pi==8?1.2:1.)*(aKind>.5&&aKind<1.5?1.:(1.+.011*max(-mv.z,0.))*mix(1.,1.3,uDawn));vH=hit;
        gl_PointSize=clamp(bl*ws*uProj/max(-mv.z,.1),0.,(aKind>.5&&aKind<1.5?260.:54.)*uPx);
        vec3 night=mix(uCol[pi]*(.34+.66*aShade),vec3(1.),.06+.3*aSeed*aSeed*aShade);
        vec3 day=mix(vec3(.07,.15,.045),mix(vec3(.5,.66,.17),vec3(1.,.83,.42),aSeed*aSeed),aShade*aShade)*1.05;
        day=mix(day,uCol[pi]*(.5+.5*aShade),.18);if(pi==8)day=mix(day,vec3(.95,.92,.4)*(.6+.4*aShade),.7);
        vC=mix(night,day,uDawn*.92);vC=mix(vC,vec3(1.,.95,.7),hit*.85);if(aKind>.5&&aKind<1.5)vC=vec3(.78,1.,.3);
        vA=bl*mix(tw,1.,uDawn)*(1.-aHit*uFfd)*uLum*exp(-max(-mv.z,0.)*.0032);vRot=rot;vK=aKind>.5&&aKind<1.5?1.:0.;
        vOcc=mix(.42,.96,uDawn)*(1.-hit*.7);if(pi<3)vOcc=0.;}`,
    fragmentShader: `varying vec3 vC;varying float vA;varying float vRot;varying float vOcc;varying float vK;varying float vH;
      void main(){vec2 c=gl_PointCoord-.5;float cs=cos(vRot),sn=sin(vRot);c=vec2(c.x*cs-c.y*sn,c.x*sn+c.y*cs);
        float x=c.x*2.;float w=.5*(1.-pow(abs(x),1.7))*(vK>.5?.62:.56);float e=abs(c.y)-w;
        float dd=length(c)*2.;float gl=max(1.-dd,0.);float a=mix(1.-smoothstep(-.07,.0,e),gl*gl*1.5+smoothstep(.3,.1,dd),vH);if(a<.01)discard;
        float rib=1.-smoothstep(.0,.035,abs(c.y));float core=smoothstep(.5,0.,length(c)*2.);
        vec3 col=vC*(.8+.35*core+.25*rib*vK);float al=a*vA*.9;
        gl_FragColor=vec4(col*al,al*vOcc);}`
  });
  const leaf = new THREE.Points(lg, leafMat); leaf.frustumCulled = false; leaf.renderOrder = 3; addS('leaf', leaf);

  // ---- 잎 무리의 은은한 빛(부피감) ----
  {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(PF.pos, 3)); g.setAttribute('aT', new THREE.Float32BufferAttribute(PF.t, 1));
    g.setAttribute('aPart', new THREE.Float32BufferAttribute(PF.part, 1)); g.setAttribute('aSeed', new THREE.Float32BufferAttribute(PF.seed, 1)); g.setAttribute('aFlex', new THREE.Float32BufferAttribute(PF.flex, 1));
    const m = new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `uniform float uG[9];uniform float uL[9];uniform vec3 uCol[9];uniform float uTime;uniform float uPx;uniform float uProj;uniform float uLum;uniform float uDawn;
        attribute float aT;attribute float aPart;attribute float aSeed;attribute float aFlex;varying vec3 vC;varying float vA;${WIND}
        void main(){int pi=int(aPart+.5);float bl=smoothstep(aSeed*.6,aSeed*.6+.4,uL[pi])*smoothstep(aT,aT+.05,uG[pi]);
          vec3 p=position+wind(position,aFlex);vec4 mv=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;
          gl_PointSize=clamp((3.2+2.6*aSeed)*uProj/max(-mv.z,.1),0.,250.*uPx);
          vC=mix(uCol[pi],vec3(1.,.8,.5),uDawn*.8);vA=bl*uLum*(.05+.035*sin(uTime*.6+aSeed*30.))*mix(1.,.45,uDawn)*exp(-max(-mv.z,0.)*.004);}`,
      fragmentShader: `varying vec3 vC;varying float vA;void main(){float d=length(gl_PointCoord-.5)*2.;if(d>1.)discard;float a=1.-d;gl_FragColor=vec4(vC,a*a*vA);}`
    });
    const pf = new THREE.Points(g, m); pf.frustumCulled = false; pf.renderOrder = 2; addS('puff', pf); W._puff = pf;
  }

  // ---- 열매 ----
  const FR = { pos: [], grp: [], size: [], seed: [], flex: [] };
  function pickTips(h, n, minD, pref) { const out = []; const sc = t => t.p.x * t.p.x + t.p.z * t.p.z + t.p.y * 2 + (pref ? pref(t.p) : 0); const sorted = h.tips.slice().sort((a, b) => sc(b) - sc(a)); for (const t of sorted) { if (out.every(o => o.p.distanceTo(t.p) > minD)) out.push(t); if (out.length >= n) break; } return out; }
  function fruit(t, grp, size) { FR.pos.push(t.p.x, t.p.y - 0.5, t.p.z); FR.grp.push(grp); FR.size.push(size); FR.seed.push(rnd()); FR.flex.push(t.fl); return [t.p.x, t.p.y - 0.5, t.p.z]; }
  {
    const ta = pickTips(limbH[P.A], 10, 3.2); W.P3.q1 = fruit(ta[0], 0, 1.9); W.P3.q2 = fruit(ta[1], 1, 1.9); W.P3.q3 = ta.slice(2).map(t => fruit(t, 2, 1.05));
    W.P3.q4 = pickTips(limbH[P.B], 1, 3).map(t => fruit(t, 3, 2.1))[0]; W.P3.q5 = pickTips(limbH[P.C], 3, 4.2).map(t => fruit(t, 4, 1.7));
  }
  const fg = new THREE.BufferGeometry();
  fg.setAttribute('position', new THREE.Float32BufferAttribute(FR.pos, 3));
  fg.setAttribute('aGrp', new THREE.Float32BufferAttribute(FR.grp, 1));
  fg.setAttribute('aSize', new THREE.Float32BufferAttribute(FR.size, 1));
  fg.setAttribute('aSeed', new THREE.Float32BufferAttribute(FR.seed, 1));
  fg.setAttribute('aFlex', new THREE.Float32BufferAttribute(FR.flex, 1));
  const fruits = new THREE.Points(fg, new THREE.ShaderMaterial({
    uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `uniform float uQ[5];uniform float uTime;uniform float uPx;uniform float uProj;uniform float uLum;attribute float aGrp;attribute float aSize;attribute float aSeed;attribute float aFlex;varying float vA;varying float vG;${WIND}
      void main(){float q=uQ[int(aGrp+.5)];vec3 p=position+wind(position,aFlex);vec4 mv=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;
        gl_PointSize=clamp(q*aSize*(1.+.1*sin(uTime*2.+aSeed*30.))*uProj/max(-mv.z,.1),0.,170.*uPx);vA=min(q,1.)*uLum;vG=aGrp;}`,
    fragmentShader: `varying float vA;varying float vG;void main(){float d=length(gl_PointCoord-.5)*2.;if(d>1.)discard;
      float core=smoothstep(.36,.22,d);float ring=smoothstep(.06,0.,abs(d-.52))*.35;float glow=exp(-d*d*5.);vec3 warm=vG>2.5&&vG<3.5?vec3(.55,.93,1.):(vG>3.5?vec3(1.,.55,.74):vec3(1.,.8,.4));
      gl_FragColor=vec4(mix(warm,vec3(1.),core*.82),(core*.95+glow*.65+ring)*vA);}`
  }));
  fruits.frustumCulled = false; fruits.renderOrder = 4; scene.add(fruits);

  // ---- 땅: 밭고랑(동심원) · 나무 아래 빛 웅덩이 · 물결 ----
  const disc = new THREE.Mesh(new THREE.CircleGeometry(520, 96), new THREE.ShaderMaterial({
    uniforms: U,
    vertexShader: `varying vec3 vW;void main(){vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,
    fragmentShader: `uniform vec3 uFog;uniform float uDawn;uniform float uLum;uniform float uRip;uniform float uTime;uniform float uSeed;uniform vec3 uGlow;varying vec3 vW;
      void main(){float r=length(vW.xz);float d=length(cameraPosition-vW);
        float f=r*.5;float fw=fwidth(f);float ridge=.5+.5*cos(f*6.2832);float line=pow(ridge,5.)*(1.-smoothstep(.22,.55,fw));
        vec3 base=mix(vec3(.011,.017,.026),vec3(.085,.058,.05),uDawn);
        vec3 fur=mix(vec3(.07,.2,.21),vec3(.62,.36,.2),uDawn);
        vec3 col=base+fur*line*smoothstep(2.2,6.,r)*.36+fur*.05*ridge*(1.-smoothstep(.3,.9,fw));
        col+=uGlow*(exp(-r*r/700.)*.3+line*exp(-r*r/1500.)*.34);
        float rip=0.;for(int i=0;i<3;i++){float rr=uRip*150.-float(i)*9.;rip+=exp(-pow((r-rr)/2.6,2.))*step(0.,rr)*(1.-float(i)*.3);}
        rip*=step(.002,uRip)*(1.-smoothstep(.7,1.,uRip));
        col+=vec3(.78,1.,.3)*rip*(.3+.7*line);
        float ph=mod(uTime*5.,46.);col+=vec3(.78,1.,.3)*exp(-pow((r-ph)/1.5,2.))*(1.-ph/46.)*uSeed*(.1+.45*line);
        col=mix(col,uFog,1.-exp(-d*.0072));gl_FragColor=vec4(col*uLum,1.);}`
  }));
  disc.rotation.x = -Math.PI / 2; disc.position.y = -0.16; addS('ground', disc);

  // ---- 땅속 흙 알갱이 · 반딧불 ----
  {
    const pos = [], sd = [];
    for (let i = 0; i < 1500; i++) { pos.push((rnd() - 0.5) * 90, -0.6 - rnd() * 22, (rnd() - 0.5) * 60); sd.push(rnd()); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('aSeed', new THREE.Float32BufferAttribute(sd, 1));
    const p = new THREE.Points(g, new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `uniform float uTime;uniform float uPx;uniform float uProj;uniform float uUnder;attribute float aSeed;varying float vA;void main(){vec3 p=position;p.y+=sin(uTime*.2+aSeed*30.)*.3;vec4 mv=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;gl_PointSize=clamp((.05+.09*aSeed)*uProj/max(-mv.z,.1),1.*uPx,7.*uPx);vA=uUnder*(.2+.35*aSeed)*(.6+.4*sin(uTime+aSeed*20.));}`,
      fragmentShader: `varying float vA;void main(){vec2 c=gl_PointCoord-.5;float d=dot(c,c);if(d>.25)discard;gl_FragColor=vec4(1.,.72,.38,vA*(1.-d*3.6));}`
    })); p.frustumCulled = false; scene.add(p);
    const fp = [], fs = [];
    for (let i = 0; i < 380; i++) { const a = rnd() * 6.283, r = 6 + rnd() * 44; fp.push(Math.cos(a) * r, 0.8 + rnd() * 34, Math.sin(a) * r); fs.push(rnd()); }
    const g2 = new THREE.BufferGeometry(); g2.setAttribute('position', new THREE.Float32BufferAttribute(fp, 3)); g2.setAttribute('aSeed', new THREE.Float32BufferAttribute(fs, 1));
    const p2 = new THREE.Points(g2, new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `uniform float uTime;uniform float uPx;uniform float uProj;uniform float uUnder;uniform float uLum;uniform float uDawn;uniform float uG[9];attribute float aSeed;varying float vA;void main(){vec3 p=position;p+=vec3(sin(uTime*.31+aSeed*40.)*1.6,sin(uTime*.23+aSeed*17.)*1.1,cos(uTime*.27+aSeed*29.)*1.6);vec4 mv=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;gl_PointSize=clamp((.11+.13*aSeed)*uProj/max(-mv.z,.1),1.*uPx,10.*uPx);vA=(1.-uUnder)*uLum*(1.-.6*uDawn)*smoothstep(.05,.5,uG[3])*pow(max(0.,sin(uTime*(.6+aSeed)+aSeed*60.)),3.)*.9;}`,
      fragmentShader: `varying float vA;void main(){vec2 c=gl_PointCoord-.5;float d=dot(c,c);if(d>.25)discard;gl_FragColor=vec4(.93,1.,.6,vA*(1.-d*3.6));}`
    })); p2.frustumCulled = false; addS('fly', p2);
  }

  // ---- 하늘 · 땅속 단면 ----
  U.uInvP = { value: new THREE.Matrix4() }; U.uCamW = { value: new THREE.Matrix4() }; U.uCamY = { value: 0 }; U.uR = { value: 30 }; U.uFwd = { value: V3(0, 0, -1) }; U.uSunAz = { value: V3(0, 0, -1) };
  {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    const sky = new THREE.Mesh(g, new THREE.ShaderMaterial({
      uniforms: U, depthTest: false, depthWrite: false,
      vertexShader: `varying vec2 vN;void main(){vN=position.xy;gl_Position=vec4(position.xy,1.,1.);}`,
      fragmentShader: `uniform mat4 uInvP;uniform mat4 uCamW;uniform float uDawn;uniform float uUnder;uniform float uCamY;uniform float uR;uniform vec3 uFwd;uniform vec3 uSunAz;uniform float uTime;uniform vec3 uFog;uniform float uLum;varying vec2 vN;
        float h1(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
        float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
        void main(){vec4 v=uInvP*vec4(vN,1.,1.);vec3 dir=normalize((uCamW*vec4(normalize(v.xyz/v.w),0.)).xyz);float e=dir.y;
          vec3 night=mix(vec3(.03,.062,.105),vec3(.006,.011,.026),pow(max(e,0.),.45));
          night+=vec3(.02,.075,.095)*exp(-max(e,0.)*8.);
          vec3 dawn=mix(vec3(.74,.4,.27),vec3(.075,.1,.23),pow(max(e,0.),.55));
          dawn=mix(dawn,vec3(.98,.62,.34),exp(-max(e,0.)*11.)*.75);
          vec3 col=mix(night,dawn,uDawn);
          float sd=max(dot(normalize(vec3(dir.x,0.,dir.z)+1e-5),uSunAz),0.);
          col+=uDawn*vec3(1.,.52,.22)*pow(sd,6.)*exp(-abs(e)*4.5)*.6;
          vec2 uv=vec2(atan(dir.z,dir.x),asin(clamp(e,-1.,1.)))*70.;vec2 cell=floor(uv);vec2 f=fract(uv)-.5;float rn=h1(cell);
          float st=smoothstep(.09,0.,length(f-(vec2(h1(cell+7.),h1(cell+13.))-.5)*.7))*step(.9,rn);
          col+=st*smoothstep(.02,.25,e)*(1.-uDawn*.88)*(.45+.55*sin(uTime*(.8+rn*2.)+rn*40.))*.85;
          col=mix(col,uFog,smoothstep(.012,-.03,e));
          float hgt=uCamY+e/max(dot(dir,uFwd),.02)*uR;float sx=dot(dir,cross(uFwd,vec3(0.,1.,0.)))/max(dot(dir,uFwd),.02)*uR;
          vec3 soil=mix(vec3(.085,.054,.03),vec3(.016,.011,.009),smoothstep(0.,-17.,hgt));
          float wob=n2(vec2(sx*.12,hgt*.3))*1.4;
          soil+=vec3(.05,.032,.015)*smoothstep(.9,1.,sin((hgt+wob)*1.7));
          soil*=.82+.36*n2(vec2(sx*1.3,hgt*2.6));
          float under=uUnder*smoothstep(.05,-.05,hgt);
          col=mix(col,soil,under);
          col+=vec3(.8,1.,.42)*(exp(-hgt*hgt*26.)*.55+exp(-hgt*hgt*1.2)*.07)*uUnder;
          gl_FragColor=vec4(col*mix(.75,1.,uLum),1.);}`
    }));
    sky.frustumCulled = false; sky.renderOrder = -10; addS('sky', sky);
  }

  // ---- 씨앗 · 생장점 ----
  const seedG = new THREE.BufferGeometry(); const seedPos = new Float32Array(15); seedG.setAttribute('position', new THREE.BufferAttribute(seedPos, 3));
  const seedSize = new Float32Array([3.0, 1.7, 1.4, 1.4, 1.4]); seedG.setAttribute('aSize', new THREE.BufferAttribute(seedSize, 1));
  const seedA = new Float32Array(5); const seedAAttr = new THREE.BufferAttribute(seedA, 1); seedG.setAttribute('aA', seedAAttr);
  const seedPts = new THREE.Points(seedG, new THREE.ShaderMaterial({
    uniforms: U, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    vertexShader: `uniform float uPx;uniform float uProj;uniform float uTime;attribute float aSize;attribute float aA;varying float vA;void main(){vec4 mv=viewMatrix*vec4(position,1.);gl_Position=projectionMatrix*mv;gl_PointSize=clamp(aSize*(1.+.1*sin(uTime*3.))*uProj/max(-mv.z,.1),0.,240.*uPx);vA=aA;}`,
    fragmentShader: `varying float vA;void main(){float d=length(gl_PointCoord-.5)*2.;if(d>1.)discard;float core=smoothstep(.2,.09,d);float glow=exp(-d*d*6.);gl_FragColor=vec4(mix(vec3(.82,1.,.45),vec3(1.),core),(core+glow*.75)*vA);}`
  }));
  seedPts.frustumCulled = false; seedPts.renderOrder = 5; scene.add(seedPts);
  function sample(ax, t) { const L = ax.Ls, ps = ax.pts; for (let i = 1; i < ps.length; i++) if (L[i] >= t) { const k = (t - L[i - 1]) / Math.max(L[i] - L[i - 1], 1e-4); return ps[i - 1].clone().lerp(ps[i], Math.min(Math.max(k, 0), 1)); } return ps[ps.length - 1].clone(); }
  const trunkAx = { pts: trunk.pts, Ls: trunk.Ls.map(v => v / TH) };

  // ---- 낱장: 표지의 특허 낱장 / 성과 3의 내규 낱장 ----
  function sheets(n, startFn, endFn, colA, colB, size) {
    const geo = new THREE.PlaneGeometry(size * 0.72, size), ig = new THREE.InstancedBufferGeometry().copy(geo); ig.instanceCount = n;
    const a = new Float32Array(n * 3), b = new Float32Array(n * 3), s = new Float32Array(n);
    for (let i = 0; i < n; i++) { const p = startFn(i), q = endFn(i); a.set([p.x, p.y, p.z], i * 3); b.set([q.x, q.y, q.z], i * 3); s[i] = rnd(); }
    ig.setAttribute('aA', new THREE.InstancedBufferAttribute(a, 3)); ig.setAttribute('aB', new THREE.InstancedBufferAttribute(b, 3)); ig.setAttribute('aSeed', new THREE.InstancedBufferAttribute(s, 1));
    const un = { uTime: U.uTime, uC: { value: 0 }, uV: { value: 0 }, uCa: { value: new THREE.Color(colA) }, uCb: { value: new THREE.Color(colB) }, uSwirl: { value: 1 } };
    const m = new THREE.ShaderMaterial({
      uniforms: un, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: `uniform float uTime;uniform float uC;uniform float uV;uniform float uSwirl;attribute vec3 aA;attribute vec3 aB;attribute float aSeed;varying vec2 vUv;varying float vA;varying float vE;
        mat3 ry(float a){float c=cos(a),s=sin(a);return mat3(c,0.,-s,0.,1.,0.,s,0.,c);}mat3 rx(float a){float c=cos(a),s=sin(a);return mat3(1.,0.,0.,0.,c,s,0.,-s,c);}
        void main(){vUv=uv;float e=clamp(uC*1.4-aSeed*.4,0.,1.);e=e*e*(3.-2.*e);
          vec3 s=aA-aB;s=ry((e*3.4+uTime*.1*(1.-e))*uSwirl)*s;vec3 pc=aB+s*(1.-e)+vec3(0.,sin(uTime*.5+aSeed*20.)*.5*(1.-e),0.);
          vec3 lp=ry(aSeed*6.28+uTime*.25)*rx(sin(uTime*.4+aSeed*9.)*.5)*position*mix(1.,.06,e);
          vec4 mv=viewMatrix*vec4(pc+lp,1.);gl_Position=projectionMatrix*mv;vE=e;vA=uV*(1.-smoothstep(.9,1.,e))*smoothstep(1.,6.,-mv.z)*(.55+.45*aSeed);}`,
      fragmentShader: `uniform vec3 uCa;uniform vec3 uCb;varying vec2 vUv;varying float vA;varying float vE;
        void main(){vec2 e=min(vUv,1.-vUv);float edge=1.-smoothstep(0.,.04,min(e.x*.72,e.y));
          float y=vUv.y;float ln=0.;for(int i=0;i<5;i++){float yy=.78-float(i)*.13;ln+=step(yy-.022,y)*step(y,yy+.022)*step(.14,vUv.x)*step(vUv.x,i==0?.56:(i==4?.62:.86));}
          gl_FragColor=vec4(mix(uCa,uCb,vE),(edge*1.+ln*.5+.11+vE*.4)*vA*.85);}`
    });
    const mesh = new THREE.Mesh(ig, m); mesh.frustumCulled = false; mesh.renderOrder = 6; scene.add(mesh); return un;
  }
  const seedTop = V3(0, 11, 0);
  const shCover = sheets(110, () => { const a = rnd() * 6.283, r = 8 + rnd() * 30; return V3(Math.cos(a) * r, 3 + rnd() * 24, Math.sin(a) * r); }, () => seedTop, '#3DE0FF', '#C8FF3D', 1.9);
  const cH = limbH[P.C], cTips = cH.tips;
  const shRule = sheets(123, () => { const th = rnd() * 6.283, ph = Math.acos(2 * rnd() - 1), r = cH.rad * (0.55 + 0.6 * rnd()); return V3(cH.cen.x + Math.sin(ph) * Math.cos(th) * r, cH.cen.y + Math.cos(ph) * r * 0.7, cH.cen.z + Math.sin(ph) * Math.sin(th) * r); }, i => cTips[(i * 7) % cTips.length].p, '#FFC2D6', '#FF4D8D', 2.1);
  shRule.uSwirl.value = 0.22;

  // ---- 새벽의 고리(해) ----
  const aS = (W.AZ_SUN * Math.PI) / 180, camS = V3(Math.sin(aS), 0, Math.cos(aS)), sdir = camS.clone().multiplyScalar(-1);
  U.uSunAz.value.copy(sdir); U.uSun = { value: 0 };
  const crownC = V3(0, 21, 0), halo = new THREE.Group(); halo.position.copy(crownC).addScaledVector(sdir, 60); scene.add(halo);
  {
    const R0 = 23;
    const ring = new THREE.Mesh(new THREE.RingGeometry(R0 - 0.55, R0 + 0.55, 220, 1), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      vertexShader: `varying vec2 vP;void main(){vP=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `uniform float uSun;uniform float uTime;varying vec2 vP;vec3 pal(float t){vec3 a=vec3(.78,1.,.24),b=vec3(.24,.88,1.),c=vec3(1.,.3,.55),d=vec3(1.,.76,.37);t=fract(t)*4.;return t<1.?mix(a,b,t):t<2.?mix(b,c,t-1.):t<3.?mix(c,d,t-2.):mix(d,a,t-3.);}
        void main(){float an=atan(vP.y,vP.x)/6.2832+uTime*.012;float r=length(vP);float e=1.-abs((r-${R0}.)/.55);gl_FragColor=vec4(mix(pal(an),vec3(1.,.95,.8),.35),smoothstep(0.,.6,e)*uSun);}`
    }));
    const glow = new THREE.Mesh(new THREE.PlaneGeometry(190, 190), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      vertexShader: `varying vec2 vP;void main(){vP=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `uniform float uSun;varying vec2 vP;void main(){float r=length(vP);float ringGlow=exp(-pow((r-${R0}.)/4.2,2.))*.4;float inner=exp(-r*r/900.)*.3;gl_FragColor=vec4(vec3(1.,.72,.42)*(ringGlow+inner)+vec3(.5,.9,.6)*ringGlow*.3,uSun);}`
    }));
    glow.position.z = -0.5; // 엔딩 원형 연출 삭제(요청) halo.lookAt(camS.clone().multiplyScalar(70).setY(14));
  }

  // ---- 엔딩: 나무를 맴도는 노란 나비 ----
  U.uBf = { value: 0 };
  {
    const n = 9, pos = [], sd = [];
    for (let i = 0; i < n; i++) { pos.push(0, 0, 0); sd.push(i / n + rnd() * 0.08); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('aSeed', new THREE.Float32BufferAttribute(sd, 1));
    const m = new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false,
      vertexShader: `uniform float uTime;uniform float uPx;uniform float uProj;uniform float uBf;attribute float aSeed;varying float vFl;varying float vA;varying float vR;
        void main(){float s=aSeed*6.2832;float dir=mod(floor(aSeed*9.),2.)<.5?1.:-1.;
          float a=s+uTime*(.16+.06*fract(aSeed*7.))*dir;float r=19.+8.*fract(aSeed*13.)+2.*sin(uTime*.5+s*3.);
          float h=12.+18.*fract(aSeed*5.)+2.4*sin(uTime*.9+s*2.)+.6*sin(uTime*7.+s);
          vec3 p=vec3(cos(a)*r,h,sin(a)*r)+vec3(sin(uTime*1.7+s*4.),0.,cos(uTime*1.3+s*5.))*.7;
          vec4 mv=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;
          gl_PointSize=clamp(1.15*uProj/max(-mv.z,.1),0.,40.*uPx);
          vFl=abs(cos(uTime*(9.+3.*fract(aSeed*3.))+s*7.));vA=uBf*smoothstep(0.,.25,uBf-fract(aSeed*11.)*.6);vR=-dir*.5+sin(uTime+s)*.25;}`,
      fragmentShader: `varying float vFl;varying float vA;varying float vR;
        void main(){vec2 c=gl_PointCoord-.5;float cs=cos(vR),sn=sin(vR);c=vec2(c.x*cs-c.y*sn,c.x*sn+c.y*cs);
          float x=abs(c.x)/max(vFl,.18);
          float up=length(vec2(x-.2,(c.y+.07)*1.15)/vec2(.2,.17));
          float lo=length(vec2(x-.15,(c.y-.15)*1.3)/vec2(.13,.12));
          float body=length(vec2(c.x*5.,c.y*1.3))/.32;
          float w=min(up,lo);float a=max(1.-smoothstep(.85,1.,w),1.-smoothstep(.8,1.,body));
          float glow=exp(-dot(c,c)*14.)*.55;
          vec3 col=mix(vec3(1.,.78,.16),vec3(1.,.95,.6),smoothstep(.9,.2,w));if(body<1.)col=vec3(.35,.24,.08);
          float al=max(a,glow*.6)*vA;if(al<.01)discard;gl_FragColor=vec4(col*(a>.5?1.:1.4),al);}`
    });
    const bf = new THREE.Points(g, m); bf.frustumCulled = false; bf.renderOrder = 7; addS('bf', bf);
  }

  // ---- 카메라 ----
  const tmpCam = new THREE.PerspectiveCamera(FOV, 16 / 9, 0.1, 700);
  function poseCam(cam, s, t) {
    const a = (s.a * Math.PI) / 180, rx = Math.cos(a), rz = -Math.sin(a);
    cam.position.set(Math.sin(a) * s.r, s.y, Math.cos(a) * s.r);
    if (t != null && s.sway !== 0) { const k = s.sway == null ? 1 : s.sway; cam.position.x += rx * Math.sin(t * 0.17) * 0.32 * k; cam.position.z += rz * Math.sin(t * 0.17) * 0.32 * k; cam.position.y += Math.sin(t * 0.23) * 0.16 * k; }
    cam.lookAt(rx * s.pan, s.ty, rz * s.pan); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
  }
  // 검색에 걸린 잎이 모일 자리(무대 좌표의 사각형)를 3D 좌표로 바꿔 둔다
  W.setReport = function (x, y, w, h, st) {
    poseCam(tmpCam, st);
    const fwd = V3(); tmpCam.getWorldDirection(fwd); const depth = st.r * 0.8, n = hits.length, cols = Math.max(1, Math.round(Math.sqrt((n * w) / h))), rows = Math.ceil(n / cols);
    hits.forEach((li, k) => {
      const cx = x + ((k % cols) + 0.5) * (w / cols), cy = y + (Math.floor(k / cols) + 0.5) * (h / rows);
      const v = V3((cx / 1920) * 2 - 1, 1 - (cy / 1080) * 2, 0.5).unproject(tmpCam).sub(tmpCam.position).normalize();
      const p = tmpCam.position.clone().addScaledVector(v, depth / v.dot(fwd)); tgtAttr.setXYZ(li, p.x, p.y, p.z);
    });
    tgtAttr.needsUpdate = true;
  };
  // 3D 좌표 → 무대 좌표(1920×1080). st를 주면 그 카메라 자리 기준.
  W.bbox = function (name, st) { const h = { A: limbH[P.A], B: limbH[P.B], C: limbH[P.C], K: hK, F: hF }[name]; poseCam(tmpCam, st); let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, sx = 0, sy = 0, n = 0; const v = V3();
    for (let i = h.l0; i < h.l1; i += 7) { v.set(LF.pos[i * 3], LF.pos[i * 3 + 1], LF.pos[i * 3 + 2]).project(tmpCam); const X = (v.x + 1) * 960, Y = (1 - v.y) * 540; x0 = Math.min(x0, X); y0 = Math.min(y0, Y); x1 = Math.max(x1, X); y1 = Math.max(y1, Y); sx += X; sy += Y; n++; }
    return [x0, y0, x1, y1, sx / n, sy / n].map(Math.round); };
  // 성과1 가지의 잎 n장을 무대 좌표로(구체 연출의 출발점)
  W.leafPts = function (name, st, n) { const h = { A: limbH[P.A], B: limbH[P.B], C: limbH[P.C], K: hK }[name]; poseCam(tmpCam, st); const out = [], v = V3(), cnt = h.l1 - h.l0;
    for (let k = 0; k < n; k++) { const i = h.l0 + Math.floor((k * 7919) % cnt); v.set(LF.pos[i * 3], LF.pos[i * 3 + 1], LF.pos[i * 3 + 2]).project(tmpCam); out.push([(v.x + 1) * 960, (1 - v.y) * 540]); } return out; };
  W.project = function (x, y, z, st) { let c = camera; if (st) { poseCam(tmpCam, st); c = tmpCam; } const v = V3(x, y, z).project(c); return { x: (v.x + 1) * 960, y: (1 - v.y) * 540, z: v.z }; };

  // ---- 그리기 ----
  function resize() { renderer.setSize(Math.round(1920 * scale), Math.round(1080 * scale), false); U.uPx.value = scale; U.uProj.value = (1080 * scale) / (2 * TANH); }
  addEventListener('deck-quality', () => { if (scale > 0.5) { scale = 0.5; resize(); } });
  if (window.deckQ && scale > 0.5) scale = 0.5;
  resize();
  const u = W.u, fogN = new THREE.Color(0x070b14), fogD = new THREE.Color(0x4a3230), rimN = new THREE.Color(0.35, 0.5, 0.85), rimD = new THREE.Color(1, 0.66, 0.4), glowC = new THREE.Color();
  const t0 = performance.now(); let frames = 0, acc = 0, win = 0, bad = 0, last = t0, running = true, paused = false;
  W.pause = b => { paused = !!b; last = performance.now(); };
  document.addEventListener('visibilitychange', () => { running = !document.hidden; last = performance.now(); });
  const sm = (a, b, x) => { const t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); };
  renderer.setAnimationLoop(() => {
    if (!running || paused) return;
    const now = performance.now(), t = (now - t0) / 1000, dt = now - last; last = now;
    // 느린 기기면 해상도를 낮춘다(선명함보다 부드러움)
    // 느리면 먼저 해상도를 낮추고, 그래도 느리면 페이지에 알린다(정지 배경으로 바꾼다)
    if (!QS.has('fixres') && frames > 30 && dt < 250) { acc += dt; if (++win >= 60) { const avg = acc / win; acc = 0; win = 0;
      if (avg > 27 && scale > 0.5) { if (++bad >= 2) { bad = 0; scale = scale > 0.7 ? 0.67 : 0.5; resize(); } }
      else if (avg > 50 && scale <= 0.5) { if (++bad >= 2) { bad = 0; W.slow = true; if (W.onSlow) W.onSlow(avg); } }
      else bad = 0; } }
    frames++;
    U.uTime.value = QS.has('t') ? parseFloat(QS.get('t')) : t;
    const g = uG.value; g[0] = u.r1; g[1] = u.r2; g[2] = u.r3; g[3] = u.tk; g[4] = u.la; g[5] = u.lb; g[6] = u.lc; g[7] = u.kw; g[8] = u.fu;
    const l = uL.value; l[0] = u.r1; l[1] = u.r2; l[2] = u.r3; l[3] = 1; l[4] = u.fa; l[5] = u.fb; l[6] = u.fc; l[7] = u.fk; l[8] = u.ff;
    const q = uQ.value; q[0] = u.q1; q[1] = u.q2; q[2] = u.q3; q[3] = u.q4; q[4] = u.q5;
    U.uBf.value = u.bf || 0; U.uLum.value = u.lum; U.uHit.value = u.hit; U.uForm.value = u.form; U.uFfd.value = u.ffd; U.uDawn.value = u.dawn; U.uRip.value = u.rp;
    U.uAge.value = 0.06 + 0.94 * sm(0.07, 0.95, u.tk); U.uSeed.value = u.sd * sm(0.55, 1, u.rp);
    const under = Math.min(Math.max((0.8 - u.y) / 2.3, 0), 1); U.uUnder.value = under * under * (3 - 2 * under);
    U.uFog.value.copy(fogN).lerp(fogD, u.dawn); U.uRim.value.copy(rimN).lerp(rimD, u.dawn);
    U.uLight.value.set(-0.4, 0.8, 0.3).lerp(V3(sdir.x, 0.3, sdir.z), u.dawn).normalize();
    // 나무 아래에 번지는 빛: 핀 잎의 색
    glowC.setRGB(0, 0, 0); const add = (c, k) => { glowC.r += c.r * k; glowC.g += c.g * k; glowC.b += c.b * k; };
    add(COL[4], u.fa * u.la * 0.5); add(COL[5], u.fb * u.lb * 0.4); add(COL[6], u.fc * u.lc * 0.4); add(COL[7], u.fk * u.kw * 0.3); add(COL[4], u.sd * 0.25);
    U.uGlow.value.copy(glowC).multiplyScalar(1 - 0.75 * u.dawn);
    shCover.uC.value = u.shc; shCover.uV.value = u.shv * u.lum; shRule.uC.value = u.rsa; shRule.uV.value = u.rsv;
    // 씨앗과 생장점
    seedPos[0] = 0; seedPos[1] = u.sy; seedPos[2] = 0; seedA[0] = u.sd;
    const tips = [[trunkAx, u.tk], [limbAxis[P.A], u.la], [limbAxis[P.B], u.lb], [limbAxis[P.C], u.lc]];
    tips.forEach(([ax, v], i) => { const on = v > 0.03 && v < 0.985 ? 1 : 0, p = sample(ax, v); seedPos[(i + 1) * 3] = p.x; seedPos[(i + 1) * 3 + 1] = p.y; seedPos[(i + 1) * 3 + 2] = p.z; seedA[i + 1] += (on * 0.9 - seedA[i + 1]) * 0.12; if (i === 0) U.uTip.value.copy(p); });
    seedG.attributes.position.needsUpdate = true; seedAAttr.needsUpdate = true;
    halo.position.y = -22 + 43 * u.sun; U.uSun.value = u.sun;
    poseCam(camera, u, t);
    const ar = (u.a * Math.PI) / 180; U.uRight.value.set(Math.cos(ar), 0, -Math.sin(ar));
    U.uInvP.value.copy(camera.projectionMatrixInverse); U.uCamW.value.copy(camera.matrixWorld); U.uCamY.value = camera.position.y; U.uR.value = u.r;
    camera.getWorldDirection(U.uFwd.value);
    renderer.render(scene, camera);
    if (W.onFrame) W.onFrame(t);
  });
  W.ok = true; W.scale = () => scale; W.info = { soft, leaves: LF.t.length, verts: G.t1.length };
}
try { boot(); } catch (e) { console.warn('3D 배경을 켜지 못했습니다:', e); const c = document.getElementById('bg3d'); if (c) c.style.display = 'none'; }
