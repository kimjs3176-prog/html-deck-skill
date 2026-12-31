# smartfarm 테마 소재 만들기
덱에는 결과물인 `plugin/skills/html-deck/themes/smartfarm/assets.js`만 실린다. 방·작물의 모양이나 빛을 바꿀 때만 다시 돌린다. 모두 코드로 지은 것이라 받아 쓴 소재가 없다. 방법 전체는 `plugin/skills/html-deck/references/3D-ASSETS.md`.

방의 자리·문·빛 굽기는 `tools/spaces/kit.py`, 쌓이는 움직임·물빛·잡티 지우기는 `tools/spaces/sim.cpp`를 함께 쓴다.

1. 블렌더: 새 파이썬 환경에서 `pip install bpy numpy`
   - `python farm.py <작업 폴더> preview` 구도 확인(약 1분)
   - `python farm.py <작업 폴더> plants` 작물 모형(`plants.py`)과 심은 자리·햇볕 드는 자리
   - `python farm.py <작업 폴더> bake96 0 1 2 3 4 5 6` 빛 굽기(CPU 4코어로 방마다 1~3분)
2. C++: `tools/spaces/README.md`대로 `sim`을 만든 뒤 `./sim balls`, `./sim caustics`, 방마다 `./sim denoise <작업 폴더> <방> 1024`(바깥 땅은 `6 512`)
3. 묶기: `python3 tools/spaces/bake.py <작업 폴더> smartfarm`
4. `world.src.js`나 `engine/rooms3d.js`를 고쳤으면 스킬 폴더에서 `bash scripts/build_three.sh`
