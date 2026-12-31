# spaces 테마 소재 만들기
덱에는 결과물인 `plugin/skills/html-deck/themes/spaces/assets.js`만 실린다. 방의 모양·색·빛을 바꿀 때만 다시 돌린다. 모두 코드로 지은 것이라 받아 쓴 소재가 없다. 방법 전체는 `plugin/skills/html-deck/references/3D-ASSETS.md`.

방을 짓는 연장은 `kit.py`에 모아 두었고 `tools/smartfarm`도 함께 쓴다.

1. 블렌더: 새 파이썬 환경에서 `pip install bpy numpy` → `python rooms.py <작업 폴더> preview`(구도 확인, 약 1분) → `python rooms.py <작업 폴더> bake128 0 1 2 3 4 5 6`(CPU 4코어로 방마다 몇 분). 방 번호를 골라 나눠 구울 수 있다
2. C++: `c++ -O3 -march=native -fopenmp -o sim sim.cpp`
   - `./sim balls <작업 폴더>` 공 130개가 쏟아져 쌓이는 움직임
   - `./sim caustics <작업 폴더>` 수영장 물빛 16장면(이음매 없음)
   - `./sim denoise <작업 폴더> <방> 1024` 방 0~5, 바깥 땅은 `6 512`
3. 묶기: `python3 bake.py <작업 폴더>` → `assets.js` (numpy·Pillow)
4. `world.src.js`를 고쳤으면 스킬 폴더에서 `bash scripts/build_three.sh`
