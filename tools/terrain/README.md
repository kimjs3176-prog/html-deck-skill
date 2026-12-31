# terrain 테마 소재 만들기
덱에는 이 폴더의 결과물인 `plugin/skills/html-deck/themes/terrain/assets.js`만 실린다. 소재를 바꿀 때만 다시 돌린다.

1. `cc -O3 -o erode erode.c -lm` → 물길이 깎인 높이 지도(`h.f32`, 약 1분)
2. `node bake_fir.js` → 전나무를 여러 각도에서 그린 그림
3. `c++ -O3 -march=native -fopenmp -o <작업 폴더>/light light.cpp` → 산그늘과 하늘빛 계산기(4번이 부른다)
4. `python3 bake.py <작업 폴더>` → `assets.js` (numpy·scipy·Pillow)

받아 쓴 소재는 모두 [Poly Haven](https://polyhaven.com)의 CC0(저작권 표시 없이 자유 사용)이다.

| 쓰임 | 이름 |
|---|---|
| 하늘 | belfast_sunset_puresky · kloofendal_48d_partly_cloudy_puresky · kloppenheim_06_puresky · qwantani_dusk_2_puresky |
| 바위·풀·눈 | marble_cliff_01 · rocky_terrain_02 · snow_02 |
| 나무 | fir_sapling_medium |
