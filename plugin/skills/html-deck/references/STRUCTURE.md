# 초안 → 발표 구조 짜기

`scripts/draft.py`가 뽑은 뼈대(또는 사용자가 준 개요)를 **발표로 들리는 이야기**로 다시 짜는 방법.
보고서는 '빠짐없이'가 목표지만 발표는 '기억에 남게'가 목표다. 순서를 바꾸고, 덜어 내고, 보이게 만든다.

## 1. 세 번 줄이기
1. **한 문장**: 이 발표가 끝났을 때 청중이 기억할 한 문장을 먼저 쓴다. → 표지 `title` 또는 마지막 `big`/`ending`.
2. **세 덩어리**: 그 한 문장을 받치는 근거를 셋(많아야 넷)으로 묶는다. → `agenda` 항목, `section` 장.
3. **장마다 한 주장**: 덩어리마다 장 2~4개. 장 제목은 주제(명사)가 아니라 주장(문장)으로.

| 주제형 제목 (피하기) | 주장형 제목 (쓰기) |
|---|---|
| 핵심 지표 | 물은 ==38% 덜== 쓰고 수확은 15% 늘었습니다 |
| 추진 경과 | 4년 만에 ==시범 12곳에서 전국==으로 |
| 기존과 개선 | 밸브를 돌리던 손이 ==화면 한 번==으로 |
| 향후 계획 | 2026년, ==200농가==가 같은 효과를 봅니다 |

## 2. 흐름 틀 — 발표 종류별
| 종류 | 흐름 | 잘 맞는 테마 |
|---|---|---|
| 성과 보고 | 표지 → 목차 → 한 줄 결론(big) → 문제(cards/ratio) → 해결(compare/cycle) → 성과(stats·rings·chart) → 확산(funnel/network) → 계획(plan) → 마무리 | classic · stage |
| 신기술·신제품 공개 | 표지 → 문제 한 방(big/ratio) → 제품 공개(spotlight) → 성능(big·rings·versus) → 작동 원리(cycle/steps) → 적용 대상(matrix/cards) → 조건(table) → 한 문장(big) → 문의 | launch · keynote |
| 기술 이전 설명회 | 표지 → 시장·현장 문제(ratio/stats) → 기술 개요(spotlight/photos) → 차별점(versus/table) → 적용 사례(photos/chart) → 이전 방식(table) → 문의(ending) | classic · launch |
| 제안·기획 | 표지 → 현황(chart) → 문제(cards) → 질문(question) → 제안(big) → 실행 순서(steps/cycle) → 기대 효과(pyramid/rings) → 예산·일정(table/plan) → 요청 사항(ending) | classic · editorial |
| 면접·개인 발표 | 표지 → 걸어온 길(steps) → 성과마다 [문제 → 선택(compare) → 결과(stats/search) → 확산] → 앞으로(plan) → 마무리 | stage · keynote |
| 강연·인사이트 | 표지 → 질문(question) → 이야기(photos/quote) → 데이터 한 방(big) → 원리(cycle/pyramid) → 정리(big) | keynote · editorial |

## 3. 내용의 생김새 → 레이아웃
`draft.py`가 스스로 고르는 새 구성은 원문에 신호가 뚜렷할 때만 걸린다. 걸리지 않았으면 아래 표를 보고 직접 바꾼다.
- `works`: 제목에 '수행·사업·용역 실적, 대표·주요 작업, 포트폴리오' 등이 있고 **모든 줄(또는 표의 줄)에 연도**가 있을 때. 모든 줄에 사진이 있으면 `wall`
- `case`: **문제·배경 / 한 일·해결 / 결과·성과** 가운데 둘 이상이 이름표나 소제목으로 나뉘고 **사진**이 있을 때. 사진 설명이 '…전' '…후'면 비교
- `bento`: 제목에 '한눈에·요약·주요 성과' 등이 있고 **숫자와 글(사진·인용)이 섞인** 짧은 목록일 때. 숫자뿐이면 `stats`
- `photos`의 `film`: 사진 5장 이상

| 초안에 이런 것이 있으면 | 이렇게 보인다 |
|---|---|
| 아주 중요한 숫자 하나 | `big` (300px 숫자가 세어 올라감) |
| 숫자 2~4개 나란히 | `stats` (막대 `meter` 곁들이기) |
| "10명 중 7명", "100곳 중 38곳" | `infographic type: ratio` (픽토그램) |
| 목표 대비 달성률, 백분율 2~4개 | `infographic type: rings` |
| 단계마다 줄어드는 수(참석→상담→계약) | `infographic type: funnel` |
| 되풀이되는 과정(수집→분석→실행→학습) | `infographic type: cycle` |
| 바탕에서 위로 쌓이는 효과·위계 | `infographic type: pyramid` (위가 가장 작고 중요) |
| 기존 대비 새 방식 수치 여러 줄 | `infographic type: versus` |
| 월·분기별 추진 일정(기간이 겹침) | `infographic type: gantt` |
| 추진 체계·조직도(총괄과 분과) | `infographic type: hierarchy` |
| 두 기준(효과×난이도 등)으로 나눈 네 무리 | `infographic type: matrix` |
| 연도·시기별 경과 | `steps` |
| 기존 → 개선(글) | `compare` |
| 연도별·항목별 수치 표 | `chart` (마지막 막대 `highlight`) |
| 구성·몫이 어떻게 바뀌었나(다 더해 100%, 또는 합계가 있는 갈래) | `chart` 의 `stack: true` |
| 항목×기준 비교표, ✓/— 표 | `table` (`highlight`로 추천 열 강조, `true`/`false`는 ✓/—) |
| 제품·결과물 사진 + 사양 | `spotlight` |
| 이유·특징 3~6개 | `cards` |
| 숫자·글·사진·한마디가 섞인 요약(한눈에 보기) | `bento` |
| 작업·수행 실적·참여 사업 목록 | `works` (사진이 있으면 `src`, 모두 있으면 `wall: true`) |
| 사업·작업 한 건의 앞뒤와 결과 | `case` (전·후 사진이 있으면 `before`·`after`) |
| 사진 5~8장 | `photos` + `film: true` |
| 분위기를 여는 사진 한 장 + 한 문장 | `cover`·`section`·`big` 에 `photo:` |
| 흩어진 주체를 하나로 엮음 | `network` |
| 앞으로 할 일 묶음 | `plan` |
| 청중에게 던질 물음 | `question` |
| 기억할 한 문장, 인용 | `big`(제목만) 또는 `quote` |

## 4. 덜어 내기
- 한 장 글자: 제목 + 30자 안팎 6줄 이내. 넘치는 설명은 `notes`로 옮긴다(발표자가 말로 한다).
- 같은 레이아웃이 세 장 넘게 이어지면 하나를 인포그래픽·사진·big으로 바꾼다.
- 표의 열이 6개를 넘으면 발표에 필요한 열만 남기고, 원래 표는 notes에 "붙임 참고"라고 적는다.
- 출처·기준(연도, 대상, 조건)은 `note`(장 아래 한 줄)로 밝힌다. 숫자는 원문 그대로 쓴다.

## 5. 마지막 확인
- 표지 제목만 읽고 무슨 발표인지 알 수 있는가?
- 장 제목만 이어 읽으면 이야기가 되는가? (`draft.py --outline`처럼 제목만 뽑아 본다)
- 장마다 `==강조==`는 한 곳뿐인가?
- 숫자·인포그래픽 장이 전체의 1/3 이상인가?
