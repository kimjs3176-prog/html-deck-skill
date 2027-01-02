/* 행성 항해: 줌 캔버스(themes/zoom/bg.js) 위에 얹는 확장.
   - 묶음(단원) = 행성: 둥근 행성 + 대기 빛 + 궤도선(내용 장이 궤도의 정거장), 짝수 번째 행성엔 고리
   - 행성 겉모습(소용돌이·구름·운석 구덩이)과 가운데(표지)의 나선 은하는 미리 계산한 그림(planets.js ← tools/voyage).
     공 모양·빛·고리 그림자·자전은 WebGL 로 그림. WebGL 이 없거나 느리면 CSS 행성 또는 멈춘 행성으로 남음
   - 별 세 겹이 카메라와 함께 깊이에 따라 다르게 흐름(시차). 먼 항해 땐 별빛이 길게 늘어남(warp)
   - 항해 중엔 화면 가운데에 빛나는 배(혜성 머리)가 진행 방향을 향해 꼬리를 끌며 감 */
(function () {
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let ship = null, pz = null, layers = [], lx = null, ly = null, lt = 0, vx = 0, vy = 0, moving = 0, warpT = null;
  const $ = s => document.querySelector(s);
  /* ---------- 행성 그리기 ---------- */
  const AS = window.VOYAGE_ASSETS, LIST = [];
  const FS = `precision highp float; uniform sampler2D uT; uniform vec2 uE; uniform vec3 uC; uniform float uK, uR, uA, uPx; varying vec2 v;
    const vec3 L = vec3(-.60, .50, .62);
    float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
    float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
    float pane(vec2 u, float k){ float n = uK < .5 ? 2. : 4.; return texture2D(uT, vec2(u.x, (k + clamp(u.y, .002, .998)) / n)).r; }
    /* 고리: 반지름마다 짙기가 다른 가는 띠 */
    float ring(float r){ if (r < 1.32 || r > 2.12) return 0.; float d = .35 + .4 * vn(vec2(r * 26., 3.)) + .35 * vn(vec2(r * 90., 7.)); d *= 1. - .85 * smoothstep(.025, .0, abs(r - 1.79)); d *= mix(.35, 1., smoothstep(1.45, 1.56, r)); return clamp(d, 0., 1.) * smoothstep(1.32, 1.36, r) * smoothstep(2.12, 2.06, r); }
    void main(){
      vec2 p = v * uE; float r = length(p); vec3 l = normalize(L), up = normalize(vec3(.27, .93, .26)); vec4 o = vec4(0.);
      vec3 lite = mix(uC, vec3(1., .97, .92), .62), deep = uC * uC * .20;
      if (r < 1.) {
        vec3 n = vec3(p, sqrt(1. - r * r)), e = normalize(cross(up, vec3(0., 0., 1.))), f = cross(e, up);
        vec3 q = vec3(dot(n, e), dot(n, up), dot(n, f)); vec2 u = vec2(fract(atan(q.x, q.z) / 6.28318 + uA), .5 - asin(clamp(q.y, -1., 1.)) / 3.14159);
        float t = pane(u, 0.), k = pane(u, 1.); vec3 N = n, c; float sp = 0., cl = 0.;
        if (uK > .5) { vec3 te = normalize(cross(up, n)), tn = cross(n, te); vec2 g = vec2(pane(u, 2.), pane(u, 3.)) * 2. - 1.; g *= step(.06, dot(g, g) * 9.); N = normalize(n - (te * g.x - tn * g.y) * (uK > 1.5 ? .95 : .8)); }
        if (uK < .5) { t = clamp((t - .5) * 1.25 + .5 + (vn(u * vec2(900., 1500.)) - .5) * .035, 0., 1.); c = mix(mix(deep * 1.5, uC * .85, smoothstep(.05, .5, t)), lite, smoothstep(.45, .95, t)); c = mix(c, c * mix(vec3(.75, .8, 1.15), vec3(1.2, .95, .75), k), .55); }
        else if (uK < 1.5) { float land = smoothstep(.47, .52, t), ice = smoothstep(.9, .97, t); cl = pane(vec2(fract(u.x + uA * .35), u.y), 1.);
          vec3 sea = mix(deep * .55, uC * .62, smoothstep(.0, .42, t)), soil = mix(mix(uC, vec3(.20, .30, .12), .72) * .55, vec3(.62, .52, .36), smoothstep(.56, .92, t)); c = mix(mix(sea, soil, land), vec3(.92, .96, 1.), ice);
          sp = (1. - land) * (1. - cl); float sh = pane(vec2(fract(u.x + uA * .35 + .004), u.y - .005), 1.); c *= 1. - .45 * sh; c = mix(c, vec3(1.), clamp(cl * 1.05, 0., .96)); N = normalize(mix(N, n, cl)); }
        else { t *= .9 + .2 * vn(u * vec2(1400., 700.)); c = mix(deep * 1.4, uC * .8, smoothstep(.08, .42, t)); c = mix(c, lite, smoothstep(.36, .78, t) * .8); c = mix(c, lite * 1.05, k * .55); }
        float nl = dot(n, l), d = max(dot(N, l), 0.) * smoothstep(-.10, .22, nl), sd = 1.;
        if (uR > .5) { float h = -dot(n, up) / dot(l, up); if (h > 0.) sd = 1. - .72 * ring(length(n + l * h)); }
        vec3 col = c * (d * sd * 1.42 + .035) + uC * .018;
        col += sp * vec3(1., .95, .85) * pow(max(dot(reflect(-l, n), vec3(0., 0., 1.)), 0.), 60.) * .7 * sd;
        float fr = pow(1. - n.z, 2.6), day = smoothstep(-.25, .5, nl); col = mix(col, mix(uC, vec3(.75, .88, 1.), .35) * (.06 + 1.15 * day), fr * (uK > 1.5 ? .30 : .72));
        col = 1. - exp(-col * 1.55); o = vec4(pow(col, vec3(1. / 1.9)), 1.) ; o *= smoothstep(1., 1. - 2.5 / uPx, r);
      }
      { vec2 s = p / max(r, .001); float day = smoothstep(-.75, .8, dot(s, normalize(l.xy))), h = max(r - 1., 0.); float a = r < 1. - 2.5 / uPx ? 0. : (exp(-h * 26.) * .75 + exp(-h * 8.) * .26) * day * smoothstep(uE.y, 1.05, r); vec4 g = vec4(mix(uC, vec3(1.), .28) * a, a); o = o + g * (1. - o.a); }
      if (uR > .5) { /* 고리 평면과 만나는 점 */
        float z = -(p.x * up.x + p.y * up.y) / up.z; vec3 w = vec3(p, z); float a = ring(length(w)) * .86; if (a > 0. && (r > 1. || z > 0.)) {
          float b = dot(w, l), m = length(w - l * b), sh = b < 0. ? smoothstep(.96, 1.03, m) : 1.; vec3 c = mix(uC, vec3(1., .96, .9), .55) * (.10 + .95 * sh) * (.75 + .4 * vn(vec2(length(w) * 60., 1.))); o = vec4(min(c, 1.) * a, a) + o * (1. - a); } }
      gl_FragColor = o; }`;
  window.VOYAGE_FS = FS;      // 3D 장면(world.src.js)도 같은 행성을 그린다
  let G = null, spin = 0;
  function engine() {
    if (G) return G;
    const cv = document.createElement('canvas'), gl = cv.getContext('webgl', { alpha: true, premultipliedAlpha: true, preserveDrawingBuffer: true }); if (!gl) return null;
    const pr = gl.createProgram();
    for (const [t, s] of [[gl.VERTEX_SHADER, 'attribute vec2 a; varying vec2 v; void main(){ v = a; gl_Position = vec4(a, 0., 1.); }'], [gl.FRAGMENT_SHADER, FS]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) { console.warn('행성 셰이더', gl.getShaderInfoLog(h)); return null; } gl.attachShader(pr, h); }
    gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return null; gl.useProgram(pr);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.bindAttribLocation(pr, 0, 'a');
    const at = gl.getAttribLocation(pr, 'a'); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
    const U = {}; ['uE', 'uC', 'uK', 'uR', 'uA', 'uPx'].forEach(n => { U[n] = gl.getUniformLocation(pr, n); });
    return (G = { cv, gl, U, tex: [] });
  }
  function texture(k) {
    const { gl, tex } = G; if (tex[k]) return tex[k];
    return (tex[k] = new Promise((ok, no) => { const im = new Image(); im.onload = () => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, gl.LUMINANCE, gl.UNSIGNED_BYTE, im);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); ok(t); }; im.onerror = no; im.src = AS.k[k]; }));
  }
  function draw(o) {
    const { cv, gl, U } = G, w = o.cv.width, h = o.cv.height;
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    gl.viewport(0, 0, w, h); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.bindTexture(gl.TEXTURE_2D, o.t);
    gl.uniform2f(U.uE, o.ex, o.ey); gl.uniform3fv(U.uC, o.c); gl.uniform1f(U.uK, o.k); gl.uniform1f(U.uR, o.ring ? 1 : 0); gl.uniform1f(U.uA, o.a + spin); gl.uniform1f(U.uPx, h / 2 / o.ey);
    gl.drawArrays(gl.TRIANGLES, 0, 3); o.x.globalCompositeOperation = 'copy'; o.x.drawImage(cv, 0, 0);
  }
  const rgb = c => { const x = document.createElement('canvas').getContext('2d'); x.fillStyle = c; x.fillRect(0, 0, 1, 1); return Array.from(x.getImageData(0, 0, 1, 1).data).slice(0, 3).map(v => Math.pow(v / 255, 2.0)); };
  function planet(el, g, D, kind, ringed) {
    if (!AS || !engine()) return;
    const ex = ringed ? 2.25 : 1.32, ey = ringed ? 1.32 : 1.32, px = 560, cv = document.createElement('canvas'); cv.className = 'ball'; cv.width = Math.round(ex * 2 * px); cv.height = Math.round(ey * 2 * px);
    cv.style.width = D * ex + 'px'; cv.style.height = D * ey + 'px'; cv.setAttribute('aria-hidden', 'true');
    const o = { cv, x: cv.getContext('2d'), ex, ey, k: kind, ring: ringed, a: (g.no * .37) % 1, c: rgb(getComputedStyle(el).getPropertyValue('--c').trim() || g.c) };
    texture(kind).then(t => { o.t = t; draw(o); el.insertBefore(cv, el.querySelector('.orbit').nextSibling); el.classList.add('real'); LIST.push(o); }).catch(() => {});
  }
  /* 자전: 화면에 보이는 행성만, 비행 중에는 쉼. 한 번 그리는 데 오래 걸리는 PC 에서는 멈춘 그림으로 둠 */
  let last = 0, slowN = 0;
  function turn(now) {
    if (slowN > 3) return;
    requestAnimationFrame(turn);
    if (now - last < 48) return;
    const dt = Math.min(.1, (now - last) / 1000); last = now;
    if (document.hidden || window.deckHold || window.deckSkip || window.deckQ || moving || (pz && pz.classList.contains('sky') && !document.documentElement.classList.contains('pz-over'))) return;
    spin += dt * .0022;
    for (const o of LIST) { const r = o.cv.getBoundingClientRect(); if (r.right < 0 || r.bottom < 0 || r.left > innerWidth || r.top > innerHeight || r.width < 60) continue;
      const t = performance.now(); draw(o); G.gl.readPixels(0, 0, 1, 1, G.gl.RGBA, G.gl.UNSIGNED_BYTE, new Uint8Array(4)); if (performance.now() - t > 30) slowN++; else slowN = Math.max(0, slowN - .2); if (slowN > 3) return; }
  }
  window.PZX = {
    colors: ['#FF7A45', '#3FA9F5', '#B57BFF', '#34D399', '#F5C542', '#F0567A'],
    slow: 1.15,
    bubble(el, g) {
      const w = parseFloat(el.style.width), h = parseFloat(el.style.height), D = Math.min(w, h) * .6;
      const kind = (g.no - 1) % 3, ringed = g.no % 2 === 0;
      el.classList.add('vp', 'k' + kind);
      el.insertAdjacentHTML('afterbegin',
        `<i class="orbit"></i>${ringed ? '<i class="pring back"></i>' : ''}<i class="pl" style="width:${D}px;height:${D}px"><i class="tex"></i><i class="sh"></i></i>${ringed ? '<i class="pring front"></i>' : ''}`);
      el.style.setProperty('--D', D + 'px');
      planet(el, g, D, kind, ringed);
    },
    ready(F) {
      const w = document.getElementById('world');
      const sun = document.createElement('i'); sun.className = 'core'; w.prepend(sun);
      if (AS) { const m = document.createElement('i'); m.style.backgroundImage = `url(${AS.galaxy})`; sun.append(m); sun.classList.add('real'); }
      /* 3D 장면에 여정을 알려 준다: 단원(항성계) 수와, 장마다 몇 번째 항성계의 몇 번째 자리인지 */
      if (window.voyageWorld) { const n = F.reduce((m, f) => Math.max(m, f.g ? f.g.no : 0), 0), seen = {}; const at = F.map((f, i) => { const q = f.s.dataset.layout === 'ending' ? n + 1 : f.g ? f.g.no : 0; seen[q] = (seen[q] === undefined ? -1 : seen[q]) + 1; return { q, j: seen[q] }; }); voyageWorld.plan(n, i => at[i] || at[0]); }
      if (!RM) requestAnimationFrame(turn);
      pz = $('#pz'); if (window.voyageWorld) pz.classList.add('sky'); ship = $('#ship'); layers = Array.from(document.querySelectorAll('#pz .stars'));
    },
    frame(cam) {
      if (!layers.length) return;
      /* 별 시차: 가까운 층일수록 많이 움직이고, 멀어질수록(배율↑) 촘촘해짐 */
      const z = Math.pow(cam.s, .35);
      layers.forEach((L, k) => {
        const f = [.02, .05, .11][k], sz = [420, 620, 900][k] / z;
        L.style.backgroundPosition = `${(-cam.x * f / z).toFixed(1)}px ${(-cam.y * f / z).toFixed(1)}px`;
        L.style.backgroundSize = `${sz.toFixed(0)}px ${sz.toFixed(0)}px`;
      });
      /* 배: 카메라가 움직이는 방향 */
      const now = performance.now();
      if (lx !== null && now > lt) {
        const dt = (now - lt) / 1000, dx = (cam.x - lx) / cam.s / dt, dy = (cam.y - ly) / cam.s / dt;
        vx += (dx - vx) * .25; vy += (dy - vy) * .25;
      }
      lx = cam.x; ly = cam.y; lt = now;
      if (ship) {
        const sp = Math.hypot(vx, vy), on = moving && sp > 60;
        ship.style.opacity = on ? Math.min(1, sp / 900).toFixed(2) : '0';
        if (on) ship.style.transform = `translate(960px,540px) rotate(${Math.atan2(vy, vx) * 180 / Math.PI}deg)`;
        ship.style.setProperty('--tail', Math.min(520, 80 + sp * .18).toFixed(0) + 'px');
      }
    },
    travel(a, b, dur, near) {
      moving++; vx = vy = 0; lx = null;
      gsap.delayedCall(dur, () => { moving = Math.max(0, moving - 1); });
      if (!near && !RM && pz) {
        pz.classList.add('warp'); clearTimeout(warpT);
        warpT = setTimeout(() => pz.classList.remove('warp'), dur * 700);
      }
    },
  };
})();
