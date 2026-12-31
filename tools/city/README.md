# city 테마 소재 만들기
덱에는 결과물인 `plugin/skills/html-deck/themes/city/assets.js`만 실린다. 건물·나무·땅의 모양이나 색·해를 바꿀 때만 다시 돌린다. 모두 코드로 지은 것이라 받아 쓴 소재가 없다. 방법 전체는 `plugin/skills/html-deck/references/3D-ASSETS.md`.

1. 블렌더: 새 파이썬 환경에서 `pip install bpy numpy` → `python town.py <작업 폴더> preview`(카메라 자리 다섯 곳의 구도 확인) → `python town.py <작업 폴더> bake96`
2. C++: `c++ -O3 -march=native -fopenmp -o air ../stage/air.cpp` → `./air denoise <작업 폴더> 2048` (구운 빛 그림의 잡티 지우기. stage와 같은 연장)
3. 묶기: `python3 bake.py <작업 폴더>` → `assets.js` (numpy·Pillow). 해가 드는 땅이 1 가까이 되게 밝기를 맞춘다. 화면에서는 이 빛을 해 질 녘 빛으로 낮춰 쓴다(`world.src.js`)
4. `world.src.js`를 고쳤으면 스킬 폴더에서 `bash scripts/build_three.sh`

동네의 수·길이는 `town.py`의 `N, BLOCK`과 `world.src.js`의 `COUNT, GAP`이 같아야 한다(`FIRST`는 `BLOCK`의 반). 큰길 앞쪽(카메라 쪽)에는 낮은 집과 가로수만 둔다: 높은 건물이 서면 뒤 동네를 가린다. 겹치는 상자의 면을 같은 평면에 두지 않는다(구울 때 검게 나온다). 유리 색(`GLASS`)인 면은 화면에서 창으로 읽어 불을 켜니, 창이 아닌 면에 그 색을 쓰지 않는다. `tests/test_city.py`가 확인한다.
