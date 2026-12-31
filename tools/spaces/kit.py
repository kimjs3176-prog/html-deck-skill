"""방 여섯 개짜리 3D 공간을 짓는 연장: 상자·기둥·아치·구멍 뚫기·칠하기·모서리 깎기, 그리고 빛 굽기.
   쓰는 곳: tools/spaces/rooms.py(색의 방) · tools/smartfarm/farm.py(스마트팜). 방의 자리와 문은 engine/rooms3d.js 와 같은 표를 쓴다"""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

CELL = [(0, 0), (16, 0), (32, 0), (32, 16), (16, 16), (0, 16)]
DOOR = [((8, 0), 'x'), ((24, 0), 'x'), ((32, 8), 'y'), ((24, 16), 'x'), ((8, 16), 'x'), ((0, 8), 'y')]      # 방 i → i+1
hexc = lambda h: tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5))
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


def join(parts, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; return o


def finish(rooms, out, mode, which, views, others=(), lamps=(), size=1024):
    """rooms: 방 여섯 + 바깥 땅. mode: preview(작은 그림) | bake표본수. which: 구울 방 번호
       others: 빛을 가리기만 하는 것(작물). lamps: 빛나는 것 [(물체, 색, 세기)]"""
    V = views
    mat = bpy.data.materials.new('m'); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    co = nt.nodes.new('ShaderNodeVertexColor'); co.layer_name = 'Col'; bs = nt.nodes.new('ShaderNodeBsdfDiffuse'); ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(co.outputs[0], bs.inputs[0]); nt.links.new(bs.outputs[0], ou.inputs[0]); tx = nt.nodes.new('ShaderNodeTexImage')
    for o in rooms: o.data.materials.clear(); o.data.materials.append(mat)
    for me in {o.data for o in others}: me.materials.clear(); me.materials.append(mat)
    for o, c, e in lamps:
        g = bpy.data.materials.new('g'); g.use_nodes = True; t = g.node_tree; t.nodes.clear(); a = t.nodes.new('ShaderNodeEmission'); a.inputs[0].default_value = (*c, 1); a.inputs[1].default_value = e; t.links.new(a.outputs[0], t.nodes.new('ShaderNodeOutputMaterial').inputs[0]); o.data.materials.append(g)
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 7.5; sun.angle = .012; sun.color = (1, .93, .82); so = bpy.data.objects.new('s', sun); so.rotation_euler = Vector((.42, -.36, -.86)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(so)
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.62, .80, 1, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.7
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.max_bounces = 10; cy.diffuse_bounces = 8; cy.use_fast_gi = False; sc.render.threads_mode = 'AUTO'

    if mode == 'preview':
        cam = bpy.data.cameras.new('c'); co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_; cy.samples = 24; cy.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 640, 360; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.5
        for k, (p, t, f) in enumerate(V):
            co_.location = p; co_.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.angle = math.radians(f); sc.render.filepath = f'{out}/pre{k}.png'; bpy.ops.render.render(write_still=True)
    else:
        spp = int(mode[4:] or 160)
        for i in map(int, which or range(7)):
            o = rooms[i]; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.003, area_weight=0.); bpy.ops.object.mode_set(mode='OBJECT')
            R = size if i < 6 else 512
            for kind, n in (('light', spp), ('pos', 1), ('nor', 1)):
                im = bpy.data.images.new(kind, R, R, float_buffer=True, alpha=True); im.generated_color = (0, 0, 0, 0); tx.image = im; nt.nodes.active = tx; cy.samples = n
                a = dict(margin=0, use_clear=False)
                if kind == 'light': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, **a)
                elif kind == 'pos': bpy.ops.object.bake(type='POSITION', **a)
                else: bpy.ops.object.bake(type='NORMAL', normal_space='OBJECT', **a)
                v = np.empty(R * R * 4, 'f4'); im.pixels.foreach_get(v); v.tofile(f'{out}/{kind}{i}.f32')
            me = o.data; me.calc_loop_triangles(); L = len(me.loops); co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); vi = np.empty(L, 'i4'); me.loops.foreach_get('vertex_index', vi)
            no = np.empty(L * 3, 'f4'); me.corner_normals.foreach_get('vector', no); uv = np.empty(L * 2, 'f4'); me.uv_layers.active.data.foreach_get('uv', uv); c = np.empty(L * 4, 'f4'); me.color_attributes['Col'].data.foreach_get('color', c); tr = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', tr)
            np.savez(f'{out}/room{i}.npz', p=co.reshape(-1, 3)[vi], n=no.reshape(-1, 3), uv=uv.reshape(-1, 2), c=c.reshape(-1, 4)[:, :3], t=tr); print('구움', i, L, len(tr) // 3, flush=True)
