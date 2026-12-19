<p align="center"><img src="docs/previews/space.jpg" alt="html-deck — 우주 발사 테마 16장" width="100%"></p>

<p align="center"><strong>원고(글·숫자·사진)만 쓰면, 인터넷 없이 열리는 HTML 발표자료 한 파일을 만드는 Claude Code 스킬</strong></p>

<p align="center">
  <img alt="Claude Code skill" src="https://img.shields.io/badge/Claude_Code-skill-d97757">
  <img alt="Themes" src="https://img.shields.io/badge/themes-7-ff9f43">
  <img alt="Layouts" src="https://img.shields.io/badge/layouts-15-7c5cff">
  <img alt="Offline" src="https://img.shields.io/badge/offline-single_HTML-2ea44f">
</p>

---

**html-deck**은 발표 원고를 짧은 YAML로 쓰면 1920×1080 무대의 HTML 발표자료를 만듭니다. 디자인과 움직임은 엔진과 테마가 맡고,
쓰는 사람(또는 Claude)은 **무엇을 어느 장에 담을지**만 정합니다. 결과는 파일 하나라 메일·USB로 옮겨 크롬·엣지에서 바로 엽니다.

> **English** — A Claude Code plugin that turns a short YAML talk script into one offline HTML presentation (1920×1080 stage,
> one press per slide, in-slide motion played automatically, quick jump, speaker notes, scroll-reading, PDF export).
> Seven themes and fifteen layouts, built with GSAP, Lenis, PixiJS, Anime.js, Lottie, ECharts, D3, Three.js and Tailwind/DaisyUI.

## 빠른 시작

**1. 설치** — Claude Code에서
```
/plugin install html-deck --marketplace kimjs3176-prog/html-deck-skill
```
(이전 버전은 `/plugin marketplace add kimjs3176-prog/html-deck-skill` 뒤 `/plugin install html-deck@html-deck-skill`)

**2. 맡기기** — "이 원고로 발표자료 만들어 줘", "성과 발표 16장, 우주 테마로"처럼 요청하면 스킬이 원고를 YAML로 정리해 빌드하고 점검까지 합니다.

<details>
<summary><b>직접 명령으로</b></summary>

```bash
pip install -r plugin/skills/html-deck/requirements.txt
python3 plugin/skills/html-deck/scripts/build.py plugin/skills/html-deck/examples/sample.yaml -o out/sample.html
python3 plugin/skills/html-deck/scripts/build.py plugin/skills/html-deck/examples/sample.yaml --theme editorial -o out/light.html
# 점검·내보내기 (Node.js 18+ · Playwright)
npm i -D playwright && npx playwright install chromium
node plugin/skills/html-deck/scripts/check.js out/sample.html --press
python3 plugin/skills/html-deck/scripts/export.py out/sample.html --pdf out/sample.pdf --sheet out/미리보기.jpg
```
</details>

## 원고는 이렇게

```yaml
title: 성과 발표
theme: space                      # tree · stage · basic · editorial · sky · flight · space
slides:
  - layout: cover
    title: "현장의 불편이\n==혁신이 되기까지=="
    who: [이름 직급, 본부, 팀]
  - layout: stats
    title: 바뀐 점을 한 줄로, ==강조어==
    items:
      - {value: "1,250", unit: 건, label: 처리 건수, meter: 0.85}   # 0부터 세어 올라감
  - layout: chart
    title: 확산 추이
    chart: {type: bar, unit: 건, labels: [2023, 2024, 2025], series: [{name: 실적, data: [120, 610, 980]}], highlight: 2}
```
`==강조==`는 그라디언트 글씨, `**굵게**`, `\n` 줄바꿈. 모든 장에 `notes:`(발표자 메모)를 붙일 수 있습니다.
전체 형식은 [`references/WRITING.md`](plugin/skills/html-deck/references/WRITING.md), 16장 예시는 [`examples/sample.yaml`](plugin/skills/html-deck/examples/sample.yaml).

## 테마 7종

같은 예시 원고(`examples/sample.yaml`)를 테마만 바꿔 만든 16장입니다.

<table>
<tr><td width="50%"><b>stage</b> 3D 무대 · 어두움<br><sub>은은한 3D 공간을 카메라가 장마다 옮겨 감. 정보가 잘 보이고 비교적 가벼움</sub><br><img src="docs/previews/stage.jpg"></td>
<td width="50%"><b>space</b> 우주 발사 · 어두움 · 3D<br><sub>표지에서 카운트다운 → 발사 → 궤도 도착. 이후 지구·달·고리 행성·별이 도는 배경</sub><br><img src="docs/previews/space.jpg"></td></tr>
<tr><td><b>tree</b> 한 그루 · 어두움 · 3D<br><sub>씨앗 → 뿌리 → 새싹 → 줄기 → 수관 → 새벽. 장마다 나무가 자람(느린 PC는 장면 그림으로 자동 전환)</sub><br><img src="docs/previews/tree.jpg"></td>
<td><b>basic</b> 파티클 · 어두움<br><sub>PixiJS 빛 입자와 오로라. 3D 없이 가볍고 부드러움</sub><br><img src="docs/previews/basic.jpg"></td></tr>
<tr><td><b>editorial</b> 라이트 에디토리얼 · 밝음<br><sub>종이 바탕과 명조 제목의 잡지형. 가장 가볍고 인쇄·PDF에 잘 맞음</sub><br><img src="docs/previews/editorial.jpg"></td>
<td><b>sky</b> 하늘 · 밝음<br><sub>PixiJS 구름 세 겹. 장마다 고도가 올라가 마지막엔 구름 바다 위로</sub><br><img src="docs/previews/sky.jpg"></td></tr>
<tr><td><b>flight</b> 비행 · 밝음 · 3D<br><sub>조종석 시점. 활주로 → 들판 저공 → 구름 통과 → 상공. 고도·속도 계기</sub><br><img src="docs/previews/flight.jpg"></td><td></td></tr>
</table>

## 레이아웃 15종

| 레이아웃 | 쓰는 곳 | 움직임 |
|---|---|---|
| `cover` `section` `question` `quote` `ending` | 표지 · 구분 · 질문 · 인용 · 마무리 | 제목이 줄마다 가림막 아래에서 올라옴(GSAP SplitText) |
| `cards` | 문제·특장점 카드 1~6장 | 카드가 차례로 젖혀지며 등장, 선 아이콘 22종 |
| `steps` | 걸어온 길·공정 2~6단계 | 선이 그어지고(Anime.js) 단계가 차례로 |
| `compare` | 기존 → 개선 | 왼쪽 → 화살표 그리기 → 오른쪽 |
| `stats` | 큰 숫자 1~4개 | 0부터 세어 올라가기 + 막대 채우기 |
| `chart` | 막대·가로막대·선·도넛·파이 | ECharts, 한 막대만 강조 가능 |
| `photos` | 사진 1~4장 + 설명 | 흐림에서 또렷하게, EXIF 회전 자동 보정 |
| `search` | 검색 → 결과 | 검색어 타이핑 → 결과 카드와 지표 막대 |
| `network` | 흩어진 것을 엮기 | D3로 배치, 가운데 → 선 → 둘레 노드 |
| `plan` | 앞으로의 계획 1~4열 | 열마다 차례로 |
| `embed` | Lottie · Spline · 웹 | 디자이너 Lottie(JSON)는 파일 안에 넣어 인터넷 없이 재생 |

## 발표할 때

| 키 | 동작 |
|---|---|
| → · Space · PageDown | 다음 (한 장에 한 번. 애니메이션 중에는 입력을 받지 않음) |
| ← · PageUp | 이전 |
| 숫자 + Enter | 그 장으로 |
| M · N · F | 빠른 이동 목록 · 발표자 메모 · 전체 화면 |
| Shift + → | 지금 장의 연출 건너뛰기 |

주소 끝 옵션: `?scroll` 스크롤로 읽기(Lenis + ScrollTrigger, 공유용) · `?print` 인쇄 · `?flat` 3D 끄기 · `?s=5` 5장부터 · `?still` 완성 상태 · `?nomenu` 화면 장치 숨김.

## 점검

`scripts/check.js`가 모든 장을 열어 **스크립트 오류 · 화면 밖으로 넘친 글자 · 마지막 줄에 한 단어만 남은 줄(외톨이 줄)**을 찾고,
`--press`로 실제처럼 끝까지 넘겨 누른 횟수를 셉니다. 빌드는 각 줄의 마지막 두 어절을 자동으로 붙여 외톨이 줄을 대부분 막습니다.

## 함께 쓰기 — 특허 기술소개영상 스킬

[patent-video-skill](https://github.com/kimjs3176-prog/patent-video-skill)의 콘텐츠 JSON은 `tools/deck.py`로 이 스킬의 원고가 되어
기술이전 설명회 발표자료(표지·사양·공정·성과 차트·도면·특장점·활용 관계도·문의처)로 만들어집니다. 영상의 자막 대본은 발표자 메모가 됩니다.

## 구조

```
plugin/skills/html-deck/
  SKILL.md               Claude가 따르는 작업 순서
  references/            원고 형식(WRITING.md) · 엔진 구조(ENGINE.md)
  engine/                deck.js(런타임) · viz.js(ECharts·D3) · deck.src.css(Tailwind+DaisyUI) → deck.css
  themes/<7종>/          tokens.css(색) · bg.js(배경) · 3D 번들
  vendor/                GSAP · Lenis · PixiJS · Anime.js · Lottie · ECharts · D3 · Pretendard
  scripts/               build.py · check.js · export.py · sheet.py · build_css.sh
  examples/              sample.yaml + 예시 사진·Lottie
```

## 라이선스

코드는 MIT. 함께 들어 있는 라이브러리·글꼴의 라이선스는 [NOTICE.md](NOTICE.md).
