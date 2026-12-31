"""쇼룸(showroom): 블렌더로 밝은 전시실을 짓는다. 긴 벽을 따라 받침대 여덟 개가 서 있고 그 위에 색 조형물이 하나씩 놓인다.
   천장의 긴 빛과 받침대마다 떨어지는 둥근 빛, 벽과 바닥에 번지는 조형물의 색을 경로 추적으로 계산해 그림(라이트맵)으로 굽는다.
   python room.py 작업폴더 [preview | bake<표본 수>]      (pip install bpy 가 된 파이썬)
   나옴: room.npz (모양·색·펼친 자리) · light.f32 · pos.f32 · nor.f32 (잡티 지우기용, tools/stage/air.cpp denoise 가 읽는다)
   좌표: x 전시실의 길이(카메라가 옆으로 가는 쪽), y 깊이(4 가 뒷벽, 카메라는 -13), z 위. 받침대 k 는 x = 8 + 12k"""
import math
import sys
import bpy
import numpy as np
from mathutils import Vector

OUT, MODE = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'preview'
X0, X1, Y0, Y1, H = -14., 110., -16., 4., 8.
N, FIRST, GAP, PH, PW = 8, 8., 12., 1.1, 1.7      # 받침대: 개수, 첫 자리, 간격, 높이, 너비
hexc = lambda h: tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5))
WALL, FLOOR, ROOF, PLINTH, FIN = hexc('#F3F1EC'), hexc('#DEDAD2'), hexc('#FAF9F6'), hexc('#FFFFFF'), hexc('#ECE9E2')
# 조형물의 색(짙고 또렷하게)과 그 뒤 벽판의 색(아주 옅게)
ART = ['#D9694A', '#2F8F8A', '#E2B13C', '#4B55B8', '#C9577E', '#3F9A5B', '#E08A3C', '#5E7FD0']
PANEL = ['#F6E3DB', '#DCEDEA', '#F7EDCF', '#E1E3F5', '#F5DFE8', '#DFEEDD', '#F8E6D2', '#DFE8F7']

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
parts = []


def take(col, smooth=False):
    o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    at = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    for p in o.data.polygons:
        p.use_smooth = smooth
        for li in p.loop_indices: at.data[li].color = (*col, 1)
    for u in list(o.data.uv_layers): o.data.uv_layers.remove(u)
    parts.append(o); return o


def box(x0, x1, y0, y1, z0, z1, col, bev=0.):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), scale=(x1 - x0, y1 - y0, z1 - z0)); o = take(col)
    if bev: m = o.modifiers.new('v', 'BEVEL'); m.width = bev; m.segments = 2; bpy.ops.object.modifier_apply(modifier=m.name); recol(o, col)
    return o


def recol(o, col):
    at = o.data.color_attributes['Col']
    for d in at.data: d.color = (*col, 1)


# 방: 바닥·뒷벽·천장·양 끝벽 (카메라 쪽은 열려 있다)
box(X0, X1, Y0, Y1, -.4, 0, FLOOR); box(X0, X1, Y1, Y1 + .4, 0, H, WALL); box(X0, X1, Y0, Y1, H, H + .4, ROOF); box(X0 - .4, X0, Y0, Y1, 0, H, WALL); box(X1, X1 + .4, Y0, Y1, 0, H, WALL)
box(X0, X1, Y1 - .12, Y1, 0, .22, FIN)      # 걸레받이
for k in range(N + 1): x = FIRST + GAP * (k - .5); box(x - .13, x + .13, Y1 - 1.5, Y1, 0, H, FIN)      # 칸을 나누는 얇은 벽 날개
for k in range(N):
    x = FIRST + GAP * k; c = hexc(ART[k])
    box(x - 3.1, x + 3.1, Y1 - .09, Y1, .55, 6.4, hexc(PANEL[k]))      # 뒤 벽판
    box(x - PW / 2, x + PW / 2, -PW / 2, PW / 2, 0, PH, PLINTH, .03)      # 받침대
    z = PH
    if k == 0: bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.95, location=(x, 0, z + .95)); take(c, True)
    elif k == 1: bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=28, major_radius=.82, minor_radius=.3, location=(x, 0, z + 1.12), rotation=(math.pi / 2, 0, .5)); take(c, True)
    elif k == 2: bpy.ops.mesh.primitive_cone_add(vertices=72, radius1=.78, depth=2.1, location=(x, 0, z + 1.05)); take(c, True)
    elif k == 3:
        for j, (s, a) in enumerate(((.95, .2), (.72, .75), (.5, .1))): zz = z + sum((.95, .72, .5)[:j]) + s / 2; bpy.ops.mesh.primitive_cube_add(size=s, location=(x, 0, zz), rotation=(0, 0, a)); o = take(c); m = o.modifiers.new('v', 'BEVEL'); m.width = .02; m.segments = 2; bpy.ops.object.modifier_apply(modifier=m.name); recol(o, c)
    elif k == 4:
        for j, r in enumerate((.95, .68, .42)): bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=20, major_radius=r, minor_radius=.085, location=(x, 0, z + 1.05), rotation=(math.pi / 2 + j * .5, j * .7, j * 1.1)); take(c, True)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.2, location=(x, 0, z + 1.05)); take(c, True)
    elif k == 5:
        for j, (r, h) in enumerate(((.8, .34), (.58, .5), (.8, .22), (.36, .7), (.62, .26))): zz = z + sum((.34, .5, .22, .7, .26)[:j]) + h / 2; bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=r, depth=h, location=(x, 0, zz)); take(c, True)
    elif k == 6: bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(x, 0, z + .98), rotation=(.3, .2, .4)); take(c)
    else:
        for j, (dx, dy, dz, r) in enumerate(((-.42, -.1, .5, .5), (.44, .12, .44, .44), (0, .05, 1.22, .4), (.05, -.42, .3, .3))): bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=(x + dx, dy, z + dz)); take(c, True)
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); room = bpy.context.view_layer.objects.active

mat = bpy.data.materials.new('m'); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
co = nt.nodes.new('ShaderNodeVertexColor'); co.layer_name = 'Col'; bs = nt.nodes.new('ShaderNodeBsdfDiffuse'); ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(co.outputs[0], bs.inputs[0]); nt.links.new(bs.outputs[0], ou.inputs[0]); tx = nt.nodes.new('ShaderNodeTexImage')
room.data.materials.clear(); room.data.materials.append(mat)


def lamp(name, p, d, w, h, e, shape, col=(1, .97, .93)):
    L = bpy.data.lights.new(name, 'AREA'); L.shape = shape; L.size = w; L.size_y = h; L.color = col; L.energy = e; o = bpy.data.objects.new(name, L); o.location = p; o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)


lamp('strip', ((X0 + X1) / 2, -4.5, H - .05), (0, 0, -1), X1 - X0 - 2, 2.2, 520., 'RECTANGLE')      # 천장의 긴 빛
for k in range(N): lamp(f's{k}', (FIRST + GAP * k - 1.6, -3.4, H - .1), (.36, .72, -1), 1.3, 1.3, 420., 'ELLIPSE', (1, .95, .86))      # 받침대마다 왼쪽 앞 위에서 떨어지는 빛: 그늘이 오른쪽 뒤로
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .12
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.max_bounces = 8; cy.diffuse_bounces = 6; cy.use_fast_gi = False; sc.render.threads_mode = 'AUTO'

if MODE == 'preview':
    cam = bpy.data.cameras.new('c'); co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_; cy.samples = 32; cy.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.view_settings.view_transform = 'Standard'
    for k, (x, z, d) in enumerate([(4.5, 2.6, 13), (28.5, 2.6, 13), (52.5, 2.6, 13), (88.5, 2.6, 13), (40, 3.6, 15.5)]):
        if sys.argv[3:] and str(k) not in sys.argv[3:]: continue
        co_.location = (x, -d, z); co_.rotation_euler = (math.pi / 2, 0, 0); cam.angle_y = math.radians(30); cam.sensor_fit = 'VERTICAL'; sc.render.filepath = f'{OUT}/pre{k}.png'; bpy.ops.render.render(write_still=True)
else:
    spp, R = int(MODE[4:] or 96), 2048
    o = room; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.003, area_weight=0.); bpy.ops.object.mode_set(mode='OBJECT')
    for kind, n in (('light', spp), ('pos', 1), ('nor', 1)):
        im = bpy.data.images.new(kind, R, R, float_buffer=True, alpha=True); im.generated_color = (0, 0, 0, 0); tx.image = im; nt.nodes.active = tx; cy.samples = n
        a = dict(margin=0, use_clear=False)
        if kind == 'light': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, **a)
        elif kind == 'pos': bpy.ops.object.bake(type='POSITION', **a)
        else: bpy.ops.object.bake(type='NORMAL', normal_space='OBJECT', **a)
        v = np.empty(R * R * 4, 'f4'); im.pixels.foreach_get(v); v.tofile(f'{OUT}/{kind}.f32'); print('구움', kind, flush=True)
    me = o.data; me.calc_loop_triangles(); L = len(me.loops); co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); vi = np.empty(L, 'i4'); me.loops.foreach_get('vertex_index', vi)
    no = np.empty(L * 3, 'f4'); me.corner_normals.foreach_get('vector', no); uv = np.empty(L * 2, 'f4'); me.uv_layers.active.data.foreach_get('uv', uv); c = np.empty(L * 4, 'f4'); me.color_attributes['Col'].data.foreach_get('color', c); tr = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', tr)
    np.savez(f'{OUT}/room.npz', p=co.reshape(-1, 3)[vi], n=no.reshape(-1, 3), uv=uv.reshape(-1, 2), c=c.reshape(-1, 4)[:, :3], t=tr); print('끝', L, len(tr) // 3, flush=True)
