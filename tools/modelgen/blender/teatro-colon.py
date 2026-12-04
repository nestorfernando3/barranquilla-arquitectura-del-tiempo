"""
Generador Blender (bpy + bmesh) del Teatro Colón (1946, Barranquilla)
para Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons, licencias CC BY-SA 4.0 / CC BY 3.0):
- photo-1.jpg: Felipe Restrepo Acosta (2019) — fachada frontal directa con
  proa curva izquierda, marquesina turquesa volada sin columnas, vestíbulo con
  escalinata y 5 apliques abanico déco, muro de bloques de vidrio, ventana
  corrida superior de 4 tramos, cuerpo derecho saliente con 2 ventanas
  apiladas y ventana trapezoidal inclinada en planta baja izquierda.
- photo-2.jpg: Felipe Restrepo Acosta (2019) — vista 3/4 derecha mostrando la
  proa inclinada con remate turquesa calado y bandas horizontales, marquesina
  en voladizo puro, cuerpo derecho con 2 ventanas y 2 respiraderos altos en el
  costado derecho, y local comercial derecho en planta baja.
- photo-3.jpg: José David Villalobos — vista 3/4 izquierda documentando el
  perfil completo de la aleta-proa de carabela inclinada hacia adelante con
  coronamiento descendente, el cuerpo esquinero acristalado con alero turquesa
  y tambor curvo, y el costado izquierdo articulado con pilastras turquesa.

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Fachada principal mirando a Blender -Y -> glTF +Z (frontAxis: "+z").
- Izquierda de fachada (proa carabela y ala esquinera) en -X; derecha (cuerpo
  saliente de 2 ventanas) en +X; sala/zaga extendiéndose hacia +Y.
- Cada objeto de malla lleva exactamente un material, transformación identidad,
  nombre semántico "teatro-colon · <parte>" y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python teatro-colon.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix

SLUG = "teatro-colon"
DISPLAY_NAME = "Teatro Colón"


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
    "amarillo":      ("#e4be3c", 0.86, 0.02),  # estuco amarillo dorado vibrante (fachada 2019)
    "amarillo_bajo": ("#d5b44a", 0.89, 0.01),  # paños laterales de estuco texturizado (costado izq.)
    "turquesa":      ("#5cb5bc", 0.78, 0.03),  # turquesa caribeño: marquesina, marcos, aleros, franjas
    "turquesa_osc":  ("#428e95", 0.72, 0.04),  # turquesa profundo: apliques abanico, paneles puerta, derrames
    "vidrio_blq":    ("#8ba8aa", 0.10, 0.22),  # bloques de vidrio translúcidos destellantes (contraste nítido con juntas)
    "mortero_vid":   ("#e1e7e3", 0.80, 0.02),  # juntas cementicias claras de la retícula de bloques
    "cielorraso":    ("#f0ece0", 0.80, 0.01),  # cielorraso crema claro bajo marquesina volada
    "plafon_luz":    ("#faf7ec", 0.34, 0.06),  # luminarias circulares empotradas en la marquesina
    "vestibulo_osc": ("#20282f", 0.24, 0.16),  # vestíbulo profundo y acristalamiento oscuro interior
    "carp_osc":      ("#3a342e", 0.48, 0.44),  # carpintería metálica oscura, bastidores, rejas
    "persiana":      ("#8b8070", 0.46, 0.48),  # persiana metálica enrollable del local derecho
    "granito":       ("#3a363c", 0.56, 0.05),  # escalinata de granito/terrazo oscuro del vestíbulo
    "terrazo_der":   ("#b97c76", 0.74, 0.02),  # peldaño rojizo del umbral derecho (foto-1/2)
    "baranda":       ("#b4bcc0", 0.30, 0.80),  # baranda tubular metálica cepillada sobre marquesina
    "sala_inferida": ("#cbbd8e", 0.90, 0.01),  # masa neutra inferida de sala y zaga
    "techo":         ("#9f9888", 0.92, 0.01),  # cubierta plana técnica tras parapetos
    "anden":         ("#aca69b", 0.92, 0.01),  # andén peatonal de contexto rasante en Z=0
    "calzada":       ("#6f6d68", 0.95, 0.01),  # borde vial de contexto
}


# ==============================================================================
# UTILIDADES BMESH CON GARANTÍA DE NORMALES Y TOPOLOGÍA LIMPIA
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
            "amarillo": "estuco amarillo",
            "amarillo_bajo": "estuco texturizado",
            "turquesa": "turquesa",
            "turquesa_osc": "turquesa profundo",
            "vidrio_blq": "bloques de vidrio",
            "mortero_vid": "retícula mortero",
            "cielorraso": "cielorraso crema",
            "plafon_luz": "luminarias",
            "vestibulo_osc": "vidrio y fondo oscuro",
            "carp_osc": "carpintería y herrajes",
            "persiana": "persiana metálica",
            "granito": "escalinata granito",
            "terrazo_der": "umbral terrazo",
            "baranda": "baranda metálica",
            "sala_inferida": "masa neutra",
            "techo": "cubierta plana",
            "anden": "andén",
            "calzada": "calzada",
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
        b = min(bevel, sx * 0.25, sy * 0.25, sz * 0.25)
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
    if abs(x1 - x0) <= 1e-5 or abs(y1 - y0) <= 1e-5 or abs(z1 - z0) <= 1e-5:
        return
    add_box(bm, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5,
            abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), bevel=bevel)


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=18, smooth=True):
    if r_top is None:
        r_top = r_bot
    if z1 - z0 <= 1e-5 or max(r_bot, r_top) <= 1e-5:
        return
    tmp = bmesh.new()
    b_ring = [tmp.verts.new((cx + r_bot * math.cos(2 * math.pi * i / segs),
                             cy + r_bot * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    t_ring = [tmp.verts.new((cx + r_top * math.cos(2 * math.pi * i / segs),
                             cy + r_top * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
    for i in range(segs):
        ni = (i + 1) % segs
        f = tmp.faces.new((b_ring[i], b_ring[ni], t_ring[ni], t_ring[i]))
        f.smooth = smooth
    tmp.faces.new(list(reversed(b_ring))).smooth = False
    tmp.faces.new(t_ring).smooth = False
    _merge_bmesh(bm, tmp)


def add_tube_segment(bm, p0, p1, radius, segs=10, smooth=True):
    """Cilindro cerrado entre dos puntos 3D p0 y p1 (para barandas tubulares y rejas)."""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dz = p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length <= 1e-5 or radius <= 1e-5:
        return
    ux, uy, uz = dx / length, dy / length, dz / length
    # Base ortonormal perpendicular al eje u
    if abs(uz) < 0.9:
        ax, ay, az = 0.0, 0.0, 1.0
    else:
        ax, ay, az = 1.0, 0.0, 0.0
    # v = normalize(a x u)
    vx = ay * uz - az * uy
    vy = az * ux - ax * uz
    vz = ax * uy - ay * ux
    vl = math.sqrt(vx * vx + vy * vy + vz * vz)
    vx, vy, vz = vx / vl, vy / vl, vz / vl
    # w = u x v
    wx = uy * vz - uz * vy
    wy = uz * vx - ux * vz
    wz = ux * vy - uy * vx

    tmp = bmesh.new()
    r0, r1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a) * radius, math.sin(a) * radius
        ox = vx * ca + wx * sa
        oy = vy * ca + wy * sa
        oz = vz * ca + wz * sa
        r0.append(tmp.verts.new((p0[0] + ox, p0[1] + oy, p0[2] + oz)))
        r1.append(tmp.verts.new((p1[0] + ox, p1[1] + oy, p1[2] + oz)))
    for i in range(segs):
        ni = (i + 1) % segs
        f = tmp.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
        f.smooth = smooth
    tmp.faces.new(list(reversed(r0))).smooth = False
    tmp.faces.new(r1).smooth = False
    _merge_bmesh(bm, tmp)


def add_extruded_poly_xy(bm, pts_xy, z0, z1, smooth_indices=None):
    """Extruye un polígono 2D cerrado en XY desde z0 hasta z1 con orientación garantizada."""
    if len(pts_xy) < 3 or z1 - z0 <= 1e-5:
        return
    area = 0.0
    n = len(pts_xy)
    for i in range(n):
        xa, ya = pts_xy[i]
        xb, yb = pts_xy[(i + 1) % n]
        area += xa * yb - xb * ya
    pts = list(pts_xy) if area > 0 else list(reversed(pts_xy))
    if area <= 0 and smooth_indices is not None:
        smooth_indices = {(n - 2 - i) % n for i in smooth_indices}

    tmp = bmesh.new()
    bot = [tmp.verts.new((x, y, z0)) for x, y in pts]
    top = [tmp.verts.new((x, y, z1)) for x, y in pts]
    tmp.faces.new(list(reversed(bot))).smooth = False
    tmp.faces.new(top).smooth = False
    for i in range(n):
        ni = (i + 1) % n
        f = tmp.faces.new((bot[i], bot[ni], top[ni], top[i]))
        f.smooth = (smooth_indices is not None and i in smooth_indices)
    _merge_bmesh(bm, tmp)


def add_extruded_poly_xz(bm, pts_xz, y0, y1):
    """Extruye un polígono 2D cerrado en el plano XZ a lo largo de Y desde y0 hasta y1."""
    if len(pts_xz) < 3 or y1 - y0 <= 1e-5:
        return
    # Área orientada en XZ (en sentido antihorario mirando desde -Y hacia +Y)
    area = 0.0
    n = len(pts_xz)
    for i in range(n):
        xa, za = pts_xz[i]
        xb, zb = pts_xz[(i + 1) % n]
        area += xa * zb - xb * za
    pts = list(pts_xz) if area > 0 else list(reversed(pts_xz))

    tmp = bmesh.new()
    front = [tmp.verts.new((x, y0, z)) for x, z in pts]
    back = [tmp.verts.new((x, y1, z)) for x, z in pts]
    # En y0 (normal hacia -Y): orden horario visto desde +Y = antihorario visto desde -Y -> front directo
    tmp.faces.new(front).smooth = False
    tmp.faces.new(list(reversed(back))).smooth = False
    for i in range(n):
        ni = (i + 1) % n
        tmp.faces.new((front[ni], front[i], back[i], back[ni])).smooth = False
    _merge_bmesh(bm, tmp)


def rounded_front_rect_xy(x0, x1, y0, y1, r_left=0.85, r_right=0.85, segs=16):
    """Rectángulo [x0..x1] x [y0..y1] con las dos esquinas frontales (y0) redondeadas.
    Devuelve (pts_xy, smooth_edge_indices) en orden antihorario.
    """
    max_r = min((x1 - x0) * 0.45, (y1 - y0) * 0.48)
    rl = min(r_left, max_r)
    rr = min(r_right, max_r)
    pts = []
    smooth = set()

    # Esquina delantera izquierda (x0, y0): centro (x0 + rl, y0 + rl), arco de pi a 3*pi/2
    if rl > 1e-4:
        cxl, cyl = x0 + rl, y0 + rl
        s0 = len(pts)
        for i in range(segs + 1):
            a = math.pi + (math.pi * 0.5) * (i / segs)
            pts.append((cxl + rl * math.cos(a), cyl + rl * math.sin(a)))
        for k in range(s0, s0 + segs):
            smooth.add(k)
    else:
        pts.append((x0, y0))

    # Esquina delantera derecha (x1, y0): centro (x1 - rr, y0 + rr), arco de -pi/2 a 0
    if rr > 1e-4:
        cxr, cyr = x1 - rr, y0 + rr
        s1 = len(pts)
        for i in range(segs + 1):
            a = -math.pi * 0.5 + (math.pi * 0.5) * (i / segs)
            pts.append((cxr + rr * math.cos(a), cyr + rr * math.sin(a)))
        for k in range(s1, s1 + segs):
            smooth.add(k)
    else:
        pts.append((x1, y0))

    pts.append((x1, y1))
    pts.append((x0, y1))
    return pts, smooth


def add_rounded_front_slab(bm, x0, x1, y0, y1, z0, z1, r_left=0.85, r_right=0.85, segs=16):
    pts, sm = rounded_front_rect_xy(x0, x1, y0, y1, r_left=r_left, r_right=r_right, segs=segs)
    add_extruded_poly_xy(bm, pts, z0, z1, smooth_indices=sm)


def add_rounded_front_band(bm, x0, x1, y0, y1, thickness, z0, z1, r_left=0.85, r_right=0.85, segs=16):
    """Faja perimetral abierta en U con dos esquinas frontales redondeadas (marquesina)."""
    max_r = min((x1 - x0) * 0.44, (y1 - y0) * 0.48)
    rl_o = min(r_left, max_r)
    rr_o = min(r_right, max_r)
    rl_i = max(0.08, rl_o - thickness)
    rr_i = max(0.08, rr_o - thickness)
    cxl, cyl = x0 + rl_o, y0 + rl_o
    cxr, cyr = x1 - rr_o, y0 + rr_o

    outer = [(x0, y1)]
    inner = [(x0 + thickness, y1)]
    curve_segs = set()

    s0 = len(outer)
    for i in range(segs + 1):
        a = math.pi + (math.pi * 0.5) * (i / segs)
        ca, sa = math.cos(a), math.sin(a)
        outer.append((cxl + rl_o * ca, cyl + rl_o * sa))
        inner.append((cxl + rl_i * ca, cyl + rl_i * sa))
    for k in range(s0, s0 + segs):
        curve_segs.add(k)

    s1 = len(outer)
    for i in range(segs + 1):
        a = -math.pi * 0.5 + (math.pi * 0.5) * (i / segs)
        ca, sa = math.cos(a), math.sin(a)
        outer.append((cxr + rr_o * ca, cyr + rr_o * sa))
        inner.append((cxr + rr_i * ca, cyr + rr_i * sa))
    for k in range(s1, s1 + segs):
        curve_segs.add(k)

    outer.append((x1, y1))
    inner.append((x1 - thickness, y1))

    n = len(outer)
    tmp = bmesh.new()
    bo = [tmp.verts.new((x, y, z0)) for x, y in outer]
    bi = [tmp.verts.new((x, y, z0)) for x, y in inner]
    to = [tmp.verts.new((x, y, z1)) for x, y in outer]
    ti = [tmp.verts.new((x, y, z1)) for x, y in inner]

    for i in range(n - 1):
        is_c = i in curve_segs
        tmp.faces.new((bo[i], bo[i + 1], to[i + 1], to[i])).smooth = is_c
        tmp.faces.new((bi[i + 1], bi[i], ti[i], ti[i + 1])).smooth = is_c
        tmp.faces.new((to[i], to[i + 1], ti[i + 1], ti[i])).smooth = False
        tmp.faces.new((bi[i], bi[i + 1], bo[i + 1], bo[i])).smooth = False
    tmp.faces.new((bi[0], bo[0], to[0], ti[0])).smooth = False
    tmp.faces.new((bo[-1], bi[-1], ti[-1], to[-1])).smooth = False
    _merge_bmesh(bm, tmp)


def add_lofted_solid(bm, rings, smooth_ring_edges=None):
    """Construye un sólido cerrado lofting entre anillos 3D cerrados (mismo número de vértices).
    Cada anillo debe estar orientado antihorario visto desde +Z.
    """
    if len(rings) < 2 or len(rings[0]) < 3:
        return
    n_rings = len(rings)
    n_pts = len(rings[0])
    tmp = bmesh.new()
    v_rings = [[tmp.verts.new(pt) for pt in ring] for ring in rings]

    for r in range(n_rings - 1):
        for i in range(n_pts):
            ni = (i + 1) % n_pts
            f = tmp.faces.new((v_rings[r][i], v_rings[r][ni], v_rings[r + 1][ni], v_rings[r + 1][i]))
            f.smooth = (smooth_ring_edges is not None and i in smooth_ring_edges)

    tmp.faces.new(list(reversed(v_rings[0]))).smooth = False
    tmp.faces.new(v_rings[-1]).smooth = False
    _merge_bmesh(bm, tmp)


# ==============================================================================
# ELEMENTOS ARQUITECTÓNICOS ESPECÍFICOS DEL TEATRO COLÓN
# ==============================================================================

def build_glass_block_panel(pc, part_name, x0, x1, y_face, z0, z1, cols, rows,
                            depth=0.14, evidence="documented"):
    """Muro modular de bloques de vidrio con retícula cementicia clara en relieve,
    bloques individuales biselados destellantes y respaldo oscuro de profundidad.
    """
    bm_gb = pc.get(part_name, "vidrio_blq", "building", evidence)
    bm_mo = pc.get(part_name, "mortero_vid", "building", evidence)
    bm_dk = pc.get(part_name, "vestibulo_osc", "building", evidence)

    w = x1 - x0
    h = z1 - z0
    if w <= 1e-4 or h <= 1e-4:
        return

    # Respaldo profundo oscuro detrás de la pared de bloques
    add_box_bounds(bm_dk, x0 - 0.02, x1 + 0.02, y_face + depth * 0.65, y_face + depth + 0.04, z0 - 0.02, z1 + 0.02)

    # Retícula de juntas cementicias claras (barras largas continuas: ultra eficiente y nítida)
    rib_w = 0.024
    rib_y0 = y_face - 0.014
    rib_y1 = y_face + depth * 0.68
    for c in range(cols + 1):
        xc = x0 + w * (c / cols)
        add_box_bounds(bm_mo, xc - rib_w * 0.5, xc + rib_w * 0.5, rib_y0, rib_y1, z0, z1)
    for r in range(rows + 1):
        zr = z0 + h * (r / rows)
        add_box_bounds(bm_mo, x0, x1, rib_y0, rib_y1, zr - rib_w * 0.5, zr + rib_w * 0.5)

    # Bloques individuales ligeramente remetidos con suave relieve central
    cw = w / cols
    ch = h / rows
    pad = rib_w * 0.45
    for c in range(cols):
        bx0 = x0 + c * cw + pad
        bx1 = x0 + (c + 1) * cw - pad
        for r in range(rows):
            bz0 = z0 + r * ch + pad
            bz1 = z0 + (r + 1) * ch - pad
            add_box_bounds(bm_gb, bx0, bx1, y_face + 0.004, y_face + depth * 0.65, bz0, bz1)


def build_artdeco_sconce(pc, part_name, cx, y_wall, cz, scale=1.0, evidence="documented"):
    """Aplique mural turquesa en forma de abanico / concha Art Déco (5 unidades
    documentadas sobre y junto al acceso principal en photo-1.jpg).
    """
    bm_tq = pc.get(part_name, "turquesa_osc", "building", evidence)
    bm_lt = pc.get(part_name, "turquesa", "building", evidence)

    # Base semicircular inferior y plato abanico principal
    w_bot = 0.12 * scale
    w_top = 0.30 * scale
    h = 0.28 * scale
    # Respaldo en abanico (trapecio extruido desde el muro hacia -Y)
    pts_back = [
        (cx - w_bot * 0.5, cz - h * 0.48),
        (cx + w_bot * 0.5, cz - h * 0.48),
        (cx + w_top * 0.5, cz + h * 0.36),
        (cx + w_top * 0.30, cz + h * 0.52),
        (cx, cz + h * 0.58),
        (cx - w_top * 0.30, cz + h * 0.52),
        (cx - w_top * 0.5, cz + h * 0.36),
    ]
    add_extruded_poly_xz(bm_tq, pts_back, y_wall - 0.08 * scale, y_wall + 0.02)

    # 5 costillas radiales acanaladas en relieve frontal (efecto concha déco)
    for k in range(5):
        ang = math.radians(-36.0 + k * 18.0)
        rib_len = (0.24 - 0.02 * abs(k - 2)) * scale
        rx = cx + math.sin(ang) * (rib_len * 0.44)
        rz = cz - h * 0.32 + math.cos(ang) * (rib_len * 0.48)
        proj = (0.125 - 0.012 * abs(k - 2)) * scale
        add_box(bm_lt, rx, y_wall - proj * 0.55, rz, 0.036 * scale, proj, rib_len, rot_y=ang)


def build_recessed_turquoise_window(pc, part_name, cx, y_wall, z_bot, w, h,
                                    frame_t=0.18, frame_proj=0.26, reveal_d=0.28,
                                    has_transom=False, evidence="documented"):
    """Ventana rectangular del cuerpo derecho con grueso marco saliente turquesa,
    derrame profundo real, acristalamiento oscuro rehundido y carpintería corrediza.
    """
    bm_tq = pc.get(part_name, "turquesa", "building", evidence)
    bm_td = pc.get(part_name, "turquesa_osc", "building", evidence)
    bm_gl = pc.get(part_name, "vestibulo_osc", "building", evidence)
    bm_ca = pc.get(part_name, "carp_osc", "building", evidence)

    x0, x1 = cx - w * 0.5, cx + w * 0.5
    z0, z1 = z_bot, z_bot + h
    y_out = y_wall - frame_proj
    y_in = y_wall + reveal_d

    # Grueso recerco en caja saliente turquesa (4 lados con profundidad real hasta el vidrio)
    add_box_bounds(bm_tq, x0 - frame_t, x1 + frame_t, y_out, y_in, z1, z1 + frame_t)  # dintel
    add_box_bounds(bm_tq, x0 - frame_t, x1 + frame_t, y_out, y_in, z0 - frame_t, z0)  # alféizar
    add_box_bounds(bm_tq, x0 - frame_t, x0, y_out, y_in, z0, z1)                      # jamba izq
    add_box_bounds(bm_tq, x1, x1 + frame_t, y_out, y_in, z0, z1)                      # jamba der

    # Línea de sombra / bisel interno turquesa profundo dentro del derrame
    add_box_bounds(bm_td, x0, x1, y_wall + 0.02, y_in, z1 - 0.035, z1)
    add_box_bounds(bm_td, x0, x1, y_wall + 0.02, y_in, z0, z0 + 0.035)

    # Acristalamiento oscuro rehundido al fondo del vano
    add_box_bounds(bm_gl, x0, x1, y_in - 0.06, y_in + 0.04, z0, z1)

    # Carpintería metálica corrediza (bastidor perimetral + parteluz central desfasado)
    add_box_bounds(bm_ca, x0, x1, y_in - 0.11, y_in - 0.04, z0, z0 + 0.055)
    add_box_bounds(bm_ca, x0, x1, y_in - 0.11, y_in - 0.04, z1 - 0.055, z1)
    add_box_bounds(bm_ca, x0, x0 + 0.055, y_in - 0.11, y_in - 0.04, z0, z1)
    add_box_bounds(bm_ca, x1 - 0.055, x1, y_in - 0.11, y_in - 0.04, z0, z1)
    # Parteluz vertical central (hoja corrediza derecha ligeramente adelantada)
    add_box_bounds(bm_ca, cx - 0.03, cx + 0.03, y_in - 0.12, y_in - 0.04, z0, z1)
    if has_transom:
        zt = z0 + h * 0.72
        add_box_bounds(bm_ca, x0, x1, y_in - 0.11, y_in - 0.05, zt - 0.024, zt + 0.024)


def build_prow_tower(pc):
    """Construye la icónica torre-proa de carabela en el costado izquierdo (-X):
    - Proa cilíndrica curva inclinada dinámicamente hacia adelante (-Y) al ascender.
    - Aleta vertical larga hacia atrás (+Y) con coronamiento inclinado descendente.
    - Remate turquesa sobresaliente con friso oscuro de calados ovalados bajo la cornisa.
    - Franjas turquesa horizontales abrazando el cilindro curvo y los costados.
    """
    p_prow = "Torre-proa de carabela"
    bm_am = pc.get(p_prow, "amarillo", "building", "documented")
    bm_tq = pc.get(p_prow, "turquesa", "building", "documented")
    bm_td = pc.get(p_prow, "turquesa_osc", "building", "documented")
    bm_dk = pc.get(p_prow, "vestibulo_osc", "building", "documented")

    X_C = -4.55          # Eje X de la proa (lado izquierdo del muro de bloques de vidrio)
    Z_BASE = 4.20        # Arranca limpia tras la marquesina
    Z_TOP_NOSE = 14.65   # Altura máxima en la punta curva delantera
    Z_TOP_BACK = 10.68   # Desciende dinámicamente hasta apoyarse limpia sobre la cubierta central
    Y_C_BASE = -6.05     # Centro del semicírculo en la base
    Y_C_TOP = -7.68      # Centro del semicírculo en la corona (inclinación audaz hacia -Y!)
    Y_BACK = 2.55        # Extensión de la aleta hacia atrás (+Y)
    R_BASE = 0.66        # Radio del cilindro curvo en la base
    R_TOP = 0.86         # Radio del cilindro curvo en la corona (ensancha sutilmente como proa!)
    SEGS_ARC = 22        # Segmentos suaves en el semicírculo frontal

    def yc_at_z(z):
        t = (z - Z_BASE) / (Z_TOP_NOSE - Z_BASE)
        return Y_C_BASE + (Y_C_TOP - Y_C_BASE) * t

    def r_at_z(z):
        t = (z - Z_BASE) / (Z_TOP_NOSE - Z_BASE)
        return R_BASE + (R_TOP - R_BASE) * t

    def z_top_at_y(y):
        if y <= Y_C_TOP:
            return Z_TOP_NOSE
        u = min(1.0, max(0.0, (y - Y_C_TOP) / (Y_BACK - Y_C_TOP)))
        return Z_TOP_NOSE + (Z_TOP_BACK - Z_TOP_NOSE) * u

    def prow_contour_xy(z, dr=0.0, y_back_override=None, back_steps=6):
        """Contorno antihorario 2D (x, y) de la proa a altura z, con offset radial dr.
        Orden: semicírculo delantero (-pi -> 0), costado derecho hacia atrás,
        tapa trasera, costado izquierdo hacia adelante.
        """
        yc = yc_at_z(z)
        r = r_at_z(z) + dr
        yb = Y_BACK + dr if y_back_override is None else y_back_override
        pts = []
        # Arco frontal de -pi (x = X_C - r, y = yc) pasando por -pi/2 (punta -Y) hasta 0 (x = X_C + r, y = yc)
        for i in range(SEGS_ARC + 1):
            a = -math.pi + math.pi * (i / SEGS_ARC)
            pts.append((X_C + r * math.cos(a), yc + r * math.sin(a)))
        # Costado derecho (+X) desde yc hasta yb
        for k in range(1, back_steps + 1):
            y = yc + (yb - yc) * (k / back_steps)
            pts.append((X_C + r, y))
        # Costado izquierdo (-X) desde yb de vuelta hacia yc
        for k in range(back_steps, 0, -1):
            y = yc + (yb - yc) * (k / back_steps)
            pts.append((X_C - r, y))
        return pts

    # 1) Cuerpo principal amarillo de la aleta-proa (loft de 14 anillos hasta z_top(y) - 0.34)
    BACK_STEPS = 8
    N_LEVELS = 14
    smooth_arc = set(range(SEGS_ARC))

    # Calcular z_top exacto por columna (para que el remate siga exactamente el borde superior)
    top_ref_pts = prow_contour_xy(Z_TOP_NOSE, dr=0.0, back_steps=BACK_STEPS)
    col_z_top = [z_top_at_y(py) for (_, py) in top_ref_pts]

    rings_body = []
    for lv in range(N_LEVELS + 1):
        frac = lv / N_LEVELS
        ring = []
        for idx, (rx, ry) in enumerate(top_ref_pts):
            # Altura real de este vértice: sube de Z_BASE hasta col_z_top[idx] - 0.34 (bajo el friso calado)
            zt = col_z_top[idx] - 0.34
            zv = Z_BASE + (zt - Z_BASE) * frac
            # Evaluar radio e inclinación exactos a la altura zv
            yc = yc_at_z(zv)
            r = r_at_z(zv)
            if idx <= SEGS_ARC:
                a = -math.pi + math.pi * (idx / SEGS_ARC)
                px = X_C + r * math.cos(a)
                py = yc + r * math.sin(a)
            elif idx <= SEGS_ARC + BACK_STEPS:
                k = idx - SEGS_ARC
                px = X_C + r
                py = yc + (Y_BACK - yc) * (k / BACK_STEPS)
            else:
                k = (SEGS_ARC + 2 * BACK_STEPS + 1) - idx
                px = X_C - r
                py = yc + (Y_BACK - yc) * (k / BACK_STEPS)
            ring.append((px, py, zv))
        rings_body.append(ring)
    add_lofted_solid(bm_am, rings_body, smooth_ring_edges=smooth_arc)

    # 2) Remate superior inclinado de la proa (foto-2 y foto-3):
    #    a) Moldura turquesa inferior justo bajo los calados (sobresale +0.07 m)
    #    b) Garganta oscura rehundida (-0.05 m) donde van los calados ovalados
    #    c) Cornisa turquesa volada superior (+0.23 m alrededor de proa y costados!)
    def build_sloped_cap_band(bm_target, dz0, dz1, dr):
        r_bot, r_top = [], []
        for idx, (_, _) in enumerate(top_ref_pts):
            zt = col_z_top[idx]
            for dest, dz in ((r_bot, dz0), (r_top, dz1)):
                zv = zt + dz
                # Extrapolar yc y r con la misma pendiente de la proa
                yc = yc_at_z(min(zv, Z_TOP_NOSE + 0.40))
                r = r_at_z(min(zv, Z_TOP_NOSE + 0.40)) + dr
                yb = Y_BACK + dr
                if idx <= SEGS_ARC:
                    a = -math.pi + math.pi * (idx / SEGS_ARC)
                    px = X_C + r * math.cos(a)
                    py = yc + r * math.sin(a)
                elif idx <= SEGS_ARC + BACK_STEPS:
                    k = idx - SEGS_ARC
                    px = X_C + r
                    py = yc + (yb - yc) * (k / BACK_STEPS)
                else:
                    k = (SEGS_ARC + 2 * BACK_STEPS + 1) - idx
                    px = X_C - r
                    py = yc + (yb - yc) * (k / BACK_STEPS)
                dest.append((px, py, zv))
        add_lofted_solid(bm_target, [r_bot, r_top], smooth_ring_edges=smooth_arc)

    # Moldura turquesa inferior del remate
    build_sloped_cap_band(bm_tq, -0.36, -0.26, dr=0.075)
    # Garganta oscura rehundida bajo la cornisa (fondo de los calados ovalados)
    build_sloped_cap_band(bm_dk, -0.26, -0.02, dr=-0.045)
    # Gran cornisa turquesa volada de coronamiento (dos escalones suaves)
    build_sloped_cap_band(bm_tq, -0.02, +0.16, dr=0.22)
    build_sloped_cap_band(bm_tq, +0.16, +0.24, dr=0.16)

    # Parteluces rítmicos turquesa dentro de la garganta oscura -> crean ~15 calados
    # ovalados/rectangulares a cada lado + 5 alrededor de la curva frontal (crop_prow_p2.jpg!)
    yc_n = yc_at_z(Z_TOP_NOSE - 0.14)
    r_n = r_at_z(Z_TOP_NOSE - 0.14)
    for j in range(6):
        a = -math.pi * (0.08 + 0.84 * j / 5.0)
        px = X_C + (r_n + 0.03) * math.cos(a)
        py = yc_n + (r_n + 0.03) * math.sin(a)
        add_box(bm_td, px, py, Z_TOP_NOSE - 0.14, 0.14, 0.09, 0.25, rot_z=a)
    for k in range(16):
        y = Y_C_TOP + 0.30 + (Y_BACK - Y_C_TOP - 0.55) * (k / 15.0)
        zm = z_top_at_y(y) - 0.14
        r_m = r_at_z(min(zm, Z_TOP_NOSE))
        for side in (-1.0, 1.0):
            add_box(bm_td, X_C + side * (r_m + 0.03), y, zm, 0.14, 0.13, 0.26)

    # 3) Bandas horizontales turquesa abrazando la proa inclinada (photo-1, photo-2, photo-3!):
    #    - Banda superior en Z = 12.25 m (cruza por encima del muro central)
    #    - Banda media en Z = 10.12 m (alineada exactamente con el remate de la ventana corrida y ala izq.)
    #    - Moldura sutil turquesa de base sobre la marquesina (Z = 5.00 m) no va en foto -> se omite!
    for z_mid, h_band in ((12.26, 0.15), (10.12, 0.15)):
        z0 = z_mid - h_band * 0.5
        z1 = z_mid + h_band * 0.5
        # Calcular hasta qué Y llega la banda antes de tocar la pendiente superior de la aleta
        if z1 >= Z_TOP_NOSE - 0.40:
            continue
        slope = (Z_TOP_NOSE - Z_TOP_BACK) / (Y_BACK - Y_C_TOP)
        y_lim = Y_C_TOP + (Z_TOP_NOSE - 0.38 - z_mid) / slope
        y_end = min(Y_BACK - 0.04, max(yc_at_z(z_mid) + 0.30, y_lim))
        pts0 = prow_contour_xy(z0, dr=0.036, y_back_override=y_end, back_steps=4)
        pts1 = prow_contour_xy(z1, dr=0.036, y_back_override=y_end, back_steps=4)
        ring0 = [(x, y, z0) for x, y in pts0]
        ring1 = [(x, y, z1) for x, y in pts1]
        add_lofted_solid(bm_tq, [ring0, ring1], smooth_ring_edges=smooth_arc)


def build_angled_ground_window_pier(pc):
    """Pilar izquierdo de planta baja (X = -8.05 .. -4.85) con la inconfundible
    ventana trapezoidal de alféizar inclinado ascendente de izquierda a derecha,
    2 parteluces turquesa gruesos, derrame turquesa profundo y reja de hierro (photo-1/2/3).
    """
    p_left = "Ala izquierda y ventana trapezoidal"
    bm_am = pc.get(p_left, "amarillo", "building", "documented")
    bm_tq = pc.get(p_left, "turquesa", "building", "documented")
    bm_td = pc.get(p_left, "turquesa_osc", "building", "documented")
    bm_dk = pc.get(p_left, "vestibulo_osc", "building", "documented")
    bm_ca = pc.get(p_left, "carp_osc", "building", "documented")

    X_P0, X_P1 = -8.05, -4.85
    Y_FRONT = -6.30
    Y_RECESS = -5.78
    Y_BACK = -4.55
    Z_GND = 0.14
    Z_TOP = 4.02

    # Vano trapezoidal real perforado en el muro frontal (Y_FRONT .. Y_RECESS):
    XW0, XW1 = -7.58, -5.42
    ZW_TOP = 2.86
    ZW_BL = 1.24   # alféizar izquierdo más bajo
    ZW_BR = 2.02   # alféizar derecho más alto (acompañando escalera interior!)

    # Muro frontal izquierdo del pilar (entre X_P0 y XW0)
    add_box_bounds(bm_am, X_P0, XW0, Y_FRONT, Y_RECESS, Z_GND, Z_TOP)
    # Muro frontal derecho del pilar (entre XW1 y X_P1)
    add_box_bounds(bm_am, XW1, X_P1, Y_FRONT, Y_RECESS, Z_GND, Z_TOP)
    # Dintel superior sobre la ventana trapezoidal
    add_box_bounds(bm_am, XW0, XW1, Y_FRONT, Y_RECESS, ZW_TOP, Z_TOP)
    # Antepecho trapezoidal inferior bajo el alféizar inclinado (polígono real en XZ!)
    add_extruded_poly_xz(bm_am, [
        (XW0, Z_GND),
        (XW1, Z_GND),
        (XW1, ZW_BR),
        (XW0, ZW_BL),
    ], Y_FRONT, Y_RECESS)

    # Masa posterior del pilar conectando al vestíbulo (cierra el fondo detrás del vano)
    add_box_bounds(bm_am, X_P0, X_P1, Y_RECESS, Y_BACK, Z_GND, Z_TOP)

    # Sutil ranura/zócalo horizontal en la base del pilar amarillo (visible en crop_left_wing.jpg)
    add_box_bounds(bm_am, X_P0 - 0.02, X_P1 + 0.02, Y_FRONT - 0.02, Y_BACK, Z_GND, 0.50)

    # Derrames interiores turquesa profundos alrededor de la ventana trapezoidal
    # Jamba izquierda, jamba derecha, dintel interno y alféizar inclinado turquesa
    add_box_bounds(bm_tq, XW0, XW0 + 0.11, Y_FRONT + 0.01, Y_RECESS, ZW_BL, ZW_TOP)
    add_box_bounds(bm_tq, XW1 - 0.11, XW1, Y_FRONT + 0.01, Y_RECESS, ZW_BR, ZW_TOP)
    add_box_bounds(bm_td, XW0, XW1, Y_FRONT + 0.01, Y_RECESS, ZW_TOP - 0.08, ZW_TOP)
    add_extruded_poly_xz(bm_tq, [
        (XW0, ZW_BL),
        (XW1, ZW_BR),
        (XW1, ZW_BR + 0.11),
        (XW0, ZW_BL + 0.11),
    ], Y_FRONT + 0.01, Y_RECESS)

    # Vidrio oscuro rehundido al fondo del vano trapezoidal
    add_extruded_poly_xz(bm_dk, [
        (XW0 + 0.05, ZW_BL + 0.05),
        (XW1 - 0.05, ZW_BR + 0.05),
        (XW1 - 0.05, ZW_TOP - 0.04),
        (XW0 + 0.05, ZW_TOP - 0.04),
    ], Y_RECESS - 0.06, Y_RECESS + 0.02)

    # 2 gruesos parteluces verticales turquesa dividiendo el vano en 3 huecos (photo-1/2/3!)
    for idx in (1, 2):
        xm = XW0 + (XW1 - XW0) * (idx / 3.0)
        z_bot_m = ZW_BL + (ZW_BR - ZW_BL) * (idx / 3.0)
        add_box_bounds(bm_tq, xm - 0.085, xm + 0.085, Y_FRONT + 0.04, Y_RECESS - 0.02, z_bot_m, ZW_TOP)

    # Reja de hierro oscura en la parte baja de los 3 huecos (barrotes verticales + ondas)
    for bay in range(3):
        bx0 = XW0 + (XW1 - XW0) * (bay / 3.0) + 0.11
        bx1 = XW0 + (XW1 - XW0) * ((bay + 1) / 3.0) - 0.11
        for k in range(3):
            xb = bx0 + (bx1 - bx0) * ((k + 0.5) / 3.0)
            frac = (xb - XW0) / (XW1 - XW0)
            zb = ZW_BL + (ZW_BR - ZW_BL) * frac + 0.09
            add_box_bounds(bm_ca, xb - 0.014, xb + 0.014, Y_FRONT + 0.14, Y_FRONT + 0.18, zb, ZW_TOP - 0.08)
        # Travesaños horizontales de seguridad en la parte baja
        frac_mid = ((bx0 + bx1) * 0.5 - XW0) / (XW1 - XW0)
        z_low = ZW_BL + (ZW_BR - ZW_BL) * frac_mid + 0.35
        for dz in (0.0, 0.32):
            if z_low + dz < ZW_TOP - 0.25:
                add_box_bounds(bm_ca, bx0 - 0.02, bx1 + 0.02, Y_FRONT + 0.13, Y_FRONT + 0.17,
                               z_low + dz - 0.015, z_low + dz + 0.015)


# ==============================================================================
# CONSTRUCCIÓN COMPLETA DEL TEATRO COLÓN
# ==============================================================================

def build_teatro_colon():
    pc = PartCollector()

    # Coordenadas maestras (m):
    # X: izquierda exterior = -10.50, derecha exterior = +10.50 (ancho total 21.00 m)
    # Y: fachada central = -5.65, cuerpo derecho saliente = -6.85, marquesina hasta -8.35, zaga = +17.50
    # Z: andén = 0.00..0.14, marquesina = 4.00..4.92, techo central = 10.85, cuerpo der = 12.25, proa = 14.55
    X_MIN = -10.50
    X_MAX = 10.50
    Y_CENTRAL = -5.65
    Y_RIGHT = -6.85
    Y_VEST = -4.65
    Y_REAR = 17.50
    Z_GND = 0.14

    # ------------------------------------------------------------------
    # 1. TORRE-PROA DE CARABELA (IZQUIERDA, -X)
    # ------------------------------------------------------------------
    build_prow_tower(pc)

    # ------------------------------------------------------------------
    # 2. ALA IZQUIERDA: VENTANA TRAPEZOIDAL, ESQUINA ACRISTALADA, ALERO TURQUESA Y TAMBOR
    # ------------------------------------------------------------------
    build_angled_ground_window_pier(pc)

    p_left = "Ala izquierda y ventana trapezoidal"
    bm_lf_am = pc.get(p_left, "amarillo", "building", "documented")
    bm_lf_tq = pc.get(p_left, "turquesa", "building", "documented")
    bm_lf_td = pc.get(p_left, "turquesa_osc", "building", "documented")
    bm_lf_dk = pc.get(p_left, "vestibulo_osc", "building", "documented")
    bm_lf_ca = pc.get(p_left, "carp_osc", "building", "documented")
    bm_lf_gr = pc.get(p_left, "granito", "building", "documented")

    # Planta baja esquina izquierda (-10.50 .. -8.05, entrada comercial retranqueada, photo-3.jpg)
    add_box_bounds(bm_lf_am, X_MIN, -8.05, -5.65, 1.40, Z_GND, 4.02)
    # Muro lateral izquierdo macizo y continuo (Y = -2.65 .. +1.40) en segunda planta (4.02..8.04),
    # sin solapar el volumen superior (8.04..10.80), con vano real perforado para el calado 4x5 (photo-3.jpg!)
    add_box_bounds(bm_lf_am, X_MIN + 0.45, -7.85, -2.65, 1.40, 4.02, 8.04)
    # Piel lateral (-X = -10.50 .. -10.05) en Z = 4.02 .. 8.04 con vano real del calado (Y = -0.35..0.75, Z = 6.10..7.15)
    add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.45, -2.65, 1.40, 4.02, 6.10)
    add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.45, -2.65, 1.40, 7.15, 8.04)
    add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.45, -2.65, -0.35, 6.10, 7.15)
    add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.45, 0.75, 1.40, 6.10, 7.15)
    # Puerta comercial frontal izquierda + 2 peldaños bajos + ventana en costado -X (photo-3.jpg)
    add_box_bounds(bm_lf_dk, -9.85, -8.35, -5.72, -5.58, 0.42, 3.10)
    add_box_bounds(bm_lf_ca, -9.88, -8.32, -5.74, -5.68, 3.04, 3.12)
    add_box_bounds(bm_lf_ca, -9.88, -9.80, -5.74, -5.68, 0.42, 3.10)
    add_box_bounds(bm_lf_ca, -8.40, -8.32, -5.74, -5.68, 0.42, 3.10)
    add_box_bounds(bm_lf_gr, -10.10, -8.10, -6.28, -5.65, Z_GND, 0.28)
    add_box_bounds(bm_lf_gr, -10.00, -8.15, -6.02, -5.65, 0.28, 0.42)
    # Ventana comercial en el costado izquierdo (-X, photo-3.jpg)
    add_box_bounds(bm_lf_dk, X_MIN - 0.04, X_MIN + 0.14, -5.15, -3.55, 0.72, 2.72)
    add_box_bounds(bm_lf_ca, X_MIN - 0.06, X_MIN + 0.06, -5.18, -3.52, 0.68, 0.76)
    add_box_bounds(bm_lf_ca, X_MIN - 0.06, X_MIN + 0.06, -5.18, -3.52, 2.68, 2.76)
    add_box_bounds(bm_lf_ca, X_MIN - 0.06, X_MIN + 0.06, -4.38, -4.32, 0.72, 2.72)

    # Segunda planta del ala izquierda (Z = 4.02 .. 7.72 m):
    # a) Paño amarillo de transición entre esquina acristalada y la proa (X = -7.85 .. -4.85)
    add_box_bounds(bm_lf_am, -7.85, -4.85, -6.05, 1.40, 4.02, 7.22)
    # Dintel y pilares sobre la ranura oscura superior bajo el alero turquesa (photo-1 & photo-3!)
    add_box_bounds(bm_lf_am, -7.85, -7.08, -6.05, -5.45, 7.22, 7.72)
    add_box_bounds(bm_lf_am, -5.25, -4.85, -6.05, -5.45, 7.22, 7.72)
    add_box_bounds(bm_lf_dk, -7.08, -5.25, -5.82, -5.45, 7.22, 7.72)
    add_box_bounds(bm_lf_ca, -6.22, -6.14, -5.88, -5.78, 7.22, 7.72)
    # Franja vertical turquesa (derrame/banda decorativa al lado izquierdo del paño amarillo, photo-1/2/3!)
    add_box_bounds(bm_lf_tq, -7.24, -7.02, -6.10, -6.02, 4.35, 7.72)

    # b) Cuerpo esquinero volado acristalado (X = -10.80 .. -7.85, photo-1 far-left & photo-3!)
    # Losa / balcón inferior turquesa sobresaliente (Z = 3.92 .. 4.35 m)
    add_box_bounds(bm_lf_tq, -10.95, -7.80, -6.68, -2.60, 3.92, 4.35, bevel=0.02)
    # Muro macizo lateral izquierdo del volumen esquinero (con ventana rectangular lateral)
    add_box_bounds(bm_lf_am, -10.80, -10.22, -6.50, -5.20, 4.35, 7.72)
    add_box_bounds(bm_lf_am, -10.80, -10.22, -3.75, -2.60, 4.35, 7.72)
    add_box_bounds(bm_lf_am, -10.80, -10.22, -5.20, -3.75, 4.35, 5.10)
    add_box_bounds(bm_lf_am, -10.80, -10.22, -5.20, -3.75, 7.12, 7.72)
    # Ventana lateral (-X) del cuerpo esquinero (photo-3.jpg)
    add_box_bounds(bm_lf_dk, -10.64, -10.20, -5.20, -3.75, 5.10, 7.12)
    add_box_bounds(bm_lf_ca, -10.70, -10.60, -5.20, -3.75, 5.10, 5.16)
    add_box_bounds(bm_lf_ca, -10.70, -10.60, -5.20, -3.75, 7.06, 7.12)
    add_box_bounds(bm_lf_ca, -10.70, -10.60, -5.20, -3.75, 6.62, 6.68)
    add_box_bounds(bm_lf_ca, -10.70, -10.60, -4.50, -4.44, 5.10, 7.12)
    # Interior del cuerpo esquinero y gran ventanal vertical multi-cuadro frontal (4 cols x 6 rows!)
    add_box_bounds(bm_lf_am, -10.22, -7.85, -5.75, -2.60, 4.35, 7.72)
    add_box_bounds(bm_lf_dk, -10.22, -7.85, -6.38, -5.75, 4.35, 7.72)
    for c in range(5):
        xc = -10.22 + (2.37) * (c / 4.0)
        add_box_bounds(bm_lf_ca, xc - 0.028, xc + 0.028, -6.44, -6.34, 4.35, 7.72)
    for r in range(7):
        zr = 4.35 + (7.72 - 4.35) * (r / 6.0)
        add_box_bounds(bm_lf_ca, -10.22, -7.85, -6.44, -6.34, zr - 0.024, zr + 0.024)

    # c) Gran alero horizontal turquesa envolvente (Z = 7.72 .. 8.04 m, photo-1/2/3!)
    add_box_bounds(bm_lf_tq, -11.35, -5.00, -7.28, -2.35, 7.72, 8.04, bevel=0.02)

    # d) Cuerpo superior izquierdo sobre el alero (Z = 8.04 .. 10.80 m, retranqueado a Y = -5.25 m)
    # Con vano/loggia oscuro cuadrado profundo junto a la proa (crop_left_wing.jpg) y 2 vanos
    # altos reales perforados en el costado izquierdo -X (crop_prow_left_p3.jpg!)
    add_box_bounds(bm_lf_am, X_MIN + 0.45, -6.92, -5.25, 1.40, 8.04, 10.80)
    add_box_bounds(bm_lf_am, -5.92, -4.70, -5.25, 1.40, 8.04, 10.80)
    add_box_bounds(bm_lf_am, -6.92, -5.92, -5.25, 1.40, 9.68, 10.80)
    add_box_bounds(bm_lf_am, -6.92, -5.92, -4.45, 1.40, 8.04, 9.68)
    add_box_bounds(bm_lf_dk, -6.92, -5.92, -4.55, -4.40, 8.04, 9.68)
    # Piel del costado izquierdo superior (X = -10.50 .. -10.05) con 2 huecos reales (Y=-3.8..-2.7 y -1.8..-0.7)
    add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.45, -5.25, 1.40, 8.04, 8.68)
    add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.45, -5.25, 1.40, 9.44, 10.80)
    add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.45, -5.25, -3.80, 8.68, 9.44)
    add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.45, -2.70, -1.80, 8.68, 9.44)
    add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.45, -0.70, 1.40, 8.68, 9.44)
    for wy0, wy1 in ((-3.80, -2.70), (-1.80, -0.70)):
        add_box_bounds(bm_lf_tq, X_MIN + 0.01, X_MIN + 0.45, wy0, wy1, 8.68, 8.76)
        add_box_bounds(bm_lf_dk, X_MIN + 0.36, X_MIN + 0.48, wy0, wy1, 8.76, 9.44)
    # Franja horizontal turquesa envolvente (Z = 10.12 m, photo-1 & photo-3!) + sutil borde frontal
    add_box_bounds(bm_lf_tq, X_MIN - 0.04, -5.05, -5.30, -5.22, 10.06, 10.18)
    add_box_bounds(bm_lf_tq, X_MIN - 0.05, X_MIN + 0.02, -5.30, 1.44, 10.06, 10.18)
    add_box_bounds(bm_lf_tq, X_MIN - 0.03, -5.05, -5.30, -5.22, 10.72, 10.82)
    # Tambor cilíndrico turquesa adosado sobre el alero esquinero izquierdo (photo-3.jpg!)
    add_cyl(bm_lf_tq, -8.50, -5.30, 8.04, 9.92, 0.98, 0.98, segs=22, smooth=True)
    add_cyl(bm_lf_td, -8.50, -5.30, 9.86, 9.96, 1.00, 1.00, segs=22, smooth=True)

    # Detalles documentados en el paño lateral izquierdo (-X = -10.50, photo-3.jpg):
    # - Calado ornamental 4x5 de bloques perforados empotrado limpiamente en el hueco (Y = -0.35..0.75, Z = 6.10..7.15)
    add_box_bounds(bm_lf_dk, X_MIN + 0.28, X_MIN + 0.46, -0.35, 0.75, 6.10, 7.15)
    for r in range(5):
        zc = 6.10 + (1.05) * (r / 4.0)
        add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.28, -0.35, 0.75, zc - 0.036, zc + 0.036)
    for c in range(6):
        yc = -0.35 + (1.10) * (c / 5.0)
        add_box_bounds(bm_lf_am, X_MIN, X_MIN + 0.28, yc - 0.036, yc + 0.036, 6.10, 7.15)
    # - Puerta lateral secundaria con pequeño alero turquesa y ventanuco de bloques de vidrio (photo-3.jpg)
    add_box_bounds(bm_lf_tq, X_MIN - 0.65, X_MIN + 0.05, -2.25, 1.30, 2.86, 3.04)
    add_box_bounds(bm_lf_td, X_MIN - 0.05, X_MIN + 0.18, 0.05, 1.15, Z_GND, 2.86)
    add_box_bounds(bm_lf_dk, X_MIN - 0.02, X_MIN + 0.22, 0.18, 1.02, Z_GND, 2.74)
    add_box_bounds(bm_lf_dk, X_MIN - 0.03, X_MIN + 0.14, -1.85, -0.55, 1.85, 2.55)

    # ------------------------------------------------------------------
    # 3. PAÑO CENTRAL: MURO DE BLOQUES DE VIDRIO + VENTANA CORRIDA SUPERIOR DE 4 TRAMOS
    # ------------------------------------------------------------------
    p_cen = "Paño central, muro de bloques de vidrio y ventana corrida"
    bm_ce_am = pc.get(p_cen, "amarillo", "building", "documented")
    bm_ce_tq = pc.get(p_cen, "turquesa", "building", "documented")
    bm_ce_td = pc.get(p_cen, "turquesa_osc", "building", "documented")
    bm_ce_te = pc.get(p_cen, "techo", "building", "inferred")

    X_C0 = -4.55     # Empotra limpiamente en el eje de la proa
    X_C1 = 4.95      # Encuentro exacto con el retorno turquesa del cuerpo derecho

    # Muro amarillo central macizo entre marquesina y cubierta, dejando huecos reales para
    # el muro de bloques de vidrio (Z = 4.92..7.42) y la ventana corrida (Z = 9.26..9.84)!
    # Franja intermedia sólida entre bloques de vidrio y ventana corrida (Z = 7.42..9.26)
    add_box_bounds(bm_ce_am, X_C0, X_C1, Y_CENTRAL, Y_CENTRAL + 1.50, 7.42, 9.26)
    # Franja de parapeto superior sobre la ventana corrida (Z = 9.84..10.85)
    add_box_bounds(bm_ce_am, X_C0, X_C1, Y_CENTRAL, Y_CENTRAL + 1.50, 9.84, 10.85)
    # Franja vertical derecha del paño central entre jamba turquesa de bloques y cuerpo derecho
    add_box_bounds(bm_ce_am, 4.10, X_C1, Y_CENTRAL, Y_CENTRAL + 1.50, 4.92, 7.42)
    # Muro de respaldo continuo del vestíbulo superior tras los bloques (cierra volumen sin huecos)
    add_box_bounds(bm_ce_am, X_C0, X_C1, Y_CENTRAL + 0.25, 2.60, 4.00, 10.35)
    # Cubierta plana detrás del parapeto central
    add_box_bounds(bm_ce_te, X_C0 + 0.20, X_C1 - 0.10, Y_CENTRAL + 0.35, 2.50, 10.25, 10.38)

    # GRAN MURO DE BLOQUES DE VIDRIO (32 cols x 10 rows, aspect ratio 3.18:1, photo-1!)
    X_GB0 = -3.95
    X_GB1 = 4.05
    Z_GB0 = 4.92
    Z_GB1 = 7.42
    build_glass_block_panel(pc, p_cen, X_GB0, X_GB1, Y_CENTRAL + 0.04, Z_GB0, Z_GB1,
                            cols=32, rows=10, depth=0.16, evidence="documented")

    # Marco saliente turquesa en L asimétrica (dintel superior + jamba derecha, photo-1/2/3!):
    # A la izquierda el dintel se incrusta directamente contra la curva amarilla de la proa!
    Y_FRAME_OUT = Y_CENTRAL - 0.46
    add_box_bounds(bm_ce_tq, -4.35, X_GB1 + 0.30, Y_FRAME_OUT, Y_CENTRAL + 0.18, Z_GB1, Z_GB1 + 0.30)
    add_box_bounds(bm_ce_tq, X_GB1, X_GB1 + 0.30, Y_FRAME_OUT, Y_CENTRAL + 0.18, Z_GB0, Z_GB1 + 0.30)
    # Sutil remate interior sombreado del marco
    add_box_bounds(bm_ce_td, -4.15, X_GB1, Y_FRAME_OUT + 0.04, Y_CENTRAL + 0.14, Z_GB1 - 0.03, Z_GB1 + 0.01)

    # VENTANA CORRIDA ALTA DE BLOQUES DE VIDRIO (4 tramos separados por 3 machones amarillos, photo-1!)
    Z_CL0 = 9.26
    Z_CL1 = 9.84
    # Bandas turquesa superior e inferior corridas de lado a lado (proa -> cuerpo derecho!)
    add_box_bounds(bm_ce_tq, -4.25, X_C1 + 0.02, Y_CENTRAL - 0.22, Y_CENTRAL + 0.12, Z_CL1, Z_CL1 + 0.16)
    add_box_bounds(bm_ce_tq, -4.25, X_C1 + 0.02, Y_CENTRAL - 0.22, Y_CENTRAL + 0.12, Z_CL0 - 0.16, Z_CL0)
    # 4 tramos de bloques de vidrio (3 filas) con proporciones exactas de crop_glassblocks.jpg
    clerestory_bays = [
        (-3.82, -1.66, 10),   # tramo 1 (junto a proa)
        (-1.42,  1.62, 14),   # tramo 2 (central más ancho)
        ( 1.86,  3.62,  8),   # tramo 3 (derecho medio)
        ( 3.86,  4.90,  5),   # tramo 4 (extremo derecho junto al salto turquesa)
    ]
    for bx0, bx1, n_cols in clerestory_bays:
        build_glass_block_panel(pc, p_cen, bx0, bx1, Y_CENTRAL + 0.06, Z_CL0, Z_CL1,
                                cols=n_cols, rows=3, depth=0.14, evidence="documented")
    # 3 machones amarillos dividiendo los 4 tramos + jamba inicial junto a la proa
    for px0, px1 in ((-4.35, -3.82), (-1.66, -1.42), (1.62, 1.86), (3.62, 3.86)):
        add_box_bounds(bm_ce_am, px0, px1, Y_CENTRAL, Y_CENTRAL + 0.25, Z_CL0, Z_CL1)

    # ------------------------------------------------------------------
    # 4. MARQUESINA CURVA VOLADA SIN COLUMNAS + BARANDA TUBULAR METÁLICA
    # ------------------------------------------------------------------
    p_marq = "Marquesina curva volada y baranda metálica"
    bm_mq_tq = pc.get(p_marq, "turquesa", "building", "documented")
    bm_mq_td = pc.get(p_marq, "turquesa_osc", "building", "documented")
    bm_mq_ci = pc.get(p_marq, "cielorraso", "building", "documented")
    bm_mq_lu = pc.get(p_marq, "plafon_luz", "building", "documented")
    bm_mq_ba = pc.get(p_marq, "baranda", "building", "documented")
    bm_mq_te = pc.get(p_marq, "techo", "building", "documented")

    X_MQ0 = -6.05
    X_MQ1 = 6.60
    Y_MQ_FRONT = -8.35
    Y_MQ_BACK = -4.60
    R_MQ = 0.86
    Z_MQ_BOT = 4.00
    Z_MQ_TOP = 4.92

    # Cielorraso crema-blanco plano (remetido ligeramente dentro del borde goterón turquesa)
    add_rounded_front_slab(bm_mq_ci, X_MQ0 + 0.08, X_MQ1 - 0.08, Y_MQ_FRONT + 0.08, Y_MQ_BACK,
                           Z_MQ_BOT, Z_MQ_BOT + 0.11, r_left=R_MQ - 0.08, r_right=R_MQ - 0.08, segs=18)
    # 5 luminarias circulares empotradas en el cielorraso (3 principales con aro + 2 menores, crop_vestibule.jpg!)
    for lx, rad in ((-4.10, 0.14), (-2.15, 0.08), (-0.25, 0.15), (1.75, 0.08), (3.80, 0.14)):
        add_cyl(bm_mq_lu, lx, -6.95, Z_MQ_BOT - 0.015, Z_MQ_BOT + 0.02, rad, rad, segs=16, smooth=True)
        if rad >= 0.12:
            add_cyl(bm_mq_ba, lx, -6.95, Z_MQ_BOT - 0.010, Z_MQ_BOT + 0.015, rad + 0.028, rad + 0.028, segs=16, smooth=True)

    # Losa estructural principal + frente curvo turquesa en voladizo puro (SIN columnas debajo!)
    add_rounded_front_slab(bm_mq_tq, X_MQ0, X_MQ1, Y_MQ_FRONT, Y_MQ_BACK,
                           Z_MQ_BOT + 0.11, Z_MQ_TOP, r_left=R_MQ, r_right=R_MQ, segs=20)
    # Goterón perimetral inferior turquesa abrazando el cielorraso crema
    add_rounded_front_band(bm_mq_tq, X_MQ0, X_MQ1, Y_MQ_FRONT, Y_MQ_BACK, 0.10,
                           Z_MQ_BOT - 0.02, Z_MQ_BOT + 0.12, r_left=R_MQ, r_right=R_MQ, segs=20)
    # Sutil moldura superior e inferior en relieve sobre el frente curvo (Streamline Art Déco)
    add_rounded_front_band(bm_mq_tq, X_MQ0 - 0.02, X_MQ1 + 0.02, Y_MQ_FRONT - 0.02, Y_MQ_BACK, 0.06,
                           Z_MQ_TOP - 0.07, Z_MQ_TOP + 0.02, r_left=R_MQ + 0.02, r_right=R_MQ + 0.02, segs=20)
    add_rounded_front_band(bm_mq_td, X_MQ0 - 0.012, X_MQ1 + 0.012, Y_MQ_FRONT - 0.012, Y_MQ_BACK, 0.04,
                           Z_MQ_BOT + 0.11, Z_MQ_BOT + 0.16, r_left=R_MQ + 0.012, r_right=R_MQ + 0.012, segs=20)
    # Azotea/piso superior sobrio de la marquesina
    add_rounded_front_slab(bm_mq_te, X_MQ0 + 0.24, X_MQ1 - 0.24, Y_MQ_FRONT + 0.24, Y_CENTRAL + 0.05,
                           Z_MQ_TOP - 0.02, Z_MQ_TOP + 0.02, r_left=R_MQ - 0.24, r_right=R_MQ - 0.24, segs=16)

    # Baranda tubular metálica esbelta sobre el borde curvo de la marquesina (sin alambre de púas!)
    def build_marquee_railing():
        inset = 0.14
        rx0, rx1 = X_MQ0 + inset, X_MQ1 - inset
        ry0 = Y_MQ_FRONT + inset
        ry_ret_l = -6.02   # Empotra limpiamente en el muro amarillo izquierdo
        ry_ret_r = -6.82   # Empotra limpiamente en el muro saliente derecho
        rr = R_MQ - inset

        # Construir trayectoria continua de puntos XY del borde de la baranda
        path = [(rx0, ry_ret_l)]
        cxl, cyl = rx0 + rr, ry0 + rr
        for i in range(9):
            a = math.pi + (math.pi * 0.5) * (i / 8.0)
            path.append((cxl + rr * math.cos(a), cyl + rr * math.sin(a)))
        cxr, cyr = rx1 - rr, ry0 + rr
        for i in range(9):
            a = -math.pi * 0.5 + (math.pi * 0.5) * (i / 8.0)
            path.append((cxr + rr * math.cos(a), cyr + rr * math.sin(a)))
        path.append((rx1, ry_ret_r))

        # 3 tubos horizontales paralelos + pasamanos superior
        for zh, rad in ((Z_MQ_TOP + 0.26, 0.015), (Z_MQ_TOP + 0.56, 0.015), (Z_MQ_TOP + 0.88, 0.022)):
            for i in range(len(path) - 1):
                p0 = (path[i][0], path[i][1], zh)
                p1 = (path[i + 1][0], path[i + 1][1], zh)
                add_tube_segment(bm_mq_ba, p0, p1, rad, segs=8, smooth=True)

        # Postes verticales tubulares distribuidos uniformemente a lo largo del frente y retornos
        post_xy = [
            (rx0, ry_ret_l - 0.18),
            (rx0 + rr * 0.29, ry0 + rr * 0.29),
            (-4.20, ry0),
            (-2.10, ry0),
            (0.00, ry0),
            (2.10, ry0),
            (4.20, ry0),
            (rx1 - rr * 0.29, ry0 + rr * 0.29),
            (rx1, ry_ret_r - 0.14),
        ]
        for px, py in post_xy:
            add_cyl(bm_mq_ba, px, py, Z_MQ_TOP, Z_MQ_TOP + 0.90, 0.022, 0.022, segs=10, smooth=True)
            add_cyl(bm_mq_ba, px, py, Z_MQ_TOP, Z_MQ_TOP + 0.05, 0.045, 0.038, segs=10, smooth=True)

    build_marquee_railing()

    # ------------------------------------------------------------------
    # 5. VESTÍBULO RETRANQUEADO, ESCALINATA, 5 APLIQUES ABANICO Y PUERTA SECUNDARIA
    # ------------------------------------------------------------------
    p_vest = "Vestíbulo de acceso, escalinata y apliques déco"
    bm_ve_am = pc.get(p_vest, "amarillo", "building", "documented")
    bm_ve_tq = pc.get(p_vest, "turquesa", "building", "documented")
    bm_ve_td = pc.get(p_vest, "turquesa_osc", "building", "documented")
    bm_ve_dk = pc.get(p_vest, "vestibulo_osc", "building", "documented")
    bm_ve_ca = pc.get(p_vest, "carp_osc", "building", "documented")
    bm_ve_gr = pc.get(p_vest, "granito", "building", "documented")

    # Muro amarillo retranqueado del vestíbulo con vano real del portal principal
    X_DOOR0, X_DOOR1 = -3.00, 1.80
    Z_PLAT = 0.78
    Z_DOOR_TOP = 3.22

    # Paño izquierdo del muro del vestíbulo, paño derecho, dintel superior y zócalo bajo escalera
    add_box_bounds(bm_ve_am, -4.90, X_DOOR0, Y_VEST, Y_VEST + 1.20, Z_GND, 4.02)
    add_box_bounds(bm_ve_am, X_DOOR1, 3.45, Y_VEST, Y_VEST + 1.20, Z_GND, 4.02)
    add_box_bounds(bm_ve_am, X_DOOR0, X_DOOR1, Y_VEST, Y_VEST + 1.20, Z_DOOR_TOP, 4.02)
    add_box_bounds(bm_ve_am, X_DOOR0, X_DOOR1, Y_VEST, Y_VEST + 1.20, Z_GND, Z_PLAT)
    # Fondo profundo oscuro del vestíbulo interior detrás del acceso principal
    add_box_bounds(bm_ve_dk, X_DOOR0 - 0.10, X_DOOR1 + 0.10, Y_VEST + 0.78, Y_VEST + 1.20, Z_PLAT, Z_DOOR_TOP + 0.05)
    add_box_bounds(bm_ve_dk, X_DOOR0, X_DOOR1, Y_VEST + 0.04, Y_VEST + 0.80, Z_DOOR_TOP - 0.04, Z_DOOR_TOP + 0.02)
    add_box_bounds(bm_ve_gr, X_DOOR0, X_DOOR1, Y_VEST, Y_VEST + 0.80, Z_GND, Z_PLAT)

    # Puertas oscuras de 4 hojas plegables rehundidas dentro del portal principal
    for leaf in range(5):
        xl = X_DOOR0 + (X_DOOR1 - X_DOOR0) * (leaf / 4.0)
        add_box_bounds(bm_ve_ca, xl - 0.045, xl + 0.045, Y_VEST + 0.66, Y_VEST + 0.78, Z_PLAT, Z_DOOR_TOP)
    add_box_bounds(bm_ve_ca, X_DOOR0, X_DOOR1, Y_VEST + 0.66, Y_VEST + 0.78, Z_PLAT + 1.15, Z_PLAT + 1.23)

    # Marco turquesa escalonado del acceso principal (photo-1!)
    add_box_bounds(bm_ve_tq, X_DOOR0 - 0.24, X_DOOR0, Y_VEST - 0.12, Y_VEST + 0.14, Z_PLAT, Z_DOOR_TOP + 0.24)
    add_box_bounds(bm_ve_tq, X_DOOR1, X_DOOR1 + 0.24, Y_VEST - 0.12, Y_VEST + 0.14, Z_PLAT, Z_DOOR_TOP + 0.24)
    add_box_bounds(bm_ve_tq, X_DOOR0 - 0.24, X_DOOR1 + 0.24, Y_VEST - 0.12, Y_VEST + 0.14, Z_DOOR_TOP, Z_DOOR_TOP + 0.24)

    # 5 APLIQUES MURALES TURQUESA EN ABANICO ART DÉCO (3 sobre dintel + 2 flanqueando jambas, crop_vestibule.jpg!)
    for sx in (-2.05, -0.60, 0.85):
        build_artdeco_sconce(pc, p_vest, sx, Y_VEST, 3.64, scale=1.22)
    for sx in (-3.62, 2.42):
        build_artdeco_sconce(pc, p_vest, sx, Y_VEST, 3.04, scale=1.10)

    # 4 Escalones anchos de granito oscuro con remate derecho suavemente redondeado (crop_vestibule.jpg!)
    for s in range(4):
        z0_s = Z_GND + s * 0.16
        z1_s = z0_s + 0.16
        y0_s = -6.18 + s * 0.34
        x1_s = 3.55 - s * 0.22
        add_rounded_front_slab(bm_ve_gr, -4.85, x1_s, y0_s, Y_VEST + 0.10, z0_s, z1_s,
                               r_left=0.0, r_right=0.62 - s * 0.08, segs=12)

    # Alcoba curva y puerta secundaria derecha de 4x4 cuarterones turquesa (X = +3.35 .. +5.55, crop_vestibule.jpg!)
    # Muro amarillo de la alcoba secundaria con esquina curva enlazando al pilar derecho
    add_rounded_front_slab(bm_ve_am, 3.35, 5.55, -5.45, Y_VEST + 1.20, Z_GND, 4.02,
                           r_left=0.55, r_right=0.0, segs=12)
    # Umbral bajo de la puerta secundaria
    add_box_bounds(bm_ve_gr, 3.55, 5.25, -5.68, -5.35, Z_GND, 0.30)
    # Puerta secundaria multipanel (4 cols x 4 rows de cuarterones turquesa-oscuro con bastidor café oscuro!)
    XD2_0, XD2_1 = 3.68, 5.18
    ZD2_0, ZD2_1 = 0.30, 3.08
    YD2 = -5.48
    add_box_bounds(bm_ve_ca, XD2_0 - 0.06, XD2_1 + 0.06, YD2 - 0.06, YD2 + 0.08, ZD2_0, ZD2_1 + 0.06)
    # 4x4 paneles rehundidos turquesa profundo
    pw = (XD2_1 - XD2_0) / 4.0
    ph = (ZD2_1 - ZD2_0) / 4.0
    for c in range(4):
        for r in range(4):
            px0 = XD2_0 + c * pw + 0.045
            px1 = XD2_0 + (c + 1) * pw - 0.045
            pz0 = ZD2_0 + r * ph + 0.055
            pz1 = ZD2_0 + (r + 1) * ph - 0.055
            add_box_bounds(bm_ve_td, px0, px1, YD2 - 0.075, YD2 - 0.03, pz0, pz1)

    # ------------------------------------------------------------------
    # 6. CUERPO LATERAL DERECHO SALIENTE (+X): SALTO TURQUESA, 2 VENTANAS APILADAS Y LOCAL
    # ------------------------------------------------------------------
    p_right = "Cuerpo lateral derecho saliente y ventanas apiladas"
    bm_rg_am = pc.get(p_right, "amarillo", "building", "documented")
    bm_rg_tq = pc.get(p_right, "turquesa", "building", "documented")
    bm_rg_dk = pc.get(p_right, "vestibulo_osc", "building", "documented")
    bm_rg_ca = pc.get(p_right, "carp_osc", "building", "documented")
    bm_rg_pe = pc.get(p_right, "persiana", "building", "documented")
    bm_rg_tr = pc.get(p_right, "terrazo_der", "building", "documented")
    bm_rg_te = pc.get(p_right, "techo", "building", "inferred")

    X_R0 = 4.95
    X_R1 = X_MAX         # +10.50
    Z_R_TOP = 12.25
    Y_R_BACK = 4.40      # Extensión del cuerpo derecho alto antes de escalonar hacia la sala

    # Vano ventana superior (cx=7.80, w=2.30, z=9.22..10.72) y ventana inferior (cx=8.35, w=2.55, z=5.55..7.10)
    # Construimos la fachada frontal del cuerpo derecho (Y_RIGHT .. Y_RIGHT + 0.55) con huecos REALES
    # para ambas ventanas y los 2 respiraderos altos del costado derecho!
    WU_X0, WU_X1, WU_Z0, WU_Z1 = 6.65, 8.95, 9.22, 10.72
    WL_X0, WL_X1, WL_Z0, WL_Z1 = 7.08, 9.63, 5.55, 7.10

    # Zona superior (Z = 7.10 .. Z_R_TOP): alrededor de la ventana superior
    add_box_bounds(bm_rg_am, X_R0, X_R1, Y_RIGHT, Y_RIGHT + 0.55, 7.10, WU_Z0)
    add_box_bounds(bm_rg_am, X_R0, X_R1, Y_RIGHT, Y_RIGHT + 0.55, WU_Z1, Z_R_TOP)
    add_box_bounds(bm_rg_am, X_R0, WU_X0, Y_RIGHT, Y_RIGHT + 0.55, WU_Z0, WU_Z1)
    add_box_bounds(bm_rg_am, WU_X1, X_R1, Y_RIGHT, Y_RIGHT + 0.55, WU_Z0, WU_Z1)
    # Zona media (Z = 3.92 .. 7.10): alrededor de la ventana inferior
    add_box_bounds(bm_rg_am, X_R0, X_R1, Y_RIGHT, Y_RIGHT + 0.55, 3.92, WL_Z0)
    add_box_bounds(bm_rg_am, X_R0, WL_X0, Y_RIGHT, Y_RIGHT + 0.55, WL_Z0, WL_Z1)
    add_box_bounds(bm_rg_am, WL_X1, X_R1, Y_RIGHT, Y_RIGHT + 0.55, WL_Z0, WL_Z1)

    # Volumen lateral derecho (detrás de la piel frontal) con los 2 respiraderos cuadrados altos
    # en el costado derecho (+X = 10.50, documentados en crop_right_top_p2.jpg!)
    add_box_bounds(bm_rg_am, X_R0, X_R1 - 0.45, Y_RIGHT + 0.55, Y_R_BACK, 3.92, Z_R_TOP)
    # Piel del costado derecho (+X) perforada por 2 respiraderos altos (Y = 0.2..1.0 y Y = 2.1..2.9, Z = 8.4..9.2)
    add_box_bounds(bm_rg_am, X_R1 - 0.45, X_R1, Y_RIGHT + 0.55, Y_R_BACK, 3.92, 8.40)
    add_box_bounds(bm_rg_am, X_R1 - 0.45, X_R1, Y_RIGHT + 0.55, Y_R_BACK, 9.20, Z_R_TOP)
    add_box_bounds(bm_rg_am, X_R1 - 0.45, X_R1, Y_RIGHT + 0.55, 0.20, 8.40, 9.20)
    add_box_bounds(bm_rg_am, X_R1 - 0.45, X_R1, 1.00, 2.10, 8.40, 9.20)
    add_box_bounds(bm_rg_am, X_R1 - 0.45, X_R1, 2.90, Y_R_BACK, 8.40, 9.20)
    for vy0, vy1 in ((0.20, 1.00), (2.10, 2.90)):
        add_box_bounds(bm_rg_dk, X_R1 - 0.48, X_R1 - 0.38, vy0, vy1, 8.40, 9.20)

    # Cubierta plana técnica del cuerpo derecho (tras ligero parapeto perimetral)
    add_box_bounds(bm_rg_te, X_R0 + 0.25, X_R1 - 0.25, Y_RIGHT + 0.25, Y_R_BACK - 0.25, Z_R_TOP - 0.08, Z_R_TOP + 0.02)

    # ICÓNICA BANDA / RETORNO VERTICAL TURQUESA DEL CUERPO DERECHO (X = +4.95, Y = -6.85 .. -5.65,
    # corre de arriba a abajo desde la azotea Z=12.25 hasta la marquesina Z=4.92, photo-1/2/3!)
    add_box_bounds(bm_rg_tq, X_R0 - 0.04, X_R0 + 0.04, Y_RIGHT - 0.01, Y_CENTRAL + 0.06, 4.92, Z_R_TOP + 0.01)

    # EXACTAMENTE DOS VENTANAS RECTANGULARES APILADAS con grueso marco turquesa saliente!
    build_recessed_turquoise_window(pc, p_right, cx=7.80, y_wall=Y_RIGHT, z_bot=9.22,
                                    w=2.30, h=1.50, frame_t=0.14, frame_proj=0.23, reveal_d=0.30)
    build_recessed_turquoise_window(pc, p_right, cx=8.35, y_wall=Y_RIGHT, z_bot=5.55,
                                    w=2.55, h=1.55, frame_t=0.14, frame_proj=0.23, reveal_d=0.30,
                                    has_transom=True)

    # PLANTA BAJA DERECHA (Z = 0.14 .. 3.92 m, crop_right_bot_p2.jpg!):
    # 1) Pilastra amarilla redondeada junto a la puerta secundaria (X = +5.48 .. +6.88)
    add_rounded_front_slab(bm_rg_am, 5.48, 6.88, -6.68, Y_R_BACK, Z_GND, 3.92,
                           r_left=0.62, r_right=0.0, segs=14)
    # Zócalo rasante sutil en la base del pilar derecho
    add_rounded_front_slab(bm_rg_am, 5.46, 6.90, -6.70, -5.60, Z_GND, 0.50,
                           r_left=0.64, r_right=0.0, segs=14)
    # 2) Machón derecho extremo (X = +9.68 .. +10.50)
    add_box_bounds(bm_rg_am, 9.68, X_R1, -6.68, Y_R_BACK, Z_GND, 3.92)
    add_box_bounds(bm_rg_am, 9.66, X_R1 + 0.02, -6.70, -5.60, Z_GND, 0.50)
    # 3) Muro retranqueado del local/servicio derecho (X = +6.88 .. +9.68, Y = -6.18)
    add_box_bounds(bm_rg_am, 6.88, 9.68, -6.02, Y_R_BACK, Z_GND, 3.92)
    add_box_bounds(bm_rg_am, 6.88, 9.68, -6.18, -6.02, Z_GND, 3.40)
    add_box_bounds(bm_rg_am, 6.88, 9.68, -6.18, -6.02, 3.74, 3.92)
    # 3 respiraderos rectangulares altos reales perforados sobre el dintel del local derecho (crop_right_bot_p2.jpg!)
    transom_piers = [(6.88, 7.05), (7.69, 7.93), (8.57, 8.81), (9.45, 9.68)]
    for tx0, tx1 in transom_piers:
        add_box_bounds(bm_rg_am, tx0, tx1, -6.18, -6.02, 3.40, 3.74)
    for idx in range(3):
        tx0 = 7.05 + idx * 0.88
        add_box_bounds(bm_rg_dk, tx0, tx0 + 0.64, -6.04, -5.96, 3.40, 3.74)
    # Umbral de terrazo rojizo en dos peldaños bajos
    add_box_bounds(bm_rg_tr, 6.88, 9.68, -6.76, -6.16, Z_GND, 0.25)
    add_box_bounds(bm_rg_tr, 6.88, 9.68, -6.50, -6.16, 0.25, 0.36)
    # Mitad izquierda del vano derecho: persiana metálica enrollable + murete bajo turquesa
    add_box_bounds(bm_rg_tq, 7.00, 8.56, -6.24, -6.14, 0.36, 1.38)
    add_box_bounds(bm_rg_pe, 7.02, 8.52, -6.23, -6.14, 1.38, 3.12)
    for k in range(11):
        zs = 1.48 + k * 0.15
        add_box_bounds(bm_rg_ca, 7.02, 8.52, -6.26, -6.22, zs, zs + 0.022)
    # Mitad derecha del vano derecho: marco turquesa abierto en U + hoja de puerta de servicio oscura visible!
    add_box_bounds(bm_rg_tq, 8.56, 8.70, -6.25, -6.14, 0.36, 3.16)   # jamba izq
    add_box_bounds(bm_rg_tq, 9.54, 9.66, -6.25, -6.14, 0.36, 3.16)   # jamba der
    add_box_bounds(bm_rg_tq, 8.56, 9.66, -6.25, -6.14, 3.04, 3.16)   # dintel
    add_box_bounds(bm_rg_ca, 8.70, 9.54, -6.21, -6.15, 0.36, 3.04)   # hoja de puerta oscura visible
    add_box_bounds(bm_rg_dk, 8.78, 9.46, -6.22, -6.19, 1.72, 2.86)   # cuarterón superior rehundido
    add_box_bounds(bm_rg_dk, 8.78, 9.46, -6.22, -6.19, 0.52, 1.56)   # cuarterón inferior rehundido

    # ------------------------------------------------------------------
    # 7. COSTADO IZQUIERDO DE SALA (DOCUMENTADO EN photo-3.jpg) Y MASA NEUTRA INFERIDA DE SALA Y ZAGA
    # ------------------------------------------------------------------
    # Costado izquierdo largo (photo-3.jpg muestra pilastras turquesa verticales, paños texturizados y remate turquesa)
    p_flank_l = "Costado izquierdo articulado de la sala"
    bm_fl_ab = pc.get(p_flank_l, "amarillo_bajo", "building", "documented")
    bm_fl_am = pc.get(p_flank_l, "amarillo", "building", "documented")
    bm_fl_tq = pc.get(p_flank_l, "turquesa", "building", "documented")

    Z_HALL = 9.55
    # Pared lateral izquierda documentada (Y = 1.40 .. 14.20)
    add_box_bounds(bm_fl_ab, X_MIN, X_MIN + 0.45, 1.40, 14.20, Z_GND, Z_HALL - 0.30)
    # Franja superior amarilla + cornisa corrida turquesa en el costado izquierdo (photo-3.jpg!)
    add_box_bounds(bm_fl_am, X_MIN - 0.03, X_MIN + 0.45, 1.40, 14.20, Z_HALL - 0.30, Z_HALL)
    add_box_bounds(bm_fl_tq, X_MIN - 0.10, X_MIN + 0.15, 1.36, 14.24, Z_HALL - 0.20, Z_HALL + 0.04)
    # 5 pilastras verticales turquesa esbeltas dividiendo los paños del costado izquierdo (photo-3.jpg!)
    for py in (1.52, 4.10, 6.68, 9.26, 11.84):
        add_box_bounds(bm_fl_tq, X_MIN - 0.10, X_MIN + 0.06, py - 0.12, py + 0.12, Z_GND, Z_HALL - 0.16)

    # Masa neutra inferida de sala y zaga (evidence = "inferred": sin ventanas ni cúpula inventadas!)
    p_sala = "Masa neutra inferida de sala y zaga"
    bm_sa_in = pc.get(p_sala, "sala_inferida", "building", "inferred")
    bm_sa_te = pc.get(p_sala, "techo", "building", "inferred")

    # Cuerpo principal de la sala de proyecciones (sin solapar el cuerpo derecho documentado Y <= 4.40!)
    add_box_bounds(bm_sa_in, X_MIN + 0.45, X_R0, 1.40, 14.20, Z_GND, Z_HALL)
    add_box_bounds(bm_sa_in, X_R0, X_MAX, Y_R_BACK, 14.20, Z_GND, Z_HALL)
    # Escalonamiento sobrio de zaga / caja escénica neutra (Y = 14.20 .. 17.50, ligeramente más baja y remetida)
    add_box_bounds(bm_sa_in, X_MIN + 0.40, X_MAX - 0.40, 14.20, Y_REAR, Z_GND, Z_HALL - 0.45)
    # Parapetos perimetrales sobrios y cubiertas planas neutras (sin cúpula ni linternas inventadas!)
    add_box_bounds(bm_sa_te, X_MIN + 0.30, X_R0, 1.60, 14.00, Z_HALL - 0.04, Z_HALL + 0.06)
    add_box_bounds(bm_sa_te, X_R0, X_MAX - 0.28, Y_R_BACK, 14.00, Z_HALL - 0.04, Z_HALL + 0.06)
    add_box_bounds(bm_sa_te, X_MIN + 0.65, X_MAX - 0.65, 14.20, Y_REAR - 0.25, Z_HALL - 0.48, Z_HALL - 0.38)
    # Cierre sobrio del borde superior del parapeto de sala y zaga (sin solapes coplanares en esquinas!)
    add_box_bounds(bm_sa_in, X_MIN + 0.45, X_MAX - 0.28, 13.95, 14.20, Z_HALL, Z_HALL + 0.28)
    add_box_bounds(bm_sa_in, X_MAX - 0.28, X_MAX, Y_R_BACK, 14.20, Z_HALL, Z_HALL + 0.28)
    add_box_bounds(bm_sa_in, X_MIN + 0.40, X_MAX - 0.40, Y_REAR - 0.24, Y_REAR, Z_HALL - 0.45, Z_HALL - 0.24)
    add_box_bounds(bm_sa_in, X_MIN + 0.40, X_MIN + 0.64, 14.20, Y_REAR - 0.24, Z_HALL - 0.45, Z_HALL - 0.24)
    add_box_bounds(bm_sa_in, X_MAX - 0.64, X_MAX - 0.40, 14.20, Y_REAR - 0.24, Z_HALL - 0.45, Z_HALL - 0.24)

    # ------------------------------------------------------------------
    # 8. ANDÉN PEATONAL ESQUINERO Y CALZADA DE CONTEXTO (role="context")
    # ------------------------------------------------------------------
    p_ctx = "Andén peatonal y contexto urbano"
    bm_an = pc.get(p_ctx, "anden", "context", "documented")
    bm_ca = pc.get(p_ctx, "calzada", "context", "documented")

    # Andén rasante desde Z = 0.00 hasta Z = 0.14 con esquina delantera izquierda suavemente redondeada
    add_rounded_front_slab(bm_an, X_MIN - 2.15, X_MAX + 1.10, -10.50, Y_REAR + 0.80,
                           0.0, Z_GND, r_left=1.65, r_right=0.0, segs=14)
    # Franja sobria de calzada alrededor del frente y costado esquinero izquierdo (apoyada en Z = 0.00)
    add_box_bounds(bm_ca, X_MIN - 3.60, X_MAX + 1.40, -12.10, Y_REAR + 1.00, 0.0, 0.04)

    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB (Y .BLEND OPCIONAL)
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit("Uso: blender -b --factory-startup --python teatro-colon.py -- <salida.glb> [--save-blend <ruta.blend>]")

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

    pc = build_teatro_colon()
    objs = pc.build_objects(scene, materials)

    min_z = min(v.co.z for o in objs for v in o.data.vertices)
    if abs(min_z) > 1e-4:
        for o in objs:
            for v in o.data.vertices:
                v.co.z -= min_z
            o.data.update()

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from pbr_lib import upgrade_objects_to_pbr
    upgrade_objects_to_pbr(objs, palette_spec={
        "mat-vidrio_blq": ("glass_block", 0.62),
        "mat-bloque_vidrio": ("glass_block", 0.62),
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
