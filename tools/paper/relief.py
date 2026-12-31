"""종이 조형(paper): 블렌더로 색종이를 겹겹이 오려 세운 풍경을 짓고, 종이 사이에 지는 부드러운 그늘과 서로 물드는 색을 경로 추적으로 계산해 그림(라이트맵)으로 굽는다.
   python relief.py 작업폴더 [preview | bake<표본 수>]      (pip install bpy 가 된 파이썬)
   나옴: paper.npz (모양·색·펼친 자리) · light.f32 · pos.f32 · nor.f32 (잡티 지우기용, tools/stage/air.cpp denoise 가 읽는다)
   좌표: x 좌우(카메라가 옆으로 가는 쪽), y 깊이(종이가 겹치는 쪽, 0 이 맨 뒤 바탕 종이), z 위. 들판(x 0~28) → 마을(28~56) → 바다(56~84)"""
import math
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector

OUT, MODE = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'preview'
X0, X1, Z0, Z1, GAP, THICK = -16., 84., -3., 12.5, .5, .05      # 종이 한 겹 사이 0.5
TEX, R = 20., 2048                                               # 빛 그림: 1 에 20점
hexc = lambda h: tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5))
PAL = dict(back='#F3EBDD', far='#BFD9E6', lav='#DDD6EA', sage='#D3E3C6', peach='#F7D6BC', green='#BAD3AB', front='#E9F0DB', sun='#F6DA8C', cloud='#FFFFFF', tree='#A6C79C', tree2='#C5DDB4',
           wall='#FFFDF7', roof='#F4AE98', roof2='#F1C27D', sea='#B4DADD', sea2='#CDE8E6', sail='#FFFFFF', hull='#F4AE98')
rnd = np.random.default_rng(11)


def ridge(base, amp, freqs, sharp=0.):
    ph = rnd.uniform(0, 6.28, len(freqs)); w = np.array([1 / (1 + k) for k in range(len(freqs))]); w /= w.sum()

    def f(x):
        s = sum(wk * np.sin(x * fk + pk) for wk, fk, pk in zip(w, freqs, ph)); p = 1 - np.abs(np.sin(x * freqs[0] * .5 + ph[0])) * 2      # 뾰족한 봉우리
        return base + amp * (s * (1 - sharp) + p * sharp)
    return f


def act(x, a, b, w=5.): return 1 / (1 + np.exp(-(x - a) / w * 4)) * (1 / (1 + np.exp((x - b) / w * 4)))      # a~b 사이에서만 1


def strip(f, x0=X0, x1=X1, step=.1):
    x = np.arange(x0, x1 + step / 2, step); return [(x0, Z0)] + list(zip(x, f(x))) + [(x1, Z0)]


def disc(cx, cz, r, n=64, sx=1., bump=0., k=5, ph=0.):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); rr = r * (1 + bump * np.cos(a * k + ph)); return list(zip(cx + rr * np.cos(a) * sx, cz + rr * np.sin(a)))


PIECES = []      # (깊이 겹, 색, 꼭짓점)   겹 0 이 바탕, 클수록 앞
add = lambda lv, col, pts: PIECES.append((lv, hexc(PAL[col]), [(float(x), float(z)) for x, z in pts]))
add(0, 'back', [(X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1)])
F = [ridge(6.3, 1.7, (.21, .47, .9), .6), ridge(5.0, 1.3, (.17, .39, .8)), ridge(4.0, 1.1, (.14, .33, .71)), ridge(3.0, .9, (.19, .43, .95)), ridge(2.0, .7, (.16, .37, .83)), ridge(1.05, .42, (.23, .51, 1.1))]
far = lambda x: F[0](x) + 1.6 * act(x, 60, 90, 8) - 1.2 * act(x, 26, 54, 8)
sea = lambda b, ph: (lambda x: b + .22 * np.abs(np.sin(x * 1.5 + ph)))
tops = [far, F[1], F[2], F[3], lambda x: F[4](x) * (1 - act(x, 57, 99, 3)) + sea(2.0, .4)(x) * act(x, 57, 99, 3), lambda x: F[5](x) * (1 - act(x, 55, 99, 3)) + sea(1.1, 1.9)(x) * act(x, 55, 99, 3)]
for k, (f, col) in enumerate(zip(tops, ('far', 'lav', 'sage', 'peach', 'green', 'front'))): add(k + 1, col, strip(f))
for x0, col, f in ((57, 'sea', tops[4]), (55, 'sea2', tops[5])):      # 바다 구간은 같은 겹 위에 물빛 종이를 한 장 더
    lv = 5 if col == 'sea' else 6; add(lv + .3, col, strip(lambda x: f(x) - .02 + 0 * x, x0 + 3, X1))
add(.5, 'sun', disc(71, 9.6, 1.6))
for cx, cz, r in ((3, 10.4, .8), (17, 11.0, .6), (30, 10.6, .9), (44, 11.1, .65), (58, 10.7, .75), (79, 11.0, .7)): add(.6, 'cloud', disc(cx, cz, r, 72, 2.1, .13, 6, cx))
for i, x in enumerate(np.arange(.5, 27, 2.3)):      # 들판의 나무
    lv = 4 if i % 2 else 5; z = float(tops[lv - 1](np.array([x]))[0]); h = 1.1 + (i * 7 % 5) * .16; add(lv + .15, 'tree', [(x - .07, z - .3), (x + .07, z - .3), (x + .07, z + h), (x - .07, z + h)]); add(lv + .3, 'tree2' if i % 3 else 'tree', disc(x, z + h + .25, .55 + (i % 3) * .1, 40, .82))
for i, x in enumerate(np.arange(30, 54, 3.1)):      # 마을의 집
    lv = 4 if i % 2 else 5; z = float(tops[lv - 1](np.array([x]))[0]) - .25; w = .9 + (i % 3) * .2; h = .9 + (i * 5 % 4) * .22
    add(lv + .15, 'wall', [(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h), (x - w / 2, z + h)]); add(lv + .3, 'roof' if i % 2 else 'roof2', [(x - w / 2 - .18, z + h - .02), (x + w / 2 + .18, z + h - .02), (x, z + h + .62)])
for x, s in ((63, 1.), (74.5, .75)):      # 바다의 돛단배
    z = 2.25; add(5.6, 'hull', [(x - .8 * s, z + .3 * s), (x + .8 * s, z + .3 * s), (x + .5 * s, z - .1 * s), (x - .5 * s, z - .1 * s)]); add(5.75, 'sail', [(x - .05 * s, z + .4 * s), (x + .75 * s, z + .4 * s), (x - .05 * s, z + 1.9 * s)])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
# 펼친 자리: 조각마다 가로세로 그대로, 줄 맞춰 채움
order = sorted(range(len(PIECES)), key=lambda i: -(max(p[1] for p in PIECES[i][2]) - min(p[1] for p in PIECES[i][2]))); place = {}; cx = 8; cy = rowh = 0; PAD = 5      # 왼쪽 8점은 비워 둠(옆면·뒷면 자리)
for i in order:
    xs = [p[0] for p in PIECES[i][2]]; zs = [p[1] for p in PIECES[i][2]]; w = (max(xs) - min(xs)) * TEX + PAD; h = (max(zs) - min(zs)) * TEX + PAD
    if cx + w > R: cx = 8; cy += rowh; rowh = 0
    place[i] = (cx + PAD / 2 - min(xs) * TEX, cy + PAD / 2 - min(zs) * TEX); cx += w; rowh = max(rowh, h)
assert cy + rowh <= R, cy + rowh
objs = []
for i, (lv, col, pts) in enumerate(PIECES):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('uv'); y = -lv * GAP; vs = [bm.verts.new((x, y, z)) for x, z in pts]; f = bm.faces.new(vs); bm.normal_update()
    if f.normal.y > 0: f.normal_flip()
    ox, oy = place[i]
    for l in f.loops: l[uvl].uv = ((l.vert.co.x * TEX + ox) / R, (l.vert.co.z * TEX + oy) / R)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); me = bpy.data.meshes.new('p'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('p', me); sc.collection.objects.link(o)
    if lv: m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = THICK; m.offset = -1; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name)
    for p in o.data.polygons:      # 옆면·뒷면은 앞면과 같은 자리에 구워지면 앞면이 어두워진다 → 구석 한 점으로 모음
        if p.normal.y > -.5:
            for li in p.loop_indices: o.data.uv_layers.active.data[li].uv = (3.5 / R, 3.5 / R)
    at = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); edge = tuple(c * .45 + .55 for c in col)
    for p in o.data.polygons:
        for li in p.loop_indices: at.data[li].color = (*(col if p.normal.y < -.5 else edge), 1)
    objs.append(o)
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); paper = bpy.context.view_layer.objects.active

mat = bpy.data.materials.new('m'); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
co = nt.nodes.new('ShaderNodeVertexColor'); co.layer_name = 'Col'; bs = nt.nodes.new('ShaderNodeBsdfDiffuse'); ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(co.outputs[0], bs.inputs[0]); nt.links.new(bs.outputs[0], ou.inputs[0]); tx = nt.nodes.new('ShaderNodeTexImage')
paper.data.materials.clear(); paper.data.materials.append(mat)
sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 1.9; sun.angle = .42; sun.color = (1, .97, .9); so = bpy.data.objects.new('s', sun); so.rotation_euler = Vector((.52, .72, -.46)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(so)      # 왼쪽 위 앞에서: 그늘이 오른쪽 아래로
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .65
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.max_bounces = 6; cy.diffuse_bounces = 5; cy.use_fast_gi = False; sc.render.threads_mode = 'AUTO'

if MODE == 'preview':
    cam = bpy.data.cameras.new('c'); co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_; cy.samples = 48; cy.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.view_settings.view_transform = 'Standard'
    for k, (x, z, d) in enumerate([(8, 6.4, 18.7), (14, 4.6, 18.7), (42, 6.4, 18.7), (42, 4.6, 18.7), (70, 6.4, 18.7), (70, 4.6, 18.7)]):
        if sys.argv[3:] and str(k) not in sys.argv[3:]: continue
        co_.location = (x, -d, z); co_.rotation_euler = (math.pi / 2, 0, 0); cam.angle_y = math.radians(30); cam.sensor_fit = 'VERTICAL'; sc.render.filepath = f'{OUT}/pre{k}.png'; bpy.ops.render.render(write_still=True)
else:
    spp = int(MODE[4:] or 96); o = paper; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    for kind, n in (('light', spp), ('pos', 1), ('nor', 1)):
        im = bpy.data.images.new(kind, R, R, float_buffer=True, alpha=True); im.generated_color = (0, 0, 0, 0); tx.image = im; nt.nodes.active = tx; cy.samples = n
        a = dict(margin=0, use_clear=False)
        if kind == 'light': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, **a)
        elif kind == 'pos': bpy.ops.object.bake(type='POSITION', **a)
        else: bpy.ops.object.bake(type='NORMAL', normal_space='OBJECT', **a)
        v = np.empty(R * R * 4, 'f4'); im.pixels.foreach_get(v); v.tofile(f'{OUT}/{kind}.f32'); print('구움', kind, flush=True)
    me = o.data; me.calc_loop_triangles(); L = len(me.loops); co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); vi = np.empty(L, 'i4'); me.loops.foreach_get('vertex_index', vi)
    no = np.empty(L * 3, 'f4'); me.corner_normals.foreach_get('vector', no); uv = np.empty(L * 2, 'f4'); me.uv_layers.active.data.foreach_get('uv', uv); c = np.empty(L * 4, 'f4'); me.color_attributes['Col'].data.foreach_get('color', c); tr = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', tr)
    np.savez(f'{OUT}/paper.npz', p=co.reshape(-1, 3)[vi], n=no.reshape(-1, 3), uv=uv.reshape(-1, 2), c=c.reshape(-1, 4)[:, :3], t=tr); print('끝', L, len(tr) // 3, flush=True)
