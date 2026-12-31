"""색의 방(spaces): 블렌더로 방 여섯 개를 짓고, 벽과 바닥에 서로 번지는 빛을 경로 추적으로 계산해 그림(라이트맵)으로 굽는다.
   python rooms.py 작업폴더 [preview | bake 방번호 …]      (pip install bpy 가 된 파이썬)
   나옴: room{0-6}.npz (모양·색·펼친 자리) · light{0-6}.f32 · pos{0-6}.f32 · nor{0-6}.f32 (잡티 지우기용)"""
import math
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import CELL, H, Matrix, arch, bevel, bmesh, box, cut, cyl, finish, hexc, join, mix, obj, paint, shell

OUT, MODE = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'preview'
WALL = [hexc(c) for c in ('#F0412B', '#1A3CF5', '#EE1C8E', '#FFD800', '#0BB673', '#A62BFF')]
FLOOR = [hexc(c) for c in ('#F7705A', '#3E63FF', '#F2529F', '#FFE550', '#3BD79A', '#C066FF')]
POP = [hexc(c) for c in ('#FFC21A', '#19D3E6', '#FFB02E', '#FF5B3A', '#FFD23F', '#FF4FA0')]


def room(i):
    x, y = CELL[i]; W, F, P = WALL[i], FLOOR[i], POP[i]; parts = []; add = lambda o, c=W, **k: parts.append(paint(bevel(o), c, **k))
    if i == 0:      # 산호색: 벽을 따라 오르는 계단, 아치 벽감
        add(shell(i, [arch(x - 7.2, y + d, 'x', 2.2, 4.4, 1.2, .9) for d in (-3.1, .4, 3.9)], [box(x - 4, x + 5, y - 4.5, y + 3.5, H - .5, H + 1.5)]), W, floor=F, rule=lambda c, n: P if c.x < x - 7.05 and n.z < .9 and abs(c.y - y) < 5.2 and .9 < c.z < 5.4 and c.x > x - 7.95 else None)
        for k in range(11): add(box(x + 4.6 - k * .95, x + 5.6 - k * .95 if k else x + 5.6, y - 7, y - 4.4, 0, .42 * (k + 1)), mix(W, F, .5))
        add(box(x - 7, x - 4.9, y - 7, y - 4.4, 0, 4.62), mix(W, F, .5))
        add(cyl(x + 5.2, y + 5.2, 0, 1.1, 1.2), P)
    elif i == 1:      # 코발트: 물 위의 징검돌, 둥근 창
        add(shell(i, [box(x - 6, x + 6, y - 6, y + 2.2, -1., .5), cyl(x + 2.6, y - 7.5, 2.4, 6.4, 1.9, rot=Matrix.Rotation(math.pi / 2, 4, 'X'))]), W, floor=F, rule=lambda c, n: mix(F, POP[1], .55) if c.z < -.04 and c.y < y + 2.3 and abs(c.x - x) < 6.1 and c.z > -1.05 else None)
        for k, (a, b, r) in enumerate([(-4.2, .4, .75), (-2.1, -1.0, .9), (.2, -.2, .7), (2.3, -1.4, .85), (4.4, -.3, .75)]): add(cyl(x + a, y + b, -1, .12, r), (.86, .9, 1.))
        for a in (-5.2, -2.4): add(cyl(x + a, y - 4.6, -1, H, .5), POP[1])
    elif i == 2:      # 자홍: 기둥을 감아 오르는 계단
        add(shell(i, roof=[cyl(x - .6, y + .6, H - .5, H + 1.5, 4.4)]), W, floor=F); cx, cy = x + 3.1, y - 3.3; add(cyl(cx, cy, 0, H, .42), P)
        for k in range(24):
            a = 2.6 + k * .33; bm = bmesh.new(); n = 7; z = .28 * (k + 1); ring = []
            for zz in (z - .2, z): ring.append([bm.verts.new((cx + r * math.cos(a + t * .40), cy + r * math.sin(a + t * .40), zz)) for r, ts in ((.35, np.linspace(0, 1, n)), (2.7, np.linspace(1, 0, n))) for t in ts])
            bm.faces.new(ring[0][::-1]); bm.faces.new(ring[1]); m = len(ring[0])
            for q in range(m): bm.faces.new((ring[0][q], ring[0][(q + 1) % m], ring[1][(q + 1) % m], ring[1][q]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(obj(bm), mix(F, (1, .75, .85), .45))
        for (a, b, r) in ((-4.4, 4.6, 1.3), (-4.4, 1.9, .8)): add(cyl(x + a, y - 6.8, b - .2, b + .2, r, rot=Matrix.Rotation(math.pi / 2, 4, 'X')), P)
    elif i == 3:      # 황금빛 노랑: 공이 쏟아져 쌓이는 못
        add(shell(i, roof=[box(x - 2.4, x + 5.6, y - 3.4, y + 5.6, H - .5, H + 1.5)]), W, floor=F); add(cut(box(x + .4, x + 7, y + .4, y + 7, 0, 1.1), box(x + .9, x + 8, y + .9, y + 8, .06, 3)), P)
        for k in range(4): add(cyl(x - 5.4, y + 5.4, k * .55, (k + 1) * .55, 1.5 - k * .32), mix(W, P, .25 * k))
    elif i == 4:      # 에메랄드: 겹겹의 아치 회랑
        add(shell(i, roof=[box(x - 5, x + 5, y - .5, y + 6.6, H - .5, H + 1.5)]), W, floor=F)
        for k, d in enumerate((3.4, 5.2)): add(cut(box(x - 7, x + 7, y + d, y + d + .7, 0, 6.6 + k * .7), *[arch(x + a, y + d + .35, 'y', 3.4 - k * .5, 5.4 + k * .4, 1.4, -.01) for a in (-4.5, 0, 4.5)]), mix(W, F, .35 + .3 * k))
        add(cyl(x, y + 1.6, 0, .5, 1.5), P)
    elif i == 5:      # 보라: 별빛이 떨어지는 천장, 단을 쌓은 제단
        dots = [cyl(x + a * 2.3 + (.5 if b % 2 else 0), y + b * 2.3, H - .5, H + 1.5, .30 + .20 * ((a * 7 + b * 5) % 3), 24) for a in range(-2, 3) for b in range(-2, 3) if (a + 1.5) ** 2 + (b - 1.5) ** 2 > 4.4]
        add(shell(i, roof=[cyl(x - 3.3, y + 3.3, H - .5, H + 1.5, 3.3)] + dots), W, floor=F)
        for k in range(5): add(cyl(x - 2.8, y + 2.8, k * .42, (k + 1) * .42, 3.7 - k * .62), mix(F, P, .22 * k))
    return join(parts, f'room{i}')


def ground():
    o = box(-60, 92, -52, 68, -1.6, -1.4); paint(o, hexc('#33228C')); o.name = 'room6'; return o


rooms = [room(i) for i in range(6)] + [ground()]
finish(rooms, OUT, MODE, sys.argv[3:], [((4.8, 5.2, 2.2), (-5, -5, 2.6), 62), ((16, 5.8, 2.6), (16.5, -6, 2), 62), ((27.4, 4.6, 2.4), (36.5, -5, 3), 62), ((27, 11.2, 3), (37, 21, 1.8), 62), ((16.5, 10, 2.4), (16, 22, 2.8), 62), ((5, 11.4, 2.4), (-5, 21, 2.6), 62), ((-22, -30, 34), (14, 6, 0), 44)])
