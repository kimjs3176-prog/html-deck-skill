"""미니어처 도시(city): 블렌더로 손바닥만 한 도시를 짓는다. 큰길 하나를 따라 동네 여덟 곳(주택가·공원·상가·학교·업무 지구·아파트·공장·항구)이 이어진다.
   낮은 해가 만드는 건물 그림자와 벽끼리 물드는 색을 경로 추적으로 계산해 그림(라이트맵)으로 굽는다.
   python town.py 작업폴더 [preview | bake<표본 수>]      (pip install bpy 가 된 파이썬)
   나옴: town.npz (모양·색·펼친 자리) · light.f32 · pos.f32 · nor.f32 (잡티 지우기용, tools/stage/air.cpp denoise 가 읽는다)
   좌표: x 큰길이 가는 쪽(동네 k 는 x 12k ~ 12k+12), y 깊이(큰길이 0, 카메라는 -쪽 위에서 내려다본다), z 위"""
import math
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector

OUT, MODE = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'preview'
N, BLOCK, ROAD = 8, 12., 1.3      # 동네 수, 동네 하나의 길이, 큰길의 반폭
X0, X1, Y0, Y1 = -24., 120., -12., 16.
hexc = lambda h: tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5))
# 땅과 벽은 옅게, 지붕과 나무는 또렷하게
LOT, ROADC, WALK, GRASS, WATER, SAND = '#EDE8DC', '#C9CCD1', '#E2DED4', '#CFE3B8', '#BFE0EA', '#F0E6CC'
WALLS = ['#FBF7EF', '#F6EEDD', '#F3E4D3', '#EAF0F2', '#F7F1E4', '#EFEBE6']
ROOFS = ['#E0694A', '#D9893D', '#C9574C', '#5F8FB8', '#7BA66A', '#E2B13C', '#8C7BB8']
GLASS, TREE, TREE2, TRUNK, BRICK, STEEL = '#CFE4EC', '#7DB26B', '#A5CC84', '#B08A66', '#D99A78', '#D5D9DE'
rnd = np.random.default_rng(7)
bm = bmesh.new(); COL = bm.loops.layers.float_color.new('Col')


def face(pts, col):
    f = bm.faces.new([bm.verts.new(p) for p in pts]); c = (*hexc(col), 1)
    for l in f.loops: l[COL] = c
    return f


def box(x0, x1, y0, y1, z0, z1, col, top=None):      # 바닥 면은 만들지 않는다(보이지 않고 빛 그림 자리만 차지한다)
    face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top or col)
    face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], col); face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], col)
    face([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], col); face([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], col)


def gable(x0, x1, y0, y1, z, h, col, wall):      # 박공지붕: 용마루가 x 쪽으로
    ym = (y0 + y1) / 2; e = .12
    face([(x0 - e, y0 - e, z), (x1 + e, y0 - e, z), (x1 + e, ym, z + h), (x0 - e, ym, z + h)], col); face([(x1 + e, y1 + e, z), (x0 - e, y1 + e, z), (x0 - e, ym, z + h), (x1 + e, ym, z + h)], col)
    face([(x0, y1, z), (x0, y0, z), (x0, ym, z + h)], wall); face([(x1, y0, z), (x1, y1, z), (x1, ym, z + h)], wall)


def prism(cx, cy, z0, z1, r0, r1, col, n=8, top=True):      # 기둥·원뿔(굴뚝, 나무)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + .3
    for i in range(n):
        j = (i + 1) % n; p = [(cx + r0 * math.cos(a[i]), cy + r0 * math.sin(a[i]), z0), (cx + r0 * math.cos(a[j]), cy + r0 * math.sin(a[j]), z0)]
        if r1 > 1e-3: p += [(cx + r1 * math.cos(a[j]), cy + r1 * math.sin(a[j]), z1), (cx + r1 * math.cos(a[i]), cy + r1 * math.sin(a[i]), z1)]
        else: p += [(cx, cy, z1)]
        face(p, col)
    if top and r1 > 1e-3: face([(cx + r1 * math.cos(t), cy + r1 * math.sin(t), z1) for t in a], col)


def tree(x, y, s=1., kind=0):
    prism(x, y, 0, .5 * s, .07 * s, .06 * s, TRUNK, 5, False)
    if kind: prism(x, y, .4 * s, 1.7 * s, .5 * s, 0, TREE, 7)
    else: prism(x, y, .45 * s, .95 * s, .34 * s, .56 * s, TREE2, 7, False); prism(x, y, .95 * s, 1.5 * s, .56 * s, .2 * s, TREE2, 7)


def tower(x0, x1, y0, y1, h, wall, band=GLASS):      # 층마다 유리 띠를 두른 건물
    n = max(1, int(h / .9)); dz = h / n
    for k in range(n): box(x0, x1, y0, y1, k * dz, k * dz + dz * .42, wall); box(x0 + .05, x1 - .05, y0 + .05, y1 - .05, k * dz + dz * .42, (k + 1) * dz, band)
    box(x0, x1, y0, y1, h, h + .16, wall)


# ---------- 땅: 4×4 타일(빛 그림에서 그림자가 또렷하게) ----------
def ground(x, y):
    if abs(y) < ROAD: return ROADC
    if abs(y) < ROAD + .7: return WALK
    k = int(math.floor(x / BLOCK)); u = x - k * BLOCK
    if 0 <= k < N and (u < .8 or u > BLOCK - .8): return ROADC if abs(y) < 12 else LOT      # 동네 사이 골목
    if k == 1 and y > 2.4: return GRASS
    if k == 3 and y > 6.2: return GRASS
    if k == 7 and y > 3.2: return WATER
    if k == 7 and y > 2.4: return SAND
    return LOT


T = 1.
for x in np.arange(X0, X1, T):
    for y in np.arange(Y0, Y1, T): face([(x, y, 0), (x + T, y, 0), (x + T, y + T, 0), (x, y + T, 0)], ground(x + T / 2, y + T / 2))

# ---------- 동네 ----------
pick = lambda a: a[int(rnd.integers(len(a)))]
for k in range(N):
    a = k * BLOCK + 1.1; b = (k + 1) * BLOCK - 1.1      # 골목 사이의 터
    # 큰길 앞쪽(카메라 쪽)은 어느 동네나 낮은 집·가로수: 뒤를 가리지 않게
    x = a
    while x < b - 1.2:
        w = float(rnd.uniform(1.3, 2.0)); d = float(rnd.uniform(1.6, 2.4)); h = float(rnd.uniform(.7, 1.15)); y1 = -ROAD - 1.1; wall = pick(WALLS)
        if rnd.random() < .22: tree(x + w / 2, y1 - 1., float(rnd.uniform(.8, 1.1)), int(rnd.integers(2)))
        else: box(x, x + w, y1 - d, y1, 0, h, wall); gable(x, x + w, y1 - d, y1, h, .55, pick(ROOFS), wall)
        x += w + float(rnd.uniform(.35, .8))
    for x in np.arange(a + .6, b, 2.4): tree(float(x), ROAD + .38, .62, 1); tree(float(x) + 1.2, -ROAD - .38, .62, 1)      # 가로수
    y0 = ROAD + 1.2
    if k == 0:      # 주택가: 박공지붕 집 세 줄
        for r in range(3):
            x = a
            while x < b - 1.4:
                w = float(rnd.uniform(1.5, 2.2)); d = 2.0; h = float(rnd.uniform(.9, 1.5)); yy = y0 + r * 3.1; wall = pick(WALLS); box(x, x + w, yy, yy + d, 0, h, wall); gable(x, x + w, yy, yy + d, h, .7, pick(ROOFS), wall)
                if rnd.random() < .5: tree(x + w + .3, yy + 1., .8, 0)
                x += w + float(rnd.uniform(.6, 1.1))
    elif k == 1:      # 공원: 나무와 연못, 정자
        for _ in range(46):
            x, y = float(rnd.uniform(a, b)), float(rnd.uniform(y0 + 1.4, 12.5))
            if (x - (a + b) / 2) ** 2 / 9 + (y - 7) ** 2 / 4 > 1.25: tree(x, y, float(rnd.uniform(.8, 1.5)), int(rnd.integers(2)))
        prism((a + b) / 2, 7, 0, .04, 2.6, 2.6, WATER, 28); box((a + b) / 2 - 3.9, (a + b) / 2 - 2.9, 9.4, 10.4, 0, .7, WALLS[0]); prism((a + b) / 2 - 3.4, 9.9, .7, 1.4, .95, 0, ROOFS[0], 4)
    elif k == 2:      # 상가: 차양을 단 가게와 중간 높이 건물
        x = a
        while x < b - 1.6:
            w = float(rnd.uniform(1.7, 2.6)); h = float(rnd.uniform(1.6, 3.0)); wall = pick(WALLS); box(x, x + w, y0, y0 + 2.6, 0, h, wall); box(x + .1, x + w - .1, y0 - .5, y0, .85, .95, pick(ROOFS)); box(x + .2, x + w - .2, y0 - .03, y0, .15, .8, GLASS); x += w + .25
        for r in range(2):
            x = a
            while x < b - 2: w = float(rnd.uniform(2, 3.2)); tower(x, x + w, y0 + 3.8 + r * 3.6, y0 + 6.4 + r * 3.6, float(rnd.uniform(2.2, 4.2)), pick(WALLS)); x += w + .6
    elif k == 3:      # 학교: 긴 건물과 운동장
        box(a + .6, b - .6, y0 + .4, y0 + 2.6, 0, 2.2, WALLS[0]); box(a + .6, a + 2.6, y0 + 2.6, y0 + 4.4, 0, 2.2, WALLS[0]); box(a + .5, b - .5, y0 + .3, y0 + 2.7, 2.2, 2.36, ROOFS[3]); box(a + .5, a + 2.7, y0 + 2.7, y0 + 4.5, 2.2, 2.36, ROOFS[3])
        for x in np.arange(a + 1, b - .8, .9): box(float(x), float(x) + .5, y0 + .37, y0 + .4, .5, 1.9, GLASS)
        prism((a + b) / 2 + 1, 9.5, 0, .03, 2.2, 2.2, SAND, 28)
        for x in np.arange(a + .8, b, 1.5): tree(float(x), 12.6, 1.1, 1)
    elif k == 4:      # 업무 지구: 높은 건물
        for r in range(3):
            x = a
            while x < b - 2:
                w = float(rnd.uniform(1.9, 2.9)); h = float(rnd.uniform(3.2, 6.4)) + (2.2 if r == 1 else 0); tower(x, x + w, y0 + .2 + r * 3.5, y0 + 2.8 + r * 3.5, h, pick(WALLS[3:] + WALLS[:1]))
                if rnd.random() < .4: box(x + .5, x + w - .5, y0 + .9 + r * 3.5, y0 + 2.1 + r * 3.5, h + .16, h + .6, STEEL)
                x += w + .7
    elif k == 5:      # 아파트: 나란한 판 모양 건물과 사이 나무
        for i, x in enumerate(np.arange(a + .3, b - 2, 3.3)):
            for r in range(2): tower(float(x), float(x) + 2.2, y0 + .6 + r * 5.2, y0 + 4.6 + r * 5.2, 4.2 + (i + r) % 3 * .9, WALLS[(i + r) % 3], WALLS[5]); box(float(x) + .8, float(x) + 1.4, y0 + .3 + r * 5.2, y0 + .6 + r * 5.2, 0, 4.7 + (i + r) % 3 * .9, pick(ROOFS))      # 앞으로 나온 계단실
            for y in (y0 + 5., y0 + 10.2): tree(float(x) + 2.75, y - 2, .9, 0)
    elif k == 6:      # 공장: 톱니 지붕과 굴뚝, 둥근 저장 탱크
        for r in range(2):
            yy = y0 + .5 + r * 5.2; box(a + .4, b - 3.4, yy, yy + 4., 0, 1.7, BRICK)
            for x in np.arange(a + .4, b - 4.6, 1.5): face([(x, yy, 1.7), (x + 1.5, yy, 1.7), (x + 1.5, yy + 4, 1.7), (x, yy + 4, 1.7)], BRICK); face([(x, yy, 1.7), (x + 1.5, yy, 1.7), (x, yy, 2.4)], BRICK); face([(x + 1.5, yy + 4, 1.7), (x, yy + 4, 1.7), (x, yy + 4, 2.4)], BRICK); face([(x + 1.5, yy, 1.7), (x + 1.5, yy + 4, 1.7), (x, yy + 4, 2.4), (x, yy, 2.4)], STEEL); face([(x, yy + 4, 1.7), (x, yy, 1.7), (x, yy, 2.4), (x, yy + 4, 2.4)], GLASS)
        prism(b - 1.9, y0 + 1.6, 0, 4.6, .34, .26, BRICK, 10); prism(b - 1.9, y0 + 3.2, 0, 3.6, .3, .24, BRICK, 10)
        for y in (7.6, 10.2): prism(b - 1.8, y, 0, 1.5, 1.05, 1.05, STEEL, 16); prism(b - 1.8, y, 1.5, 1.8, 1.05, .3, STEEL, 16)
    else:      # 항구: 물, 부두, 창고, 배
        box(a, b, y0 + .2, y0 + .9, 0, .12, WALK)
        for i, x in enumerate(np.arange(a + .5, b - 2.2, 3.2)): w = 2.4; box(float(x), float(x) + w, y0 - .1, y0 + 1.2, 0, 1.2, WALLS[i % 3]); gable(float(x), float(x) + w, y0 - .1, y0 + 1.2, 1.2, .5, ROOFS[(i + 3) % 7], WALLS[i % 3])
        for x in (a + 2.5, a + 7.3): box(x, x + .5, y0 + .9, y0 + 4.4, 0, .1, TRUNK)
        for i, (x, y, s) in enumerate(((a + 1.2, 5.6, 1.), (a + 4.6, 7.8, 1.3), (a + 8.6, 5.2, .9), (a + 6.2, 11., 1.1))):
            box(x, x + 1.6 * s, y, y + .6 * s, 0, .3 * s, WALLS[0], ROOFS[i % 7]); box(x + .5 * s, x + 1.1 * s, y + .12 * s, y + .48 * s, .3 * s, .62 * s, ROOFS[(i + 2) % 7])
        prism(b - 1., 12.5, 0, .5, .9, .9, SAND, 16); prism(b - 1., 12.5, .5, 2.6, .36, .26, WALLS[0], 12); prism(b - 1., 12.5, 2.6, 3., .36, 0, ROOFS[0], 12)      # 등대
# 도시 바깥 양 끝: 나무 숲으로 마무리
for _ in range(160):
    x = float(rnd.choice([rnd.uniform(X0 + 1, -1.2), rnd.uniform(N * BLOCK + 1.2, X1 - 1)])); y = float(rnd.uniform(Y0 + 1, Y1 - 1))
    if abs(y) > ROAD + 1.2: tree(x, y, float(rnd.uniform(.8, 1.6)), int(rnd.integers(2)))
bm.normal_update()

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
me = bpy.data.meshes.new('town'); bm.to_mesh(me); bm.free(); town = bpy.data.objects.new('town', me); sc.collection.objects.link(town)
mat = bpy.data.materials.new('m'); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
co = nt.nodes.new('ShaderNodeVertexColor'); co.layer_name = 'Col'; bs = nt.nodes.new('ShaderNodeBsdfDiffuse'); ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(co.outputs[0], bs.inputs[0]); nt.links.new(bs.outputs[0], ou.inputs[0]); tx = nt.nodes.new('ShaderNodeTexImage')
town.data.materials.append(mat)
sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 2.4; sun.angle = .08; sun.color = (1, .95, .86); so = bpy.data.objects.new('s', sun); so.rotation_euler = Vector((.62, .34, -.58)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(so)      # 왼쪽 앞 위의 낮은 해: 그림자가 오른쪽 뒤로 길게
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.78, .88, 1, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .7
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.max_bounces = 6; cy.diffuse_bounces = 4; cy.use_fast_gi = False; sc.render.threads_mode = 'AUTO'

if MODE == 'preview':
    cam = bpy.data.cameras.new('c'); co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_; cy.samples = 32; cy.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.view_settings.view_transform = 'Standard'
    for k, (x, h, d) in enumerate([(6, 14, 21), (30, 14, 21), (54, 14, 21), (78, 14, 21), (90, 14, 21)]):
        if sys.argv[3:] and str(k) not in sys.argv[3:]: continue
        co_.location = (x, -d, h); co_.rotation_euler = (Vector((x, 4, .5)) - Vector((x, -d, h))).to_track_quat('-Z', 'Y').to_euler(); cam.angle_y = math.radians(30); cam.sensor_fit = 'VERTICAL'; sc.render.filepath = f'{OUT}/pre{k}.png'; bpy.ops.render.render(write_still=True)
else:
    spp, R = int(MODE[4:] or 96), 2048
    o = town; o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.uv_layers.new(name='uv')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.lightmap_pack(PREF_CONTEXT='ALL_FACES', PREF_PACK_IN_ONE=True, PREF_NEW_UVLAYER=False, PREF_BOX_DIV=24, PREF_MARGIN_DIV=.25); bpy.ops.object.mode_set(mode='OBJECT')
    for kind, n in (('light', spp), ('pos', 1), ('nor', 1)):
        im = bpy.data.images.new(kind, R, R, float_buffer=True, alpha=True); im.generated_color = (0, 0, 0, 0); tx.image = im; nt.nodes.active = tx; cy.samples = n
        a = dict(margin=0, use_clear=False)
        if kind == 'light': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, **a)
        elif kind == 'pos': bpy.ops.object.bake(type='POSITION', **a)
        else: bpy.ops.object.bake(type='NORMAL', normal_space='OBJECT', **a)
        v = np.empty(R * R * 4, 'f4'); im.pixels.foreach_get(v); v.tofile(f'{OUT}/{kind}.f32'); print('구움', kind, flush=True)
    me = o.data; me.calc_loop_triangles(); L = len(me.loops); co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); vi = np.empty(L, 'i4'); me.loops.foreach_get('vertex_index', vi)
    no = np.empty(L * 3, 'f4'); me.corner_normals.foreach_get('vector', no); uv = np.empty(L * 2, 'f4'); me.uv_layers.active.data.foreach_get('uv', uv); c = np.empty(L * 4, 'f4'); me.color_attributes['Col'].data.foreach_get('color', c); tr = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', tr)
    np.savez(f'{OUT}/town.npz', p=co.reshape(-1, 3)[vi], n=no.reshape(-1, 3), uv=uv.reshape(-1, 2), c=c.reshape(-1, 4)[:, :3], t=tr); print('끝', L, len(tr) // 3, flush=True)
