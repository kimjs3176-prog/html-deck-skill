# ink 테마 소재 만들기
덱에는 결과물인 `plugin/skills/html-deck/themes/ink/assets.js`(종이·먹 결 그림 한 장, 약 90KB)만 실린다. 결의 모양을 바꿀 때만 다시 돌린다. 모두 코드로 만든 것이라 받아 쓴 소재가 없다.

1. C++: `c++ -O2 -o wash wash.cpp` → `./wash <작업 폴더>` → `wash.ppm` (512×512, 이어 붙여도 끊기지 않는다. R 한지 섬유 · G 먹 번짐 · B 마른 붓 결)
2. 묶기: `python3 pack.py <작업 폴더>` → `assets.js` (Pillow)
3. `world.src.js`를 고쳤으면 스킬 폴더에서 `bash scripts/build_three.sh`

블렌더는 쓰지 않는다. 이 테마는 겹친 평면에 먹을 그리는 것이라 빛을 구울 입체가 없다. 산의 모양(`ridge`)·겹 수(`LAYERS`)·구도(`SHOTS`)는 `world.src.js`에 있다. 먹은 짙은 회색 한 가지로만 그린다: 글씨(먹빛)와 같은 계열이라, 내용 장에서는 `soft`로 옅게 하고 카메라가 올려다봐 글 뒤에 빈 종이가 오게 한다. `tests/test_ink.py`가 확인한다.
