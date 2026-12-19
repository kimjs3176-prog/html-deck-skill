# 원고 쓰는 법 (deck.yaml)

```yaml
title: 브라우저 탭에 보일 제목         # 없으면 첫 장 제목
theme: stage                          # tree · stage · basic · editorial · sky · flight · space
footer: 소속 · 이름                    # 화면 왼쪽 아래 작은 글씨 (선택)
steps: auto                           # auto: 한 장에 한 번 누름 / click: 장 안 단계마다 누름
speed: 1.1                            # 연출 속도 (1 = 기본, 클수록 빠름)
hold: 0.7                             # auto에서 장 안 단계 사이 쉬는 초
accent: "#FF7A00"                     # (선택) 강조색 하나만 바꾸기
intro: true                           # space 테마 표지의 발사 인트로 (false면 생략)
slides:
  - layout: cover
    ...
```

## 글 꾸미기 (모든 글 칸 공통)
| 쓰기 | 결과 |
|---|---|
| `==강조==` | 테마 그라디언트 색 글씨 |
| `**굵게**` | 굵은 글씨 |
| `"첫 줄\n둘째 줄"` | 줄바꿈 (YAML에서는 큰따옴표 안에서 `\n`) |

- 각 줄의 마지막 두 어절은 자동으로 붙어서, 마지막 줄에 한 단어만 남지 않는다.
- 모든 장에 `notes:`(발표자 메모, 발표 중 N 키)를 붙일 수 있다.
- 거의 모든 장에 `kicker`(작은 머리말), `badge`(머리말 옆 알약), `title`, `lead`(한 줄 설명), `note`(아래 한 줄)를 쓸 수 있다.
- `title` 크기: `size: xl | l | s` (기본은 중간).

## 레이아웃 15종

### cover — 표지
```yaml
- layout: cover
  kicker: 2026 발표
  title: "첫 줄\n==강조 둘째 줄=="
  who: [이름 직급, 본부, 팀]          # 첫 칸은 굵게, 나머지는 옅게
  lead: 나를 **한 줄로** 소개
  ring: AX                            # (선택) 오른쪽 그라디언트 링 안의 짧은 글자
```
space 테마는 표지에서 카운트다운 → 로켓 발사 → 궤도 도착 뒤 제목이 나온다(약 11초, `intro: false`로 끔).

### section — 구분 장
`no: "02"`, `title`, `lead`, `kicker`. 성과·장(章)을 나눌 때.

### question — 질문 장
`lead`(앞부분, 옅게) + `title`(큰 질문) + `note`.

### cards — 카드 1~6장
```yaml
cards:
  - {no: "01", icon: search, title: 단계 이름, text: 한 줄 설명, hot: true}
```
`icon`: search · doc · link · users · chart · bolt · leaf · rocket · shield · clock · target · check · gear · chat · globe · star · money · ai · farm · patent · building · arrow.
`hot: true`는 위쪽 강조선. 6장은 3×2로 놓인다.

### steps — 단계(타임라인) 2~6개
`items: [{when: "2019", title, text, hot}]`. 선이 그어지며 단계가 차례로 올라온다.

### compare — 비교(기존 → 개선)
```yaml
before: {label: 기존, title: 예전 방식, items: [불편 1, 불편 2]}
after:  {label: 개선, title: 바꾼 방식, items: [좋아진 점 1, 좋아진 점 2]}
```

### stats — 큰 숫자 1~4개
```yaml
items:
  - {value: "1,250", unit: 건, prefix: 약, label: 항목, desc: 한 줄 설명, meter: 0.85}
```
숫자만 쓰면 0부터 세어 올라간다(쉼표·소수 자리는 쓴 그대로). 숫자가 아니면(`0.6–1.1`, `무독성`) 글자로 보이고 길이에 따라 작아진다.
`meter`(0~1)는 아래 막대 길이.

### chart — 차트 (ECharts)
```yaml
chart:
  type: bar            # bar · hbar(가로) · line · donut · pie
  unit: 건
  labels: [2022, 2023, 2024]
  series: [{name: 실적, data: [120, 340, 610]}]   # 값 개수 = labels 개수
  highlight: 2         # (선택) 이 막대만 강조색, 나머지는 흐리게 (계열 하나일 때)
points: [옆에 놓을 설명, 한 줄씩]
side: right            # 설명 위치 right | left
```

### photos — 사진 1~4장
```yaml
photos:
  - {src: assets/photo.jpg, caption: 사진 설명, focus: top}   # focus: 잘릴 때 보일 부분 (center · top · "30% 20%")
points: [옆 설명]
```
사진이 없거나 경로가 틀리면 빗금 자리 표시로 남고 빌드가 알려 준다. 인터넷 주소 사진은 넣지 않는다.

### search — 검색 장면
```yaml
query: 검색어 예시                    # 한 글자씩 입력된다
result:
  tag: 결과물 이름
  title: 결과 제목
  rows: [{label: 지표, value: 설명, bar: 0.9}]
```

### network — 관계도 (D3)
`center: 핵심`, `nodes: [항목 1, 항목 2, …]`(8개 이하 권장), `links: [[a, b], …]`(선택, 없으면 가운데와 모두 연결), `points`.

### plan — 계획 1~4열
`items: [{no: "01", title, points: [세부 실행], hot}]`

### quote — 인용
`text`, `cite`.

### ending — 마무리
`kicker`, `title`, `lead`, `thanks`(감사합니다), `fine`(아래 작은 안내문).

### embed — 움직이는 그림·3D·웹
```yaml
lottie: assets/anim.json        # 디자이너가 만든 Lottie(JSON) — 파일 안에 들어가 인터넷 없이 재생
# spline: https://my.spline.design/…   또는  iframe: https://…   (인터넷이 있어야 보임)
points: [옆 설명]
```
