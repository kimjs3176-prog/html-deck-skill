/* 한 길을 따라가는 3D 배경의 뼈대(cave · clockwork · leaf · meadow). 카메라 길, 장 이동, 여는 움직임, 빛 번짐과 색 마무리, 녹화·내보내기 신호(deckHold 들)를 맡는다.
   쓰는 법: const K = rig('canvas id', {fov}); K.scene 에 장면을 짓고 K.run('xWorld', {path, step, before}) */
import { WebGLRenderer, Scene, PerspectiveCamera, WebGLRenderTarget, HalfFloatType, LinearFilter, ShaderMaterial, Mesh, PlaneGeometry, Vector2, Vector3, PCFSoftShadowMap, DepthTexture } from 'three';
export const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), mix = (a, b, t) => a + (b - a) * t, ss = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
export const seeded = s => () => (s = (s * 16807) % 2147483647) / 2147483647;
/* 3차원 잡음 */
const hash = (x, y, z) => { let h = (x * 374761393 + y * 668265263 + z * 1440662683) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967295; };
export const noise = (x, y, z) => { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), e = t => t * t * (3 - 2 * t), u = e(x - i), v = e(y - j), w = e(z - k), c = (a, b, d) => hash(i + a, j + b, k + d); return mix(mix(mix(c(0, 0, 0), c(1, 0, 0), u), mix(c(0, 1, 0), c(1, 1, 0), u), v), mix(mix(c(0, 0, 1), c(1, 0, 1), u), mix(c(0, 1, 1), c(1, 1, 1), u), v), w); };
export const fbm = (x, y, z, n = 4) => { let s = 0, a = .5; for (let i = 0; i < n; i++) { s += a * noise(x, y, z); x = x * 2.03 + 3.1; y = y * 2.03 + 7.7; z = z * 2.03 + 1.3; a *= .5; } return s; };
const cr = (a, b, c, d, t) => .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);

export function rig(id, o = {}) {
  const cv = document.getElementById(id); if (!cv) return null;
  if (document.documentElement.classList.contains('flat') || new URLSearchParams(location.search).has('flat')) { cv.style.display = 'none'; return null; }
  let R; try { R = new WebGLRenderer({ canvas: cv, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }); } catch (e) { console.warn('WebGL 없음 — 바탕색만 둔다', e); cv.style.display = 'none'; return null; }
  const W = 1920, H = 1080, RM = matchMedia('(prefers-reduced-motion: reduce)').matches, scene = new Scene(), cam = new PerspectiveCamera(o.fov || 46, W / H, .1, o.far || 400);
  R.setPixelRatio(1); R.autoClear = false; if (o.shadow) { R.shadowMap.enabled = true; R.shadowMap.type = PCFSoftShadowMap; }
  const RT = (w, h, q = {}) => new WebGLRenderTarget(w, h, { type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false, ...q });
  /* o.dof: 접사 사진처럼 초점 밖을 흐린다(K.focus 초점 거리, K.aper 흐림 세기) */
  const main = RT(W, H, { depthBuffer: true, samples: 4, ...(o.dof ? { depthTexture: new DepthTexture(W, H) } : {}) }), d1 = o.dof ? RT(960, 540) : null, b1 = RT(480, 270), b2 = RT(480, 270), c1 = RT(120, 68), c2 = RT(120, 68), quad = new Mesh(new PlaneGeometry(2, 2)), qs = new Scene(), qc = new PerspectiveCamera(); quad.frustumCulled = false; qs.add(quad);
  const pass = (fs, u) => new ShaderMaterial({ uniforms: u, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'varying vec2 vUv;' + fs, depthTest: false, depthWrite: false }), draw = (m, to) => { quad.material = m; R.setRenderTarget(to); R.render(qs, qc); };
  const mDof = o.dof && pass(`uniform sampler2D uA, uZ; uniform float uF, uP, uN, uR; uniform vec2 uPx; float dist(vec2 p){ float d = texture2D(uZ, p).r; return uN * uR / (uR - d * (uR - uN)); } float coc(float z){ return clamp((1. - uF / z) * uP, -1., 1.); }
    void main(){ float z0 = dist(vUv), c0 = coc(z0), R = 15.; vec3 s = min(texture2D(uA, vUv).rgb, vec3(6.)); float w = 1., nr = 0., j = fract(52.9829 * fract(dot(gl_FragCoord.xy, vec2(.06711, .00584)))) * 6.283; for (int i = 1; i < 44; i++){ float f = float(i), r = sqrt(f / 44.) * R; vec2 q = vUv + vec2(cos(f * 2.39996 + j), sin(f * 2.39996 + j)) * r * uPx; float z = dist(q), c = coc(z), k = smoothstep(r - 1.5, r + .5, (z > z0 + .2 ? min(abs(c), abs(c0)) : abs(c)) * R); s += min(texture2D(uA, q).rgb, vec3(6.)) * k; w += k; if (c < -.08) nr += k; } gl_FragColor = vec4(s / w, clamp(max(abs(c0) * 2.2, nr / 44. * 2.4), 0., 1.)); }`, { uA: { value: main.texture }, uZ: { value: main.depthTexture }, uF: { value: 10 }, uP: { value: .5 }, uN: { value: .1 }, uR: { value: o.far || 400 }, uPx: { value: new Vector2(1 / 960, 1 / 540) } });
  const mPick = pass('uniform sampler2D uA; void main(){ vec3 c = min(texture2D(uA, vUv).rgb, vec3(8.)); float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(.55, 1.6, l), 1.); }', { uA: { value: main.texture } });
  const mBlur = pass('uniform sampler2D uA; uniform vec2 uD; void main(){ vec3 c = texture2D(uA, vUv).rgb * .227; c += (texture2D(uA, vUv + uD * 1.385).rgb + texture2D(uA, vUv - uD * 1.385).rgb) * .316; c += (texture2D(uA, vUv + uD * 3.23).rgb + texture2D(uA, vUv - uD * 3.23).rgb) * .0703; gl_FragColor = vec4(c, 1.); }', { uA: { value: null }, uD: { value: new Vector2() } });
  const blur = (a, b, x, y) => { mBlur.uniforms.uA.value = a.texture; mBlur.uniforms.uD.value.set(x / a.width, y / a.height); draw(mBlur, b); };
  const mOut = pass(`uniform sampler2D uA, uB, uC, uG; uniform float uE, uS, uDo, uSo; void main(){ vec3 c = texture2D(uA, vUv).rgb; if (uDo > .5){ vec2 e = vec2(.9 / 960., .9 / 540.); vec4 g = .25 * (texture2D(uG, vUv + e) + texture2D(uG, vUv - e) + texture2D(uG, vUv + vec2(e.x, -e.y)) + texture2D(uG, vUv + vec2(-e.x, e.y))); c = mix(c, g.rgb, g.a); } c += (texture2D(uB, vUv).rgb * .45 + texture2D(uC, vUv).rgb * .55) * (1. - .97 * uSo); vec2 q = vUv - .5; c *= (1. - dot(q, q) * .8 * (1. - .8 * uSo)) * uE; float hi = dot(c, vec3(.3, .59, .11)); c = mix(c, vec3(hi) * vec3(1.06, 1., .90), smoothstep(.9, 5., hi) * .55); c = uSo > .5 ? c / pow(1. + pow(max(c, 0.), vec3(7.)), vec3(1. / 7.)) : c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14); float l = dot(c, vec3(.3, .59, .11)); c = mix(vec3(l), c, uS); c = pow(clamp(c, 0., 1.), vec3(1. / 2.2)); c = mix(c, c * c * (3. - 2. * c), .55 * uSo); c += (fract(sin(dot(gl_FragCoord.xy, vec2(41.31, 289.13))) * 21341.71) - .5) / 200.; gl_FragColor = vec4(c, 1.); }`, { uG: { value: d1 && d1.texture }, uDo: { value: d1 ? 1 : 0 }, uSo: { value: o.soft ? 1 : 0 }, /* o.soft: 정한 색을 그대로 살리는 파스텔용 톤 */ uA: { value: main.texture }, uB: { value: b1.texture }, uC: { value: c1.texture }, uE: { value: o.exposure || 1 }, uS: { value: o.saturation || 1.08 } });
  const K = { R, W, H, RM, scene, cam, RT, T: 40, p: 0, rise: 1, res: 1, live: 0, px: .5, py: .5, focus: 10, aper: .5 };
  K.run = (name, { path, step, before, sized, rise }) => {
    const LN = path.length - 1, S = { p: 0, rise: 1 }, dir = new Vector3(), pos = new Vector3(), vt = new Vector3(); let last = performance.now(), paused = false, off = 0, offT = 0, liveT = 0, a1 = 0, a2 = 0, u1 = 1, u2 = 1, res = 0, tw = null;
    const along = (f, n) => { f = clamp(f, 0, LN); const m = Math.min(LN - 1, Math.floor(f)), q = k => path[clamp(m + k, 0, LN)][n]; return cr(q(-1), q(0), q(1), q(2), f - m); };
    function aim(k) {
      a1 += (S.p - a1) * k; a2 += (a1 - a2) * k; u1 += (S.rise - u1) * k; u2 += (u1 - u2) * k; const f = clamp(a2) * LN, u = 1 - u2, d = rise || [0, 0, 0, 0, 0], g = n => along(f, n) + d[n] * u, a = g(3) * Math.PI / 180, e = g(4) * Math.PI / 180;
      K.p = clamp(a2); K.rise = u2; pos.set(g(0), g(1), g(2)); dir.set(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)); cam.position.copy(pos); cam.lookAt(vt.copy(pos).add(dir)); cam.setViewOffset(W, H, -W * off, 0, W, H); cam.updateMatrixWorld();
    }
    function size() { const k = clamp((window.deckRes || 1) * (window.deckQ ? .6 : 1), .1, 1); if (k === res) return; res = K.res = k; const w = Math.round(W * k), h = Math.round(H * k); R.setSize(w, h, false); main.samples = window.deckQ ? 0 : 4; main.setSize(w, h); if (d1) { d1.setSize(Math.max(2, w >> 1), Math.max(2, h >> 1)); mDof.uniforms.uPx.value.set(1 / 960, 1 / 540); } [b1, b2].forEach(t => t.setSize(Math.max(2, w >> 2), Math.max(2, h >> 2))); [c1, c2].forEach(t => t.setSize(Math.max(2, w >> 4), Math.max(2, h >> 4))); if (sized) sized(w, h, k); }
    function paint() {
      size(); if (window.deckLayer === 'key') { R.setRenderTarget(null); R.setClearColor(0, 1); R.clear(); return; }      /* 따로 떼어 낼 빛 층이 없다 */
      if (before) before(); R.setRenderTarget(main); R.setClearColor(0, 1); R.clear(); R.render(scene, cam); if (d1) { mDof.uniforms.uF.value = K.focus; mDof.uniforms.uP.value = K.aper; draw(mDof, d1); }
      draw(mPick, b1); blur(b1, b2, 1, 0); blur(b2, b1, 0, 1); blur(b1, c2, 1.5, 0); blur(c2, c1, 0, 1.2); blur(c1, c2, 1.5, 0); blur(c2, c1, 0, 1.5); draw(mOut, null);
    }
    function render(now) {
      const dt = clamp((now - last) / 1000, 0, .05); last = now; K.T += RM ? dt * .2 : dt; if (!window.deckLayer) { off += (offT - off) * (1 - Math.exp(-dt * 2.4)); aim(1 - Math.exp(-dt * 6)); }
      K.live += (liveT - K.live) * Math.min(1, dt * 2.5); step(RM ? dt * .2 : dt); if (!window.deckSkip) paint();
    }
    const again = () => { last = performance.now(); render(last); }, show = () => { cv.style.opacity = 1; }, snap = () => { a1 = a2 = S.p; u1 = u2 = S.rise; off = offT; aim(1); };
    function loop(now) { requestAnimationFrame(loop); if (document.hidden || paused || window.deckHold) { last = now; return; } render(now); }
    window.deckDraw = paint; addEventListener('deck-quality', () => { res = 0; size(); if (window.deckHold) again(); }); addEventListener('deck-hold', () => again());
    window[name] = {
      /* p 진행도 0~1, wide 장면을 크게 보이는 장. 내용 장은 볼거리를 오른쪽으로 조금 민다 */
      go(p, wide, instant, n) {
        offT = wide ? .05 : .12; if (tw) { tw.kill(); tw = null; } const far = Math.abs(p - S.p) * ((n || 16) - 1) > 3.2; show();
        if (instant || RM || !window.gsap || window.deckHold) { S.p = p; S.rise = 1; snap(); if (window.deckHold) again(); return; }
        if (far) { cv.style.transition = 'none'; tw = gsap.timeline().to(cv, { opacity: 0, duration: .4, ease: 'sine.inOut' }).add(() => { S.p = p; snap(); }).to(cv, { opacity: 1, duration: .8, ease: 'sine.inOut' }); return; }
        tw = gsap.to(S, { p, duration: 4.4, ease: 'sine.inOut', overwrite: true });
      },
      enter(dur) { if (!window.gsap || RM) return null; S.rise = 0; snap(); return gsap.to(S, { rise: 1, duration: dur, ease: 'sine.inOut' }); },
      put(p, r = 1) { S.p = p; S.rise = r; offT = off = .05; snap(); },      /* 녹화용: 길 위의 한 자리에 바로 세운다 */
      pointer(x, y) { K.px = x; K.py = y; liveT = 1; }, rest() { liveT = 0; }, pause(on) { paused = !!on; }, step(d) { last = 0; render(d * 1000); },
      get at() { return { p: S.p, cam: cam.position.toArray(), dir: cam.getWorldDirection(new Vector3()).toArray(), floor: -99, ready: K.ready !== false, ...(K.info ? K.info() : {}) }; },
    };
    snap(); requestAnimationFrame(loop);
  };
  return K;
}
