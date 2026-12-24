/* 3D 무대 — 빛 점 바닥, 떠다니는 종이 테두리, 세 그루의 빛 나무. three.js 는 vendor/three.bundle.js 를 같이 쓴다
   (묶는 법: scripts/build_three.sh)
   - bg3d.go(k, 0?): 카메라 자리 0~15 로 옮김. 두 번째 값이 0 이면 바로
   - 나무는 자리 2·8·10 을 지날 때 하나씩 자란다 */
import {
  WebGLRenderer, Scene, FogExp2, PerspectiveCamera, BufferGeometry, BufferAttribute, Float32BufferAttribute, ShaderMaterial,
  AdditiveBlending, DoubleSide, Points, LineSegments, Mesh, PlaneGeometry, InstancedBufferGeometry, InstancedBufferAttribute, Color, Vector3,
} from 'three';

(function () {
  const cv = document.getElementById('bg3d');
  if (!cv) return;
  if (new URLSearchParams(location.search).has('flat')) { cv.style.display = 'none'; return; }
  let R;
  try { R = new WebGLRenderer({ canvas: cv, antialias: false, alpha: true, powerPreference: 'high-performance' }); }
  catch (e) { console.warn('WebGL 없음 — 평면 배경', e); cv.style.display = 'none'; return; }
  R.setPixelRatio(1);
  /* 느린 PC(deckQ 1): 그리는 크기를 줄임 */
  const size = () => { const k = window.deckQ ? .75 : 1; R.setSize(960 * k, 540 * k, false); };
  size(); addEventListener('deck-quality', size);

  const scene = new Scene(); scene.fog = new FogExp2(0x0A0E1A, .018);
  const cam = new PerspectiveCamera(55, 1920 / 1080, .1, 400), T = { uTime: { value: 0 } };
  const rand = s => () => (s = s * 16807 % 2147483647) / 2147483647;
  const glow = o => new ShaderMaterial({ transparent: true, depthWrite: false, blending: AdditiveBlending, ...o });

  /* 바닥: 물결치는 점 */
  {
    const nx = 170, nz = 90, pos = new Float32Array(nx * nz * 3); let n = 0;
    for (let a = 0; a < nx; a++) for (let b = 0; b < nz; b++) { pos[n++] = (a - nx / 2) * 1.1; pos[n++] = 0; pos[n++] = 18 - b * 1.9; }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(pos, 3));
    scene.add(new Points(g, glow({
      uniforms: T,
      vertexShader: `uniform float uTime; varying float vA; varying float vT;
      void main(){ vec3 p=position;
        float w=sin(p.x*.13+uTime*.6)*.9+cos(p.z*.11+uTime*.45)*.9+sin((p.x+p.z)*.05+uTime*.3)*.6;
        p.y=w-3.2; vec4 mv=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*mv;
        float d=-mv.z; gl_PointSize=clamp(45./d,1.,2.5);
        vA=smoothstep(140.,8.,d)*smoothstep(1.,6.,d); vT=clamp((w+2.)/4.,0.,1.); }`,
      fragmentShader: `varying float vA; varying float vT;
      void main(){ vec2 c=gl_PointCoord-.5; if(dot(c,c)>.25)discard;
        vec3 col=mix(vec3(.24,.88,1.),vec3(.78,1.,.24),vT); gl_FragColor=vec4(col,vA*.75); }`,
    })));
  }
  /* 떠다니는 종이 테두리 */
  {
    const N = 70, seed = new Float32Array(N), off = new Float32Array(N * 3), col = new Float32Array(N * 3), r = rand(7);
    const pal = [[.78, 1, .24], [.24, .88, 1], [1, .3, .55], [.55, .6, 1]];
    for (let j = 0; j < N; j++) { seed[j] = r() * 6.28; off[j * 3] = (r() - .5) * 70; off[j * 3 + 1] = 2 + r() * 12; off[j * 3 + 2] = 10 - r() * 150; col.set(pal[j % 4], j * 3); }
    const g = new InstancedBufferGeometry().copy(new PlaneGeometry(3.2, 2.1)); g.instanceCount = N;
    g.setAttribute('aSeed', new InstancedBufferAttribute(seed, 1)); g.setAttribute('aOff', new InstancedBufferAttribute(off, 3)); g.setAttribute('aCol', new InstancedBufferAttribute(col, 3));
    const m = new Mesh(g, glow({
      uniforms: T, side: DoubleSide,
      vertexShader: `uniform float uTime; attribute float aSeed; attribute vec3 aOff; attribute vec3 aCol;
      varying vec2 vUv; varying vec3 vCol; varying float vA;
      mat3 ry(float a){float c=cos(a),s=sin(a);return mat3(c,0.,-s,0.,1.,0.,s,0.,c);}
      mat3 rx(float a){float c=cos(a),s=sin(a);return mat3(1.,0.,0.,0.,c,s,0.,-s,c);}
      void main(){ vUv=uv; vCol=aCol;
        vec3 p=ry(aSeed+uTime*.12)*rx(sin(uTime*.3+aSeed)*.35)*position;
        p+=aOff+vec3(0.,sin(uTime*.5+aSeed)*.7,0.);
        vec4 mv=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*mv;
        float d=-mv.z; vA=smoothstep(120.,10.,d)*smoothstep(2.,9.,d); }`,
      fragmentShader: `varying vec2 vUv; varying vec3 vCol; varying float vA;
      void main(){ vec2 e=min(vUv,1.-vUv); float edge=1.-smoothstep(0.,.035,min(e.x,e.y));
        float lines=step(.62,vUv.y)*step(vUv.y,.66)*step(.12,vUv.x)*step(vUv.x,.7)
                   +step(.46,vUv.y)*step(vUv.y,.5)*step(.12,vUv.x)*step(vUv.x,.85)
                   +step(.30,vUv.y)*step(vUv.y,.34)*step(.12,vUv.x)*step(vUv.x,.6);
        float a=edge*.9+lines*.35+.05; gl_FragColor=vec4(vCol,a*vA*.4); }`,
    }));
    m.frustumCulled = false; scene.add(m);
  }
  /* 빛 나무 세 그루: aG(자라는 차례)가 uGrow 를 넘으면 보임 */
  const TREES = [[15, -32, 0xC8FF3D, 11], [23, -68, 0x3DE0FF, 23], [17, -90, 0xFF4D8D, 37]], grow = { value: [0, 0, 0] };
  {
    const L = { p: [], g: [], t: [], c: [] }, F = { p: [], g: [], t: [], c: [], s: [] };
    TREES.forEach(([x, z, hex, sd], k) => {
      const r = rand(sd), leaf = new Color(hex), bark = new Color(9075290).lerp(leaf, .35), MAX = 7;
      (function branch(at, dir, len, lv, g0) {
        const end = at.clone().addScaledVector(dir, len), g1 = g0 + 1 / MAX, c = bark.clone().lerp(leaf, lv / MAX);
        L.p.push(at.x, at.y, at.z, end.x, end.y, end.z); L.g.push(g0, g1); L.t.push(k, k); L.c.push(c.r, c.g, c.b, c.r, c.g, c.b);
        if (lv >= MAX) {
          for (let j = 0; j < 12; j++) { F.p.push(end.x + (r() - .5) * 3.4, end.y + (r() - .3) * 2.6, end.z + (r() - .5) * 3.4); F.g.push(g1 + r() * .12); F.t.push(k); F.c.push(leaf.r, leaf.g, leaf.b); F.s.push(r()); }
          return;
        }
        const n = lv < 3 ? 3 : 2;
        for (let j = 0; j < n; j++) { const a = r() * Math.PI * 2, w = .45 + r() * .55; branch(end, new Vector3(dir.x + Math.cos(a) * w, dir.y, dir.z + Math.sin(a) * w).normalize(), len * (.68 + r() * .12), lv + 1, g1); }
      })(new Vector3(x, -3, z), new Vector3(0, 1, 0), 8.5, 0, 0);
    });
    const head = 'uniform float uTime; uniform float uGrow[3];', uniforms = { uTime: T.uTime, uGrow: grow };
    const geo = (o, more) => { const g = new BufferGeometry(); g.setAttribute('position', new Float32BufferAttribute(o.p, 3)); g.setAttribute('aG', new Float32BufferAttribute(o.g, 1)); g.setAttribute('aT', new Float32BufferAttribute(o.t, 1)); g.setAttribute('aC', new Float32BufferAttribute(o.c, 3)); if (more) g.setAttribute('aS', new Float32BufferAttribute(o.s, 1)); return g; };
    scene.add(new LineSegments(geo(L), glow({
      uniforms,
      vertexShader: head + ` attribute float aG; attribute float aT; attribute vec3 aC; varying vec3 vC; varying float vA;
      void main(){ int t=int(aT+.5); float gr=t==0?uGrow[0]:(t==1?uGrow[1]:uGrow[2]);
        vec3 p=position; p.x+=sin(uTime*.6+p.y*.3)*.08*p.y*.1;
        vC=aC; vA=smoothstep(aG-.02,aG+.04,gr*1.15);
        vec4 mv=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*mv; }`,
      fragmentShader: 'varying vec3 vC; varying float vA; void main(){ gl_FragColor=vec4(vC,vA*.6); }',
    })));
    scene.add(new Points(geo(F, 1), glow({
      uniforms,
      vertexShader: head + ` attribute float aG; attribute float aT; attribute vec3 aC; attribute float aS; varying vec3 vC; varying float vA;
      void main(){ int t=int(aT+.5); float gr=t==0?uGrow[0]:(t==1?uGrow[1]:uGrow[2]);
        float on=smoothstep(aG-.03,aG+.06,gr*1.15);
        vec3 p=position; p+=vec3(sin(uTime*.8+aS*9.)*.18,sin(uTime*.6+aS*7.)*.14,cos(uTime*.7+aS*5.)*.18);
        vC=mix(aC*(.5+.5*aS),vec3(1.),.4*step(.88,aS)); vA=on*(.55+.45*sin(uTime*1.6+aS*20.));
        vec4 mv=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*mv;
        gl_PointSize=on*clamp((38.+48.*aS)/(-mv.z),1.2,5.5); }`,
      fragmentShader: `varying vec3 vC; varying float vA; void main(){ vec2 c=gl_PointCoord-.5; float d=dot(c,c); if(d>.25)discard;
      float a=1.-d*3.6; gl_FragColor=vec4(vC*(1.+.7*a*a),vA*a); }`,
    })));
  }
  function growTo(k, instant) {
    [2, 8, 10].forEach((at, j) => {
      const v = k >= at ? 1 : 0; if (Math.abs(grow.value[j] - v) < .001) return;
      if (!window.gsap || instant || !v) { grow.value[j] = v; return; }
      const o = { v: grow.value[j] };
      gsap.to(o, { v, duration: 3.2, delay: .6, ease: 'power2.out', onUpdate: () => { grow.value[j] = o.v; } });
    });
  }
  /* 카메라 자리: x, y, z, 보는 x, 보는 y, (보는 z) */
  const CAM = [[0, 9, 26, 0, 4], [6, 7, 14, 2, 2], [-12, 5, -4, -9, 6], [-9, 5, -6, -9, 5], [-6, 6, -10, -9, 5], [-2, 8, -16, -6, 3], [4, 6, -24, -4, 3], [8, 7, -32, 2, 3],
    [16, 6, -42, 11, 6], [12, 7, -50, 11, 4], [-10, 5, -60, -7, 6], [-4, 7, -66, -7, 4], [2, 8, -72, -2, 3], [0, 12, -86, 0, 1], [-14, 9, -112, 28, -2, -60], [-24, 14, -124, 18, 5, -62]];
  const at = c => ({ x: c[0], y: c[1], z: c[2], lx: c[3], ly: c[4], lz: c[5] ?? c[2] - 22 }), C = at(CAM[0]);
  let now = -1, on = true;
  function go(k, dur) {
    if (k === now) return;
    growTo(k, now < 0 || Math.abs(k - now) > 1); now = k;
    const to = at(CAM[Math.max(0, Math.min(CAM.length - 1, k))]);
    if (!window.gsap || dur === 0) { if (window.gsap) gsap.killTweensOf(C); Object.assign(C, to); return; }
    gsap.to(C, { ...to, duration: dur || 1.8, ease: 'power2.inOut', overwrite: true });
  }
  const t0 = performance.now();
  document.addEventListener('visibilitychange', () => { on = !document.hidden; });
  R.setAnimationLoop(() => {
    if (!on || window.deckHold) return;
    const t = (performance.now() - t0) / 1000; T.uTime.value = t;
    cam.position.set(C.x + Math.sin(t * .17) * .6, C.y + Math.sin(t * .23) * .3, C.z); cam.lookAt(C.lx, C.ly, C.lz);
    R.render(scene, cam);
  });
  window.bg3d = { go };
})();
