# 엔진 구조 (고칠 사람을 위한 안내)

```
engine/deck.js          런타임: 무대 맞춤, 장 타임라인(GSAP), 넘김·입력 잠금, 빠른 이동, 스크롤/인쇄 모드(Lenis·ScrollTrigger)
engine/viz.js           ECharts 차트 옵션, D3 관계도 (chart·network 장이 있을 때만 들어감)
engine/deck.src.css     스타일 원본 (Tailwind 3 + DaisyUI 4) → scripts/build_css.sh → engine/deck.css
themes/<이름>/tokens.css  색·글꼴 토큰 (--bg --ink --ac1 --ac2 --ac3 --grad --card …)
themes/<이름>/bg.js     배경·테마 훅: window.DeckBG = { init(), go(i, N, dir, instant) → 이동 초, intro?(done), swap?(), anims?(A), mark? }
themes/<이름>/theme.json 이름·설명·캔버스 마크업·같이 넣을 파일
vendor/                 GSAP 3.13(SplitText·ScrollTrigger) · Lenis · PixiJS 8 · OGL 1 · Motion 11 · Rough Notation · Anime.js 3 · Lottie · ECharts 5 · D3 7 · Pretendard
scripts/build.py        원고 → HTML (레이아웃 함수 L_<이름>, 인포그래픽 ig_<종류>)
scripts/draft.py        초안(.md .txt .docx .hwp .hwpx .odt .pptx .xlsx .pdf) → 뼈대 원고 (구조 나누기 + 레이아웃 고르기)
scripts/screens.py      HTML 화면 → 일반 파워포인트 슬라이드 (shoot.js 화면 찍기·점검). 엔진·테마를 쓰지 않는 따로 된 길
scripts/facts.py        장에 쓴 숫자를 원문과 맞춰 봄
scripts/check.js        Playwright 점검   scripts/export.py  PNG·PDF·PPTX·미리보기 (motion.js 등장 순서를 재고 배경을 층으로 나눔 · textmap.js 글의 자리 읽기 · pdftext.py 글이 든 PDF)   scripts/readpdf.py PDF 초안 읽기(글자 자리·꾸밈·표 선)   readsheet.py 엑셀·csv   readhwp.py 한글(.hwp .hwpx)   readodt.py 개방형 문서
```

## 느린 PC: 화질 세 단계
`deck.js`가 화면 속도를 재서 스스로 내려간다(다시 올라가지는 않음). 지금 단계는 `Deck.quality`.
| 단계 | 언제 | 무엇이 달라지나 |
|---|---|---|
| `full` | 기본 | 그대로 |
| `light` | 초당 25장 아래가 이어지면 | `window.deckQ = 1`, `html.lite`, `deck-quality` 이벤트. 배경 캔버스를 작게·적게 그리고, 등장·장 바꿈의 흐림(filter)과 바탕 흐림(backdrop-filter)·섞기를 뺌. 움직임과 순서는 같다 |
| `still` | 그래도 초당 14장 아래면(배경이 무거운 테마만) | `window.deckHold = true`, `deck-hold` 이벤트. 배경은 장이 바뀔 때만 새 자리를 그리고 멈춤. `?still`(점검·그림 저장)도 배경을 멈추지만 화질은 `full` |

원고 `quality:`나 주소 `?quality=full|light|still`로 못 박으면 재지 않는다.
3D·캔버스 배경을 새로 만들면: 그리는 크기를 `deck-quality`에서 다시 정하고(`window.deckQ ? .5 : 1`), 그리기 함수 첫머리에서 `if (window.deckHold) return;` 하거나 `deck-hold`를 듣고, `DeckBG.heavy: true`를 둔다.
`--pptx-motion`(`motion.js`)은 `window.deckSkip`(움직임만 계산하고 그리지 않음), `window.deckDraw()`(찍기 직전 한 번 그리기), `window.deckLoop`(카메라는 멈추고 물·구름만 흐름), `window.deckLayer`(`'clear'` 구름을 뺀 풍경 · `'key'` 구름의 짙기)를 쓴다. 이 넷을 갖춘 3D 배경은 구름·물결 층이 따로 움직이고, 없는 배경은 그림 한 장이 천천히 다가온다. `window.deckRes`는 그리는 크기(0–1). terrain·spaces·stage의 `assets.js`는 `tools/terrain/`·`tools/spaces/`·`tools/stage/`에서 다시 만든다(방법은 `3D-ASSETS.md`).

## 3D(three.js)는 하나를 같이 쓴다
stage·tree·field·terrain·spaces·smartfarm·paper·showroom·city·ink·deep·cave·clockwork·leaf·meadow와 기관 소개(org)는 `vendor/three.bundle.js`(r170, `window.THREE3`) 하나를 부른다. theme.json에 `"three": true`가 있거나 org 3D 건물이 있으면 build.py가 한 번만 싣는다.
stage·paper·showroom·city는 블렌더로 구운 소재를 푸는 `engine/baked3d.js`를 함께 쓴다(16비트 꼭짓점·빛 그림 풀기). spaces와 smartfarm은 방 여섯 개짜리 공용 엔진 `engine/rooms3d.js`를 함께 쓴다(카메라·반사·물·쏟아지는 것·내보내기 깃발). theme.json의 `"base": "spaces"`는 바탕 테마의 `tokens.css` 규칙과 `bg.js`를 제 이름으로 불러 쓰고, 제 `tokens.css`에는 색만 둔다는 뜻이다.
원본은 `*.src.js`, 덱에 실리는 것은 앱 코드만 묶은 `*.bundle.js`다. 원본을 고치면 `bash scripts/build_three.sh`(준비물은 파일 머리글). 새 3D 테마도 `import … from 'three'`로 쓰고 `scripts/build_three.js`의 APPS에 넣는다.

## 장 안 연출: `data-a`
레이아웃 함수가 요소에 `data-a="종류"`와 `data-step="단계"`를 붙이면 엔진이 단계별 타임라인을 만든다.
같은 단계 안에서는 문서 순서대로 0.12초씩 어긋나 시작한다(`data-gap`, `data-d`로 조정).

| 종류 | 움직임 |
|---|---|
| up · down · left · right · fade · pop · zoom · flip | 기본 등장 |
| blur · rise | 흐림에서 또렷하게 / 큰 글씨가 살짝 커지며 (키노트풍) |
| grow | 가운데(또는 `data-o`)에서 자라는 막대 — 깔때기·맞대기 |
| ring | 원형 진행 고리 `<circle data-v="0.72">` |
| lines | 제목: 줄마다 가림막 아래에서 올라옴 (SplitText) |
| chars | 글자 단위 등장 (짧은 큰 글씨) |
| count | 숫자 세어 올라가기 (`data-to`, `data-dec`, `data-sep`) |
| bar · rule | 막대 채우기(`data-v` 0~1) · 가로선 긋기 |
| draw | SVG 선 그리기 (Anime.js) |
| type | 글자 타이핑 (`data-text`) |
| chart · graph · lottie | ECharts · D3 관계도 · Lottie 재생 |

### 뜻이 있는 움직임: `data-fx`
그림의 뜻을 움직임으로 보여 줄 때 `data-a`에 덧붙인다(`A("draw", 1, fx="flow")`). `data-a`는 그대로 남아 글을 직접 그리는 테마(maker)가 쓴다.
| 이름 | 움직임 | 쓰는 곳 |
|---|---|---|
| flow | 선이 그어진 뒤 빛 한 점이 처음부터 끝까지 한 번 달림. 색은 `--flow`(기본 `--ac2`) | 단계 선 · 갈래길 · 순환 · 해부도 |
| stair | 바닥에서 솟고, 꼭대기에서 깃발이 펼쳐짐 | 계단 |
| drop | 위에서 내려꽂히고 닿은 자리에 물결 한 겹 | 화면의 번호 · 역할 레인의 칸 |
| cv-focus · cv-gather · cv-words · cv-cross · cv-wipe · cv-scan | 표지 제목의 등장 (`cover_motion`, 기본은 theme.json `cover.motion`) | 표지 제목 |
| echo | 표지 제목이 크게 돌아왔다가 작아지며 구석에 놓임 | 마무리 장의 `.echo` |

원칙: 이징은 `power3.out`(등장)·`power2.inOut`(이동), 한 박자에 주인공 하나, 무한 반복 없음, 큰 화면 전체 CSS blur 없음.

## 새 레이아웃
1. `scripts/build.py`에 `def L_이름(s, c)` 추가 → `LAYOUTS`에 이름 추가. 장 윗부분은 `head(s)`, 본문은 `bd(...)`, 아래 한 줄은 `note(s, 단계)`.
2. 스타일은 `engine/deck.src.css`에 `.L-이름 …`으로 추가하고 `scripts/build_css.sh`로 `deck.css`를 다시 만든다.
   DaisyUI 컴포넌트 이름(`steps` `stats` `stat` `label` `menu` `ring` …)과 겹치는 클래스 이름은 피한다.
3. `examples/sample.yaml`(또는 `showcase.yaml`)에 예시를 넣고 모든 테마에서 `check.js`가 오류·넘침·외톨이 줄 0인지 본다.

## 새 테마
먼저 `references/THEMES.md`(모든 테마가 지키는 기준)를 읽는다.
`themes/<이름>/`에 `tokens.css`, `bg.js`, `theme.json`을 만들고 `build.py`의 `THEME_NAMES`에 추가한다.
`theme.json`: `label`, `desc`, `dark`(0/1), `cover`(표지 짜임 `layout`, 제목 등장 `motion`, 마무리 짜임이 표지와 달라야 하면 `ending`, 배경 그림이 제자리를 가지면 `fixed: true`), `canvas`(배경 마크업), `js`(같이 넣을 스크립트), `lib`(엔진 라이브러리: `pixi` · `ogl` · `motion` · `rough`), `fonts`.
`tokens.css`에는 색 토큰 뒤에 `html[data-theme=이름] .title{…}`처럼 레이아웃을 테마답게 바꾸는 규칙을 함께 둔다(keynote·launch·classic 참고).

속도·곡선은 `MO`(engine/motion.js, `references/THEMES.md` 3장)의 이름을 쓴다. `go()`·`intro()` 안에서 만든 GSAP 움직임에는 엔진이 원고의 `speed`를 건다.

테마 훅 (모두 선택):
| 훅 | 하는 일 | 예 |
|---|---|---|
| `intro(done)` | 처음 표지를 열 때 연출, 끝나면 `done()` — 그동안 입력 잠금 | launch: 빛이 한 점에서 열림 |
| `swap(T, 나가는 장, 들어오는 장, 방향, 들어올 시각)` | 장 바꿈 연출을 타임라인 `T`에 넣음 | keynote: 디졸브 · launch: 빛 쓸기 · classic: 옆으로 밀기 |
| `anims(A)` | 등장 효과 표 `A`를 바꿈 | keynote: Motion spring을 GSAP ease로 바꿔 `A.flip` `A.pop`에 |
| `mark` | 제목·설명의 `==강조==`에 Rough Notation (`{type, color, strokeWidth…}` 또는 함수) | classic·editorial: 손글씨 밑줄 |
| `slideTimeline(tl, i, N, 장)` | 장 타임라인에 테마 연출을 덧붙임 | classic: 제목 밑줄 긋기 |
| `pointer(x, y)` | 커서 위치(0~1)에 배경이 반응 (`hover`가 켜졌을 때) | glass: 빛 덩어리 · basic: 입자 밀어내기 · launch: 빛 중심 · keynote: 조명 |
| `ruler: false` 또는 숫자 | 구분 장의 눈금선을 끔 / 선이 끝날 가로 자리 | classic: 제 단원 줄이 있음 · grid: 1500 |
| `inset: 숫자` | 장을 화면보다 작게 놓을 때 그 비율. 제목 밑줄을 같은 비율로 옮김 | zoom · voyage: 1/1.035 |
| `peak: false` | 절정 연출(`peak: true`, `PEAK` 표와 `peak()`)을 쓰지 않음. 장 타임라인을 새로 짜는 테마 | maker |
| `persist: true` | 장을 숨기지 않음 — 모든 장이 한 캔버스에 늘 보이는 테마 | zoom: 줌 캔버스 |

`bg.js`의 `go()`는 이동에 걸리는 초를 돌려준다 — 엔진은 그 절반쯤 지나서 다음 장 글자를 들인다.
3D·WebGL을 못 쓰는 PC(`?flat` 또는 초기화 실패)에서는 캔버스를 숨기고 CSS 바탕만 보이게 한다.
