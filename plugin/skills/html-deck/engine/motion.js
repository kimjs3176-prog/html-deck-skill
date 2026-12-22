/* 공통 연출 문법: 모든 테마와 엔진이 쓰는 속도(초)와 감속 곡선의 이름.
   테마는 숫자를 새로 박지 않고 이 이름을 쓰며, 결을 바꾸려면 theme.json 의 "motion" 만 고친다.
     "motion": { "tempo": 1.1, "enter": "expo.out" }   tempo > 1 이면 느긋하게
   원고의 speed 는 엔진이 장 바꿈·등장·카메라·오프닝에 똑같이 건다(여기 값에 곱하지 않음). */
window.MO = (function (cfg) {
  const k = cfg.tempo || 1, d = v => +(v * k).toFixed(3);
  return Object.freeze({
    /* 속도 */
    quick: d(.35),  /* 퇴장 · 작은 표시 */
    fast: d(.55),   /* 짧은 등장 */
    base: d(.8),    /* 기본 등장 */
    slow: d(1.1),   /* 흐림 걷힘 · 막대 · 면 */
    long: d(1.5),   /* 큰 글씨 · 숫자 세기 */
    cam: d(2),      /* 카메라 · 배경 */
    /* 곡선 */
    enter: cfg.enter || 'power3.out',    /* 등장 */
    settle: cfg.settle || 'expo.out',    /* 빠르게 와서 길게 내려앉음 */
    exit: cfg.exit || 'power2.in',       /* 퇴장 */
    move: cfg.move || 'power2.inOut',    /* 카메라 · 자리 옮김 */
    draw: cfg.draw || 'power3.inOut',    /* 선 긋기 */
    wipe: cfg.wipe || 'expo.inOut',      /* 면이 밀고 들어옴 */
    soft: cfg.soft || 'power1.out',      /* 밝기만 바뀜 */
  });
})((window.DECK && DECK.motion) || {});
