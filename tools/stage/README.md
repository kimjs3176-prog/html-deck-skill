# stage 테마 소재 만들기
덱에는 결과물인 `plugin/skills/html-deck/themes/stage/assets.js`(약 0.4MB)만 실린다. 홀의 모양·색·빛을 바꿀 때만 다시 돌린다. 모두 코드로 지은 것이라 받아 쓴 소재가 없다. 방법 전체는 `plugin/skills/html-deck/references/3D-ASSETS.md`.

1. 블렌더: 새 파이썬 환경에서 `pip install bpy numpy` → `python hall.py <작업 폴더> preview`(카메라 자리 여섯 곳의 구도·색 확인, 약 1분) → `python hall.py <작업 폴더> bake96`(CPU 4코어로 4분쯤). 지도 `map.txt`도 이때 나온다
2. C++: `c++ -O3 -march=native -fopenmp -o air air.cpp`
   - `./air denoise <작업 폴더> 2048` 구운 빛 그림의 잡티 지우기
   - `./air volume <작업 폴더>` 홀 안 공기에 닿는 빛(기둥 그늘이 진 빛줄기), 40×20×160칸
3. 묶기: `python3 bake.py <작업 폴더>` → `assets.js` (numpy·Pillow)
4. `world.src.js`를 고쳤으면 스킬 폴더에서 `bash scripts/build_three.sh`

홀의 치수·기둥·빛 판은 `hall.py` 맨 위의 표 하나에 있다. 여기를 고치면 블렌더(모양·굽기), C++(빛줄기), three.js(바닥에 비치는 빛)가 같은 값을 쓴다. 카메라 자리는 `world.src.js`의 `SEAT`이며 기둥·단·계단 옆벽에서 1.5 넘게 떨어져 있어야 한다(`tests/test_stage.py`가 확인).
