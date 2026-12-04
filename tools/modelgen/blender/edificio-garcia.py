"""
Generador Blender (bpy + bmesh) del Edificio García (c. 1939, Paseo Bolívar,
Barranquilla) para Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons, dominio público PD-self):
- photo-1.jpg: Jdvillalobos — vista de esquina curva, dos balcones volados
  continuos, mamparas de bloques de vidrio y torre escalonada.
- photo-2.jpg: José David Villalobos — vista complementaria con acceso déco
  de franjas horizontales, balcones volados rectos del costado izquierdo y
  coronamiento superior.

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Fachada Carrera (costado largo izquierdo en foto) mirando a Blender -Y -> glTF +Z.
- Fachada Calle (frente corto derecho en foto) mirando a Blender +X -> glTF +X.
- Esquina curva icónica orientada hacia (+X, -Y) en Blender -> (+X, +Z) en glTF,
  coincidiendo exactamente con la cámara inicial 3/4 de la experiencia Three.js.
- Cada objeto de malla lleva exactamente un material, transformación identidad,
  nombre semántico "edificio-garcia · <parte>" y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python edificio-garcia.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix

SLUG = "edificio-garcia"
DISPLAY_NAME = "Edificio García"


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
    "zocalo":      ("#54524a", 0.90, 0.02),  # estuco oscuro del basamento comercial P1
    "estuco_med":  ("#7d7a70", 0.88, 0.02),  # estuco gris-taupe de P2 bajo el voladizo
    "estuco_cla":  ("#c6c4bc", 0.88, 0.02),  # estuco gris claro granulado de balcones y P3–P6
    "soffit":      ("#dad2bc", 0.82, 0.02),  # cielorraso crema bajo losas voladas y remates
    "crema":       ("#e8e0c9", 0.78, 0.03),  # recercos de ventanas, parteluces y marcos de mamparas
    "carp_blanca": ("#f3f1ea", 0.62, 0.04),  # carpintería blanca reticulada de ventanas
    "carp_verde":  ("#5c7d72", 0.65, 0.05),  # carpintería verde-salvia en ventanal curvo P3
    "vidrio_blq":  ("#a9bfb6", 0.16, 0.12),  # bloques de vidrio translúcidos (vitrina y mamparas)
    "vidrio_osc":  ("#25313a", 0.22, 0.18),  # acristalamiento oscuro interior
    "persiana":    ("#8d9295", 0.46, 0.52),  # persianas metálicas enrollables acanaladas
    "metal_osc":   ("#3e4144", 0.54, 0.40),  # viseras metálicas inclinadas, rejas y ranuras
    "techo":       ("#9e9a90", 0.92, 0.01),  # losas planas de terrazas y cubiertas
    "vegetacion":  ("#4d6a3c", 0.86, 0.01),  # follaje discreto de terrazas (documentado en foto-1/2)
    "anden":       ("#b6b0a4", 0.92, 0.01),  # andén y sardinel curvo de esquina (contexto)
    "calzada":     ("#706e69", 0.95, 0.01),  # borde vial de contexto
}


# ==============================================================================
# UTILIDADES BMESH PARA VOLUMETRÍA STREAMLINE MODERNE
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
            "zocalo": "estuco oscuro",
            "estuco_med": "estuco medio",
            "estuco_cla": "estuco claro",
            "soffit": "cielorraso crema",
            "crema": "recercos crema",
            "carp_blanca": "carpintería blanca",
            "carp_verde": "carpintería verde",
            "vidrio_blq": "bloques de vidrio",
            "vidrio_osc": "vidrio oscuro",
            "persiana": "persianas metálicas",
            "metal_osc": "herrajes y viseras",
            "techo": "losa cubierta",
            "vegetacion": "vegetación terraza",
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


def add_extruded_poly_xy(bm, pts_xy, z0, z1, smooth_indices=None):
    """Extruye un polígono cerrado 2D (x, y) de z0 a z1.
    smooth_indices: conjunto de índices de arista lateral que deben suavizarse (curvas).
    """
    if len(pts_xy) < 3 or z1 - z0 <= 1e-5:
        return
    # Garantizar orientación antihoraria en XY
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


def rounded_corner_rect_xy(x0, x1, y0, y1, radius, segs=24):
    """Polígono rectangular [x0..x1] x [y0..y1] con su esquina (+x1, y0) redondeada
    (en Blender +X, -Y = esquina icónica hacia glTF +X, +Z).
    Devuelve (pts_xy, smooth_edge_indices).
    """
    r = min(radius, (x1 - x0) * 0.48, (y1 - y0) * 0.48)
    cx = x1 - r
    cy = y0 + r
    pts = [(x0, y0), (cx, y0)]
    arc_start = len(pts) - 1
    # Arco de -pi/2 (x=cx, y=y0) a 0 (x=x1, y=cy) en sentido antihorario
    for i in range(1, segs + 1):
        a = -math.pi * 0.5 + (math.pi * 0.5) * (i / segs)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    smooth_edges = set(range(arc_start, arc_start + segs))
    pts.append((x1, y1))
    pts.append((x0, y1))
    return pts, smooth_edges


def add_rounded_corner_block(bm, x0, x1, y0, y1, z0, z1, radius, segs=24):
    pts, sm = rounded_corner_rect_xy(x0, x1, y0, y1, radius, segs=segs)
    add_extruded_poly_xy(bm, pts, z0, z1, smooth_indices=sm)


def add_curved_parapet_strip(bm, x_left, y_back, x_right, y_front, radius, thickness,
                             z0, z1, segs=24, include_left_return=True, include_right_return=True):
    """Antepecho continuo en L con esquina curva (+x_right, y_front) suavizada.
    Corre desde x_left a lo largo de y=y_front, da la curva en (+x_right, y_front)
    y sigue a lo largo de x=x_right hasta y_back.
    """
    r_out = radius
    r_in = max(0.2, radius - thickness)
    cx = x_right - r_out
    cy = y_front + r_out

    # Borde exterior en orden antihorario: (x_left, y_front) -> arco -> (x_right, y_back)
    outer = [(x_left, y_front)]
    for i in range(segs + 1):
        a = -math.pi * 0.5 + (math.pi * 0.5) * (i / segs)
        outer.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
    outer.append((x_right, y_back))

    # Borde interior en orden inverso: (x_right - t, y_back) -> arco interior -> (x_left, y_front + t)
    inner = [(x_right - thickness, y_back)]
    for i in range(segs, -1, -1):
        a = -math.pi * 0.5 + (math.pi * 0.5) * (i / segs)
        inner.append((cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
    inner.append((x_left, y_front + thickness))

    # Construir como cadena limpia de segmentos cuadrangulares (evita ngons cóncavos)
    # Emparejar puntos exteriores e interiores uno a uno:
    inner_fwd = list(reversed(inner))
    n = len(outer)
    tmp = bmesh.new()
    bo = [tmp.verts.new((x, y, z0)) for x, y in outer]
    bi = [tmp.verts.new((x, y, z0)) for x, y in inner_fwd]
    to = [tmp.verts.new((x, y, z1)) for x, y in outer]
    ti = [tmp.verts.new((x, y, z1)) for x, y in inner_fwd]

    for i in range(n - 1):
        is_curve = (1 <= i <= segs)
        # Cara exterior
        fo = tmp.faces.new((bo[i], bo[i + 1], to[i + 1], to[i]))
        fo.smooth = is_curve
        # Cara interior
        fi = tmp.faces.new((bi[i + 1], bi[i], ti[i], ti[i + 1]))
        fi.smooth = is_curve
        # Cara superior
        tmp.faces.new((to[i], to[i + 1], ti[i + 1], ti[i])).smooth = False
        # Cara inferior
        tmp.faces.new((bi[i], bi[i + 1], bo[i + 1], bo[i])).smooth = False
    # Tapas extremas
    if include_left_return:
        tmp.faces.new((bi[0], bo[0], to[0], ti[0])).smooth = False
    if include_right_return:
        tmp.faces.new((bo[-1], bi[-1], ti[-1], to[-1])).smooth = False
    _merge_bmesh(bm, tmp)


def add_arc_ribbon(bm, cx, cy, r_in, r_out, a0, a1, z0, z1, segs=14, smooth=True):
    """Sector anular vertical extruido de z0 a z1 entre ángulos a0 y a1 (radianes en XY)."""
    tmp = bmesh.new()
    bo, bi, to, ti = [], [], [], []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * (i / segs)
        ca, sa = math.cos(a), math.sin(a)
        bo.append(tmp.verts.new((cx + r_out * ca, cy + r_out * sa, z0)))
        bi.append(tmp.verts.new((cx + r_in * ca, cy + r_in * sa, z0)))
        to.append(tmp.verts.new((cx + r_out * ca, cy + r_out * sa, z1)))
        ti.append(tmp.verts.new((cx + r_in * ca, cy + r_in * sa, z1)))
    for i in range(segs):
        tmp.faces.new((bo[i], bo[i + 1], to[i + 1], to[i])).smooth = smooth
        tmp.faces.new((bi[i + 1], bi[i], ti[i], ti[i + 1])).smooth = smooth
        tmp.faces.new((to[i], to[i + 1], ti[i + 1], ti[i])).smooth = False
        tmp.faces.new((bi[i], bi[i + 1], bo[i + 1], bo[i])).smooth = False
    tmp.faces.new((bi[0], bo[0], to[0], ti[0])).smooth = False
    tmp.faces.new((bo[-1], bi[-1], ti[-1], to[-1])).smooth = False
    _merge_bmesh(bm, tmp)


# ==============================================================================
# ELEMENTOS ARQUITECTÓNICOS DEL EDIFICIO GARCÍA
# ==============================================================================

def build_window(pc, part_name, x, y, z_bot, w, h, face_axis="-Y",
                 cols=3, rows=2, sash_mat="carp_blanca", has_awning=False,
                 evidence="documented"):
    """Ventana modernista con recerco crema, alféizar volado, vidrio oscuro rehundido,
    retícula de carpintería multi-cuadro y visera metálica inclinada opcional.
    face_axis: '-Y' (fachada Carrera), '+X' (fachada Calle), '+Y' o '-X'.
    """
    bm_cr = pc.get(part_name, "crema", "building", evidence)
    bm_sa = pc.get(part_name, sash_mat, "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)
    bm_me = pc.get(part_name, "metal_osc", "building", evidence)

    angle_map = {"-Y": 0.0, "+X": math.pi * 0.5, "+Y": math.pi, "-X": -math.pi * 0.5}
    ang = angle_map[face_axis]
    cs, sn = math.cos(ang), math.sin(ang)

    def place(bm, u, v_out, zc, su, sv, sz, tilt_x=0.0):
        # Local: u a lo largo del muro, v_out hacia AFUERA (-Y cuando ang=0)
        # Cuando ang=0: dx = u, dy = -v_out
        # Rotado por ang alrededor de Z:
        lx, ly = u, -v_out
        wx = x + lx * cs - ly * sn
        wy = y + lx * sn + ly * cs
        add_box(bm, wx, wy, zc, su, sv, sz, rot_z=ang, rot_x=tilt_x)

    zc = z_bot + h * 0.5
    frame_w = 0.16
    # Recerco crema sobresaliente (jambas + dintel + alféizar)
    place(bm_cr, -(w * 0.5 + frame_w * 0.5), 0.03, zc, frame_w, 0.12, h + 0.04)
    place(bm_cr, +(w * 0.5 + frame_w * 0.5), 0.03, zc, frame_w, 0.12, h + 0.04)
    place(bm_cr, 0.0, 0.03, z_bot + h + 0.06, w + frame_w * 2.0, 0.12, 0.12)
    place(bm_cr, 0.0, 0.07, z_bot - 0.06, w + frame_w * 2.15, 0.22, 0.12)

    # Vidrio oscuro ligeramente retranqueado dentro del recerco
    place(bm_vi, 0.0, -0.02, zc, w, 0.06, h)

    # Bastidor perimetral y retícula de carpintería (parteluces y travesaños)
    place(bm_sa, 0.0, 0.015, z_bot + 0.03, w, 0.05, 0.055)
    place(bm_sa, 0.0, 0.015, z_bot + h - 0.03, w, 0.05, 0.055)
    for c in range(cols + 1):
        u = -w * 0.5 + w * (c / cols)
        thick = 0.055 if c in (0, cols) or (cols % 2 == 0 and c == cols // 2) else 0.032
        place(bm_sa, u, 0.018, zc, thick, 0.05, h)
    for r in range(1, rows):
        zr = z_bot + h * (r / rows)
        place(bm_sa, 0.0, 0.018, zr, w, 0.045, 0.032)

    # Visera metálica inclinada (guardapolvo / quiebrasol) con soportes laterales (foto-1)
    if has_awning:
        awn_w = w + frame_w * 1.8
        awn_d = 0.48
        # Placa inclinada hacia abajo ~28° (rot_x negativo inclina -Y hacia abajo)
        place(bm_me, 0.0, 0.24, z_bot + h + 0.04, awn_w, awn_d, 0.045, tilt_x=math.radians(26))
        for side in (-1, 1):
            place(bm_me, side * (awn_w * 0.46), 0.16, z_bot + h - 0.06, 0.035, 0.34, 0.24)


def build_curved_ribbon_window(pc, part_name, cx, cy, radius, z_bot, h,
                               a0, a1, bays=3, sash_mat="carp_blanca",
                               has_awning=False, evidence="documented"):
    """Ventanal corrido curvo de esquina (3 tramos separados por pilares crema, foto-1)."""
    bm_cr = pc.get(part_name, "crema", "building", evidence)
    bm_sa = pc.get(part_name, sash_mat, "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)
    bm_me = pc.get(part_name, "metal_osc", "building", evidence)

    # Alféizar y dintel curvos continuos en crema
    add_arc_ribbon(bm_cr, cx, cy, radius - 0.14, radius + 0.14, a0 - 0.05, a1 + 0.05, z_bot - 0.12, z_bot, segs=18)
    add_arc_ribbon(bm_cr, cx, cy, radius - 0.12, radius + 0.08, a0 - 0.05, a1 + 0.05, z_bot + h, z_bot + h + 0.14, segs=18)
    # Vidrio oscuro curvo continuo rehundido
    add_arc_ribbon(bm_vi, cx, cy, radius - 0.18, radius - 0.04, a0, a1, z_bot, z_bot + h, segs=18)

    # Pilares verticales crema dividiendo los 3 tramos curvos + carpintería interna
    span = a1 - a0
    for b in range(bays + 1):
        a = a0 + span * (b / bays)
        px = cx + (radius + 0.01) * math.cos(a)
        py = cy + (radius + 0.01) * math.sin(a)
        add_box(bm_cr, px, py, z_bot + h * 0.5, 0.22, 0.22, h + 0.04, rot_z=a)
    # Montantes y travesaños curvos de cada tramo
    sub_segs = bays * 3
    for s in range(sub_segs + 1):
        if s % 3 == 0:
            continue
        a = a0 + span * (s / sub_segs)
        px = cx + (radius - 0.01) * math.cos(a)
        py = cy + (radius - 0.01) * math.sin(a)
        add_box(bm_sa, px, py, z_bot + h * 0.5, 0.07, 0.045, h, rot_z=a)
    for frac in (0.04, 0.50, 0.96):
        zh = z_bot + h * frac
        add_arc_ribbon(bm_sa, cx, cy, radius - 0.04, radius + 0.02, a0, a1, zh - 0.025, zh + 0.025, segs=18)

    # Viseras metálicas inclinadas sobre el ventanal curvo de P3 (foto-1!)
    if has_awning:
        for b in range(bays):
            am = a0 + span * ((b + 0.5) / bays)
            bay_len = (radius + 0.22) * (span / bays) * 0.96
            ax = cx + (radius + 0.24) * math.cos(am)
            ay = cy + (radius + 0.24) * math.sin(am)
            # Normal hacia afuera es (cos(am), sin(am)); rot_z = am + pi/2 alinea -Y hacia afuera
            add_box(bm_me, ax, ay, z_bot + h + 0.04, bay_len, 0.44, 0.04,
                    rot_z=am + math.pi * 0.5, rot_x=math.radians(22))


def build_glass_block_screen(pc, part_name, cx, cy, z_base, depth=1.32, height=1.18,
                             axis="Y", evidence="documented"):
    """Mampara divisoria de bloques de vidrio sobre el balcón con bolardo curvo crema (foto-1/2).
    axis='Y': perpendicular a la fachada Carrera (corre en Y desde el muro hasta el antepecho).
    axis='X': perpendicular a la fachada Calle (corre en X desde el muro hasta el antepecho).
    """
    bm_cr = pc.get(part_name, "crema", "building", evidence)
    bm_gb = pc.get(part_name, "vidrio_blq", "building", evidence)

    ang = 0.0 if axis == "X" else math.pi * 0.5
    cs, sn = math.cos(ang), math.sin(ang)

    def place(bm, along, across, zc, sa, sc, sz):
        wx = cx + along * cs - across * sn
        wy = cy + along * sn + across * cs
        add_box(bm, wx, wy, zc, sa, sc, sz, rot_z=ang)

    t_frame = 0.11
    # Bolardo / base cilíndrica en el extremo exterior del antepecho
    out_sign = 1.0 if axis == "X" else -1.0
    bx = cx + (out_sign * depth * 0.44) * cs
    by = cy + (out_sign * depth * 0.44) * sn
    add_cyl(bm_cr, bx, by, z_base - 0.10, z_base + 0.10, 0.20, 0.20, segs=12, smooth=True)

    # Marco perimetral crema
    place(bm_cr, 0.0, 0.0, z_base + 0.05, depth, 0.14, 0.10)
    place(bm_cr, 0.0, 0.0, z_base + height - 0.05, depth, 0.14, 0.10)
    place(bm_cr, -depth * 0.5 + 0.055, 0.0, z_base + height * 0.5, t_frame, 0.14, height)
    place(bm_cr, +depth * 0.5 - 0.055, 0.0, z_base + height * 0.5, t_frame, 0.14, height)

    # Panel translúcido de bloques de vidrio + retícula 6x5 de juntas en relieve
    inner_d = depth - 0.22
    inner_h = height - 0.20
    place(bm_gb, 0.0, 0.0, z_base + height * 0.5, inner_d, 0.08, inner_h)
    cols, rows = 6, 5
    for c in range(1, cols):
        u = -inner_d * 0.5 + inner_d * (c / cols)
        place(bm_cr, u, 0.0, z_base + height * 0.5, 0.026, 0.105, inner_h)
    for r in range(1, rows):
        zr = z_base + 0.10 + inner_h * (r / rows)
        place(bm_cr, 0.0, 0.0, zr, inner_d, 0.105, 0.026)


def build_rolling_shutter_bay(pc, part_name, x, y, w, h_door=2.85, face_axis="+X",
                              open_grille=False, evidence="documented"):
    """Vano comercial de planta baja con derrame real, persiana metálica acanalada y calado superior."""
    bm_sh = pc.get(part_name, "persiana", "building", evidence)
    bm_dk = pc.get(part_name, "metal_osc", "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)
    bm_zo = pc.get(part_name, "zocalo", "building", evidence)

    ang = 0.0 if face_axis == "-Y" else math.pi * 0.5
    cs, sn = math.cos(ang), math.sin(ang)

    def place(bm, u, v_out, zc, su, sv, sz):
        lx, ly = u, -v_out
        wx = x + lx * cs - ly * sn
        wy = y + lx * sn + ly * cs
        add_box(bm, wx, wy, zc, su, sv, sz, rot_z=ang)

    # Jamba y dintel salientes en estuco oscuro para dar profundidad real al vano comercial
    pier_d = 0.24
    place(bm_zo, -(w * 0.5 + 0.14), pier_d * 0.5, 1.95, 0.28, pier_d, 3.90)
    place(bm_zo, +(w * 0.5 + 0.14), pier_d * 0.5, 1.95, 0.28, pier_d, 3.90)
    place(bm_zo, 0.0, pier_d * 0.5, h_door + 0.13, w + 0.56, pier_d, 0.18)
    place(bm_zo, 0.0, pier_d * 0.5, h_door + 0.86, w + 0.56, pier_d, 0.36)

    # Fondo rehundido oscuro + umbral
    place(bm_vi, 0.0, 0.02, h_door * 0.5 + 0.10, w, 0.05, h_door)
    place(bm_dk, 0.0, 0.14, 0.10, w + 0.10, 0.24, 0.20)

    if open_grille:
        # Persiana a media altura + reja metálica inferior (último vano derecho de foto-1)
        z_split = h_door * 0.56
        place(bm_sh, 0.0, 0.08, (z_split + h_door) * 0.5, w - 0.04, 0.05, h_door - z_split)
        for k in range(7):
            zs = z_split + 0.09 + k * ((h_door - z_split - 0.16) / 6.0)
            place(bm_dk, 0.0, 0.11, zs, w - 0.04, 0.024, 0.026)
        for i in range(7):
            u = -w * 0.44 + (w * 0.88) * (i / 6.0)
            place(bm_sh, u, 0.10, z_split * 0.5 + 0.10, 0.036, 0.036, z_split)
        for zr in (0.65, 1.18):
            place(bm_sh, 0.0, 0.10, zr, w - 0.04, 0.036, 0.036)
    else:
        # Persiana metálica cerrada con lamas horizontales en relieve
        place(bm_sh, 0.0, 0.08, h_door * 0.5 + 0.12, w - 0.04, 0.05, h_door - 0.08)
        n_slats = 14
        for k in range(n_slats):
            zs = 0.24 + k * ((h_door - 0.24) / n_slats)
            place(bm_dk, 0.0, 0.11, zs, w - 0.04, 0.024, 0.026)

    # Calado rectangular superior de ventilación (4 filas x 8 columnas sobre la persiana, foto-1)
    z_v0 = h_door + 0.22
    h_v = 0.46
    place(bm_vi, 0.0, 0.03, z_v0 + h_v * 0.5, w, 0.05, h_v)
    for r in range(4):
        zv = z_v0 + (r + 0.5) * (h_v / 4.0)
        place(bm_zo, 0.0, 0.10, zv, w, 0.08, 0.036)
    for c in range(9):
        u = -w * 0.5 + w * (c / 8.0)
        place(bm_zo, u, 0.10, z_v0 + h_v * 0.5, 0.04, 0.08, h_v)


def build_terrace_foliage(pc, part_name, cx, cy, z_base, scale=1.0, evidence="documented"):
    """Jardinera y follaje tropical discreto en las terrazas (visible en foto-1 y foto-2)."""
    bm_cr = pc.get(part_name, "crema", "building", evidence)
    bm_vg = pc.get(part_name, "vegetacion", "building", evidence)

    add_box(bm_cr, cx, cy, z_base + 0.20, 1.05 * scale, 0.60 * scale, 0.40)
    # 3 matas geométricas facetadas sobrias de maqueta
    for dx, dy, r, h in [
        (-0.28 * scale, 0.0, 0.34 * scale, 0.55 * scale),
        (0.05 * scale, 0.04 * scale, 0.42 * scale, 0.78 * scale),
        (0.32 * scale, -0.04 * scale, 0.30 * scale, 0.50 * scale),
    ]:
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=1, radius=1.0)
        bmesh.ops.scale(tmp, vec=(r, r * 0.85, h * 0.62), verts=tmp.verts)
        bmesh.ops.translate(tmp, vec=(cx + dx, cy + dy, z_base + 0.38 + h * 0.40), verts=tmp.verts)
        _merge_bmesh(bm_vg, tmp, smooth=False)


# ==============================================================================
# CONSTRUCCIÓN COMPLETA DEL EDIFICIO GARCÍA
# ==============================================================================

def build_edificio_garcia():
    pc = PartCollector()

    # Huella base del lote en esquina:
    # X: fachada larga Carrera (izquierda en foto-1) de X_MIN = -14.5 hasta X_MAX = +9.5 (24.0 m)
    # Y: fachada corta Calle (derecha en foto-1) de Y_MIN = -8.5 hasta Y_MAX = +7.5 (16.0 m)
    # Esquina curva icónica en (+X_MAX, Y_MIN) = (+9.5, -8.5) -> glTF (+9.5, +8.5)
    X_MIN, X_MAX = -14.50, 9.50
    Y_MIN, Y_MAX = -8.50, 7.50
    R_CORNER = 3.25
    CX_COR = X_MAX - R_CORNER   # +6.25
    CY_COR = Y_MIN + R_CORNER   # -5.25

    Z1 = 4.10    # Techo P1 / Piso losa P2
    Z2 = 7.25    # Techo P2 / Piso losa P3
    Z3 = 10.40   # Techo P3 / Piso terraza P4
    Z4 = 13.60   # Techo P4 / Piso P5
    Z5 = 16.60   # Techo P5 / Piso P6
    Z6 = 20.35   # Corona superior P6

    # ------------------------------------------------------------------
    # 1. BASAMENTO COMERCIAL P1, VITRINA CURVA DE BLOQUES DE VIDRIO Y ACCESO DÉCO
    # ------------------------------------------------------------------
    p_p1 = "Basamento comercial oscuro y persianas"
    bm_p1_z = pc.get(p_p1, "zocalo", "building", "documented")
    bm_p1_c = pc.get(p_p1, "crema", "building", "documented")
    bm_p1_g = pc.get(p_p1, "vidrio_blq", "building", "documented")
    bm_p1_v = pc.get(p_p1, "vidrio_osc", "building", "documented")
    bm_p1_m = pc.get(p_p1, "metal_osc", "building", "documented")
    bm_p1_s = pc.get(p_p1, "estuco_cla", "building", "documented")

    # Volumen oscuro de planta baja con esquina curva (apoyado exactamente en Z = 0)
    add_rounded_corner_block(bm_p1_z, X_MIN, X_MAX, Y_MIN, Y_MAX, 0.0, Z1, R_CORNER, segs=24)
    # Moldura oscura de zócalo rasante en la base
    add_rounded_corner_block(bm_p1_m, X_MIN - 0.04, X_MAX + 0.04, Y_MIN - 0.04, Y_MAX + 0.04, 0.0, 0.20, R_CORNER + 0.04, segs=24)

    # Vitrina curva de 3 tramos de bloques de vidrio en la esquina (+X, -Y) (garcia_crop_ground.jpg!)
    a_v0, a_v1 = -math.pi * 0.45, -math.pi * 0.05
    zv0, zv1 = 0.68, 2.95
    # Marco crema superior e inferior saliente sobre el paramento curvo oscuro
    add_arc_ribbon(bm_p1_c, CX_COR, CY_COR, R_CORNER - 0.04, R_CORNER + 0.20, a_v0 - 0.04, a_v1 + 0.04, zv0 - 0.14, zv0, segs=16)
    add_arc_ribbon(bm_p1_c, CX_COR, CY_COR, R_CORNER - 0.04, R_CORNER + 0.20, a_v0 - 0.04, a_v1 + 0.04, zv1, zv1 + 0.16, segs=16)
    # Paños translúcidos de bloques de vidrio delante del muro oscuro + retícula crema en relieve
    add_arc_ribbon(bm_p1_g, CX_COR, CY_COR, R_CORNER + 0.01, R_CORNER + 0.07, a_v0, a_v1, zv0, zv1, segs=16)
    for r in range(1, 9):
        zg = zv0 + (zv1 - zv0) * (r / 9.0)
        add_arc_ribbon(bm_p1_c, CX_COR, CY_COR, R_CORNER + 0.05, R_CORNER + 0.095, a_v0, a_v1, zg - 0.016, zg + 0.016, segs=16)
    for c in range(1, 15):
        a = a_v0 + (a_v1 - a_v0) * (c / 15.0)
        px = CX_COR + (R_CORNER + 0.075) * math.cos(a)
        py = CY_COR + (R_CORNER + 0.075) * math.sin(a)
        add_box(bm_p1_c, px, py, (zv0 + zv1) * 0.5, 0.045, 0.032, zv1 - zv0, rot_z=a)
    # 4 pilares verticales crema redondeados (extremos + 2 parteluces centrales gruesos)
    for idx_m in range(4):
        am = a_v0 + (a_v1 - a_v0) * (idx_m / 3.0)
        px = CX_COR + (R_CORNER + 0.12) * math.cos(am)
        py = CY_COR + (R_CORNER + 0.12) * math.sin(am)
        rad_m = 0.17 if idx_m in (1, 2) else 0.14
        add_cyl(bm_p1_c, px, py, zv0 - 0.06, zv1 + 0.08, rad_m, rad_m, segs=12, smooth=True)

    # Fachada derecha (Calle, x = X_MAX = +9.5): 3 persianas comerciales + 1 vitrina angosta (foto-1)
    build_rolling_shutter_bay(pc, p_p1, X_MAX, -2.10, w=2.15, h_door=2.85, face_axis="+X")
    # Vitrina vertical estrecha entre persiana 1 y persiana 2 (con parte baja crema como foto-1)
    add_box_bounds(bm_p1_c, X_MAX - 0.04, X_MAX + 0.14, 0.15, 1.35, 0.72, 2.88)
    add_box_bounds(bm_p1_s, X_MAX + 0.04, X_MAX + 0.16, 0.25, 1.25, 0.84, 2.05)
    add_box_bounds(bm_p1_v, X_MAX + 0.04, X_MAX + 0.16, 0.25, 1.25, 2.05, 2.78)
    build_rolling_shutter_bay(pc, p_p1, X_MAX, 3.05, w=2.05, h_door=2.85, face_axis="+X")
    build_rolling_shutter_bay(pc, p_p1, X_MAX, 5.75, w=2.05, h_door=2.85, face_axis="+X", open_grille=True)

    # Fachada izquierda (Carrera, y = Y_MIN = -8.5): persianas junto a la esquina + ACCESO DÉCO BANDED + locales
    build_rolling_shutter_bay(pc, p_p1, 4.15, Y_MIN, w=1.55, h_door=2.85, face_axis="-Y")
    build_rolling_shutter_bay(pc, p_p1, 1.95, Y_MIN, w=1.55, h_door=2.85, face_axis="-Y")

    # Acceso residencial Art Déco con cuerpo estriado de 6 franjas horizontales y marquesina (garcia_crop_left_flank.jpg!)
    x_ent = -1.65
    add_box_bounds(bm_p1_v, x_ent - 0.90, x_ent + 0.90, Y_MIN - 0.04, Y_MIN + 0.35, 0.12, 3.55)
    # Fondo cilíndrico/estriado alternando bandas crema y oscuras (photo-2)
    for k in range(6):
        zb = 1.48 + k * 0.36
        add_box_bounds(bm_p1_c, x_ent - 1.22, x_ent + 1.22, Y_MIN - 0.24, Y_MIN + 0.06, zb, zb + 0.19, bevel=0.025)
    # Marquesina plana volada del portal
    add_box_bounds(bm_p1_s, x_ent - 1.52, x_ent + 1.52, Y_MIN - 0.92, Y_MIN + 0.05, 2.48, 2.66, bevel=0.02)
    # Jambas crema del acceso
    for side in (-1, 1):
        add_box_bounds(bm_p1_c, x_ent + side * 1.08 - 0.15, x_ent + side * 1.08 + 0.15, Y_MIN - 0.18, Y_MIN + 0.05, 0.16, 3.72)

    # Locales comerciales hacia el fondo izquierdo (Carrera)
    for lx in (-5.40, -8.50, -11.80):
        build_rolling_shutter_bay(pc, p_p1, lx, Y_MIN, w=1.85, h_door=2.80, face_axis="-Y")

    # ------------------------------------------------------------------
    # 2. SEGUNDA PLANTA P2 + GRAN BALCÓN CORRIDO CURVO + 7 MAMPARAS DE BLOQUES DE VIDRIO
    # ------------------------------------------------------------------
    p_p2 = "Segunda planta y gran balcón corrido curvo"
    bm_p2_w = pc.get(p_p2, "estuco_med", "building", "documented")
    bm_p2_c = pc.get(p_p2, "estuco_cla", "building", "documented")
    bm_p2_s = pc.get(p_p2, "soffit", "building", "documented")
    bm_p2_cr = pc.get(p_p2, "crema", "building", "documented")

    # Cuerpo de P2 (muro gris-taupe medio retranqueado bajo los balcones)
    add_rounded_corner_block(bm_p2_w, X_MIN, X_MAX, Y_MIN, Y_MAX, Z1, Z2, R_CORNER, segs=24)

    # Gran losa volada continua de P2 (vuela 1.48 m hacia ambas calles, al ras con las medianeras!)
    CANT = 1.48
    R_BAL = R_CORNER + CANT  # 4.73 m
    add_rounded_corner_block(bm_p2_s, X_MIN, X_MAX + CANT, Y_MIN - CANT, Y_MAX,
                             Z1, Z1 + 0.24, R_BAL, segs=28)
    # Antepecho continuo curvo de P2 (gris claro texturizado) + pasamanos crema
    add_curved_parapet_strip(bm_p2_c, X_MIN, Y_MAX, X_MAX + CANT, Y_MIN - CANT,
                             R_BAL, 0.20, Z1 + 0.24, Z1 + 1.18, segs=28)
    add_curved_parapet_strip(bm_p2_cr, X_MIN, Y_MAX, X_MAX + CANT + 0.02, Y_MIN - CANT - 0.02,
                             R_BAL + 0.02, 0.24, Z1 + 1.18, Z1 + 1.26, segs=28)
    # Cierre lateral limpio de los extremos del balcón P2 en las medianeras
    add_box_bounds(bm_p2_c, X_MIN, X_MIN + 0.20, Y_MIN - CANT, Y_MIN + 0.05, Z1 + 0.24, Z1 + 1.18)
    add_box_bounds(bm_p2_c, X_MAX - 0.05, X_MAX + CANT, Y_MAX - 0.20, Y_MAX, Z1 + 0.24, Z1 + 1.18)

    # Ventanal corrido curvo de P2 (3 tramos blancos con pilares crema, garcia_crop_balconies.jpg)
    build_curved_ribbon_window(pc, p_p2, CX_COR, CY_COR, R_CORNER, z_bot=Z1 + 0.98, h=1.34,
                               a0=-math.pi * 0.44, a1=-math.pi * 0.04, bays=3, sash_mat="carp_blanca")
    # Ventanas de P2 sobre fachada derecha (Calle)
    build_window(pc, p_p2, X_MAX, -3.55, Z1 + 1.02, w=0.82, h=1.22, face_axis="+X", cols=2, rows=2)
    build_window(pc, p_p2, X_MAX, -1.15, Z1 + 0.98, w=2.05, h=1.32, face_axis="+X", cols=4, rows=2)
    build_window(pc, p_p2, X_MAX,  3.10, Z1 + 0.98, w=2.15, h=1.32, face_axis="+X", cols=4, rows=2)
    build_window(pc, p_p2, X_MAX,  5.85, Z1 + 1.02, w=0.90, h=1.22, face_axis="+X", cols=2, rows=2)
    # Ventanas de P2 sobre fachada izquierda (Carrera)
    for wx in (4.10, 0.20, -3.50, -7.20, -11.00):
        build_window(pc, p_p2, wx, Y_MIN, Z1 + 0.98, w=1.75, h=1.28, face_axis="-Y", cols=3, rows=2)

    # 7 Mamparas divisorias de bloques de vidrio sobre el balcón corrido de P2 (foto-1 & foto-2!)
    p_mam = "Mamparas divisorias de bloques de vidrio"
    # 2 sobre fachada derecha (Calle)
    for my in (0.95, 7.35):
        build_glass_block_screen(pc, p_mam, X_MAX + CANT * 0.50, my, Z1 + 1.24, depth=CANT - 0.10, height=1.18, axis="X")
    # 5 a lo largo de la fachada izquierda (Carrera)
    for mx in (2.30, -1.35, -5.00, -8.65, -12.30):
        build_glass_block_screen(pc, p_mam, mx, Y_MIN - CANT * 0.50, Z1 + 1.24, depth=CANT - 0.10, height=1.18, axis="Y")

    # ------------------------------------------------------------------
    # 3. TERCERA PLANTA P3, SEGUNDO BALCÓN CURVO VOLADO Y PARAPETO CURVO SUPERIOR
    # ------------------------------------------------------------------
    p_p3 = "Tercera planta, segundo balcón curvo y proa superior"
    bm_p3_c = pc.get(p_p3, "estuco_cla", "building", "documented")
    bm_p3_s = pc.get(p_p3, "soffit", "building", "documented")
    bm_p3_cr = pc.get(p_p3, "crema", "building", "documented")
    bm_p3_t = pc.get(p_p3, "techo", "building", "documented")

    # Cuerpo principal delantero de P3 (incluye esquina curva y fachada Calle completa;
    # hacia la izquierda termina en x = +1.8 para articular el volumen retranqueado!)
    add_rounded_corner_block(bm_p3_c, 1.20, X_MAX, Y_MIN, Y_MAX, Z2, Z3, R_CORNER, segs=24)
    # Remate continuo en antepecho curvo de la terraza de P4 (z = Z3 .. Z3 + 1.05, garcia_crop_top.jpg!)
    add_curved_parapet_strip(bm_p3_c, 2.20, Y_MAX, X_MAX, Y_MIN, R_CORNER, 0.24, Z3, Z3 + 1.06, segs=24)
    add_curved_parapet_strip(bm_p3_cr, 2.20, Y_MAX, X_MAX + 0.02, Y_MIN - 0.02, R_CORNER + 0.02, 0.28, Z3 + 1.06, Z3 + 1.13, segs=24)
    # Losa de piso de la terraza curva P4
    add_rounded_corner_block(bm_p3_t, 1.30, X_MAX - 0.18, Y_MIN + 0.18, Y_MAX - 0.10, Z3 - 0.12, Z3 + 0.02, R_CORNER - 0.18, segs=20)

    # Segundo balcón curvo volado (P3): barre la fachada Calle y la esquina, y TERMINA en x = +2.2 (foto-1!)
    X_P3_BAL_END = 2.20
    add_rounded_corner_block(bm_p3_s, X_P3_BAL_END, X_MAX + CANT, Y_MIN - CANT, Y_MAX,
                             Z2, Z2 + 0.24, R_BAL, segs=28)
    add_curved_parapet_strip(bm_p3_c, X_P3_BAL_END, Y_MAX, X_MAX + CANT, Y_MIN - CANT,
                             R_BAL, 0.20, Z2 + 0.24, Z2 + 1.18, segs=28)
    add_curved_parapet_strip(bm_p3_cr, X_P3_BAL_END - 0.01, Y_MAX, X_MAX + CANT + 0.02, Y_MIN - CANT - 0.02,
                             R_BAL + 0.02, 0.24, Z2 + 1.18, Z2 + 1.26, segs=28)
    # Cierre lateral izquierdo y medianero derecho del antepecho del balcón curvo P3
    add_box_bounds(bm_p3_c, X_P3_BAL_END, X_P3_BAL_END + 0.20, Y_MIN - CANT, Y_MIN + 0.05, Z2 + 0.24, Z2 + 1.18)
    add_box_bounds(bm_p3_c, X_MAX - 0.05, X_MAX + CANT, Y_MAX - 0.20, Y_MAX, Z2 + 0.24, Z2 + 1.18)

    # Ventanal corrido curvo de P3 con carpintería verde-salvia y viseras inclinadas (garcia_crop_balconies.jpg!)
    build_curved_ribbon_window(pc, p_p3, CX_COR, CY_COR, R_CORNER, z_bot=Z2 + 0.98, h=1.22,
                               a0=-math.pi * 0.44, a1=-math.pi * 0.04, bays=3,
                               sash_mat="carp_verde", has_awning=True)
    # Ventanas de P3 sobre fachada Calle
    build_window(pc, p_p3, X_MAX, -3.55, Z2 + 1.00, w=0.82, h=1.18, face_axis="+X", cols=2, rows=2, has_awning=True)
    build_window(pc, p_p3, X_MAX, -1.15, Z2 + 1.00, w=2.05, h=1.20, face_axis="+X", cols=4, rows=2, sash_mat="carp_verde", has_awning=True)
    build_window(pc, p_p3, X_MAX,  3.10, Z2 + 1.00, w=2.10, h=1.20, face_axis="+X", cols=4, rows=2)
    build_window(pc, p_p3, X_MAX,  5.85, Z2 + 1.02, w=0.86, h=1.12, face_axis="+X", cols=2, rows=2)

    # Mampara de bloques de vidrio sobre el balcón P3 (alineada con la central de P2, foto-1)
    build_glass_block_screen(pc, p_mam, X_MAX + CANT * 0.50, 0.95, Z2 + 1.24, depth=CANT - 0.10, height=1.16, axis="X")

    # ------------------------------------------------------------------
    # 4. CUERPOS ESCALONADOS DEL COSTADO IZQUIERDO Y 3 BALCONES VOLADOS RECTOS (garcia_crop_left_flank.jpg!)
    # ------------------------------------------------------------------
    p_left = "Cuerpos escalonados laterales y balcones rectos volados"
    bm_lf_c = pc.get(p_left, "estuco_cla", "building", "documented")
    bm_lf_s = pc.get(p_left, "soffit", "building", "documented")
    bm_lf_cr = pc.get(p_left, "crema", "building", "documented")
    bm_lf_t = pc.get(p_left, "techo", "building", "documented")

    def add_open_rect_balcony(x0, x1, y_wall, depth, z_slab, h_parapet=0.90):
        """Balcón rectangular volado abierto por arriba (con losa, 3 antepechos y pasamanos perimetral)."""
        y0 = y_wall - depth
        add_box_bounds(bm_lf_s, x0, x1, y0, y_wall + 0.05, z_slab, z_slab + 0.22)
        z_p0 = z_slab + 0.22
        z_p1 = z_p0 + h_parapet
        # Antepecho frontal y dos retornos laterales
        add_box_bounds(bm_lf_c, x0, x1, y0, y0 + 0.20, z_p0, z_p1)
        add_box_bounds(bm_lf_c, x0, x0 + 0.20, y0, y_wall + 0.05, z_p0, z_p1)
        add_box_bounds(bm_lf_c, x1 - 0.20, x1, y0, y_wall + 0.05, z_p0, z_p1)
        # Pasamanos crema abierto en U (deja ver el interior del balcón!)
        add_box_bounds(bm_lf_cr, x0 - 0.02, x1 + 0.02, y0 - 0.02, y0 + 0.22, z_p1, z_p1 + 0.07)
        add_box_bounds(bm_lf_cr, x0 - 0.02, x0 + 0.22, y0 - 0.02, y_wall + 0.05, z_p1, z_p1 + 0.07)
        add_box_bounds(bm_lf_cr, x1 - 0.22, x1 + 0.02, y0 - 0.02, y_wall + 0.05, z_p1, z_p1 + 0.07)

    # Bloque lateral 1 (justo detrás de la curva, x = -2.2 .. +2.6, y = -8.5 .. +5.5):
    # Sube hasta P4 (z = 13.75) con remate limpio y 1er BALCÓN RECTO VOLADO abierto a nivel P4!
    add_box_bounds(bm_lf_c, -2.20, 2.60, Y_MIN, 5.20, Z2, Z4 + 0.25)
    add_box_bounds(bm_lf_cr, -2.24, 2.64, Y_MIN - 0.04, 5.24, Z4 + 0.25, Z4 + 0.35)
    add_box_bounds(bm_lf_t, -2.00, 2.40, Y_MIN + 0.20, 5.00, Z4 + 0.02, Z4 + 0.18)
    add_open_rect_balcony(-1.65, 1.55, Y_MIN, depth=1.55, z_slab=9.45, h_parapet=0.90)
    # Ventanas del Bloque lateral 1 sobre fachada Carrera + cara lateral hacia la curva
    build_window(pc, p_left, 0.0, Y_MIN, Z2 + 1.05, w=1.45, h=1.22, face_axis="-Y", cols=3, rows=2)
    build_window(pc, p_left, 0.0, Y_MIN, 10.55, w=1.55, h=1.28, face_axis="-Y", cols=3, rows=2, has_awning=True)
    build_window(pc, p_left, 2.60, -6.55, Z3 + 0.72, w=1.20, h=1.25, face_axis="+X", cols=2, rows=2, has_awning=True)

    # Tramo de transición / terraza intermedia entre Bloque 1 y Bloque 2 (x = -5.6 .. -2.2)
    add_box_bounds(bm_lf_c, -5.60, -2.20, Y_MIN + 0.40, 5.20, Z2, Z2 + 2.05)
    add_box_bounds(bm_lf_cr, -5.60, -2.20, Y_MIN + 0.38, Y_MIN + 0.62, Z2 + 2.05, Z2 + 2.13)
    build_terrace_foliage(pc, p_left, -3.90, Y_MIN + 0.95, Z2 + 1.55, scale=0.85)

    # Bloque lateral 2 (torre lateral secundaria, x = -9.8 .. -5.6, sube a z = 13.30, foto-1/2!)
    add_box_bounds(bm_lf_c, -9.80, -5.60, Y_MIN + 0.20, 5.20, Z2, 13.20)
    add_box_bounds(bm_lf_cr, -9.84, -5.56, Y_MIN + 0.16, 5.24, 13.20, 13.30)
    add_open_rect_balcony(-9.25, -6.15, Y_MIN + 0.20, depth=1.65, z_slab=8.40, h_parapet=0.88)
    build_window(pc, p_left, -7.70, Y_MIN + 0.20, 9.65, w=1.45, h=1.22, face_axis="-Y", cols=3, rows=2, has_awning=True)
    build_window(pc, p_left, -5.60, -6.70, 10.65, w=1.10, h=1.20, face_axis="+X", cols=2, rows=2, has_awning=True)

    # Bloque lateral 3 (ala extrema izquierda, x = -14.5 .. -9.8, sube a z = 10.10, foto-1/2!)
    add_box_bounds(bm_lf_c, X_MIN, -9.80, Y_MIN + 0.35, 5.20, Z2, 10.05)
    add_box_bounds(bm_lf_cr, X_MIN - 0.04, -9.80, Y_MIN + 0.31, 5.24, 10.05, 10.15)
    add_open_rect_balcony(-13.90, -10.45, Y_MIN + 0.35, depth=1.73, z_slab=6.95, h_parapet=0.82)
    build_window(pc, p_left, -12.15, Y_MIN + 0.35, 8.15, w=1.35, h=1.15, face_axis="-Y", cols=3, rows=2, has_awning=True)

    # ------------------------------------------------------------------
    # 5. CUARTA PLANTA P4 (PROA CURVA RETRANQUEADA + TERRAZAS) Y QUINTA PLANTA P5 (garcia_crop_top.jpg!)
    # ------------------------------------------------------------------
    p_p4 = "Cuarta y quinta planta retranqueadas con proa curva"
    bm_p4_c = pc.get(p_p4, "estuco_cla", "building", "documented")
    bm_p4_cr = pc.get(p_p4, "crema", "building", "documented")
    bm_p4_t = pc.get(p_p4, "techo", "building", "documented")

    # Cuerpo P4 retranqueado detrás de la terraza curva P3 (x = -4.8 .. +6.35, y = -5.65 .. +5.40)
    # Su antepecho curvo (proa curva secundaria, R = 1.65 m) sube hasta z = 13.35 m (justo bajo las ventanas de P5!)
    Z_P4_SLAB = 12.40
    Z_P4_TOP = 13.38
    add_rounded_corner_block(bm_p4_c, -4.80, 6.35, -5.65, 5.40, Z3, Z_P4_SLAB, radius=1.65, segs=20)
    add_curved_parapet_strip(bm_p4_c, -1.60, 5.40, 6.35, -5.65, 1.65, 0.22, Z_P4_SLAB, Z_P4_TOP, segs=20)
    add_curved_parapet_strip(bm_p4_cr, -1.60, 5.40, 6.37, -5.67, 1.67, 0.26, Z_P4_TOP, Z_P4_TOP + 0.07, segs=20)
    add_rounded_corner_block(bm_p4_t, -4.60, 6.18, -5.48, 5.22, Z_P4_SLAB - 0.12, Z_P4_SLAB + 0.02, radius=1.48, segs=18)

    # Dos mamparas de bloques de vidrio en las terrazas P4 y P3 (ancladas sobre murete bajo hasta la losa)
    add_box_bounds(bm_p4_c, 4.25, 6.18, -3.65, -3.45, Z_P4_SLAB, Z_P4_TOP)
    build_glass_block_screen(pc, p_mam, 5.28, -3.55, Z_P4_TOP, depth=1.80, height=1.12, axis="X")
    add_box_bounds(bm_p4_c, 6.35, 9.35, 4.05, 4.25, Z3, Z3 + 1.06)
    build_glass_block_screen(pc, p_mam, 7.85, 4.15, Z3 + 1.06, depth=2.60, height=1.12, axis="X")
    # Vegetación discreta de terraza documentada sobre la curva de P4 (foto-1 y foto-2)
    build_terrace_foliage(pc, p_p4, 7.55, -2.55, Z3 + 0.45, scale=1.05)
    build_terrace_foliage(pc, p_p4, 7.55,  2.35, Z3 + 0.45, scale=1.00)

    # Hombro izquierdo escalonado de P4–P5 (x = -4.8 .. +0.2, y = -7.8 .. +4.6, sube a z = 15.85, garcia_crop_top.jpg!)
    add_box_bounds(bm_p4_c, -4.80, 0.20, -7.80, 4.60, Z3, 15.85)
    add_box_bounds(bm_p4_cr, -4.84, 0.24, -7.84, 4.64, 15.85, 15.95)
    build_window(pc, p_p4, 0.20, -6.20, Z4 + 0.35, w=1.15, h=1.22, face_axis="+X", cols=2, rows=2, has_awning=True)

    # Volumen P5 (detrás de la terraza P4, x = -4.8 .. +4.25, y = -4.20 .. +4.60, z = Z_P4_SLAB .. Z5)
    add_box_bounds(bm_p4_c, -4.80, 4.25, -4.20, 4.60, Z_P4_SLAB, Z5)
    add_box_bounds(bm_p4_cr, -4.82, 4.27, -4.22, 4.62, Z5, Z5 + 0.10)
    # Cuerpo saliente frontal izquierdo de P5 (garcia_crop_top.jpg: ventana izquierda adelantada!)
    add_box_bounds(bm_p4_c, -4.80, 4.25, -6.30, -4.20, Z_P4_SLAB, Z5 + 0.45)
    add_box_bounds(bm_p4_cr, -4.82, 4.27, -6.32, -4.18, Z5 + 0.45, Z5 + 0.55)
    build_window(pc, p_p4, 4.25, -5.25, Z_P4_TOP + 0.65, w=1.42, h=1.35, face_axis="+X", cols=3, rows=2)

    # 3 ventanas de P5 sobre fachada Calle (garcia_crop_top.jpg: justo encima de la proa curva P4!)
    build_window(pc, p_p4, 4.25, -2.55, Z_P4_TOP + 0.45, w=1.38, h=1.32, face_axis="+X", cols=3, rows=2)
    build_window(pc, p_p4, 4.25,  0.20, Z_P4_TOP + 0.45, w=1.42, h=1.32, face_axis="+X", cols=3, rows=2)
    build_window(pc, p_p4, 4.25,  2.80, Z_P4_TOP + 0.45, w=1.35, h=1.32, face_axis="+X", cols=3, rows=2)

    # ------------------------------------------------------------------
    # 6. SEXTA PLANTA P6 — TORRE CORONA SUPERIOR (garcia_crop_top.jpg!)
    # ------------------------------------------------------------------
    p_p6 = "Torre superior escalonada"
    bm_p6_c = pc.get(p_p6, "estuco_cla", "building", "documented")
    bm_p6_cr = pc.get(p_p6, "crema", "building", "documented")
    bm_p6_t = pc.get(p_p6, "techo", "building", "inferred")

    # Torre corona (x = -4.8 .. +3.6, y = -4.2 .. +4.1, z = Z5 .. Z6 = 20.35 m)
    add_box_bounds(bm_p6_c, -4.80, 3.65, -4.20, 4.10, Z5, Z6)
    # Pretil y remate perimetral limpio de la corona (sin caseta inventada no visible en foto-1/2!)
    add_box_bounds(bm_p6_c, -4.80, 3.65, -4.20, -3.96, Z6, Z6 + 0.42)
    add_box_bounds(bm_p6_c, -4.80, 3.65,  3.86,  4.10, Z6, Z6 + 0.42)
    add_box_bounds(bm_p6_c, -4.80, -4.56, -4.20,  4.10, Z6, Z6 + 0.42)
    add_box_bounds(bm_p6_c,  3.41,  3.65, -4.20,  4.10, Z6, Z6 + 0.42)
    add_box_bounds(bm_p6_cr, -4.84, 3.69, -4.24, -3.92, Z6 + 0.42, Z6 + 0.50)
    add_box_bounds(bm_p6_cr, -4.84, 3.69,  3.82,  4.14, Z6 + 0.42, Z6 + 0.50)
    add_box_bounds(bm_p6_cr, -4.84, -4.52, -4.24,  4.14, Z6 + 0.42, Z6 + 0.50)
    add_box_bounds(bm_p6_cr,  3.37,  3.69, -4.24,  4.14, Z6 + 0.42, Z6 + 0.50)
    add_box_bounds(bm_p6_t, -4.58, 3.43, -3.98, 3.88, Z6 - 0.10, Z6 + 0.04)

    # 3 ventanas asimétricas de P6 sobre fachada Calle (exactas a garcia_crop_top.jpg!):
    # 1) Ventana izquierda con visera inclinada, 2) Ventana central multi-cuadro, 3) Ventanuco alto derecho
    build_window(pc, p_p6, 3.65, -2.35, Z5 + 1.15, w=1.42, h=1.38, face_axis="+X", cols=3, rows=2, has_awning=True)
    build_window(pc, p_p6, 3.65,  0.25, Z5 + 1.15, w=1.35, h=1.32, face_axis="+X", cols=3, rows=2)
    build_window(pc, p_p6, 3.65,  2.75, Z5 + 1.55, w=0.92, h=0.72, face_axis="+X", cols=2, rows=1)

    # ------------------------------------------------------------------
    # 7. MASA POSTERIOR Y MEDIANERAS NEUTRAS (evidencia: inferred)
    # ------------------------------------------------------------------
    p_rear = "Masa posterior y medianeras inferidas"
    bm_re_c = pc.get(p_rear, "estuco_cla", "building", "inferred")
    bm_re_t = pc.get(p_rear, "techo", "building", "inferred")

    # Cierre sobrio de la medianera posterior (y = +5.2 .. +7.5) y cubierta plana trasera
    add_box_bounds(bm_re_c, X_MIN, 1.25, 5.15, Y_MAX, Z2, Z3 - 0.15)
    add_box_bounds(bm_re_t, X_MIN + 0.15, 1.15, 5.20, Y_MAX - 0.15, Z3 - 0.25, Z3 - 0.10)
    # Pretil sobrio en la medianera trasera (+Y) y occidental (-X)
    add_box_bounds(bm_re_c, X_MIN, X_MAX, Y_MAX - 0.22, Y_MAX, Z3 - 0.15, Z3 + 0.45)
    add_box_bounds(bm_re_c, X_MIN, X_MIN + 0.22, Y_MIN + 0.35, Y_MAX, Z3 - 0.15, Z3 + 0.45)

    # ------------------------------------------------------------------
    # 8. ANDÉN ESQUINERO CURVO Y CALZADA DE CONTEXTO (role="context")
    # ------------------------------------------------------------------
    p_ctx = "Andén esquinero curvo y entorno urbano"
    bm_an = pc.get(p_ctx, "anden", "context", "documented")
    bm_ca = pc.get(p_ctx, "calzada", "context", "documented")

    # Andén con sardinel redondeado paralelo a la esquina curva del edificio (apoyado en Z = 0)
    add_rounded_corner_block(bm_an, X_MIN - 0.60, X_MAX + 2.35, Y_MIN - 2.35, Y_MAX + 0.60,
                             0.0, 0.14, R_CORNER + 2.35, segs=24)
    # Franja sobria de calzada alrededor de las dos calles documentadas
    add_box_bounds(bm_ca, X_MIN - 1.20, X_MAX + 4.40, Y_MIN - 4.40, Y_MAX + 1.00, 0.0, 0.04)

    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB (Y .BLEND OPCIONAL)
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit("Uso: blender -b --factory-startup --python edificio-garcia.py -- <salida.glb> [--save-blend <ruta.blend>]")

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

    pc = build_edificio_garcia()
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
        "mat-zocalo": ("concrete", 0.50),
        "mat-estuco_med": ("stucco", 0.45),
        "mat-estuco_cla": ("stucco", 0.48),
        "mat-persiana": ("corrugated", 0.65),
        "mat-vidrio_blq": ("glass_block", 0.58),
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
