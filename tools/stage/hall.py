"""3D 무대(stage): 블렌더로 어두운 전시 홀을 짓고, 세 가지 색 빛이 벽·바닥·기둥에 번지는 모습을 경로 추적으로 계산해 그림(라이트맵)으로 굽는다.
   python hall.py 작업폴더 [preview | bake<표본 수>]      (pip install bpy 가 된 파이썬)
   나옴: map.txt (C++ 와 three.js 가 같이 쓰는 지도) · hall.npz (모양·색·펼친 자리) · light.f32 · pos.f32 · nor.f32 (잡티 지우기용)
   좌표: x 좌우, y 홀의 깊이(카메라가 가는 쪽), z 위"""
import math
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

OUT, MODE = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'preview'
# ---------- 지도: 세 도구가 이 표 하나를 쓴다 ----------
X0, X1, Y0, Y1, H = -14., 14., -10., 112., 12.
COLS = [(8.6, y, .55) for y in range(8, 33, 4)]                                                    # 빛 창 앞의 네모 기둥 (x, y, 반폭)
RING = [(-3 + 8.2 * math.cos(a), 58 + 8.2 * math.sin(a), .32) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)]      # 둥근 단을 두른 가는 기둥 (x, y, 반지름)
DAIS = [(-3, 58, 5.4 - k * 1.1, .34 * (k + 1)) for k in range(3)]                                     # 둥근 단 (x, y, 반지름, 높이)
BALL = (-3, 58, 1.02 + 1.5, 1.5)                                                                     # 단 위의 공 (x, y, z, 반지름)
STEP = [(92 + k * 1.5, .36 * (k + 1)) for k in range(8)]                                             # 끝의 계단 (시작 y, 높이)
hexc = lambda h: tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5))
# 빛: 이름, 가운데 (x y z), 바라보는 쪽, 너비·높이, 색, 세기, 모양
LIGHTS = [
    ('lime', (X1 - .12, 20, 5.6), (-1, 0, 0), (26, 7.4), hexc('#C8FF3D'), 3.2, 'RECTANGLE'),
    ('cyan', (-3, 58, H - .1), (0, 0, -1), (7.6, 7.6), hexc('#3DE0FF'), 15., 'ELLIPSE'),
    ('violet', (0, Y1 - .12, 6.6), (0, -1, 0), (9, 8.4), hexc('#7B61FF'), 22., 'RECTANGLE'),
    ('pink', (X1 - .12, 84, 5), (-1, 0, 0), (.9, 8), hexc('#FF4D8D'), 30., 'RECTANGLE'),
    ('pink2', (X0 + .12, 84, 5), (1, 0, 0), (.9, 8), hexc('#FF4D8D'), 30., 'RECTANGLE'),
]
WALL, FLOOR, ROOF, STONE = hexc('#5A6078'), hexc('#6E7692'), hexc('#343A50'), hexc('#8A90A8')

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def obj(bm, name='o'):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


def box(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.transform(bm, matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)), verts=bm.verts); return obj(bm)


def cyl(x, y, z0, z1, r, seg=48):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=z1 - z0); bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, (z0 + z1) / 2)), verts=bm.verts); return obj(bm)


def ball(x, y, z, r):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=r); bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, z)), verts=bm.verts)
    for f in bm.faces: f.smooth = True
    return obj(bm)


def cut(a, *bs):
    for b in bs:
        m = a.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = b; m.solver = 'EXACT'
        bpy.context.view_layer.objects.active = a; bpy.ops.object.modifier_apply(modifier=m.name); bpy.data.objects.remove(b)
    return a


def paint(o, col, rule=None):
    at = o.data.color_attributes.get('Col') or o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    for p in o.data.polygons:
        c = (rule(p.center, p.normal) if rule else None) or col
        for li in p.loop_indices: at.data[li].color = (*c, 1)
    return o


def bevel(o, w=.04):
    m = o.modifiers.new('v', 'BEVEL'); m.width = w; m.segments = 2; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(40); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name); return o


parts = []
shell = cut(box(X0 - 1, X1 + 1, Y0 - 1, Y1 + 1, -1, H + 1), box(X0, X1, Y0, Y1, 0, H))
parts.append(paint(shell, WALL, lambda c, n: FLOOR if n.z > .9 else ROOF if n.z < -.9 else None))
for x, y, r in COLS: parts.append(paint(bevel(box(x - r, x + r, y - r, y + r, 0, H)), STONE))
for x, y, r in RING: parts.append(paint(cyl(x, y, 0, H, r), STONE))
for x, y, r, h in DAIS: parts.append(paint(bevel(cyl(x, y, 0, h, r, 96)), STONE))
parts.append(paint(ball(*BALL), hexc('#C9CEDF')))
for y, h in STEP: parts.append(paint(bevel(box(-7, 7, y, Y1, 0, h)), STONE))
for s in (-1, 1): parts.append(paint(bevel(box(s * 7.5 - .5, s * 7.5 + .5, 91.4, Y1, 0, 4.2)), WALL))            # 계단 옆 낮은 벽
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); hall = bpy.context.view_layer.objects.active; hall.name = 'hall'

mat = bpy.data.materials.new('m'); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
co = nt.nodes.new('ShaderNodeVertexColor'); co.layer_name = 'Col'; bs = nt.nodes.new('ShaderNodeBsdfDiffuse'); ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(co.outputs[0], bs.inputs[0]); nt.links.new(bs.outputs[0], ou.inputs[0]); tx = nt.nodes.new('ShaderNodeTexImage')
hall.data.materials.clear(); hall.data.materials.append(mat)
for name, p, d, (w, h), c, e, shape in LIGHTS:
    L = bpy.data.lights.new(name, 'AREA'); L.shape = shape; L.size = w; L.size_y = h; L.color = c; L.energy = e * w * h * 6; o = bpy.data.objects.new(name, L); o.location = p
    up = 'Z' if abs(d[2]) < .5 else 'Y'; o.rotation_euler = Vector(d).to_track_quat('-Z', up).to_euler(); sc.collection.objects.link(o)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.05, .07, .16, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 0.
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.max_bounces = 8; cy.diffuse_bounces = 6; cy.use_fast_gi = False; sc.render.threads_mode = 'AUTO'

with open(f'{OUT}/map.txt', 'w') as f:      # 낱말 하나에 숫자 몇 개: C++ 가 그대로 읽는다
    f.write(f'hall {X0} {X1} {Y0} {Y1} {H}\n')
    for x, y, r in COLS: f.write(f'box {x - r} {x + r} {y - r} {y + r} 0 {H}\n')
    for x, y, r in RING: f.write(f'cyl {x} {y} {r} 0 {H}\n')
    for x, y, r, h in DAIS: f.write(f'cyl {x} {y} {r} 0 {h}\n')
    f.write('ball %g %g %g %g\n' % BALL)
    for y, h in STEP: f.write(f'box -7 7 {y} {Y1} 0 {h}\n')
    for s in (-1, 1): f.write(f'box {s * 7.5 - .5} {s * 7.5 + .5} 91.4 {Y1} 0 4.2\n')
    for name, p, d, (w, h), c, e, shape in LIGHTS: f.write('light %g %g %g  %g %g %g  %g %g  %.4f %.4f %.4f  %g %d\n' % (*p, *d, w, h, *c, e, shape == 'ELLIPSE'))

if MODE == 'preview':
    cam = bpy.data.cameras.new('c'); co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_; cy.samples = 48; cy.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 640, 360; sc.view_settings.view_transform = 'Standard'
    V = [((0, -8, 5), (0, 40, 4)), ((5, 2, 3.4), (-6, 22, 4)), ((-3, 34, 4), (6, 58, 3)), ((10, 46, 5), (0, 62, 3)), ((0, 74, 4.5), (0, 110, 6)), ((-9, 100, 9), (6, 60, 0))]
    for k, (p, t) in enumerate(V):
        if sys.argv[3:] and str(k) not in sys.argv[3:]: continue
        co_.location = p; co_.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.angle = math.radians(62); sc.render.filepath = f'{OUT}/pre{k}.png'; bpy.ops.render.render(write_still=True)
else:
    spp, R = int(MODE[4:] or 96), 2048
    o = hall; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.002, area_weight=0.); bpy.ops.object.mode_set(mode='OBJECT')
    for kind, n in (('light', spp), ('pos', 1), ('nor', 1)):
        im = bpy.data.images.new(kind, R, R, float_buffer=True, alpha=True); im.generated_color = (0, 0, 0, 0); tx.image = im; nt.nodes.active = tx; cy.samples = n
        a = dict(margin=0, use_clear=False)
        if kind == 'light': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, **a)
        elif kind == 'pos': bpy.ops.object.bake(type='POSITION', **a)
        else: bpy.ops.object.bake(type='NORMAL', normal_space='OBJECT', **a)
        v = np.empty(R * R * 4, 'f4'); im.pixels.foreach_get(v); v.tofile(f'{OUT}/{kind}.f32'); print('구움', kind, flush=True)
    me = o.data; me.calc_loop_triangles(); L = len(me.loops); co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); vi = np.empty(L, 'i4'); me.loops.foreach_get('vertex_index', vi)
    no = np.empty(L * 3, 'f4'); me.corner_normals.foreach_get('vector', no); uv = np.empty(L * 2, 'f4'); me.uv_layers.active.data.foreach_get('uv', uv); c = np.empty(L * 4, 'f4'); me.color_attributes['Col'].data.foreach_get('color', c); tr = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', tr)
    np.savez(f'{OUT}/hall.npz', p=co.reshape(-1, 3)[vi], n=no.reshape(-1, 3), uv=uv.reshape(-1, 2), c=c.reshape(-1, 4)[:, :3], t=tr); print('끝', L, len(tr) // 3, flush=True)
