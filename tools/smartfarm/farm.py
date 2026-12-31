"""스마트팜(smartfarm): 블렌더로 농장 방 여섯 개를 짓고 빛을 굽는다. 작물은 빛을 가리는 데만 쓰이고, 화면에서는 같은 자리에 따로 심어 바람에 흔들린다.
   python farm.py 작업폴더 [preview | bake128 방번호 … | plants]      (pip install bpy 가 된 파이썬)
   나옴: room{0-6}.npz · light/pos/nor{0-6}.f32 (tools/spaces 와 같음) · plants → kind_*.npz(작물 모형) · farm.json(심은 자리·불빛)"""
import json
import math
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'spaces')]
from kit import CELL, H, Matrix, Vector, arch, bevel, box, bpy, cut, cyl, finish, hexc, join, mix, paint, sc, shell
from plants import KINDS

OUT, MODE = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'preview'
WALL = [hexc(c) for c in ('#E8412B', '#1557F0', '#E32A98', '#FFC800', '#16B45C', '#7E3BEA')]
FLOOR = [hexc(c) for c in ('#F6805E', '#3F83FF', '#F268B6', '#FFDE4D', '#58D58A', '#A574FF')]
WHITE, SOIL, WOOD, STEEL = hexc('#F4F6F2'), hexc('#6B3F22'), hexc('#E08A3C'), hexc('#C9D3DA')
INST, LAMP = [], []      # [종류, 방, x, y, z, 돌림, 크기, 색조] · [방, x0 x1 y0 y1 z0 z1, 색]
rnd = np.random.default_rng(4)


def plant(kind, i, x, y, z, s=1., tint=0, turn=None): INST.append([kind, i, x, y, z, float(rnd.random() * 6.283) if turn is None else turn, s * float(rnd.uniform(.92, 1.08)), tint])


def lamp(i, x0, x1, y0, y1, z0, z1, c): LAMP.append([i, x0, x1, y0, y1, z0, z1, c])


def room(i):
    x, y = CELL[i]; W, F = WALL[i], FLOOR[i]; parts = []; add = lambda o, c=W, b=.03, **k: parts.append(paint(bevel(o, b) if b else o, c, **k)); B = lambda x0, x1, y0, y1, z0, z1, c, b=.03: add(box(x + x0, x + x1, y + y0, y + y1, z0, z1), c, b)
    if i == 0:      # 유리온실: 천장과 옆벽이 창살, 줄지어 매달아 키우는 토마토
        add(shell(i, [box(x - 5.6, x + 5.6, y - 8.5, y - 6.5, 1.3, 6.4)], [box(x - 5, x + 5.4, y - 5.6, y + 4.6, H - .5, H + 1.5)]), W, floor=F)
        for a in np.arange(-5.6, 5.7, 1.6): B(a - .06, a + .06, -7.6, -7.4, 1.3, 6.4, WHITE, 0)
        for a in (3.0, 4.7): B(-5.6, 5.6, -7.6, -7.4, a - .05, a + .05, WHITE, 0)
        for a in np.arange(-3.4, 5, 1.7): B(a - .07, a + .07, -5.6, 4.6, H + .1, H + .4, WHITE, 0)
        for b in (-2.4, .8): B(-5, 5.4, b - .09, b + .09, H + .02, H + .45, WHITE, 0)
        for b in (-5.5, -3.3):
            B(-4.6, 5.6, b - .24, b + .24, .55, .80, WHITE)
            for a in (-4.2, -.8, 2.4, 5.2): B(a - .06, a + .06, b - .06, b + .06, 0, .55, STEEL, 0); B(a - .03, a + .03, b - .03, b + .03, .8, 5.5, STEEL, 0)
            B(-4.6, 5.6, b - .03, b + .03, 5.44, 5.5, STEEL, 0)
            for k in range(10): plant('tomato', i, x - 4.1 + k * 1.03, y + b, .78, 1.02)
        for a, b, c in ((4.9, 5.2, 0), (4.9, 5.2, .72), (6.1, 3.9, 0)):      # 수확 상자
            add(cut(box(x + a - .75, x + a + .75, y + b - .5, y + b + .5, c, c + .68), box(x + a - .67, x + a + .67, y + b - .42, y + b + .42, c + .08, c + 1)), WOOD)
    elif i == 1:      # 수경재배: 물 위의 뜬판, 벽가의 재배탑
        add(shell(i, [box(x - 6, x + 6, y - 6, y + 2.2, -1., .5), cyl(x + 2.6, y - 7.5, 2.4, 6.4, 1.9, rot=Matrix.Rotation(math.pi / 2, 4, 'X'))]), W, floor=F, rule=lambda c, n: mix(F, hexc('#19D3E6'), .55) if c.z < -.04 and c.y < y + 2.3 and abs(c.x - x) < 6.1 and c.z > -1.05 else None)
        for a in (-4.1, 0, 4.1):
            for b in (-.2, -2.5, -4.8):
                if (a, b) == (-4.1, -4.8): continue
                B(a - 1.5, a + 1.5, b - .75, b + .75, -.26, .0, WHITE, .05)
                for k in range(4):
                    for m in (-.36, .36): plant('lettuce', i, x + a - 1.08 + k * .72, y + b + m, -.03, .92, (k + (b < -2)) % 3 == 1)
        for a in (-5.4, -3.6, -1.8, 5.9):
            add(cyl(x + a, y - 6.5, 0, 5.2, .22, 24), WHITE)
            for k in range(20): t = k * 1.26; q = .27; plant('lettuce', i, x + a + math.cos(t) * q, y - 6.5 + math.sin(t) * q, .55 + k * .225, .70, k % 5 == 2)
    elif i == 2:      # 수직농장: 층마다 불빛
        add(shell(i, roof=[cyl(x - 2.4, y + 1.4, H - .5, H + 1.5, 3.2)]), W, floor=F)
        for x0, x1, y0, y1 in ((4.7, 6.5, -6, 5.6), (1.5, 3.0, -6.4, -1.2)):
            n = round((y1 - y0) / 1.95)
            for k in range(6):
                z = .35 + k * 1.1; B(x0, x1, y0, y1, z, z + .13, WHITE)
                if k: lamp(i, x + x0 + .15, x + x1 - .15, y + y0 + .1, y + y1 - .1, z - .06, z - .01, '#FF5AB4')
                if k < 5:
                    for m in range(int((y1 - y0) / .66)):
                        for q in ((x0 + .45, x1 - .45) if x1 - x0 > 1.6 else ((x0 + x1) / 2,)): plant('lettuce', i, x + q, y + y0 + .42 + m * .66, z + .11, .98, (k + 1) % 3 == 0)
            for k in range(n + 1):
                b = y0 + (y1 - y0) * k / n
                for a in (x0, x1): B(a - .05, a + .05, b - .05, b + .05, 0, 6.0, WHITE, 0)
        for b in (-5.8, 5.4): B(3.75, 3.95, b - .1, b + .1, 0, 6.8, STEEL)      # 관리 로봇이 타는 길
        B(3.78, 3.92, -5.8, 5.4, 6.7, 6.85, STEEL, 0)
        for k in range(4): add(cyl(x - 5.3, y + 5.3, k * .9, k * .9 + .5, 1.35 - k * .12, 48), mix(WHITE, F, .25 * (k % 2)))      # 싹 틔우는 둥근 틀
        for k in range(26): r = .95 * math.sqrt((k + .5) / 26); plant('lettuce', i, x - 5.3 + r * math.cos(k * 2.4), y + 5.3 + r * math.sin(k * 2.4), 3.17, .62, 0)
    elif i == 3:      # 선별장: 쏟아지는 수확물, 나르는 띠
        add(shell(i, roof=[box(x - 2.4, x + 5.6, y - 3.4, y + 5.6, H - .5, H + 1.5)]), W, floor=F); add(cut(box(x + .4, x + 7, y + .4, y + 7, 0, 1.1), box(x + .9, x + 8, y + .9, y + 8, .06, 3)), WOOD)
        B(-6.7, -.4, 4.5, 6.0, .82, 1.0, hexc('#38424A')); B(-6.7, -.4, 4.36, 4.5, .78, 1.1, WHITE); B(-6.7, -.4, 6.0, 6.14, .78, 1.1, WHITE)
        for a in (-6.2, -3.5, -.8):
            for b in (4.6, 5.9): B(a - .08, a + .08, b - .08, b + .08, 0, .8, STEEL, 0)
        B(-4.4, -3.6, 4.2, 6.3, 1.9, 2.5, WHITE, .08)      # 크기·빛깔을 재는 문
        for b in (4.2, 6.1): B(-4.2, -3.8, b, b + .2, 0, 1.95, WHITE)
        lamp(i, x - 4.3, x - 3.7, y + 4.55, y + 5.95, 1.86, 1.9, '#9FF7FF')
        for a, b, n in ((-5.9, -5.7, 3), (-4.2, -5.9, 2), (-6.0, -4.3, 1)):
            for k in range(n): add(cut(box(x + a - .75, x + a + .75, y + b - .55, y + b + .55, k * .74, k * .74 + .70), box(x + a - .66, x + a + .66, y + b - .46, y + b + .46, k * .74 + .08, k * .74 + 1)), WOOD)
    elif i == 4:      # 비닐하우스 과수원: 딸기 두둑, 사과나무, 흰 활대
        add(shell(i, roof=[box(x - 5.6, x + 5.6, y - 1.2, y + 6.6, H - .5, H + 1.5)]), W, floor=F)
        for k, (b, w) in enumerate(((2.5, .62), (4.1, .62), (-6.1, .7))):
            B(-6.6, 6.6, b - w, b + w, 0, .42, WHITE, .05); B(-6.5, 6.5, b - w + .1, b + w - .1, .3, .46, SOIL, .04)
            for m in range(17): plant('berry' if k != 1 else 'lettuce', i, x - 6.1 + m * .76, y + b + (.22 if m % 2 else -.22), .44, 1.15 if k != 1 else 1.0, m % 4 == 1)
        B(-6.9, 6.9, 5.2, 6.9, 0, .3, SOIL, .05)
        for k, a in enumerate((-5.2, -1.75, 1.75, 5.2)): plant('tree', i, x + a, y + 6.0, .25, 1.18)
        for a in (-6.4, -3.2, 0, 3.2, 6.4):      # 활대
            pt = [(1.7, 0), (1.7, 2.4)] + [(3.35 - 1.65 * math.cos(q), 2.4 + 1.5 * math.sin(q)) for q in np.linspace(.2, math.pi - .2, 11)] + [(5.0, 2.4), (5.0, 0)]
            for (b0, z0), (b1, z1) in zip(pt, pt[1:]):
                L = math.hypot(b1 - b0, z1 - z0); o = cyl(0, 0, -L / 2, L / 2, .05, 10); o.data.transform(Matrix.Translation((x + a, y + (b0 + b1) / 2, (z0 + z1) / 2)) @ Vector((0, b1 - b0, z1 - z0)).to_track_quat('Z', 'Y').to_matrix().to_4x4()); add(o, WHITE, 0)
        B(-6.4, 6.4, 3.31, 3.39, 3.86, 3.94, WHITE, 0)
    elif i == 5:      # 관제실: 새싹이 자라는 대, 벽의 화면
        dots = [cyl(x + a * 2.3 + (.5 if b % 2 else 0), y + b * 2.3, H - .5, H + 1.5, .30 + .20 * ((a * 7 + b * 5) % 3), 24) for a in range(-2, 3) for b in range(-2, 3) if (a + 1.5) ** 2 + (b - 1.5) ** 2 > 4.4]
        add(shell(i, roof=[cyl(x - 3.3, y + 3.3, H - .5, H + 1.5, 3.3)] + dots), W, floor=F)
        for k in range(4): add(cyl(x - 2.8, y + 2.8, k * .36, (k + 1) * .36, 3.2 - k * .62), mix(F, WHITE, .22 * k))
        add(cyl(x - 2.8, y + 2.8, 1.44, 1.62, 1.05), SOIL); plant('sprout', i, x - 2.8, y + 2.8, 1.60, 1.25, 0, .5)
        for b0, b1, z0, z1 in ((-6.3, -2.6, 1.5, 4.6), (-2.2, -.2, 1.5, 2.9), (-2.2, -.2, 3.2, 4.6)): B(-7, -6.84, b0, b1, z0, z1, hexc('#2A1466'), .04)
        B(-6.6, -5.5, -6.0, -.6, .85, 1.0, WHITE); B(-6.4, -5.7, -5.6, -5.4, 0, .85, WHITE, 0); B(-6.4, -5.7, -1.2, -1.0, 0, .85, WHITE, 0)
        for k in range(4): B(1.9 + k * 1.15, 2.75 + k * 1.15, -6.9, -6.1, 0, .7, WHITE, .06); plant('berry' if k % 2 else 'lettuce', i, x + 2.32 + k * 1.15, y - 6.5, .66, 1.1)
    return join(parts, f'room{i}')


def ground():
    o = box(-60, 92, -52, 68, -1.6, -1.4); paint(o, hexc('#4FA83C')); o.name = 'room6'
    for a, b in ((-15, -6), (-17, 3), (-14.5, 13), (-18, 22), (-6, -15), (4, -17.5), (15, -15), (27, -17), (38, -14), (47, -4), (45.5, 8), (48, 20), (-22, -12), (-25, 8)): plant('tree', 6, a, b, -1.4, 1.5 * rnd.uniform(.85, 1.25))
    return o


rooms = [room(i) for i in range(6)] + [ground()]
mesh = {}
for k, f in KINDS.items():
    m = f(); np.savez(f'{OUT}/kind_{k}.npz', **m); me = bpy.data.meshes.new(k); me.from_pydata([tuple(map(float, p)) for p in m['p']], [], [tuple(map(int, t)) for t in m['t']]); at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([m['c'], np.ones((len(m['c']), 1))]).astype('f4').ravel()); mesh[k] = me
others = []
for k, i, x, y, z, a, s, _ in INST: o = bpy.data.objects.new('p', mesh[k]); o.location = (x, y, z); o.rotation_euler = (0, 0, a); o.scale = (s, s, s); sc.collection.objects.link(o); others.append(o)
lamps = [(box(*q[1:7]), hexc(q[7]), 4.2 if q[0] == 2 else 4.) for q in LAMP]
if MODE == 'plants':
    SUN = -Vector((.42, -.36, -.86)); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for o in others: o.hide_set(True)
    dg.update()
    for q in INST:      # 해가 드는 자리인가(아래쪽·위쪽)
        h = dict(tomato=4., tree=3.4, sprout=2.).get(q[0], .35) * q[6]; q.append([0 if sc.ray_cast(dg, Vector((q[2], q[3], q[4] + h * t)), SUN)[0] else 1 for t in (.25, .95)])
    json.dump({'inst': INST, 'lamp': LAMP}, open(f'{OUT}/farm.json', 'w')); print('심음', len(INST), {k: sum(q[0] == k for q in INST) for k in KINDS}, '햇볕', [sum(q[8][1] for q in INST if q[1] == i) for i in range(7)])
else:
    seat = lambda i, p, t, f=50: ((CELL[i][0] + p[0], CELL[i][1] + p[1], p[2]), (CELL[i][0] + t[0], CELL[i][1] + t[1], t[2]), 80)
    finish(rooms, OUT, MODE, sys.argv[3:], [seat(0, (-5.4, 1.9, 2.3), (5, -2.2, 2.5)), seat(1, (-5.9, 1.7, 2.5), (4.6, -2.5, 2.2)), seat(2, (-3.4, -5.2, 2.2), (2.6, 2.5, 3)), seat(3, (6, -3, 2.6), (-1.7, 1.4, 2.2)), seat(4, (6.3, -2.6, 2.2), (-3.7, 2, 3)), seat(5, (3.6, 5.8, 2.4), (-3, -2.4, 2.4)), ((-15, -27, 33), (14, 6.5, 0), 62)], others, lamps)
