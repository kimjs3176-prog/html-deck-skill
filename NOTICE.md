# 제3자 구성요소 고지

이 저장소의 코드(엔진·테마 스크립트·빌드 도구)는 MIT 라이선스입니다. 아래 구성요소는 각자의 라이선스를 따르며,
`plugin/skills/html-deck/vendor/`와 `themes/`에 원본 배포 파일 그대로 들어 있습니다. 만든 발표자료 HTML에도 필요한 것만 함께 들어갑니다.

| 구성요소 | 버전 | 라이선스 | 쓰는 곳 |
|---|---|---|---|
| GSAP (+ SplitText, ScrollTrigger) | 3.13.0 | [GSAP Standard License](https://gsap.com/standard-license) (무료, 상업 사용 가능) | 모든 연출 · 제목 줄 등장 · 스크롤 모드 |
| Lenis | 1.3.4 | MIT | 스크롤로 읽기(`?scroll`) |
| PixiJS | 8.9.2 | MIT | basic(빛 입자) 배경 |
| OGL | 1.0.11 | MIT | launch 빛의 고리 셰이더 배경 (필요한 부분만 esbuild로 묶음) |
| Motion | 11.18.2 | MIT | keynote 스프링 물리(spring → GSAP ease) |
| Rough Notation | 0.5.1 | MIT | classic · editorial 강조어 손글씨 밑줄 |
| Anime.js | 3.2.2 | MIT | SVG 선 그리기 · 관계도 선 |
| lottie-web (light) | 5.12.2 | MIT | embed 장의 Lottie 재생 |
| Apache ECharts | 5.6.0 | Apache-2.0 | chart 장 |
| D3 | 7.9.0 | ISC | network 장(관계도 배치) |
| Three.js | r170 | MIT | tree · stage · field 3D 배경, org 3D 건물 (`vendor/three.bundle.js` 하나를 같이 씀, 필요한 부분만 esbuild로 묶음) |
| Tailwind CSS · DaisyUI | 3.4.17 · 4.12.24 | MIT · MIT | 스타일 원본 컴파일(`engine/deck.css`) |
| Pretendard | — | SIL OFL 1.1 | 본문 글꼴 |
| Noto Serif KR | — | SIL OFL 1.1 | editorial 테마 제목 글꼴 |
| Bricolage Grotesque | — | SIL OFL 1.1 | field 테마 제목·숫자 글꼴 |
| JetBrains Mono | — | SIL OFL 1.1 | field·route 테마 고정폭 글꼴 |
| Black Han Sans | — | SIL OFL 1.1 | route 테마 제목·숫자 글꼴 (전문: `themes/route/fonts/OFL-BlackHanSans.txt`) |

3D 배경(나무·무대), 빛 셰이더(launch), 인포그래픽 픽토그램, 예시 그림(examples/assets)과 테마 그림(나무 장면 그림 16장)은 이 저장소에서 만든 것으로 MIT입니다.
