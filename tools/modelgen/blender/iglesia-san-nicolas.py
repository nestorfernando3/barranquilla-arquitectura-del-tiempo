"""
Generador Blender (bpy + bmesh) de la Iglesia de San Nicolás de Tolentino
para Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons):
- photo-1.jpg: Tecsie, CC BY-SA 3.0 (vista tres cuartos fachada oeste + costado sur)
- photo-2.jpg: Felipe Restrepo Acosta, CC BY-SA 4.0 (elevación frontal directa)

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Fachada principal mirando hacia Blender -Y -> glTF +Z (frontAxis="+z").
- Base del edificio y atrio apoyados exactamente en Z = 0.
- Cada objeto de malla lleva exactamente un material, transformación identidad,
  nombre semántico "iglesia-san-nicolas · <parte>" y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python iglesia-san-nicolas.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector

SLUG = "iglesia-san-nicolas"
DISPLAY_NAME = "Iglesia de San Nicolás"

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
    "crema":        ("#f3ecdc", 0.86, 0.02),  # estuco crema cálido de fachada y torres
    "salmon":       ("#cf6e5c", 0.82, 0.03),  # salmón-terracota de columnas, cornisas y torres
    "salmon_osc":   ("#b35746", 0.85, 0.03),  # salmón profundo de zócalo y recercos
    "moldura":      ("#e6dcc6", 0.78, 0.04),  # piedra-crema de relieves, capiteles, estatuas
    "madera":       ("#6b3f23", 0.62, 0.04),  # madera tallada de portones y celosías
    "madera_osc":   ("#422414", 0.72, 0.03),  # marcos profundos y entrepaños oscuros
    "vitral":       ("#233040", 0.25, 0.16),  # fondo acristalado / sombra interior
    "azul":         ("#659bc8", 0.74, 0.04),  # celeste de los cinco medallones y nichos
    "blanco":       ("#f8f5ee", 0.72, 0.05),  # cupulines, tracería de rosetones, cruz
    "bronce":       ("#4d5e52", 0.36, 0.78),  # campana patinada (torre izquierda)
    "teja":         ("#9b4c3d", 0.88, 0.02),  # cubierta de teja de la nave
    "escalinata":   ("#cbc3b5", 0.90, 0.02),  # peldaños y basamento pétreo de acceso
    "plaza":        ("#9d958b", 0.94, 0.01),  # atrio pavimentado (contexto)
}


# ==============================================================================
# UTILIDADES BMESH PARA GEOMETRÍA ARQUITECTÓNICA LIMPIA
# ==============================================================================

class PartCollector:
    """Agrupa bmeshes por (nombre_semántico, material, role, evidence).
    Al exportar, cada grupo produce un único objeto Blender de un solo material
    con transformación identidad y normales verificadas hacia afuera.
    """

    def __init__(self):
        self.buckets = {}  # key -> {bm, smooth_faces}

    def get(self, part_name, mat_key, role="building", evidence="documented"):
        key = (part_name, mat_key, role, evidence)
        if key not in self.buckets:
            self.buckets[key] = bmesh.new()
        return self.buckets[key]

    def build_objects(self, scene, materials):
        used_names = {}
        # Count how many materials share each semantic part name
        part_mat_counts = {}
        for part_name, mat_key, _, _ in self.buckets:
            part_mat_counts[part_name] = part_mat_counts.get(part_name, 0) + 1

        mat_labels = {
            "crema": "estuco crema",
            "salmon": "estuco salmón",
            "salmon_osc": "zócalo salmón",
            "moldura": "relieve crema",
            "madera": "carpintería madera",
            "madera_osc": "marco madera",
            "vitral": "vidrio y vano",
            "azul": "medallón celeste",
            "blanco": "remate blanco",
            "bronce": "campana bronce",
            "teja": "cubierta teja",
            "escalinata": "peldaños",
            "plaza": "pavimento",
        }

        objs = []
        for (part_name, mat_key, role, evidence), bm in self.buckets.items():
            # Limpieza topológica: eliminar degenerados, triangular y recalcular normales
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')

            # Filtrar cualquier cara de área nula o degenerada
            bad_faces = [f for f in bm.faces if not f.is_valid or f.calc_area() < 1e-8]
            if bad_faces:
                bmesh.ops.delete(bm, geom=bad_faces, context='FACES')
            orphan_verts = [v for v in bm.verts if len(v.link_faces) == 0]
            if orphan_verts:
                bmesh.ops.delete(bm, geom=orphan_verts, context='VERTS')

            if len(bm.faces) == 0:
                bm.free()
                continue

            # Recalcular normales tras limpieza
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


def add_box(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, bevel=0.0):
    """Caja cerrada centrada en (cx, cy, cz) con tamaño (sx, sy, sz)."""
    if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
        return
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=(sx, sy, sz), verts=tmp.verts)
    if bevel > 0.0:
        b = min(bevel, sx * 0.28, sy * 0.28, sz * 0.28)
        if b > 1e-4:
            bmesh.ops.bevel(
                tmp, geom=list(tmp.edges), offset=b, offset_type='OFFSET',
                segments=1, profile=0.5, affect='EDGES', clamp_overlap=True
            )
    if abs(rot_z) > 1e-7:
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    bmesh.ops.translate(tmp, vec=(cx, cy, cz), verts=tmp.verts)
    _merge_bmesh(bm, tmp, smooth=False)


def add_box_bounds(bm, x0, x1, y0, y1, z0, z1, bevel=0.0):
    add_box(bm, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5,
            abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), bevel=bevel)


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=20, smooth=True, phase=0.0):
    """Cilindro o tronco de cono cerrado de z0 a z1."""
    if r_top is None:
        r_top = r_bot
    h = z1 - z0
    if h <= 1e-5 or max(r_bot, r_top) <= 1e-5:
        return
    tmp = bmesh.new()
    rings = []
    for z, r in [(z0, r_bot), (z1, r_top)]:
        if r > 1e-5:
            ring = [
                tmp.verts.new((cx + r * math.cos(phase + 2.0 * math.pi * i / segs),
                               cy + r * math.sin(phase + 2.0 * math.pi * i / segs), z))
                for i in range(segs)
            ]
            rings.append(ring)
        else:
            rings.append([tmp.verts.new((cx, cy, z))])

    b_ring, t_ring = rings
    if len(b_ring) == segs and len(t_ring) == segs:
        for i in range(segs):
            ni = (i + 1) % segs
            f = tmp.faces.new((b_ring[i], b_ring[ni], t_ring[ni], t_ring[i]))
            f.smooth = smooth
        fb = tmp.faces.new(list(reversed(b_ring)))
        fb.smooth = False
        ft = tmp.faces.new(t_ring)
        ft.smooth = False
    elif len(b_ring) == segs and len(t_ring) == 1:
        apex = t_ring[0]
        for i in range(segs):
            ni = (i + 1) % segs
            f = tmp.faces.new((b_ring[i], b_ring[ni], apex))
            f.smooth = smooth
        fb = tmp.faces.new(list(reversed(b_ring)))
        fb.smooth = False
    elif len(b_ring) == 1 and len(t_ring) == segs:
        apex = b_ring[0]
        for i in range(segs):
            ni = (i + 1) % segs
            f = tmp.faces.new((apex, t_ring[ni], t_ring[i]))
            f.smooth = smooth
        ft = tmp.faces.new(t_ring)
        ft.smooth = False
    _merge_bmesh(bm, tmp)


def add_lathe(bm, cx, cy, profile_rz, segs=24, smooth=True, phase=0.0):
    """Sólido de revolución cerrado a partir de lista de puntos (r, z) ordenados de abajo a arriba."""
    tmp = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r <= 1e-5:
            rings.append([tmp.verts.new((cx, cy, z))])
        else:
            rings.append([
                tmp.verts.new((cx + r * math.cos(phase + 2.0 * math.pi * i / segs),
                               cy + r * math.sin(phase + 2.0 * math.pi * i / segs), z))
                for i in range(segs)
            ])

    # Tapa inferior si el primer anillo tiene radio > 0
    if len(rings[0]) == segs:
        f = tmp.faces.new(list(reversed(rings[0])))
        f.smooth = False
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        if len(r0) == segs and len(r1) == segs:
            for i in range(segs):
                ni = (i + 1) % segs
                f = tmp.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
                f.smooth = smooth
        elif len(r0) == 1 and len(r1) == segs:
            for i in range(segs):
                ni = (i + 1) % segs
                f = tmp.faces.new((r0[0], r1[ni], r1[i]))
                f.smooth = smooth
        elif len(r0) == segs and len(r1) == 1:
            for i in range(segs):
                ni = (i + 1) % segs
                f = tmp.faces.new((r0[i], r0[ni], r1[0]))
                f.smooth = smooth
    if len(rings[-1]) == segs:
        f = tmp.faces.new(rings[-1])
        f.smooth = False
    _merge_bmesh(bm, tmp)


def add_prism_xz(bm, pts_xz, y0, y1, cx=0.0, cz=0.0, rot_z=0.0, pivot=(0.0, 0.0), smooth_sides=False):
    """Extruye un polígono 2D (x, z) en el plano XZ a lo largo de Y de y0 a y1 (y0 < y1)."""
    if len(pts_xz) < 3 or abs(y1 - y0) <= 1e-5:
        return
    if y0 > y1:
        y0, y1 = y1, y0
    # Asegurar orientación antihoraria en XZ
    area = 0.0
    n = len(pts_xz)
    for i in range(n):
        x_a, z_a = pts_xz[i]
        x_b, z_b = pts_xz[(i + 1) % n]
        area += x_a * z_b - x_b * z_a
    pts = list(pts_xz) if area > 0 else list(reversed(pts_xz))

    tmp = bmesh.new()
    front = [tmp.verts.new((cx + x, y0, cz + z)) for x, z in pts]
    back = [tmp.verts.new((cx + x, y1, cz + z)) for x, z in pts]

    # Cara frontal (-Y): necesita orden horario visto desde +Y, es decir antihorario visto desde -Y
    f_front = tmp.faces.new(front)
    f_front.smooth = False
    f_back = tmp.faces.new(list(reversed(back)))
    f_back.smooth = False
    for i in range(n):
        ni = (i + 1) % n
        fs = tmp.faces.new((front[ni], front[i], back[i], back[ni]))
        fs.smooth = smooth_sides

    if abs(rot_z) > 1e-7:
        px, py = pivot
        bmesh.ops.rotate(tmp, cent=(px, py, 0.0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    _merge_bmesh(bm, tmp)


def pointed_arch_points(half_w, spring_z, apex_z, segs=12):
    """Puntos de un arco ojival apuntado de izquierda (-half_w, spring_z)
    pasando por el vértice (0, apex_z) hasta derecha (+half_w, spring_z).
    Usa dos arcos circulares que se encuentran en punta en (0, apex_z).
    """
    h = max(apex_z - spring_z, 0.05)
    # Centro del arco derecho en (-xc, spring_z) tal que pasa por (half_w, spring_z) y (0, apex_z)
    # R = half_w + xc; R^2 = xc^2 + h^2 => half_w^2 + 2*half_w*xc = h^2 => xc = (h^2 - half_w^2)/(2*half_w)
    if h >= half_w * 0.98:
        xc = (h * h - half_w * half_w) / (2.0 * half_w)
        R = half_w + xc
        ang_top = math.atan2(h, xc)
        pts = []
        # Lado izquierdo: centro en (+xc, spring_z), va de pi hasta pi - ang_top
        for i in range(segs):
            t = i / segs
            a = math.pi - t * ang_top
            pts.append((xc + R * math.cos(a), spring_z + R * math.sin(a)))
        pts.append((0.0, apex_z))
        # Lado derecho: centro en (-xc, spring_z), va de ang_top hasta 0
        for i in range(1, segs + 1):
            t = i / segs
            a = ang_top * (1.0 - t)
            pts.append((-xc + R * math.cos(a), spring_z + R * math.sin(a)))
        return pts
    else:
        # Arco rebajado parabólico-apuntado suave
        pts = []
        for i in range(segs):
            t = i / segs
            x = -half_w * (1.0 - t)
            z = spring_z + h * math.sin(t * math.pi * 0.5)
            pts.append((x, z))
        pts.append((0.0, apex_z))
        for i in range(1, segs + 1):
            t = i / segs
            x = half_w * t
            z = spring_z + h * math.cos(t * math.pi * 0.5)
            pts.append((x, z))
        return pts


def add_pointed_arch_panel(bm, cx, y0, y1, z_bot, half_w, spring_z, apex_z,
                           segs=10, rot_z=0.0, pivot=(0.0, 0.0)):
    """Panel macizo con base recta en z_bot y coronamiento de arco apuntado."""
    arch = pointed_arch_points(half_w, spring_z, apex_z, segs=segs)
    pts = [(-half_w, z_bot)] + arch + [(half_w, z_bot)]
    add_prism_xz(bm, pts, y0, y1, cx=cx, cz=0.0, rot_z=rot_z, pivot=pivot, smooth_sides=True)


def add_pointed_arch_band(bm, cx, y0, y1, z_bot, half_w_in, spring_z, apex_z_in,
                          thickness, segs=12, rot_z=0.0, pivot=(0.0, 0.0)):
    """Banda / arquivolta de arco apuntado abierta (sin cerrar el hueco interior)."""
    inner = pointed_arch_points(half_w_in, spring_z, apex_z_in, segs=segs)
    outer = pointed_arch_points(half_w_in + thickness, spring_z, apex_z_in + thickness * 1.18, segs=segs)
    # Jamba izquierda + arco + jamba derecha en segmentos de cuads extruidos
    left_in = [(-half_w_in, z_bot)] + inner
    left_out = [(-half_w_in - thickness, z_bot)] + outer
    left_in.append((half_w_in, z_bot))
    left_out.append((half_w_in + thickness, z_bot))

    if y0 > y1:
        y0, y1 = y1, y0
    tmp = bmesh.new()
    n = len(left_in)
    fi = [tmp.verts.new((cx + x, y0, z)) for x, z in left_in]
    fo = [tmp.verts.new((cx + x, y0, z)) for x, z in left_out]
    bi = [tmp.verts.new((cx + x, y1, z)) for x, z in left_in]
    bo = [tmp.verts.new((cx + x, y1, z)) for x, z in left_out]

    for i in range(n - 1):
        # Frente (-Y)
        tmp.faces.new((fo[i], fi[i], fi[i + 1], fo[i + 1])).smooth = False
        # Reverso (+Y)
        tmp.faces.new((bi[i], bo[i], bo[i + 1], bi[i + 1])).smooth = False
        # Cara interior (intrados)
        tmp.faces.new((fi[i], bi[i], bi[i + 1], fi[i + 1])).smooth = True
        # Cara exterior (extrados)
        tmp.faces.new((bo[i], fo[i], fo[i + 1], bo[i + 1])).smooth = True
    # Tapas inferiores en z_bot
    tmp.faces.new((fo[0], bo[0], bi[0], fi[0])).smooth = False
    tmp.faces.new((fi[-1], bi[-1], bo[-1], fo[-1])).smooth = False

    if abs(rot_z) > 1e-7:
        px, py = pivot
        bmesh.ops.rotate(tmp, cent=(px, py, 0.0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    _merge_bmesh(bm, tmp)


def add_wall_with_pointed_opening(bm, cx, y0, y1, z0, z1, wall_half_w,
                                  open_half_w, open_z0, open_spring_z, open_apex_z,
                                  segs=10, rot_z=0.0, pivot=(0.0, 0.0)):
    """Muro sólido con un vano apuntado REAL perforado de lado a lado (y0..y1).
    Permite huecos profundos con derrame real sin usar booleanas frágiles.
    """
    if y0 > y1:
        y0, y1 = y1, y0
    # 1. Antepecho inferior si open_z0 > z0
    if open_z0 > z0 + 1e-4:
        pts_bot = [(-wall_half_w, z0), (wall_half_w, z0), (wall_half_w, open_z0), (-wall_half_w, open_z0)]
        add_prism_xz(bm, pts_bot, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot)

    # 2. Jambas izquierda y derecha desde open_z0 hasta open_spring_z
    if open_spring_z > open_z0 + 1e-4:
        pts_l = [(-wall_half_w, open_z0), (-open_half_w, open_z0), (-open_half_w, open_spring_z), (-wall_half_w, open_spring_z)]
        pts_r = [(open_half_w, open_z0), (wall_half_w, open_z0), (wall_half_w, open_spring_z), (open_half_w, open_spring_z)]
        add_prism_xz(bm, pts_l, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot)
        add_prism_xz(bm, pts_r, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot)

    # 3. Enjutas (spandrels) izquierda y derecha desde open_spring_z hasta z1
    arch = pointed_arch_points(open_half_w, open_spring_z, open_apex_z, segs=segs)
    mid = segs  # índice del ápice (0, open_apex_z)
    arch_left = arch[:mid + 1]   # de (-open_half_w, spring) a (0, apex)
    arch_right = arch[mid:]      # de (0, apex) a (+open_half_w, spring)

    spandrel_l = [(-wall_half_w, open_spring_z)] + arch_left + [(0.0, z1), (-wall_half_w, z1)]
    spandrel_r = [(0.0, z1)] + arch_right + [(wall_half_w, open_spring_z), (wall_half_w, z1)]
    add_prism_xz(bm, spandrel_l, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot)
    add_prism_xz(bm, spandrel_r, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot)


def add_ring_xz(bm, cx, cz, y0, y1, r_in, r_out, segs=24, rot_z=0.0, pivot=(0.0, 0.0)):
    """Anillo circular en el plano XZ extruido de y0 a y1 (para marcos de rosetones y medallones)."""
    if y0 > y1:
        y0, y1 = y1, y0
    tmp = bmesh.new()
    fi, fo, bi, bo = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        fi.append(tmp.verts.new((cx + r_in * ca, y0, cz + r_in * sa)))
        fo.append(tmp.verts.new((cx + r_out * ca, y0, cz + r_out * sa)))
        bi.append(tmp.verts.new((cx + r_in * ca, y1, cz + r_in * sa)))
        bo.append(tmp.verts.new((cx + r_out * ca, y1, cz + r_out * sa)))
    for i in range(segs):
        ni = (i + 1) % segs
        tmp.faces.new((fo[i], fo[ni], fi[ni], fi[i])).smooth = False
        tmp.faces.new((bi[i], bi[ni], bo[ni], bo[i])).smooth = False
        tmp.faces.new((fo[ni], bo[ni], bo[i], fo[i])).smooth = True
        tmp.faces.new((fi[i], bi[i], bi[ni], fi[ni])).smooth = True
    if abs(rot_z) > 1e-7:
        px, py = pivot
        bmesh.ops.rotate(tmp, cent=(px, py, 0.0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    _merge_bmesh(bm, tmp)


def add_disk_xz(bm, cx, cz, y0, y1, r, segs=24, rot_z=0.0, pivot=(0.0, 0.0)):
    """Disco circular macizo en el plano XZ extruido de y0 a y1."""
    pts = [(r * math.cos(2.0 * math.pi * i / segs), r * math.sin(2.0 * math.pi * i / segs)) for i in range(segs)]
    add_prism_xz(bm, pts, y0, y1, cx=cx, cz=cz, rot_z=rot_z, pivot=pivot, smooth_sides=True)


def add_oct_ring(bm, cx, cy, z0, z1, r_in, r_out, smooth=False):
    """Prisma octogonal hueco (8 caras planas en cardinales y diagonales) de z0 a z1."""
    phase = math.pi / 8.0
    # Radio circunscrito = radio inscrito / cos(pi/8)
    cr_in = r_in / math.cos(phase)
    cr_out = r_out / math.cos(phase)
    tmp = bmesh.new()
    bi, bo, ti, to = [], [], [], []
    for i in range(8):
        a = phase + i * math.pi / 4.0
        ca, sa = math.cos(a), math.sin(a)
        bi.append(tmp.verts.new((cx + cr_in * ca, cy + cr_in * sa, z0)))
        bo.append(tmp.verts.new((cx + cr_out * ca, cy + cr_out * sa, z0)))
        ti.append(tmp.verts.new((cx + cr_in * ca, cy + cr_in * sa, z1)))
        to.append(tmp.verts.new((cx + cr_out * ca, cy + cr_out * sa, z1)))
    for i in range(8):
        ni = (i + 1) % 8
        tmp.faces.new((bo[i], bo[ni], to[ni], to[i])).smooth = smooth
        tmp.faces.new((bi[ni], bi[i], ti[i], ti[ni])).smooth = smooth
        tmp.faces.new((to[i], to[ni], ti[ni], ti[i])).smooth = False
        tmp.faces.new((bi[i], bi[ni], bo[ni], bo[i])).smooth = False
    _merge_bmesh(bm, tmp)


def add_oct_solid(bm, cx, cy, z0, z1, inradius_bot, inradius_top=None):
    """Prisma octogonal sólido con caras planas mirando a ejes cardinales (-Y, +X, +Y, -X)."""
    phase = math.pi / 8.0
    cr_b = inradius_bot / math.cos(phase)
    cr_t = (inradius_bot if inradius_top is None else inradius_top) / math.cos(phase)
    add_cyl(bm, cx, cy, z0, z1, cr_b, cr_t, segs=8, smooth=False, phase=phase)


def _merge_bmesh(dst, src, smooth=None):
    """Copia geometría de src a dst preservando smooth por cara y libera src."""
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


# ==============================================================================
# ELEMENTOS ARQUITECTÓNICOS COMPUESTOS DE SAN NICOLÁS
# ==============================================================================

def build_corinthian_column(pc, part_name, cx, cy, z_base, z_top, r_shaft=0.29, evidence="documented"):
    """Columna salmón adosada de orden corintio-neogótico:
    pedestal escalonado, basa ática torneada, fuste con éntasis sutil y capitel foliado.
    """
    bm_sal = pc.get(part_name, "salmon", "building", evidence)
    bm_osc = pc.get(part_name, "salmon_osc", "building", evidence)

    # Pedestal cuadrado salmón escalonado (zócalo)
    add_box_bounds(bm_osc, cx - r_shaft * 1.55, cx + r_shaft * 1.55, cy - r_shaft * 1.35, cy + r_shaft * 1.0, 0.0, z_base * 0.72, bevel=0.02)
    add_box_bounds(bm_sal, cx - r_shaft * 1.38, cx + r_shaft * 1.38, cy - r_shaft * 1.22, cy + r_shaft * 0.95, z_base * 0.72, z_base, bevel=0.02)

    # Basa ática torneada
    z_shaft0 = z_base + 0.42
    base_prof = [
        (r_shaft * 1.32, z_base),
        (r_shaft * 1.32, z_base + 0.10),
        (r_shaft * 1.24, z_base + 0.16),
        (r_shaft * 1.12, z_base + 0.22),
        (r_shaft * 1.18, z_base + 0.30),
        (r_shaft * 1.08, z_base + 0.36),
        (r_shaft * 1.00, z_shaft0),
    ]
    add_lathe(bm_sal, cx, cy, base_prof, segs=20, smooth=True)

    # Fuste cilíndrico con éntasis ligera y collarín superior
    z_cap0 = z_top - 0.78
    shaft_prof = [
        (r_shaft * 1.00, z_shaft0),
        (r_shaft * 0.985, z_shaft0 + (z_cap0 - z_shaft0) * 0.35),
        (r_shaft * 0.94, z_shaft0 + (z_cap0 - z_shaft0) * 0.72),
        (r_shaft * 0.89, z_cap0 - 0.07),
        (r_shaft * 0.97, z_cap0 - 0.04),  # astrágalo
        (r_shaft * 0.97, z_cap0),
        (r_shaft * 0.90, z_cap0 + 0.02),
    ]
    add_lathe(bm_sal, cx, cy, shaft_prof, segs=20, smooth=True)

    # Campana del capitel corintio + corona de hojas estilizadas + ábaco moldeado
    z_abacus0 = z_top - 0.16
    cap_prof = [
        (r_shaft * 0.90, z_cap0 + 0.02),
        (r_shaft * 0.98, z_cap0 + 0.18),
        (r_shaft * 1.06, z_cap0 + 0.36),
        (r_shaft * 1.18, z_abacus0 - 0.04),
        (r_shaft * 1.24, z_abacus0),
    ]
    add_lathe(bm_sal, cx, cy, cap_prof, segs=16, smooth=True)

    # Dos coronas alternas de hojas de acanto sobresalientes en relieve
    for tier, (z_leaf, h_leaf, rad_out, count, phase) in enumerate([
        (z_cap0 + 0.16, 0.24, r_shaft * 1.12, 8, 0.0),
        (z_cap0 + 0.38, 0.26, r_shaft * 1.24, 8, math.pi / 8.0),
    ]):
        for i in range(count):
            a = phase + 2.0 * math.pi * i / count
            lx = cx + rad_out * math.cos(a)
            ly = cy + rad_out * math.sin(a)
            add_cyl(bm_sal, lx, ly, z_leaf - h_leaf * 0.5, z_leaf + h_leaf * 0.5,
                    0.065, 0.04, segs=5, smooth=True)
    # Volutas esquineras del capitel (4 direcciones diagonales)
    for i in range(4):
        a = math.pi / 4.0 + i * math.pi / 2.0
        vx = cx + r_shaft * 1.32 * math.cos(a)
        vy = cy + r_shaft * 1.32 * math.sin(a)
        add_cyl(bm_sal, vx, vy, z_abacus0 - 0.12, z_abacus0, 0.075, 0.095, segs=6, smooth=True)

    # Ábaco cuadrado con moldura doble
    add_box_bounds(bm_sal, cx - r_shaft * 1.40, cx + r_shaft * 1.40, cy - r_shaft * 1.40, cy + r_shaft * 1.10, z_abacus0, z_abacus0 + 0.08, bevel=0.015)
    add_box_bounds(bm_sal, cx - r_shaft * 1.54, cx + r_shaft * 1.54, cy - r_shaft * 1.54, cy + r_shaft * 1.15, z_abacus0 + 0.08, z_top, bevel=0.02)


def build_pinnacle(pc, part_name, cx, cy, z0, total_h, half_w=0.22,
                   body_mat="salmon", trim_mat="crema", niche_mat="azul",
                   evidence="documented"):
    """Pináculo neogótico estilizado: base, fuste con arquitos/nichos, frontoncillos
    y aguja piramidal rematada en esfera.
    """
    bm_body = pc.get(part_name, body_mat, "building", evidence)
    bm_trim = pc.get(part_name, trim_mat, "building", evidence)
    bm_niche = pc.get(part_name, niche_mat, "building", evidence)

    h_base = total_h * 0.22
    h_shaft = total_h * 0.30
    h_spire = total_h * 0.42
    h_finial = total_h * 0.06

    z1 = z0 + h_base
    z2 = z1 + h_shaft
    z3 = z2 + h_spire

    # Base cuadrada
    add_box_bounds(bm_body, cx - half_w * 1.15, cx + half_w * 1.15, cy - half_w * 1.15, cy + half_w * 1.15, z0, z1, bevel=0.015)
    # Moldura intermedia
    add_box_bounds(bm_trim, cx - half_w * 1.24, cx + half_w * 1.24, cy - half_w * 1.24, cy + half_w * 1.24, z1 - 0.04, z1 + 0.04)
    # Fuste tabernáculo
    add_box_bounds(bm_body, cx - half_w * 0.90, cx + half_w * 0.90, cy - half_w * 0.90, cy + half_w * 0.90, z1, z2)
    # Pequeños nichos lanceta en las 4 caras
    nw = half_w * 0.38
    for ang in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        nx = cx + half_w * 0.88 * math.sin(ang)
        ny = cy - half_w * 0.88 * math.cos(ang)
        add_box(bm_niche, nx, ny, (z1 + z2) * 0.5,
                nw * 1.2 if abs(math.cos(ang)) > 0.5 else 0.05,
                0.05 if abs(math.cos(ang)) > 0.5 else nw * 1.2,
                h_shaft * 0.68)
    # Frontoncillos triangulares crema sobre el fuste (frente y lados)
    for ang in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        pts_g = [(-half_w * 0.96, z2 - 0.04), (0.0, z2 + h_spire * 0.24), (half_w * 0.96, z2 - 0.04)]
        add_prism_xz(bm_trim, pts_g, cy - half_w * 0.96, cy - half_w * 0.80,
                     cx=cx, rot_z=ang, pivot=(cx, cy))
    # Aguja piramidal de 4 caras (salmón) con aristas crema
    add_cyl(bm_body, cx, cy, z2, z3, half_w * 0.92, 0.025, segs=4, smooth=False, phase=math.pi / 4.0)
    # Pequeño remate en botón/esfera
    add_lathe(bm_trim, cx, cy, [
        (0.025, z3 - 0.01),
        (half_w * 0.24, z3 + h_finial * 0.45),
        (0.015, z3 + h_finial),
    ], segs=6, smooth=True)


def build_blue_medallion(pc, part_name, cx, cy_wall, cz, radius=0.52,
                         rot_z=0.0, pivot=(0.0, 0.0), evidence="documented"):
    """Medallón celeste circular con marco moldurado crema, cartela foliada romboidal
    y emblema en relieve (foto-2).
    """
    bm_az = pc.get(part_name, "azul", "building", evidence)
    bm_mo = pc.get(part_name, "moldura", "building", evidence)

    # Fondo celeste ligeramente hundido respecto al anillo exterior
    add_disk_xz(bm_az, cx, cz, cy_wall - 0.08, cy_wall + 0.05, radius * 0.92, segs=18, rot_z=rot_z, pivot=pivot)
    # Anillo moldurado crema exterior
    add_ring_xz(bm_mo, cx, cz, cy_wall - 0.14, cy_wall + 0.03, radius * 0.88, radius * 1.07, segs=18, rot_z=rot_z, pivot=pivot)
    # Cartela foliada lateral en rombo/volutas (izquierda, derecha, arriba, abajo)
    for dx, dz, rw, rh in [
        (-radius * 1.18, 0.0, radius * 0.36, radius * 0.46),
        (radius * 1.18, 0.0, radius * 0.36, radius * 0.46),
        (0.0, radius * 1.12, radius * 0.42, radius * 0.26),
        (0.0, -radius * 1.12, radius * 0.38, radius * 0.24),
    ]:
        pts = [
            (dx - rw, cz + dz),
            (dx, cz + dz + rh),
            (dx + rw, cz + dz),
            (dx, cz + dz - rh),
        ]
        add_prism_xz(bm_mo, pts, cy_wall - 0.11, cy_wall + 0.02, cx=cx, rot_z=rot_z, pivot=pivot)
    # Relieve central estilizado (emblema/figura en el medallón)
    add_disk_xz(bm_mo, cx, cz - radius * 0.08, cy_wall - 0.12, cy_wall - 0.06, radius * 0.34, segs=10, rot_z=rot_z, pivot=pivot)
    pts_wing = [(-radius * 0.62, cz + radius * 0.16), (0.0, cz + radius * 0.02),
                (radius * 0.62, cz + radius * 0.16), (radius * 0.36, cz - radius * 0.20),
                (-radius * 0.36, cz - radius * 0.20)]
    add_prism_xz(bm_mo, pts_wing, cy_wall - 0.11, cy_wall - 0.06, cx=cx, rot_z=rot_z, pivot=pivot)


def build_rose_window(pc, part_name, cx, cy_face, cz, r_outer=0.68,
                      rot_z=0.0, pivot=(0.0, 0.0), evidence="documented"):
    """Rosetón circular con tracería radial de 12 radios sobre fondo oscuro y marco salmón (crop_tower.jpg)."""
    bm_sal = pc.get(part_name, "salmon", "building", evidence)
    bm_bl = pc.get(part_name, "blanco", "building", evidence)
    bm_vi = pc.get(part_name, "vitral", "building", evidence)

    # Fondo oscuro hundido delante del paño crema (para máximo contraste con la tracería blanca)
    add_disk_xz(bm_vi, cx, cz, cy_face - 0.06, cy_face + 0.05, r_outer * 0.88, segs=20, rot_z=rot_z, pivot=pivot)
    # Marco salmón doble moldurado proyectado hacia afuera
    add_ring_xz(bm_sal, cx, cz, cy_face - 0.14, cy_face + 0.04, r_outer * 0.83, r_outer * 1.05, segs=22, rot_z=rot_z, pivot=pivot)
    add_ring_xz(bm_sal, cx, cz, cy_face - 0.18, cy_face - 0.08, r_outer * 0.90, r_outer * 1.02, segs=22, rot_z=rot_z, pivot=pivot)
    # Aro blanco exterior + aro intermedio + cubo central delante del fondo oscuro
    add_ring_xz(bm_bl, cx, cz, cy_face - 0.10, cy_face - 0.04, r_outer * 0.74, r_outer * 0.85, segs=20, rot_z=rot_z, pivot=pivot)
    add_ring_xz(bm_bl, cx, cz, cy_face - 0.095, cy_face - 0.04, r_outer * 0.42, r_outer * 0.49, segs=18, rot_z=rot_z, pivot=pivot)
    add_ring_xz(bm_bl, cx, cz, cy_face - 0.105, cy_face - 0.04, r_outer * 0.10, r_outer * 0.21, segs=12, rot_z=rot_z, pivot=pivot)
    # 12 radios de tracería radial
    spoke_half = 0.028
    for k in range(12):
        a = k * math.pi / 6.0
        ca, sa = math.cos(a), math.sin(a)
        nx, nz = -sa * spoke_half, ca * spoke_half
        r0, r1 = r_outer * 0.18, r_outer * 0.80
        pts = [
            (r0 * ca - nx, r0 * sa - nz),
            (r1 * ca - nx, r1 * sa - nz),
            (r1 * ca + nx, r1 * sa + nz),
            (r0 * ca + nx, r0 * sa + nz),
        ]
        add_prism_xz(bm_bl, pts, cy_face - 0.095, cy_face - 0.045, cx=cx, cz=cz, rot_z=rot_z, pivot=pivot)


def build_wood_door_and_fanlight(pc, part_name, cx, y_door, z_bot, half_w,
                                 z_transom, spring_z, apex_z,
                                 cols=2, panel_rows=4, evidence="documented"):
    """Puerta doble de madera tallada con cuarterones hundidos y luneto apuntado con celosía."""
    bm_mad = pc.get(part_name, "madera", "building", evidence)
    bm_osc = pc.get(part_name, "madera_osc", "building", evidence)
    bm_vit = pc.get(part_name, "vitral", "building", evidence)

    # Hoja base de puerta
    add_box_bounds(bm_osc, cx - half_w, cx + half_w, y_door + 0.05, y_door + 0.18, z_bot, z_transom)
    # Marco exterior y parteluz central
    stile_w = max(0.08, half_w * 0.12)
    add_box_bounds(bm_mad, cx - half_w, cx - half_w + stile_w, y_door - 0.02, y_door + 0.07, z_bot, z_transom)
    add_box_bounds(bm_mad, cx + half_w - stile_w, cx + half_w, y_door - 0.02, y_door + 0.07, z_bot, z_transom)
    add_box_bounds(bm_mad, cx - stile_w * 0.65, cx + stile_w * 0.65, y_door - 0.03, y_door + 0.07, z_bot, z_transom)
    # Travesaño principal dintel
    add_box_bounds(bm_mad, cx - half_w - 0.04, cx + half_w + 0.04, y_door - 0.06, y_door + 0.10, z_transom - 0.10, z_transom + 0.10, bevel=0.015)

    # Cuarterones (tableros en relieve en cada hoja)
    h_door = z_transom - z_bot - 0.18
    row_h = h_door / panel_rows
    for side in (-1, 1):
        leaf_x0 = cx + (0.0 if side > 0 else -half_w) + stile_w * (0.65 if side > 0 else 1.0)
        leaf_x1 = cx + (half_w if side > 0 else 0.0) - stile_w * (1.0 if side > 0 else 0.65)
        leaf_w = leaf_x1 - leaf_x0
        sub_w = leaf_w / cols
        for c in range(cols):
            px0 = leaf_x0 + c * sub_w + 0.04
            px1 = leaf_x0 + (c + 1) * sub_w - 0.04
            for r in range(panel_rows):
                pz0 = z_bot + 0.12 + r * row_h + 0.05
                pz1 = z_bot + 0.12 + (r + 1) * row_h - 0.05
                # Marco del cuarterón
                add_box_bounds(bm_mad, px0, px1, y_door - 0.01, y_door + 0.06, pz0, pz0 + 0.045)
                add_box_bounds(bm_mad, px0, px1, y_door - 0.01, y_door + 0.06, pz1 - 0.045, pz1)
                add_box_bounds(bm_mad, px0, px0 + 0.045, y_door - 0.01, y_door + 0.06, pz0, pz1)
                add_box_bounds(bm_mad, px1 - 0.045, px1, y_door - 0.01, y_door + 0.06, pz0, pz1)
                # Panel interior biselado
                add_box_bounds(bm_mad, px0 + 0.06, px1 - 0.06, y_door + 0.01, y_door + 0.06, pz0 + 0.06, pz1 - 0.06, bevel=0.012)

    # Luneto / tímpano apuntado acristalado con montantes y rombos de madera
    add_pointed_arch_panel(bm_vit, cx, y_door + 0.06, y_door + 0.18, z_transom, half_w * 0.99, spring_z, apex_z, segs=12)
    # Montante vertical central y secundarios recortados bajo el arco
    arch_pts = pointed_arch_points(half_w * 0.98, spring_z, apex_z, segs=12)

    def arch_z_at(dx):
        adx = abs(dx)
        if adx >= half_w * 0.97:
            return spring_z
        # Interpolación en la mitad derecha de arch_pts
        right = arch_pts[12:]
        for k in range(len(right) - 1):
            x0, z0 = right[k]
            x1, z1 = right[k + 1]
            if x0 <= adx <= x1:
                t = (adx - x0) / max(x1 - x0, 1e-6)
                return z0 + t * (z1 - z0)
        return spring_z

    n_mull = 3 if half_w > 0.9 else 1
    for m in range(-n_mull, n_mull + 1):
        dx = m * (half_w / (n_mull + 1))
        zt = arch_z_at(dx)
        if zt > z_transom + 0.1:
            add_box_bounds(bm_mad, cx + dx - 0.028, cx + dx + 0.028, y_door + 0.01, y_door + 0.08, z_transom, zt)
    # Barras horizontales y diagonales de celosía romboidal en el luneto
    h_fan = apex_z - z_transom
    for frac in (0.33, 0.62):
        zh = z_transom + h_fan * frac
        # Encontrar ancho a esa altura
        hw_h = half_w * (1.0 - max(0.0, (zh - spring_z) / max(apex_z - spring_z, 0.1)) ** 1.15) * 0.95
        if hw_h > 0.18:
            add_box_bounds(bm_mad, cx - hw_h, cx + hw_h, y_door + 0.02, y_door + 0.08, zh - 0.025, zh + 0.025)


def build_lancet_window(pc, part_name, cx, y_glass, z_bot, half_w, spring_z, apex_z,
                        rows=7, cols=2, evidence="documented"):
    """Ventanal lanceta alto con vidrio oscuro y celosía densa de madera tallada (foto-2)."""
    bm_mad = pc.get(part_name, "madera", "building", evidence)
    bm_vit = pc.get(part_name, "vitral", "building", evidence)

    add_pointed_arch_panel(bm_vit, cx, y_glass + 0.05, y_glass + 0.16, z_bot, half_w * 0.99, spring_z, apex_z, segs=12)
    # Montante vertical central y marcos laterales
    add_box_bounds(bm_mad, cx - 0.042, cx + 0.042, y_glass - 0.01, y_glass + 0.07, z_bot, apex_z - 0.04)
    add_box_bounds(bm_mad, cx - half_w, cx - half_w + 0.06, y_glass - 0.01, y_glass + 0.07, z_bot, spring_z)
    add_box_bounds(bm_mad, cx + half_w - 0.06, cx + half_w, y_glass - 0.01, y_glass + 0.07, z_bot, spring_z)
    # Sub-montantes en cada hoja
    for side in (-1, 1):
        sx = cx + side * half_w * 0.50
        zt = spring_z + (apex_z - spring_z) * 0.62
        add_box_bounds(bm_mad, sx - 0.022, sx + 0.022, y_glass + 0.01, y_glass + 0.06, z_bot, zt)
    # Travesaños horizontales formando la retícula característica
    h_rect = spring_z - z_bot
    for r in range(rows + 1):
        zh = z_bot + h_rect * (r / rows)
        add_box_bounds(bm_mad, cx - half_w + 0.03, cx + half_w - 0.03, y_glass, y_glass + 0.06, zh - 0.024, zh + 0.024)
    # Dos travesaños superiores dentro del arco apuntado
    for frac in (0.32, 0.62):
        zh = spring_z + (apex_z - spring_z) * frac
        hw_h = half_w * (1.0 - frac ** 1.15) * 0.92
        if hw_h > 0.12:
            add_box_bounds(bm_mad, cx - hw_h, cx + hw_h, y_glass, y_glass + 0.06, zh - 0.022, zh + 0.022)
    # Motivos en aspa/rombo en los cuadros del ventanal (evocación fiel de la celosía)
    cell_h = h_rect / rows
    for r in range(rows):
        zc = z_bot + (r + 0.5) * cell_h
        for side in (-1, 1):
            xc = cx + side * half_w * 0.50
            rw = half_w * 0.34
            rh = cell_h * 0.36
            pts = [(xc - rw, zc), (xc, zc + rh), (xc + rw, zc), (xc, zc - rh)]
            add_prism_xz(bm_mad, pts, y_glass + 0.015, y_glass + 0.055)


def build_ornate_hood_arch(pc, part_name, cx, y_wall, half_w, spring_z, apex_z,
                           evidence="documented"):
    """Chambrana / moldura gótica trilobulada con hojas y florón en la clave (foto-2)."""
    bm_mo = pc.get(part_name, "moldura", "building", evidence)
    # Moldura apuntada exterior continua
    add_pointed_arch_band(bm_mo, cx, y_wall - 0.14, y_wall + 0.04, spring_z - 0.06,
                          half_w + 0.04, spring_z, apex_z + 0.04, thickness=0.14, segs=12)
    # Festón de hojas/lóbulos a lo largo del extrados del arco
    outer = pointed_arch_points(half_w + 0.22, spring_z + 0.08, apex_z + 0.24, segs=8)
    for k in range(1, len(outer) - 1):
        ox, oz = outer[k]
        r_lobe = 0.10 if k != 8 else 0.15
        add_disk_xz(bm_mo, cx + ox, oz, y_wall - 0.13, y_wall + 0.02, r_lobe, segs=8)
    # Remate superior en florón / cruz pequeña
    add_box_bounds(bm_mo, cx - 0.05, cx + 0.05, y_wall - 0.14, y_wall + 0.02, apex_z + 0.20, apex_z + 0.50)
    add_box_bounds(bm_mo, cx - 0.15, cx + 0.15, y_wall - 0.14, y_wall + 0.02, apex_z + 0.32, apex_z + 0.41)


def build_statue_san_nicolas(pc, part_name, cx, y_wall, z_pedestal_top, evidence="documented"):
    """Estatua estilizada de San Nicolás en su hornacina central + ménsula + dosel gótico (crop_gable_crest.jpg)."""
    bm_mo = pc.get(part_name, "moldura", "building", evidence)
    bm_bl = pc.get(part_name, "blanco", "building", evidence)

    # Ménsula escalonada bajo la estatua
    ped_prof = [
        (0.06, z_pedestal_top - 0.46),
        (0.18, z_pedestal_top - 0.28),
        (0.28, z_pedestal_top - 0.11),
        (0.32, z_pedestal_top - 0.04),
        (0.32, z_pedestal_top),
    ]
    add_lathe(bm_mo, cx, y_wall - 0.16, ped_prof, segs=10, smooth=True)

    # Silueta escultórica sobria del santo (hábito talar, hombros, brazo bendiciendo, cabeza)
    z0 = z_pedestal_top
    body_prof = [
        (0.23, z0),
        (0.21, z0 + 0.45),
        (0.19, z0 + 0.90),
        (0.24, z0 + 1.15),  # hombros/capa
        (0.095, z0 + 1.24), # cuello
        (0.125, z0 + 1.36), # cabeza
        (0.115, z0 + 1.48),
        (0.02, z0 + 1.55),
    ]
    add_lathe(bm_mo, cx, y_wall - 0.18, body_prof, segs=10, smooth=True)
    # Brazo derecho alzado y mano izquierda con libro
    add_cyl(bm_mo, cx - 0.23, y_wall - 0.23, z0 + 0.98, z0 + 1.38, 0.042, 0.036, segs=6)
    add_box(bm_mo, cx + 0.20, y_wall - 0.24, z0 + 0.95, 0.11, 0.13, 0.24)

    # Dosel / baldaquino gótico esbelto sobre la cabeza del santo (sin aplastar con sombra)
    z_can0 = z0 + 1.82
    add_cyl(bm_bl, cx, y_wall - 0.16, z_can0, z_can0 + 0.48, 0.26, 0.03, segs=6, smooth=False)
    add_cyl(bm_mo, cx, y_wall - 0.16, z_can0 - 0.06, z_can0 + 0.02, 0.28, 0.26, segs=6, smooth=False)


def build_parapet_bust(pc, part_name, cx, y_parapet, z_base, evidence="documented"):
    """Busto escultórico en cada arquito del pretil de cornisa (crop_gable_crest.jpg)."""
    bm_bl = pc.get(part_name, "blanco", "building", evidence)
    bust_prof = [
        (0.14, z_base),
        (0.17, z_base + 0.12),
        (0.07, z_base + 0.22),
        (0.10, z_base + 0.34),
        (0.09, z_base + 0.43),
        (0.02, z_base + 0.47),
    ]
    add_lathe(bm_bl, cx, y_parapet - 0.02, bust_prof, segs=8, smooth=True)


# ==============================================================================
# TORRES OCTOGONALES NEOGÓTICAS (3 CUERPOS + LINTERNA + CUPULÍN)
# ==============================================================================

def build_octagonal_tower(pc, side_label, tx, ty, z_base, has_bell=True, evidence="documented"):
    """Construye una de las dos torres octogonales gemelas de San Nicolás (crop_tower.jpg).
    - Cuerpo 1A: campanario octogonal (z = 9.00 .. 14.05) con vanos apuntados abiertos,
      balconcillos con balaustres y campana de bronce (izquierda) o celosía blanca (derecha).
    - Cuerpo 1B: tambor octogonal de rosetones (z = 14.05 .. 16.55) con 4 rosetones radiales
      y 4 arcos apuntados ciegos en caras diagonales.
    - Cuerpo 2: campanario superior octogonal retranqueado (z = 16.55 .. 20.85) con 8 pináculos
      inferiores + 8 pináculos superiores y celosías apuntadas.
    - Cuerpo 3: linterna octogonal abierta + cupulín ojival blanco + pináculo terminal (z = 20.85 .. 25.05).
    """
    p_stage1 = f"Torre {side_label} — cuerpo octogonal de campanario" + (" y campana" if has_bell else " y celosías")
    p_rose = f"Torre {side_label} — tambor de rosetones con tracería radial"
    p_stage2 = f"Torre {side_label} — segundo cuerpo octogonal y pináculos"
    p_cupola = f"Torre {side_label} — linterna abierta y cupulín blanco"

    bm1_sal = pc.get(p_stage1, "salmon", "building", evidence)
    bm1_osc = pc.get(p_stage1, "salmon_osc", "building", evidence)
    bm1_cre = pc.get(p_stage1, "crema", "building", evidence)
    bm1_vit = pc.get(p_stage1, "vitral", "building", evidence)
    bm1_bl = pc.get(p_stage1, "blanco", "building", evidence)
    bm1_az = pc.get(p_stage1, "azul", "building", evidence)

    # ------------------------------------------------------------------
    # CUERPO 1A: Campanario octogonal (z_base=9.00 .. z1a=14.05)
    # ------------------------------------------------------------------
    r1_in = 1.62  # inradius (distancia del centro a cada cara plana)
    face_w1 = 2.0 * r1_in * math.tan(math.pi / 8.0)  # ≈ 1.342 m por cara
    z1a = z_base + 5.05  # 14.05

    # Cámara interior del campanario:
    # - En torre con campana (izquierda): núcleo central oscuro retranqueado para dejar ver la campana colgando
    # - En torre con celosía (derecha): respaldo oscuro tras la celosía blanca
    if has_bell:
        add_oct_solid(bm1_vit, tx, ty, z_base + 2.25, z1a - 0.12, 0.38)
    else:
        add_oct_ring(bm1_vit, tx, ty, z_base + 0.10, z1a - 0.15, r1_in - 0.55, r1_in - 0.30)
    # Suelo interior de la cámara de campana
    add_oct_solid(bm1_osc, tx, ty, z_base, z_base + 2.28, r1_in - 0.08)

    # 8 caras del cuerpo 1A
    for i in range(8):
        ang = i * math.pi / 4.0  # i=0 frente (-Y), i=2 derecha (+X), i=4 atrás (+Y), i=6 izquierda (-X)
        is_cardinal = (i % 2 == 0)
        y_face = ty - r1_in
        if is_cardinal:
            # Muro salmón de borde + paño blanco con vano apuntado REAL perforado
            add_wall_with_pointed_opening(
                bm1_sal, tx, y_face, y_face + 0.38, z_base, z1a, face_w1 * 0.50,
                open_half_w=0.40, open_z0=z_base + 2.28, open_spring_z=z_base + 3.85, open_apex_z=z_base + 4.52,
                segs=10, rot_z=ang, pivot=(tx, ty)
            )
            # Paño crema en relieve enmarcado por pilares salmón
            add_wall_with_pointed_opening(
                bm1_cre, tx, y_face - 0.02, y_face + 0.04, z_base + 0.15, z1a - 0.18, face_w1 * 0.36,
                open_half_w=0.42, open_z0=z_base + 2.24, open_spring_z=z_base + 3.85, open_apex_z=z_base + 4.56,
                segs=10, rot_z=ang, pivot=(tx, ty)
            )
            # Arquivolta salmón sobresaliente alrededor del vano apuntado
            add_pointed_arch_band(
                bm1_sal, tx, y_face - 0.09, y_face + 0.12, z_base + 2.26,
                0.38, z_base + 3.85, z_base + 4.50, thickness=0.10, segs=10, rot_z=ang, pivot=(tx, ty)
            )
            # Balconcillo saliente con 4 balaustres bajo el vano del campanario (crop_tower.jpg)
            add_prism_xz(bm1_sal, [(-0.48, z_base + 1.72), (0.48, z_base + 1.72), (0.48, z_base + 1.86), (-0.48, z_base + 1.86)],
                         y_face - 0.22, y_face + 0.02, cx=tx, rot_z=ang, pivot=(tx, ty))
            add_prism_xz(bm1_sal, [(-0.46, z_base + 2.22), (0.46, z_base + 2.22), (0.46, z_base + 2.31), (-0.46, z_base + 2.31)],
                         y_face - 0.18, y_face + 0.02, cx=tx, rot_z=ang, pivot=(tx, ty))
            # Fondo celeste detrás de los balaustres + 5 pilastrillas salmón
            add_prism_xz(bm1_az, [(-0.36, z_base + 1.86), (0.36, z_base + 1.86), (0.36, z_base + 2.22), (-0.36, z_base + 2.22)],
                         y_face - 0.06, y_face + 0.02, cx=tx, rot_z=ang, pivot=(tx, ty))
            for bx in (-0.36, -0.18, 0.0, 0.18, 0.36):
                add_prism_xz(bm1_sal, [(bx - 0.04, z_base + 1.86), (bx + 0.04, z_base + 1.86), (bx + 0.04, z_base + 2.22), (bx - 0.04, z_base + 2.22)],
                             y_face - 0.16, y_face - 0.04, cx=tx, rot_z=ang, pivot=(tx, ty))
            # Pequeño arco apuntado inferior bajo el balconcillo
            add_pointed_arch_panel(bm1_vit, tx, y_face - 0.02, y_face + 0.06, z_base + 0.75, 0.32, z_base + 1.15, z_base + 1.50,
                                   segs=8, rot_z=ang, pivot=(tx, ty))
            add_pointed_arch_band(bm1_sal, tx, y_face - 0.08, y_face + 0.04, z_base + 0.75, 0.31, z_base + 1.15, z_base + 1.49,
                                  thickness=0.07, segs=8, rot_z=ang, pivot=(tx, ty))

            # Torre derecha: celosía blanca vertical dentro del arco del campanario (photo-2)
            if not has_bell:
                for lx in (-0.22, -0.11, 0.0, 0.11, 0.22):
                    zt = z_base + 4.38 - abs(lx) * 1.15
                    add_prism_xz(bm1_bl, [(lx - 0.02, z_base + 2.30), (lx + 0.02, z_base + 2.30), (lx + 0.02, zt), (lx - 0.02, zt)],
                                 y_face + 0.08, y_face + 0.14, cx=tx, rot_z=ang, pivot=(tx, ty))
                for lz in (2.72, 3.16, 3.60):
                    add_prism_xz(bm1_bl, [(-0.34, z_base + lz), (0.34, z_base + lz), (0.34, z_base + lz + 0.04), (-0.34, z_base + lz + 0.04)],
                                 y_face + 0.08, y_face + 0.14, cx=tx, rot_z=ang, pivot=(tx, ty))
        else:
            # Caras diagonales: marco salmón + panel blanco vertical alto
            add_prism_xz(bm1_sal, [(-face_w1 * 0.51, z_base), (face_w1 * 0.51, z_base), (face_w1 * 0.51, z1a), (-face_w1 * 0.51, z1a)],
                         y_face, y_face + 0.38, cx=tx, rot_z=ang, pivot=(tx, ty))
            add_prism_xz(bm1_cre, [(-face_w1 * 0.32, z_base + 0.20), (face_w1 * 0.32, z_base + 0.20), (face_w1 * 0.32, z1a - 0.22), (-face_w1 * 0.32, z1a - 0.22)],
                         y_face - 0.03, y_face + 0.03, cx=tx, rot_z=ang, pivot=(tx, ty))

    # Campana de bronce patinado suspendida en el vano frontal del campanario izquierdo (photo-1 & photo-2)
    if has_bell:
        bm_bell = pc.get(p_stage1, "bronce", "building", evidence)
        bm_yoke = pc.get(p_stage1, "madera_osc", "building", evidence)
        z_bell_top = z_base + 3.86
        bell_y = ty - 0.96  # justo dentro de la arcada frontal para recibir luz rasante
        bell_prof = [
            (0.33, z_bell_top - 0.76),
            (0.35, z_bell_top - 0.72),
            (0.26, z_bell_top - 0.52),
            (0.21, z_bell_top - 0.24),
            (0.17, z_bell_top - 0.08),
            (0.08, z_bell_top),
            (0.01, z_bell_top + 0.04),
        ]
        add_lathe(bm_bell, tx, bell_y, bell_prof, segs=16, smooth=True)
        # Badajo de bronce visible bajo la boca de la campana
        add_cyl(bm_bell, tx, bell_y, z_bell_top - 0.88, z_bell_top - 0.68, 0.055, 0.035, segs=8)
        # Yugo de madera transversal
        add_box_bounds(bm_yoke, tx - 0.68, tx + 0.68, bell_y - 0.10, bell_y + 0.10, z_bell_top + 0.02, z_bell_top + 0.18)

    # Cornisa octogonal divisoria entre Cuerpo 1A y Tambor de Rosetones
    add_oct_solid(bm1_sal, tx, ty, z1a - 0.08, z1a + 0.14, r1_in + 0.12)
    add_oct_solid(bm1_cre, tx, ty, z1a + 0.14, z1a + 0.22, r1_in + 0.15)

    # ------------------------------------------------------------------
    # CUERPO 1B: Tambor octogonal de rosetones (z1b0=14.27 .. z1b1=16.45)
    # ------------------------------------------------------------------
    bmr_sal = pc.get(p_rose, "salmon", "building", evidence)
    bmr_osc = pc.get(p_rose, "salmon_osc", "building", evidence)
    bmr_cre = pc.get(p_rose, "crema", "building", evidence)

    z1b0 = z1a + 0.22
    z1b1 = z1b0 + 2.18  # 16.45
    r1b = r1_in - 0.02
    face_w1b = 2.0 * r1b * math.tan(math.pi / 8.0)

    add_oct_solid(bmr_sal, tx, ty, z1b0, z1b1, r1b)
    for i in range(8):
        ang = i * math.pi / 4.0
        y_face = ty - r1b
        if i % 2 == 0:
            # Panel crema cuadrado enmarcado en salmón + rosetón radial circular
            add_prism_xz(bmr_cre, [(-face_w1b * 0.42, z1b0 + 0.12), (face_w1b * 0.42, z1b0 + 0.12),
                                   (face_w1b * 0.42, z1b1 - 0.12), (-face_w1b * 0.42, z1b1 - 0.12)],
                         y_face - 0.03, y_face + 0.03, cx=tx, rot_z=ang, pivot=(tx, ty))
            build_rose_window(pc, p_rose, tx, y_face - 0.04, (z1b0 + z1b1) * 0.5,
                              r_outer=0.58, rot_z=ang, pivot=(tx, ty), evidence=evidence)
        else:
            # Caras diagonales: arco apuntado ciego crema con marco salmón
            add_prism_xz(bmr_cre, [(-face_w1b * 0.38, z1b0 + 0.12), (face_w1b * 0.38, z1b0 + 0.12),
                                   (face_w1b * 0.38, z1b1 - 0.12), (-face_w1b * 0.38, z1b1 - 0.12)],
                         y_face - 0.02, y_face + 0.03, cx=tx, rot_z=ang, pivot=(tx, ty))
            add_pointed_arch_band(bmr_sal, tx, y_face - 0.08, y_face + 0.02, z1b0 + 0.14,
                                  face_w1b * 0.24, z1b0 + 1.25, z1b1 - 0.26, thickness=0.10, segs=8, rot_z=ang, pivot=(tx, ty))

    # Gran cornisa escalonada de coronamiento del Cuerpo 1 (z = 16.45 .. 16.92)
    add_oct_solid(bmr_sal, tx, ty, z1b1, z1b1 + 0.16, r1b + 0.14)
    add_oct_solid(bmr_osc, tx, ty, z1b1 + 0.16, z1b1 + 0.30, r1b + 0.24)
    add_oct_solid(bmr_cre, tx, ty, z1b1 + 0.30, z1b1 + 0.38, r1b + 0.20)
    add_oct_solid(bmr_sal, tx, ty, z1b1 + 0.38, z1b1 + 0.47, r1b + 0.10)

    # ------------------------------------------------------------------
    # CUERPO 2: Segundo cuerpo octogonal retranqueado + 16 pináculos
    # ------------------------------------------------------------------
    bm2_sal = pc.get(p_stage2, "salmon", "building", evidence)
    bm2_cre = pc.get(p_stage2, "crema", "building", evidence)
    bm2_vit = pc.get(p_stage2, "vitral", "building", evidence)
    bm2_bl = pc.get(p_stage2, "blanco", "building", evidence)

    z2_0 = z1b1 + 0.47   # 16.92
    z2_1 = z2_0 + 3.68   # 20.60
    r2 = 1.32            # retranqueado respecto a r1 = 1.62
    face_w2 = 2.0 * r2 * math.tan(math.pi / 8.0)  # ≈ 1.093 m

    # Cuerpo octogonal sólido + caras articuladas
    add_oct_solid(bm2_sal, tx, ty, z2_0, z2_1, r2)
    for i in range(8):
        ang = i * math.pi / 4.0
        y_face = ty - r2
        is_cardinal = (i % 2 == 0)
        # Panel crema enmarcado
        add_prism_xz(bm2_cre, [(-face_w2 * 0.39, z2_0 + 0.48), (face_w2 * 0.39, z2_0 + 0.48),
                               (face_w2 * 0.39, z2_1 - 0.18), (-face_w2 * 0.39, z2_1 - 0.18)],
                     y_face - 0.03, y_face + 0.03, cx=tx, rot_z=ang, pivot=(tx, ty))
        # Faja blanca inferior en el zócalo del cuerpo 2
        add_prism_xz(bm2_cre, [(-face_w2 * 0.38, z2_0 + 0.08), (face_w2 * 0.38, z2_0 + 0.08),
                               (face_w2 * 0.38, z2_0 + 0.36), (-face_w2 * 0.38, z2_0 + 0.36)],
                     y_face - 0.03, y_face + 0.03, cx=tx, rot_z=ang, pivot=(tx, ty))
        if is_cardinal:
            # Vano apuntado con celosía blanca (crop_tower.jpg)
            add_pointed_arch_panel(bm2_vit, tx, y_face - 0.05, y_face + 0.04, z2_0 + 0.65,
                                   0.30, z2_0 + 2.30, z2_0 + 2.95, segs=10, rot_z=ang, pivot=(tx, ty))
            add_pointed_arch_band(bm2_sal, tx, y_face - 0.10, y_face + 0.03, z2_0 + 0.65,
                                  0.29, z2_0 + 2.30, z2_0 + 2.94, thickness=0.08, segs=10, rot_z=ang, pivot=(tx, ty))
            # Celosía blanca vertical y horizontal
            for lx in (-0.16, -0.06, 0.06, 0.16):
                zt = z2_0 + 2.86 - abs(lx) * 1.15
                add_prism_xz(bm2_bl, [(lx - 0.018, z2_0 + 0.68), (lx + 0.018, z2_0 + 0.68), (lx + 0.018, zt), (lx - 0.018, zt)],
                             y_face - 0.07, y_face - 0.03, cx=tx, rot_z=ang, pivot=(tx, ty))
            for lz in (1.05, 1.45, 1.85, 2.25):
                add_prism_xz(bm2_bl, [(-0.26, z2_0 + lz), (0.26, z2_0 + lz), (0.26, z2_0 + lz + 0.035), (-0.26, z2_0 + lz + 0.035)],
                             y_face - 0.07, y_face - 0.03, cx=tx, rot_z=ang, pivot=(tx, ty))
        else:
            # Arco apuntado ciego salmón en las diagonales
            add_pointed_arch_band(bm2_sal, tx, y_face - 0.08, y_face + 0.02, z2_0 + 0.65,
                                  0.25, z2_0 + 2.05, z2_0 + 2.65, thickness=0.08, segs=8, rot_z=ang, pivot=(tx, ty))
        # Friso de pequeños dientes triangulares salmón bajo la cornisa del cuerpo 2
        for k in range(-2, 3):
            dx = k * 0.15
            tri = [(dx - 0.065, z2_1 - 0.18), (dx + 0.065, z2_1 - 0.18), (dx, z2_1 - 0.36)]
            add_prism_xz(bm2_sal, tri, y_face - 0.07, y_face + 0.01, cx=tx, rot_z=ang, pivot=(tx, ty))

    # Cornisa superior + pretil octogonal del Cuerpo 2 (z = 20.60 .. 21.35)
    add_oct_solid(bm2_sal, tx, ty, z2_1, z2_1 + 0.18, r2 + 0.16)
    add_oct_ring(bm2_cre, tx, ty, z2_1 + 0.18, z2_1 + 0.56, r2 - 0.12, r2 + 0.04)
    add_oct_ring(bm2_sal, tx, ty, z2_1 + 0.56, z2_1 + 0.72, r2 - 0.14, r2 + 0.08)
    # Tapa de terraza del Cuerpo 2
    add_oct_solid(bm2_cre, tx, ty, z2_1 + 0.12, z2_1 + 0.24, r2 - 0.10)

    # 8 pináculos inferiores en las esquinas de la cornisa del Cuerpo 1 (z = 16.92 .. 18.85)
    cr_p1 = (r1b + 0.04) / math.cos(math.pi / 8.0)
    for i in range(8):
        a = math.pi / 8.0 + i * math.pi / 4.0
        px = tx + cr_p1 * math.cos(a)
        py = ty + cr_p1 * math.sin(a)
        build_pinnacle(pc, p_stage2, px, py, z2_0 - 0.05, total_h=1.95, half_w=0.14,
                       body_mat="salmon", trim_mat="crema", niche_mat="vitral", evidence=evidence)

    # 8 pináculos superiores coronando las 8 esquinas del Cuerpo 2 (z = 21.15 .. 22.95)
    cr_p2 = (r2 + 0.02) / math.cos(math.pi / 8.0)
    for i in range(8):
        a = math.pi / 8.0 + i * math.pi / 4.0
        px = tx + cr_p2 * math.cos(a)
        py = ty + cr_p2 * math.sin(a)
        build_pinnacle(pc, p_stage2, px, py, z2_1 + 0.50, total_h=1.75, half_w=0.13,
                       body_mat="salmon", trim_mat="crema", niche_mat="vitral", evidence=evidence)

    # ------------------------------------------------------------------
    # CUERPO 3: Linterna octogonal abierta + cupulín ojival blanco + remate
    # ------------------------------------------------------------------
    bm3_sal = pc.get(p_cupola, "salmon", "building", evidence)
    bm3_cre = pc.get(p_cupola, "crema", "building", evidence)
    bm3_bl = pc.get(p_cupola, "blanco", "building", evidence)
    bm3_vit = pc.get(p_cupola, "vitral", "building", evidence)

    z3_0 = z2_1 + 0.24   # 20.84
    z3_1 = z3_0 + 2.15   # 22.99
    r3 = 0.72
    cr3 = r3 / math.cos(math.pi / 8.0)

    # Basamento octogonal de la linterna
    add_oct_solid(bm3_cre, tx, ty, z3_0, z3_0 + 0.45, r3 + 0.06)
    # 8 pilastrillas esbeltas en los vértices del octógono (dejando los 8 arcos abiertos!)
    for i in range(8):
        a = math.pi / 8.0 + i * math.pi / 4.0
        px = tx + (cr3 - 0.05) * math.cos(a)
        py = ty + (cr3 - 0.05) * math.sin(a)
        add_cyl(bm3_cre, px, py, z3_0 + 0.42, z3_1 - 0.18, 0.095, 0.088, segs=8, smooth=False)
        # Filete salmón en las aristas de la linterna
        px2 = tx + (cr3 + 0.01) * math.cos(a)
        py2 = ty + (cr3 + 0.01) * math.sin(a)
        add_cyl(bm3_sal, px2, py2, z3_0 + 0.42, z3_1 - 0.18, 0.045, 0.045, segs=6, smooth=False)
    # 8 arquitos apuntados en la corona de la linterna
    face_w3 = 2.0 * r3 * math.tan(math.pi / 8.0)
    for i in range(8):
        ang = i * math.pi / 4.0
        add_wall_with_pointed_opening(
            bm3_cre, tx, ty - r3, ty - r3 + 0.14, z3_1 - 0.72, z3_1 - 0.08, face_w3 * 0.52,
            open_half_w=face_w3 * 0.34, open_z0=z3_1 - 0.72, open_spring_z=z3_1 - 0.52, open_apex_z=z3_1 - 0.18,
            segs=6, rot_z=ang, pivot=(tx, ty)
        )
    # Núcleo interior oscuro reducido dentro de la linterna (da contraste al hueco)
    add_cyl(bm3_vit, tx, ty, z3_0 + 0.45, z3_1 - 0.15, r3 * 0.46, r3 * 0.46, segs=12, smooth=True)

    # Cornisa circular/octogonal salmón de la linterna
    add_lathe(bm3_sal, tx, ty, [
        (r3 + 0.04, z3_1 - 0.12),
        (r3 + 0.16, z3_1),
        (r3 + 0.18, z3_1 + 0.12),
        (r3 + 0.06, z3_1 + 0.18),
    ], segs=24, smooth=True)

    # Cupulín blanco ojival suave (crop_tower.jpg)
    z_dome0 = z3_1 + 0.16
    dome_h = 0.98
    dome_r = r3 + 0.02
    dome_prof = []
    steps = 12
    for s in range(steps + 1):
        t = s / steps
        # Curva ojival elegante (ligeramente más apuntada que semiesfera)
        ang_d = t * math.pi * 0.5
        r = dome_r * (math.cos(ang_d) ** 0.88)
        z = z_dome0 + dome_h * (math.sin(ang_d) ** 1.08)
        dome_prof.append((max(r, 0.05), z))
    add_lathe(bm3_bl, tx, ty, dome_prof, segs=24, smooth=True)

    # Remate blanco y salmón torneado en la cúspide del cupulín (crop_tower.jpg)
    z_fin0 = z_dome0 + dome_h - 0.04
    add_lathe(bm3_sal, tx, ty, [
        (0.22, z_fin0),
        (0.24, z_fin0 + 0.10),
        (0.16, z_fin0 + 0.14),
    ], segs=16, smooth=True)
    add_lathe(bm3_bl, tx, ty, [
        (0.16, z_fin0 + 0.14),
        (0.18, z_fin0 + 0.34),
        (0.14, z_fin0 + 0.48),
        (0.08, z_fin0 + 0.58),
        (0.01, z_fin0 + 0.64),
    ], segs=16, smooth=True)
    add_lathe(bm3_sal, tx, ty, [
        (0.19, z_fin0 + 0.25),
        (0.19, z_fin0 + 0.31),
    ], segs=16, smooth=True)


# ==============================================================================
# CONSTRUCCIÓN COMPLETA DE LA IGLESIA DE SAN NICOLÁS
# ==============================================================================

def build_san_nicolas():
    pc = PartCollector()

    # Coordenadas principales de la fachada oeste (mira hacia Blender -Y -> glTF +Z)
    # Largo total del templo: y = -10.6 (fachada oeste) hasta y = +11.4 (testeros/fondo) => 22.0 m
    Y_FRONT = -10.60
    Y_NARTHEX_END = -6.70
    Y_REAR = 11.40

    W_HALF = 8.15       # Semiancho del muro de fachada (total 16.30 m)
    Z_PLINTH = 0.62     # Altura del zócalo salmón
    Z_CORNICE = 9.00    # Tope superior de la cornisa principal horizontal

    # Ejes exactos de las 6 columnas salmón adosadas (medidos sobre photo-2)
    COLS_X = [-7.75, -4.80, -1.98, 1.98, 4.80, 7.75]
    BAY_OUTER_X = [-6.275, 6.275]   # Bays 1 & 5 (ventanales lanceta)
    BAY_INNER_X = [-3.39, 3.39]     # Bays 2 & 4 (portales laterales + lunetos)

    # ------------------------------------------------------------------
    # 1. BASAMENTO, ZÓCALO Y ESCALINATAS DE ACCESO
    # ------------------------------------------------------------------
    p_base = "Basamento y escalinatas de acceso"
    bm_pl = pc.get(p_base, "salmon_osc", "building", "documented")
    bm_st = pc.get(p_base, "escalinata", "building", "documented")

    # Zócalo continuo bajo la fachada oeste (con vanos para las tres puertas)
    for x0, x1 in [(-W_HALF - 0.18, -4.18), (-2.60, -1.32), (1.32, 2.60), (4.18, W_HALF + 0.18)]:
        add_box_bounds(bm_pl, x0, x1, Y_FRONT - 0.36, Y_FRONT + 0.55, 0.0, Z_PLINTH * 0.70, bevel=0.02)
        add_box_bounds(bm_pl, x0 + 0.04, x1 - 0.04, Y_FRONT - 0.24, Y_FRONT + 0.55, Z_PLINTH * 0.70, Z_PLINTH, bevel=0.02)
    # Escalones pétreos frente a las tres puertas (3 peldaños suaves)
    add_box_bounds(bm_st, -5.05, 5.05, Y_FRONT - 0.92, Y_FRONT + 0.50, 0.0, 0.12)
    add_box_bounds(bm_st, -4.75, 4.75, Y_FRONT - 0.64, Y_FRONT + 0.50, 0.12, 0.24)
    add_box_bounds(bm_st, -4.45, 4.45, Y_FRONT - 0.36, Y_FRONT + 0.50, 0.24, 0.32)
    # Losa base del templo apoyada exactamente en Z = 0
    add_box_bounds(bm_pl, -W_HALF, W_HALF, Y_FRONT + 0.50, Y_REAR, 0.0, 0.34)

    # ------------------------------------------------------------------
    # 2. MURO PRINCIPAL DE FACHADA OESTE CON VANOS REALES PERFORADOS
    # ------------------------------------------------------------------
    p_wall = "Muro principal de fachada oeste"
    bm_w_cre = pc.get(p_wall, "crema", "building", "documented")
    bm_w_osc = pc.get(p_wall, "vitral", "building", "documented")

    WALL_THICK = 0.72
    Y_W0 = Y_FRONT
    Y_W1 = Y_FRONT + WALL_THICK

    # Tramo central (Bay 3: x = -1.98 .. +1.98) con gran portal apuntado perforado
    add_wall_with_pointed_opening(
        bm_w_cre, 0.0, Y_W0, Y_W1, 0.32, Z_CORNICE, 1.98,
        open_half_w=1.28, open_z0=0.32, open_spring_z=4.22, open_apex_z=6.35, segs=12
    )
    # Tramos de portales laterales (Bays 2 & 4: x = ±1.98 .. ±4.80, ancho 2.82, semiancho 1.41)
    for sx in BAY_INNER_X:
        # Zona inferior con puerta lateral apuntada perforada (z = 0.32 .. 4.95)
        add_wall_with_pointed_opening(
            bm_w_cre, sx, Y_W0, Y_W1, 0.32, 4.95, 1.41,
            open_half_w=0.72, open_z0=0.32, open_spring_z=3.15, open_apex_z=4.38, segs=10
        )
        # Zona superior con luneto apuntado perforado (z = 4.95 .. Z_CORNICE)
        add_wall_with_pointed_opening(
            bm_w_cre, sx, Y_W0, Y_W1, 4.95, Z_CORNICE, 1.41,
            open_half_w=0.68, open_z0=5.12, open_spring_z=5.32, open_apex_z=6.42, segs=10
        )
    # Tramos exteriores (Bays 1 & 5: x = ±4.80 .. ±8.15, ancho 3.35, centro ±6.475)
    for sign in (-1, 1):
        cx_bay = sign * 6.275
        # Panel principal con gran ventanal lanceta perforado (desde x = 4.80 hasta 7.75, semiancho 1.475)
        add_wall_with_pointed_opening(
            bm_w_cre, cx_bay, Y_W0, Y_W1, Z_PLINTH, Z_CORNICE, 1.475,
            open_half_w=0.80, open_z0=2.08, open_spring_z=5.35, open_apex_z=6.92, segs=12
        )
        # Borde esquinero exterior (de 7.75 a W_HALF = 8.15)
        x_a = sign * 7.75
        x_b = sign * W_HALF
        add_box_bounds(bm_w_cre, min(x_a, x_b), max(x_a, x_b), Y_W0, Y_W1, Z_PLINTH, Z_CORNICE)

    # Muro de respaldo del vestíbulo/nártex detrás de la fachada (cierra completamente la caja)
    add_box_bounds(bm_w_cre, -W_HALF, W_HALF, Y_W1, Y_NARTHEX_END, 0.34, Z_CORNICE - 0.10)
    # Sombra interior detrás de los vanos perforados
    add_box_bounds(bm_w_osc, -W_HALF + 0.35, W_HALF - 0.35, Y_W1 - 0.04, Y_W1 + 0.12, 0.34, 7.20)

    # ------------------------------------------------------------------
    # 3. SEIS COLUMNAS ADOSADAS SALMÓN CON CAPITELES CORINTIOS
    # ------------------------------------------------------------------
    p_cols = "Seis columnas adosadas con capiteles corintios"
    for cx in COLS_X:
        build_corinthian_column(pc, p_cols, cx, Y_FRONT - 0.14, Z_PLINTH, Z_CORNICE - 0.44, r_shaft=0.28, evidence="documented")

    # ------------------------------------------------------------------
    # 4. PORTAL CENTRAL APUNTADO Y PUERTAS DE MADERA
    # ------------------------------------------------------------------
    p_cportal = "Portal central apuntado y puertas de madera"
    bm_cp_mo = pc.get(p_cportal, "moldura", "building", "documented")
    bm_cp_cre = pc.get(p_cportal, "crema", "building", "documented")

    # Puerta monumental doble + luneto acristalado con celosía
    build_wood_door_and_fanlight(pc, p_cportal, 0.0, Y_FRONT + 0.36, 0.32, 1.26,
                                 z_transom=4.22, spring_z=4.22, apex_z=6.32,
                                 cols=2, panel_rows=4, evidence="documented")
    # Arquivoltas escalonadas crema del gran portal central
    add_pointed_arch_band(bm_cp_cre, 0.0, Y_FRONT - 0.06, Y_FRONT + 0.34, 0.32,
                          1.27, 4.22, 6.34, thickness=0.18, segs=14)
    add_pointed_arch_band(bm_cp_mo, 0.0, Y_FRONT - 0.14, Y_FRONT + 0.18, 0.32,
                          1.42, 4.22, 6.52, thickness=0.14, segs=14)
    # Gran arco ojival exterior enmarcando el medallón del portal central (photo-2)
    add_pointed_arch_band(bm_cp_mo, 0.0, Y_FRONT - 0.16, Y_FRONT + 0.04, 4.05,
                          1.62, 4.25, 8.20, thickness=0.16, segs=14)
    # Colonetas blancas flanqueando el portal central
    for side in (-1, 1):
        px = side * 1.66
        add_cyl(bm_cp_cre, px, Y_FRONT - 0.12, 0.62, 4.10, 0.12, 0.11, segs=14)
        add_box_bounds(bm_cp_mo, px - 0.17, px + 0.17, Y_FRONT - 0.28, Y_FRONT + 0.04, 4.05, 4.28, bevel=0.02)
    # Festón gótico trilobulado entre las dos arquivoltas centrales
    arch_fest = pointed_arch_points(1.52, 4.45, 6.95, segs=10)
    for k in range(1, len(arch_fest) - 1):
        fx, fz = arch_fest[k]
        add_disk_xz(bm_cp_mo, fx, fz, Y_FRONT - 0.14, Y_FRONT - 0.02, 0.11, segs=8)

    # ------------------------------------------------------------------
    # 5. PORTALES LATERALES, LUNETOS Y FRONTONCILLOS (BAYS 2 & 4)
    # ------------------------------------------------------------------
    p_sportal = "Portales laterales, lunetos y frontoncillos"
    bm_sp_mo = pc.get(p_sportal, "moldura", "building", "documented")
    bm_sp_cre = pc.get(p_sportal, "crema", "building", "documented")
    bm_sp_mad = pc.get(p_sportal, "madera", "building", "documented")
    bm_sp_vit = pc.get(p_sportal, "vitral", "building", "documented")

    for sx in BAY_INNER_X:
        # Puerta lateral doble + luneto apuntado
        build_wood_door_and_fanlight(pc, p_sportal, sx, Y_FRONT + 0.30, 0.32, 0.70,
                                     z_transom=3.12, spring_z=3.12, apex_z=4.35,
                                     cols=1, panel_rows=4, evidence="documented")
        # Arquivolta crema alrededor de la puerta lateral
        add_pointed_arch_band(bm_sp_mo, sx, Y_FRONT - 0.08, Y_FRONT + 0.28, 0.32,
                              0.71, 3.12, 4.36, thickness=0.13, segs=10)
        # Colonetas crema flanqueando la puerta lateral + frontoncillo triangular gótico
        for side in (-1, 1):
            cx_c = sx + side * 0.92
            add_cyl(bm_sp_cre, cx_c, Y_FRONT - 0.10, 0.62, 3.65, 0.095, 0.088, segs=12)
            add_box_bounds(bm_sp_mo, cx_c - 0.14, cx_c + 0.14, Y_FRONT - 0.24, Y_FRONT + 0.04, 3.62, 3.82, bevel=0.015)
        # Frontoncillo triangular moldeado con caída en punta (crop_facade_lower.jpg)
        gablet_out = [(-1.12, 4.18), (0.0, 5.02), (1.12, 4.18), (0.94, 4.02), (0.0, 4.78), (-0.94, 4.02)]
        add_prism_xz(bm_sp_mo, gablet_out, Y_FRONT - 0.20, Y_FRONT + 0.04, cx=sx)

        # Luneto apuntado superior sobre el frontoncillo (z = 5.12 .. 6.42)
        add_pointed_arch_panel(bm_sp_vit, sx, Y_FRONT + 0.24, Y_FRONT + 0.38, 5.12, 0.67, 5.32, 6.40, segs=10)
        # Montantes de madera del luneto superior
        for dx in (-0.34, 0.0, 0.34):
            zt = 6.32 - abs(dx) * 1.1
            add_box_bounds(bm_sp_mad, sx + dx - 0.025, sx + dx + 0.025, Y_FRONT + 0.18, Y_FRONT + 0.26, 5.12, zt)
        add_box_bounds(bm_sp_mad, sx - 0.62, sx + 0.62, Y_FRONT + 0.18, Y_FRONT + 0.26, 5.56, 5.62)
        # Chambrana / moldura foliada + gran arco de encuadre del tramo
        build_ornate_hood_arch(pc, p_sportal, sx, Y_FRONT, 0.68, 5.32, 6.42, evidence="documented")
        add_pointed_arch_band(bm_sp_cre, sx, Y_FRONT - 0.10, Y_FRONT + 0.03, 4.20,
                              1.18, 5.05, 7.45, thickness=0.11, segs=12)
        # Pequeña placa de monograma (JHS / M) bajo el medallón
        add_box_bounds(bm_sp_mo, sx - 0.24, sx + 0.24, Y_FRONT - 0.10, Y_FRONT + 0.02, 6.95, 7.26, bevel=0.015)

    # ------------------------------------------------------------------
    # 6. VENTANALES LANCETAS EXTERIORES Y CELOSÍAS (BAYS 1 & 5)
    # ------------------------------------------------------------------
    p_lancets = "Ventanales lancetas exteriores y celosías"
    bm_la_cre = pc.get(p_lancets, "crema", "building", "documented")
    bm_la_mo = pc.get(p_lancets, "moldura", "building", "documented")

    for sx in BAY_OUTER_X:
        # Dado / antepecho moldurado bajo el ventanal (z = 0.62 .. 2.08)
        add_box_bounds(bm_la_cre, sx - 1.04, sx + 1.04, Y_FRONT - 0.14, Y_FRONT + 0.06, Z_PLINTH, 1.92, bevel=0.015)
        add_box_bounds(bm_la_mo, sx - 1.12, sx + 1.12, Y_FRONT - 0.22, Y_FRONT + 0.08, 1.90, 2.10, bevel=0.02)
        # Panel rehundido en el dado
        add_box_bounds(bm_la_mo, sx - 0.80, sx + 0.80, Y_FRONT - 0.18, Y_FRONT - 0.11, 0.90, 1.66)
        add_box_bounds(bm_la_cre, sx - 0.72, sx + 0.72, Y_FRONT - 0.16, Y_FRONT - 0.10, 0.98, 1.58)
        # Ventanal lanceta con celosía de madera
        build_lancet_window(pc, p_lancets, sx, Y_FRONT + 0.24, 2.08, 0.79, 5.35, 6.90, rows=7, cols=2, evidence="documented")
        # Arquivolta crema + chambrana foliada + colonetas
        add_pointed_arch_band(bm_la_mo, sx, Y_FRONT - 0.08, Y_FRONT + 0.22, 2.08, 0.80, 5.35, 6.92, thickness=0.14, segs=12)
        build_ornate_hood_arch(pc, p_lancets, sx, Y_FRONT, 0.82, 5.35, 6.94, evidence="documented")
        add_pointed_arch_band(bm_la_cre, sx, Y_FRONT - 0.10, Y_FRONT + 0.03, 4.30, 1.24, 5.15, 7.62, thickness=0.11, segs=12)
        for side in (-1, 1):
            px = sx + side * 1.18
            add_cyl(bm_la_cre, px, Y_FRONT - 0.09, 0.62, 4.80, 0.08, 0.075, segs=10)
            add_box_bounds(bm_la_mo, px - 0.12, px + 0.12, Y_FRONT - 0.20, Y_FRONT + 0.03, 4.78, 4.94)

    # ------------------------------------------------------------------
    # 7. CINCO MEDALLONES CELESTES DE FACHADA (photo-2)
    # ------------------------------------------------------------------
    p_med = "Cinco medallones celestes y relieves de fachada"
    for sx in BAY_OUTER_X:
        build_blue_medallion(pc, p_med, sx, Y_FRONT, 7.98, radius=0.50, evidence="documented")
    for sx in BAY_INNER_X:
        build_blue_medallion(pc, p_med, sx, Y_FRONT, 7.98, radius=0.50, evidence="documented")
    # Medallón central (San Nicolás) dentro del arco del portal central
    build_blue_medallion(pc, p_med, 0.0, Y_FRONT, 7.56, radius=0.44, evidence="documented")

    # ------------------------------------------------------------------
    # 8. CORNISA PRINCIPAL, CRESTERÍA DE 12 BUSTOS, FRONTÓNES Y PINÁCULOS
    # ------------------------------------------------------------------
    p_corn = "Cornisa principal, crestería de bustos y pináculos"
    bm_co_sal = pc.get(p_corn, "salmon", "building", "documented")
    bm_co_osc = pc.get(p_corn, "salmon_osc", "building", "documented")
    bm_co_cre = pc.get(p_corn, "crema", "building", "documented")
    bm_co_az = pc.get(p_corn, "azul", "building", "documented")

    # Cornisa horizontal escalonada en las dos alas (interrumpida limpiamente por el hastial central)
    for sign in (-1, 1):
        xa = sign * 1.85
        xb = sign * (W_HALF + 0.36)
        x0, x1 = min(xa, xb), max(xa, xb)
        # Arquitrabe salmón + friso blanco + cornisa volada salmón
        add_box_bounds(bm_co_sal, x0, x1, Y_FRONT - 0.30, Y_NARTHEX_END + 0.15, Z_CORNICE - 0.44, Z_CORNICE - 0.28)
        add_box_bounds(bm_co_cre, x0 + 0.04, x1 - 0.04, Y_FRONT - 0.24, Y_NARTHEX_END + 0.10, Z_CORNICE - 0.28, Z_CORNICE - 0.14)
        add_box_bounds(bm_co_osc, x0 - 0.14, x1 + 0.14, Y_FRONT - 0.56, Y_NARTHEX_END + 0.26, Z_CORNICE - 0.14, Z_CORNICE, bevel=0.025)

    # Crestería de 6 arquitos apuntados con bustos por ala (3 en Bay 1 + 3 en Bay 2; total 12 bustos!)
    for sign in (-1, 1):
        # 3 arquitos sobre Bay 1 (entre C1 y C2) y 3 sobre Bay 2 (entre C2 y C3)
        wing_groups = [
            (sign * 6.275, 0.86),  # centro Bay 1, paso entre arquitos
            (sign * 3.39, 0.82),   # centro Bay 2, paso entre arquitos
        ]
        for g_cx, step in wing_groups:
            for k in (-1, 0, 1):
                ax = g_cx + k * step
                # Respaldo celeste/sombra + arco crema + borde salmón
                add_pointed_arch_panel(bm_co_az, ax, Y_FRONT - 0.02, Y_FRONT + 0.12, Z_CORNICE,
                                       step * 0.39, Z_CORNICE + 0.20, Z_CORNICE + 0.72, segs=7)
                add_pointed_arch_band(bm_co_cre, ax, Y_FRONT - 0.14, Y_FRONT + 0.14, Z_CORNICE,
                                      step * 0.38, Z_CORNICE + 0.20, Z_CORNICE + 0.71, thickness=0.11, segs=7)
                add_pointed_arch_band(bm_co_sal, ax, Y_FRONT - 0.18, Y_FRONT + 0.10, Z_CORNICE,
                                      step * 0.48, Z_CORNICE + 0.20, Z_CORNICE + 0.84, thickness=0.08, segs=7)
                build_parapet_bust(pc, p_corn, ax, Y_FRONT - 0.04, Z_CORNICE + 0.03, evidence="documented")

        # Frontón triangular secundario sobre Bay 2 y Bay 4 (crop_gable_crest.jpg)
        gx = sign * 3.39
        tri_outer = [(-1.35, Z_CORNICE + 0.62), (0.0, Z_CORNICE + 2.42), (1.35, Z_CORNICE + 0.62),
                     (1.12, Z_CORNICE + 0.48), (0.0, Z_CORNICE + 2.04), (-1.12, Z_CORNICE + 0.48)]
        add_prism_xz(bm_co_sal, tri_outer, Y_FRONT - 0.14, Y_FRONT + 0.32, cx=gx)
        tri_mid = [(-1.12, Z_CORNICE + 0.48), (0.0, Z_CORNICE + 2.04), (1.12, Z_CORNICE + 0.48),
                   (0.92, Z_CORNICE + 0.42), (0.0, Z_CORNICE + 1.78), (-0.92, Z_CORNICE + 0.42)]
        add_prism_xz(bm_co_cre, tri_mid, Y_FRONT - 0.10, Y_FRONT + 0.30, cx=gx)
        tri_inner = [(-0.92, Z_CORNICE + 0.42), (0.0, Z_CORNICE + 1.78), (0.92, Z_CORNICE + 0.42)]
        add_prism_xz(bm_co_sal, tri_inner, Y_FRONT - 0.02, Y_FRONT + 0.28, cx=gx)

    # 4 pináculos altos de fachada sobre C1, C2, C5 y C6 (photo-2)
    for cx_p in (-7.75, -4.80, 4.80, 7.75):
        build_pinnacle(pc, p_corn, cx_p, Y_FRONT - 0.04, Z_CORNICE - 0.02, total_h=2.72, half_w=0.22,
                       body_mat="salmon", trim_mat="crema", niche_mat="azul", evidence="documented")

    # ------------------------------------------------------------------
    # 9. HASTIAL CENTRAL CURVO, NICHO DE SAN NICOLÁS Y CRUZ (crop_gable_crest.jpg)
    # ------------------------------------------------------------------
    p_gable = "Hastial central curvo, nicho de San Nicolás y cruz"
    bm_ga_cre = pc.get(p_gable, "crema", "building", "documented")
    bm_ga_sal = pc.get(p_gable, "salmon", "building", "documented")
    bm_ga_mo = pc.get(p_gable, "moldura", "building", "documented")
    bm_ga_bl = pc.get(p_gable, "blanco", "building", "documented")

    # Cuerpo crema principal del hastial curvo apuntado (z = 8.45 .. 12.45)
    add_pointed_arch_panel(bm_ga_cre, 0.0, Y_FRONT, Y_FRONT + 0.85, Z_CORNICE - 0.55,
                           2.15, Z_CORNICE + 0.05, Z_CORNICE + 3.45, segs=16)
    # Gruesa moldura curva salmón coronando el hastial central
    add_pointed_arch_band(bm_ga_sal, 0.0, Y_FRONT - 0.22, Y_FRONT + 0.90, Z_CORNICE - 0.10,
                          2.08, Z_CORNICE + 0.15, Z_CORNICE + 3.42, thickness=0.34, segs=16)
    # Hombros curvos de transición donde el hastial abraza la cornisa
    for side in (-1, 1):
        add_disk_xz(bm_ga_sal, side * 2.18, Z_CORNICE + 0.18, Y_FRONT - 0.18, Y_FRONT + 0.45, 0.34, segs=12)
        add_disk_xz(bm_ga_cre, side * 2.18, Z_CORNICE + 0.18, Y_FRONT - 0.10, Y_FRONT + 0.46, 0.18, segs=12)
    # Recerco crema interior en arco apuntado alrededor de la estatua de San Nicolás
    add_pointed_arch_band(bm_ga_mo, 0.0, Y_FRONT - 0.12, Y_FRONT + 0.04, Z_CORNICE - 0.20,
                          1.15, Z_CORNICE + 0.25, Z_CORNICE + 3.05, thickness=0.11, segs=14)
    # Cartela/escudo ovalado esculpido entre el medallón central y la ménsula del santo
    add_disk_xz(bm_ga_mo, 0.0, 8.66, Y_FRONT - 0.16, Y_FRONT + 0.02, 0.34, segs=14)
    add_disk_xz(bm_ga_cre, 0.0, 8.66, Y_FRONT - 0.18, Y_FRONT - 0.12, 0.24, segs=14)

    # Estatua de San Nicolás con ménsula y dosel en el nicho central
    build_statue_san_nicolas(pc, p_gable, 0.0, Y_FRONT, Z_CORNICE + 0.50, evidence="documented")

    # Cruz blanca sobre el ápice del hastial central (z = 12.75 .. 14.00)
    z_apex = Z_CORNICE + 3.80
    add_box_bounds(bm_ga_bl, -0.08, 0.08, Y_FRONT - 0.10, Y_FRONT + 0.14, z_apex - 0.08, z_apex + 1.18, bevel=0.015)
    add_box_bounds(bm_ga_bl, -0.44, 0.44, Y_FRONT - 0.10, Y_FRONT + 0.14, z_apex + 0.72, z_apex + 0.88, bevel=0.015)

    # ------------------------------------------------------------------
    # 10. TORRES OCTOGONALES GEMELAS (IZQUIERDA CON CAMPANA, DERECHA CON CELOSÍA)
    # ------------------------------------------------------------------
    # Centro en X = ±5.72 m (alineado exactamente sobre photo-2), Y = -8.65 m (sobre el nártex)
    build_octagonal_tower(pc, "izquierda", tx=-5.72, ty=-8.65, z_base=Z_CORNICE, has_bell=True, evidence="documented")
    build_octagonal_tower(pc, "derecha", tx=5.72, ty=-8.65, z_base=Z_CORNICE, has_bell=False, evidence="documented")

    # ------------------------------------------------------------------
    # 11. COSTADOS SUR (DOCUMENTADO EN PHOTO-1) Y NORTE (INFERIDO SIMÉTRICO)
    # ------------------------------------------------------------------
    Z_SIDE_CORNICE = 7.75
    X_NAVE = 7.75  # Semiancho del cuerpo principal de la nave (ligeramente retranqueado del nártex)

    for sign, label, ev in [(-1, "Costado sur documentado de la nave", "documented"),
                            (1, "Costado norte simétrico de la nave", "inferred")]:
        bm_s_cre = pc.get(label, "crema", "building", ev)
        bm_s_sal = pc.get(label, "salmon", "building", ev)
        bm_s_osc = pc.get(label, "salmon_osc", "building", ev)
        bm_s_vit = pc.get(label, "vitral", "building", ev)
        bm_s_mad = pc.get(label, "madera", "building", ev)

        x_nar = sign * W_HALF
        x_nav = sign * X_NAVE
        # Tramo lateral del cuerpo frontal / nártex (y = Y_FRONT .. Y_NARTHEX_END, altura Z_CORNICE)
        # Pilastras salmón y gran arco apuntado ciego con medallón celeste (visible en crop_flank_tower.jpg!)
        y_mid_n = (Y_FRONT + Y_NARTHEX_END) * 0.5
        ang_side = -math.pi * 0.5 if sign < 0 else math.pi * 0.5
        # Pilastras en las esquinas del tramo lateral del nártex
        for py_p in (Y_FRONT + 0.30, Y_NARTHEX_END - 0.12):
            add_box_bounds(bm_s_sal, min(x_nar, x_nar + sign * 0.24), max(x_nar, x_nar + sign * 0.24),
                           py_p - 0.26, py_p + 0.26, 0.0, Z_CORNICE - 0.40)
        # Arco apuntado decorativo, dado inferior y medallón en el costado del nártex (crop_flank_tower.jpg)
        add_box_bounds(bm_s_cre, min(x_nar, x_nar + sign * 0.12), max(x_nar, x_nar + sign * 0.12),
                       y_mid_n - 1.15, y_mid_n + 1.15, 0.62, 1.85)
        add_pointed_arch_band(bm_s_sal, x_nar, y_mid_n - 0.14, y_mid_n + 0.04, 1.80,
                              1.05, 5.20, 6.85, thickness=0.16, segs=10, rot_z=ang_side, pivot=(x_nar, y_mid_n))
        build_blue_medallion(pc, label, x_nar, y_mid_n, 7.82, radius=0.46, rot_z=ang_side, pivot=(x_nar, y_mid_n), evidence=ev)
        # Dos pináculos en la cornisa lateral del nártex (crop_flank_tower.jpg)
        build_pinnacle(pc, label, x_nar - sign * 0.12, Y_NARTHEX_END - 0.25, Z_CORNICE - 0.02,
                       total_h=2.25, half_w=0.18, body_mat="salmon", trim_mat="crema", niche_mat="azul", evidence=ev)

        # Muro lateral largo de la nave (7 tramos rítmicos: y = Y_NARTHEX_END .. Y_REAR = 18.10 m)
        nave_len = Y_REAR - Y_NARTHEX_END
        n_bays = 7
        bay_len = nave_len / n_bays

        # Zócalo salmón continuo del costado de la nave
        add_box_bounds(bm_s_osc, min(x_nav - sign * 0.50, x_nav + sign * 0.18), max(x_nav - sign * 0.50, x_nav + sign * 0.18),
                       Y_NARTHEX_END, Y_REAR, 0.0, 0.72)
        # Cuerpo base del muro lateral de la nave (espesor 0.65 m hacia el interior)
        add_box_bounds(bm_s_cre, min(x_nav - sign * 0.65, x_nav), max(x_nav - sign * 0.65, x_nav),
                       Y_NARTHEX_END, Y_REAR, 0.72, Z_SIDE_CORNICE - 0.35)
        # Cornisa lateral salmón escalonada
        add_box_bounds(bm_s_sal, min(x_nav - sign * 0.20, x_nav + sign * 0.34), max(x_nav - sign * 0.20, x_nav + sign * 0.34),
                       Y_NARTHEX_END, Y_REAR + 0.10, Z_SIDE_CORNICE - 0.38, Z_SIDE_CORNICE, bevel=0.02)

        # 8 contrafuertes/pilastras salmón y 7 vanos apuntados laterales + crestería de cornisa
        for b in range(n_bays + 1):
            by = Y_NARTHEX_END + b * bay_len
            add_box_bounds(bm_s_sal, min(x_nav - sign * 0.04, x_nav + sign * 0.34), max(x_nav - sign * 0.04, x_nav + sign * 0.34),
                           by - 0.22, by + 0.22, 0.0, Z_SIDE_CORNICE - 0.36, bevel=0.02)
            # Pequeño pináculo/almena en el remate lateral sobre cada pilastra (photo-1!)
            add_box_bounds(bm_s_sal, min(x_nav - sign * 0.06, x_nav + sign * 0.22), max(x_nav - sign * 0.06, x_nav + sign * 0.22),
                           by - 0.14, by + 0.14, Z_SIDE_CORNICE, Z_SIDE_CORNICE + 0.58)
            add_cyl(bm_s_cre, x_nav + sign * 0.08, by, Z_SIDE_CORNICE + 0.58, Z_SIDE_CORNICE + 0.92, 0.12, 0.02, segs=4, smooth=False, phase=math.pi / 4.0)

        for b in range(n_bays):
            yc = Y_NARTHEX_END + (b + 0.5) * bay_len
            # Recerco apuntado salmón y vano oscuro rehundido en cada tramo lateral
            y_outer = x_nav + sign * 0.02
            # Usamos add_pointed_arch_panel rotado +/-90° alrededor de (x_nav, yc)
            add_pointed_arch_panel(bm_s_vit, x_nav, yc - 0.06, yc + 0.08, 1.55, 0.72, 4.35, 5.55,
                                   segs=10, rot_z=ang_side, pivot=(x_nav, yc))
            add_pointed_arch_band(bm_s_sal, x_nav, yc - 0.14, yc + 0.05, 1.55, 0.72, 4.35, 5.55,
                                  thickness=0.14, segs=10, rot_z=ang_side, pivot=(x_nav, yc))
            # Carpintería interior de madera en las ventanas laterales
            add_box_bounds(bm_s_mad, min(x_nav - sign * 0.02, x_nav + sign * 0.08), max(x_nav - sign * 0.02, x_nav + sign * 0.08),
                           yc - 0.03, yc + 0.03, 1.55, 5.45)
            for zh in (2.55, 3.45, 4.35):
                add_box_bounds(bm_s_mad, min(x_nav - sign * 0.02, x_nav + sign * 0.08), max(x_nav - sign * 0.02, x_nav + sign * 0.08),
                               yc - 0.68, yc + 0.68, zh - 0.03, zh + 0.03)
            # Crestería baja de 2 arquitos salmón sobre la cornisa lateral por tramo (photo-1)
            for dy_c in (-bay_len * 0.24, bay_len * 0.24):
                add_pointed_arch_band(bm_s_sal, x_nav, yc + dy_c - 0.10, yc + dy_c + 0.06, Z_SIDE_CORNICE,
                                      0.32, Z_SIDE_CORNICE + 0.12, Z_SIDE_CORNICE + 0.46,
                                      thickness=0.09, segs=6, rot_z=ang_side, pivot=(x_nav, yc + dy_c))

    # ------------------------------------------------------------------
    # 12. VOLUMEN DE LA NAVE, CUBIERTA DE TEJA Y TESTERO POSTERIOR INFERIDO
    # ------------------------------------------------------------------
    p_roof = "Cubierta a dos aguas y remate posterior inferido"
    bm_r_cre = pc.get(p_roof, "crema", "building", "inferred")
    bm_r_sal = pc.get(p_roof, "salmon", "building", "inferred")
    bm_r_tej = pc.get(p_roof, "teja", "building", "inferred")

    # Masa cerrada interior de la nave (entre los dos muros laterales, hasta Z_SIDE_CORNICE)
    add_box_bounds(bm_r_cre, -X_NAVE + 0.55, X_NAVE - 0.55, Y_NARTHEX_END - 0.10, Y_REAR, 0.34, Z_SIDE_CORNICE - 0.10)

    # Testero posterior neutro (evidencia: inferred — sobrio, sin inventar retablos ni ventanales no fotografiados)
    add_box_bounds(bm_r_sal, -X_NAVE - 0.14, X_NAVE + 0.14, Y_REAR - 0.25, Y_REAR + 0.16, 0.0, 0.72)
    add_box_bounds(bm_r_sal, -X_NAVE - 0.22, X_NAVE + 0.22, Y_REAR - 0.20, Y_REAR + 0.28, Z_SIDE_CORNICE - 0.38, Z_SIDE_CORNICE, bevel=0.02)
    for rx in (-X_NAVE + 0.10, -2.55, 2.55, X_NAVE - 0.10):
        add_box_bounds(bm_r_sal, rx - 0.24, rx + 0.24, Y_REAR - 0.10, Y_REAR + 0.24, 0.0, Z_SIDE_CORNICE - 0.36)

    # Cubierta a dos aguas de teja sobre la nave (mantiene altura debajo del hastial frontal para no alterar photo-2!)
    # Altura: alero en z = 7.55 hasta cumbrera en z = 10.10 (discreta detrás de la crestería y el hastial frontal!)
    Z_EAVE = Z_SIDE_CORNICE - 0.20
    Z_RIDGE = 10.10
    # Tímpano posterior crema cerrando el techo
    add_prism_xz(bm_r_cre, [(-X_NAVE + 0.05, Z_EAVE - 0.10), (X_NAVE - 0.05, Z_EAVE - 0.10), (0.0, Z_RIDGE - 0.16)],
                 Y_REAR - 0.55, Y_REAR)
    # Tímpano frontal de cierre detrás del nártex
    add_prism_xz(bm_r_cre, [(-X_NAVE + 0.05, Z_EAVE - 0.10), (X_NAVE - 0.05, Z_EAVE - 0.10), (0.0, Z_RIDGE - 0.16)],
                 Y_NARTHEX_END - 0.10, Y_NARTHEX_END + 0.35)
    # Faldones de cubierta de teja (con grosor real de 0.22 m)
    roof_shell = [
        (-X_NAVE - 0.32, Z_EAVE),
        (0.0, Z_RIDGE),
        (X_NAVE + 0.32, Z_EAVE),
        (X_NAVE + 0.20, Z_EAVE - 0.20),
        (0.0, Z_RIDGE - 0.26),
        (-X_NAVE - 0.20, Z_EAVE - 0.20),
    ]
    add_prism_xz(bm_r_tej, roof_shell, Y_NARTHEX_END - 0.12, Y_REAR + 0.28)
    # Tramo delantero de cubierta de teja entre las dos torres (enlaza la nave con el respaldo del hastial)
    x_mid_roof = 4.05
    z_mid_roof = Z_RIDGE - (Z_RIDGE - Z_EAVE) * (x_mid_roof / (X_NAVE + 0.32))
    front_roof_shell = [
        (-x_mid_roof, z_mid_roof),
        (0.0, Z_RIDGE),
        (x_mid_roof, z_mid_roof),
        (x_mid_roof, z_mid_roof - 0.24),
        (0.0, Z_RIDGE - 0.26),
        (-x_mid_roof, z_mid_roof - 0.24),
    ]
    add_prism_xz(bm_r_tej, front_roof_shell, Y_FRONT + 0.78, Y_NARTHEX_END + 0.05)
    add_prism_xz(bm_r_cre, [(-x_mid_roof + 0.06, Z_CORNICE - 0.15), (x_mid_roof - 0.06, Z_CORNICE - 0.15), (0.0, Z_RIDGE - 0.14)],
                 Y_FRONT + 0.80, Y_NARTHEX_END + 0.05)
    # Cumbrera y nervaduras discretas de hiladas de teja
    add_box_bounds(bm_r_sal, -0.22, 0.22, Y_FRONT + 0.78, Y_REAR + 0.30, Z_RIDGE - 0.08, Z_RIDGE + 0.14, bevel=0.03)
    for k in range(1, 7):
        t = k / 7.0
        for side in (-1, 1):
            rx = side * (X_NAVE + 0.20) * t
            rz = Z_RIDGE - (Z_RIDGE - Z_EAVE) * t
            y_start = Y_FRONT + 0.80 if abs(rx) < x_mid_roof - 0.15 else Y_NARTHEX_END - 0.10
            add_box_bounds(bm_r_sal, rx - 0.06, rx + 0.06, y_start, Y_REAR + 0.24, rz - 0.04, rz + 0.05)

    # ------------------------------------------------------------------
    # 13. ATRIO Y PLAZA DE SAN NICOLÁS (role="context")
    # ------------------------------------------------------------------
    p_plaza = "Atrio y plaza de San Nicolás"
    bm_pz = pc.get(p_plaza, "plaza", "context", "documented")
    bm_pz_b = pc.get(p_plaza, "escalinata", "context", "documented")

    # Explanada sobria de contexto con borde perimetral (apoyada exactamente en Z = 0)
    add_box_bounds(bm_pz, -11.8, 11.8, Y_FRONT - 4.8, Y_REAR + 2.4, 0.0, 0.06)
    # Borde claro del atrio delantero (como la línea de bordillo visible en photo-2)
    add_box_bounds(bm_pz_b, -11.8, 11.8, Y_FRONT - 4.85, Y_FRONT - 4.55, 0.0, 0.085)

    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB (Y .BLEND OPCIONAL)
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit("Uso: blender -b --factory-startup --python iglesia-san-nicolas.py -- <salida.glb> [--save-blend <ruta.blend>]")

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

    # Crear materiales PBR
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

    pc = build_san_nicolas()
    objs = pc.build_objects(scene, materials)

    # Verificar apoyo exacto en Z = 0
    min_z = min(v.co.z for o in objs for v in o.data.vertices)
    if abs(min_z) > 1e-4:
        for o in objs:
            for v in o.data.vertices:
                v.co.z -= min_z
            o.data.update()

    # Estadísticas rápidas y aplicación de texturas PBR CC0 + UVs métricos
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from pbr_lib import upgrade_objects_to_pbr
    upgrade_objects_to_pbr(objs)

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
