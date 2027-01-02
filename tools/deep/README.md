# deep 테마 소재 만들기
덱에는 결과물인 `plugin/skills/html-deck/themes/deep/assets.js`(결 그림 넷, 약 250KB)만 실린다. 결의 모양을 바꿀 때만 다시 돌린다. 모두 코드로 만든 것이라 받아 쓴 소재가 없다.

1. C++: `c++ -O3 -fopenmp sea.cpp -o sea` → `./sea <작업 폴더>` (약 7초) → `caustic` 물빛 · `rock` 바위 결 · `coral` 산호 겉면 · `fan` 부채산호
2. 묶기: `python3 pack.py <작업 폴더>` → `assets.js` (Pillow)
3. `world.src.js`를 고쳤으면 스킬 폴더에서 `bash scripts/build_three.sh`

땅(`ht`)·카메라 길(`KEY`)·산호 모양(`shapes`)·물고기 떼(`SCH`)·고래·해파리·잠수정은 모두 `world.src.js`에 있다. 카메라 길을 바꾸면 `node tests/steady.js 덱.html deepWorld`로 흔들림과 땅과의 거리를 잰다.
