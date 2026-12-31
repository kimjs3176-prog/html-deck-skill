"""색의 방(spaces): 블렌더로 방 여섯 개를 짓고, 벽과 바닥에 서로 번지는 빛을 경로 추적으로 계산해 그림(라이트맵)으로 굽는다.
   python rooms.py 작업폴더 [preview | bake 방번호 …]      (pip install bpy 가 된 파이썬)
   나옴: room{0-6}.npz (모양·색·펼친 자리) · light{0-6}.f32 · pos{0-6}.f32 · nor{0-6}.f32 (잡티 지우기용)"""
import math
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

OUT, MODE = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'preview'
CELL = [(0, 0), (16, 0), (32, 0), (32, 16), (16, 16), (0, 16)]
DOOR = [((8, 0), 'x'), ((24, 0), 'x'), ((32, 8), 'y'), ((24, 16), 'x'), ((8, 16), 'x'), ((0, 8), 'y')]      # 방 i → i+1
hexc = lambda h: tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5))
WALL = [hexc(c) for c in ('#F0412B', '#1A3CF5', '#EE1C8E', '#FFD800', '#0BB673', '#A62BFF')]
FLOOR = [hexc(c) for c in ('#F7705A', '#3E63FF', '#F2529F', '#FFE550', '#3BD79A', '#C066FF')]
POP = [hexc(c) for c in ('#FFC21A', '#19D3E6', '#FFB02E', '#FF5B3A', '#FFD23F', '#FF4FA0')]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def obj(bm, name='o'):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


def box(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.transform(bm, matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)), verts=bm.verts); return obj(bm)


def cyl(x, y, z0, z1, r, seg=64, r2=None, rot=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, (z0 + z1) / 2)) @ (rot or Matrix.Identity(4)), verts=bm.verts); return obj(bm)


def arch(cx, cy, axis, w, h, depth, z0=0.):
    """아치 모양 막대(문·벽감을 파낼 때). axis: 뚫는 방향"""
    pts = [(-w / 2, z0), (w / 2, z0)] + [(w / 2 * math.cos(a), z0 + h - w / 2 + w / 2 * math.sin(a)) for a in np.linspace(0, math.pi, 33)]
    bm = bmesh.new(); lo = [bm.verts.new((u, -depth / 2, v)) for u, v in pts]; hi = [bm.verts.new((u, depth / 2, v)) for u, v in pts]
    bm.faces.new(lo); bm.faces.new(hi[::-1])
    for i in range(len(pts)): j = (i + 1) % len(pts); bm.faces.new((lo[j], lo[i], hi[i], hi[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); m = Matrix.Translation((cx, cy, 0)) @ (Matrix.Rotation(math.pi / 2, 4, 'Z') if axis == 'x' else Matrix.Identity(4)); bmesh.ops.transform(bm, matrix=m, verts=bm.verts); return obj(bm)


def cut(a, *bs):
    for b in bs:
        m = a.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = b; m.solver = 'EXACT'
        bpy.context.view_layer.objects.active = a; bpy.ops.object.modifier_apply(modifier=m.name); bpy.data.objects.remove(b)
    return a


def paint(o, col, floor=None, rule=None):
    """면마다 색: 바닥은 floor, rule(가운데점, 방향) 이 색을 돌려주면 그 색"""
    at = o.data.color_attributes.get('Col') or o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    for p in o.data.polygons:
        c = col
        if floor and p.normal.z > .9 and p.center.z < .05: c = floor
        if rule: c = rule(p.center, p.normal) or c
        for li in p.loop_indices: at.data[li].color = (*c, 1)
    return o


def bevel(o, w=.035):
    m = o.modifiers.new('v', 'BEVEL'); m.width = w; m.segments = 2; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(40); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name); return o


H, T = 8., 1.
mix = lambda a, b, k: tuple(x * (1 - k) + y * k for x, y in zip(a, b))


def shell(i, extra=(), roof=None):
    x, y = CELL[i]; o = box(x - 8, x + 8, y - 8, y + 8, -1.4, H + .6); cut(o, box(x - 7, x + 7, y - 7, y + 7, 0, H))
    for k in (i, (i - 1) % 6): (dx, dy), ax = DOOR[k]; cut(o, arch(dx, dy, ax, 3.6, 5.6, 2.4 if ax else 0))
    return cut(o, *(roof or [cyl(x, y, H - .5, H + 1.5, 3.6)]), *extra)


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
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = f'room{i}'; return o


def ground():
    o = box(-60, 92, -52, 68, -1.6, -1.4); paint(o, hexc('#33228C')); o.name = 'room6'; return o


rooms = [room(i) for i in range(6)] + [ground()]
mat = bpy.data.materials.new('m'); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
co = nt.nodes.new('ShaderNodeVertexColor'); co.layer_name = 'Col'; bs = nt.nodes.new('ShaderNodeBsdfDiffuse'); ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(co.outputs[0], bs.inputs[0]); nt.links.new(bs.outputs[0], ou.inputs[0]); tx = nt.nodes.new('ShaderNodeTexImage')
for o in rooms: o.data.materials.clear(); o.data.materials.append(mat)
sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 7.5; sun.angle = .012; sun.color = (1, .93, .82); so = bpy.data.objects.new('s', sun); so.rotation_euler = Vector((.42, -.36, -.86)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(so)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.62, .80, 1, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.7
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.max_bounces = 10; cy.diffuse_bounces = 8; cy.use_fast_gi = False; sc.render.threads_mode = 'AUTO'

if MODE == 'preview':
    cam = bpy.data.cameras.new('c'); co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_; cy.samples = 24; cy.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 640, 360; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.5
    V = [((4.8, 5.2, 2.2), (-5, -5, 2.6), 62), ((16, 5.8, 2.6), (16.5, -6, 2), 62), ((27.4, 4.6, 2.4), (36.5, -5, 3), 62), ((27, 11.2, 3), (37, 21, 1.8), 62), ((16.5, 10, 2.4), (16, 22, 2.8), 62), ((5, 11.4, 2.4), (-5, 21, 2.6), 62), ((-22, -30, 34), (14, 6, 0), 44)]
    for k, (p, t, f) in enumerate(V):
        co_.location = p; co_.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.angle = math.radians(f); sc.render.filepath = f'{OUT}/pre{k}.png'; bpy.ops.render.render(write_still=True)
else:
    spp = int(MODE[4:] or 160)
    for i in map(int, sys.argv[3:] or range(7)):
        o = rooms[i]; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.003, area_weight=0.); bpy.ops.object.mode_set(mode='OBJECT')
        R = 1024 if i < 6 else 512
        for kind, n in (('light', spp), ('pos', 1), ('nor', 1)):
            im = bpy.data.images.new(kind, R, R, float_buffer=True, alpha=True); im.generated_color = (0, 0, 0, 0); tx.image = im; nt.nodes.active = tx; cy.samples = n
            a = dict(margin=0, use_clear=False)
            if kind == 'light': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, **a)
            elif kind == 'pos': bpy.ops.object.bake(type='POSITION', **a)
            else: bpy.ops.object.bake(type='NORMAL', normal_space='OBJECT', **a)
            v = np.empty(R * R * 4, 'f4'); im.pixels.foreach_get(v); v.tofile(f'{OUT}/{kind}{i}.f32')
        me = o.data; me.calc_loop_triangles(); L = len(me.loops); co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); vi = np.empty(L, 'i4'); me.loops.foreach_get('vertex_index', vi)
        no = np.empty(L * 3, 'f4'); me.corner_normals.foreach_get('vector', no); uv = np.empty(L * 2, 'f4'); me.uv_layers.active.data.foreach_get('uv', uv); c = np.empty(L * 4, 'f4'); me.color_attributes['Col'].data.foreach_get('color', c); tr = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', tr)
        np.savez(f'{OUT}/room{i}.npz', p=co.reshape(-1, 3)[vi], n=no.reshape(-1, 3), uv=uv.reshape(-1, 2), c=c.reshape(-1, 4)[:, :3], t=tr); print('구움', i, L, len(tr) // 3, flush=True)
