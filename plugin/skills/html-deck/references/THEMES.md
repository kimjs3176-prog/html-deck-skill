# 테마 기준 (새로 만들거나 고칠 때 모두 지킴)

테마는 **겉모습과 연출만** 바꾼다. 원고·레이아웃·조작·출력은 모든 테마가 똑같아야 한다.
같은 원고를 `--theme` 만 바꿔 빌드했을 때 장 수·누름 횟수·글이 그대로이고, 점검이 0건이어야 한다.

## 1. 바꾸지 않는 것 (공통 약속)
| 항목 | 기준 |
|---|---|
| 원고 | 같은 YAML, 같은 레이아웃 25종. 테마 전용 필드를 만들지 않는다 |
| 무대 | 1920×1080 한 무대, 바깥 여백(좌우 150px, 위 96~118px, 아래 120px)과 글 크기 위계 유지 |
| 누름 | 한 장 = 한 번 누름(`steps: auto`). 연출 중에는 넘김 입력을 받지 않고, Shift+→ 로 건너뜀 |
| 조작 | ← → · 숫자+Enter · M(빠른 이동) · N(메모) · P(발표자 보기) · F(전체 화면) · 클릭(왼쪽 ¼ 뒤로) |
| 모드 | `?presenter`(발표자 보기 창, 무대를 돌리지 않음) · `?embed`(미리보기 창) · `?still`(완성 상태) · `?scroll`(스크롤로 읽기) · `?print`(PDF) · `?flat`(3D 끄기)에서 글이 모두 보이고 깨지지 않는다 |
| 오프라인 | 한 파일, 외부 주소 없음. 라이브러리는 `vendor/`에서만, 테마가 `lib`로 부른 것만 들어감 |
| 실패 대비 | WebGL·3D가 안 되면 캔버스를 숨기고 CSS 바탕만으로도 발표가 된다 |
| 움직임 줄이기 | `prefers-reduced-motion`이면 연출 없이 완성 상태 |
| 이름 | 실제 회사·제품·서비스 이름이나 로고를 쓰지 않는다(“키노트 스타일”처럼 일반 명칭) |

## 2. 테마가 갖출 것
- `theme.json`: `label`, `desc`(어떤 발표에 맞는지 한 줄), `dark`(0/1), `canvas`, `hover`(`light`/`full`), 필요하면 `lib`·`js`(테마 폴더 기준, `../zoom/bg.js`처럼 다른 테마 엔진을 빌려 쓸 수 있음)·`data`(`js`보다 먼저 들어가는 설정 스크립트)·`fonts`(파일 경로 또는 `{file, family, weight}`)
- `tokens.css`: 아래 **토큰 전부**를 정의하고, 레이아웃 손질은 `html[data-theme=이름] …` 안에서만

  `--body --bg --ink --ink2 --mute --line --line2 --card --card-line --card-shadow --chip --on-ac --dim-bg --dim-op --menu-bg --title-font --title-weight --radius --ac1 --ac2 --ac3 --grad --glow --glow2`
  (선택: `--ink-strong --hero-radius --hv-shadow --spot --glare --sig --sig-base --up --down`)
- 장 세부(숫자 카드의 `delta`·`trend`·`gauge`, 단계 `status` 배지, 비교 `specs`·`value`)는 엔진 공통 부품이다. 테마는 색·모양만 다듬고 새 필드를 만들지 않는다.
- `bg.js`: `window.DeckBG = { init, go }` 은 반드시. `go()`는 이동에 걸리는 초를 돌려준다
- 오프닝(선택): `intro(done)`은 처음 열 때 한 번 도는 연출로, GSAP 트윈·타임라인(또는 null)을 돌려준다. `DECK.intro === false`·움직임 줄이기·`?still`·`?print`에서는 건너뛴다. 2초 안팎, 발표 글보다 튀지 않게

## 3. 연출 세 겹 (모든 테마가 같은 틀 안에서 자기 색을 냄)
| 겹 | 무엇 | 훅 |
|---|---|---|
| 장 바꿈 | 테마다운 넘김(디졸브·빛 쓸기·옆으로·유리판 돌기·카메라 비행) | `swap`, `go` |
| 장 안 | 제목·카드·숫자가 단계대로 등장. 테마는 등장 효과의 결만 바꾼다 | `anims`, `slideTimeline`, `mark` |
| 입체감 | 배경과 글 사이 깊이(배경 시차, 카드 그림자 겹, 3D·셰이더) | `go`, CSS |

### 연출 다섯 단계
장면 전환의 기준은 `FLOW.md`다: 배경은 끊기지 않고, `swap`은 글만 옮기며, 화면 전체를 덮는 넘김(밀어내기·닦아내기·뒤집기·검은 화면 페이드)은 쓰지 않는다.
**오프닝**(`intro`) → **장 바꿈**(`swap`·`go`) → **장 안 등장**(`anims`) → **강조 순간**(자동 커서·손글씨, 엔진 공통) → **마무리**(엔진 공통).
오프닝은 시그니처 한 줄이 먼저 그어지고 표지 글이 뒤따른다. 구분 장에서는 지나온 부가 선 위에 점으로 남고, 마지막 `ending` 장에서는 화면을 가로지르는 선이 끝까지 찬 뒤 제목 밑으로 모여 닫힌다. 테마는 `--sig` 색만 바꾼다.
앞뒤 장에 같은 글이 있으면 엔진이 `swap`과 함께 그 글을 새 자리로 이어 준다(`WRITING.md` '앞 장과 이어지는 글'). `BG.persist` 테마(zoom·voyage)는 카메라가 두 장을 이으므로 제외. 글을 커서가 직접 치는 maker처럼 제 방식이 있는 테마는 `DeckBG.link = false`로 뺀다.
모든 테마가 `intro`·`swap`·`anims`를 갖춘다(`tests/test_motion.py`가 확인). 세 단계는 한 가지 비유에서 나와야 한다: editorial은 종이(표지가 걷히고, 장이 넘어가고, 활자가 찍힘), stage는 무대(조명이 열리고, 카메라가 지나가고, 카드가 바닥에서 일어섬), tree는 나무(땅속에서 밝아지고, 타고 오르고, 새순처럼 펴짐). `intro`가 화면을 가리는 덮개를 쓰면 `go(…, instant)`에서 반드시 치운다(건너뛰거나 바로 이동할 때 덮개가 남지 않게).

### 공통 문법 (engine/motion.js → `MO`)
테마는 0.25~2.1초의 속도와 감속 곡선을 숫자로 박지 않고 이름으로 쓴다: `duration: MO.base, ease: MO.enter`.
| 속도 | 초 | 쓰임 | 곡선 | 기본값 | 쓰임 |
|---|---|---|---|---|---|
| `quick` | .35 | 퇴장·작은 표시 | `enter` | power3.out | 등장 |
| `fast` | .55 | 짧은 등장 | `settle` | expo.out | 빠르게 와서 길게 내려앉음 |
| `base` | .8 | 기본 등장 | `exit` | power2.in | 퇴장 |
| `slow` | 1.1 | 흐림 걷힘·막대·면 | `move` | power2.inOut | 카메라·자리 옮김 |
| `long` | 1.5 | 큰 글씨·숫자 세기 | `draw` · `wipe` | power3.inOut · expo.inOut | 선 긋기 · 면이 밀고 들어옴 |
| `cam` | 2 | 카메라·배경 | `soft` | power1.out | 밝기만 바뀜 |

- 테마의 결은 `theme.json`의 `"motion": {"tempo": 1.1, "enter": "expo.out"}`로만 바꾼다(`tempo` 0.7~1.4, 클수록 느긋). 지금은 briefing·editorial·minimal이 느긋하게(1.1), grid가 빠르고 단호하게(0.9).
- 원고의 `speed`는 엔진이 장 바꿈·장 안 연출·카메라·오프닝에 한꺼번에 건다. 테마가 따로 곱하지 않는다. 끝없이 도는 배경(`repeat: -1`)과 셰이더·3D의 자체 시계는 그대로다.

## 4. 마우스 오버 (engine/hover.js — 모든 테마 공통)
| 단계 | 내용 | 쓰는 테마 |
|---|---|---|
| `light` | 올린 항목이 떠오르고 같은 줄 나머지는 물러남 · `more:` 풀이 말풍선 · 표·목차·막대 줄 강조 · 차트 풀이 | classic · briefing · editorial · zoom · voyage · maker · route · minimal · meadow |
| `full` | light + 카드 3D 기울기와 빛 반사 · 커서 조명 · 배경 시차 · 큰 글씨 시차 · 배경이 커서에 반응(`pointer`) | keynote · launch · glass · grid · data · stage · tree · terrain · deep · cave · clockwork · leaf · spaces · smartfarm · treelite · field · orbit · breeze · motion · poster · basic |

- 원고 맨 위 `hover: off | light | full` 로 덮어쓸 수 있다.
- **자동 커서**(`cursor: auto`, 기본): 마우스 없이도 장마다 핵심 항목을 짚는 커서. 시그니처 선의 머리 점과 같은 모양·색(`--sig`)이라 테마가 따로 만들지 않는다. 테마의 `pointer()`·기울기·조명이 실제 마우스와 똑같이 반응해야 한다.
- 테마 배경이 커서에 반응하려면 `DeckBG.pointer(x, y)`(0~1)를 둔다. 느리게 따라오게(지연 1~2초) 하고, 발표 글보다 튀지 않게.
- 마우스가 없거나 2.5초 멈추면 조명·커서가 사라진다. 오버는 **덤**이다 — 꼭 필요한 말은 `more:`가 아니라 화면에 쓴다.

## 5. 점검 (새 테마·고친 테마 모두)
1. `python3 scripts/build.py examples/sample.yaml --theme 이름` 과 `showcase.yaml` 둘 다 빌드
2. `node scripts/check.js 파일.html --press` → 오류 0 · 넘침 0 · 외톨이 줄 0 · 작은 글자 0 · 대비 부족 0 · 깨진 그림 0 · 글 겹침 0 · 가려진 글 0 · 도형 밖 글 0 · 제목 침범 0 · 빈 화면 0, 누름 횟수 = 장 수 − 1
   `--motion-only`로 움직임도: 오프닝 2.5초 · 장 바꿈 1.5초 · 장 안 연출 8초(org 제외) 이하, 넘김 도중 글자 겹침 0
3. `--print`로 인쇄에서 사라지는 글 0, `?scroll`로 열어 모든 장이 보이는지
4. `tests/test_deck.py` 통과 (토큰·훅·모드 검사 포함)
5. `docs/previews/`에 미리보기를 만들고 README 테마 표에 한 칸

## 6. 맞춤 템플릿 (scripts/tailor.py)
초안의 성격·분량에 맞춘 **자료별 템플릿**. 테마를 새로 만들지 않고 위 기준을 모두 물려받는다.
| 바꾸는 것 | 바꾸지 않는 것 |
|---|---|
| 바탕 테마 선택, 강조색 묶음(대비 3:1 맞춤), `hover`·`cursor`, `speed`·`hold`, 분량 기준(`density`) | 무대·여백·글 크기 위계, 레이아웃, 연출 세 겹, 시그니처, 조작, 모드, 오프라인 |
`tokens`에는 색·모양 토큰(`--ac1 --ac2 --ac3 --grad --glow --glow2 --hv-shadow --spot --sig --sig-base --ink … --radius`)만 쓸 수 있고, 빌드가 그 밖의 토큰·외부 주소를 막는다.

### 비교 보드와 데이터 장
- 23개 테마의 `versus`는 한 행에서 같은 항목의 좌우 값만 비교합니다. 수치와 단위는 원고대로 보이고, 음수·범위·문자 등 0부터 시작하는 길이로 오해할 수 있는 값은 막대 없이 표시합니다. 어느 쪽이 우수한지는 자동으로 추정하지 않습니다.
- 각 테마는 `engine/comparison.css`의 개별 재질·선·막대 토큰을 사용합니다. 일반 모드에서 항목별 막대와 숫자가 순서대로 나타나고, 한 장 한 누름은 유지됩니다. Launch는 비교 장에서 빛 고리를 읽는 면 아래로 내립니다.
