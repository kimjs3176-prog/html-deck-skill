<p align="center"><img src="docs/previews/showcase-launch.jpg" alt="html-deck — 언팩 스타일 테마, 새 레이아웃·인포그래픽 14장" width="100%"></p>

<p align="center"><strong>초안 문서나 원고만 주면, 인터넷 없이 열리는 HTML 발표자료 한 파일을 만드는 Claude Code 스킬</strong></p>

<p align="center">
  <img alt="Claude Code skill" src="https://img.shields.io/badge/Claude_Code-skill-d97757">
  <img alt="Themes" src="https://img.shields.io/badge/themes-19-ff9f43">
  <img alt="Layouts" src="https://img.shields.io/badge/layouts-21-7c5cff">
  <img alt="Infographics" src="https://img.shields.io/badge/infographics-7-0ea5a0">
  <img alt="Offline" src="https://img.shields.io/badge/offline-single_HTML-2ea44f">
</p>

---

**html-deck**은 보고서·기획안 같은 **초안을 장 단위로 구조화**하고, 숫자·비율·과정·비교를 **인포그래픽으로 구성**해
1920×1080 무대의 HTML 발표자료로 만듭니다. 디자인과 움직임은 엔진과 테마가 맡고, 쓰는 사람(또는 Claude)은 **무엇을 어느 장에 담을지**만 정합니다.
결과는 파일 하나라 메일·USB로 옮겨 크롬·엣지에서 바로 엽니다.

어느 테마로 만들어도 같은 **시그니처 — 이어지는 한 줄**이 발표 전체를 꿰뚫습니다. 제목 밑줄이었다가, 장을 넘기면 오른쪽으로 빠져나가 다음 장에서 다시 그어지고, 진한 부분의 길이로 발표가 얼마나 왔는지 보여 줍니다.
마우스를 올리면 항목이 떠오르고 나머지는 물러나며, 원고에 적어 둔 풀이(`more:`)가 말풍선으로 뜹니다.
마우스를 잡지 않아도 **자동 커서**가 장마다 강조 항목(`hot`)과 풀이가 있는 항목을 차례로 짚어 줍니다 — 리모컨만으로 발표해도 같은 연출이 납니다.

> **English** — A Claude Code plugin that turns a draft report (.md .txt .docx .hwp .hwpx .odt .pptx .xlsx .pdf) or a short YAML talk script into one offline HTML presentation.
> Twelve themes (classic report, policy briefing, architectural grid, data dashboard, Keynote-style, product-launch style, interactive glass, zoom canvas, editorial, 3D stage, 3D tree, particles) sharing one signature motion — a single continuous line that threads every slide — plus hover interactions, twenty layouts including
> seven infographic types, built with GSAP, Motion, OGL, Rough Notation, Lenis, PixiJS, Anime.js, Lottie, ECharts, D3, Three.js and Tailwind/DaisyUI.

## 빠른 시작

**1. 설치** — Claude Code에서
```
/plugin marketplace add kimjs3176-prog/html-deck-skill
/plugin install html-deck@html-deck-skill
```
플러그인 없이 쓰려면 `plugin/skills/html-deck` 폴더를 `~/.claude/skills/`에 복사해도 됩니다.

**2. 맡기기** — 이렇게 요청합니다.
- "이 보고서(hwpx)로 발표자료 만들어 줘"
- "성과 발표 16장, 키노트처럼"
- "신기술 소개를 언팩 스타일로, 숫자는 인포그래픽으로"

스킬이 초안을 구조화하고 원고를 다듬은 뒤, 빌드와 점검까지 합니다.

<details>
<summary><b>직접 명령으로</b></summary>

```bash
pip install -r plugin/skills/html-deck/requirements.txt
D=plugin/skills/html-deck
python3 $D/scripts/draft.py 초안.hwpx --outline                     # 초안 → 어느 내용을 어느 장으로
python3 $D/scripts/draft.py 초안.hwpx -o deck.yaml --theme classic  # 뼈대 원고
python3 $D/scripts/tailor.py 초안.hwpx                              # 성격·분량 진단 → 맞춤 템플릿 추천
python3 $D/scripts/draft.py 초안.hwpx -o deck.yaml --tailor         # 진단 + 맞춤 템플릿 + 그 템플릿을 쓰는 뼈대 원고
python3 $D/scripts/build.py deck.yaml                               # → deck.html
python3 $D/scripts/build.py $D/examples/showcase.yaml --theme keynote -o out/keynote.html
# 점검·내보내기 (Node.js 18+ · Playwright)
npm i -D playwright && npx playwright install chromium
node $D/scripts/check.js deck.html --press
python3 $D/scripts/facts.py deck.yaml 초안.hwpx                    # 장에 쓴 숫자가 원문에 있는지 맞춰 봄
python3 $D/scripts/proof.py deck.yaml                              # 맞춤법·끝맺음·남은 메모 (빌드할 때도 저절로 알림)
python3 $D/scripts/export.py deck.html --pdf deck.pdf --sheet 미리보기.jpg
python3 $D/scripts/build.py deck.yaml -o deck.pptx                   # 파워포인트로 바로 받기(글을 고칠 수 있음, HTML도 함께 나옴)
python3 $D/scripts/export.py deck.html --pptx deck.pptx               # 파워포인트(장마다 완성 화면 + 발표자 노트, pip install python-pptx)
python3 $D/scripts/export.py deck.html --pptx-edit deck-고침용.pptx   # 글을 파워포인트에서 고칠 수 있는 파일(글은 글상자, 차트·표는 파워포인트 것, 카드는 배경 그림)
python3 $D/scripts/export.py deck.html --pptx-motion deck-움직임.pptx # 글도 고치고 파워포인트 애니메이션으로 움직이는 파일(영상 없음)
python3 $D/scripts/screens.py 화면.yaml -o 보고.pptx --base 양식.pptx  # HTML 로 만든 화면을 일반 PPT·기관 양식 슬라이드 안에
```

PDF·PPTX·미리보기에는 이번 실행에서 완전히 캡처한 장만 사용합니다. 브라우저 오류나 캡처 누락이 있으면 기존 결과를 덮어쓰지 않습니다. `--png` 폴더를 다시 쓰면 앞 번호 PNG만 갱신하며, 다른 PNG는 지우지 않습니다.
</details>

## 1. 초안 → 구조화

**맞춤 템플릿** — `scripts/tailor.py`는 초안의 성격(보고·제안·정책·성과·기술 공개·데이터·교육·강연·시연·디자인)과 분량(글자 수·요점·숫자·표)을 진단해, 12개 테마 중 하나를 바탕으로 강조색(바탕 대비 3:1 이상 자동 보정)·연출 속도·오버 단계·분량 기준을 맞춘 `*.template.yaml`을 만듭니다. 새 테마가 아니라 바탕 테마의 기준(시그니처 한 줄·한 장 한 누름·점검)을 그대로 물려받습니다.

`scripts/draft.py`는 초안을 읽어 장 단위로 나누고, 내용의 생김새를 보고 레이아웃을 고릅니다.
- **읽는 형식:** `.md` `.txt` `.docx` `.hwp` `.hwpx` `.odt` `.pptx`(기존 파워포인트) `.xlsx` `.csv`(표 → 차트) `.pdf`(pdftotext가 있을 때. 한글에서 PDF로 저장한 문서의 제목·목록·표도 되살립니다)
- **알아보는 보고서 머리표:**
  - 제목: `Ⅰ.` `1.` `가.`
  - 장 하나가 되는 요점: `□`
  - 항목: `○`
  - 세부: `-`

```text
$ python3 scripts/draft.py examples/draft-sample.md --outline
 1. cover        스마트 관수 기술 이전 성과 보고        ← 문서 제목 → cover
 2. agenda       목차                                 ← 큰 제목 4개 → agenda(목차)
 4. infographic  현장 문제                             ← "10명 중 7명" → 인포그래픽 ratio(픽토그램)
 5. compare      기존과 개선                           ← 기존/개선 짝 → compare
 7. steps        주요 경과                             ← 연도 목록 → steps
 9. infographic  핵심 지표                             ← 백분율 여러 개 → 인포그래픽 rings
10. chart        연도별 계약 실적                       ← 숫자만 있는 표 → 차트
11. table        이전 방식 비교                         ← 표 → 표(table)
13. plan         확산 과제                             ← 계획·과제 묶음 → plan
```

- 원문은 각 장의 발표자 메모(`notes`)에 그대로 남습니다.
- 숫자는 원문 그대로 씁니다.
- 그다음 Claude가 [`references/STRUCTURE.md`](plugin/skills/html-deck/references/STRUCTURE.md)에 따라 흐름을 다시 짭니다. 장 제목을 "핵심 지표" 같은 주제가 아니라 "물은 38% 덜 씁니다" 같은 주장으로 바꾸고, 글만 있는 장은 숫자·인포그래픽으로 바꿉니다.
- 흐름 틀은 성과 보고, 신제품 공개, 기술이전 설명회, 제안, 면접, 강연 여섯 가지가 있습니다.

<p align="center"><img src="docs/previews/draft-classic.jpg" alt="초안(draft-sample.md)을 그대로 구조화해 만든 14장 — classic 테마" width="100%"></p>

## 2. 인포그래픽 13종

| `type` | 이럴 때 | 움직임 |
|---|---|---|
| `ratio` | "10명 중 7명" | 픽토그램이 차례로 나타나고, 해당하는 수만큼 강조색 |
| `rings` | 목표 대비 달성률 | 진행 고리가 그 비율만큼 그려지며 숫자가 올라감 |
| `funnel` | 참석 → 상담 → 계약처럼 줄어드는 수 | 막대가 가운데에서 자람 |
| `cycle` | 수집 → 분석 → 실행 → 학습 순환 | 화살표 고리가 그려지고 단계가 하나씩 |
| `pyramid` | 바탕에서 위로 쌓이는 효과 | 층이 차례로 |
| `versus` | 기존 대비 새 방식 수치 | 가운데에서 양쪽으로 막대 |
| `matrix` | 효과×난이도 같은 두 기준의 네 칸 | 칸이 튀어나옴 |
| `lanes` | 누가(줄) × 언제(칸) 무엇을 하나 | 역할 이름표 뒤로 할 일이 점으로 |
| `branch` | 조건에 따라 갈라지는 처리 | 물음에서 갈래 선이 뻗음 |
| `stairs` | 끝까지 차근차근 오르는 순서 | 칸이 하나씩 높아지고 끝에 깃발 |
| `parts` | 신청서·문서·물건의 부분별 풀이 | 부분마다 선이 그어지며 풀이 |
| `gantt` | 할 일마다 다른 기간(추진 일정) | 막대가 시작한 달부터 자라고, 한때의 일은 마름모로 꽂힘 |
| `hierarchy` | 추진 체계·조직도 | 총괄에서 갈래로 선이 뻗고 분과가 떠오름 |

여기에 네 레이아웃이 더 있습니다.
- `big`: 한 장에 아주 큰 숫자 하나
- `spotlight`: 제품 그림과 사양 공개
- `table`: 비교표(✓/—, 추천 열 강조)
- `screen`: 화면 그림 위에 누를 곳 번호, 옆에 순서(이용 방법 안내)
- `callouts`: 시제품·장비 사진의 부분마다 번호, 같은 번호로 풀이

## 3. 테마 34종

같은 예시 원고(`examples/showcase.yaml`, `examples/sample.yaml`)를 테마만 바꿔 만들었습니다.

<table>
<tr><td width="50%"><b>keynote</b> 키노트 스타일 · 어두움<br><sub>검은 무대, 큰 글씨, 넉넉한 여백. 흐릿했다 또렷해지는 등장, Motion 스프링으로 '툭' 자리 잡는 카드, 디졸브 장 바꿈</sub><br><img src="docs/previews/showcase-keynote.jpg"></td>
<td width="50%"><b>launch</b> 언팩 스타일 · 어두움<br><sub>OGL 셰이더로 그린 푸른·보랏빛 빛의 고리. 표지에서 빛이 열리며 시작하고, 장이 바뀔 때 빛이 화면을 쓸고 지나감</sub><br><img src="docs/previews/showcase-launch.jpg"></td></tr>
<tr><td><b>classic</b> 기본 프레젠테이션 · 밝음 · 기본값<br><sub>흰 바탕, 남색 글씨. 표지·마무리는 비스듬히 잘린 남색 면 두 겹, 구분 장은 화면을 덮는 남색과 전체 부 목록, 내용 장 오른쪽 위에 지금 부. 손글씨 밑줄. 보고와 인쇄용</sub><br><img src="docs/previews/showcase-classic.jpg"></td>
<td><b>glass</b> 인터랙티브 글래스 · 어두움<br><sub>커서를 따라 흐르는 빛 덩어리, 커서 주변에만 드러나는 격자, 마우스를 올리면 3D로 기울며 빛이 반사되는 유리 카드. 짚어 가며 설명·시연</sub><br><img src="docs/previews/showcase-glass.jpg"></td></tr>
<tr><td><b>zoom</b> 줌 캔버스 · 밝음<br><sub>모든 장이 큰 캔버스 한 장 위에. 표지를 가운데 두고 묶음마다 색 원이 시계 방향으로 둘러서고, 카메라가 멀어졌다 다가가며 날아감. O 키 전체 보기, 장을 눌러 이동, 휠로 둘러보기</sub><br><img src="docs/previews/showcase-zoom.jpg"></td>
<td><b>stage</b> 3D 무대 · 어두움<br><sub>세 가지 색 빛이 드는 전시 홀을 카메라가 장마다 걸어 들어감(블렌더로 구운 빛). 면접·개인 발표</sub><br><img src="docs/previews/stage.jpg"></td></tr>
<tr><td><b>editorial</b> 라이트 에디토리얼 · 밝음<br><sub>종이 바탕과 명조 제목의 잡지형, 손글씨 밑줄. 가장 가볍고 인쇄에 잘 맞음</sub><br><img src="docs/previews/editorial.jpg"></td>
<td><b>tree</b> 한 그루 · 어두움 · 3D<br><sub>씨앗 → 뿌리 → 새싹 → 줄기 → 수관 → 새벽. 장마다 나무가 자람. 느린 PC는 장면 그림으로 자동 전환</sub><br><img src="docs/previews/tree.jpg"></td></tr>
<tr><td><b>briefing</b> 정책 브리핑 · 밝음<br><sub>아이보리 종이, 세이지 그린·골드. 색 띠를 두른 숫자 카드(증감·추이선·게이지), 상태 배지가 붙는 로드맵, 금색 모서리 장식. 정책·사업 브리핑, 기관 보고</sub><br><img src="docs/previews/sample-briefing.jpg"></td>
<td><b>grid</b> 건축 그리드 · 밝음/검정<br><sub>아이보리와 검정 두 면, 빨간 띠, 가는 제도선 테두리, 굵은 제목. 표지·구분·인용은 검정 면이 무대를 가르고, 비교는 좌우 두 면의 사양표로</sub><br><img src="docs/previews/showcase-grid.jpg"></td></tr>
<tr><td><b>data</b> 데이터 대시보드 · 어두움<br><sub>남색 격자 위 청록·호박색 빛, 고정폭 색인과 모서리 표식, 표지의 빛나는 연결망, 계기판처럼 켜지는 숫자 카드와 로드맵. 데이터·AI·기술 구조</sub><br><img src="docs/previews/sample-data.jpg"></td>
<td><b>basic</b> 파티클 · 어두움<br><sub>PixiJS 빛 입자와 오로라. 입자가 커서를 피하고 별자리 선으로 이어짐. 3D 없이 가벼움</sub><br><img src="docs/previews/basic.jpg"></td></tr>
<tr><td><b>field</b> 3D 데이터 들판 · 어두움<br><sub>숲빛 들판에 기둥이 물결치고 씨앗이 떠오름. 장마다 카메라가 들판 위를 돌고, 표지는 들판에서 떠오르며 시작. 기관 소개(org) 장의 3D 건물과 잘 어울림. AI·데이터·디지털 전환</sub><br><img src="docs/previews/showcase-field.jpg"></td>
<td><b>orbit</b> 다크 그라디언트 · 어두움<br><sub>검정 위 보라·파랑 그라디언트, 도는 빛 고리로 열리는 표지, 위쪽 장 이동 막대, 큰 유령 번호의 구분 장. 기관·사업 소개, 행사 발표</sub><br><img src="docs/previews/sample-orbit.jpg"></td></tr>
<tr><td><b>voyage</b> 행성 항해 · 어두움 · 3D<br><sub>단원마다 항성계 하나. 우주선이 앞장서고, 단원이 바뀌면 별빛이 늘어난 통로로 항성간 이동. 항성계마다 구도가 다르고, 마지막 장의 밤하늘에 북두칠성이 크게 이어짐. O 키로 여정 전체 지도</sub><br><img src="docs/previews/voyage.jpg"></td>
<td><b>treelite</b> 가벼운 한 그루 · 어두움<br><sub>tree의 가벼운 판(SVG). 장마다 가지와 잎이 늘어남. 그래픽카드 없는 노트북에서도 부드러움</sub><br><img src="docs/previews/sample-treelite.jpg"></td></tr>
<tr><td><b>breeze</b> 맑은 유리 · 밝음<br><sub>흰 바탕에 번지는 연둣빛·하늘빛, 반투명한 단원 메뉴 막대, 둥근 흰 카드. 표지는 겹친 문서와 물방울, 마무리는 어두운 숲빛. 서비스·제도 소개, 신청 안내</sub><br><img src="docs/previews/showcase-breeze.jpg"></td>
<td><b>motion</b> 카메라 워크 · 어두움<br><sub>먹빛 바탕의 모션그래픽형. 조리개가 열리는 표지, 장마다 다가가고 물러나는 카메라, 색 띠가 쓸고 가는 구분 장, 선이 터지는 큰 숫자. 행사 오프닝, 성과·홍보 발표. 채워 쓰는 원고는 <code>examples/motion.yaml</code></sub><br><img src="docs/previews/motion-motion.jpg"></td></tr>
<tr><td><b>maker</b> 작성 과정 · 밝음<br><sub>슬라이드가 눈앞에서 만들어지는 연출. 마우스 커서가 도형·카드·차트를 끌어서 그리고, 글은 자판으로 한 글자씩 타이핑. 기획 과정 설명, 교육·워크숍. 채워 쓰는 원고는 <code>examples/maker.yaml</code></sub><br><img src="docs/previews/maker-maker.jpg"></td>
<td><b>route</b> 길 안내 지도 · 밝음<br><sub>크림색 종이 지도와 등고선, 굵은 제목. 초록 면 위 점선 길에서 구분 장이 정류장이 되고 표식이 걸어감. 목차는 노선도, 단계는 굽이치는 길. 업무 절차·이용 방법 안내, 실습 교육. 채워 쓰는 원고는 <code>examples/route.yaml</code></sub><br><img src="docs/previews/route-route.jpg"></td></tr>
<tr><td><b>poster</b> 색면 포스터 · 밝음/색면<br><sub>코발트·주홍·분홍 세 잉크. 표지·구분·한 문장 장은 화면 전체가 한 색이 되고, 겹쳐 찍은 도형이 장마다 자리를 옮김. 카드도 색면으로. 포트폴리오·브랜드·전시·캠페인. 채워 쓰는 원고는 <code>examples/portfolio.yaml</code></sub><br><img src="docs/previews/portfolio-poster.jpg"></td>
<td><b>minimal</b> 미니멀 럭셔리 · 밝음<br><sub>회색 벽, 아주 가는 글씨, 물건 하나. 전등이 켜지며 시작하고 장이 바뀔 때 불빛이 잠깐 낮아짐. 제품·시제품 소개. 예시 원고는 <code>examples/product.yaml</code></sub><br><img src="docs/previews/product-minimal.jpg"></td></tr>
<tr><td><b>terrain</b> 산과 호수 · 어두움 · 3D<br><sub>실사 느낌의 폭포와 호수, 산허리를 감도는 구름. 장마다 카메라가 날아가고 하루가 새벽에서 밤으로 흐름. 커서에 물결·숲·새떼·판이 반응. 채워 쓰는 원고는 <code>examples/terrain.yaml</code></sub><br><img src="docs/previews/sample-terrain.jpg"></td>
<td><b>spaces</b> 색의 방 · 선명한 색 · 3D 공간 이동<br><sub>색이 다른 방 여섯 개가 아치문으로 이어진 집. 장을 넘기면 카메라가 문을 지나 옆방으로 천천히 들어가고, 표지는 하늘에서 천장으로 내려오며 시작. 물결치는 수영장, 쏟아져 쌓이는 공, 나선 계단이 커서에 반응. 신제품·브랜드·청년·문화·행사. 채워 쓰는 원고는 <code>examples/spaces.yaml</code></sub><br><img src="docs/previews/spaces-spaces.jpg"></td></tr>
<tr><td><b>smartfarm</b> 스마트팜 · 선명한 색 · 3D 공간 이동<br><sub>토마토 유리온실, 수경재배실, 불빛 가득한 수직농장, 수확물이 쏟아지는 선별장, 드론이 나는 과수원, 새싹이 자라는 관제실을 문으로 지나감. 잎은 바람에 흔들리고 커서가 지나가면 비켜남. 스마트농업·농식품 기술·기술이전·청년농. 채워 쓰는 원고는 <code>examples/smartfarm.yaml</code></sub><br><img src="docs/previews/smartfarm-smartfarm.jpg"></td>
<td><b>paper</b> 종이 조형 · 밝음 · 3D<br><sub>파스텔 색종이를 겹겹이 오려 세운 풍경(들판·마을·바다). 장마다 보는 각도와 거리가 달라 종이의 깊이가 드러나고, 장이 나아갈수록 앞쪽 풍경이 솟아오르며 빛이 아침에서 저녁으로 바뀜(블렌더로 구운 그늘). 교육·문화·지역·ESG·따뜻한 이야기</sub><br><img src="docs/previews/paper.jpg"></td></tr>
<tr><td><b>showroom</b> 쇼룸 · 밝음 · 3D<br><sub>밝은 전시실에 작품이 하나씩 놓여 감. 장이 나아갈수록 받침대 여덟 개에 색 조형물이 솟고 조명이 켜지며, 마지막 장에 전시실 전체가 보임. 장마다 카메라 구도가 다르고 공이 굴러 다음 받침대로 감(블렌더로 구운 빛). 제품·서비스 소개·포트폴리오·성과 전시</sub><br><img src="docs/previews/showroom.jpg"></td>
<td><b>city</b> 미니어처 도시 · 어두움 · 3D<br><sub>해 질 녘의 작은 도시. 발표가 나아갈수록 동네 여덟 곳이 하나씩 땅에서 솟고 창과 가로등에 불이 켜지며, 마지막 장에 불 켜진 도시 전체가 보임. 장마다 카메라 구도가 다름(비스듬히·위에서·큰길을 따라·가까이). 로드맵·단계별 추진·성장 이야기</sub><br><img src="docs/previews/city.jpg"></td></tr>
<tr><td><b>ink</b> 먹과 물 · 밝음 · 3D<br><sub>한지 위의 수묵 산수. 먹 한 방울이 번지며 열림. 겹마다 다른 산줄기 사이로 구름이 흐르고 시냇가에 노송·정자·학. 나아갈수록 산이 한 겹씩 그려지고, 마지막 장에 붉은 해가 뜸. 장마다 카메라 구도가 다르고 내용 장은 여백을 넓게 씀(C++로 만든 종이·먹 결). 전통·문화·인문·기관 연혁·비전 선포</sub><br><img src="docs/previews/ink.jpg"></td>
<td><b>deep</b> 심해 탐험 · 어두움 · 3D<br><sub>작은 잠수정과 함께 바닷속으로 내려감. 햇살 드는 산호초에서 고래가 지나는 어스름과 해파리 떼를 지나, 마지막 장에 스스로 빛나는 심해 정원에 닿음. 커서를 움직이면 물고기 떼가 비켜 감(C++로 만든 물빛·산호 결). 해양·수산·환경·탐사·연구</sub><br><img src="docs/previews/deep.jpg"></td></tr>
<tr><td><b>cave</b> 수정 동굴 · 어두움 · 3D<br><sub>등불 단 작은 배를 따라 지하의 강을 나아감. 자수정·에메랄드·호박·장미·사파이어 빛 수정이 차례로 켜져 물에 비치고, 마지막 장의 큰 방에 물에서 솟은 수정 왕관이 빛남. 신기술 공개·비전 선포·잠재력과 발굴</sub><br><img src="docs/previews/cave.jpg"></td>
<td><b>clockwork</b> 태엽 기계 · 어두움 · 3D<br><sub>황동 톱니와 증기로 움직이는 스팀펑크 기계 속. 빛나는 유리구슬이 레일을 타고 앞장서고, 닿는 곳마다 보일러·피스톤·구슬 나선·진공관·추가 깨어나 마지막 장에 커다란 시계가 켜짐. 기술사업화·제조·공정·혁신 과정</sub><br><img src="docs/previews/clockwork.jpg"></td></tr>
<tr><td><b>leaf</b> 잎 속의 세계 · 어두움 · 3D<br><sub>이슬 맺힌 잎 위에서 기공을 지나 세포 숲, 물관, 세포 속, 엽록체까지 들어가는 접사 여행. 실제 잎 스캔과 얕은 초점, 물방울 굴절로 사진처럼 보임. 햇살 한 알이 앞장섬. 생명공학·바이오·종자·식물·탄소중립·연구개발</sub><br><img src="docs/previews/leaf.jpg"></td>
<td><b>meadow</b> 바람의 들판 · 밝음 · 3D<br><sub>바람 한 줄기를 따라 걷는 파스텔빛 들길. 물결치는 풀밭에서 징검다리, 돌 아치 유적, 꽃나무 숲을 지나 마지막 장에서 구름바다 위에 뜬 섬이 보이는 벼랑에 닿음. 아침에서 노을로 바뀌고 커서가 지나는 자리의 풀이 누움. 지역·관광·환경·교육·청년·비전</sub><br><img src="docs/previews/meadow.jpg"></td></tr>
</table>

### 모든 테마에 공통
| | |
|---|---|
| 시그니처 — 이어지는 한 줄 | 선 하나가 장을 꿰뚫음. 내용 장은 제목 밑줄, 표지·구분·마무리는 제목 폭, 제목 없는 장은 아래 여백 선. 진한 부분 = 진행 정도. 은은하게, 테마는 색만 바꿈 (`signature: false`로 끔) |
| 구분 장 눈금선 | 단원이 2개 이상이면 구분 장 아래에 단원마다 눈금과 이름, 점이 지금 단원으로 옮겨 감 |
| 짚은 것만 색 채우기 `point:` | 단계·목차·카드·구성도에서 말하는 항목만 색이 차고 나머지는 선 그림. 저절로 하나씩, 누를 때마다, 또는 한 항목만 |
| 문장 속 알약 `((clock 3시간))` | 핵심 숫자를 아이콘 달린 색 알약으로 |
| 문장 속 사진 `((사진.jpg))` | 큰 소개 문장 사이에 작은 사진을 끼움 |
| 여러 해 실적판 `stats` + `years` | 지표 2~6개를 칸마다 지금 값과 연도별 막대로. 초안의 `지표 × 연도` 표는 저절로 이 장이 됨 |
| 글자 앞에 선 사람·제품 `front:` | 배경을 지운 PNG를 큰 제목 앞에 겹침 |
| 오프닝·구분·마무리의 한 줄 | 오프닝은 선이 먼저 그어지고 표지 글이 뒤따름. 구분 장은 지나온 부가 점으로 남음. 마지막 장은 선이 끝까지 찬 뒤 제목 밑으로 모여 닫힘 |
| 테마다운 오프닝과 장 바꿈 | 29개 테마 모두 저마다의 오프닝·장 바꿈·등장을 갖춤 (editorial은 종이 넘기기, stage는 조명과 카메라, tree는 나무 타고 오르기 …). 오프닝은 `intro: false`로 끔 |
| 뜻이 있는 움직임 | 갈래길·단계·순환·해부도는 빛 한 점이 길을 따라 달리고, 계단은 솟아올라 깃발이 펼쳐지고, 화면의 번호는 내려꽂히며 물결을 남김 |
| 앞 장과 이어지는 글 | 목차 항목 → 구분 장 제목, 숫자 → 다음 장 큰 숫자처럼 같은 글이 이어지면 사라지지 않고 새 자리로 옮겨 감. 자동 (`link: false`로 끔) |
| 마우스 오버 `light` | 올린 항목이 떠오르고 나머지는 물러남 · `more:` 풀이 말풍선 · 표·목차·막대 줄 강조 · 차트 값 풀이 (classic · briefing · editorial · zoom) |
| 마우스 오버 `full` | light + 카드 3D 기울기·빛 반사 · 커서 조명 · 배경 시차 · 배경이 커서에 반응 (keynote · launch · glass · stage · tree · basic) |
| 자동 커서 | 마우스 없이도 장의 연출이 끝나면 선의 머리 점 모양 커서가 핵심 항목을 짚음 (`cursor: off`로 끔). 사람이 마우스를 움직이면 바로 양보 |
| 장면 흐름 | 일반 PPT식 넘김(밀어내기·닦아내기·검은 화면 페이드)을 쓰지 않음. 배경은 끊기지 않고, 앞뒤 장의 같은 글·숫자·카드가 자리를 옮겨 이어짐 — `references/FLOW.md` |
| 기준 | 새 테마도 같은 원고·한 장 한 누름·같은 조작·오프라인 한 파일 — `references/THEMES.md` |

여러 해 실적판과 문장 속 사진 — 예시 원고 `examples/results.yaml`

![여러 해 성과 보고 예시](docs/previews/results-classic.jpg)

## 원고는 이렇게

```yaml
title: 신기술 소개
theme: launch                     # classic · briefing · grid · data · keynote · launch · glass · zoom · editorial · stage · tree · basic
slides:
  - layout: big
    kicker: 처리 속도
    value: "3.2"                  # 0부터 세어 올라감
    unit: 배
    title: 같은 일을 ==세 배 넘게 빨리== 끝냅니다
  - layout: infographic
    type: ratio
    title: 현장 ==10명 중 7명==이 같은 불편을 겪습니다
    value: 7
    total: 10
    icon: person
  - layout: infographic
    type: versus
    title: 같은 일, ==다른 결과==
    left: {name: 기존 방식}
    right: {name: 새 기술}
    rows:
      - {label: 처리 시간, left: 48, right: 15, unit: 분}
```

- **화면 가득 사진:** 표지·구분·한 문장·인용·마무리 장에 `photo: 사진.jpg`를 더하면 사진이 전체에 깔립니다.
- **두 톤 제목 · 어긋난 사진:** `tail:`은 제목 아래에 같은 크기의 흐린 글을 잇고, `photos`의 `spread: true`는 사진 2~4장을 크기와 높이를 달리해 놓습니다.
- **폭을 채우는 제목 · 흐르는 사진:** `wide: true`는 제목을 화면 끝까지 키우고, `photos`의 `film: true`는 사진 3~8장을 옆으로 흘려보냅니다.
- **글자 표시:** `==강조==`, `**굵게**`, `\n` 줄바꿈을 씁니다.
- **발표자 메모:** 모든 장에 `notes:`를 붙일 수 있습니다.
- **더 보기:** 전체 형식은 [`references/WRITING.md`](plugin/skills/html-deck/references/WRITING.md)에 있습니다. 예시 원고는 [`sample.yaml`](plugin/skills/html-deck/examples/sample.yaml)(16장)과 [`showcase.yaml`](plugin/skills/html-deck/examples/showcase.yaml)(22장)입니다.

## 레이아웃 28종

| 레이아웃 | 쓰는 곳 |
|---|---|
| `cover` `section` `question` `quote` `ending` | 표지, 구분, 질문, 인용, 마무리(표지와 짝을 이룸) |
| `big` | 한 장 한 메시지: 아주 큰 숫자 또는 한 문장 |
| `agenda` | 목차. 지금 다룰 항목만 진하게 할 수 있음 |
| `cards` `steps` `compare` `plan` | 특장점 카드, 경과 타임라인, 기존 → 개선, 계획 열 |
| `stats` `chart` `table` | 큰 숫자 + 막대, 여러 해 실적판, ECharts 차트, 비교표 |
| `infographic` | 위 13종 |
| `bento` | 크기가 다른 칸 3~7개에 숫자·그래프·글·사진·인용을 섞어 한눈에 |
| `works` | 작업·실적 목록. 짚은 줄의 사진이 오른쪽에 나타남. `wall: true`면 사진을 가득 깐 벽 |
| `case` | 작업 한 건: 전·후 사진 비교, 사실 띠, 결과 숫자, 짧은 이야기 |
| `statement` | 소개·취지 한 문단을 크게. 읽는 차례대로 밝아짐 |
| `roster` | 협력 기관·고객·참여자 이름 색인. 이름 수에 맞춰 글자 크기가 정해짐 |
| `photos` `spotlight` `screen` `callouts` | 사진 1~4장, 제품 공개(가운데 그림 + 양옆 사양), 화면 따라 하기(번호 + 순서), 제품 사진 짚어 보기(번호 + 풀이) |
| `search` `network` `embed` | 검색 장면, D3 관계도, Lottie·Spline |
| `org` | 기관 소개: 건물 사진을 보고 적은 규모(층수·폭·유리·지붕·옆 동)로 3D 건물이 기초부터 지어지고, 끝나면 끌어서 360° 항공 시점 |

## PPT에 HTML 화면 넣기

발표는 파워포인트로 하고, 표현이 필요한 부분만 HTML로 만들어 슬라이드 안에 넣는 방식입니다. "우리 양식 PPT에 이 대시보드 화면 넣어 줘"처럼 요청합니다.

<p align="center"><img src="docs/previews/screens.jpg" alt="HTML 화면을 넣은 파워포인트 예시 4장 — examples/screens.yaml" width="100%"></p>

- 제목·설명·이름표는 파워포인트 글이라 바로 고칩니다. 화면은 들어갈 자리의 크기에 맞춰 그린 선명한 그림입니다.
- 슬라이드쇼에서 화면을 누르면 진짜 HTML이 브라우저로 열립니다. pptx 옆의 `…-screens` 폴더를 함께 옮겨야 합니다.
- 가지고 있는 PPT를 `--base`로 주면 그 양식의 글꼴·색·쪽 번호를 따르고, 있던 장은 그대로 둡니다.
- 창 틀·폰 틀, 단추를 누른 뒤의 모습(`do`), 화면의 한 부분만(`pick`), html-deck 발표자료의 한 장(`slide`)도 넣을 수 있습니다.
- 자세한 형식은 [`references/SCREENS.md`](plugin/skills/html-deck/references/SCREENS.md)에 있습니다.

## 발표할 때

| 키 | 동작 |
|---|---|
| → · Space · PageDown | 다음 장. 한 장에 한 번 누르며, 애니메이션 중에는 입력을 받지 않음 |
| ← · PageUp | 이전 |
| 숫자 + Enter | 그 장으로 |
| M · N · F · B | 빠른 이동 목록 · 발표자 메모 · 전체 화면 · 화면 잠깐 끄기 |
| 휴대전화 | 옆으로 밀어 넘기기 · 쪽 번호를 눌러 목록 |
| P | 발표자 보기 — 새 창에 지금 장·다음 장·메모·경과 시간·시계. 두 창 어느 쪽에서 넘겨도 함께 움직임 (T 시간 다시, + − 메모 글자 크기). 원고에 `minutes: 15`를 적으면 남은 시간과 빠르기도 나옴 |
| Shift + → | 지금 장의 연출 건너뛰기 |
| O · 휠 · 장 클릭 | (zoom 테마) 전체 보기 · 둘러보기 · 그 장으로 날아가기 |

주소 끝에 붙이는 옵션:

| 옵션 | 동작 |
|---|---|
| `?scroll` | 스크롤로 읽기 (공유용) |
| `?print` | 인쇄 |
| `?flat` | 3D·셰이더 끄기 |
| `?s=5` | 5장부터 |
| `?still` | 모든 장을 완성된 상태로 |
| `?nomenu` | 화면 장치 숨김 |

## 쓰인 라이브러리

| 라이브러리 | 하는 일 |
|---|---|
| GSAP 3.13 (SplitText, ScrollTrigger) | 모든 장 안 연출, 제목 줄 등장, 스크롤 모드 |
| Motion 11 | keynote 테마의 스프링 물리. 스프링을 미리 계산해 GSAP 이징으로 씀 |
| OGL 1 | launch 테마의 빛의 고리 셰이더 |
| Rough Notation | classic·editorial 테마의 손글씨 밑줄 |
| Lenis | 스크롤로 읽기 |
| PixiJS 8 | basic 배경 |
| Anime.js | SVG 선 그리기 |
| Lottie | 움직이는 그림 |
| ECharts · D3 | 차트 · 관계도 |
| Three.js | stage·tree·field·terrain·spaces·smartfarm·paper·showroom·city·ink·deep·cave·clockwork·leaf·meadow·voyage 3D 배경, 기관 소개 3D 건물 |
| Tailwind + DaisyUI | 스타일 원본 |

발표자료 HTML에는 그 발표에 실제로 쓰인 것만 들어갑니다. 버전과 라이선스는 [NOTICE.md](NOTICE.md)에 있습니다.

## 점검

`scripts/check.js`는 모든 장을 열어 다음을 찾습니다.
- 스크립트 오류
- 화면 밖으로 넘친 글자
- 마지막 줄에 한 단어만 남은 줄(외톨이 줄)
- 작은 글자(1920 무대 기준 18px 미만)
- 채우지 않은 자리표시 글(발표자·소속·연락처), 본문이 거의 없는 빈 화면, 제목을 침범한 본문
- 대비 부족 — 화면을 실제로 찍어 글자 뒤 배경색을 재므로 캔버스·색 면·그림 위 글자도 정확히 봄 (24px 이상 3:1, 그 밖 4.5:1)
- 깨진 그림(열리지 않거나 경로가 빈 그림)

`--press`를 붙이면 실제 발표처럼 끝까지 넘기며 누른 횟수를 셉니다. `--print`는 브라우저 인쇄에서 사라지는 글을 찾고, `--only 3,7-9`는 고친 장만 다시 봅니다. `--no-contrast`는 대비 검사를 건너뜁니다. `--motion`(이것만은 `--motion-only`)은 움직임을 봅니다: 오프닝 2.5초·장 바꿈 1.5초·장 안 연출 8초를 넘는 곳, 장을 넘기는 도중 글자가 겹치는 곳. 시험은 `python3 -m pytest tests`로 돌립니다(19개 테마 빌드, 테마 공통 기준, 초안 구조화·맞춤 템플릿 규칙).

## 라이선스

코드는 MIT입니다. 함께 들어 있는 라이브러리와 글꼴의 라이선스는 [NOTICE.md](NOTICE.md)에 있습니다.
