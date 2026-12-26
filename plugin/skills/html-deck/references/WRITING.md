# 원고 쓰는 법 (deck.yaml)

```yaml
title: 브라우저 탭에 보일 제목         # 없으면 첫 장 제목
theme: classic                        # classic · briefing · grid · data · keynote · launch · glass · zoom · editorial · stage · tree · basic
footer: 소속 · 이름                    # 화면 왼쪽 아래 작은 글씨 (선택)
steps: auto                           # auto: 한 장에 한 번 누름 / click: 장 안 단계마다 누름
speed: 1.1                            # 연출 속도 (1 = 기본, 클수록 빠름)
minutes: 15                           # (선택) 발표 시간(분) — 발표자 보기(P)에 남은 시간과 빠르기(알맞음·늦음·빠름)가 나온다
lang: en                              # (선택) 화면 글의 언어. 화면 글에 한글이 없으면 저절로 en — "완료·비교 항목·단위" 같은 붙박이 글이 영어로 나온다
hold: 0.7                             # auto에서 장 안 단계 사이 쉬는 초 (제목 → 본문은 이 값의 1/5)
accent: "#FF7A00"                     # (선택) 강조색 하나 → 테마 색 묶음(ac1·ac2·ac3·그라디언트·빛)을 바탕 대비에 맞춰 만듦
template: deck.template.yaml          # (선택) 맞춤 템플릿(scripts/tailor.py) — 바탕 테마·색·속도·오버 단계. 여기 쓴 값이 이김
intro: true                           # launch 테마 표지의 '빛이 열리는' 인트로 (false면 생략)
hover: light                          # (선택) 마우스 오버 연출 off · light · full — 없으면 테마 기본값
signature: true                       # (선택) 시그니처 '이어지는 한 줄' — false면 끔
link: true                            # (선택) 앞 장과 같은 글을 이어지게 — false면 끔
quality: auto                         # (선택) 화질 — auto면 느린 PC에서 저절로 가볍게. full · light · still로 못 박을 수 있음
fit: true                             # (선택) 크기 자동 맞춤 — 본문은 적으면 키우고 넘치면 줄임, 조금 넘치는 제목은 한 줄로, 긴 숫자는 칸에 맞춤. false면 끔
cursor: auto                          # (선택) 자동 커서 — 마우스를 안 잡아도 장마다 핵심 항목을 짚어 줌. off면 끔
slides:
  - layout: cover
    ...
```

## 글 꾸미기 (모든 글 칸 공통)
| 쓰기 | 결과 |
|---|---|
| `==강조==` | 테마 그라디언트 색 글씨 (classic·editorial은 강조색 + 손글씨 밑줄) |
| `**굵게**` | 굵은 글씨 |
| `"첫 줄\n둘째 줄"` | 줄바꿈 (YAML에서는 큰따옴표 안에서 `\n`) |

쓴 글자는 그대로 나옵니다(`10:30`, `3.10`, `+15`). 뜻이 분명한 다른 이름(`cards` 장의 `items`, 견줌의 `left`·`right`, `cards: [가, 나]` 같은 글만 쓴 목록)은 알아서 맞춰 읽습니다. 읽지 못하는 줄은 빌드가 줄 번호와 고치는 법을 알려 줍니다. 한 줄 묶음 안의 물음표·쉼표(`{title: 시작할까요?, value: 1,250}`)와 낱말에 붙은 `#1`도 글로 읽습니다. 콜론 뒤에 빈칸이 있는 글, `*`·`%`·`"` 로 시작하는 글은 따옴표로 감싸세요.

- 각 줄의 마지막 두 어절은 자동으로 붙어서, 마지막 줄에 한 단어만 남지 않는다.
- 모든 장에 `notes:`(발표자 메모, 발표 중 N 키)를 붙일 수 있다.
- 거의 모든 장에 `kicker`(작은 머리말), `badge`(머리말 옆 알약), `title`, `lead`(한 줄 설명), `note`(아래 한 줄)를 쓸 수 있다.
- `title` 크기: `size: xl | l | s` (기본은 중간).
- 카드·단계·숫자·고리·깔때기·피라미드·순환·맞대기 줄·목차·제품 사양 항목에 `more:`를 붙이면, 마우스를 올렸을 때 풀이 말풍선이 뜬다(오른쪽 위 + 표시). 화면에는 안 보이므로 **꼭 필요한 말은 쓰지 않는다** — 질문이 나올 만한 근거·출처·세부 수치용.

**문장 속 색 알약** — `((아이콘 글))`: `하루 ((clock 3시간)) 걸리던 점검을 ((bolt 20분)) 만에` 처럼 문장 안의 핵심 숫자를 아이콘 달린 색 알약으로 보인다(글을 고칠 수 있는 PPTX에서는 강조색 글자로 들어간다). 첫 낱말이 아이콘 이름이 아니면 글만 넣는다. `statement`·`ending`에서 한 문장에 1~3개까지.

**문장 속 작은 사진** — `((사진.jpg 설명))`: `연구실의 ((assets/lab.jpg 실험실))기술을 현장에` 처럼 큰 문장 사이에 사진을 낱말만 하게 끼운다. 설명은 화면에 나오지 않고 읽어 주는 글(대체 글)로만 쓰인다. 조사는 `))` 뒤에 바로 붙인다. 기관·사업 소개의 `statement`에서 한 문장에 1~3개까지. 사진이 없으면 자리째 빠지고 문장은 그대로 읽힌다.

## 본문 크기 자동 맞춤
목차·카드·단계·비교·숫자·표·계획·인포그래픽 장은 본문 양을 재서, 적으면 최대 1.3배(맞춤 템플릿 `airy` 1.4배 · `dense` 1.15배)까지 키우고 넘치면 0.8배까지 줄인다.
제목·카드 제목의 줄 수가 늘어나는 배율은 쓰지 않으므로, **항목 제목을 짧게 쓸수록 화면이 크게 찬다**. 차트·사진·제품·관계도는 자체 크기를 쓴다.

## 모든 테마에 공통: 이어지는 한 줄
발표 전체를 선 하나가 꿰뚫는다. 내용 장에서는 제목 밑줄, 표지·구분·마무리에서는 제목 글자 폭, 제목이 없는 장에서는 아래 여백 선이 된다.
장을 넘기면 선이 오른쪽으로 빠져나가고 다음 장에서 왼쪽부터 다시 그어진다. 진한 부분(머리 점까지)의 길이가 발표가 얼마나 왔는지를 나타낸다.
테마는 선의 색만 바꾼다. 은은하게 두는 것이 기본이며, 원고에서 따로 쓸 것은 없다.

구분 장에서는 지나온 부가 선 위에 점으로 남고, 마지막 `ending` 장에서는 선이 끝까지 찬 뒤 제목 밑으로 모여 닫힌다.

구분 장이 2~8개면 구분 장에서는 이 선이 화면 아래의 **눈금선**이 된다: 단원마다 눈금과 이름이 있고 점이 지금 단원으로 옮겨 간다. 단원 이름 줄이 이미 있는 classic·route·orbit·breeze에서는 나오지 않는다.

## 앞 장과 이어지는 글 (자동)
앞 장의 목차 항목·카드 제목·이름표·숫자가 **다음 장의 제목이나 큰 숫자로 똑같이** 나오면, 사라졌다 다시 나오지 않고 그 자리에서 옮겨 간다.
- 쓰는 법: 글을 똑같이 쓰면 된다. 예) 목차 `얼마나 좋아졌나` → 바로 다음 구분 장 제목 `얼마나 좋아졌나`, 숫자 장 `12.5 배` → 다음 `big` 장 `value: "12.5"`, `unit: 배`.
- 띄어쓰기·문장부호는 달라도 되지만 숫자는 단위까지 같아야 한다. 한 줄 글만, 바로 다음 장으로만, 앞으로 넘길 때만 이어진다. 앞 장에 같은 글이 둘이면 잇지 않는다.
- 줌 계열(zoom·voyage)은 카메라가 두 장을 잇고 있고, maker는 커서가 글을 새로 치므로 쓰지 않는다. 끄려면 `link: false`.

## 자동 커서
마우스를 잡지 않아도, 장의 연출이 끝나면 선의 머리 점과 같은 모양의 커서가 떠올라 그 장의 핵심을 차례로 짚는다.
짚는 순서: `hot: true` 항목과 `more:`가 있는 항목 → 없으면 처음과 끝 항목 → 항목이 없는 장(표지·큰 숫자·인용)은 `==강조==` 글자.
짚은 항목은 떠오르고 `more:` 풀이가 말풍선으로 뜬다. 한 장에 한 번만 돌고 사라지며, 발표자가 마우스를 움직이면 바로 물러난다.
그러니 **강조하고 싶은 카드에 `hot: true`, 질문이 나올 곳에 `more:`** 를 달아 두면 커서가 그곳을 짚어 준다.

## 테마 22종
| 테마 | 느낌 | 어울리는 발표 |
|---|---|---|
| `stage` | 어두운 3D 무대, 카메라가 천천히 이동 | 면접·개인 발표 |
| `keynote` | 검은 무대, 큰 글씨, 흐림→또렷 등장, 스프링 물리(Motion) | 한 장 한 메시지 강연·발표 |
| `launch` | 칠흑 + 푸른·보랏빛 빛의 고리(OGL 셰이더), 빛이 쓸고 지나가는 장 바꿈 | 신기술·신제품 공개, 성과 하이라이트 |
| `classic` | 흰 바탕·남색, 비스듬히 잘린 남색 면, 구분 장의 부 목록, 지금 부 표시, 손글씨 밑줄 | 사내 보고·제안·인쇄 (기본) |
| `glass` | 깊은 남색에 커서를 따라 흐르는 빛, 커서 주변에만 드러나는 격자, 3D로 기우는 유리 카드 | 마우스로 짚어 가며 하는 설명·시연·웹 공유 |
| `briefing` | 아이보리 종이·세이지 그린·골드, 색 띠 숫자 카드, 금색 모서리 장식, 오른쪽 위 장 번호 | 정책·사업 브리핑, 기관·임원 보고 |
| `grid` | 아이보리·검정 두 면, 빨간 띠, 가는 제도선 테두리, 굵은 대문자 제목, 검정 면으로 가르는 표지·구분·인용 | 건축·디자인·브랜드, 대비가 분명한 제안 |
| `data` | 남색 격자, 청록·호박색 빛, 고정폭 색인과 모서리 표식, 표지의 빛나는 연결망, 계기판형 카드 | 데이터·AI·플랫폼·기술 구조 |
| `zoom` | 큰 캔버스 위를 카메라가 날아다님. 표지를 가운데 두고 묶음(구분 장마다, 없으면 4~5장씩)이 색 원으로 둘러섬, O 키 전체 보기 | 큰 그림과 세부를 오가는 기획·설명 |
| `editorial` | 종이 바탕 + 명조 제목, 손글씨 밑줄 | 차분한 읽을거리·인쇄 |
| `tree` | 장마다 자라는 3D 나무 | 성장 이야기 |
| `treelite` | 가벼운 한 그루 나무(SVG), 장마다 잎이 늘어남 | 성장 이야기를 일반 노트북에서 |
| `field` | 숲빛 3D 데이터 들판(기둥 물결·떠오르는 씨앗), 장마다 카메라가 들판 위를 돎 | AI·데이터·디지털 전환 |
| `orbit` | 검정 + 보라·파랑 그라디언트, 도는 빛 고리, 위쪽 장 이동 막대, 큰 유령 번호 | 기관·사업 소개, 행사 발표 |
| `voyage` | 줌 캔버스의 우주판: 묶음마다 행성, 배가 항로를 따라 항해, 먼 이동은 워프 | 큰 그림을 탐험하듯 펼치는 기획·설명 |
| `breeze` | 흰 바탕에 연둣빛·하늘빛, 반투명 단원 메뉴 막대, 둥근 흰 카드, 오른쪽 위 옅은 큰 번호, 어두운 숲빛 마무리 | 서비스·제도 소개, 신청 안내, 이용 설명회 |
| `motion` | 먹빛 바탕, 장마다 다른 카메라 움직임, 조리개 표지, 색 띠 구분 장, 화면 전체가 강조색인 한 문장 장. 채워 쓰는 원고 `examples/motion.yaml`(12장) | 행사 오프닝, 성과 발표, 홍보 발표 |
| `maker` | 밝은 모눈 작업판. 커서가 도형·카드·차트를 끌어 그리고 글은 자판으로 한 글자씩 침(한 장 8초 안팎까지, `speed`로 조절). 채워 쓰는 원고 `examples/maker.yaml`(11장) | 기획·제작 과정 설명, 교육·워크숍 |
| `route` | 크림색 종이 지도와 등고선, 굵은 제목, 초록 면 위 점선 길. 구분 장이 길 위의 정류장이 되어 표식이 걸어가고(정류장을 누르면 그 장으로), 목차는 노선도, 단계는 굽이치는 길. 채워 쓰는 원고 `examples/route.yaml`(13장) | 업무 절차·이용 방법 안내, 실습 교육, 신청·승인 가이드 |
| `poster` | 코발트·주홍·분홍 세 잉크의 색면. 표지·구분·한 문장 장은 화면 전체가 한 색, 겹쳐 찍은 도형이 장마다 자리를 옮김, 카드도 색면. 채워 쓰는 원고 `examples/portfolio.yaml`(13장) | 포트폴리오·브랜드·전시·캠페인 |
| `minimal` | 회색 벽에 전등 하나, 아주 가는 글씨, 상자 대신 가는 선과 여백. 전등이 켜지며 시작하고 장이 바뀔 때 불빛이 잠깐 낮아짐. 표지의 `front:`(배경을 지운 PNG)가 전등 아래에 놓인다. 예시 원고 `examples/product.yaml`(11장) | 제품·시제품 소개, 조용한 강연 |
| `basic` | PixiJS 빛 입자·오로라, 커서를 피하는 입자와 별자리 선 | 가볍고 어두운 일반 발표 |

처음 열 때 오프닝: launch(빛 열림)·orbit(고리 펼침)·breeze(문서와 물방울이 떠오름)·motion(위아래 띠와 조리개가 열림)·maker(작업판이 펼쳐지고 커서가 들어옴)·route(초록 면이 들어오고 길이 그려짐)·field(들판에서 떠오름)·zoom·voyage(전체에서 표지로 날아듦). 끄려면 원고 맨 위 `intro: false`.

마우스 오버: minimal·classic·briefing·editorial·zoom·voyage·maker·route는 `light`(올린 항목이 떠오르고 나머지는 물러남, 풀이 말풍선, 줄 강조, 차트 풀이),
나머지는 `full`(+ 카드 3D 기울기와 빛 반사, 커서 조명, 배경 시차, 배경이 커서에 반응). 마우스를 2.5초 움직이지 않으면 조명·커서가 사라진다.

## 레이아웃 25종

### cover — 표지
```yaml
- layout: cover
  kicker: 2026 발표
  title: "첫 줄\n==강조 둘째 줄=="
  who: [이름 직급, 본부, 팀]          # 첫 칸은 굵게, 나머지는 옅게
  lead: 나를 **한 줄로** 소개
  ring: AX                            # (선택) 오른쪽 그라디언트 링 안의 짧은 글자
  en: English Subtitle                # (선택) 제목 아래 영문 부제
  cover: floor                        # (선택) 짜임. 쓰지 않으면 테마에 맞는 것이 자동으로
  cover_motion: words                 # (선택) 제목이 나타나는 방식. 쓰지 않으면 테마에 맞는 것이 자동으로
```
| `cover` 짜임 | 모습 | 기본으로 쓰는 테마 |
|---|---|---|
| `side` | 왼쪽 제목, 오른쪽 그림 | classic · grid · breeze · motion · maker · minimal · route · orbit(가운데 고리) |
| `center` | 모두 가운데 | keynote · launch · treelite |
| `floor` | 큰 제목이 바닥에, 위는 비움 | editorial · poster · glass |
| `cross` | 첫 줄은 왼쪽, 둘째 줄은 오른쪽 (제목이 한 줄이면 `floor`) | stage · tree · voyage |
| `column` | 왼쪽 좁은 단에 안내, 세로줄, 오른쪽에 제목 | briefing · zoom |
| `frame` | 제목은 가운데 높이, 나머지는 네 모서리 | data · field · basic |

`cover_motion`: `lines`(줄마다 올라옴) · `focus`(흐림에서 또렷하게) · `gather`(벌어진 글자가 모임) · `words`(낱말이 차례로 올라섬) · `cross`(두 줄이 양쪽에서 들어옴) · `wipe`(왼쪽부터 드러남) · `scan`(글자가 차례로 켜짐).
표지에 제 그림이 있는 테마(classic grid breeze motion maker minimal route orbit poster)는 짜임을 바꿀 수 없고, `photo` `front` `wide`를 쓴 표지는 `center`가 아니면 `side`가 된다. 대부분은 두 칸 모두 비워 두는 것이 가장 어울린다.

제목이 6자 이하로 짧으면(예: 기관 약칭) orbit 등은 아주 크게 보인다.
`ring`은 `side`에서는 오른쪽 큰 고리, 다른 짜임에서는 작은 고리로 놓인다. launch는 처음 열 때 빛이 한 점에서 열린 뒤(약 2.5초) 제목이 나온다.

### org — 기관 소개 (3D 건물이 지어짐)
```yaml
- layout: org
  kicker: 기관 소개
  title: 기관 이름
  en: Organization Name              # (선택)
  lead: 한두 줄 소개
  facts: [[설립, 2000. 1. 1.], [근거, ○○법 제00조], [본원, ○○시]]   # 최대 6줄
  chips: [주요 사업 1, 주요 사업 2]   # 최대 8개, 첫 칸 강조
  caption: 본관 3D · 360°             # (선택) 진행 패널 제목
  phases: [기초, 골조, 슬래브, 외피, 지붕, 조경·완공]   # (선택) 3~6단계
  tags: [본관, 별관]                  # (선택) 건물 위 이름표 2개까지
  photo: assets/building.jpg          # (선택) 3D가 안 될 때 대신 보이는 사진
  building:
    floors: 4                         # 1~10층
    width: 80                         # 30~140 (depth 도 가능)
    glass: 0.6                        # 0~1, 왼쪽부터 유리 외벽 비율
    roof: "#C2582F"                   # 지붕 색 · roof_style: float | flat | gable
    sign_mark: ORG                    # 간판 표식 · sign: 간판 글
    wing: {floors: 3, width: 60, side: right}   # (선택) 옆 동
    # 그 밖: wall, glass_color, fins, tower, canopy, plaza, trees, ground, sky, accent
```
건물이 기초→골조→바닥→외피→지붕→조경 순으로 약 12초 동안 지어지고, 카메라가 한 바퀴 돈다. 끝나면 끌어서 360° 항공 시점으로 돌려 볼 수 있다.
**건물 사진을 받으면 사진을 보고 값을 고른다**: 층수, 유리 외벽 쪽, 지붕 모양·색, 옆 동 위치·층수, 간판 문구. `building` 없이 `photo`만 주면 사진이 펼쳐지는 방식이 된다.

### section — 구분 장
`no: "02"`, `title`, `lead`, `kicker`. 성과·장(章)을 나눌 때.

### question — 질문 장
`lead`(앞부분, 옅게) + `title`(큰 질문) + `note`.

### big — 한 방 (아주 큰 숫자·말 하나)
```yaml
- layout: big
  kicker: 처리 속도
  value: "3.2"          # 숫자면 0부터 세어 올라감. 글자도 됨(IP68). 없으면 title 이 아주 크게
  unit: 배
  title: 같은 일을 ==세 배 넘게 빨리== 끝냅니다
  note: 기존 방식 대비, 시험 환경 기준
```
키노트·언팩식으로 한 장에 한 가지만 말할 때. 마지막 '한 문장 정리'에도 쓴다(`value` 없이 `title`만).

### agenda — 목차 2~8개
```yaml
- layout: agenda
  title: 오늘 말씀드릴 것
  items: [추진 배경, {title: 성과, text: 숫자로 보는 결과}, 향후 계획]
  current: 2            # (선택) 지금 다룰 항목만 진하게 — 구분 장 대신 '지금 여기' 표시로 다시 써도 좋다
```
5개 이상이면 두 열로 놓인다.

### cards — 카드 1~6장
```yaml
cards:
  - {no: "01", icon: search, title: 단계 이름, text: 한 줄 설명, hot: true}
```
`icon`: search · doc · link · users · chart · bolt · leaf · rocket · shield · clock · target · check · gear · chat · globe · star · money · ai · farm · patent · building · arrow · drop(물) · sun · cloud · temp(온도) · calendar · phone · mail · book · truck · heart · pin(장소) · home · camera · lock · warn(주의) · bell · tool · food · edit · mic · gift · flag · cycle · box. 비슷한 이름(`water` `people` `물` `교육` …)도 알아듣는다.
`hot: true`는 위쪽 강조선. 6장은 3×2로 놓인다.

### steps — 단계(타임라인) 2~6개
`items: [{when: "2019", title, text, hot, status}]`. 선이 그어지며 단계가 차례로 올라온다.
`status`(선택): `done`(완료) · `now`(진행 중) · `next`(예정) · `plan`(계획) — 단계 아래 상태 배지가 붙고, 선은 마지막 완료·진행 중 단계까지 강조색으로 칠해진다(로드맵).

### compare — 비교(기존 → 개선)
```yaml
before: {label: 기존, title: 예전 방식, items: [불편 1, 불편 2]}
after:  {label: 개선, title: 바꾼 방식, items: [좋아진 점 1, 좋아진 점 2]}
```
사양을 맞대 보이려면 `items` 대신(또는 함께) `specs: [[처리 시간, 4시간], [투입 인력, 3명]]`(항목·값 짝), 아래에 큰 숫자 하나는 `value: 65%`·`unit: 수작업 비중`.

### stats — 큰 숫자 1~4개
```yaml
items:
  - {value: "1,250", unit: 건, prefix: 약, label: 항목, desc: 한 줄 설명, meter: 0.85}
```
숫자만 쓰면 0부터 세어 올라간다(쉼표·소수 자리는 쓴 그대로). 숫자가 아니면(`0.6–1.1`, `무독성`) 글자로 보이고 길이에 따라 작아진다.
`meter`(0~1)는 아래 막대 길이. 숫자 카드 세부(선택, 받은 값 그대로):
- `delta: "+5.8%"` — 증감 표시(▲, `-`로 시작하면 ▼)
- `trend: [620, 700, 910, 1250]` — 작은 추이선(숫자 3개 이상, 마지막 점이 지금)
- `gauge: 0.82` — 반원 게이지(0~1, 목표 대비 달성률 등). `meter`·`trend`·`gauge` 중 하나만 쓴다.

**여러 해 실적판** — `years`를 쓰면 지표 2~6개를 칸마다 `이름 → 지금 값 → 연도별 막대`로 한 장에 보인다. 단위가 서로 다른 지표(건·억원·%)를 한 축에 섞지 않고 나란히 볼 때 쓴다.
```yaml
years: [2021, 2022, 2023, 2024, 2025]          # 3~8개
items:
  - {label: 기술이전 계약, unit: 건, trend: [120, 138, 151, 176, 204], delta: "+15.9%"}
  - {label: 기술료 수입, unit: 억원, trend: ["-", 9.1, 11.4, 12.0, 15.3], desc: 부가세 제외}
```
- `years`에는 1900~2099년 중 3~8개를 중복 없이 오름차순으로 적는다. 건너뛴 연도는 자동으로 채우지 않는다. `'24`와 `’24`는 모두 2024년으로 비교한다.
- `trend`는 연도마다 숫자 하나를 적고 단위는 `unit`에 따로 쓴다. `unit: "%"`에서 12.5는 12.5%를 뜻한다. 음수가 있으면 `chart`(line)로 그린다.
- 막대 높이는 지표별 최댓값 대비 비율이다. 2% 미만은 숫자를 덧붙인다. 긴 양수는 `>0`으로 줄이고 전체 값과 단위는 마우스를 올리거나 대체 텍스트로 확인할 수 있다.
- 0은 실제 실적 0이다. 빈 해(`null`, 빈 문자열, `-`, `–`, `—`)는 막대 없이 –로 표시한다. 전부 비어 있으면 만들 수 없다.
- 큰 숫자는 마지막 해의 값이다. 다르게 보이거나 마지막 해가 비어 있을 때는 `value`를 적는다. 자릿수를 지키려면(12.0) 따옴표로 감싼다.
- 단위가 같은 지표 두셋을 견줄 때는 `chart`가 낫다.

### chart — 차트 (ECharts)
```yaml
chart:
  type: bar            # bar · hbar(가로) · line · donut · pie
  unit: 건
  labels: [2022, 2023, 2024]
  series: [{name: 실적, data: [120, 340, 610]}]   # 값 개수 = labels 개수. 모르는 해는 null(0 으로 그리지 않고 비움)
  stack: true          # (선택) bar·hbar 에서 갈래를 한 막대에 쌓는다(구성·몫의 변화). 합계는 막대 끝에 저절로, 다 더해 100% 면 몫만
  highlight: 2         # (선택) 이 막대만 강조색, 나머지는 흐리게 (계열 하나일 때)
points: [옆에 놓을 설명, 한 줄씩]
side: right            # 설명 위치 right | left
```

### table — 표
```yaml
- layout: table
  title: 세 가지 방식 중 ==고르실 수 있습니다==
  columns: [항목, 통상실시, 전용실시, 공동연구]    # 2~6열, 첫 열은 왼쪽 정렬·굵게
  highlight: 2                                    # (선택) 강조할 열 번호(1부터)
  rows:                                           # 1~8줄, 칸 수 = columns 수
    - [기술료, 정액+경상, 협의, 별도]
    - [기술 지원, true, true, true]               # true → ✓ , false → —
```
줄이 차례로 올라온다.

### infographic — 인포그래픽 13종
모든 종류에 `kicker` `title` `lead` `note` `points`(옆 설명, ratio·rings·funnel·pyramid·matrix에서)를 함께 쓸 수 있다.

**ratio — 픽토그램 (몇 중 몇)**
```yaml
type: ratio
value: 7                 # 강조할 개수
total: 10                # 전체 개수 (1~100, 10개씩 줄)
icon: person             # person · house · tree · box · drop · bolt · star · car
big: 70%                 # (선택) 왼쪽 큰 글자. 없으면 "7/10"
label: 설문 응답자 중 불편을 겪는 비율
```
**rings — 진행 고리 1~4개** — `items: [{value: 92, unit: "%", label: 정확도, desc: 목표 85%, hot: true}]` (value 0~100, 고리가 그 비율만큼 그려지며 숫자가 올라감)

**funnel — 깔때기 2~6단** — `items: [{label: 설명회 참석, value: "1,200", unit: 명, desc: …}]` (막대 너비 = 가장 큰 값 대비 실제 비율, 좁은 단은 값을 막대 옆에 표시)

**cycle — 순환 3~6단계** — `center: "가운데\n글"`, `items: [{title: 수집, text: 오른쪽에 붙는 설명, hot: true}]` (화살표 고리가 그려지고 단계가 차례로)

**pyramid — 피라미드 2~5층 (위 → 아래)** — `items: [{title: 맨 위(가장 작고 중요), text: 설명, value: "01"}]`

**versus — 맞대기 비교 1~6줄**
```yaml
type: versus
left: {name: 기존 방식}
right: {name: 새 기술}          # 오른쪽이 강조색
rows:
  - {label: 처리 시간, left: 48, right: 15, unit: 분}   # 막대 길이 = 그 줄의 큰 값 대비
```
**matrix — 2×2 매트릭스** — `axes: {x: 적용 난이도, y: 기대 효과}`, `items:` 4개(왼위·오른위·왼아래·오른아래 순, cards와 같은 칸 `icon` `title` `text` `hot`)

**lanes — 역할 레인** (누가 × 언제 무엇을)
```yaml
type: lanes
cols: [신청, 접수, 검토, 승인]           # 2~7칸
rows:                                   # 2~5줄
  - {name: 신청자, cells: {1: 신청서 작성, 4: 결과 확인}}      # 칸 번호: 할 일
  - {name: 담당자, hot: true, cells: [null, 내용 확인, null, 승인·반려]}   # 목록으로 써도 됨
```
**branch — 갈래길** (조건에 따라 달라지는 처리)
```yaml
type: branch
start: {title: 승인 대기, text: 접수를 마친 상태}    # (선택)
ask: 검토가 필요한가?
paths:                                              # 2~4갈래, 갈래마다 steps 1~2개
  - {label: A, steps: [바로 승인], text: 한 줄 설명}
  - {label: B, steps: [첫째 검토, 둘째 검토], hot: true}
end: 승인 완료                                       # (선택) 없으면 갈래 풀이(text)가 상자 오른쪽에 크게 놓인다
```
**gantt — 추진 일정** (할 일마다 언제부터 언제까지. 기간이 겹칠 때. 차례대로만 가면 `steps`)
```yaml
type: gantt
cols: [1월, 2월, 3월, 4월, 5월, 6월]     # 2~12칸 (월·분기·주차)
now: 3월                                 # (선택) 지금 자리에 세로선
rows:                                    # 1~8줄. from·to 는 칸 이름 또는 번호(1부터, 2.5 = 둘째 칸 가운데)
  - {name: 수요 조사, from: 1월, to: 2월, status: done, text: 대상 120곳}
  - {name: 개발·시험, from: 2.5, to: 5월, hot: true}      # status: done · now · next · plan
  - {name: 시범 운영, bars: [[3월, 3월], [5월, 6월]]}      # 나뉜 기간
  - {name: 최종 보고, at: 6월, text: 결과 공유회}          # 한때에 끝나는 일은 마름모
```
**hierarchy — 추진 체계·조직도**
```yaml
type: hierarchy
top: [{title: 총괄 책임, text: 본부장}, {title: 사업 관리, text: 기획팀}]   # 1~2단 (하나면 글만 써도 됨)
aside: {title: 자문단, text: 외부 전문가 7명}                              # (선택) 옆에서 돕는 곳, 점선
groups:                                                                   # 2~5갈래, items 는 5개까지
  - {title: 기획 분과, text: 4명, items: [수요 조사, 성과 관리]}
  - {title: 개발 분과, hot: true, items: [설계·개발, 시험]}
```
**stairs — 계단** — `items:` 3~6개(`title` `text` `hot`), 낮은 칸부터. 마지막 칸에 깃발

**parts — 해부도** — `doc:` 문서 이름, `items:` 3~8개(`title` `text` `badge: 필수` `hot`). 왼쪽 문서의 칸마다 선이 이어져 오른쪽에 풀이

lanes·branch·stairs·parts 는 화면을 넓게 쓰므로 `points`(옆 설명)를 함께 쓰지 않는다.

### spotlight — 제품·결과물 공개
```yaml
- layout: spotlight
  kicker: 한눈에 보기
  title: 손바닥 크기에 ==모든 기능==을
  image: assets/product.png        # 배경 지운 PNG가 가장 좋음 (가운데, 아래에 빛)
  caption: 그림 설명
  specs:                           # 0~4개, 반씩 왼쪽·오른쪽
    - {value: "120", unit: g, label: 무게}
```

### bento — 크기가 다른 칸 3~7개
```yaml
- layout: bento
  title: 한눈에 보는 ==올해==
  side: left                          # (선택) 큰 칸의 자리: left(기본) · right
  items:                              # 첫 칸이 큰 칸. 다른 칸을 키우려면 그 칸에 size: big
    - {value: "38", unit: "%", title: 물 사용량 절감, text: 12곳 평균, trend: [90, 77, 62], hot: true}   # 숫자 (delta · trend · gauge 가능)
    - {title: 하루 두 번 점검, icon: clock}                      # 글 (text 가능)
    - {title: 다음 할 일, points: [첫째, 둘째]}                    # 목록
    - {src: 사진.jpg, title: 사진 설명}                           # 사진 (focus 가능)
    - {quote: 물 걱정이 줄었어요, cite: 참여 농가}                  # 인용
    # 큰 칸에는 그래프도: {title: 분기별 신청, chart: {type: bar, labels: […], series: […]}}
```
성격이 다른 것(숫자·글·사진·한마디)을 한 장에 요약할 때 쓴다. 같은 성격끼리면 `stats`·`cards`가 낫다.
긴 글·목록·사진은 넓은 칸으로 저절로 가고(`size: wide`로 지정 가능), 나머지는 적은 차례대로 놓인다. `hot`은 한 칸만.

### statement — 큰 문단 하나
```yaml
- layout: statement
  label: 우리가 하는 일               # (선택) 흐린 머리말. 글과 한 줄로 이어진다
  text: 누구나 처음 보는 화면 앞에서 ==망설이지 않도록== 길을 냅니다. …      # 190자까지, 60~110자가 알맞다
  facts: [시작: 2019년, 사람: 열두 명]     # (선택) 4개까지
```
소개·취지·비전처럼 카드로 쪼개면 힘이 빠지는 글에 쓴다. 글이 읽는 차례대로 밝아지므로 소리 내어 읽으며 연다. 한 발표에 한두 장만.

### roster — 이름 색인
```yaml
- layout: roster
  title: 함께한 ==열일곱 곳==
  unit: 곳                            # (선택) 갈래 이름 옆 개수에 붙는 말. count: false 면 개수를 숨긴다
  groups:                             # 1~5갈래, 이름은 모두 48개까지
    - {name: 공공 기관, items: [시립 도서관, 교육청, ==기록원==]}
    - {name: 기업, items: [가람 식품, 미르 전자]}
```
협력 기관·고객·참여자·수상자처럼 이름만 많을 때. 글자 크기는 이름 수에 맞춰 저절로 정해진다. 설명이 붙으면 `works`나 `table`.

### works — 작업·실적 목록 2~6줄
```yaml
- layout: works
  title: 대표 작업
  items:
    - {when: 2026, title: 마을 안내 지도, text: 기획 · 그림, tag: 인쇄, src: 사진1.jpg}
    - {when: 2025, title: 예약 화면, text: 화면 설계, tag: 앱, src: 사진2.jpg, hot: true}
    - {when: 2024, title: 길 찾기 표지}      # 사진은 없는 줄이 있어도 된다
```
사진이 하나라도 있으면 오른쪽에 그림 칸이 생기고, 짚은 줄(마우스·자동 커서)의 그림으로 바뀐다. 처음에는 `hot` 줄의 그림. 인쇄·PPTX에는 그 한 장만 나온다.

`wall: true`를 더하면 목록 대신 사진 3~8장을 좁은 틈으로 가득 깐 **사진 벽**이 된다(모든 줄에 `src` 필요). 이름과 연도는 사진 아래쪽에 겹쳐 나온다.

### case — 작업·사업 한 건
```yaml
- layout: case
  title: 예약 화면을 ==세 번 누르면 끝나게== 바꿨습니다      # 결과를 제목에 적는다
  before: 전.jpg                      # 전·후 비교. 한 장이면 둘 대신 src: 사진.jpg
  after: 후.jpg
  labels: [2024년, 2025년]            # (선택) 기본은 전 · 후
  facts: [맡긴 곳: 시립 도서관, 기간: 여섯 달, 역할: 화면 설계]      # 4개까지
  stats: [{value: "32", unit: "%", prefix: "−", label: 도중에 그만두는 사람}]   # 2개까지
  items: [{title: 문제, text: …}, {title: 한 일, text: …}]        # 3개까지. stats·items 중 하나는 필요
```
전·후 사진은 가르는 선이 오른쪽에서 가운데로 와서 멈추고, 마우스를 올리면 선이 따라온다. 두 사진은 같은 자리에서 찍은 것이어야 비교가 된다.

### point: — 말하는 항목만 색 채우기
`steps · agenda · cards · infographic parts`에 더하면 나머지 항목은 선 그림으로 물러나고 지금 말하는 항목만 색이 찬다.
- `point: true` 저절로 하나씩 짚고 마지막에 모두 색이 참
- `point: each` **누를 때마다** 하나씩(항목이 4개면 네 번, 다섯 번째에 모두). 이 장에서만 누름을 기다린다
- `point: 2` 두 번째 항목만 색을 채워 둠(여러 장에 되풀이하는 목차에 알맞음)

한 덱에 한두 장만 쓴다. 모든 장에 쓰면 아무것도 도드라지지 않는다.

### front: — 제목 글자 앞에 서는 사람·제품
`cover · section`에 `front: 사람.png`(선택 `front_side: left | center | right`, 기본 right)를 더하면 큰 제목이 뒤, 사람이 앞에 겹친다. **배경을 지운 PNG**여야 하고(배경이 남은 사진은 알리고 넣지 않는다), `photo:`와 함께 쓸 수 있다. `editorial`에서 `photo:`를 깐 표지·구분 장은 흑백 사진 위 큰 명조에 주홍 하나로 나온다.

### tail: — 두 톤 제목
본문 장(제목이 위에 있는 장)에 `tail: 뜻을 잇는 한 줄`을 더하면 제목 바로 아래에 같은 크기의 흐린 글로 이어진다. 제목은 이름, `tail`은 그 뜻: `title: 시립 도서관` + `tail: 동네 한가운데 놓인 거실`. 두 줄이 되니 내용이 적은 장에 쓰고, `lead`와 함께 쓰지 않는다.

### wide: — 화면 폭을 채우는 제목
`section · big`(모든 테마)과 `cover · ending`(`photo:`를 깔았거나 `poster` 테마일 때)에 `wide: true`를 더하면 제목이 화면 끝까지 커진다. 한 줄 4~9자, 두 줄까지가 알맞다.

### photo: — 화면을 가득 채우는 사진
`cover · section · question · big · statement · quote · ending`에 `photo: 사진.jpg`(선택 `focus: "50% 30%"`)를 더하면 사진이 화면 전체에 깔리고 글은 흰색이 된다. 글이 놓이는 쪽은 저절로 어두워진다.

### photos — 사진 1~4장
```yaml
photos:
  - {src: assets/photo.jpg, caption: 사진 설명, focus: top}   # focus: 잘릴 때 보일 부분 (center · top · "30% 20%")
points: [옆 설명]
```
`film: true`를 더하면 사진 3~8장이 화면 끝까지 옆으로 천천히 흐른다(설명 `points`는 못 씀). 인쇄·PPTX·움직임 끔에서는 한 줄에 모두 보인다.
`spread: true`를 더하면 사진 2~4장을 똑같이 나누지 않고 **큰 것 하나와 작은 것들을 높이를 달리해** 놓는다. 첫 사진이 가장 크다. 오른쪽 위 빈자리에 `text:`(90자까지)를 쓸 수 있다.
사진이 없거나 경로가 틀리면 빗금 자리 표시로 남고 빌드가 알려 준다. 인터넷 주소 사진은 넣지 않는다.

### screen — 화면 따라 하기
```yaml
image: assets/screen.png        # 화면 그림. 없으면 빈 화면 틀이 보인다 (자르지 않고 칸에 맞춰 줄임 — 가로로 긴 그림이 크게 보인다)
url: 서비스 주소                 # (선택) 주소 줄 글
steps:                          # 1~6개, 번호는 순서대로
  - {text: 위쪽 메뉴에서 신청을 누릅니다, x: 50, y: 6}      # x·y = 그림 왼쪽 위에서 % (빼면 순서에만 보임)
  - {text: 맞는 항목의 **신청하기**를 누릅니다, x: 50, y: 78, hot: true}
tip: {title: 알아두기, text: 자주 헷갈리는 점}             # (선택) 글만 써도 됨
```
발표 중 순서에 마우스를 올리면 그림의 같은 번호가 함께 커진다. 화면 그림에 이름·전화번호 같은 개인정보가 보이면 가린 뒤 넣는다.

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
