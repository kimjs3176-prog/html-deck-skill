# voyage 테마 소재 만들기
덱에는 결과물인 `plugin/skills/html-deck/themes/voyage/planets.js`만 실린다. 소재를 바꿀 때만 다시 돌린다. 모두 계산으로 만든 그림이라 받아 쓴 소재가 없다.

1. `c++ -O3 -march=native -fopenmp -o planets planets.cpp && ./planets <작업 폴더>` → 가스 행성의 흐름, 구름 낀 바다, 운석 구덩이, 나선 은하(약 1분)
2. `python3 bake.py <작업 폴더>` → `planets.js` (numpy·scipy·Pillow)
