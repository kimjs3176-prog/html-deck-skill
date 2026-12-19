/* 3D 무대: 장마다 카메라 자리(0~15)로 옮김 */
window.DeckBG = {
  init() { if (document.documentElement.classList.contains('flat') || !window.bg3d) document.getElementById('bg3d').style.display = 'none'; },
  go(i, N, dir, instant) { const k = N > 1 ? Math.round(i * 15 / (N - 1)) : 0; if (window.bg3d && bg3d.go) bg3d.go(k); return instant ? 0 : 1.2; },
};
