/* 행성 항해: 줌 캔버스(themes/zoom/bg.js) 위에 얹는 확장.
   - 묶음(단원) = 행성: 둥근 행성 + 대기 빛 + 궤도선(내용 장이 궤도의 정거장), 짝수 번째 행성엔 고리
   - 가운데(표지)는 은하 중심의 흐린 빛
   - 별 세 겹이 카메라와 함께 깊이에 따라 다르게 흐름(시차). 먼 항해 땐 별빛이 길게 늘어남(warp)
   - 항해 중엔 화면 가운데에 빛나는 배(혜성 머리)가 진행 방향을 향해 꼬리를 끌며 감 */
(function () {
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let ship = null, pz = null, layers = [], lx = null, ly = null, lt = 0, vx = 0, vy = 0, moving = 0, warpT = null;
  const $ = s => document.querySelector(s);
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
    },
    ready(F) {
      const w = document.getElementById('world');
      const sun = document.createElement('i'); sun.className = 'core'; w.prepend(sun);
      pz = $('#pz'); ship = $('#ship'); layers = Array.from(document.querySelectorAll('#pz .stars'));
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
