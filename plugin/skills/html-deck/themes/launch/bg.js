/* 언팩 스타일: OGL 프래그먼트 셰이더 한 장으로 그린 빛.
   - 아래쪽에서 떠오르는 빛의 고리(지평선처럼 휜 띠) + 푸른·보랏빛 오로라 줄기 + 미세한 별가루
   - 장마다 빛의 중심(u.c)·세기(u.ring)를 GSAP으로 옮김. 표지·마무리·구분·한 방 장에서 고리가 가장 밝음
   - 표지 첫 표시: 빛이 한 점에서 열리며(약 2.4초) 제목 등장
   - 장 바꿈: 빛줄기가 화면을 비스듬히 쓸고 지나감 */
(function () {
  const U = { t: 0, ring: 0, open: 1, cx: .5, cy: -.18, hue: 0, flow: 0 };
  /* 커서 쪽으로 빛의 중심이 조금 기움 */
  const PM = { x: 0, y: 0, tx: 0, ty: 0 };
  let ok = false;
  const qs = new URLSearchParams(location.search);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const frozen = () => reduce.matches || qs.has('still') || qs.has('print');
  const FRAG = `precision highp float;
uniform float t,ring,open,cx,cy,hue,flow;uniform vec2 res;varying vec2 vUv;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*n(p);p*=2.03;a*=.5;}return s;}
void main(){
  vec2 uv=vUv;vec2 p=(uv-vec2(cx,cy))*vec2(res.x/res.y,1.);
  float r=length(p*vec2(.62,1.));
  float R=1.02*open;
  float band=exp(-pow((r-R)*9.,2.));                    /* 빛의 고리 */
  float core=exp(-pow((r-R)*42.,2.));
  float inner=smoothstep(R,R-.5,r)*.10;
  vec3 c1=vec3(.45,.65,1.),c2=vec3(.62,.45,1.),c3=vec3(.95,.6,1.);
  float ang=atan(p.y,p.x);
  vec3 rc=mix(c1,c2,.5+.5*sin(ang*2.+t*.25+hue))+c3*.25*pow(max(0.,sin(ang*3.-t*.2)),4.);
  vec3 col=rc*(band*.75+core*1.1)*ring+rc*inner*ring;
  vec2 q=uv*vec2(2.4,1.3)+vec2(flow,0.);                 /* 오로라 줄기 */
  float a=fbm(q+vec2(t*.03,-t*.02)+fbm(q*1.7-t*.04));
  float veil=smoothstep(.45,.95,a)*smoothstep(1.05,.2,uv.y)*.55;
  col+=mix(c1,c2,uv.x+.3*sin(t*.1+hue))*veil*.42;
  float st=step(.9975,h(floor(uv*res*.5)))*(.4+.6*sin(t*2.+h(floor(uv*res*.5))*30.));
  col+=vec3(st)*.5*(1.-band);
  col*=1.-.35*pow(length(uv-.5)*1.25,2.);              /* 가장자리 어둡게 */
  gl_FragColor=vec4(col,1.);
}`;
  const VERT = 'attribute vec2 uv;attribute vec2 position;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}';
  function start() {
    const cv = document.getElementById('lxgl');
    if (!window.OGL || document.documentElement.classList.contains('flat')) return fallback();
    try {
      const renderer = new OGL.Renderer({ canvas: cv, width: 960, height: 540, dpr: 1, alpha: false });
      const gl = renderer.gl; gl.clearColor(0, 0, 0, 1);
      /* 느린 PC(deckQ 1): 그리는 크기를 줄임 */
      const size = () => { const k = window.deckQ ? .5 : 1; renderer.setSize(960 * k, 540 * k); uni.res.value = [960 * k, 540 * k]; cv.style.width = '1920px'; cv.style.height = '1080px'; };
      const uni = { res: { value: [960, 540] } }, KEYS = ['t', 'ring', 'open', 'cx', 'cy', 'hue', 'flow'];
      KEYS.forEach(k => uni[k] = { value: U[k] });
      const mesh = new OGL.Mesh(gl, { geometry: new OGL.Triangle(gl), program: new OGL.Program(gl, { vertex: VERT, fragment: FRAG, uniforms: uni }) });
      size(); addEventListener('deck-quality', size);
      const t0 = performance.now();
      let last = null;
      gsap.ticker.add(() => {
        if (window.deckHold && !frozen()) return;
        const still = frozen();
        U.t = still ? 12 : (performance.now() - t0) / 1000;
        if (still) PM.x = PM.y = PM.tx = PM.ty = 0;
        else {
          PM.x += (PM.tx - PM.x) * .04; PM.y += (PM.ty - PM.y) * .04;
        }
        // In the static modes redraw only when the slide/lighting changes.
        if (still && last && KEYS.every(k => U[k] === last[k])) return;
        last = still ? { ...U } : null;
        for (const k of KEYS) uni[k].value = U[k];  /* GSAP이 U에 _gsap 을 붙이므로 정해진 키만 */
        uni.cx.value += PM.x; uni.cy.value += PM.y;
        renderer.render({ scene: mesh });
      });
      ok = true;
    } catch (e) { console.warn(e); fallback(); }
  }
  function fallback() {
    const c = document.getElementById('lxgl'); c.style.display = 'none';
    document.getElementById('lx').style.background = 'radial-gradient(70% 45% at 50% 108%,rgba(130,150,255,.55),rgba(120,90,255,.12) 45%,transparent 70%),#000';
  }
  /* 장 종류별 빛 자리 */
  const BIG = { cover: 1, ending: 1, section: 1, big: 1, question: 1, spotlight: 1 };
  const SPOT = [[.5, -.18], [.18, -.3], [.82, -.3], [.5, 1.25], [.1, 1.2], [.9, 1.2]];
  window.DeckBG = {
    heavy: true,
    pointer(x, y) { if (!frozen()) { PM.tx = (x - .5) * .12; PM.ty = (.5 - y) * .08; } },
    init() {
      const s = document.createElement('i'); s.className = 'sweep'; document.getElementById('lx').appendChild(s);
      start();
    },
    intro(done) {
      if (!ok || frozen() || window.DECK.intro === false) { U.ring = 1; U.open = 1; done(); return null; }
      const tl = gsap.timeline();
      tl.call(done, null, 1.95);  /* 빛이 거의 다 열렸을 때 한 줄이 그어지고, 뒤따라 제목 시작 */
      U.ring = 0; U.open = .05;
      tl.to(U, { ring: 1.6, duration: MO.base, ease: MO.exit }, .2)
        .to(U, { open: 1, duration: MO.cam, ease: MO.settle }, .9)
        .to(U, { ring: 1, duration: MO.slow, ease: MO.enter }, 1.3);
      return tl;
    },
    go(i, N, dir, instant) {
      const s = document.querySelectorAll('.slide')[i], lay = s ? s.dataset.layout : '';
      const big = BIG[lay], p = big ? SPOT[0] : SPOT[1 + (i % (SPOT.length - 1))];
      // The ring descends behind the comparison board instead of crossing the figures.
      const versus = s?.querySelector('.ig-versus');
      const v = versus ? { cx: .5, cy: -.27, ring: .40, hue: .2, flow: i * .35 }
        : { cx: p[0], cy: p[1], ring: big ? 1 : .42, hue: i * .7, flow: i * .35 };
      if (instant || frozen()) { gsap.killTweensOf(U); Object.assign(U, v, { open: 1 }); return 0; }
      gsap.to(U, Object.assign({ duration: MO.long, ease: MO.draw, overwrite: 'auto' }, v));
      return .5;
    },
    anims(A) {
      /* 카드: 눈부신 빛 덩어리에서 윤곽이 드러남 */
      A.flip = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: 1.12, y: 0, filter: 'brightness(3.2) blur(18px)' }, { autoAlpha: 1, scale: 1, filter: 'brightness(1) blur(0px)', duration: MO.slow, ease: MO.enter, clearProps: 'filter' }, t);
      A.pop = (tl, el, t) => tl.fromTo(el, { autoAlpha: 0, scale: .5, filter: 'brightness(3)' }, { autoAlpha: 1, scale: 1, filter: 'brightness(1)', duration: MO.base, ease: MO.settle, clearProps: 'filter' }, t);
    },
    swap(T, out, inn, dir, tin) {
      const sw = document.querySelector('#lx .sweep');
      T.fromTo(sw, { x: dir > 0 ? -600 : 2300, autoAlpha: 1 }, { x: dir > 0 ? 2300 : -600, duration: MO.slow, ease: MO.move }, 0)
        .set(sw, { autoAlpha: 0 });
      T.to(out, { autoAlpha: 0, scale: .98, filter: 'blur(10px)', duration: MO.quick, ease: MO.exit }, 0);
      T.fromTo(inn, { autoAlpha: 0, filter: 'blur(14px) brightness(1.8)' }, { autoAlpha: 1, filter: 'blur(0px) brightness(1)', duration: MO.base, ease: MO.enter, clearProps: 'filter' }, tin);
    },
  };
})();
