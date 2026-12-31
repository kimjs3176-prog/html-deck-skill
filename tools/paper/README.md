# 종이 조형(paper) 소재 만들기

색종이를 겹겹이 오려 세운 풍경(들판 → 마을 → 바다)을 세 도구로 만든다. 지침은 `plugin/skills/html-deck/references/3D-ASSETS.md`.

| 도구 | 하는 일 | 파일 |
|---|---|---|
| 블렌더 | 종이 조각의 모양(언덕 여섯 겹·나무·집·배·해·구름), 종이마다 펼친 자리, 겹 사이의 부드러운 그늘과 색 번짐을 그림으로 굽기 | `relief.py` |
| C++ | 종이 결 무늬(섬유 26만 가닥, 이음매 없음) | `fibre.cpp` |
| three.js | 카메라가 옆으로 따라가기, 종이 결 입히기, 종이 새 | `themes/paper/world.src.js` |

```bash
python relief.py 작업폴더 preview          # 여섯 장면 미리 보기 (1분 반)
python relief.py 작업폴더 bake96           # 빛 굽기 2048² (4분쯤)
c++ -O3 -march=native -fopenmp -o fibre fibre.cpp && ./fibre 작업폴더
python3 bake.py 작업폴더                   # → themes/paper/assets.js (약 0.5MB)
cd plugin/skills/html-deck && bash scripts/build_three.sh
```

- 풍경을 바꾸려면 `relief.py` 위쪽의 색(`PAL`)과 조각(`add(겹, 색, 꼭짓점)`)만 고친다. 겹 번호가 클수록 앞이다.
- 종이는 모두 옅은 색으로 둔다. 글씨가 짙은 남색·주홍이라 종이가 짙어지면 글이 묻힌다(`tests/test_paper.py`가 본다).
- 종이의 옆면·뒷면은 펼친 자리를 구석 한 점으로 모은다. 앞면과 같은 자리에 구우면 앞면이 얼룩진다.
- 잡티는 좁게(2.2점)만 고른다. 종이가 모두 한 평면이라 넓게 고르면 가려진 어두운 자리가 번져 나온다.
