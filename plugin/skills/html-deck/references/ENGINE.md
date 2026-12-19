# 엔진 구조 (고칠 사람을 위한 안내)

```
engine/deck.js          런타임: 무대 맞춤, 장 타임라인(GSAP), 넘김·입력 잠금, 빠른 이동, 스크롤/인쇄 모드(Lenis·ScrollTrigger)
engine/viz.js           ECharts 차트 옵션, D3 관계도 (chart·network 장이 있을 때만 들어감)
engine/deck.src.css     스타일 원본 (Tailwind 3 + DaisyUI 4) → scripts/build_css.sh → engine/deck.css
themes/<이름>/tokens.css  색·글꼴 토큰 (--bg --ink --ac1 --ac2 --ac3 --grad --card …)
themes/<이름>/bg.js     배경: window.DeckBG = { init(), go(i, N, dir, instant) → 이동 초, intro?(done) }
themes/<이름>/theme.json 이름·설명·캔버스 마크업·같이 넣을 파일
vendor/                 GSAP 3.13(SplitText·ScrollTrigger) · Lenis · PixiJS 8 · Anime.js 3 · Lottie · ECharts 5 · D3 7 · Pretendard
scripts/build.py        원고 → HTML (레이아웃 함수 L_<이름>)
scripts/check.js        Playwright 점검   scripts/export.py  PNG·PDF·미리보기
```

## 장 안 연출: `data-a`
레이아웃 함수가 요소에 `data-a="종류"`와 `data-step="단계"`를 붙이면 엔진이 단계별 타임라인을 만든다.
같은 단계 안에서는 문서 순서대로 0.12초씩 어긋나 시작한다(`data-gap`, `data-d`로 조정).

| 종류 | 움직임 |
|---|---|
| up · down · left · right · fade · pop · zoom · flip | 기본 등장 |
| lines | 제목: 줄마다 가림막 아래에서 올라옴 (SplitText) |
| chars | 글자 단위 등장 (짧은 큰 글씨) |
| count | 숫자 세어 올라가기 (`data-to`, `data-dec`, `data-sep`) |
| bar · rule | 막대 채우기(`data-v` 0~1) · 가로선 긋기 |
| draw | SVG 선 그리기 (Anime.js) |
| type | 글자 타이핑 (`data-text`) |
| chart · graph · lottie | ECharts · D3 관계도 · Lottie 재생 |

원칙: 이징은 `power3.out`(등장)·`power2.inOut`(이동), 한 박자에 주인공 하나, 무한 반복 없음, 큰 화면 전체 CSS blur 없음.

## 새 레이아웃
1. `scripts/build.py`에 `def L_이름(s, c)` 추가 → `LAYOUTS`에 이름 추가. 장 윗부분은 `head(s)`, 본문은 `bd(...)`, 아래 한 줄은 `note(s, 단계)`.
2. 스타일은 `engine/deck.src.css`에 `.L-이름 …`으로 추가하고 `scripts/build_css.sh`로 `deck.css`를 다시 만든다.
   DaisyUI 컴포넌트 이름(`steps` `stats` `stat` `label` `menu` `ring` …)과 겹치는 클래스 이름은 피한다.
3. `examples/sample.yaml`에 예시를 넣고 7개 테마 모두에서 `check.js`가 오류·넘침·외톨이 줄 0인지 본다.

## 새 테마
`themes/<이름>/`에 `tokens.css`, `bg.js`, `theme.json`을 만들고 `build.py`의 `THEME_NAMES`에 추가한다.
`theme.json`: `label`, `desc`, `dark`(0/1), `canvas`(배경 마크업), `js`(같이 넣을 스크립트), `lib`(["pixi"] 등 엔진 라이브러리), `fonts`.
`bg.js`의 `go()`는 이동에 걸리는 초를 돌려준다 — 엔진은 그 절반쯤 지나서 다음 장 글자를 들인다.
3D·WebGL을 못 쓰는 PC(`?flat` 또는 초기화 실패)에서는 캔버스를 숨기고 CSS 바탕만 보이게 한다.
