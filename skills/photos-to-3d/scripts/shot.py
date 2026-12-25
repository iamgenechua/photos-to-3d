"""blender -b --python-exit-code 1 --python shot.py -- model.blend cams.json outDir longSidePx samples [name name@x0,y0,x1,y1 name@x0,y0,x1,y1=label ...]
Renders the model through the solved cameras of real photos (crop in photo pixels after @, saved under label if given), for compare.py. The model must be in the frame and unit of cams.json (Blender units x SCALE = cams units).
env: SCALE=1 (cams units per Blender unit), EV=0, LIGHT=0 keeps the file's own lights, VIEW=Standard|AgX. Standard is the honest one for comparing colour."""
import bpy, sys, os, json, math; from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; C = json.load(open(a[1]))['photos']; out, L, SP = a[2], int(a[3]), int(a[4]); os.makedirs(out, exist_ok=True); K = float(os.environ.get('SCALE', 1))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('METAL', 'OPTIX', 'CUDA', 'HIP'):
    try: pr.compute_device_type = t; pr.get_devices(); [setattr(d, 'use', d.type == t) for d in pr.devices]; sc.cycles.device = 'GPU'; break
    except Exception: pass
sc.cycles.samples = SP; sc.cycles.use_denoising = True; r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.resolution_percentage = 100; sc.view_settings.view_transform = os.environ.get('VIEW', 'Standard'); sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EV', 0))
P = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == 'MESH' and not o.hide_render for c in o.bound_box]; mid = sum(P, Vector()) / len(P); size = max((p - mid).length for p in P)
if os.environ.get('LIGHT', '1') == '1':
    for o in [o for o in sc.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background'].inputs; b[0].default_value = (1, .98, .95, 1); b[1].default_value = .55
    key = bpy.data.lights.new('key', 'AREA'); key.size = size * 1.6; key.energy = 60 * size * size; ko = bpy.data.objects.new('key', key); sc.collection.objects.link(ko)
gone = sorted({bpy.path.basename(i.filepath) for i in bpy.data.images if i.users and i.source == 'FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath))}); gone and sys.exit(f'ERROR texture files are missing, the model would render pink: {gone}')
cd = bpy.data.cameras.new('photo'); co = bpy.data.objects.new('photo', cd); sc.collection.objects.link(co); sc.camera = co
for q in a[5:] or [n for n in sorted(C) if C[n].get('ok', True)]:
    q, _, lab = q.partition('='); n, _, box = q.partition('@'); lab = lab or n; c = C[n]; x0, y0, x1, y1 = [float(v) for v in box.split(',')] if box else (0, 0, c['w'], c['h']); W, H = x1 - x0, y1 - y0; k = L / max(W, H); r.resolution_x, r.resolution_y = round(W * k), round(H * k)
    R = Matrix([c['R'][i:i + 3] for i in (0, 3, 6)]); t = Vector(c['t']); m = (R.transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))).to_4x4(); m.translation = -(R.transposed() @ t) / K; co.matrix_world = m
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = c['f'] / W * 36; cd.shift_x = ((x0 + x1) / 2 - c['cx']) / W; cd.shift_y = -((y0 + y1) / 2 - c['cy']) / W; dist = (m.translation - mid).length; cd.clip_start = max(dist - size * 2, dist * .02); cd.clip_end = dist + size * 4
    if os.environ.get('LIGHT', '1') == '1': ko.location = m.translation + Vector((-.5 * size, 0, 0)) + (m.to_3x3() @ Vector((0, 1, 0))) * size * 1.5; ko.location = mid + (ko.location - mid).normalized() * size * 3; ko.rotation_euler = (mid - ko.location).to_track_quat('-Z', 'Y').to_euler()
    r.filepath = os.path.abspath(f'{out}/{lab}.png'); bpy.ops.render.render(write_still=True); json.dump([x0, y0, x1, y1], open(f'{out}/{lab}.json', 'w')); print('SHOT', lab, r.resolution_x, r.resolution_y)
