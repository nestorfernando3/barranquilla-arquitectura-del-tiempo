"""
Generador Blender (bpy + bmesh) del Edificio de la Caja Agraria (1961, concurso
premiado a Fernando Martínez Sanabria, Centro de Barranquilla) para
Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons, dominio público PD-self, Jdvillalobos 2008):
- photo-1.jpg ("Barranquilla - Detrás de la Caja Agraria"): vista tres cuartos
  desde la plazoleta documentando el monumental muro-relieve ciego modular de
  placas rectangulares desfasadas en piedra clara, el escalonamiento superior en
  dos peldaños, el costado nervado de hormigón con 9 losas horizontales voladas y
  costillas verticales profundas, la azotea técnica con antenas y la plaza
  pavimentada con bordillo elevado y luminarias dobles.
- photo-2.jpg ("CajaAgrariaAtravesada.jpg"): vista frontal directa del muro ciego
  modular completo hasta el zócalo inferior, mostrando la textura irregular de
  placas verticales escalonadas, las dos aberturas técnicas altas en la esquina
  opuesta al escalonamiento, el perfil de antenas y la plazoleta con bandas
  pavimentadas ocre, cubos-banca de concreto, alcorques y faroles de doble brazo.

Honestidad curatorial estricta:
- El muro ciego modular permanece completamente ciego (salvo los dos pequeños
  respiraderos técnicos altos documentados en ambas fotografías).
- No se inventa fachada principal sobre el Paseo de Bolívar, acceso bancario ni
  quiebrasoles no fotografiados: los costados no documentados (-X y -Z glTF) se
  resuelven como masa modernista neutra limpia (evidence="evocative"/"inferred").

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Muro-relieve ciego hacia la plaza mirando a Blender -Y -> glTF +Z (frontAxis="+z").
- Costado nervado de hormigón documentado mirando a Blender +X -> glTF +X
  (coincidiendo con la cámara héroe 3/4 de recorrido-narrativo y review.html, y
  estructuralmente alineado bajo el escalonamiento superior de dos peldaños).
- Cada objeto de malla lleva exactamente un material, transformación identidad,
  nombre semántico "caja-agraria · <parte>" y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python caja-agraria.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Matrix

SLUG = "caja-agraria"
DISPLAY_NAME = "Edificio de la Caja Agraria"


# ==============================================================================
# PALETA PBR (sRGB -> lineal para render fiel con NeutralToneMapping en Three.js)
# ==============================================================================

def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(hex_str):
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), 1.0)


PALETTE = {
    "piedra_clara": ("#e5e0d4", 0.84, 0.02),  # caliza/travertino luminoso dominante en placas
    "piedra_media": ("#d3ccb9", 0.86, 0.02),  # travertino cálido medio (variación natural)
    "piedra_gris":  ("#bdb9ae", 0.88, 0.02),  # piedra grisácea envejecida (manchas sutiles foto-1/2)
    "piedra_marco": ("#dcd7ca", 0.84, 0.02),  # aristas biseladas, albardilla escalonada y remates
    "piedra_junta": ("#686359", 0.92, 0.02),  # lecho rehundido de sombra y trazos incisos del mosaico
    "concreto_losa":("#cbc9c0", 0.86, 0.02),  # losas horizontales voladas y bancas de hormigón
    "concreto_rib": ("#b4b2a9", 0.88, 0.02),  # nervaduras/costillas verticales y antepechos internos
    "concreto_osc": ("#8b8a84", 0.90, 0.02),  # intradoses, caseta técnica y losa de cubierta
    "torre_neutra": ("#c4c2ba", 0.88, 0.02),  # masa modernista neutra en caras no fotografiadas
    "zocalo_base":  ("#d4d2cb", 0.87, 0.02),  # basamento liso inferior bajo la dilatación oscura
    "vidrio_sombra":("#1d272d", 0.18, 0.16),  # franjas horizontales de vidrio en sombra profunda
    "metal_osc":    ("#2b3236", 0.50, 0.46),  # dilatación basal, montantes finos, celosías y alcorques
    "antena_metal": ("#b2b8bc", 0.36, 0.72),  # mástiles y antenas galvanizadas de azotea
    "plaza_gris":   ("#bbb9b1", 0.90, 0.01),  # pavimento gris claro de la plazoleta
    "plaza_ocre":   ("#cfb784", 0.88, 0.01),  # franjas pavimentadas ocre documentadas en foto-1/2
    "calzada":      ("#777672", 0.94, 0.01),  # calzada/bordillo inferior rasante a Z = 0
    "farol_hierro": ("#21332b", 0.44, 0.58),  # hierro fundido verde oscuro de faroles dobles
    "farol_vidrio": ("#e9e4d2", 0.20, 0.05),  # vidrio opalino de linternas hexagonales
}


# ==============================================================================
# UTILIDADES BMESH (reutilizando PartCollector / _merge_bmesh con clave BMVert)
# ==============================================================================

class PartCollector:
    def __init__(self):
        self.buckets = {}

    def get(self, part_name, mat_key, role="building", evidence="documented"):
        key = (part_name, mat_key, role, evidence)
        if key not in self.buckets:
            self.buckets[key] = bmesh.new()
        return self.buckets[key]

    def build_objects(self, scene, materials):
        used_names = {}
        part_mat_counts = {}
        for part_name, _, _, _ in self.buckets:
            part_mat_counts[part_name] = part_mat_counts.get(part_name, 0) + 1

        mat_labels = {
            "piedra_clara": "placas claras",
            "piedra_media": "placas cálidas",
            "piedra_gris":  "placas grisáceas",
            "piedra_marco": "marcos y albardillas",
            "piedra_junta": "lecho y juntas",
            "concreto_losa":"losas de hormigón",
            "concreto_rib": "nervaduras de hormigón",
            "concreto_osc": "hormigón sombra",
            "torre_neutra": "masa neutra",
            "zocalo_base":  "basamento liso",
            "vidrio_sombra":"vidrio en sombra",
            "metal_osc":    "carpintería y dilatación",
            "antena_metal": "acero galvanizado",
            "plaza_gris":   "pavimento gris",
            "plaza_ocre":   "bandas ocre",
            "calzada":      "borde de calzada",
            "farol_hierro": "hierro fundido",
            "farol_vidrio": "vidrio de linternas",
        }

        objs = []
        for (part_name, mat_key, role, evidence), bm in self.buckets.items():
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')

            bad_faces = [f for f in bm.faces if not f.is_valid or f.calc_area() < 1e-8]
            if bad_faces:
                bmesh.ops.delete(bm, geom=bad_faces, context='FACES')
            orphan_verts = [v for v in bm.verts if len(v.link_faces) == 0]
            if orphan_verts:
                bmesh.ops.delete(bm, geom=orphan_verts, context='VERTS')

            if len(bm.faces) == 0:
                bm.free()
                continue

            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

            suffix = f" ({mat_labels.get(mat_key, mat_key)})" if part_mat_counts[part_name] > 1 else ""
            base_name = f"{SLUG} · {part_name}{suffix}"
            idx = used_names.get(base_name, 0)
            used_names[base_name] = idx + 1
            final_name = base_name if idx == 0 else f"{base_name} #{idx + 1}"

            mesh = bpy.data.meshes.new(f"{part_name}{suffix} · malla")
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(materials[mat_key])
            mesh.update()

            obj = bpy.data.objects.new(final_name, mesh)
            obj.location = (0.0, 0.0, 0.0)
            obj.rotation_euler = (0.0, 0.0, 0.0)
            obj.scale = (1.0, 1.0, 1.0)
            obj["role"] = role
            obj["evidence"] = evidence
            scene.collection.objects.link(obj)
            objs.append(obj)
        return objs


def _merge_bmesh(dst, src, smooth=None):
    vmap = {}
    for v in src.verts:
        vmap[v] = dst.verts.new(v.co)
    for f in src.faces:
        try:
            nf = dst.faces.new([vmap[v] for v in f.verts])
            nf.smooth = f.smooth if smooth is None else smooth
        except ValueError:
            pass
    src.free()


def add_box(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, rot_x=0.0, rot_y=0.0, bevel=0.0):
    if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
        return
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=(sx, sy, sz), verts=tmp.verts)
    if bevel > 0.0:
        b = min(bevel, sx * 0.24, sy * 0.24, sz * 0.24)
        if b > 1e-4:
            bmesh.ops.bevel(
                tmp, geom=list(tmp.edges), offset=b, offset_type='OFFSET',
                segments=1, profile=0.5, affect='EDGES', clamp_overlap=True
            )
    if abs(rot_x) > 1e-7:
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_x, 3, 'X'), verts=tmp.verts)
    if abs(rot_y) > 1e-7:
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_y, 3, 'Y'), verts=tmp.verts)
    if abs(rot_z) > 1e-7:
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    bmesh.ops.translate(tmp, vec=(cx, cy, cz), verts=tmp.verts)
    _merge_bmesh(bm, tmp, smooth=False)


def add_box_bounds(bm, x0, x1, y0, y1, z0, z1, bevel=0.0):
    add_box(bm, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5,
            abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), bevel=bevel)


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=12, smooth=True):
    if r_top is None:
        r_top = r_bot
    if z1 - z0 <= 1e-5 or max(r_bot, r_top) <= 1e-5:
        return
    tmp = bmesh.new()
    b_ring = [tmp.verts.new((cx + r_bot * math.cos(2.0 * math.pi * i / segs),
                             cy + r_bot * math.sin(2.0 * math.pi * i / segs), z0)) for i in range(segs)]
    t_ring = [tmp.verts.new((cx + r_top * math.cos(2.0 * math.pi * i / segs),
                             cy + r_top * math.sin(2.0 * math.pi * i / segs), z1)) for i in range(segs)]
    for i in range(segs):
        ni = (i + 1) % segs
        f = tmp.faces.new((b_ring[i], b_ring[ni], t_ring[ni], t_ring[i]))
        f.smooth = smooth
    tmp.faces.new(list(reversed(b_ring))).smooth = False
    tmp.faces.new(t_ring).smooth = False
    _merge_bmesh(bm, tmp)


def add_extruded_poly_xy(bm, pts_xy, z0, z1):
    """Extruye un polígono cerrado 2D (x, y) de z0 a z1 con normales hacia afuera."""
    if len(pts_xy) < 3 or z1 - z0 <= 1e-5:
        return
    area = 0.0
    n = len(pts_xy)
    for i in range(n):
        xa, ya = pts_xy[i]
        xb, yb = pts_xy[(i + 1) % n]
        area += xa * yb - xb * ya
    pts = list(pts_xy) if area > 0 else list(reversed(pts_xy))

    tmp = bmesh.new()
    bot = [tmp.verts.new((x, y, z0)) for x, y in pts]
    top = [tmp.verts.new((x, y, z1)) for x, y in pts]
    tmp.faces.new(list(reversed(bot))).smooth = False
    tmp.faces.new(top).smooth = False
    for i in range(n):
        ni = (i + 1) % n
        tmp.faces.new((bot[i], bot[ni], top[ni], top[i])).smooth = False
    _merge_bmesh(bm, tmp)


def add_front_chamfered_plaque(bm, x0, x1, y_back, y_front, z0, z1, chamfer=0.022):
    """Placa rectangular escultórica mirando a -Y (glTF +Z) con bisel perimetral
    nítido a 45° en sus 4 aristas frontales (10 quads -> 20 tris, 0 degenerados).
    """
    w = x1 - x0
    h = z1 - z0
    d = y_back - y_front
    if w <= 1e-4 or h <= 1e-4 or d <= 1e-4:
        return
    c = min(chamfer, w * 0.22, h * 0.22, d * 0.42)
    if c <= 1e-4:
        add_box_bounds(bm, x0, x1, y_front, y_back, z0, z1)
        return

    y_mid = y_front + c
    tmp = bmesh.new()
    b0 = tmp.verts.new((x0, y_back, z0))
    b1 = tmp.verts.new((x1, y_back, z0))
    b2 = tmp.verts.new((x1, y_back, z1))
    b3 = tmp.verts.new((x0, y_back, z1))

    m0 = tmp.verts.new((x0, y_mid, z0))
    m1 = tmp.verts.new((x1, y_mid, z0))
    m2 = tmp.verts.new((x1, y_mid, z1))
    m3 = tmp.verts.new((x0, y_mid, z1))

    f0 = tmp.verts.new((x0 + c, y_front, z0 + c))
    f1 = tmp.verts.new((x1 - c, y_front, z0 + c))
    f2 = tmp.verts.new((x1 - c, y_front, z1 - c))
    f3 = tmp.verts.new((x0 + c, y_front, z1 - c))

    # Caras orientadas hacia afuera (verificadas por regla de la mano derecha)
    faces = [
        (f0, f1, f2, f3),  # frente (-Y)
        (b3, b2, b1, b0),  # dorso (+Y)
        (b0, b1, m1, m0),  # costado inferior (-Z)
        (b1, b2, m2, m1),  # costado derecho (+X)
        (b2, b3, m3, m2),  # costado superior (+Z)
        (b3, b0, m0, m3),  # costado izquierdo (-X)
        (m0, m1, f1, f0),  # bisel inferior
        (m1, m2, f2, f1),  # bisel derecho
        (m2, m3, f3, f2),  # bisel superior
        (m3, m0, f0, f3),  # bisel izquierdo
    ]
    for verts in faces:
        tmp.faces.new(verts).smooth = False
    _merge_bmesh(bm, tmp, smooth=False)


def add_curved_arm_xz(bm, cx, cy, pts_uz, rad, rot_z=0.0, segs=6):
    """Barrido tubular limpio en plano local (u, z) rotado por rot_z para brazos curvos de farol."""
    if len(pts_uz) < 2 or rad <= 1e-4:
        return
    cs, sn = math.cos(rot_z), math.sin(rot_z)
    tmp = bmesh.new()
    rings = []
    n_pts = len(pts_uz)
    for k, (u, z) in enumerate(pts_uz):
        if k == 0:
            du = pts_uz[1][0] - u
            dz = pts_uz[1][1] - z
        elif k == n_pts - 1:
            du = u - pts_uz[k - 1][0]
            dz = z - pts_uz[k - 1][1]
        else:
            du = pts_uz[k + 1][0] - pts_uz[k - 1][0]
            dz = pts_uz[k + 1][1] - pts_uz[k - 1][1]
        ln = math.hypot(du, dz)
        if ln < 1e-6:
            du, dz = 1.0, 0.0
        else:
            du, dz = du / ln, dz / ln
        # Normal en el plano (u, z) y binormal en v
        nu, nz = -dz, du
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            lu = u + rad * ca * nu
            lv = rad * sa
            lz = z + rad * ca * nz
            wx = cx + lu * cs - lv * sn
            wy = cy + lu * sn + lv * cs
            ring.append(tmp.verts.new((wx, wy, lz)))
        rings.append(ring)

    for k in range(n_pts - 1):
        r0 = rings[k]
        r1 = rings[k + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            f = tmp.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            f.smooth = True
    tmp.faces.new(list(reversed(rings[0]))).smooth = False
    tmp.faces.new(rings[-1]).smooth = False
    _merge_bmesh(bm, tmp)


def add_hex_lantern(bm_iron, bm_glass, cx, cy, z_base, scale=1.0):
    """Linterna hexagonal clásica de farol barranquillero (foto-1 y foto-2)."""
    s = scale
    # Copa inferior moldeada
    add_cyl(bm_iron, cx, cy, z_base, z_base + 0.09 * s, 0.045 * s, 0.105 * s, segs=6, smooth=False)
    # Cuerpo hexagonal acristalado ahusado hacia arriba
    z_g0 = z_base + 0.09 * s
    z_g1 = z_g0 + 0.34 * s
    add_cyl(bm_glass, cx, cy, z_g0, z_g1, 0.095 * s, 0.145 * s, segs=6, smooth=False)
    # 6 aristas metálicas de la linterna
    for i in range(6):
        a = 2.0 * math.pi * i / 6.0
        ca, sa = math.cos(a), math.sin(a)
        # Montante inclinado como barra estrecha entre borde inferior y superior
        pts = [(0.102 * s, z_g0), (0.152 * s, z_g1)]
        add_curved_arm_xz(bm_iron, cx, cy, pts, rad=0.013 * s, rot_z=a, segs=4)
    # Cornisa hexagonal + cubierta piramidal + remate finial
    add_cyl(bm_iron, cx, cy, z_g1, z_g1 + 0.04 * s, 0.165 * s, 0.175 * s, segs=6, smooth=False)
    add_cyl(bm_iron, cx, cy, z_g1 + 0.04 * s, z_g1 + 0.18 * s, 0.168 * s, 0.042 * s, segs=6, smooth=False)
    add_cyl(bm_iron, cx, cy, z_g1 + 0.18 * s, z_g1 + 0.28 * s, 0.028 * s, 0.012 * s, segs=6, smooth=True)


def build_twin_plaza_lamp(pc, part_name, cx, cy, z_ground, rot_z=0.0, evidence="documented"):
    """Farol patrimonial de doble brazo en hierro fundido verde oscuro (foto-1 y foto-2)."""
    bm_ir = pc.get(part_name, "farol_hierro", "context", evidence)
    bm_gl = pc.get(part_name, "farol_vidrio", "context", evidence)

    # Pedestal acampanado de hierro fundido con molduras torneadas
    add_cyl(bm_ir, cx, cy, z_ground,        z_ground + 0.07, 0.21, 0.19, segs=10, smooth=False)
    add_cyl(bm_ir, cx, cy, z_ground + 0.07, z_ground + 0.28, 0.17, 0.115, segs=10, smooth=True)
    add_cyl(bm_ir, cx, cy, z_ground + 0.28, z_ground + 0.36, 0.125, 0.095, segs=10, smooth=True)
    # Fuste ahusado esbelto con anillo intermedio y collarín superior
    add_cyl(bm_ir, cx, cy, z_ground + 0.36, z_ground + 1.55, 0.088, 0.068, segs=10, smooth=True)
    add_cyl(bm_ir, cx, cy, z_ground + 1.52, z_ground + 1.62, 0.086, 0.086, segs=10, smooth=True)
    add_cyl(bm_ir, cx, cy, z_ground + 1.62, z_ground + 3.02, 0.066, 0.052, segs=10, smooth=True)
    # Capitel y nudo central de arranque de brazos
    add_cyl(bm_ir, cx, cy, z_ground + 2.98, z_ground + 3.16, 0.078, 0.088, segs=10, smooth=True)
    add_cyl(bm_ir, cx, cy, z_ground + 3.16, z_ground + 3.28, 0.056, 0.020, segs=8, smooth=True)

    # Dos brazos curvos simétricos con voluta de apoyo y dos linternas hexagonales
    cs, sn = math.cos(rot_z), math.sin(rot_z)
    z_arm0 = z_ground + 3.06
    for side in (-1.0, 1.0):
        pts_arm = [
            (0.04 * side, z_arm0),
            (0.18 * side, z_arm0 + 0.05),
            (0.35 * side, z_arm0 + 0.13),
            (0.47 * side, z_arm0 + 0.23),
            (0.51 * side, z_arm0 + 0.32),
        ]
        add_curved_arm_xz(bm_ir, cx, cy, pts_arm, rad=0.028, rot_z=rot_z, segs=6)
        # Ménsula inferior sutil bajo el brazo
        pts_brace = [
            (0.05 * side, z_arm0 - 0.14),
            (0.18 * side, z_arm0 - 0.05),
            (0.32 * side, z_arm0 + 0.08),
        ]
        add_curved_arm_xz(bm_ir, cx, cy, pts_brace, rad=0.018, rot_z=rot_z, segs=5)
        lx = cx + (0.51 * side) * cs
        ly = cy + (0.51 * side) * sn
        add_hex_lantern(bm_ir, bm_gl, lx, ly, z_arm0 + 0.31, scale=1.0)


def build_rooftop_mast(pc, part_name, cx, cy, z_base, height,
                       n_panels=0, has_crossarm=False, has_tripod=False,
                       has_drum=False, evidence="documented"):
    """Mástil técnico de acero galvanizado en azotea (documentado en foto-1 y foto-2)."""
    bm_me = pc.get(part_name, "antena_metal", "building", evidence)
    bm_co = pc.get(part_name, "concreto_osc", "building", evidence)

    # Dado de anclaje en concreto sobre la losa de azotea
    add_box_bounds(bm_co, cx - 0.20, cx + 0.20, cy - 0.20, cy + 0.20, z_base, z_base + 0.18)
    # Mástil vertical galvanizado
    r_bot = 0.048 if (n_panels > 0 or has_tripod) else 0.036
    r_top = 0.034 if (n_panels > 0 or has_tripod) else 0.022
    add_cyl(bm_me, cx, cy, z_base + 0.16, z_base + height, r_bot, r_top, segs=8, smooth=True)

    # Trípode tubular de soporte en la base (mástiles principales de foto-1)
    if has_tripod:
        for i in range(3):
            a = 2.0 * math.pi * i / 3.0 + 0.4
            pts = [(0.34, z_base + 0.10), (0.04, z_base + 1.05)]
            add_curved_arm_xz(bm_me, cx, cy, pts, rad=0.022, rot_z=a, segs=5)

    # Barras sectoriales verticales de telecomunicaciones en soporte paralelo
    if n_panels > 0:
        z_p0 = z_base + height - 1.55
        z_p1 = z_base + height - 0.25
        for i in range(n_panels):
            a = 2.0 * math.pi * i / max(n_panels, 2) + (0.35 if n_panels == 2 else 0.0)
            off = 0.18
            px = cx + off * math.cos(a)
            py = cy + off * math.sin(a)
            add_box(bm_me, px, py, (z_p0 + z_p1) * 0.5, 0.095, 0.065, z_p1 - z_p0, rot_z=a)
            # Dos abrazaderas horizontales de sujeción al mástil
            for zb in (z_p0 + 0.22, z_p1 - 0.22):
                bx = cx + off * 0.5 * math.cos(a)
                by = cy + off * 0.5 * math.sin(a)
                add_box(bm_me, bx, by, zb, off, 0.036, 0.036, rot_z=a)

    # Cruceta horizontal / H-frame
    if has_crossarm:
        z_ca = z_base + height - 0.85
        add_box(bm_me, cx, cy, z_ca, 0.72, 0.045, 0.045)
        for sx in (-0.34, 0.34):
            add_cyl(bm_me, cx + sx, cy, z_ca - 0.28, z_ca + 0.42, 0.022, 0.018, segs=6, smooth=True)

    # Tambor de microondas compacto
    if has_drum:
        z_dr = z_base + height - 0.95
        add_box(bm_me, cx + 0.15, cy - 0.06, z_dr, 0.24, 0.24, 0.22, bevel=0.03)


# ==============================================================================
# CONSTRUCCIÓN COMPLETA DEL EDIFICIO DE LA CAJA AGRARIA
# ==============================================================================

def build_caja_agraria():
    pc = PartCollector()

    # ------------------------------------------------------------------
    # DIMENSIONES PRINCIPALES (proporción W/H = 15.80 / 21.60 = 0.731,
    # fiel a photo-2.jpg ~0.736; 8 niveles nervados + basamento + corona
    # escalonada en 2 peldaños sobre el costado +X documentado)
    # ------------------------------------------------------------------
    X_MIN, X_MAX = -7.90, +7.90      # Ancho total 15.80 m
    X_STEP2 = +5.30                  # Inicio peldaño intermedio (X = +5.30 .. +6.55)
    X_STEP1 = +6.55                  # Inicio peldaño exterior sobre costado nervado (+6.55 .. +7.90)
    X_FLANK_BACK = +6.92             # Plano interior del acristalamiento rehundido del costado +X

    Y_FRONT = -3.80                  # Cara estructural frontal (glTF +Z = +3.80 m)
    Y_BACK  = +7.00                  # Cara posterior neutra (glTF -Z = -7.00 m); fondo total 10.80 m
    Y_FLANK_0 = -3.20                # Arranque de la logia nervada tras la esquina frontal
    Y_FLANK_1 = +6.52                # Fin de la logia nervada antes de la pilastra trasera

    Z_PLAZA = 0.24                   # Cota superior de la plazoleta elevada
    Z_PLINTH_TOP = 1.96              # Remate del zócalo liso inferior bajo la dilatación oscura
    Z_REVEAL_TOP = 2.22              # Techo de la dilatación oscura / base del muro-relieve
    Z_SLAB_START = 2.40              # Primera losa volada del costado nervado
    FLOOR_H = 2.00                   # Altura típica de entrepiso (8 niveles -> 2.40 a 18.40 m)
    N_TIERS = 8                      # 8 niveles nervados -> 9 losas horizontales voladas (foto-1!)
    SLAB_T = 0.36                    # Espesor de cada losa horizontal volada

    Z_STEP1_TOP = 18.88              # Corona del peldaño exterior (sobre la 9ª losa)
    Z_STEP2_TOP = 20.25              # Corona del peldaño intermedio
    Z_MAIN_TOP  = 21.60              # Corona principal del muro-relieve ciego

    Z_ROOF_MAIN  = 20.78             # Losa de cubierta principal bajo el pretil
    Z_ROOF_STEP2 = 19.62             # Losa terraza peldaño intermedio
    Z_ROOF_STEP1 = 18.40             # Losa terraza peldaño exterior (9ª losa)

    # ------------------------------------------------------------------
    # 1. MASA MODERNISTA NEUTRA DE LA TORRE (caras no fotografiadas: -X, -Z)
    #    Strict curatorial honesty: sin fachada Paseo Bolívar inventada!
    # ------------------------------------------------------------------
    p_core = "Torre neutra modernista"
    bm_core = pc.get(p_core, "torre_neutra", "building", "evocative")
    bm_cop_inf = pc.get(p_core, "concreto_osc", "building", "inferred")
    bm_par_inf = pc.get(p_core, "piedra_marco", "building", "inferred")

    # Cuerpo principal de la torre (X = -7.90 .. +5.30, Z = 0.00 .. Z_ROOF_MAIN)
    # Nota: arranca en Z = 0.00 para apoyo hermético y sin holgura bajo la plaza.
    add_box_bounds(bm_core, X_MIN, X_STEP2, Y_FRONT, Y_BACK, 0.00, Z_ROOF_MAIN)

    # Cuerpo del peldaño intermedio (X = +5.30 .. +6.55, Z = 0.00 .. Z_ROOF_STEP2)
    add_box_bounds(bm_core, X_STEP2, X_STEP1, Y_FRONT, Y_BACK, 0.00, Z_ROOF_STEP2)

    # Franja estructural trasera al acristalamiento del costado +X (X = +6.55 .. X_FLANK_BACK)
    add_box_bounds(bm_core, X_STEP1, X_FLANK_BACK, Y_FRONT, Y_BACK, 0.00, Z_ROOF_STEP1)

    # Retorno sólido frontal del costado +X tras la esquina de piedra (Y = -3.80 .. -3.20)
    add_box_bounds(bm_core, X_FLANK_BACK, X_MAX, Y_FRONT, Y_FLANK_0, 0.00, Z_STEP1_TOP)

    # Pilastra esquinera trasera sólida en el costado +X (visible al borde izquierdo de crop_flank.jpg!)
    add_box_bounds(bm_core, X_FLANK_BACK, X_MAX, Y_FLANK_1, Y_BACK, 0.00, Z_STEP1_TOP)

    # Zócalo discreto y limpio en las caras no fotografiadas (-X y +Y) para continuidad basal
    add_box_bounds(bm_cop_inf, X_MIN - 0.03, X_MIN + 0.01, Y_FRONT + 0.02, Y_BACK + 0.03, 0.00, 0.42)
    add_box_bounds(bm_cop_inf, X_MIN + 0.01, X_MAX + 0.03, Y_BACK - 0.01, Y_BACK + 0.03, 0.00, 0.42)

    # Pretiles y cubiertas planas neutras del volumen principal (sin solapes en esquinas!)
    par_t = 0.34
    # Losa principal de azotea (interior limpio entre pretiles)
    add_box_bounds(bm_cop_inf, X_MIN + par_t, X_STEP2 - par_t, Y_FRONT + par_t, Y_BACK - par_t,
                   Z_ROOF_MAIN, Z_ROOF_MAIN + 0.08)
    # Pretil izquierdo (-X) desde detrás del muro frontal hasta el pretil posterior
    add_box_bounds(bm_core, X_MIN, X_MIN + par_t, Y_FRONT + par_t, Y_BACK - par_t,
                   Z_ROOF_MAIN, Z_MAIN_TOP)
    # Pretil derecho del cuerpo principal (en X_STEP2, mirando sobre la terraza Step 2)
    add_box_bounds(bm_core, X_STEP2 - par_t, X_STEP2, Y_FRONT + par_t, Y_BACK - par_t,
                   Z_ROOF_MAIN, Z_MAIN_TOP)
    # Pretil posterior continuo del cuerpo principal (Y_BACK - par_t .. Y_BACK)
    add_box_bounds(bm_core, X_MIN, X_STEP2, Y_BACK - par_t, Y_BACK,
                   Z_ROOF_MAIN, Z_MAIN_TOP)
    # Pretil frontal interno del cuerpo principal (respalda la corona del muro-relieve)
    add_box_bounds(bm_core, X_MIN, X_STEP2, Y_FRONT, Y_FRONT + par_t,
                   Z_ROOF_MAIN, Z_MAIN_TOP)

    # Albardillas perimetrales limpias de los pretiles laterales y posterior (inferred)
    add_box_bounds(bm_par_inf, X_MIN - 0.05, X_MIN + par_t + 0.04, Y_FRONT + par_t, Y_BACK - par_t,
                   Z_MAIN_TOP, Z_MAIN_TOP + 0.16, bevel=0.018)
    add_box_bounds(bm_par_inf, X_STEP2 - par_t - 0.04, X_STEP2 + 0.05, Y_FRONT + par_t, Y_BACK - par_t,
                   Z_MAIN_TOP, Z_MAIN_TOP + 0.16, bevel=0.018)
    add_box_bounds(bm_par_inf, X_MIN - 0.05, X_STEP2 + 0.05, Y_BACK - par_t - 0.04, Y_BACK + 0.05,
                   Z_MAIN_TOP, Z_MAIN_TOP + 0.16, bevel=0.018)

    # Cubierta y pretil posterior de los peldaños Step 2 y Step 1
    add_box_bounds(bm_cop_inf, X_STEP2, X_STEP1 - 0.10, Y_FRONT + par_t, Y_BACK - par_t,
                   Z_ROOF_STEP2, Z_ROOF_STEP2 + 0.06)
    add_box_bounds(bm_core, X_STEP2, X_STEP1, Y_BACK - par_t, Y_BACK,
                   Z_ROOF_STEP2, Z_STEP2_TOP)
    add_box_bounds(bm_core, X_STEP2, X_STEP1, Y_FRONT, Y_FRONT + par_t,
                   Z_ROOF_STEP2, Z_STEP2_TOP)
    add_box_bounds(bm_par_inf, X_STEP2 + 0.05, X_STEP1 + 0.04, Y_BACK - par_t - 0.04, Y_BACK + 0.05,
                   Z_STEP2_TOP, Z_STEP2_TOP + 0.14, bevel=0.015)

    # Terraza de cubierta del peldaño exterior (Step 1) sobre el costado nervado
    add_box_bounds(bm_cop_inf, X_STEP1, X_MAX - 0.24, Y_FLANK_0, Y_FLANK_1,
                   Z_ROOF_STEP1 + SLAB_T, Z_ROOF_STEP1 + SLAB_T + 0.05)
    add_box_bounds(bm_core, X_STEP1, X_MAX, Y_BACK - par_t, Y_BACK,
                   Z_ROOF_STEP1, Z_STEP1_TOP)
    add_box_bounds(bm_core, X_STEP1, X_MAX, Y_FRONT, Y_FRONT + par_t,
                   Z_ROOF_STEP1, Z_STEP1_TOP)
    add_box_bounds(bm_par_inf, X_STEP1 + 0.04, X_MAX + 0.04, Y_BACK - par_t - 0.04, Y_BACK + 0.05,
                   Z_STEP1_TOP, Z_STEP1_TOP + 0.14, bevel=0.015)

    # ------------------------------------------------------------------
    # 2. MONUMENTAL MURO-RELIEVE MODULAR DE PLACAS DE PIEDRA (+Z glTF / -Y Blender)
    #    Evidencia: documented (photo-1.jpg y photo-2.jpg)
    # ------------------------------------------------------------------
    p_base = "Basamento y dilatación basal del muro ciego"
    bm_bas_w = pc.get(p_base, "zocalo_base", "building", "documented")
    bm_bas_d = pc.get(p_base, "metal_osc", "building", "documented")
    bm_bas_s = pc.get(p_base, "piedra_marco", "building", "documented")

    # Basamento liso claro en planta baja (documentado en photo-2.jpg: Z = 0.00 .. 1.96 m)
    # Ligeramente retranqueado bajo el voladizo del muro-relieve para generar una sombra basal real
    add_box_bounds(bm_bas_w, X_MIN + 0.04, X_MAX - 0.04, Y_FRONT - 0.04, Y_FRONT + 0.04, 0.00, Z_PLINTH_TOP)
    # Guardapolvo/zócalo rasante de piedra oscura en el encuentro con la plazoleta
    add_box_bounds(bm_bas_d, X_MIN + 0.02, X_MAX - 0.02, Y_FRONT - 0.07, Y_FRONT - 0.03, 0.00, Z_PLAZA + 0.14)
    # Dilatación oscura profundamente rehundida bajo el paño monumental de piedra (Z = 1.96 .. 2.22 m)
    add_box_bounds(bm_bas_d, X_MIN + 0.06, X_MAX - 0.06, Y_FRONT + 0.02, Y_FRONT + 0.14, Z_PLINTH_TOP, Z_REVEAL_TOP)
    # Botaguas / repisa volada de piedra caliza que lanza el muro-relieve (Z = 2.22 .. 2.38 m)
    add_box_bounds(bm_bas_s, X_MIN - 0.04, X_MAX + 0.04, Y_FRONT - 0.34, Y_FRONT + 0.04,
                   Z_REVEAL_TOP, Z_REVEAL_TOP + 0.16, bevel=0.024)

    # Marco perimetral biselado y lecho de sombra del muro-relieve
    p_frame = "Marco biselado y albardilla del muro-relieve"
    bm_fr_s = pc.get(p_frame, "piedra_marco", "building", "documented")
    bm_fr_j = pc.get(p_frame, "piedra_junta", "building", "documented")

    # Aristas verticales biseladas a 45° en ambos bordes exteriores (-X y +X)
    EDGE_W = 0.28
    CH_COR = 0.085
    Y_FRAME_OUT = Y_FRONT - 0.28
    # Pilastra esquinera izquierda (-X) con chaflán limpio
    pts_left_corner = [
        (X_MIN + CH_COR, Y_FRAME_OUT),
        (X_MIN + EDGE_W, Y_FRAME_OUT),
        (X_MIN + EDGE_W, Y_FRONT + 0.04),
        (X_MIN - 0.02,   Y_FRONT + 0.04),
        (X_MIN - 0.02,   Y_FRAME_OUT + CH_COR),
    ]
    add_extruded_poly_xy(bm_fr_s, pts_left_corner, Z_REVEAL_TOP + 0.16, Z_MAIN_TOP)
    # Pilastra esquinera derecha (+X, junto al costado nervado) con chaflán limpio
    pts_right_corner = [
        (X_MAX - EDGE_W, Y_FRAME_OUT),
        (X_MAX - CH_COR, Y_FRAME_OUT),
        (X_MAX + 0.02,   Y_FRAME_OUT + CH_COR),
        (X_MAX + 0.02,   Y_FRONT + 0.04),
        (X_MAX - EDGE_W, Y_FRONT + 0.04),
    ]
    add_extruded_poly_xy(bm_fr_s, pts_right_corner, Z_REVEAL_TOP + 0.16, Z_STEP1_TOP)

    # Lecho continuo de juntas oscuras detrás de las placas (en los 3 tramos de altura)
    Y_BED_FRONT = Y_FRONT - 0.11
    add_box_bounds(bm_fr_j, X_MIN + EDGE_W, X_STEP2, Y_BED_FRONT, Y_FRONT - 0.01,
                   Z_REVEAL_TOP + 0.16, Z_MAIN_TOP - 0.04)
    add_box_bounds(bm_fr_j, X_STEP2, X_STEP1, Y_BED_FRONT, Y_FRONT - 0.01,
                   Z_REVEAL_TOP + 0.16, Z_STEP2_TOP - 0.04)
    add_box_bounds(bm_fr_j, X_STEP1, X_MAX - EDGE_W, Y_BED_FRONT, Y_FRONT - 0.01,
                   Z_REVEAL_TOP + 0.16, Z_STEP1_TOP - 0.04)

    # Albardilla de remate escalonada de piedra sobre el muro-relieve (corona principal + 2 peldaños)
    add_box_bounds(bm_fr_s, X_MIN - 0.06, X_STEP2 + 0.06, Y_FRONT - 0.38, Y_FRONT + par_t + 0.04,
                   Z_MAIN_TOP, Z_MAIN_TOP + 0.22, bevel=0.026)
    # Escalón vertical y remate del peldaño intermedio (Step 2)
    add_box_bounds(bm_fr_s, X_STEP2 - 0.02, X_STEP2 + 0.16, Y_FRONT - 0.30, Y_FRONT + 0.06,
                   Z_STEP2_TOP, Z_MAIN_TOP, bevel=0.02)
    add_box_bounds(bm_fr_s, X_STEP2 + 0.04, X_STEP1 + 0.06, Y_FRONT - 0.38, Y_FRONT + par_t + 0.04,
                   Z_STEP2_TOP, Z_STEP2_TOP + 0.20, bevel=0.024)
    # Escalón vertical y remate del peldaño exterior (Step 1)
    add_box_bounds(bm_fr_s, X_STEP1 - 0.02, X_STEP1 + 0.16, Y_FRONT - 0.30, Y_FRONT + 0.06,
                   Z_STEP1_TOP, Z_STEP2_TOP, bevel=0.02)
    add_box_bounds(bm_fr_s, X_STEP1 + 0.04, X_MAX + 0.06, Y_FRONT - 0.38, Y_FRONT + par_t + 0.04,
                   Z_STEP1_TOP, Z_STEP1_TOP + 0.20, bevel=0.024)

    # Parámetros de la retícula vertical del mosaico (26 columnas) para alinear
    # herméticamente las dos aberturas técnicas con las juntas verticales reales!
    X_MOS_0 = X_MIN + EDGE_W + 0.03
    X_MOS_1 = X_MAX - EDGE_W - 0.03
    N_COLS = 26
    col_pitch = (X_MOS_1 - X_MOS_0) / N_COLS
    GAP_X = 0.034
    GAP_Z = 0.032
    Z_MOS_BOT = Z_REVEAL_TOP + 0.18

    # Dos pequeñas aberturas técnicas superiores documentadas en photo-1 y photo-2
    # alineadas con exactitud de cantería a las columnas del mosaico (col 3-4 y col 0):
    p_vents = "Respiraderos técnicos altos del muro ciego"
    bm_vt_g = pc.get(p_vents, "vidrio_sombra", "building", "documented")
    bm_vt_m = pc.get(p_vents, "metal_osc", "building", "documented")
    bm_vt_s = pc.get(p_vents, "piedra_marco", "building", "documented")

    v1_x0 = X_MOS_0 + 3 * col_pitch + 0.05
    v1_x1 = X_MOS_0 + 5 * col_pitch - GAP_X - 0.05
    v2_x0 = X_MOS_0 + 0 * col_pitch + 0.08
    v2_x1 = X_MOS_0 + 1 * col_pitch - GAP_X - 0.08
    vent1 = (v1_x0, v1_x1, 20.48, 21.18)  # ventanuco técnico cuadrado con cruz metálica (2 columnas)
    vent2 = (v2_x0, v2_x1, 19.72, 20.52)  # rendija vertical cercana a la esquina (1 columna)
    for (vx0, vx1, vz0, vz1), is_cross in ((vent1, True), (vent2, False)):
        # Marco de derrame en piedra + vidrio oscuro rehundido + carpintería metálica
        add_box_bounds(bm_vt_s, vx0 - 0.05, vx1 + 0.05, Y_FRONT - 0.25, Y_FRONT - 0.08, vz1, vz1 + 0.055)
        add_box_bounds(bm_vt_s, vx0 - 0.05, vx1 + 0.05, Y_FRONT - 0.25, Y_FRONT - 0.08, vz0 - 0.055, vz0)
        add_box_bounds(bm_vt_s, vx0 - 0.05, vx0, Y_FRONT - 0.25, Y_FRONT - 0.08, vz0, vz1)
        add_box_bounds(bm_vt_s, vx1, vx1 + 0.05, Y_FRONT - 0.25, Y_FRONT - 0.08, vz0, vz1)
        add_box_bounds(bm_vt_g, vx0, vx1, Y_FRONT - 0.14, Y_FRONT - 0.06, vz0, vz1)
        if is_cross:
            vxm = (vx0 + vx1) * 0.5
            vzm = (vz0 + vz1) * 0.5
            add_box_bounds(bm_vt_m, vxm - 0.024, vxm + 0.024, Y_FRONT - 0.18, Y_FRONT - 0.12, vz0, vz1)
            add_box_bounds(bm_vt_m, vx0, vx1, Y_FRONT - 0.18, Y_FRONT - 0.12, vzm - 0.024, vzm + 0.024)
        else:
            for k in range(3):
                zl = vz0 + (vz1 - vz0) * (k + 1) / 4.0
                add_box_bounds(bm_vt_m, vx0, vx1, Y_FRONT - 0.18, Y_FRONT - 0.12, zl - 0.02, zl + 0.02)

    # Mosaico denso irregular de ~560 placas rectangulares verticales biseladas
    # (3 tonalidades naturales de caliza/travertino + relieves profundos y sub-teselas rehundidas)
    p_mosaic = "Mosaico escultórico de placas de piedra"
    bm_pl_c = pc.get(p_mosaic, "piedra_clara", "building", "documented")
    bm_pl_m = pc.get(p_mosaic, "piedra_media", "building", "documented")
    bm_pl_g = pc.get(p_mosaic, "piedra_gris",  "building", "documented")

    rng = random.Random(1961)

    height_choices = (0.74, 0.92, 1.10, 1.28)
    depth_levels = (0.055, 0.105, 0.155, 0.210, 0.265)

    def clip_intervals_around_vents(px0, px1, pz0, pz1):
        """Recorta verticalmente una placa alrededor de las dos aberturas técnicas
        documentadas para que el mosaico ajuste herméticamente sin huecos vacíos."""
        segs = [(pz0, pz1)]
        for (vx0, vx1, vz0, vz1) in (vent1, vent2):
            if px1 <= vx0 - 0.05 or px0 >= vx1 + 0.05:
                continue
            vz_lo = vz0 - 0.075
            vz_hi = vz1 + 0.075
            next_segs = []
            for a, b in segs:
                if b <= vz_lo or a >= vz_hi:
                    next_segs.append((a, b))
                else:
                    if a < vz_lo - 0.10:
                        next_segs.append((a, vz_lo))
                    if b > vz_hi + 0.10:
                        next_segs.append((vz_hi, b))
            segs = next_segs
        return segs

    for c in range(N_COLS):
        cx0 = X_MOS_0 + c * col_pitch
        cx1 = cx0 + col_pitch - GAP_X
        col_mid = (cx0 + cx1) * 0.5

        # Techo escalonado exacto según la columna
        if col_mid < X_STEP2 - 0.04:
            z_cap = Z_MAIN_TOP - 0.05
        elif col_mid < X_STEP1 - 0.04:
            z_cap = Z_STEP2_TOP - 0.05
        else:
            z_cap = Z_STEP1_TOP - 0.05

        # Desfase vertical inicial pseudoaleatorio por columna (aparejo vertical vivo, nunca monótono!)
        first_h = 0.44 + ((c * 37) % 11) * 0.068
        z_cur = Z_MOS_BOT
        row_idx = 0

        while z_cur < z_cap - 0.22:
            if row_idx == 0:
                ph = first_h
            else:
                ph = rng.choice(height_choices)
            pz0 = z_cur
            pz1 = min(z_cur + ph, z_cap)
            # Evitar franja residual demasiado delgada al llegar a la cornisa
            if z_cap - pz1 < 0.28:
                pz1 = z_cap

            z_cur = pz1 + GAP_Z
            row_idx += 1

            sub_z_ranges = clip_intervals_around_vents(cx0, cx1, pz0, pz1)
            for sz0, sz1 in sub_z_ranges:
                # Relieve escultórico modulado por onda orgánica suave + variación local
                u_norm = (col_mid - X_MIN) / (X_MAX - X_MIN)
                v_norm = (sz0 - Z_MOS_BOT) / (Z_MAIN_TOP - Z_MOS_BOT)
                wave = (
                    0.50
                    + 0.27 * math.sin(u_norm * 5.2 + v_norm * 3.1)
                    + 0.19 * math.cos(u_norm * 9.5 - v_norm * 6.4)
                    + (rng.random() - 0.5) * 0.46
                )
                d_idx = max(0, min(len(depth_levels) - 1, int(wave * len(depth_levels))))
                proj = depth_levels[d_idx]

                # Acentuación orgánica de placas más grises/rehundidas hacia bordes y tercio superior
                # (fiel a la lectura escultórica y pátina de photo-1.jpg y photo-2.jpg)
                edge_dist = min(u_norm, 1.0 - u_norm)
                weather_bias = 0.0
                if edge_dist < 0.14:
                    weather_bias += 0.24
                if v_norm > 0.78:
                    weather_bias += 0.16

                tone_roll = rng.random() + weather_bias * 0.45
                is_subdivided = (sz1 - sz0 > 0.62) and (rng.random() < (0.09 + weather_bias * 0.28))

                if is_subdivided:
                    # Bolsillo escultórico rehundido subdividido en 2 sub-placas apiladas a distinta
                    # profundidad (genera micro-sombras arquitectónicas puras sin trazos artificiales!)
                    z_mid = sz0 + (sz1 - sz0) * rng.uniform(0.42, 0.58)
                    p_low = rng.choice((0.045, 0.075))
                    p_hi  = rng.choice((0.095, 0.145))
                    bm_a = bm_pl_g if rng.random() < 0.65 else bm_pl_m
                    bm_b = bm_pl_m if rng.random() < 0.55 else bm_pl_c
                    add_front_chamfered_plaque(
                        bm_a, cx0, cx1, Y_BED_FRONT + 0.02, Y_BED_FRONT - p_low,
                        sz0, z_mid - 0.018, chamfer=0.018
                    )
                    add_front_chamfered_plaque(
                        bm_b, cx0, cx1, Y_BED_FRONT + 0.02, Y_BED_FRONT - p_hi,
                        z_mid + 0.018, sz1, chamfer=0.018
                    )
                else:
                    if tone_roll < 0.52:
                        bm_target = bm_pl_c
                    elif tone_roll < 0.84:
                        bm_target = bm_pl_m
                    else:
                        bm_target = bm_pl_g
                    y_front = Y_BED_FRONT - proj
                    add_front_chamfered_plaque(
                        bm_target, cx0, cx1, Y_BED_FRONT + 0.02, y_front, sz0, sz1, chamfer=0.022
                    )

    # ------------------------------------------------------------------
    # 3. COSTADO NERVADO DE HORMIGÓN (+X, evidence="documented", crop_flank.jpg!)
    #    9 losas horizontales voladas biseladas, 8 costillas verticales profundas
    #    por nivel, 7 crujías con acristalamiento oscuro rehundido y galería alta.
    # ------------------------------------------------------------------
    p_flank = "Costado nervado de losas y costillas de hormigón"
    bm_fl_l = pc.get(p_flank, "concreto_losa", "building", "documented")
    bm_fl_r = pc.get(p_flank, "concreto_rib",  "building", "documented")
    bm_fl_o = pc.get(p_flank, "concreto_osc",  "building", "documented")
    bm_fl_g = pc.get(p_flank, "vidrio_sombra", "building", "documented")
    bm_fl_m = pc.get(p_flank, "metal_osc",     "building", "documented")

    N_BAYS = 7
    flank_span = Y_FLANK_1 - Y_FLANK_0       # 9.72 m
    bay_len = flank_span / N_BAYS            # 1.389 m
    RIB_T = 0.22                             # Espesor de cada costilla vertical
    X_SLAB_OUT = X_MAX + 0.06                # Vuelo nítido de las losas (+7.96 m)
    X_RIB_OUT  = X_MAX - 0.12                # Costillas ligeramente retranqueadas tras la nariz de losa!

    # Basamento profundamente rehundido del costado +X bajo la 1ª losa volada (crop_flank.jpg!)
    add_box_bounds(bm_fl_g, X_FLANK_BACK - 0.02, X_FLANK_BACK + 0.04, Y_FLANK_0, Y_FLANK_1,
                   1.42, Z_SLAB_START - 0.02)
    add_box_bounds(bm_fl_o, X_FLANK_BACK - 0.02, X_FLANK_BACK + 0.12, Y_FLANK_0, Y_FLANK_1,
                   0.00, 1.42)
    # 8 pilares retranqueados de apoyo en planta baja (dejan volar la 1ª losa en sombra profunda)
    for i in range(N_BAYS + 1):
        ry = Y_FLANK_0 + i * bay_len
        ry0 = max(Y_FLANK_0, ry - RIB_T * 0.56)
        ry1 = min(Y_FLANK_1, ry + RIB_T * 0.56)
        add_box_bounds(bm_fl_o, X_FLANK_BACK + 0.04, X_RIB_OUT - 0.30, ry0, ry1,
                       0.00, Z_SLAB_START, bevel=0.02)

    # 9 losas horizontales voladas continuas (Z = 2.40, 4.40, ..., 18.40 m)
    for lvl in range(N_TIERS + 1):
        zs0 = Z_SLAB_START + lvl * FLOOR_H
        zs1 = zs0 + SLAB_T
        # Banda corrida de losa volada con nariz biselada nítida (crop_flank.jpg!)
        add_box_bounds(bm_fl_l, X_FLANK_BACK - 0.04, X_SLAB_OUT,
                       Y_FLANK_0 - 0.04, Y_FLANK_1 + 0.04,
                       zs0, zs1, bevel=0.035)
        # Botaguas / sombra sutil en el intradós de la losa
        add_box_bounds(bm_fl_o, X_FLANK_BACK + 0.06, X_SLAB_OUT - 0.14,
                       Y_FLANK_0, Y_FLANK_1,
                       zs0 - 0.035, zs0 + 0.005)

    # 8 pisos de costillas verticales profundas + 7 crujías acristaladas rehundidas por piso
    for lvl in range(N_TIERS):
        zb0 = Z_SLAB_START + lvl * FLOOR_H + SLAB_T
        zb1 = Z_SLAB_START + (lvl + 1) * FLOOR_H

        # 8 costillas verticales estructurales de hormigón por nivel
        for i in range(N_BAYS + 1):
            ry = Y_FLANK_0 + i * bay_len
            ry0 = max(Y_FLANK_0, ry - RIB_T * 0.5)
            ry1 = min(Y_FLANK_1, ry + RIB_T * 0.5)
            add_box_bounds(bm_fl_r, X_FLANK_BACK, X_RIB_OUT, ry0, ry1, zb0, zb1, bevel=0.022)

        # Banda acristalada rehundida con antepecho interior y carpintería metálica por crujía
        z_sill = zb0 + 0.34
        z_head = zb1 - 0.04
        for b in range(N_BAYS):
            by0 = Y_FLANK_0 + b * bay_len + (RIB_T * 0.5 if b > 0 else RIB_T * 0.5)
            by1 = Y_FLANK_0 + (b + 1) * bay_len - (RIB_T * 0.5)
            if by1 - by0 <= 0.15:
                continue
            # Antepecho bajo de hormigón dentro del casetón profundo
            add_box_bounds(bm_fl_r, X_FLANK_BACK - 0.02, X_FLANK_BACK + 0.14, by0, by1, zb0, z_sill)
            # Vidrio horizontal en sombra profunda
            add_box_bounds(bm_fl_g, X_FLANK_BACK - 0.02, X_FLANK_BACK + 0.06, by0, by1, z_sill, z_head)
            # Bastidor metálico oscuro (travesaño superior, alféizar, travesaño medio y 2 montantes)
            add_box_bounds(bm_fl_m, X_FLANK_BACK + 0.05, X_FLANK_BACK + 0.11, by0, by1, z_sill, z_sill + 0.045)
            add_box_bounds(bm_fl_m, X_FLANK_BACK + 0.05, X_FLANK_BACK + 0.11, by0, by1, z_head - 0.045, z_head)
            z_tr = z_sill + (z_head - z_sill) * 0.68
            add_box_bounds(bm_fl_m, X_FLANK_BACK + 0.05, X_FLANK_BACK + 0.10, by0, by1, z_tr - 0.02, z_tr + 0.02)
            for m_frac in (0.333, 0.667):
                ym = by0 + (by1 - by0) * m_frac
                add_box_bounds(bm_fl_m, X_FLANK_BACK + 0.05, X_FLANK_BACK + 0.10,
                               ym - 0.022, ym + 0.022, z_sill, z_head)

    # Franja retranqueada del peldaño intermedio sobre el costado +X (visible en crop_top_p1.jpg!)
    # Profundamente rehundida tras marco de hormigón y costillas (sobria y tectónica)
    z_att0 = Z_ROOF_STEP1 + SLAB_T + 0.04
    z_att1 = Z_STEP2_TOP - 0.24
    # Muro de cierre delantero y trasero del ático Step 2
    add_box_bounds(bm_fl_l, X_STEP1 - 0.35, X_STEP1 + 0.18, Y_FLANK_0 - 0.02, Y_FLANK_1 + 0.02,
                   z_att1, Z_STEP2_TOP, bevel=0.02)
    add_box_bounds(bm_fl_r, X_STEP1 - 0.35, X_STEP1 + 0.14, Y_FLANK_0 - 0.02, Y_FLANK_0 + 0.38,
                   z_att0, z_att1)
    add_box_bounds(bm_fl_r, X_STEP1 - 0.35, X_STEP1 + 0.14, Y_FLANK_1 - 0.38, Y_FLANK_1 + 0.02,
                   z_att0, z_att1)
    # Acristalamiento/celosía rehundido 0.36 m hacia adentro (X_STEP1 - 0.24)
    add_box_bounds(bm_fl_g, X_STEP1 - 0.28, X_STEP1 - 0.20, Y_FLANK_0 + 0.36, Y_FLANK_1 - 0.36,
                   z_att0 + 0.24, z_att1 - 0.04)
    add_box_bounds(bm_fl_r, X_STEP1 - 0.28, X_STEP1 + 0.02, Y_FLANK_0 + 0.36, Y_FLANK_1 - 0.36,
                   z_att0, z_att0 + 0.26)
    for i in range(1, N_BAYS):
        ry = Y_FLANK_0 + i * bay_len
        add_box_bounds(bm_fl_r, X_STEP1 - 0.22, X_STEP1 + 0.12, ry - 0.11, ry + 0.11, z_att0, z_att1)

    # ------------------------------------------------------------------
    # 4. CASETA TÉCNICA DE AZOTEA Y ANTENAS GALVANIZADAS (crop_top_p1.jpg!)
    # ------------------------------------------------------------------
    p_pent = "Caseta técnica de azotea"
    bm_pe_c = pc.get(p_pent, "concreto_osc",  "building", "documented")
    bm_pe_l = pc.get(p_pent, "concreto_losa", "building", "documented")
    bm_pe_m = pc.get(p_pent, "metal_osc",     "building", "inferred")

    # Volumen de cuartos de máquinas / tanques sobriamente contenido y retranqueado del frente
    # para que desde la plaza domine la corona ciego-escalonada + antenas (photo-1 y photo-2!)
    PX0, PX1 = -4.10, +2.80
    PY0, PY1 = +0.20, +5.40
    PZ0 = Z_ROOF_MAIN + 0.06
    PZ1 = 22.12
    add_box_bounds(bm_pe_c, PX0, PX1, PY0, PY1, PZ0, PZ1)
    # Losa volada de remate biselada de la caseta
    add_box_bounds(bm_pe_l, PX0 - 0.22, PX1 + 0.22, PY0 - 0.22, PY1 + 0.22,
                   PZ1, PZ1 + 0.18, bevel=0.022)
    # Segundo volumen técnico menor (salida de escalera / ventilación) adosado atrás
    add_box_bounds(bm_pe_c, -1.60, +2.10, PY1 - 0.04, PY1 + 1.05, PZ0, PZ0 + 1.05)
    add_box_bounds(bm_pe_l, -1.70, +2.20, PY1 - 0.04, PY1 + 1.15, PZ0 + 1.05, PZ0 + 1.18, bevel=0.016)

    # Celosías de ventilación mecánica en el frente y costado +X de la caseta
    for k in range(4):
        zl = PZ0 + 0.42 + k * 0.18
        add_box_bounds(bm_pe_m, PX1 - 0.02, PX1 + 0.07, 1.00, 4.40, zl, zl + 0.06)
        add_box_bounds(bm_pe_m, -2.50, +1.30, PY0 - 0.07, PY0 + 0.02, zl, zl + 0.06)

    # 6 mástiles / antenas galvanizadas siguiendo la silueta exacta de photo-1 y photo-2
    p_ant = "Antenas y mástiles técnicos de azotea"
    # 1) Mástil de doble panel sobre borde +X (encima del peldaño 2, izquierda de foto-1/2)
    build_rooftop_mast(pc, p_ant, +4.35, Y_FRONT + 0.85, Z_ROOF_MAIN + 0.04, height=3.35,
                       n_panels=2, has_tripod=True, evidence="documented")
    # 2) Pararrayos / antena esbelta alta contigua
    build_rooftop_mast(pc, p_ant, +2.80, Y_FRONT + 1.15, Z_ROOF_MAIN + 0.04, height=3.85,
                       n_panels=0, evidence="documented")
    # 3) Mástil central-derecho con tambor microondas compacto
    build_rooftop_mast(pc, p_ant, +0.95, Y_FRONT + 1.10, Z_ROOF_MAIN + 0.04, height=2.55,
                       has_drum=True, evidence="documented")
    # 4) Mástil central-izquierdo con cruceta en H
    build_rooftop_mast(pc, p_ant, -2.25, Y_FRONT + 1.05, Z_ROOF_MAIN + 0.04, height=2.95,
                       has_crossarm=True, evidence="documented")
    # 5) Mástil de trípode y triple sector sobre el ventanuco alto (-X, derecha de foto-1/2)
    build_rooftop_mast(pc, p_ant, -5.20, Y_FRONT + 0.90, Z_ROOF_MAIN + 0.04, height=3.45,
                       n_panels=3, has_tripod=True, evidence="documented")
    # 6) Mástil corto sobre el peldaño intermedio Step 2 (visible en crop_top_p1.jpg!)
    build_rooftop_mast(pc, p_ant, +5.92, Y_FRONT + 1.20, Z_ROOF_STEP2 + 0.04, height=2.15,
                       n_panels=2, evidence="documented")

    # ------------------------------------------------------------------
    # 5. PLAZA PAVIMENTADA, BANCAS DE CONCRETO Y FAROLES DOBLES (role="context")
    #    Documentados en photo-1.jpg y photo-2.jpg, apoyados exactamente en Z = 0.00
    # ------------------------------------------------------------------
    p_plaza = "Plaza pavimentada escalonada ante el muro ciego"
    bm_pl_gr = pc.get(p_plaza, "plaza_gris",   "context", "documented")
    bm_pl_oc = pc.get(p_plaza, "plaza_ocre",   "context", "documented")
    bm_pl_cb = pc.get(p_plaza, "piedra_marco", "context", "documented")
    bm_pl_ca = pc.get(p_plaza, "calzada",      "context", "documented")
    bm_pl_dk = pc.get(p_plaza, "metal_osc",    "context", "documented")

    PL_X0, PL_X1 = -10.80, +10.80
    PL_Y0, PL_Y1 = -11.40, +7.60

    # Base de calzada y entorno rasante (exactamente desde Z = 0.00 hasta 0.04 m)
    add_box_bounds(bm_pl_ca, PL_X0 - 0.85, PL_X1 + 0.85, PL_Y0 - 1.35, PL_Y1 + 0.85, 0.00, 0.04)

    # Plataforma elevada de la plazoleta (Z = 0.04 .. 0.24 m)
    add_box_bounds(bm_pl_gr, PL_X0, PL_X1, PL_Y0, PL_Y1, 0.04, Z_PLAZA, bevel=0.015)

    # Sardinel perimetral de piedra caliza con desagües / rebajes frontales (crop_plaza_p1.jpg!)
    add_box_bounds(bm_pl_cb, PL_X0 - 0.14, PL_X0 + 0.24, PL_Y0, PL_Y1 + 0.12, 0.04, Z_PLAZA + 0.012, bevel=0.015)
    add_box_bounds(bm_pl_cb, PL_X1 - 0.24, PL_X1 + 0.14, PL_Y0, PL_Y1 + 0.12, 0.04, Z_PLAZA + 0.012, bevel=0.015)
    add_box_bounds(bm_pl_cb, PL_X0 + 0.24, PL_X1 - 0.24, PL_Y1 - 0.22, PL_Y1 + 0.12, 0.04, Z_PLAZA + 0.012, bevel=0.015)
    # Sardinel frontal hacia la calle con 6 aliviaderos rehundidos de drenaje pluvial (foto-1!)
    add_box_bounds(bm_pl_cb, PL_X0 - 0.14, PL_X1 + 0.14, PL_Y0 - 0.22, PL_Y0 + 0.22,
                   Z_PLAZA - 0.055, Z_PLAZA + 0.012, bevel=0.014)
    drain_x0, drain_x1 = +1.40, +9.20
    add_box_bounds(bm_pl_cb, PL_X0 - 0.14, drain_x0, PL_Y0 - 0.20, PL_Y0 + 0.04, 0.04, Z_PLAZA - 0.055)
    add_box_bounds(bm_pl_cb, drain_x1, PL_X1 + 0.14, PL_Y0 - 0.20, PL_Y0 + 0.04, 0.04, Z_PLAZA - 0.055)
    n_drains = 6
    d_pitch = (drain_x1 - drain_x0) / n_drains
    for i in range(n_drains + 1):
        px = drain_x0 + i * d_pitch
        add_box_bounds(bm_pl_cb, px - 0.13, px + 0.13, PL_Y0 - 0.20, PL_Y0 + 0.04, 0.04, Z_PLAZA - 0.055)
    add_box_bounds(bm_pl_dk, drain_x0, drain_x1, PL_Y0 - 0.06, PL_Y0 + 0.02, 0.04, Z_PLAZA - 0.055)

    # Dos peldaños amplios de acceso peatonal en el borde frontal izquierdo (-X)
    add_box_bounds(bm_pl_cb, -8.80, -2.40, PL_Y0 - 0.54, PL_Y0 - 0.20, 0.04, 0.14, bevel=0.012)
    add_box_bounds(bm_pl_cb, -8.80, -2.40, PL_Y0 - 0.86, PL_Y0 - 0.54, 0.04, 0.09, bevel=0.010)

    # Bandas diagonales / paralelas de pavimento ocre características de la plaza (photo-1 & photo-2!)
    for idx_b, by in enumerate((-5.60, -7.10, -8.60, -10.05)):
        bw = 0.58 if idx_b % 2 == 0 else 0.42
        add_box(bm_pl_oc, 0.0, by, Z_PLAZA + 0.004, (PL_X1 - PL_X0) - 1.10, bw, 0.012,
                rot_z=math.radians(5.0))
    # Borde ocre paralelo al frente de la calle (crop_plaza_p1.jpg!)
    add_box_bounds(bm_pl_oc, PL_X0 + 0.26, PL_X1 - 0.26, PL_Y0 + 0.26, PL_Y0 + 0.68,
                   Z_PLAZA - 0.004, Z_PLAZA + 0.010)

    # Alcorques cuadrados enrasados (4 rejillas geométricas de árbol en la plaza, crop_plaza_p2.jpg)
    for ax, ay in ((-6.8, -6.8), (-1.6, -8.1), (+4.5, -6.4), (+8.4, -7.8)):
        add_box_bounds(bm_pl_cb, ax - 0.58, ax + 0.58, ay - 0.58, ay + 0.58, Z_PLAZA - 0.004, Z_PLAZA + 0.018)
        add_box_bounds(bm_pl_dk, ax - 0.44, ax + 0.44, ay - 0.44, ay + 0.44, Z_PLAZA + 0.004, Z_PLAZA + 0.020)
        add_box_bounds(bm_pl_cb, ax - 0.44, ax + 0.44, ay - 0.055, ay + 0.055, Z_PLAZA + 0.012, Z_PLAZA + 0.026)
        add_box_bounds(bm_pl_cb, ax - 0.055, ax + 0.055, ay - 0.44, ay + 0.44, Z_PLAZA + 0.012, Z_PLAZA + 0.026)

    # Bancas y jardineras modulares de concreto (grupo cúbico documentado en photo-1 y photo-2!)
    p_mob = "Bancas y jardineras modulares de plaza"
    bm_mb_c = pc.get(p_mob, "concreto_losa", "context", "documented")
    bm_mb_d = pc.get(p_mob, "piedra_junta",  "context", "documented")

    # Conjunto escultórico de 3 bloques cúbicos escalonados de concreto (idéntico a crop_plaza_p2.jpg!)
    bx0, by0 = -2.20, -6.10
    add_box_bounds(bm_mb_c, bx0 - 0.65, bx0 + 0.65, by0 - 0.65, by0 + 0.65, Z_PLAZA, Z_PLAZA + 0.90, bevel=0.025)
    add_box_bounds(bm_mb_d, bx0 - 0.50, bx0 + 0.50, by0 - 0.50, by0 + 0.50, Z_PLAZA + 0.84, Z_PLAZA + 0.92)
    add_box_bounds(bm_mb_c, bx0 - 1.48, bx0 - 0.65, by0 - 0.55, by0 + 0.45, Z_PLAZA, Z_PLAZA + 0.48, bevel=0.022)
    add_box_bounds(bm_mb_c, bx0 + 0.65, bx0 + 1.32, by0 - 0.48, by0 + 0.48, Z_PLAZA, Z_PLAZA + 0.46, bevel=0.022)

    # Banca lineal modernista de concreto + jardinera baja en el sector +X de la plazoleta
    add_box_bounds(bm_mb_c, +4.20, +7.20, -9.15, -8.50, Z_PLAZA + 0.34, Z_PLAZA + 0.48, bevel=0.02)
    for lx in (+4.65, +6.75):
        add_box_bounds(bm_mb_d, lx - 0.18, lx + 0.18, -9.05, -8.60, Z_PLAZA, Z_PLAZA + 0.34)
    # Jardinera baja rectangular en el lado -X
    add_box_bounds(bm_mb_c, -8.40, -5.40, -9.20, -8.35, Z_PLAZA, Z_PLAZA + 0.46, bevel=0.022)
    add_box_bounds(bm_mb_d, -8.22, -5.58, -9.02, -8.53, Z_PLAZA + 0.40, Z_PLAZA + 0.48)

    # 5 Faroles patrimoniales de doble brazo en hierro fundido (photo-1.jpg y photo-2.jpg!)
    p_lamps = "Luminarias dobles de la plaza"
    lamp_specs = [
        (-8.60, -10.25, 0.0),
        (-3.00, -10.35, 0.0),
        (+3.10, -10.35, 0.0),
        (+8.90, -10.10, 0.0),
        (+9.60,  -5.20, math.pi * 0.5),
    ]
    for lx, ly, lrot in lamp_specs:
        build_twin_plaza_lamp(pc, p_lamps, lx, ly, Z_PLAZA, rot_z=lrot, evidence="documented")

    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB (Y .BLEND OPCIONAL)
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit(
            "Uso: blender -b --factory-startup --python caja-agraria.py -- <salida.glb> [--save-blend <ruta.blend>]"
        )

    out_glb = os.path.abspath(argv[0])
    save_blend = None
    if "--save-blend" in argv:
        idx = argv.index("--save-blend")
        save_blend = os.path.abspath(argv[idx + 1])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = f"escena-{SLUG}"
    scene["slug"] = SLUG
    scene["name"] = DISPLAY_NAME
    scene["frontAxis"] = "+z"
    scene["level"] = "L2"

    materials = {}
    for key, (hex_col, rough, metal) in PALETTE.items():
        mat = bpy.data.materials.new(f"mat-{key}")
        mat.use_nodes = True
        mat.use_backface_culling = False
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = hex_to_linear_rgba(hex_col)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        materials[key] = mat

    pc = build_caja_agraria()
    objs = pc.build_objects(scene, materials)

    min_z = min(v.co.z for o in objs for v in o.data.vertices)
    if abs(min_z) > 1e-4:
        for o in objs:
            for v in o.data.vertices:
                v.co.z -= min_z
            o.data.update()
        min_z = min(v.co.z for o in objs for v in o.data.vertices)

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from pbr_lib import upgrade_objects_to_pbr
    upgrade_objects_to_pbr(objs, palette_spec={
        "mat-piedra_clara": ("stone",    0.50),
        "mat-piedra_media": ("stone",    0.56),
        "mat-piedra_gris":  ("stone",    0.58),
        "mat-piedra_marco": ("stone",    0.48),
        "mat-piedra_junta": ("stone",    0.62),
        "mat-concreto_losa":("concrete", 0.48),
        "mat-concreto_rib": ("concrete", 0.52),
        "mat-concreto_osc": ("concrete", 0.50),
        "mat-torre_neutra": ("concrete", 0.42),
        "mat-zocalo_base":  ("concrete", 0.44),
        "mat-vidrio_sombra":(None,       None),
        "mat-metal_osc":    ("metal",    0.28),
        "mat-antena_metal": ("metal",    0.26),
        "mat-plaza_gris":   ("paving",   0.54),
        "mat-plaza_ocre":   ("paving",   0.50),
        "mat-calzada":      ("concrete", 0.46),
        "mat-farol_hierro": ("metal",    0.30),
        "mat-farol_vidrio": (None,       None),
    })

    total_tris = sum(len(o.data.polygons) for o in objs)
    print(f"[blender] {SLUG}: {len(objs)} nodos, {total_tris} triángulos, min_z={min_z:.5f}")

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend, compress=True)
        print(f"[blender] guardado .blend en {save_blend}")

    os.makedirs(os.path.dirname(out_glb), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format='GLB',
        export_yup=True,
        export_extras=True,
        export_apply=True,
        export_normals=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_image_format='JPEG',
        export_image_quality=82,
    )
    print(f"[blender] exportado GLB en {out_glb}")


if __name__ == "__main__":
    main()
