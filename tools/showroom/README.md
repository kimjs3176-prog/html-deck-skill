# showroom 테마 소재 만들기
덱에는 결과물인 `plugin/skills/html-deck/themes/showroom/assets.js`만 실린다. 방·받침대·조형물의 모양이나 색·빛을 바꿀 때만 다시 돌린다. 모두 코드로 지은 것이라 받아 쓴 소재가 없다. 방법 전체는 `plugin/skills/html-deck/references/3D-ASSETS.md`.

1. 블렌더: 새 파이썬 환경에서 `pip install bpy numpy` → `python room.py <작업 폴더> preview`(카메라 자리 다섯 곳의 구도 확인. 밝기는 3번에서 맞추니 어두워 보여도 된다) → `python room.py <작업 폴더> bake128`
2. C++: `c++ -O3 -march=native -fopenmp -o air ../stage/air.cpp` → `./air denoise <작업 폴더> 2048` (구운 빛 그림의 잡티 지우기. stage와 같은 연장)
3. 묶기: `python3 bake.py <작업 폴더>` → `assets.js` (numpy·Pillow). 흰 벽이 1 가까이 되게 밝기를 맞춘다
4. `world.src.js`를 고쳤으면 스킬 폴더에서 `bash scripts/build_three.sh`

받침대의 수·첫 자리·간격은 `room.py`의 `N, FIRST, GAP`과 `world.src.js`의 `COUNT, FIRST, GAP`이 같아야 하고, 조형물의 색 `ART`도 두 파일이 같은 차례로 갖는다(공이 그 색으로 물든다). `tests/test_showroom.py`가 확인한다.
