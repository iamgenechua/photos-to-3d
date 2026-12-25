"""Blender build helpers. In build.py:  import sys; sys.path.insert(0, '<skill>/scripts'); from bkit import *
Build with numbers from one parameter block, rebuild from scratch each run, and let the asserts stop you: exact booleans can silently do nothing."""
import bpy, bmesh, math, numpy as np; from mathutils import Matrix, Vector
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def link(o, coll=None): (coll or bpy.context.scene.collection).objects.link(o); return o
def mesh(name, V, F, mats=(), uv=None, smooth=None):
    """V (n,3) and F (list or (m,3|4) array) -> object. foreach-style creation, seconds faster than loops on big meshes. uv: (n,2) per vertex."""
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], [list(map(int, f)) for f in F]); [me.materials.append(m) for m in mats]
    if uv is not None: l = me.uv_layers.new(name='UVMap'); i = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', i); l.data.foreach_set('uv', np.asarray(uv, np.float32)[i].ravel())
    me.validate(); me.update(); o = link(bpy.data.objects.new(name, me)); smooth is not None and shade(o, smooth); return o
def dedupe(P, eps=1e-6):
    """outline without repeated points: doubles give NaN insets and make a shell vanish"""
    P = np.asarray(P, float); return P[np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > eps]
def rrect(w, h, r, n=8, p=2.):
    """rounded rectangle centred on 0, counter-clockwise. p > 2 gives the squarer 'superellipse' corner real moulded parts have"""
    r = min(r, w / 2, h / 2); t = np.linspace(0, np.pi / 2, n + 1); c, s = np.cos(t) ** (2 / p), np.sin(t).clip(0) ** (2 / p); q = np.c_[c, s] * r + [w / 2 - r, h / 2 - r]; return dedupe(np.r_[q, (q * [-1, 1])[::-1], q * [-1, -1], (q * [1, -1])[::-1]])
def inset(P, d):
    """move a counter-clockwise outline inwards by d"""
    P = np.asarray(P, float); a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P; a /= np.linalg.norm(a, axis=1)[:, None]; b /= np.linalg.norm(b, axis=1)[:, None]; n = np.c_[-a[:, 1], a[:, 0]] + np.c_[-b[:, 1], b[:, 0]]; k = (n ** 2).sum(1)[:, None]; return P + n * 2 * d / np.maximum(k, .5)
def loft(name, rings, mats=(), cap=(True, True), smooth=32):
    """rings: list of (n,3) loops with equal counts, bottom to top, counter-clockwise from above -> closed solid"""
    R = np.array(rings, float); m, n = R.shape[:2]; F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]
    if cap[0]: F.append(list(range(n))[::-1])
    if cap[1]: F.append([(m - 1) * n + j for j in range(n)])
    return mesh(name, R.reshape(-1, 3), F, mats, smooth=smooth)
def prism(name, outline, z0, z1, bevel=0., steps=4, mats=(), bottom=False):
    """flat outline pulled up from z0 to z1 with a rounded top edge (and bottom edge)"""
    P = dedupe(outline); t = np.linspace(0, np.pi / 2, steps + 1); at = lambda d, z: np.c_[inset(P, d) if d else P, np.full(len(P), z)]; top = [at(bevel * (1 - math.cos(q)), z1 - bevel + bevel * math.sin(q)) for q in t] if bevel else [at(0, z1)]; bot = [at(bevel * (1 - math.sin(q)), z0 + bevel - bevel * math.cos(q)) for q in t] if bevel and bottom else [at(0, z0)]; return loft(name, bot + top, mats)
def lathe(name, prof, seg=128, mats=(), smooth=32):
    """profile [(radius, z), ...] from bottom to top, turned round z. An end that stops short of radius 0 is closed with a flat lid, so run a dished top all the way in to radius 0 or the lid hides it. Fewer segments beats simplifying the mesh later"""
    a = np.arange(seg) / seg * 2 * np.pi; prof = np.array(prof, float); r0, r1 = prof[0, 0] > 1e-9, prof[-1, 0] > 1e-9; r0 != r1 and print(f'{name}: open end of the profile closed with a flat lid at z {prof[0, 1] if r0 else prof[-1, 1]:g}'); q = prof.copy(); q[:, 0] = np.maximum(q[:, 0], 1e-6); return loft(name, [np.c_[r * np.cos(a), r * np.sin(a), np.full(seg, z)] for r, z in q], mats, (r0, r1), smooth)
def area(o): return sum(p.area for p in o.data.polygons)
def boolean(o, cutters, op='DIFFERENCE', min_change=1e-4, keep=False):
    """one exact boolean with ALL cutters at once, applied, and checked that it did something. Nudge cutters off shared planes (.0005 of the size): touching faces are what makes it fail quietly"""
    c = bpy.data.collections.new('cut'); bpy.context.scene.collection.children.link(c); [c.objects.link(x) for x in cutters]; a0, n0 = area(o), len(o.data.vertices); m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.operand_type = 'COLLECTION'; m.collection = c; m.use_self = False
    if hasattr(m, 'material_mode'): m.material_mode = 'TRANSFER'
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; me.validate(); a1 = area(o)
    assert len(me.vertices) and (abs(a1 - a0) > min_change * a0 or len(me.vertices) != n0), f'{o.name}: boolean changed nothing'
    assert len(me.polygons) and a1 > .05 * a0, f'{o.name}: boolean ate the part'
    bpy.data.collections.remove(c)
    if not keep: [bpy.data.objects.remove(x) for x in cutters]
    return shade(o)
def shade(o, deg=32):
    """smooth faces, sharp edges by angle, and flat faces kept flat after booleans (weighted normals)"""
    me = o.data; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(deg)); me.update()
    if not o.modifiers.get('wn'): m = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.mode = 'FACE_AREA'
    return o
def mat(name, color, rough=.5, metal=0., coat=0., coat_rough=.1, image=None, srgb=True):
    """color in linear 0-1, or '#rrggbb' as picked from a photo"""
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; I = b.inputs
    if isinstance(color, str): color = [((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in bytes.fromhex(color.strip('#'))]
    I['Base Color'].default_value = (*color[:3], 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = coat_rough
    if image: t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(image); t.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; m.node_tree.links.new(t.outputs['Color'], I['Base Color'])
    return m
def outward(o):
    """every separate shell facing outwards. Inside-out patches show up as dark stains or a 'woven' look"""
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o
def report():
    t = 0
    for o in bpy.context.scene.objects:
        if o.type == 'MESH': o.data.calc_loop_triangles(); t += len(o.data.loop_triangles)
    print('BUILT', len(bpy.context.scene.objects), 'objects', t, 'triangles'); return t
def save_glb(path):
    """raw GLB for web/pack.mjs. Colour-changing nodes between a texture and the shader are dropped by the exporter: bake them into the picture first"""
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True, export_tangents=False, export_vertex_color='MATERIAL'); print('GLB', path)
