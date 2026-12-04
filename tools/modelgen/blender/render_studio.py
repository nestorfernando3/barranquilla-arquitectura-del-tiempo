"""Estudio Cycles (Metal GPU / CPU) para renders fotorealistas de maqueta arquitectónica.

Uso individual:
  blender -b --factory-startup --python render_studio.py -- <modelo.glb> <salida.png> [hero|front|left34|closeup|og]

Características:
- Motor Cycles con aceleración Metal GPU en Apple Silicon y denoiser OpenImageDenoise.
- Encuadre matemático exacto por proyección de los 8 vértices del bounding box: ningún
  edificio alto (San Nicolás, Caja Agraria) ni ancho (Antigua Aduana, Romelio Martínez)
  queda recortado en bordes.
- Pedestal museográfico oscuro con anillos concéntricos sutiles en pizarra y bronce cálido.
- Iluminación arquitectónica caribeña de tres puntos (sol dorado con penumbra suave de 2.2°,
  relleno celeste y contraluz cálido) con gestión de color AgX.
"""

import bpy
import math
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
glb_path, out_path = argv[0], argv[1]
cam_mode = argv[2] if len(argv) > 2 else "hero"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'

try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    has_gpu = False
    for d in prefs.devices:
        if d.type == 'METAL':
            d.use = True
            has_gpu = True
    scene.cycles.device = 'GPU' if has_gpu else 'CPU'
except Exception:
    scene.cycles.device = 'CPU'

scene.cycles.samples = 64 if cam_mode == "og" else 48
scene.cycles.use_denoising = True
scene.render.resolution_x = 1200 if cam_mode == "og" else 1280
scene.render.resolution_y = 630 if cam_mode == "og" else 854
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = 0.08

# Entorno nocturno museográfico sutil (#10151c)
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.024, 0.036, 0.056, 1.0)
w_bg.inputs["Strength"].default_value = 0.72
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

bpy.ops.import_scene.gltf(filepath=glb_path)

meshes = [o for o in scene.objects if o.type == 'MESH']
b_min = Vector((1e9, 1e9, 1e9))
b_max = Vector((-1e9, -1e9, -1e9))
full_min = Vector((1e9, 1e9, 1e9))
full_max = Vector((-1e9, -1e9, -1e9))

for o in meshes:
    is_ctx = (o.get("role") == "context")
    for corner in o.bound_box:
        wc = o.matrix_world @ Vector(corner)
        for i in range(3):
            full_min[i] = min(full_min[i], wc[i])
            full_max[i] = max(full_max[i], wc[i])
            if not is_ctx:
                b_min[i] = min(b_min[i], wc[i])
                b_max[i] = max(b_max[i], wc[i])

if b_min.x > 1e8:
    b_min, b_max = full_min.copy(), full_max.copy()

ctr = (b_min + b_max) * 0.5
size = b_max - b_min
full_size = full_max - full_min
R = max(size.x, size.y, size.z, 1.0)
foot_r = math.hypot(full_size.x * 0.5, full_size.y * 0.5)

# Pedestal oscuro mate para recibir sombras de contacto suaves
bpy.ops.mesh.primitive_circle_add(
    vertices=128,
    radius=max(R * 5.0, foot_r * 4.0),
    fill_type='NGON',
    location=(ctr.x, ctr.y, -0.006),
)
floor = bpy.context.active_object
fmat = bpy.data.materials.new("ExhibitionFloor")
fmat.use_nodes = True
fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
fbsdf.inputs["Base Color"].default_value = (0.015, 0.021, 0.030, 1.0)
fbsdf.inputs["Roughness"].default_value = 0.88
floor.data.materials.append(fmat)


def add_ring(name, r_in, r_out, rgba, z=-0.002):
    import bmesh
    bm = bmesh.new()
    segs = 128
    v_in = []
    v_out = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        v_in.append(bm.verts.new((ctr.x + ca * r_in, ctr.y + sa * r_in, z)))
        v_out.append(bm.verts.new((ctr.x + ca * r_out, ctr.y + sa * r_out, z)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((v_in[i], v_out[i], v_out[j], v_in[j]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = 0.65
    ob.data.materials.append(mat)


ring_r = max(foot_r * 1.12, R * 0.72)
add_ring("RingInner", ring_r, ring_r * 1.012, (0.10, 0.14, 0.19, 1.0), z=-0.002)
add_ring("RingBronze", ring_r * 1.028, ring_r * 1.036, (0.28, 0.20, 0.11, 1.0), z=-0.002)
add_ring("RingOuter", ring_r * 1.38, ring_r * 1.39, (0.055, 0.075, 0.105, 1.0), z=-0.002)


def add_light(name, ltype, energy, color, loc, target_pt, size_val=2.0):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'SUN':
        ld.angle = math.radians(size_val)
    elif ltype == 'AREA':
        ld.size = size_val
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = (target_pt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(lo)


# Sol dorado caribeño con penumbra suave + relleno celeste + contraluz cálido
add_light("KeySun", 'SUN', 4.8, (1.0, 0.93, 0.82), ctr + Vector((R * 1.45, -R * 1.55, R * 1.55)), ctr, 2.2)
add_light("SkyFill", 'AREA', R * R * 19.0, (0.68, 0.82, 1.0), ctr + Vector((-R * 1.85, -R * 1.25, R * 1.25)), ctr, R * 1.8)
add_light("RimLight", 'AREA', R * R * 28.0, (1.0, 0.72, 0.44), ctr + Vector((-R * 1.35, R * 1.85, R * 1.05)), ctr, R * 1.5)

cam_data = bpy.data.cameras.new("Cam")
cam_data.sensor_width = 36.0
cam_data.lens = 52.0 if cam_mode == "og" else (58.0 if cam_mode == "closeup" else 48.0)
cam_data.clip_start = 0.1
cam_data.clip_end = R * 40.0
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

if cam_mode == "front":
    vdir = Vector((0.0, -1.0, 0.08))
    pad = 1.18
elif cam_mode == "left34":
    vdir = Vector((-0.62, -0.84, 0.26))
    pad = 1.18
elif cam_mode == "closeup":
    vdir = Vector((0.28, -0.94, 0.16))
    pad = 0.70
elif cam_mode == "og":
    vdir = Vector((0.46, -0.86, 0.16))
    pad = 1.00
    cam_data.shift_x = -0.20  # desplaza el edificio a la derecha para la tipografía OG
else:  # hero right-3/4 coincidiendo con recorrido-narrativo
    vdir = Vector((0.58, -0.82, 0.28))
    pad = 1.16

vdir = vdir.normalized()
up_ref = Vector((0.0, 0.0, 1.0))
right_ax = up_ref.cross(vdir).normalized()
up_ax = vdir.cross(right_ax).normalized()

# Encuadre exacto sobre los 8 vértices del edificio + contexto (con peso en edificio)
box_min = Vector((
    min(b_min.x, full_min.x * 0.75 + b_min.x * 0.25),
    min(b_min.y, full_min.y * 0.75 + b_min.y * 0.25),
    b_min.z,
))
box_max = Vector((
    max(b_max.x, full_max.x * 0.75 + b_max.x * 0.25),
    max(b_max.y, full_max.y * 0.75 + b_max.y * 0.25),
    b_max.z,
))
corners = [
    Vector((x, y, z))
    for x in (box_min.x, box_max.x)
    for y in (box_min.y, box_max.y)
    for z in (box_min.z, box_max.z)
]

target = Vector((
    (box_min.x + box_max.x) * 0.5,
    (box_min.y + box_max.y) * 0.5,
    b_min.z + (b_max.z - b_min.z) * 0.48,
))

aspect = scene.render.resolution_x / scene.render.resolution_y
fov_h = 2.0 * math.atan(cam_data.sensor_width / (2.0 * cam_data.lens))
fov_v = 2.0 * math.atan(math.tan(fov_h * 0.5) / aspect)
tan_h = math.tan(fov_h * 0.5)
tan_v = math.tan(fov_v * 0.5)

# Resolver distancia mínima d tal que todos los vértices caigan dentro del encuadre con margen
req_dist = 0.0
for c in corners:
    rel = c - target
    depth_shift = rel.dot(vdir)  # positivo si está más cerca de la cámara
    rx = abs(rel.dot(right_ax))
    ry = abs(rel.dot(up_ax))
    d_h = rx * pad / tan_h + depth_shift
    d_v = ry * pad / tan_v + depth_shift
    req_dist = max(req_dist, d_h, d_v)

if cam_mode == "og":
    # Compensar ligeramente el shift_x manteniendo escala monumental en el tercio derecho
    req_dist *= 1.04

cam.location = target + vdir * req_dist
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()

scene.render.filepath = out_path
bpy.ops.render.render(write_still=True)
