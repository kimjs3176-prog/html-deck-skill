/* 스마트팜(3D) — 카메라·반사·물·쏟아지는 것·화면 다듬기는 engine/rooms3d.js, 여기에는 농장에만 있는 것(작물·기계·화면)을 둔다. 묶는 법: scripts/build_three.sh
   방과 작물의 모양, 벽에 번지는 빛은 블렌더(tools/smartfarm), 쌓이는 움직임·물빛·잡티 지우기는 C++(tools/spaces/sim.cpp) */
import {
  Mesh, SphereGeometry, InstancedMesh, InstancedBufferAttribute, ShaderMaterial, MeshBasicMaterial, BoxGeometry, CylinderGeometry, CircleGeometry, PlaneGeometry, Object3D, Group, Vector2, Vector3, DoubleSide, AdditiveBlending,
} from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { rooms3d } from '../../engine/rooms3d.js';

(function () {
  const AS = window.SMARTFARM_ASSETS; let leafy = null, cropGeo = null; const wind = { uPo: { value: 0 }, uRo: { value: new Vector3() }, uRd: { value: new Vector3(0, 0, -1) } };
  /* 작물의 빛: 방에서 되비친 빛(방 여섯 면 그림의 흐린 층) + 해 + 잎을 비쳐 나온 빛. 색이 짙은 방에서도 초록이 죽지 않게 빛의 색을 덜어 낸다 */
  const plantMat = (U, cube, o = {}) => new ShaderMaterial({ side: DoubleSide, uniforms: Object.assign({ uE: { value: cube }, uAmb: { value: o.amb || 1 }, uLed: { value: o.led || 0 }, uFill: { value: o.fill || 0 } }, U, wind), defines: Object.assign({}, cube ? {} : { SKYLIT: 1 }, o.crop ? { CROP: 1 } : {}),
    vertexShader: `attribute vec3 aC; attribute vec4 aI; uniform float uT, uPo; uniform vec3 uRo, uRd; varying vec3 vC, vN, vW; varying vec4 vI; varying float vA;
      void main(){ vec4 w = instanceMatrix * vec4(position, 1.); vec3 b = instanceMatrix[3].xyz; vN = normalize(mat3(instanceMatrix) * normal); vA = uv.x; vC = aC;
      #ifdef CROP
        vC = mix(instanceColor, aC, uv.y); vI = vec4(.6, .6, 0., 0.);
      #else
        vI = aI; float s = uv.y; w.xz += vec2(sin(uT * 1.1 + b.x * .8 + w.y * .9), cos(uT * .9 + b.z * .9 + w.y * .7)) * s * .035;      /* 바람 */
        vec3 q = w.xyz - uRo; float t = dot(q, uRd); vec3 d = q - uRd * t; float k = exp(-dot(d, d) * 2.6) * s * uPo * step(.3, t); w.xz += normalize(d.xz + 1e-4) * k * .30; w.y -= k * .06;      /* 커서가 지나가면 잎이 비켜난다 */
      #endif
        vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform samplerCube uE; uniform float uAmb, uLed, uFill; varying vec3 vC, vN, vW; varying vec4 vI; varying float vA;
      void main(){ vec3 N = normalize(vN), v = normalize(vW - cameraPosition), L = normalize(vec3(-.42, .86, -.36)); vec3 c = vC; if (vI.z > .5) c = vec3(c.g * .42, c.g * .07, c.g * .22);      /* 자줏빛 상추 */
      #ifdef SKYLIT
        vec3 a = mix(vec3(.34, .44, .24), vec3(.80, 1.0, 1.25), N.y * .5 + .5);
      #else
        vec3 a = textureLod(uE, N * vec3(-1., 1., 1.), 6.6).rgb * .55 + textureLod(uE, vec3(0., 1., 0.), 6.6).rgb * .45; a = mix(a, vec3(max(a.r, max(a.g, a.b))), .62) * uAmb + uFill * (N.y * .35 + .65);
      #endif
        a = a * vA + uLed * vec3(1., .62, .86) * (N.y * .4 + .6) * vA; float s = mix(vI.x, vI.y, .5), d = dot(N, L); vec3 sun = vec3(2.5, 2.3, 2.0) * s * mix(.45, 1., vA);
        vec3 o = c * (a + sun * max(d * .85 + .15, 0.)) + c * c.g * vec3(1., 1.25, .5) * sun * max(-d, 0.) * .5; vec3 r = reflect(v, N); float f = .04 + .5 * pow(1. - abs(dot(v, N)), 4.);
      #ifndef SKYLIT
        o += textureLod(uE, r * vec3(-1., 1., 1.), 3.5).rgb * f * .55 * vA;
      #endif
        gl_FragColor = vec4(o + pow(max(dot(r, L), 0.), 40.) * s * .6, 1.); }` });

  if (AS) rooms3d({
    assets: AS, hole: [[.2, -.5], [16, 0], [29.6, 1.4], [33.6, 17.1], [16, 18.6], [-3.3, 19.3]], expo: [.90, 1.08, .84, .98, 1.12, 1.16], tumble: true, haze: [38, 66],
    sky: `vec3 skyC(vec3 d){ float h = clamp(d.y, 0., 1.); vec3 c = mix(vec3(1.35, 1.62, 1.75), vec3(.55, .98, 1.55), smoothstep(-.02, .30, h)); return mix(c, vec3(.14, .42, 1.0), smoothstep(.25, 1., h)); }`,
    /* 바깥 땅: 색이 다른 밭과 이랑, 사이로 난 길 */
    ground: `if (N.y > .5) { vec2 g = vW.xz, q = (g + vec2(3., 1.)) / vec2(13., 10.), id = floor(q), f = fract(q); float h = fract(sin(dot(id, vec2(12.9898, 78.233))) * 43758.5453); vec3 a = h < .22 ? vec3(.95, .66, .12) : h < .5 ? vec3(.10, .42, .10) : h < .78 ? vec3(.42, .70, .12) : vec3(.16, .52, .20);
      float row = smoothstep(-.5, .6, sin((h > .5 ? g.x : g.y) * 5.2)), e = min(min(f.x, 1. - f.x) * 13., min(f.y, 1. - f.y) * 10.); a = mix(mix(a, vec3(.34, .18, .08), .55), a, row); a = mix(vec3(.80, .62, .38), a, smoothstep(.45, .6, e)); vec2 b = abs(g - vec2(16., -8.)) - vec2(24., 16.); a = mix(vec3(.30, .62, .16), a, smoothstep(2.2, 2.5, max(b.x, b.y))); c = pow(a, vec3(1.25)) * l * 1.35; }`,
    pile({ hex, BN }) { const P = ['#E8200F', '#FF8A00', '#FFC400', '#7CC21E', '#E8200F', '#7A1FA0', '#FF5A1F'].map(hex); leafy.crop = new InstancedMesh(cropGeo, leafy.mat(3, { crop: 1, amb: 1.25 }), BN); for (let i = 0; i < BN; i++) leafy.crop.setColorAt(i, i < 9 ? hex(i % 3 ? '#FF7A12' : '#5FA51E') : P[Math.floor(((i * .618034) % 1) * 7)]); return leafy.crop; },
    prepare({ geo, cubes, U }) { cropGeo = geo(AS.kinds.crop); leafy = { mat: (i, o) => plantMat(U, cubes[i] && cubes[i].texture, o) }; },
    build({ geo, add, blob, shine, ball, live, scene, cubes, U, V, hex, clamp, mix, sm, cam, ray }) {
      /* ---------- 작물: 종류·방마다 한 묶음 ---------- */
      const G = ['lettuce', 'berry', 'tomato', 'tree', 'sprout'].map(k => geo(AS.kinds[k])), outer = new Group(), O = new Object3D(), sets = {}; scene.add(outer);
      AS.plants.forEach(q => { (sets[q[0] + '_' + q[1]] = sets[q[0] + '_' + q[1]] || []).push(q); }); let sprout = null;
      for (const k in sets) {
        const L = sets[k], [kind, i] = k.split('_').map(Number), g = G[kind].clone(), a = new Float32Array(L.length * 4), m = new InstancedMesh(g, leafy.mat(i, { amb: [1.7, 2.6, .62, 1, 2.2, 2.2][i], fill: [.1, .75, 0, 0, .42, .2][i], led: i === 2 ? .8 : 0 }), L.length);
        L.forEach((q, n) => { O.position.copy(V(q[2], q[3], q[4])); O.rotation.set(0, q[5], 0); O.scale.setScalar(q[6]); O.updateMatrix(); m.setMatrixAt(n, O.matrix); a.set([q[8], q[9], q[7], 0], n * 4); }); g.setAttribute('aI', new InstancedBufferAttribute(a, 4)); if (kind === 4) sprout = m;
        m.frustumCulled = i < 6; (i < 6 ? live[i] : outer).add(m); m.computeBoundingSphere();
      }
      const crops = (i, L) => { const m = new InstancedMesh(cropGeo, leafy.mat(i, { crop: 1, amb: 1.35 }), L.length); m.frustumCulled = false; L.forEach(([x, y, z, r, c], n) => { O.position.copy(V(x, y, z)); O.rotation.set(n * .7, n * 2.1, n * .4); O.scale.setScalar(r); O.updateMatrix(); m.setMatrixAt(n, O.matrix); m.setColorAt(n, hex(c)); }); live[i].add(m); return m; };
      const box = (i, c, x, y, z, w, d, h, r = .08, o) => add(i, new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2.1, d / 2.1, h / 2.1)), shine(i, c, o), x, y, z), heap = (x, y, z, w, d, r, c, n) => Array.from({ length: n }, (_, k) => [x + ((k * .618) % 1 - .5) * w, y + ((k * .755) % 1 - .5) * d, z + (k % 3) * r * .35, r * (.9 + .2 * ((k * .37) % 1)), c[k % c.length]]);
      const glow = (c, k = 1) => new MeshBasicMaterial({ color: hex(c).multiplyScalar(k) });
      AS.lamp.forEach(q => { const [i, a, b, c, d, e, f, h] = q; add(i, new BoxGeometry(b - a, f - e, d - c), glow(i === 2 ? '#FF9AD2' : h, i === 2 ? 2.1 : 2.6), (a + b) / 2, (c + d) / 2, (e + f) / 2); });

      /* 0 유리온실: 두둑 사이를 오가는 수확 수레 */
      const red = ['#E8200F', '#F2300F', '#FF6A1F']; crops(0, [...heap(4.9, 5.2, 1.22, 1.0, .6, .17, red, 16), ...heap(6.1, 3.9, .5, 1.0, .6, .17, ['#FFC400', '#FF8A00'], 16)]);
      const cart = new Group(); live[0].add(cart); const part = (g, m, x, y, z) => { const o = new Mesh(g, m); o.position.set(x, z, -y); cart.add(o); return o; };
      part(new RoundedBoxGeometry(1.5, .34, .9, 4, .12), shine(0, '#FFFFFF'), 0, 0, .42); part(new RoundedBoxGeometry(1.2, .34, .74, 3, .06), shine(0, '#FF9A2E'), -.05, 0, .76); part(new CylinderGeometry(.035, .035, .8, 12), shine(0, '#DCE4E8'), .62, 0, .95); const eye = part(new SphereGeometry(.13, 24, 16), glow('#54F0FF', 1.8), .62, 0, 1.4);
      const wheels = [[-.5, -.42], [.5, -.42], [-.5, .42], [.5, .42]].map(([x, y]) => { const w = part(new CylinderGeometry(.2, .2, .14, 24), shine(0, '#2A3238'), x, y, .2); w.rotation.x = Math.PI / 2; return w; });
      const load = new InstancedMesh(cropGeo, leafy.mat(0, { crop: 1, amb: 1.35 }), 12); heap(-.05, 0, .93, .85, .42, .17, red, 12).forEach(([x, y, z, r, c], n) => { O.position.set(x, z, -y); O.rotation.set(n, n * 2, 0); O.scale.setScalar(r); O.updateMatrix(); load.setMatrixAt(n, O.matrix); load.setColorAt(n, hex(c)); }); load.frustumCulled = false;
      const loadM = Array.from({ length: 12 }, (_, n) => { load.getMatrixAt(n, O.matrix); return O.matrix.clone(); }); live[0].add(load); const cartS = blob(0, 0, 0, 0, 1.1);

      /* 1 수경재배: 뜬판 아래를 도는 물고기 */
      const fish = [0, 1, 2, 3, 4].map(k => { const g = new Group(), m = shine(1, k % 2 ? '#FFFFFF' : '#FF7A1F'), b = new Mesh(ball, m), t = new Mesh(ball, m); b.scale.set(.26, .10, .11); t.scale.set(.11, .09, .02); t.position.x = -.30; g.add(b, t); live[1].add(g); return { g, t }; });

      /* 2 수직농장: 층을 오르내리며 살피는 로봇 */
      const mast = box(2, '#E8EEF2', 35.85, 0, 3.4, .14, .14, 6.7, .03), bot = box(2, '#FFC61A', 35.85, 0, 2, .34, .62, .42, .1), lens = add(2, new CircleGeometry(.12, 24), glow('#54F0FF', 2.2), 0, 0, 0); lens.rotation.y = Math.PI / 2; const scan = add(2, new PlaneGeometry(.9, .035), new MeshBasicMaterial({ color: hex('#54F0FF').multiplyScalar(1.6), transparent: true, opacity: .8, blending: AdditiveBlending, depthWrite: false }), 0, 0, 0); scan.rotation.y = Math.PI / 2;

      /* 3 선별장: 띠를 타고 가는 수확물, 상자마다 다른 열매 */
      const belt = crops(3, Array.from({ length: 9 }, (_, k) => [0, 0, 0, .24, ['#E8200F', '#FFC400', '#7CC21E'][k % 3]])); crops(3, [...heap(26.1, 10.3, 2.05, 1.1, .8, .2, red, 18), ...heap(27.8, 10.1, 1.32, 1.1, .8, .2, ['#FFC400', '#FF8A00'], 18), ...heap(26, 11.7, .58, 1.1, .8, .2, ['#7CC21E', '#A6CF3C'], 18)]);

      /* 4 과수원: 살피며 나는 드론 */
      const dr = new Group(); live[4].add(dr); const dp = (g, m, x, y, z) => { const o = new Mesh(g, m); o.position.set(x, y, z); dr.add(o); return o; }; dp(new RoundedBoxGeometry(.62, .2, .42, 4, .09), shine(4, '#FFFFFF'), 0, 0, 0); dp(new SphereGeometry(.11, 24, 16), shine(4, '#20303A'), 0, -.14, 0); dp(new SphereGeometry(.045, 16, 12), glow('#FF4F4F', 3), .3, .03, 0);
      const disc = new ShaderMaterial({ transparent: true, depthWrite: false, side: DoubleSide, uniforms: U, vertexShader: 'varying vec2 v; void main(){ v = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 v; uniform float uT; void main(){ float r = length(v), a = atan(v.y, v.x); gl_FragColor = vec4(vec3(.92, 1., .96), step(r, 1.) * (.16 + .16 * smoothstep(.4, 1., cos(a * 2. + uT * 9.)) + .3 * smoothstep(.9, 1., r))); }' });
      [[1, 1], [1, -1], [-1, 1], [-1, -1]].forEach(([a, b]) => { const arm = dp(new CylinderGeometry(.025, .025, .66, 8), shine(4, '#2A3238'), a * .3, .03, b * .24); arm.rotation.set(0, Math.atan2(-b * .24, a * .3), Math.PI / 2); dp(new CylinderGeometry(.045, .045, .12, 12), shine(4, '#FFC400'), a * .56, .08, b * .46); const p = dp(new PlaneGeometry(.66, .66), disc, a * .56, .15, b * .46); p.rotation.x = -Math.PI / 2; });
      const beam = dp(new CylinderGeometry(.05, 1.0, 3.0, 40, 1, true), new ShaderMaterial({ transparent: true, depthWrite: false, side: DoubleSide, blending: AdditiveBlending, uniforms: U, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 v; uniform float uT; void main(){ gl_FragColor = vec4(vec3(.55, 1., .72) * (.10 + .16 * smoothstep(.93, 1., cos((v.y + uT * .22) * 25.))) * smoothstep(0., .9, v.y), 1.); }' }), 0, -1.6, 0); beam.renderOrder = 3;

      /* 5 관제실: 유리 돔 속 새싹, 둘레를 도는 감지기, 벽의 화면 */
      const dome = add(5, new SphereGeometry(1, 64, 40), new ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uE: { value: cubes[5].texture } }, vertexShader: 'varying vec3 vN, vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: 'uniform samplerCube uE; varying vec3 vN, vW; void main(){ vec3 N = normalize(vN), v = normalize(vW - cameraPosition), r = reflect(v, N); float f = pow(1. - abs(dot(v, N)), 3.), s = pow(max(dot(r, normalize(vec3(-.42, .86, -.36))), 0.), 120.); gl_FragColor = vec4(textureLod(uE, r * vec3(-1., 1., 1.), 1.).rgb * 1.2 + vec3(.6, 1., .85) * f * .8 + s * 3., clamp(.05 + f * .62 + s, 0., 1.)); }' }), -2.8, 18.8, 2.85, 1.72);
      const moons = ['#35C8FF', '#FFC400', '#FF5A8A', '#7CE04A'].map((c, k) => add(5, ball, shine(5, c), 0, 0, 0, .17 + .03 * (k % 2)));
      const panel = (y0, y1, z0, z1, kind) => { const w = y1 - y0, h = z1 - z0, m = new Mesh(new PlaneGeometry(w, h), new ShaderMaterial({ uniforms: Object.assign({ uS: { value: new Vector2(w, h) }, uK: { value: kind } }, U), vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: `varying vec2 v; uniform vec2 uS; uniform float uK, uT; float n1(float x){ float i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(fract(sin(i * 91.7) * 437.5), fract(sin((i + 1.) * 91.7) * 437.5), f); } float ln(float d, float w){ return smoothstep(w, w * .35, abs(d)) + .35 * smoothstep(w * 5., 0., abs(d)); }
          void main(){ vec2 p = v * uS, e = min(p, uS - p); vec3 c = vec3(.03, .05, .16) + .05 * step(.93, fract(p.x * 2.5)) + .05 * step(.93, fract(p.y * 2.5));
          if (uK < .5) { for (int k = 0; k < 3; k++) { float a = float(k), y = uS.y * (.24 + .22 * a) + (n1(p.x * 1.7 + uT * .35 + a * 17.) - .5) * uS.y * .30; vec3 q = k == 0 ? vec3(.2, .8, 1.) : k == 1 ? vec3(.4, 1., .5) : vec3(1., .75, .15); c += q * (ln(p.y - y, .035) + .10 * step(p.y, y) * p.y / uS.y); } }
          else if (uK < 1.5) { float i = floor(p.x / .25), h = (.25 + .6 * n1(i * 1.3 + uT * .3)) * uS.y; c = mix(c, mix(vec3(.1, .8, .6), vec3(.6, 1., .4), v.y), step(p.y, h) * step(.06, mod(p.x, .25)) * step(.12, e.x)); }
          else { vec2 q = p - uS * .5; float r = length(q), a = atan(q.x, q.y) / 6.2832 + .5; c += mix(vec3(.16, .10, .3), vec3(1., .45, .65), step(a, .62 + .12 * sin(uT * .5))) * smoothstep(.03, .0, abs(r - .46) - .07) * 1.2 + vec3(.4, 1., .7) * smoothstep(.02, 0., r - .16 - .03 * sin(uT * 2.)); }
          c *= smoothstep(0., .06, min(e.x, e.y)); gl_FragColor = vec4(c * 1.35, 1.); }` })); m.rotation.y = Math.PI / 2; m.position.copy(V(-6.83, 16 + (y0 + y1) / 2, (z0 + z1) / 2)); live[5].add(m); };
      panel(-6.2, -2.7, 1.6, 4.5, 0); panel(-2.1, -.3, 1.6, 2.8, 1); panel(-2.1, -.3, 3.3, 4.5, 2);

      let grown = 1;
      return (T, dt, s) => {
        outer.visible = s.out || s.t < 1 || s.room < 2;
        /* 커서: 잎이 비켜난다. 천천히 살아나고 천천히 가라앉는다 */
        if (s.aim) { ray.setFromCamera(new Vector2(s.aim[0], s.aim[1]), cam); wind.uRo.value.copy(ray.ray.origin); wind.uRd.value.lerp(ray.ray.direction, Math.min(1, dt * 7)).normalize(); } wind.uPo.value += ((s.aim ? 1 : 0) - wind.uPo.value) * Math.min(1, dt * 3);
        { const u = T * .09, x = -.4 + Math.sin(u) * 1.1, d = Math.cos(u) >= 0 ? 0 : Math.PI; cart.position.copy(V(x, -1.75, 0)); cart.rotation.y = 0; wheels.forEach(w => { w.rotation.y = -x * 5; }); eye.position.y = 1.4 + Math.sin(T * 1.4) * .02; eye.position.x = d ? -.62 + 1.24 : .62; for (let n = 0; n < 12; n++) { O.matrix.copy(loadM[n]); O.matrix.elements[12] += x; O.matrix.elements[14] += 1.75; load.setMatrixAt(n, O.matrix); } load.instanceMatrix.needsUpdate = true; cartS.position.copy(V(x, -1.75, .012)); }
        fish.forEach(({ g, t }, k) => { const a = T * (.16 + k * .02) + k * 2.3, p = q => [16 + Math.sin(q) * 5.2, -1.45 + (k % 3 - 1) * 1.1 + Math.sin(q * 2 + k) * 1.5], [x, y] = p(a), [x2, y2] = p(a + .02); g.position.copy(V(x, clamp(y, -5.6, 1.8), -.42)); g.rotation.y = Math.atan2(y2 - y, x2 - x); t.rotation.y = Math.sin(T * 5 + k) * .5; });
        { const y = -.3 + Math.sin(T * .13) * 4.6, z = 2.6 + Math.sin(T * .31) * 1.5; mast.position.copy(V(35.85, y, 3.4)); bot.position.copy(V(35.85, y, z)); lens.position.copy(V(36.04, y, z)); scan.position.copy(V(36.6, y, z - .2 + Math.sin(T * 2.2) * .18)); }
        for (let k = 0; k < 9; k++) { const u = (T * .05 + k / 9) % 1; O.position.copy(V(32 - .6 - u * 5.9, 21.25 + ((k * .37) % 1 - .5) * .7, 1.22)); O.rotation.set(0, k * 2.1, .5 + k); O.scale.setScalar(.24 * sm(0, .05, u) * sm(1, .95, u) + .001); O.updateMatrix(); belt.setMatrixAt(k, O.matrix); } belt.instanceMatrix.needsUpdate = true;
        dr.position.copy(V(15.2 + Math.sin(T * .22) * 3.0, 18.0 + Math.sin(T * .31) * .5, 4.75 + Math.sin(T * .8) * .08)); dr.rotation.set(Math.sin(T * .6) * .03, Math.sin(T * .15) * .5, -Math.cos(T * .22) * .07);
        { const g = s.to === 5 && s.t < 1 ? mix(.25, 1, sm(.3, 1, s.t)) : 1; if (g !== grown) { grown = g; sprout.getMatrixAt(0, O.matrix); O.matrix.decompose(O.position, O.quaternion, O.scale); O.scale.setScalar(1.25 * g); O.updateMatrix(); sprout.setMatrixAt(0, O.matrix); sprout.instanceMatrix.needsUpdate = true; } }
        moons.forEach((m, k) => { const a = T * .32 + k * 1.571, x = Math.cos(a) * 2.25, y = Math.sin(a) * 2.25; m.position.copy(V(-2.8 + x, 18.8 + y * Math.cos(.18), 2.7 + y * Math.sin(.18))); });
      };
    },
  });
})();
