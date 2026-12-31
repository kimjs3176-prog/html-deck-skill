/* 색의 방(3D) — 카메라·반사·물·화면 다듬기는 engine/rooms3d.js 에 있고, 여기에는 이 집에만 있는 것(색·움직이는 소품)을 둔다. 묶는 법: scripts/build_three.sh
   방의 모양과 벽에 번지는 빛은 블렌더(tools/spaces/rooms.py), 공이 쌓이는 움직임과 물빛은 C++(tools/spaces/sim.cpp) */
import {
  Mesh, SphereGeometry, TorusGeometry, InstancedMesh,
} from 'three';
import { rooms3d } from '../../engine/rooms3d.js';

(function () {
  rooms3d({
    assets: window.SPACES_ASSETS,
    hole: [[.5, -.5], [16, 0], [31.4, .6], [33.6, 17.1], [16, 17], [-3.3, 19.3]], expo: [.76, .92, 1.12, .74, 1.0, 1.2],
    sky: `vec3 skyC(vec3 d){ float h = clamp(d.y, 0., 1.); vec3 c = mix(vec3(1.05, .92, 1.12), vec3(.36, .66, 1.25), smoothstep(-.02, .35, h)); return mix(c, vec3(.16, .36, .95), smoothstep(.3, 1., h)); }`,
    /* 노랑 방에 쏟아지는 공 */
    pile({ shine, hex, BN }) {
      const PAL = ['#FFE04A', '#FF3D6E', '#2F6BFF', '#FFFFFF', '#17C98B', '#8A3BFF', '#FF8A1F'].map(hex), pile = new InstancedMesh(new SphereGeometry(1, 32, 20), Object.assign(shine(3, '#ffffff', { envMapIntensity: .75, emissiveIntensity: .62 }), { onBeforeCompile(s) { s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance *= vColor;'); } }), BN); for (let i = 0; i < BN; i++) pile.setColorAt(i, PAL[(i * 5 + (i >> 2)) % 7]); return pile;
    },
    build({ add, blob, shine, ball, live, V, clamp, mix, sm }) {
  /* 0 산호: 계단을 통통 내려오는 공 */
  const hop = add(0, ball, shine(0, '#FFC21A'), 0, 0, 0, .34), hopS = blob(0, 0, 0, 0, .7); add(0, ball, shine(0, '#FF4FA0'), 5.2, 5.2, 2.0, .9); add(0, ball, shine(0, '#FFFFFF', { metalness: 1, roughness: .06 }), -5.9, -5.7, 5.32, .7); blob(0, -5.9, -5.7, 4.62, 1.1); blob(0, 5.2, 5.2, 1.1, 1.15);
  const tube = new TorusGeometry(.62, .25, 24, 64), floats = [['#FF4F7B', 12.3, -3.6], ['#FFE04A', 19.9, -3.2], ['#FFFFFF', 15.4, -4.4]].map(([c, x, y], k) => { const m = add(1, tube, shine(1, c), x, y, -.02); m.rotation.x = Math.PI / 2; m.userData = { x, y, k }; return m; });
  /* 2 자홍: 나선을 따라 오르는 공 */
  const climb = [0, 1, 2].map(k => add(2, ball, shine(2, ['#FFD23F', '#FFFFFF', '#5B2BFF'][k], k === 1 ? { metalness: 1, roughness: .05 } : {}), 0, 0, 0, .3));
  add(2, ball, shine(2, '#5B2BFF'), 27.2, 4.9, 1.05, 1.05); blob(2, 27.2, 4.9, 0, 1.5);
  /* 4 에메랄드: 겹고리 */
  const ring = [1.55, 1.2, .86].map((r, k) => { const m = new Mesh(new TorusGeometry(r, .075, 20, 120), shine(4, ['#FFD23F', '#FFFFFF', '#FF6A3D'][k], { metalness: .9, roughness: .14 })); m.position.copy(V(16, 17.6, 2.75)); live[4].add(m); return m; }), core = add(4, ball, shine(4, '#FF4F7B'), 16, 17.6, 2.75, .42); blob(4, 16, 17.6, .5, 1.45);
  /* 5 보라: 제단 위의 공과 위성 */
  const orb = add(5, ball, shine(5, '#FFFFFF', { metalness: 1, roughness: .07 }), -2.8, 18.8, 3.5, 1.0), moons = ['#FF4FA0', '#FFE04A', '#19D3E6', '#FF6A3D'].map((c, k) => add(5, ball, shine(5, c), 0, 0, 0, .2 + .05 * k)); blob(5, -2.8, 18.8, 2.1, 1.1);
  return TP => {
    { const n = 11, u = (TP * 1.35) % (n + 3), k = Math.floor(u), f = u - k, step = j => j < 0 ? [-5.6, 4.62] : j < n ? [-4.4 + j * .95, .42 * (n - j)] : [5.6 + (j - n + .4) * .9, 0], a = step(k - 1), b = step(k), y = mix(a[1], b[1], f) + 4 * f * (1 - f) * .62, q = u > n + 1.6 ? clamp((n + 2.4 - u) * 1.3) : clamp(u * 3); hop.position.copy(V(Math.min(mix(a[0], b[0], f), 6.5), -5.6, y + .34)); hop.scale.setScalar(.34 * q + .001); const g = f < .5 ? a : b; hopS.position.copy(V(Math.min(mix(a[0], b[0], f), 6.5), -5.6, g[1] + .015)); hopS.scale.setScalar((.75 - .3 * 4 * f * (1 - f)) * q + .001); }
    floats.forEach(m => { const { x, y, k } = m.userData; m.position.copy(V(x + Math.sin(TP * .16 + k * 2) * .5, y + Math.cos(TP * .13 + k) * .35, -.03 + Math.sin(TP * 1.1 + k * 2) * .035)); m.rotation.set(Math.PI / 2 + Math.sin(TP * .9 + k) * .05, Math.sin(TP * .7 + k) * .05, TP * .12 + k); });
    climb.forEach((m, k) => { const u = (TP * .055 + k / 3) % 1, a = 2.6 + .2 + u * 23 * .33; m.position.copy(V(35.1 + 1.9 * Math.cos(a), -3.3 + 1.9 * Math.sin(a), .28 * (u * 23 + 1) + .3 + Math.abs(Math.sin(u * 23 * Math.PI)) * .22)); m.scale.setScalar(.3 * sm(0, .03, u) * sm(1, .96, u) + .001); });
    ring.forEach((m, k) => m.rotation.set(TP * (.35 + k * .13) + k, TP * (.28 - k * .17), k)); core.position.y = 2.75 + Math.sin(TP * .9) * .06;
    orb.position.y = 3.45 + Math.sin(TP * .7) * .10; moons.forEach((m, k) => { const a = TP * (.5 - k * .07) + k * 1.7, r = 1.7 + k * .42; m.position.copy(V(-2.8 + Math.cos(a) * r, 18.8 + Math.sin(a) * r, 3.45 + Math.sin(a * 1.3 + k) * .5)); });
  };
    },
  });
})();
