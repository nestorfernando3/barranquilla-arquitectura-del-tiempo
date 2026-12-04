"""
Generador Blender (bpy + bmesh) del Palacio de Bellas Artes (Facultad de Bellas
Artes — Universidad del Atlántico, Barrio El Prado, Barranquilla) para
Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons):
- photo-1.jpg: Jdvillalobos (2025-07-13, CC BY-SA 4.0) — elevación frontal
  restaurada desde el jardín: dos plantas simétricas en estuco marfil-crema con
  molduras y recercos amarillo ocre, escalinata de cinco peldaños de mármol
  claro, pórtico central de cuatro pares de columnas clásicas pareadas (8 en
  total), tres portones centrales y dos laterales de madera tallada en
  cuarterones con montantes enrejados, entablamento «FACULTAD DE BELLAS ARTES»
  con festones laterales, balcón superior con balaustrada clásica continua,
  cinco ventanales altos en arco rebajado con carpintería de madera reticular,
  friso monumental «UNIVERSIDAD del ATLANTICO», cornisa escalonada ocre y
  cubierta inclinada de teja española roja; sendero central adoquinado y jardín.
- photo-2.jpg: José David Villalobos (2007, CC BY 3.0) — vista oblicua desde los
  jardines: alas laterales de grandes arcos de medio punto de doble altura
  (3 arcos por ala + retornos laterales) formando loggias profundas con
  balaustradas superiores, ventanales altos arqueados, medallones ovales en el
  friso sobre cada arco y cubierta continua de teja a cuatro aguas con limatesas
  y remates de cumbrera.

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Fachada principal mirando hacia Blender -Y -> glTF +Z (frontAxis="+z").
- Base del edificio y jardín de contexto apoyados exactamente en Z = 0.
- Cada objeto de malla lleva exactamente un material PBR, transformación
  identidad, nombre semántico "bellas-artes · <parte>" y extras {role, evidence}.
- Las zonas no fotografiadas (fachada posterior y tramos traseros de costados)
  se resuelven de forma sobria, limpia y neutra con evidence="inferred".

Uso:
  blender -b --factory-startup --python bellas-artes.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector

SLUG = "bellas-artes"
DISPLAY_NAME = "Palacio de Bellas Artes"

# ==============================================================================
# PALETA PBR (sRGB -> lineal; compensa el factor ~0.91 de los mapas diff CC0)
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
    "estuco_crema":  ("#f7f0de", 0.84, 0.02),  # estuco marfil-crema cálido de muros principales
    "estuco_blanco": ("#fcfaf2", 0.78, 0.03),  # marfil luminoso: fustes, balaustres, alero, medallones
    "ocre_moldura":  ("#dab056", 0.80, 0.03),  # amarillo ocre patrimonial: recercos, arcos, capiteles, cornisa
    "ocre_oscuro":   ("#be8f3e", 0.84, 0.03),  # ocre tostado: paneles de dintel, zócalo moldurado, sombras
    "muro_inferido": ("#eae2cd", 0.88, 0.02),  # crema neutro armonioso para zaga y flancos traseros inferidos
    "piedra_marmol": ("#e9e7e0", 0.72, 0.04),  # mármol / piedra clara de la escalinata central de acceso
    "piedra_zocalo": ("#d5cfc2", 0.86, 0.02),  # basamento perimetral y bordillos de jardín
    "madera":        ("#6d4329", 0.62, 0.04),  # madera caoba/cedro de portones tallados y ventanales
    "madera_osc":    ("#452917", 0.70, 0.03),  # fondo oscuro de puertas y derrames de carpintería
    "vidrio":        ("#1c2732", 0.16, 0.16),  # acristalamiento oscuro reflectante (sin textura de estuco)
    "bronce_osc":    ("#332d27", 0.42, 0.62),  # letras en relieve, rejas de montante y herrajes
    "teja":          ("#e8a298", 0.86, 0.02),  # teja española de barro (multiplicada por terracotta_diff)
    "teja_cumbrera": ("#cc8176", 0.88, 0.02),  # cumbreras, limatesas y remates de cubierta
    "sendero":       ("#d6cebc", 0.90, 0.02),  # sendero adoquinado axial y paseo delantero (contexto)
    "jardin":        ("#627c4c", 0.94, 0.01),  # prado frontal del jardín (contexto)
}

PALETTE_SPEC = {
    "mat-estuco_crema":  ("stucco", 0.34),
    "mat-estuco_blanco": ("stucco", 0.24),
    "mat-ocre_moldura":  ("stucco", 0.30),
    "mat-ocre_oscuro":   ("stucco", 0.34),
    "mat-muro_inferido": ("stucco", 0.32),
    "mat-piedra_marmol": ("stone", 0.32),
    "mat-piedra_zocalo": ("stone", 0.44),
    "mat-madera":        ("wood", 0.46),
    "mat-madera_osc":    ("wood", 0.38),
    "mat-vidrio":        (None, 0.0),
    "mat-bronce_osc":    ("metal", 0.28),
    "mat-teja":          ("terracotta", 0.72),
    "mat-teja_cumbrera": ("terracotta", 0.64),
    "mat-sendero":       ("paving", 0.50),
    "mat-jardin":        ("stucco", 0.20),
}

MAT_LABELS = {
    "estuco_crema":  "estuco crema",
    "estuco_blanco": "marfil blanco",
    "ocre_moldura":  "moldura ocre",
    "ocre_oscuro":   "relieve ocre",
    "muro_inferido": "paramento neutro",
    "piedra_marmol": "mármol acceso",
    "piedra_zocalo": "basamento piedra",
    "madera":        "carpintería madera",
    "madera_osc":    "marco madera",
    "vidrio":        "vidrio oscuro",
    "bronce_osc":    "inscripción y herrajes",
    "teja":          "teja española",
    "teja_cumbrera": "limatesas y cumbrera",
    "sendero":       "sendero adoquinado",
    "jardin":        "prado jardín",
}


# ==============================================================================
# UTILIDADES BMESH PARA GEOMETRÍA ARQUITECTÓNICA LIMPIA (0 FLIPPED, 0 DEGEN)
# ==============================================================================

class PartCollector:
    """Agrupa bmeshes por (nombre_semántico, material, role, evidence).
    Al exportar, cada grupo produce un único objeto Blender de un solo material
    con transformación identidad y normales verificadas hacia afuera.
    """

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

        objs = []
        for (part_name, mat_key, role, evidence), bm in self.buckets.items():
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')

            bad_faces = [f for f in bm.faces if not f.is_valid or f.calc_area() < 1e-7]
            if bad_faces:
                bmesh.ops.delete(bm, geom=bad_faces, context='FACES')
            orphan_verts = [v for v in bm.verts if len(v.link_faces) == 0]
            if orphan_verts:
                bmesh.ops.delete(bm, geom=orphan_verts, context='VERTS')

            if len(bm.faces) == 0:
                bm.free()
                continue

            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

            suffix = f" ({MAT_LABELS.get(mat_key, mat_key)})" if part_mat_counts[part_name] > 1 else ""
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
    """Copia geometría de src a dst (vmap por objeto BMVert) y libera src."""
    bmesh.ops.recalc_face_normals(src, faces=src.faces)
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


def add_box(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, bevel=0.0, pivot=None):
    """Caja cerrada centrada en (cx, cy, cz) con tamaño (sx, sy, sz)."""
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
    bmesh.ops.translate(tmp, vec=(cx, cy, cz), verts=tmp.verts)
    if abs(rot_z) > 1e-7:
        px, py = (cx, cy) if pivot is None else pivot
        bmesh.ops.rotate(tmp, cent=(px, py, cz), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    _merge_bmesh(bm, tmp, smooth=False)


def add_box_bounds(bm, x0, x1, y0, y1, z0, z1, bevel=0.0, rot_z=0.0, pivot=None):
    if abs(x1 - x0) <= 1e-5 or abs(y1 - y0) <= 1e-5 or abs(z1 - z0) <= 1e-5:
        return
    add_box(bm, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5,
            abs(x1 - x0), abs(y1 - y0), abs(z1 - z0),
            rot_z=rot_z, bevel=bevel, pivot=pivot)


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=18, smooth=True, phase=0.0):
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
            rings.append([
                tmp.verts.new((cx + r * math.cos(phase + 2.0 * math.pi * i / segs),
                               cy + r * math.sin(phase + 2.0 * math.pi * i / segs), z))
                for i in range(segs)
            ])
        else:
            rings.append([tmp.verts.new((cx, cy, z))])

    b_ring, t_ring = rings
    if len(b_ring) == segs and len(t_ring) == segs:
        for i in range(segs):
            ni = (i + 1) % segs
            f = tmp.faces.new((b_ring[i], b_ring[ni], t_ring[ni], t_ring[i]))
            f.smooth = smooth
        tmp.faces.new(list(reversed(b_ring))).smooth = False
        tmp.faces.new(t_ring).smooth = False
    elif len(b_ring) == segs and len(t_ring) == 1:
        apex = t_ring[0]
        for i in range(segs):
            ni = (i + 1) % segs
            f = tmp.faces.new((b_ring[i], b_ring[ni], apex))
            f.smooth = smooth
        tmp.faces.new(list(reversed(b_ring))).smooth = False
    elif len(b_ring) == 1 and len(t_ring) == segs:
        apex = b_ring[0]
        for i in range(segs):
            ni = (i + 1) % segs
            f = tmp.faces.new((apex, t_ring[ni], t_ring[i]))
            f.smooth = smooth
        tmp.faces.new(t_ring).smooth = False
    _merge_bmesh(bm, tmp)


def add_lathe(bm, cx, cy, profile_rz, segs=18, smooth=True, phase=0.0):
    """Sólido de revolución cerrado a partir de lista (r, z) ordenada de abajo a arriba."""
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

    if len(rings[0]) == segs:
        tmp.faces.new(list(reversed(rings[0]))).smooth = False
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        # Si es un escalón horizontal casi plano, mantenerlo flat para evitar normales invertidas
        dz = abs(profile_rz[k + 1][1] - profile_rz[k][1])
        dr = abs(profile_rz[k + 1][0] - profile_rz[k][0])
        is_sm = smooth and (dz > dr * 0.25)
        if len(r0) == segs and len(r1) == segs:
            for i in range(segs):
                ni = (i + 1) % segs
                f = tmp.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
                f.smooth = is_sm
        elif len(r0) == 1 and len(r1) == segs:
            for i in range(segs):
                ni = (i + 1) % segs
                f = tmp.faces.new((r0[0], r1[ni], r1[i]))
                f.smooth = is_sm
        elif len(r0) == segs and len(r1) == 1:
            for i in range(segs):
                ni = (i + 1) % segs
                f = tmp.faces.new((r0[i], r0[ni], r1[0]))
                f.smooth = is_sm
    if len(rings[-1]) == segs:
        tmp.faces.new(rings[-1]).smooth = False
    _merge_bmesh(bm, tmp)


def add_prism_xz(bm, pts_xz, y0, y1, cx=0.0, cz=0.0, rot_z=0.0, pivot=(0.0, 0.0), smooth_sides=False):
    """Extruye un polígono 2D (x, z) en el plano XZ a lo largo de Y de y0 a y1."""
    if len(pts_xz) < 3 or abs(y1 - y0) <= 1e-5:
        return
    if y0 > y1:
        y0, y1 = y1, y0
    area = 0.0
    n = len(pts_xz)
    for i in range(n):
        xa, za = pts_xz[i]
        xb, zb = pts_xz[(i + 1) % n]
        area += xa * zb - xb * za
    if abs(area) < 1e-8:
        return
    pts = list(pts_xz) if area > 0 else list(reversed(pts_xz))

    tmp = bmesh.new()
    front = [tmp.verts.new((cx + x, y0, cz + z)) for x, z in pts]
    back = [tmp.verts.new((cx + x, y1, cz + z)) for x, z in pts]
    tmp.faces.new(front).smooth = False
    tmp.faces.new(list(reversed(back))).smooth = False
    for i in range(n):
        ni = (i + 1) % n
        tmp.faces.new((front[ni], front[i], back[i], back[ni])).smooth = smooth_sides

    if abs(rot_z) > 1e-7:
        px, py = pivot
        bmesh.ops.rotate(tmp, cent=(px, py, 0.0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    _merge_bmesh(bm, tmp)


def add_beam_3d(bm, p0, p1, radius, segs=8, smooth=True):
    """Cilindro/viga cerrada de radio `radius` orientada entre dos puntos 3D p0 y p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    L = d.length
    if L <= 1e-5 or radius <= 1e-5:
        return
    z_axis = d.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(z_axis.z) < 0.95 else Vector((1.0, 0.0, 0.0))
    x_axis = ref.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()

    tmp = bmesh.new()
    r0, r1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        off = (x_axis * math.cos(a) + y_axis * math.sin(a)) * radius
        r0.append(tmp.verts.new(v0 + off))
        r1.append(tmp.verts.new(v1 + off))
    for i in range(segs):
        ni = (i + 1) % segs
        f = tmp.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
        f.smooth = smooth
    tmp.faces.new(list(reversed(r0))).smooth = False
    tmp.faces.new(r1).smooth = False
    _merge_bmesh(bm, tmp)


# ==============================================================================
# ARCOS (MEDIO PUNTO Y REBAJADOS) Y VANOS PERFORADOS REALES
# ==============================================================================

def round_arch_points(half_w, spring_z, segs=14):
    """Arco de medio punto de (-half_w, spring_z) a (+half_w, spring_z)."""
    pts = []
    for i in range(segs + 1):
        a = math.pi * (1.0 - i / segs)
        pts.append((half_w * math.cos(a), spring_z + half_w * math.sin(a)))
    return pts


def segmental_arch_points(half_w, spring_z, rise, segs=12):
    """Arco rebajado circular auténtico pasando por (-half_w, spring_z), (0, spring_z+rise), (+half_w, spring_z)."""
    R = (half_w * half_w + rise * rise) / (2.0 * rise)
    zc = spring_z + rise - R
    theta = math.asin(min(0.9999, half_w / R))
    pts = []
    for i in range(segs + 1):
        t = i / segs
        a = math.pi * 0.5 + theta * (1.0 - 2.0 * t)
        pts.append((R * math.cos(a), zc + R * math.sin(a)))
    return pts


def arch_z_at_x(arch_pts, dx):
    """Interpola la altura Z de un arco en una abscisa local dx."""
    for i in range(len(arch_pts) - 1):
        x0, z0 = arch_pts[i]
        x1, z1 = arch_pts[i + 1]
        if (x0 <= dx <= x1) or (x1 <= dx <= x0):
            if abs(x1 - x0) < 1e-6:
                return max(z0, z1)
            t = (dx - x0) / (x1 - x0)
            return z0 + t * (z1 - z0)
    return arch_pts[0][1]


def add_wall_with_arch_opening(bm, cx, y0, y1, z0, z1, wall_half_w,
                               open_half_w, open_z0, spring_z, arch_pts,
                               rot_z=0.0, pivot=(0.0, 0.0)):
    """Muro sólido con vano arqueado REAL perforado de y0 a y1 (sin booleanas)."""
    if y0 > y1:
        y0, y1 = y1, y0
    # 1. Antepecho inferior (si open_z0 > z0)
    if open_z0 > z0 + 1e-4:
        pts_bot = [(-wall_half_w, z0), (wall_half_w, z0),
                   (wall_half_w, open_z0), (-wall_half_w, open_z0)]
        add_prism_xz(bm, pts_bot, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot)

    # 2. Jambas laterales desde open_z0 hasta spring_z
    if spring_z > open_z0 + 1e-4:
        pts_l = [(-wall_half_w, open_z0), (-open_half_w, open_z0),
                 (-open_half_w, spring_z), (-wall_half_w, spring_z)]
        pts_r = [(open_half_w, open_z0), (wall_half_w, open_z0),
                 (wall_half_w, spring_z), (open_half_w, spring_z)]
        add_prism_xz(bm, pts_l, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot)
        add_prism_xz(bm, pts_r, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot)

    # 3. Enjutas izquierda y derecha sobre la curva del arco hasta z1
    mid = len(arch_pts) // 2
    arch_left = arch_pts[:mid + 1]
    arch_right = arch_pts[mid:]
    spandrel_l = [(-wall_half_w, spring_z)] + arch_left + [(0.0, z1), (-wall_half_w, z1)]
    spandrel_r = [(0.0, z1)] + arch_right + [(wall_half_w, spring_z), (wall_half_w, z1)]
    add_prism_xz(bm, spandrel_l, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot, smooth_sides=False)
    add_prism_xz(bm, spandrel_r, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot, smooth_sides=False)


def add_arch_band(bm, cx, y0, y1, z_bot, inner_pts, outer_pts,
                  rot_z=0.0, pivot=(0.0, 0.0)):
    """Arquivolta y jambas continuas (banda cerrada de marco arqueado sin tapar el hueco)."""
    if y0 > y1:
        y0, y1 = y1, y0
    in_loop = [(inner_pts[0][0], z_bot)] + list(inner_pts) + [(inner_pts[-1][0], z_bot)]
    out_loop = [(outer_pts[0][0], z_bot)] + list(outer_pts) + [(outer_pts[-1][0], z_bot)]

    tmp = bmesh.new()
    n = len(in_loop)
    fi = [tmp.verts.new((cx + x, y0, z)) for x, z in in_loop]
    fo = [tmp.verts.new((cx + x, y0, z)) for x, z in out_loop]
    bi = [tmp.verts.new((cx + x, y1, z)) for x, z in in_loop]
    bo = [tmp.verts.new((cx + x, y1, z)) for x, z in out_loop]

    for i in range(n - 1):
        # Ignorar segmentos de longitud nula (por ejemplo si spring_z == z_bot)
        if (fi[i + 1].co - fi[i].co).length < 1e-5 and (fo[i + 1].co - fo[i].co).length < 1e-5:
            continue
        tmp.faces.new((fo[i], fi[i], fi[i + 1], fo[i + 1])).smooth = False
        tmp.faces.new((bi[i], bo[i], bo[i + 1], bi[i + 1])).smooth = False
        tmp.faces.new((fi[i], bi[i], bi[i + 1], fi[i + 1])).smooth = False
        tmp.faces.new((bo[i], fo[i], fo[i + 1], bo[i + 1])).smooth = False

    # Tapas inferiores de las jambas
    tmp.faces.new((fo[0], bo[0], bi[0], fi[0])).smooth = False
    tmp.faces.new((fi[-1], bi[-1], bo[-1], fo[-1])).smooth = False

    if abs(rot_z) > 1e-7:
        px, py = pivot
        bmesh.ops.rotate(tmp, cent=(px, py, 0.0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    _merge_bmesh(bm, tmp)


def add_arch_panel(bm, cx, y0, y1, z_bot, arch_pts, rot_z=0.0, pivot=(0.0, 0.0)):
    """Panel macizo (vidrio o fondo) con base recta en z_bot y coronamiento arqueado."""
    pts = [(arch_pts[0][0], z_bot)] + list(arch_pts) + [(arch_pts[-1][0], z_bot)]
    add_prism_xz(bm, pts, y0, y1, cx=cx, rot_z=rot_z, pivot=pivot, smooth_sides=False)


def add_oval_ring_xz(bm, cx, cz, y0, y1, rx_in, rz_in, rx_out, rz_out,
                     segs=18, rot_z=0.0, pivot=(0.0, 0.0)):
    """Anillo ovalado en XZ extruido de y0 a y1 (medallones del friso superior)."""
    if y0 > y1:
        y0, y1 = y1, y0
    tmp = bmesh.new()
    fi, fo, bi, bo = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        fi.append(tmp.verts.new((cx + rx_in * ca, y0, cz + rz_in * sa)))
        fo.append(tmp.verts.new((cx + rx_out * ca, y0, cz + rz_out * sa)))
        bi.append(tmp.verts.new((cx + rx_in * ca, y1, cz + rz_in * sa)))
        bo.append(tmp.verts.new((cx + rx_out * ca, y1, cz + rz_out * sa)))
    for i in range(segs):
        ni = (i + 1) % segs
        tmp.faces.new((fo[i], fo[ni], fi[ni], fi[i])).smooth = False
        tmp.faces.new((bi[i], bi[ni], bo[ni], bo[i])).smooth = False
        tmp.faces.new((fo[ni], bo[ni], bo[i], fo[i])).smooth = False
        tmp.faces.new((fi[i], bi[i], bi[ni], fi[ni])).smooth = False
    if abs(rot_z) > 1e-7:
        px, py = pivot
        bmesh.ops.rotate(tmp, cent=(px, py, 0.0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    _merge_bmesh(bm, tmp)


def add_oval_disk_xz(bm, cx, cz, y0, y1, rx, rz, segs=18, rot_z=0.0, pivot=(0.0, 0.0)):
    pts = [(rx * math.cos(2.0 * math.pi * i / segs), rz * math.sin(2.0 * math.pi * i / segs))
           for i in range(segs)]
    add_prism_xz(bm, pts, y0, y1, cx=cx, cz=cz, rot_z=rot_z, pivot=pivot, smooth_sides=False)


# ==============================================================================
# TIPOGRAFÍA ARQUITECTÓNICA EN RELIEVE 3D (INSCRIPCIONES DE FACHADA)
# ==============================================================================

# Segmentos normalizados [(x0, z0, x1, z1), ...] en caja unitaria x in [0, 1], z in [0, 1]
GLYPHS = {
    "A": [(0.08, 0.0, 0.50, 1.0), (0.92, 0.0, 0.50, 1.0), (0.24, 0.36, 0.76, 0.36)],
    "B": [(0.12, 0.0, 0.12, 1.0), (0.12, 1.0, 0.72, 1.0), (0.72, 1.0, 0.85, 0.85),
          (0.85, 0.85, 0.85, 0.62), (0.85, 0.62, 0.70, 0.52), (0.12, 0.52, 0.74, 0.52),
          (0.74, 0.52, 0.88, 0.40), (0.88, 0.40, 0.88, 0.14), (0.88, 0.14, 0.72, 0.0),
          (0.12, 0.0, 0.72, 0.0)],
    "C": [(0.86, 0.84, 0.68, 1.0), (0.68, 1.0, 0.32, 1.0), (0.32, 1.0, 0.14, 0.80),
          (0.14, 0.80, 0.14, 0.20), (0.14, 0.20, 0.32, 0.0), (0.32, 0.0, 0.68, 0.0),
          (0.68, 0.0, 0.86, 0.16)],
    "D": [(0.14, 0.0, 0.14, 1.0), (0.14, 1.0, 0.64, 1.0), (0.64, 1.0, 0.86, 0.76),
          (0.86, 0.76, 0.86, 0.24), (0.86, 0.24, 0.64, 0.0), (0.14, 0.0, 0.64, 0.0)],
    "E": [(0.14, 0.0, 0.14, 1.0), (0.14, 1.0, 0.86, 1.0), (0.14, 0.52, 0.74, 0.52),
          (0.14, 0.0, 0.86, 0.0)],
    "F": [(0.16, 0.0, 0.16, 1.0), (0.16, 1.0, 0.86, 1.0), (0.16, 0.52, 0.74, 0.52)],
    "I": [(0.50, 0.0, 0.50, 1.0), (0.28, 1.0, 0.72, 1.0), (0.28, 0.0, 0.72, 0.0)],
    "L": [(0.18, 0.0, 0.18, 1.0), (0.18, 0.0, 0.84, 0.0)],
    "N": [(0.14, 0.0, 0.14, 1.0), (0.14, 1.0, 0.86, 0.0), (0.86, 0.0, 0.86, 1.0)],
    "O": [(0.30, 1.0, 0.70, 1.0), (0.70, 1.0, 0.88, 0.76), (0.88, 0.76, 0.88, 0.24),
          (0.88, 0.24, 0.70, 0.0), (0.70, 0.0, 0.30, 0.0), (0.30, 0.0, 0.12, 0.24),
          (0.12, 0.24, 0.12, 0.76), (0.12, 0.76, 0.30, 1.0)],
    "R": [(0.14, 0.0, 0.14, 1.0), (0.14, 1.0, 0.72, 1.0), (0.72, 1.0, 0.86, 0.84),
          (0.86, 0.84, 0.86, 0.62), (0.86, 0.62, 0.70, 0.48), (0.14, 0.48, 0.70, 0.48),
          (0.54, 0.48, 0.88, 0.0)],
    "S": [(0.84, 0.84, 0.68, 1.0), (0.68, 1.0, 0.30, 1.0), (0.30, 1.0, 0.14, 0.84),
          (0.14, 0.84, 0.14, 0.64), (0.14, 0.64, 0.32, 0.52), (0.32, 0.52, 0.68, 0.46),
          (0.68, 0.46, 0.86, 0.34), (0.86, 0.34, 0.86, 0.14), (0.86, 0.14, 0.68, 0.0),
          (0.68, 0.0, 0.28, 0.0), (0.28, 0.0, 0.14, 0.16)],
    "T": [(0.10, 1.0, 0.90, 1.0), (0.50, 0.0, 0.50, 1.0)],
    "U": [(0.14, 1.0, 0.14, 0.22), (0.14, 0.22, 0.32, 0.0), (0.32, 0.0, 0.68, 0.0),
          (0.68, 0.0, 0.86, 0.22), (0.86, 0.22, 0.86, 1.0)],
    "V": [(0.10, 1.0, 0.50, 0.0), (0.90, 1.0, 0.50, 0.0)],
    "d": [(0.82, 0.0, 0.82, 1.0), (0.82, 0.54, 0.28, 0.54), (0.28, 0.54, 0.16, 0.40),
          (0.16, 0.40, 0.16, 0.14), (0.16, 0.14, 0.28, 0.0), (0.28, 0.0, 0.82, 0.0)],
    "e": [(0.16, 0.28, 0.82, 0.28), (0.82, 0.28, 0.82, 0.46), (0.82, 0.46, 0.66, 0.56),
          (0.66, 0.56, 0.32, 0.56), (0.32, 0.56, 0.16, 0.42), (0.16, 0.42, 0.16, 0.12),
          (0.16, 0.12, 0.34, 0.0), (0.34, 0.0, 0.78, 0.0)],
    "l": [(0.50, 0.0, 0.50, 1.0)],
}


def add_relief_text(bm, text, cx, y_face, z_bot, char_h, char_w, spacing, stroke_w, depth=0.045):
    """Construye inscripción arquitectónica en relieve 3D centrada en cx sobre la fachada -Y."""
    # Calcular ancho total
    widths = []
    for ch in text:
        if ch == " ":
            widths.append(char_w * 0.55)
        elif ch in ("I", "l"):
            widths.append(char_w * 0.42)
        elif ch in ("d", "e"):
            widths.append(char_w * 0.78)
        else:
            widths.append(char_w)
    total_w = sum(widths) + spacing * max(0, len(text) - 1)
    x_cur = cx - total_w * 0.5
    half_sw = stroke_w * 0.5

    for idx, ch in enumerate(text):
        w = widths[idx]
        segs = GLYPHS.get(ch)
        if segs:
            for (x0, z0, x1, z1) in segs:
                px0, pz0 = x_cur + x0 * w, z_bot + z0 * char_h
                px1, pz1 = x_cur + x1 * w, z_bot + z1 * char_h
                dx, dz = px1 - px0, pz1 - pz0
                L = math.hypot(dx, dz)
                if L < 1e-5:
                    continue
                ux, uz = dx / L, dz / L
                nx, nz = -uz * half_sw, ux * half_sw
                # Extender ligeramente los extremos para uniones limpias
                ex, ez = ux * half_sw * 0.55, uz * half_sw * 0.55
                pts = [
                    (px0 - ex - nx, pz0 - ez - nz),
                    (px1 + ex - nx, pz1 + ez - nz),
                    (px1 + ex + nx, pz1 + ez + nz),
                    (px0 - ex + nx, pz0 - ez + nz),
                ]
                add_prism_xz(bm, pts, y_face - depth, y_face + 0.015)
        x_cur += w + spacing


# ==============================================================================
# COMPONENTES ARQUITECTÓNICOS CLÁSICOS DE PALACIO DE BELLAS ARTES
# ==============================================================================

def add_classical_baluster(bm, cx, cy, z0, z1, r_max=0.056, segs=6):
    """Balaustre torneado clásico en ánfora con zócalo y ábaco cuadrados."""
    h = z1 - z0
    if h <= 0.15:
        return
    hb = h * 0.11
    add_box_bounds(bm, cx - r_max * 1.04, cx + r_max * 1.04,
                   cy - r_max * 1.04, cy + r_max * 1.04, z0, z0 + hb)
    add_box_bounds(bm, cx - r_max * 1.04, cx + r_max * 1.04,
                   cy - r_max * 1.04, cy + r_max * 1.04, z1 - hb, z1)
    zb = z0 + hb
    zt = z1 - hb
    hm = zt - zb
    prof = [
        (r_max * 0.76, zb),
        (r_max * 0.52, zb + hm * 0.16),
        (r_max * 1.00, zb + hm * 0.42),
        (r_max * 0.46, zb + hm * 0.76),
        (r_max * 0.74, zt),
    ]
    add_lathe(bm, cx, cy, prof, segs=segs, smooth=True)


def build_balustrade_run(bm_bal, bm_rail, x0, x1, y_center, z0, z1, n_balusters,
                         rail_depth=0.22, rot_z=0.0, pivot=(0.0, 0.0)):
    """Tramo de balaustrada clásica completa: solera inferior, balaustres torneados y pasamanos."""
    r_h_bot = 0.11
    r_h_top = 0.12
    # Solera inferior y pasamanos superior moldurado
    add_box_bounds(bm_rail, x0, x1, y_center - rail_depth * 0.52, y_center + rail_depth * 0.52,
                   z0, z0 + r_h_bot, rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_rail, x0 - 0.02, x1 + 0.02, y_center - rail_depth * 0.62, y_center + rail_depth * 0.62,
                   z1 - r_h_top, z1, rot_z=rot_z, pivot=pivot)
    span = x1 - x0
    step = span / max(1, n_balusters)
    for i in range(n_balusters):
        bx = x0 + (i + 0.5) * step
        if abs(rot_z) > 1e-7:
            px, py = pivot
            ca, sa = math.cos(rot_z), math.sin(rot_z)
            dx, dy = bx - px, y_center - py
            rx = px + dx * ca - dy * sa
            ry = py + dx * sa + dy * ca
            add_classical_baluster(bm_bal, rx, ry, z0 + r_h_bot, z1 - r_h_top, r_max=0.054, segs=6)
        else:
            add_classical_baluster(bm_bal, bx, y_center, z0 + r_h_bot, z1 - r_h_top, r_max=0.054, segs=6)


def build_twin_column_pair(pc, part_name, cx_pair, cy, z_deck, z_entab, y_wall, evidence="documented"):
    """Par de columnas clásicas toscanas/dóricas pareadas (photo-1):
    plinto compartido ocre, basas torneadas ocre, fustes blancos con éntasis,
    capiteles moldurados ocre con ábaco común y pilastra adosada en el muro posterior.
    """
    bm_wh = pc.get(part_name, "estuco_blanco", "building", evidence)
    bm_oc = pc.get(part_name, "ocre_moldura", "building", evidence)
    bm_cr = pc.get(part_name, "estuco_crema", "building", evidence)

    dx_col = 0.275     # separación entre ejes de las dos columnas pareadas = 0.55 m
    r_shaft = 0.195    # diámetro 0.39 m (esbeltez elegante ~10:1 igual a photo-1)
    z_plinth_top = z_deck + 0.18
    z_base_top = z_plinth_top + 0.22
    z_cap_bot = z_entab - 0.36
    z_abacus_bot = z_entab - 0.12

    # Plinto rectangular compartido amarillo ocre
    add_box_bounds(bm_oc, cx_pair - dx_col - 0.27, cx_pair + dx_col + 0.27,
                   cy - 0.28, cy + 0.28, z_deck, z_plinth_top, bevel=0.015)

    for s in (-1, 1):
        cx = cx_pair + s * dx_col
        # Basa toscana moldurada ocre
        base_prof = [
            (r_shaft * 1.32, z_plinth_top),
            (r_shaft * 1.32, z_plinth_top + 0.06),
            (r_shaft * 1.18, z_plinth_top + 0.13),
            (r_shaft * 1.10, z_plinth_top + 0.18),
            (r_shaft * 1.01, z_base_top),
        ]
        add_lathe(bm_oc, cx, cy, base_prof, segs=16, smooth=True)

        # Fuste marfil liso con éntasis clásica sutil
        h_sh = z_cap_bot - z_base_top
        shaft_prof = [
            (r_shaft * 1.00, z_base_top),
            (r_shaft * 0.99, z_base_top + h_sh * 0.32),
            (r_shaft * 0.94, z_base_top + h_sh * 0.68),
            (r_shaft * 0.89, z_cap_bot),
        ]
        add_lathe(bm_wh, cx, cy, shaft_prof, segs=16, smooth=True)

        # Capitel toscano-dórico ocre (astrágalo, collarino, equino)
        cap_prof = [
            (r_shaft * 0.89, z_cap_bot),
            (r_shaft * 0.99, z_cap_bot + 0.04),
            (r_shaft * 0.91, z_cap_bot + 0.08),
            (r_shaft * 0.93, z_cap_bot + 0.14),
            (r_shaft * 1.16, z_abacus_bot - 0.03),
            (r_shaft * 1.26, z_abacus_bot),
        ]
        add_lathe(bm_oc, cx, cy, cap_prof, segs=16, smooth=True)

    # Ábaco rectangular escalonado compartido por el par de columnas
    add_box_bounds(bm_oc, cx_pair - dx_col - 0.25, cx_pair + dx_col + 0.25,
                   cy - 0.26, cy + 0.26, z_abacus_bot, z_abacus_bot + 0.055)
    add_box_bounds(bm_oc, cx_pair - dx_col - 0.29, cx_pair + dx_col + 0.29,
                   cy - 0.30, cy + 0.30, z_abacus_bot + 0.055, z_entab, bevel=0.012)

    # Pilastra pareada adosada al muro posterior del pórtico + viga artesonada de enlace
    add_box_bounds(bm_cr, cx_pair - 0.34, cx_pair + 0.34, y_wall - 0.14, y_wall + 0.04,
                   z_deck, z_entab)
    add_box_bounds(bm_oc, cx_pair - 0.39, cx_pair + 0.39, y_wall - 0.19, y_wall + 0.04,
                   z_deck, z_plinth_top + 0.04)
    add_box_bounds(bm_oc, cx_pair - 0.40, cx_pair + 0.40, y_wall - 0.20, y_wall + 0.04,
                   z_abacus_bot - 0.04, z_entab)
    # Viga transversal en el sofito del pórtico conectando el par de columnas con la pilastra
    add_box_bounds(bm_oc, cx_pair - 0.36, cx_pair + 0.36, cy - 0.18, y_wall + 0.04,
                   z_entab - 0.12, z_entab + 0.06)


def build_paneled_wood_door(pc, part_name, cx, y_door, z_bot, half_w,
                            z_door_top, z_lintel_top, z_transom_top,
                            panel_rows=5, panel_cols=2,
                            rot_z=0.0, pivot=(0.0, 0.0), evidence="documented"):
    """Portón doble de madera tallada en cuarterones + dintel moldurado ocre +
    montante superior acristalado con reja vertical oscura (exacto a photo-1).
    """
    bm_mad = pc.get(part_name, "madera", "building", evidence)
    bm_osc = pc.get(part_name, "madera_osc", "building", evidence)
    bm_oc1 = pc.get(part_name, "ocre_moldura", "building", evidence)
    bm_oc2 = pc.get(part_name, "ocre_oscuro", "building", evidence)
    bm_vid = pc.get(part_name, "vidrio", "building", evidence)
    bm_br = pc.get(part_name, "bronce_osc", "building", evidence)

    # Fondo macizo de hoja de puerta (madera oscura)
    add_box_bounds(bm_osc, cx - half_w, cx + half_w, y_door + 0.03, y_door + 0.14,
                   z_bot, z_door_top, rot_z=rot_z, pivot=pivot)

    # Marco perimetral y parteluz central de doble hoja
    stile = 0.085
    add_box_bounds(bm_mad, cx - half_w, cx - half_w + stile, y_door - 0.02, y_door + 0.06,
                   z_bot, z_door_top, rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_mad, cx + half_w - stile, cx + half_w, y_door - 0.02, y_door + 0.06,
                   z_bot, z_door_top, rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_mad, cx - 0.045, cx + 0.045, y_door - 0.025, y_door + 0.06,
                   z_bot, z_door_top, rot_z=rot_z, pivot=pivot)
    # Zócalo inferior y cabezal de hoja
    add_box_bounds(bm_mad, cx - half_w, cx + half_w, y_door - 0.02, y_door + 0.06,
                   z_bot, z_bot + 0.14, rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_mad, cx - half_w, cx + half_w, y_door - 0.02, y_door + 0.06,
                   z_door_top - 0.11, z_door_top, rot_z=rot_z, pivot=pivot)

    # Cuarterones tallados en relieve (5 filas x 2 columnas por hoja = 20 tableros por portón)
    h_pan = (z_door_top - 0.11) - (z_bot + 0.14)
    row_h = h_pan / panel_rows
    for side in (-1, 1):
        lx0 = cx + (0.045 if side > 0 else -half_w + stile)
        lx1 = cx + (half_w - stile if side > 0 else -0.045)
        cw = (lx1 - lx0) / panel_cols
        for c in range(panel_cols):
            px0 = lx0 + c * cw + 0.032
            px1 = lx0 + (c + 1) * cw - 0.032
            for r in range(panel_rows):
                pz0 = z_bot + 0.14 + r * row_h + 0.032
                pz1 = z_bot + 0.14 + (r + 1) * row_h - 0.032
                add_box_bounds(bm_mad, px0, px1, y_door - 0.015, y_door + 0.04,
                               pz0, pz1, rot_z=rot_z, pivot=pivot)
        # Tirador metálico sutil a media altura
        hx = cx + side * 0.095
        add_box_bounds(bm_br, hx - 0.022, hx + 0.022, y_door - 0.065, y_door - 0.01,
                       z_bot + 1.05, z_bot + 1.20, rot_z=rot_z, pivot=pivot)

    # Dintel / banda intermedia moldurada en ocre con tablero horizontal (photo-1)
    if z_lintel_top > z_door_top + 0.05:
        add_box_bounds(bm_oc1, cx - half_w - 0.04, cx + half_w + 0.04, y_door - 0.05, y_door + 0.16,
                       z_door_top, z_lintel_top, rot_z=rot_z, pivot=pivot)
        add_box_bounds(bm_oc2, cx - half_w + 0.08, cx + half_w - 0.08, y_door - 0.065, y_door - 0.03,
                       z_door_top + 0.10, z_lintel_top - 0.10, rot_z=rot_z, pivot=pivot)

    # Montante superior rectangular oscuro acristalado con barrotes verticales (photo-1)
    if z_transom_top > z_lintel_top + 0.05:
        add_box_bounds(bm_vid, cx - half_w, cx + half_w, y_door + 0.04, y_door + 0.16,
                       z_lintel_top, z_transom_top, rot_z=rot_z, pivot=pivot)
        # Marco oscuro + barrotes verticales
        add_box_bounds(bm_br, cx - half_w, cx + half_w, y_door - 0.01, y_door + 0.05,
                       z_lintel_top, z_lintel_top + 0.04, rot_z=rot_z, pivot=pivot)
        add_box_bounds(bm_br, cx - half_w, cx + half_w, y_door - 0.01, y_door + 0.05,
                       z_transom_top - 0.04, z_transom_top, rot_z=rot_z, pivot=pivot)
        n_bars = 5
        for b in range(n_bars):
            bx = cx - half_w + (b + 0.5) * (2.0 * half_w / n_bars)
            add_box_bounds(bm_br, bx - 0.014, bx + 0.014, y_door, y_door + 0.045,
                           z_lintel_top + 0.03, z_transom_top - 0.03, rot_z=rot_z, pivot=pivot)


def build_arched_french_window(pc, part_name, cx, y_glass, z_bot, half_w,
                               spring_z, arch_pts, rows=4, cols=4,
                               rot_z=0.0, pivot=(0.0, 0.0), evidence="documented"):
    """Ventanal francés alto de madera oscura en arco (rebajado o de medio punto)
    con vidrio reflectante oscuro, hojas dobles, travesaño y retícula de montantes.
    """
    bm_mad = pc.get(part_name, "madera", "building", evidence)
    bm_vid = pc.get(part_name, "vidrio", "building", evidence)

    # Panel acristalado oscuro completo siguiendo la curva exacta del arco
    add_arch_panel(bm_vid, cx, y_glass + 0.04, y_glass + 0.14, z_bot,
                   arch_pts, rot_z=rot_z, pivot=pivot)

    # Marco perimetral de madera (jambas, alféizar y arco superior)
    fw = 0.075
    add_box_bounds(bm_mad, cx - half_w, cx - half_w + fw, y_glass - 0.02, y_glass + 0.06,
                   z_bot, spring_z, rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_mad, cx + half_w - fw, cx + half_w, y_glass - 0.02, y_glass + 0.06,
                   z_bot, spring_z, rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_mad, cx - half_w, cx + half_w, y_glass - 0.02, y_glass + 0.06,
                   z_bot, z_bot + 0.08, rot_z=rot_z, pivot=pivot)

    # Arco de madera superior ajustado dentro del vano
    in_arch = [(x * ((half_w - fw) / half_w), spring_z + (z - spring_z) * ((half_w - fw) / half_w))
               for x, z in arch_pts]
    add_arch_band(bm_mad, cx, y_glass - 0.02, y_glass + 0.06, spring_z,
                  in_arch, arch_pts, rot_z=rot_z, pivot=pivot)

    # Travesaño horizontal principal a la altura de arranque del arco
    add_box_bounds(bm_mad, cx - half_w + fw * 0.5, cx + half_w - fw * 0.5,
                   y_glass - 0.025, y_glass + 0.06, spring_z - 0.04, spring_z + 0.04,
                   rot_z=rot_z, pivot=pivot)

    # Parteluz vertical central (hojas francesas) hasta la clave del arco
    z_apex = arch_z_at_x(arch_pts, 0.0)
    add_box_bounds(bm_mad, cx - 0.036, cx + 0.036, y_glass - 0.02, y_glass + 0.06,
                   z_bot + 0.06, z_apex - 0.04, rot_z=rot_z, pivot=pivot)

    # Montantes verticales secundarios (formando retícula de 4 columnas)
    for c in range(1, cols):
        if c * 2 == cols:
            continue
        dx = -half_w + fw + c * ((2.0 * (half_w - fw)) / cols)
        zt = arch_z_at_x(arch_pts, dx) - 0.04
        add_box_bounds(bm_mad, cx + dx - 0.018, cx + dx + 0.018, y_glass - 0.005, y_glass + 0.055,
                       z_bot + 0.06, zt, rot_z=rot_z, pivot=pivot)

    # Travesaños horizontales de las hojas inferiores
    h_rect = spring_z - z_bot - 0.08
    for r in range(1, rows):
        zh = z_bot + 0.08 + r * (h_rect / rows)
        add_box_bounds(bm_mad, cx - half_w + fw, cx + half_w - fw, y_glass - 0.005, y_glass + 0.055,
                       zh - 0.018, zh + 0.018, rot_z=rot_z, pivot=pivot)

    # Travesaño adicional en el luneto superior si es arco de medio punto alto
    rise = z_apex - spring_z
    if rise > 0.55:
        zh_u = spring_z + rise * 0.48
        # Semi-ancho efectivo a altura zh_u
        hw_u = math.sqrt(max(0.0, half_w * half_w - (zh_u - spring_z) ** 2)) - fw
        if hw_u > 0.15:
            add_box_bounds(bm_mad, cx - hw_u, cx + hw_u, y_glass - 0.005, y_glass + 0.055,
                           zh_u - 0.018, zh_u + 0.018, rot_z=rot_z, pivot=pivot)


def build_oval_medallion(pc, part_name, cx, y_face, cz,
                         rot_z=0.0, pivot=(0.0, 0.0), evidence="documented"):
    """Medallón/óculo ovalado vertical en el friso superior sobre cada gran arco (photo-2)."""
    bm_oc = pc.get(part_name, "ocre_moldura", "building", evidence)
    bm_wh = pc.get(part_name, "estuco_blanco", "building", evidence)
    bm_os = pc.get(part_name, "ocre_oscuro", "building", evidence)

    # Marco ovalado ocre proyectado
    add_oval_ring_xz(bm_oc, cx, cz, y_face - 0.11, y_face + 0.03,
                     0.28, 0.37, 0.37, 0.47, segs=14, rot_z=rot_z, pivot=pivot)
    # Bisel interior marfil
    add_oval_ring_xz(bm_wh, cx, cz, y_face - 0.07, y_face + 0.03,
                     0.22, 0.30, 0.29, 0.38, segs=14, rot_z=rot_z, pivot=pivot)
    # Fondo cóncavo suavemente sombreado
    add_oval_disk_xz(bm_os, cx, cz, y_face - 0.03, y_face + 0.03,
                     0.23, 0.31, segs=14, rot_z=rot_z, pivot=pivot)


def build_giant_arch_loggia_bay(pc, part_wall, part_int, cx, y_arc_front,
                                z_deck, z_floor2, z_arch_top_wall,
                                bay_half_w, open_half_w, loggia_depth,
                                rot_z=0.0, pivot=(0.0, 0.0), evidence="documented"):
    """Construye un tramo completo de loggia/arquería lateral de doble altura (photo-2):
    - Muro exterior de arquería perforado REAL con gran arco de medio punto
    - Arquivolta escalonada ocre + impostas + pilastras en jambas
    - Galería interior profunda (piso bajo, entrepiso, cielorraso, muro de fondo)
    - Balaustrada clásica torneada en el segundo piso dentro del arco
    - Puerta-ventana de madera en planta baja y ventanal alto arqueado en planta alta
    """
    bm_cr = pc.get(part_wall, "estuco_crema", "building", evidence)
    bm_oc = pc.get(part_wall, "ocre_moldura", "building", evidence)
    bm_os = pc.get(part_wall, "ocre_oscuro", "building", evidence)
    bm_wh = pc.get(part_wall, "estuco_blanco", "building", evidence)

    bm_icr = pc.get(part_int, "estuco_crema", "building", evidence)
    bm_ioc = pc.get(part_int, "ocre_moldura", "building", evidence)
    bm_ipd = pc.get(part_int, "piedra_zocalo", "building", evidence)

    arc_thick = 0.56
    y_arc_back = y_arc_front + arc_thick
    y_gal_back = y_arc_front + loggia_depth
    spring_z = 7.40
    arch_in = round_arch_points(open_half_w, spring_z, segs=12)
    arch_mid = round_arch_points(open_half_w + 0.14, spring_z, segs=12)
    arch_out = round_arch_points(open_half_w + 0.26, spring_z, segs=12)

    # 1. Muro exterior perforado del gran arco (z_deck .. z_arch_top_wall)
    add_wall_with_arch_opening(
        bm_cr, cx, y_arc_front, y_arc_back, z_deck, z_arch_top_wall,
        bay_half_w, open_half_w, z_deck, spring_z, arch_in,
        rot_z=rot_z, pivot=pivot
    )

    # 2. Arquivolta moldurada doble amarillo ocre rodeando el gran arco y jambas (photo-2)
    add_arch_band(bm_oc, cx, y_arc_front - 0.08, y_arc_front + 0.08, z_deck,
                  arch_in, arch_mid, rot_z=rot_z, pivot=pivot)
    add_arch_band(bm_oc, cx, y_arc_front - 0.14, y_arc_front + 0.02, z_deck,
                  arch_mid, arch_out, rot_z=rot_z, pivot=pivot)

    # Impostas ocre a la altura del arranque del arco y remate de basamento en los machones
    for side in (-1, 1):
        px0 = cx + (open_half_w - 0.04 if side > 0 else -bay_half_w)
        px1 = cx + (bay_half_w if side > 0 else -open_half_w + 0.04)
        add_box_bounds(bm_oc, px0, px1, y_arc_front - 0.15, y_arc_back + 0.05,
                       spring_z - 0.14, spring_z + 0.06, rot_z=rot_z, pivot=pivot)
        # Moldura horizontal intermedia en los machones a nivel del entrepiso
        add_box_bounds(bm_oc, px0, px1, y_arc_front - 0.12, y_arc_back + 0.04,
                       z_floor2 - 0.28, z_floor2 + 0.04, rot_z=rot_z, pivot=pivot)

    # 3. Entrepiso / viga frontal de la loggia + losa interior de galería superior
    add_box_bounds(bm_icr, cx - open_half_w - 0.04, cx + open_half_w + 0.04,
                   y_arc_front + 0.18, y_gal_back + 0.10, z_floor2 - 0.34, z_floor2,
                   rot_z=rot_z, pivot=pivot)
    # Frente moldurado ocre de la viga de entrepiso dentro del arco (photo-2)
    add_box_bounds(bm_ioc, cx - open_half_w - 0.02, cx + open_half_w + 0.02,
                   y_arc_front + 0.12, y_arc_front + 0.24, z_floor2 - 0.38, z_floor2 - 0.26,
                   rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_ioc, cx - open_half_w - 0.02, cx + open_half_w + 0.02,
                   y_arc_front + 0.10, y_arc_front + 0.26, z_floor2 - 0.08, z_floor2 + 0.04,
                   rot_z=rot_z, pivot=pivot)

    # 4. Balaustrada clásica torneada en el segundo piso de cada gran arco (photo-2)
    build_balustrade_run(
        bm_wh, bm_wh,
        cx - open_half_w + 0.03, cx + open_half_w - 0.03,
        y_arc_front + 0.28, z_floor2 + 0.04, z_floor2 + 0.92,
        n_balusters=7, rail_depth=0.20, rot_z=rot_z, pivot=pivot
    )

    # 5. Galería interior: piso bajo de piedra, techo superior de loggia y muro de fondo con vanos
    add_box_bounds(bm_ipd, cx - bay_half_w, cx + bay_half_w,
                   y_arc_front, y_gal_back + 0.25, 0.0, z_deck,
                   rot_z=rot_z, pivot=pivot)
    # Cielorraso superior de la galería
    add_box_bounds(bm_icr, cx - bay_half_w, cx + bay_half_w,
                   y_arc_back - 0.04, y_gal_back + 0.20, z_arch_top_wall - 0.24, z_arch_top_wall + 0.04,
                   rot_z=rot_z, pivot=pivot)

    # Muro de fondo de la galería (entre y_gal_back y y_gal_back + 0.45)
    # Franjas macizas alrededor de los vanos de planta baja y planta alta
    door_hw = 0.88
    win_hw = 0.94
    # Planta baja del muro de fondo: jambas laterales y dintel superior
    add_box_bounds(bm_icr, cx - bay_half_w, cx - door_hw, y_gal_back, y_gal_back + 0.42,
                   z_deck, z_floor2 - 0.30, rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_icr, cx + door_hw, cx + bay_half_w, y_gal_back, y_gal_back + 0.42,
                   z_deck, z_floor2 - 0.30, rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_icr, cx - door_hw, cx + door_hw, y_gal_back, y_gal_back + 0.42,
                   4.82, z_floor2 - 0.30, rot_z=rot_z, pivot=pivot)
    # Recerco ocre interior del vano bajo
    add_box_bounds(bm_ioc, cx - door_hw - 0.14, cx - door_hw + 0.02, y_gal_back - 0.05, y_gal_back + 0.06,
                   z_deck, 4.92, rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_ioc, cx + door_hw - 0.02, cx + door_hw + 0.14, y_gal_back - 0.05, y_gal_back + 0.06,
                   z_deck, 4.92, rot_z=rot_z, pivot=pivot)
    add_box_bounds(bm_ioc, cx - door_hw - 0.14, cx + door_hw + 0.14, y_gal_back - 0.05, y_gal_back + 0.06,
                   4.80, 4.96, rot_z=rot_z, pivot=pivot)
    # Portón/puerta-ventana de madera en planta baja de la galería
    build_paneled_wood_door(
        pc, part_int, cx, y_gal_back + 0.14, z_deck, door_hw,
        z_door_top=3.55, z_lintel_top=4.08, z_transom_top=4.80,
        panel_rows=4, panel_cols=2, rot_z=rot_z, pivot=pivot, evidence=evidence
    )

    # Planta alta del muro de fondo: muro con vano arqueado + ventanal francés de madera
    win_arch = round_arch_points(win_hw, spring_z, segs=10)
    add_wall_with_arch_opening(
        bm_icr, cx, y_gal_back, y_gal_back + 0.42, z_floor2, z_arch_top_wall,
        bay_half_w, win_hw, z_floor2, spring_z, win_arch,
        rot_z=rot_z, pivot=pivot
    )
    build_arched_french_window(
        pc, part_int, cx, y_gal_back + 0.14, z_floor2, win_hw,
        spring_z, win_arch, rows=4, cols=4,
        rot_z=rot_z, pivot=pivot, evidence=evidence
    )


# ==============================================================================
# CUBIERTA ESPAÑOLA DE TEJA A CUATRO AGUAS (HIPPED ROOF)
# ==============================================================================

def build_hipped_terracotta_roof(pc, part_name, x0, x1, y0, y1, z_eave, z_ridge, evidence="documented"):
    """Cubierta monumental a cuatro aguas (hipped roof) cerrada y hermética:
    - Faldones inclinados de teja española con espesor real y sofito blanco de alero
    - Bordes de alero con bocas de teja española curva
    - 4 limatesas diagonales y cumbrera principal con teja caballera
    - 2 pequeños remates / pináculos de barro en los vértices de la cumbrera (photo-2)
    """
    bm_tj = pc.get(part_name, "teja", "building", evidence)
    bm_cu = pc.get(part_name, "teja_cumbrera", "building", evidence)
    bm_wh = pc.get(part_name, "estuco_blanco", "building", evidence)

    xc = (x0 + x1) * 0.5
    yc = (y0 + y1) * 0.5
    hw = (x1 - x0) * 0.5
    hd = (y1 - y0) * 0.5
    # Cumbrera longitudinal a lo largo de X con pendiente igual en los 4 faldones
    r_half = max(0.5, hw - hd)
    rx0, rx1 = xc - r_half, xc + r_half
    eave_h = 0.14

    # 1. Alero perimetral blanco / fascia bajo los faldones de teja (photo-1 y photo-2)
    add_box_bounds(bm_wh, x0 + 0.04, x1 - 0.04, y0 + 0.04, y1 - 0.04, z_eave - 0.16, z_eave + 0.02)

    # 2. Volumen sólido cerrado de la cubierta a cuatro aguas (cara superior inclinada + base)
    tmp = bmesh.new()
    # 4 esquinas inferiores en z_eave y 4 esquinas del borde superior en z_eave + eave_h
    b_fl = tmp.verts.new((x0, y0, z_eave))
    b_fr = tmp.verts.new((x1, y0, z_eave))
    b_br = tmp.verts.new((x1, y1, z_eave))
    b_bl = tmp.verts.new((x0, y1, z_eave))

    t_fl = tmp.verts.new((x0, y0, z_eave + eave_h))
    t_fr = tmp.verts.new((x1, y0, z_eave + eave_h))
    t_br = tmp.verts.new((x1, y1, z_eave + eave_h))
    t_bl = tmp.verts.new((x0, y1, z_eave + eave_h))

    rl = tmp.verts.new((rx0, yc, z_ridge))
    rr = tmp.verts.new((rx1, yc, z_ridge))

    # Base inferior cerrada
    tmp.faces.new((b_fl, b_bl, b_br, b_fr)).smooth = False
    # Cantos del alero (4 caras verticales bajas)
    tmp.faces.new((b_fl, b_fr, t_fr, t_fl)).smooth = False
    tmp.faces.new((b_fr, b_br, t_br, t_fr)).smooth = False
    tmp.faces.new((b_br, b_bl, t_bl, t_br)).smooth = False
    tmp.faces.new((b_bl, b_fl, t_fl, t_bl)).smooth = False
    # 4 faldones inclinados principales
    tmp.faces.new((t_fl, t_fr, rr, rl)).smooth = False   # Faldón frontal (-Y)
    tmp.faces.new((t_br, t_bl, rl, rr)).smooth = False   # Faldón posterior (+Y)
    tmp.faces.new((t_fr, t_br, rr)).smooth = False       # Faldón derecho (+X)
    tmp.faces.new((t_bl, t_fl, rl)).smooth = False       # Faldón izquierdo (-X)
    _merge_bmesh(bm_tj, tmp)

    # 3. Bocas de tejas curvas españolas a lo largo del borde del alero frontal y laterales
    # (sin franjas artificiales sobre los faldones para dejar brillar el mapa PBR de teja!)
    tile_pitch = 0.68
    nx_tiles = int((x1 - x0 - 0.68) / tile_pitch)
    for i in range(nx_tiles + 1):
        tx = x0 + 0.34 + i * ((x1 - x0 - 0.68) / max(1, nx_tiles))
        add_beam_3d(bm_cu, (tx, y0 - 0.05, z_eave + 0.13), (tx, y0 + 0.25, z_eave + 0.25),
                    radius=0.072, segs=4, smooth=True)
    ny_tiles = int((y1 - y0 - 0.68) / tile_pitch)
    for side_x, dx_in in ((x1, -1.0), (x0, 1.0)):
        for i in range(ny_tiles + 1):
            ty = y0 + 0.34 + i * ((y1 - y0 - 0.68) / max(1, ny_tiles))
            add_beam_3d(bm_cu, (side_x - dx_in * 0.05, ty, z_eave + 0.13),
                        (side_x + dx_in * 0.25, ty, z_eave + 0.25),
                        radius=0.072, segs=4, smooth=True)

    # 5. Cumbrera principal y 4 limatesas diagonales con teja caballera redondeada
    p_rl = (rx0, yc, z_ridge + 0.05)
    p_rr = (rx1, yc, z_ridge + 0.05)
    add_beam_3d(bm_cu, (rx0 - 0.05, yc, z_ridge + 0.06), (rx1 + 0.05, yc, z_ridge + 0.06),
                radius=0.14, segs=10, smooth=True)
    for corner, ridge_end in [
        ((x0, y0, z_eave + eave_h + 0.02), p_rl),
        ((x0, y1, z_eave + eave_h + 0.02), p_rl),
        ((x1, y0, z_eave + eave_h + 0.02), p_rr),
        ((x1, y1, z_eave + eave_h + 0.02), p_rr),
    ]:
        add_beam_3d(bm_cu, corner, ridge_end, radius=0.125, segs=8, smooth=True)

    # 6. Dos remates/pináculos de barro en los extremos de la cumbrera (visible en photo-2)
    for fx in (rx0, rx1):
        finial_prof = [
            (0.15, z_ridge - 0.04),
            (0.14, z_ridge + 0.14),
            (0.08, z_ridge + 0.24),
            (0.11, z_ridge + 0.36),
            (0.06, z_ridge + 0.48),
            (0.02, z_ridge + 0.56),
        ]
        add_lathe(bm_cu, fx, yc, finial_prof, segs=10, smooth=True)


# ==============================================================================
# CONSTRUCCIÓN COMPLETA DEL PALACIO DE BELLAS ARTES
# ==============================================================================

def build_bellas_artes():
    pc = PartCollector()

    # ------------------------------------------------------------------
    # DIMENSIONES PRINCIPALES (metros; frente en -Y -> glTF +Z)
    # ------------------------------------------------------------------
    X_WING_OUT   = 18.65   # Semiancho total del palacio (37.30 m de ancho)
    X_CENT_OUT   = 7.85    # Semiancho del cuerpo central de 5 paños (15.70 m)
    X_PORT_OUT   = 5.06    # Semiancho del pórtico saliente de 3 tramos (10.12 m)

    Y_WING_FRONT = -6.00   # Plano frontal exterior de la arquería lateral
    Y_CENT_FRONT = -6.18   # Plano frontal del cuerpo central (0.18 m de resalto)
    Y_PORT_COL   = -7.52   # Eje de los 4 pares de columnas pareadas del pórtico
    Y_PORT_EDGE  = -7.88   # Borde saliente del pórtico y veranda superior
    Y_LOGGIA_DEP = 1.48    # Profundidad real de las loggias laterales
    Y_BACK       = +8.00   # Fachada posterior inferida (14.00 m de profundidad)

    Z_DECK       = 0.75    # Nivel de planta baja sobre escalinata de 5 peldaños
    Z_ENTAB_BOT  = 4.88    # Base del entablamento del pórtico (cabeza de capiteles)
    Z_FLOOR2     = 5.68    # Nivel de piso del segundo nivel / veranda
    Z_ARCH_WALL  = 9.15    # Base de la moldura inferior del entablamento superior
    Z_FRIEZE_BOT = 9.40    # Base del friso monumental («UNIVERSIDAD del ATLANTICO»)
    Z_FRIEZE_TOP = 10.35   # Techo del friso monumental
    Z_CORN_TOP   = 11.04   # Remate de la cornisa escalonada ocre
    Z_ROOF_EAVE  = 11.08   # Arranque de la cubierta de teja a cuatro aguas
    Z_ROOF_RIDGE = 14.55   # Cumbrera principal

    # ------------------------------------------------------------------
    # 1. BASAMENTO PERIMETRAL Y ESCALINATA DE MÁRMOL (5 PELDAÑOS, photo-1)
    # ------------------------------------------------------------------
    p_base = "Basamento perimetral y escalinata de mármol"
    bm_ba_ma = pc.get(p_base, "piedra_marmol", "building", "documented")
    bm_ba_zo = pc.get(p_base, "piedra_zocalo", "building", "documented")
    bm_ba_oc = pc.get(p_base, "ocre_oscuro", "building", "documented")

    # Plinto continuo bajo el cuerpo principal y pórtico
    add_box_bounds(bm_ba_zo, -X_WING_OUT - 0.14, X_WING_OUT + 0.14,
                   Y_WING_FRONT - 0.14, Y_BACK + 0.14, 0.0, Z_DECK - 0.14)
    # Remate moldurado ocre superior del zócalo perimetral (visible en photo-1)
    add_box_bounds(bm_ba_oc, -X_WING_OUT - 0.18, X_WING_OUT + 0.18,
                   Y_WING_FRONT - 0.18, Y_BACK + 0.18, Z_DECK - 0.14, Z_DECK + 0.02)
    # Plataforma del pórtico central + escalinata frontal ancha de 5 peldaños de mármol
    add_box_bounds(bm_ba_ma, -X_CENT_OUT + 0.20, X_CENT_OUT - 0.20,
                   Y_PORT_EDGE, Y_CENT_FRONT + 0.20, 0.0, Z_DECK)
    n_steps = 5
    step_h = Z_DECK / n_steps
    step_tread = 0.36
    for s in range(n_steps):
        y_st = Y_PORT_EDGE - (s + 1) * step_tread
        z_st = Z_DECK - (s + 1) * step_h
        if z_st < 0.01:
            z_st = 0.0
        # Peldaño macizo desde Z=0 hasta su huella superior
        add_box_bounds(bm_ba_ma, -X_CENT_OUT + 0.20, X_CENT_OUT - 0.20,
                       y_st, Y_PORT_EDGE - s * step_tread + 0.04,
                       0.0, Z_DECK - s * step_h, bevel=0.01)

    # ------------------------------------------------------------------
    # 2. PÓRTICO CENTRAL DE CUATRO PARES DE COLUMNAS PAREADAS (8 COLUMNAS!)
    # ------------------------------------------------------------------
    p_port = "Pórtico central de columnas pareadas"
    bm_po_cr = pc.get(p_port, "estuco_crema", "building", "documented")
    bm_po_oc = pc.get(p_port, "ocre_moldura", "building", "documented")

    for cx_pair in (-4.20, -1.40, +1.40, +4.20):
        build_twin_column_pair(pc, p_port, cx_pair, Y_PORT_COL, Z_DECK, Z_ENTAB_BOT,
                               Y_CENT_FRONT, evidence="documented")

    # Cielorraso artesonado del pórtico central entre los pares de columnas
    add_box_bounds(bm_po_cr, -X_PORT_OUT + 0.04, X_PORT_OUT - 0.04,
                   Y_PORT_EDGE + 0.06, Y_CENT_FRONT + 0.06, Z_ENTAB_BOT, Z_ENTAB_BOT + 0.16)
    # Casetones sutiles ocre en el sofito del pórtico
    for bx in (-2.80, 0.0, +2.80):
        add_box_bounds(bm_po_oc, bx - 0.90, bx + 0.90, Y_PORT_COL + 0.24, Y_CENT_FRONT - 0.20,
                       Z_ENTAB_BOT - 0.04, Z_ENTAB_BOT + 0.04)

    # ------------------------------------------------------------------
    # 3. ENTABLAMENTO DEL PÓRTICO E INSCRIPCIÓN «FACULTAD DE BELLAS ARTES»
    # ------------------------------------------------------------------
    p_pent = "Entablamento del pórtico e inscripción Facultad"
    bm_pe_cr = pc.get(p_pent, "estuco_crema", "building", "documented")
    bm_pe_oc = pc.get(p_pent, "ocre_moldura", "building", "documented")
    bm_pe_os = pc.get(p_pent, "ocre_oscuro", "building", "documented")
    bm_pe_br = pc.get(p_pent, "bronce_osc", "building", "documented")

    # Arquitrabe ocre inferior escalonado
    add_box_bounds(bm_pe_oc, -X_PORT_OUT, X_PORT_OUT, Y_PORT_EDGE, Y_CENT_FRONT + 0.08,
                   Z_ENTAB_BOT, Z_ENTAB_BOT + 0.11)
    add_box_bounds(bm_pe_oc, -X_PORT_OUT - 0.06, X_PORT_OUT + 0.06, Y_PORT_EDGE - 0.06, Y_CENT_FRONT + 0.08,
                   Z_ENTAB_BOT + 0.11, Z_ENTAB_BOT + 0.20, bevel=0.012)
    # Friso crema intermedio
    add_box_bounds(bm_pe_cr, -X_PORT_OUT + 0.02, X_PORT_OUT - 0.02, Y_PORT_EDGE + 0.02, Y_CENT_FRONT + 0.08,
                   Z_ENTAB_BOT + 0.20, Z_FLOOR2 - 0.18)
    # Cornisa volada ocre sosteniendo el balcón superior
    add_box_bounds(bm_pe_oc, -X_PORT_OUT - 0.08, X_PORT_OUT + 0.08, Y_PORT_EDGE - 0.08, Y_CENT_FRONT + 0.08,
                   Z_FLOOR2 - 0.18, Z_FLOOR2 - 0.08)
    add_box_bounds(bm_pe_oc, -X_PORT_OUT - 0.14, X_PORT_OUT + 0.14, Y_PORT_EDGE - 0.14, Y_CENT_FRONT + 0.08,
                   Z_FLOOR2 - 0.08, Z_FLOOR2, bevel=0.015)

    # Inscripción en relieve «FACULTAD DE BELLAS ARTES» centrada en el friso del pórtico
    add_relief_text(bm_pe_br, "FACULTAD DE BELLAS ARTES", 0.0, Y_PORT_EDGE + 0.02,
                    Z_ENTAB_BOT + 0.27, char_h=0.26, char_w=0.19, spacing=0.055, stroke_w=0.034, depth=0.04)

    # Dos cartelas clásicas con delicados festones en estuco/relieve ocre en los extremos del friso (photo-1)
    bm_pe_wh = pc.get(p_pent, "estuco_blanco", "building", "documented")
    for side in (-1, 1):
        fx = side * 4.32
        # Marco rectangular rehundido ocre-crema
        add_box_bounds(bm_pe_os, fx - 0.46, fx + 0.46, Y_PORT_EDGE - 0.015, Y_PORT_EDGE + 0.03,
                       Z_ENTAB_BOT + 0.24, Z_FLOOR2 - 0.22)
        add_box_bounds(bm_pe_cr, fx - 0.40, fx + 0.40, Y_PORT_EDGE - 0.025, Y_PORT_EDGE + 0.01,
                       Z_ENTAB_BOT + 0.28, Z_FLOOR2 - 0.26)
        # Cintas verticales laterales y guirnalda esculpida en marfil claro
        for rx_s in (-0.30, 0.30):
            add_box_bounds(bm_pe_oc, fx + rx_s - 0.03, fx + rx_s + 0.03,
                           Y_PORT_EDGE - 0.045, Y_PORT_EDGE - 0.01,
                           Z_ENTAB_BOT + 0.31, Z_ENTAB_BOT + 0.47)
        for k in range(5):
            t0 = -1.0 + 2.0 * k / 5.0
            t1 = -1.0 + 2.0 * (k + 1) / 5.0
            p0 = (fx + t0 * 0.30, Y_PORT_EDGE - 0.042, Z_ENTAB_BOT + 0.45 - (1.0 - t0 * t0) * 0.10)
            p1 = (fx + t1 * 0.30, Y_PORT_EDGE - 0.042, Z_ENTAB_BOT + 0.45 - (1.0 - t1 * t1) * 0.10)
            add_beam_3d(bm_pe_wh, p0, p1, radius=0.022, segs=6, smooth=True)

    # ------------------------------------------------------------------
    # 4. VERANDA / BALCÓN CENTRAL CON BALAUSTRADA CLÁSICA CONTINUA (photo-1)
    # ------------------------------------------------------------------
    p_bal = "Balcón central con balaustrada clásica"
    bm_bl_wh = pc.get(p_bal, "estuco_blanco", "building", "documented")
    bm_bl_cr = pc.get(p_bal, "estuco_crema", "building", "documented")

    # Piso limpio del balcón
    add_box_bounds(bm_bl_cr, -X_PORT_OUT - 0.04, X_PORT_OUT + 0.04,
                   Y_PORT_EDGE - 0.04, Y_CENT_FRONT + 0.06, Z_FLOOR2 - 0.02, Z_FLOOR2 + 0.04)
    # Dos machones esquineros bajos en los extremos frontales del balcón
    y_bal_f = Y_PORT_EDGE + 0.14
    z_bal_top = Z_FLOOR2 + 0.94
    for side in (-1, 1):
        px = side * (X_PORT_OUT - 0.10)
        add_box_bounds(bm_bl_wh, px - 0.14, px + 0.14, y_bal_f - 0.14, y_bal_f + 0.14,
                       Z_FLOOR2, z_bal_top + 0.02, bevel=0.015)
    # Tramo frontal continuo de 24 balaustres torneados clásicos (proporción fiel a photo-1)
    build_balustrade_run(bm_bl_wh, bm_bl_wh, -(X_PORT_OUT - 0.24), +(X_PORT_OUT - 0.24),
                         y_bal_f, Z_FLOOR2, z_bal_top, n_balusters=24, rail_depth=0.22)
    # Retornos laterales de balaustrada en ambos costados del balcón (4 balaustres c/u)
    for side in (-1, 1):
        sx = side * (X_PORT_OUT - 0.10)
        rot = math.pi * 0.5
        mid_y = (y_bal_f + 0.14 + Y_CENT_FRONT) * 0.5
        half_span = abs(Y_CENT_FRONT - (y_bal_f + 0.14)) * 0.5
        build_balustrade_run(bm_bl_wh, bm_bl_wh,
                             sx - half_span, sx + half_span,
                             mid_y, Z_FLOOR2, z_bal_top,
                             n_balusters=4, rail_depth=0.20,
                             rot_z=rot, pivot=(sx, mid_y))

    # ------------------------------------------------------------------
    # 5. CUERPO CENTRAL DE 5 PAÑOS: MURO, PORTONES TALLADOS Y VENTANALES ALTOS
    # ------------------------------------------------------------------
    p_cent = "Fachada central de cinco paños y portones"
    bm_ce_cr = pc.get(p_cent, "estuco_crema", "building", "documented")
    bm_ce_oc = pc.get(p_cent, "ocre_moldura", "building", "documented")
    bm_ce_wh = pc.get(p_cent, "estuco_blanco", "building", "documented")

    p_cwin = "Ventanales superiores arqueados del cuerpo central"
    bm_cw_oc = pc.get(p_cwin, "ocre_moldura", "building", "documented")

    # Ejes exactos de los 5 paños centrales (verificado en crop_p1_center.jpg:
    # los 3 del pórtico en ±2.80 y 0.00; los 2 flanqueantes en ±6.15 con machón más ancho)
    central_bays = [
        (-6.15, -7.85, -4.60, True),   # Flanco izquierdo del cuerpo central (con balcón Julieta)
        (-2.80, -4.60, -1.40, False),  # Tramo izquierdo del pórtico
        ( 0.00, -1.40, +1.40, False),  # Tramo central axial
        (+2.80, +1.40, +4.60, False),  # Tramo derecho del pórtico
        (+6.15, +4.60, +7.85, True),   # Flanco derecho del cuerpo central (con balcón Julieta)
    ]

    wall_t = 0.52
    door_hw = 0.88
    win_hw = 0.84
    win_spring = 8.06
    win_rise = 0.40
    win_arch_in = segmental_arch_points(win_hw, win_spring, win_rise, segs=12)
    win_arch_mid = segmental_arch_points(win_hw + 0.13, win_spring, win_rise + 0.12, segs=12)
    win_arch_out = segmental_arch_points(win_hw + 0.24, win_spring, win_rise + 0.23, segs=12)

    for bx, x_l, x_r, is_flank in central_bays:
        # -- Planta baja: muro sólido perforado alrededor del vano del portón (z = Z_DECK..Z_FLOOR2)
        add_box_bounds(bm_ce_cr, x_l, bx - door_hw, Y_CENT_FRONT, Y_CENT_FRONT + wall_t, Z_DECK, Z_FLOOR2)
        add_box_bounds(bm_ce_cr, bx + door_hw, x_r, Y_CENT_FRONT, Y_CENT_FRONT + wall_t, Z_DECK, Z_FLOOR2)
        add_box_bounds(bm_ce_cr, bx - door_hw, bx + door_hw, Y_CENT_FRONT, Y_CENT_FRONT + wall_t, 4.88, Z_FLOOR2)

        # Recerco vertical ocre en los 2 paños flanqueantes (photo-1!)
        if is_flank:
            add_box_bounds(bm_ce_oc, bx - door_hw - 0.18, bx - door_hw + 0.02,
                           Y_CENT_FRONT - 0.10, Y_CENT_FRONT + 0.08, Z_DECK, 5.04)
            add_box_bounds(bm_ce_oc, bx + door_hw - 0.02, bx + door_hw + 0.18,
                           Y_CENT_FRONT - 0.10, Y_CENT_FRONT + 0.08, Z_DECK, 5.04)
            add_box_bounds(bm_ce_oc, bx - door_hw - 0.18, bx + door_hw + 0.18,
                           Y_CENT_FRONT - 0.12, Y_CENT_FRONT + 0.08, 4.86, 5.06)
            # Moldura horizontal de imposta / continuidad de cornisa del pórtico hacia las alas
            add_box_bounds(bm_ce_oc, x_l, x_r, Y_CENT_FRONT - 0.12, Y_CENT_FRONT + 0.08,
                           Z_FLOOR2 - 0.24, Z_FLOOR2 + 0.02)

        # Portón doble de madera tallada + dintel ocre + montante superior oscuro
        build_paneled_wood_door(
            pc, p_cent, bx, Y_CENT_FRONT + 0.28, Z_DECK, door_hw,
            z_door_top=3.54, z_lintel_top=4.14, z_transom_top=4.88,
            panel_rows=5, panel_cols=2, evidence="documented"
        )

        # -- Planta alta: muro perforado con vano en arco rebajado (Z_FLOOR2 .. Z_ARCH_WALL)
        # Construimos el tramo exactamente de x_l a x_r sin superposiciones
        # Jambas izquierda y derecha
        add_box_bounds(bm_ce_cr, x_l, bx - win_hw, Y_CENT_FRONT, Y_CENT_FRONT + wall_t, Z_FLOOR2, win_spring)
        add_box_bounds(bm_ce_cr, bx + win_hw, x_r, Y_CENT_FRONT, Y_CENT_FRONT + wall_t, Z_FLOOR2, win_spring)
        # Enjutas izquierda y derecha sobre el arco rebajado
        mid = len(win_arch_in) // 2
        sp_l = [(x_l - bx, win_spring)] + win_arch_in[:mid + 1] + [(0.0, Z_ARCH_WALL), (x_l - bx, Z_ARCH_WALL)]
        sp_r = [(0.0, Z_ARCH_WALL)] + win_arch_in[mid:] + [(x_r - bx, win_spring), (x_r - bx, Z_ARCH_WALL)]
        add_prism_xz(bm_ce_cr, sp_l, Y_CENT_FRONT, Y_CENT_FRONT + wall_t, cx=bx)
        add_prism_xz(bm_ce_cr, sp_r, Y_CENT_FRONT, Y_CENT_FRONT + wall_t, cx=bx)

        # Recerco doble moldurado amarillo ocre en arco rebajado (firma visual de photo-1!)
        add_arch_band(bm_cw_oc, bx, Y_CENT_FRONT - 0.07, Y_CENT_FRONT + 0.08, Z_FLOOR2,
                      win_arch_in, win_arch_mid)
        add_arch_band(bm_cw_oc, bx, Y_CENT_FRONT - 0.13, Y_CENT_FRONT + 0.02, Z_FLOOR2,
                      win_arch_mid, win_arch_out)

        # Ventanal francés alto de madera oscura reticular profundamente rehundido
        build_arched_french_window(
            pc, p_cwin, bx, Y_CENT_FRONT + 0.30, Z_FLOOR2, win_hw,
            win_spring, win_arch_in, rows=4, cols=4, evidence="documented"
        )

        # Balaustrada Julieta individual rehundida en los 2 ventanales flanqueantes (photo-2!)
        if is_flank:
            build_balustrade_run(
                bm_ce_wh, bm_ce_wh,
                bx - win_hw + 0.03, bx + win_hw - 0.03,
                Y_CENT_FRONT + 0.12, Z_FLOOR2 + 0.02, Z_FLOOR2 + 0.90,
                n_balusters=6, rail_depth=0.18
            )

    # Pilastras verticales de articulación en los bordes del cuerpo central (X = ±7.85)
    for side in (-1, 1):
        px = side * X_CENT_OUT
        add_box_bounds(bm_ce_cr, px - 0.24, px + 0.24, Y_CENT_FRONT - 0.08, Y_WING_FRONT + 0.56,
                       Z_DECK, Z_ARCH_WALL)
        add_box_bounds(bm_ce_oc, px - 0.28, px + 0.28, Y_CENT_FRONT - 0.12, Y_WING_FRONT + 0.06,
                       Z_FLOOR2 - 0.26, Z_FLOOR2 + 0.04)

    # ------------------------------------------------------------------
    # 6. ALAS LATERALES DE LOGGIAS / ARQUERÍAS PROFUNDAS (3 GRANDES ARCOS C/U!)
    # ------------------------------------------------------------------
    # Ejes de los 3 grandes arcos por ala: ±9.65, ±12.90, ±16.15 (paso 3.25 m, luz 2.30 m)
    wing_bay_centers = [9.65, 12.90, 16.15]
    bay_hw = 1.625   # 3.25 / 2
    open_hw = 1.15   # 2.30 m luz libre de cada gran arco de medio punto

    p_gal_int = "Galería interior y carpintería de loggias"

    for side, p_wing in [(-1, "Loggia lateral occidental de grandes arcos"),
                         (+1, "Loggia lateral oriental de grandes arcos")]:
        bm_w_cr = pc.get(p_wing, "estuco_crema", "building", "documented")
        bm_w_oc = pc.get(p_wing, "ocre_moldura", "building", "documented")

        for c_abs in wing_bay_centers:
            cx_a = side * c_abs
            build_giant_arch_loggia_bay(
                pc, p_wing, p_gal_int,
                cx_a, Y_WING_FRONT, Z_DECK, Z_FLOOR2, Z_ARCH_WALL,
                bay_hw, open_hw, Y_LOGGIA_DEP, evidence="documented"
            )

        # Machón macizo de esquina (X = ±17.775 .. ±18.65 -> sólido y majestuoso, photo-2!)
        xa = side * 17.775
        xb = side * X_WING_OUT
        x_lo, x_hi = min(xa, xb), max(xa, xb)
        add_box_bounds(bm_w_cr, x_lo, x_hi, Y_WING_FRONT, Y_WING_FRONT + 1.38, Z_DECK, Z_ARCH_WALL)
        # Bandas molduradas ocre envolviendo la esquina
        add_box_bounds(bm_w_oc, x_lo - 0.06, x_hi + 0.06, Y_WING_FRONT - 0.10, Y_WING_FRONT + 1.40,
                       Z_FLOOR2 - 0.28, Z_FLOOR2 + 0.04)
        add_box_bounds(bm_w_oc, x_lo - 0.06, x_hi + 0.06, Y_WING_FRONT - 0.10, Y_WING_FRONT + 1.40,
                       7.26, 7.46)
        # Tramo de empalme limpio entre X_CENT_OUT (7.85) y el primer arco (9.65 - 1.625 = 8.025)
        xe0, xe1 = min(side * X_CENT_OUT, side * 8.025), max(side * X_CENT_OUT, side * 8.025)
        add_box_bounds(bm_w_cr, xe0, xe1, Y_WING_FRONT, Y_WING_FRONT + Y_LOGGIA_DEP + 0.42,
                       Z_DECK, Z_ARCH_WALL)

    # ------------------------------------------------------------------
    # 7. COSTADO ORIENTAL DOCUMENTADO (+X, photo-2) Y COSTADO OCCIDENTAL SIMÉTRICO (-X)
    # ------------------------------------------------------------------
    # En photo-2 se observan claramente los grandes arcos girando por el costado derecho (+X)
    # con sus balaustradas, ventanales altos y medallones ovales en el friso.
    # Dos grandes arcos en la mitad delantera del costado (Y = -3.025 y Y = +0.225);
    # el tramo trasero (Y = +1.85 .. +8.00) queda sobrio y neutro como inferred.
    side_bay_ys = [-3.025, +0.225]

    for side, p_flank, p_flank_int, ev in [
        (+1, "Costado oriental documentado de arcos y medallones", p_gal_int, "documented"),
        (-1, "Costado occidental simétrico inferido", "Galería interior occidental inferida", "inferred"),
    ]:
        rot_s = math.pi * 0.5 if side > 0 else -math.pi * 0.5
        x_flank = side * X_WING_OUT
        for by in side_bay_ys:
            # Construimos en coordenadas locales centradas en (x_flank, by) y rotamos ±90° en Z
            # Con rot_z = +pi/2: local -Y apunta hacia +X (costado derecho mirando hacia afuera!).
            # Con rot_z = -pi/2: local -Y apunta hacia -X (costado izquierdo mirando hacia afuera!).
            build_giant_arch_loggia_bay(
                pc, p_flank, p_flank_int,
                x_flank, by, Z_DECK, Z_FLOOR2, Z_ARCH_WALL,
                bay_hw, open_hw, Y_LOGGIA_DEP,
                rot_z=rot_s, pivot=(x_flank, by), evidence=ev
            )

    # ------------------------------------------------------------------
    # 8. ENTABLAMENTO SUPERIOR CONTINUO, INSCRIPCIÓN «UNIVERSIDAD del ATLANTICO»,
    #    MEDALLONES OVALES Y CORNISA ESCALONADA OCRE (photo-1 y photo-2)
    # ------------------------------------------------------------------
    p_ent = "Entablamento superior, medallones e inscripción Universidad"
    bm_en_cr = pc.get(p_ent, "estuco_crema", "building", "documented")
    bm_en_oc = pc.get(p_ent, "ocre_moldura", "building", "documented")
    bm_en_os = pc.get(p_ent, "ocre_oscuro", "building", "documented")
    bm_en_wh = pc.get(p_ent, "estuco_blanco", "building", "documented")
    bm_en_br = pc.get(p_ent, "bronce_osc", "building", "documented")

    # Resalto sutil del friso central (alineado con Y_CENT_FRONT) + cuerpo continuo perimetral
    # 8a. Arquitrabe ocre inferior continuo alrededor de todo el edificio
    add_box_bounds(bm_en_oc, -X_WING_OUT - 0.14, X_WING_OUT + 0.14,
                   Y_WING_FRONT - 0.16, Y_BACK + 0.14, Z_ARCH_WALL, Z_FRIEZE_BOT, bevel=0.015)
    add_box_bounds(bm_en_oc, -X_CENT_OUT - 0.08, X_CENT_OUT + 0.08,
                   Y_CENT_FRONT - 0.14, Y_WING_FRONT + 0.02, Z_ARCH_WALL, Z_FRIEZE_BOT, bevel=0.015)

    # 8b. Friso monumental crema continuo (Z = 9.40 .. 10.35)
    add_box_bounds(bm_en_cr, -X_WING_OUT, X_WING_OUT,
                   Y_WING_FRONT, Y_BACK, Z_FRIEZE_BOT, Z_FRIEZE_TOP)
    add_box_bounds(bm_en_cr, -X_CENT_OUT, X_CENT_OUT,
                   Y_CENT_FRONT, Y_WING_FRONT + 0.04, Z_FRIEZE_BOT, Z_FRIEZE_TOP)

    # 8c. Inscripción monumental «UNIVERSIDAD del ATLANTICO» exactamente centrada en X = 0 (photo-1!)
    z_txt = Z_FRIEZE_BOT + 0.18
    # Anchos exactos: UNIVERSIDAD (5.47 m) + gap (0.55) + del (0.754 m) + gap (0.55) + ATLANTICO (4.41 m) = 11.734 m
    add_relief_text(bm_en_br, "UNIVERSIDAD", -3.13, Y_CENT_FRONT, z_txt,
                    char_h=0.56, char_w=0.41, spacing=0.12, stroke_w=0.072, depth=0.05)
    add_relief_text(bm_en_br, "del", +0.53, Y_CENT_FRONT, z_txt,
                    char_h=0.46, char_w=0.29, spacing=0.09, stroke_w=0.058, depth=0.05)
    add_relief_text(bm_en_br, "ATLANTICO", +3.66, Y_CENT_FRONT, z_txt,
                    char_h=0.56, char_w=0.41, spacing=0.12, stroke_w=0.072, depth=0.05)

    # 8d. Medallones ovales moldeados en el friso sobre cada gran arco (6 frontales + 4 laterales!)
    z_med = (Z_FRIEZE_BOT + Z_FRIEZE_TOP) * 0.5
    for side in (-1, 1):
        for c_abs in wing_bay_centers:
            build_oval_medallion(pc, p_ent, side * c_abs, Y_WING_FRONT, z_med, evidence="documented")
    # Medallones sobre los arcos laterales
    for side, p_med, ev in (
        (+1, p_ent, "documented"),
        (-1, "Medallones laterales occidentales inferidos", "inferred"),
    ):
        rot_s = math.pi * 0.5 if side > 0 else -math.pi * 0.5
        x_flank = side * X_WING_OUT
        for by in side_bay_ys:
            build_oval_medallion(pc, p_med, x_flank, by, z_med,
                                 rot_z=rot_s, pivot=(x_flank, by), evidence=ev)

    # 8e. Gran cornisa escalonada amarillo ocre envolviendo las cuatro fachadas (photo-1 y photo-2!)
    cornice_tiers = [
        (Z_FRIEZE_TOP,        Z_FRIEZE_TOP + 0.15, 0.15, bm_en_oc),  # moldura de asiento ocre
        (Z_FRIEZE_TOP + 0.15, Z_FRIEZE_TOP + 0.34, 0.30, bm_en_os),  # gola sombreada profunda
        (Z_FRIEZE_TOP + 0.34, Z_FRIEZE_TOP + 0.56, 0.48, bm_en_oc),  # corona principal volada ocre
        (Z_FRIEZE_TOP + 0.56, Z_CORN_TOP,          0.54, bm_en_wh),  # fascia blanca bajo la teja
    ]
    for z0_c, z1_c, proj, bm_c in cornice_tiers:
        add_box_bounds(bm_c, -X_WING_OUT - proj, X_WING_OUT + proj,
                       Y_WING_FRONT - proj - 0.14, Y_BACK + proj, z0_c, z1_c)

    # Remate central moldurado del parapeto de inscripción sobre los 5 paños centrales (discreto y clásico)
    add_box_bounds(bm_en_oc, -X_CENT_OUT - 0.24, X_CENT_OUT + 0.24,
                   Y_CENT_FRONT - 0.48, Y_WING_FRONT + 0.10, Z_CORN_TOP - 0.12, Z_CORN_TOP + 0.10)
    add_box_bounds(bm_en_wh, -X_CENT_OUT - 0.30, X_CENT_OUT + 0.30,
                   Y_CENT_FRONT - 0.52, Y_WING_FRONT + 0.14, Z_CORN_TOP + 0.08, Z_CORN_TOP + 0.17)

    # ------------------------------------------------------------------
    # 9. CUBIERTA ESPAÑOLA DE TEJA A CUATRO AGUAS (photo-1 y photo-2)
    # ------------------------------------------------------------------
    p_roof = "Cubierta de teja española a cuatro aguas"
    build_hipped_terracotta_roof(
        pc, p_roof,
        -X_WING_OUT - 0.62, X_WING_OUT + 0.62,
        Y_WING_FRONT - 0.64, Y_BACK + 0.62,
        Z_ROOF_EAVE, Z_ROOF_RIDGE, evidence="documented"
    )

    # ------------------------------------------------------------------
    # 10. NÚCLEO INTERNO, FACHADA POSTERIOR Y RETORNOS TRASEROS INFERIDOS
    # ------------------------------------------------------------------
    p_rear = "Fachada posterior y retornos traseros inferidos"
    bm_re_mu = pc.get(p_rear, "muro_inferido", "building", "inferred")
    bm_re_oc = pc.get(p_rear, "ocre_moldura", "building", "inferred")
    bm_re_vi = pc.get(p_rear, "vidrio", "building", "inferred")
    bm_re_ma = pc.get(p_rear, "madera", "building", "inferred")

    # Masa central hermética detrás de los vanos frontales y loggias laterales
    # (arranca detrás de todos los huecos frontales y de las galerías laterales)
    add_box_bounds(bm_re_mu, -(X_WING_OUT - Y_LOGGIA_DEP - 0.36), +(X_WING_OUT - Y_LOGGIA_DEP - 0.36),
                   Y_WING_FRONT + Y_LOGGIA_DEP + 0.36, Y_BACK, Z_DECK, Z_ARCH_WALL)
    # Cierre sólido de los tramos traseros de ambos costados (Y = +1.85 .. Y_BACK)
    for side in (-1, 1):
        xa = side * (X_WING_OUT - Y_LOGGIA_DEP - 0.42)
        xb = side * X_WING_OUT
        x_lo, x_hi = min(xa, xb), max(xa, xb)
        add_box_bounds(bm_re_mu, x_lo, x_hi, +1.85, Y_BACK, Z_DECK, Z_ARCH_WALL)
        # Banda de entrepiso sobria en los tramos traseros de costado
        add_box_bounds(bm_re_oc, x_lo - 0.05, x_hi + 0.05, +1.85, Y_BACK + 0.05,
                       Z_FLOOR2 - 0.26, Z_FLOOR2 + 0.02)
        # Dos vanos simplificados enmarcados en el tramo trasero lateral (sobrios y neutros, evidence=inferred)
        for by_r in (+3.65, +6.15):
            for z_lo, z_hi in ((1.45, 4.25), (6.15, 8.30)):
                x_face = side * X_WING_OUT
                # Marco perimetral ocre discreto + vidrio + carpintería simple en cruz
                add_box_bounds(bm_re_oc, min(x_face, x_face + side * 0.05), max(x_face, x_face + side * 0.05),
                               by_r - 0.84, by_r + 0.84, z_lo - 0.10, z_lo + 0.04)
                add_box_bounds(bm_re_oc, min(x_face, x_face + side * 0.05), max(x_face, x_face + side * 0.05),
                               by_r - 0.84, by_r + 0.84, z_hi - 0.04, z_hi + 0.10)
                add_box_bounds(bm_re_oc, min(x_face, x_face + side * 0.05), max(x_face, x_face + side * 0.05),
                               by_r - 0.84, by_r - 0.72, z_lo, z_hi)
                add_box_bounds(bm_re_oc, min(x_face, x_face + side * 0.05), max(x_face, x_face + side * 0.05),
                               by_r + 0.72, by_r + 0.84, z_lo, z_hi)
                add_box_bounds(bm_re_vi, min(x_face, x_face + side * 0.03), max(x_face, x_face + side * 0.03),
                               by_r - 0.72, by_r + 0.72, z_lo + 0.04, z_hi - 0.04)
                add_box_bounds(bm_re_ma, min(x_face, x_face + side * 0.055), max(x_face, x_face + side * 0.055),
                               by_r - 0.035, by_r + 0.035, z_lo + 0.04, z_hi - 0.04)
                z_mid = (z_lo + z_hi) * 0.5
                add_box_bounds(bm_re_ma, min(x_face, x_face + side * 0.055), max(x_face, x_face + side * 0.055),
                               by_r - 0.72, by_r + 0.72, z_mid - 0.03, z_mid + 0.03)

    # Fachada posterior neutra (Y = Y_BACK): imposta horizontal + ritmo sobrio de vanos simples enmarcados
    add_box_bounds(bm_re_oc, -X_WING_OUT - 0.06, X_WING_OUT + 0.06,
                   Y_BACK - 0.04, Y_BACK + 0.08, Z_FLOOR2 - 0.26, Z_FLOOR2 + 0.02)
    rear_bays = [-15.0, -11.25, -7.5, -3.75, 0.0, 3.75, 7.5, 11.25, 15.0]
    for rx in rear_bays:
        for z_lo, z_hi in ((1.45, 4.25), (6.15, 8.30)):
            add_box_bounds(bm_re_oc, rx - 0.84, rx + 0.84, Y_BACK, Y_BACK + 0.05, z_lo - 0.10, z_lo + 0.04)
            add_box_bounds(bm_re_oc, rx - 0.84, rx + 0.84, Y_BACK, Y_BACK + 0.05, z_hi - 0.04, z_hi + 0.10)
            add_box_bounds(bm_re_oc, rx - 0.84, rx - 0.72, Y_BACK, Y_BACK + 0.05, z_lo, z_hi)
            add_box_bounds(bm_re_oc, rx + 0.72, rx + 0.84, Y_BACK, Y_BACK + 0.05, z_lo, z_hi)
            add_box_bounds(bm_re_vi, rx - 0.72, rx + 0.72, Y_BACK, Y_BACK + 0.03, z_lo + 0.04, z_hi - 0.04)
            add_box_bounds(bm_re_ma, rx - 0.035, rx + 0.035, Y_BACK, Y_BACK + 0.055, z_lo + 0.04, z_hi - 0.04)
            z_mid = (z_lo + z_hi) * 0.5
            add_box_bounds(bm_re_ma, rx - 0.72, rx + 0.72, Y_BACK, Y_BACK + 0.055, z_mid - 0.03, z_mid + 0.03)

    # Cierre sólido de los techos interiores bajo la cubierta a cuatro aguas (evita vacíos al mirar arriba)
    add_box_bounds(bm_re_mu, -X_WING_OUT + 0.06, X_WING_OUT - 0.06,
                   Y_WING_FRONT + 0.06, Y_BACK - 0.06, Z_CORN_TOP - 0.20, Z_ROOF_EAVE + 0.04)

    # ------------------------------------------------------------------
    # 11. JARDÍN FRONTAL, SENDERO ADOQUINADO Y BORDILLOS (role="context")
    # ------------------------------------------------------------------
    p_ctx = "Jardín frontal, sendero adoquinado y bordillos"
    bm_cx_ja = pc.get(p_ctx, "jardin", "context", "documented")
    bm_cx_se = pc.get(p_ctx, "sendero", "context", "documented")
    bm_cx_bo = pc.get(p_ctx, "piedra_zocalo", "context", "documented")

    X_SITE = 21.80
    Y_SITE_F = -18.40
    Y_SITE_B = +10.20

    # Base perimetral continua del jardín apoyada exactamente en Z = 0.00
    add_box_bounds(bm_cx_ja, -X_SITE, X_SITE, Y_SITE_F, Y_SITE_B, 0.0, 0.055)

    # Sendero axial adoquinado central hacia la escalinata del pórtico (photo-1!)
    add_box_bounds(bm_cx_se, -3.35, +3.35, Y_SITE_F, -9.62, 0.0, 0.085)
    # Franja central guía clara del sendero adoquinado (visible en photo-1)
    add_box_bounds(bm_cx_bo, -0.42, +0.42, Y_SITE_F + 0.04, -9.66, 0.06, 0.095)
    # Bordillos laterales limpios flanqueando el sendero axial
    for side in (-1, 1):
        bx0 = side * 3.35
        bx1 = side * 3.60
        add_box_bounds(bm_cx_bo, min(bx0, bx1), max(bx0, bx1), Y_SITE_F, -10.85, 0.0, 0.115, bevel=0.01)

    # Paseo transversal delantero y explanada frente al edificio (photo-1 y photo-2)
    add_box_bounds(bm_cx_se, -X_WING_OUT - 1.20, X_WING_OUT + 1.20, -10.85, Y_WING_FRONT + 0.10, 0.0, 0.08)
    # Sendero perimetral discreto bordeando los costados y la parte trasera
    add_box_bounds(bm_cx_se, -X_WING_OUT - 1.20, -X_WING_OUT - 0.05, Y_WING_FRONT, Y_BACK + 1.20, 0.0, 0.075)
    add_box_bounds(bm_cx_se, +X_WING_OUT + 0.05, +X_WING_OUT + 1.20, Y_WING_FRONT, Y_BACK + 1.20, 0.0, 0.075)
    add_box_bounds(bm_cx_se, -X_WING_OUT - 1.20, +X_WING_OUT + 1.20, Y_BACK + 0.05, Y_BACK + 1.20, 0.0, 0.075)

    # Bordillos bajos interiores delimitando los dos prados frontales junto al paseo (photo-1)
    for side in (-1, 1):
        xa = side * 3.60
        xb = side * (X_WING_OUT + 1.20)
        add_box_bounds(bm_cx_bo, min(xa, xb), max(xa, xb), -11.05, -10.85, 0.0, 0.11)
        x_edge = side * (X_WING_OUT + 1.20)
        add_box_bounds(bm_cx_bo, x_edge - 0.10, x_edge + 0.10, -11.05, Y_BACK + 1.20, 0.0, 0.11)

    # Bordillo perimetral bajo enmarcando la base del jardín de exhibición
    curb_w = 0.24
    add_box_bounds(bm_cx_bo, -X_SITE, -X_SITE + curb_w, Y_SITE_F, Y_SITE_B, 0.0, 0.13)
    add_box_bounds(bm_cx_bo, X_SITE - curb_w, X_SITE, Y_SITE_F, Y_SITE_B, 0.0, 0.13)
    add_box_bounds(bm_cx_bo, -X_SITE + curb_w, -3.60, Y_SITE_F, Y_SITE_F + curb_w, 0.0, 0.13)
    add_box_bounds(bm_cx_bo, +3.60, X_SITE - curb_w, Y_SITE_F, Y_SITE_F + curb_w, 0.0, 0.13)
    add_box_bounds(bm_cx_bo, -X_SITE + curb_w, X_SITE - curb_w, Y_SITE_B - curb_w, Y_SITE_B, 0.0, 0.13)

    return pc


def align_hip_roof_terracotta_uvs(objs, scale=0.45):
    """Orienta las UVs de la cubierta de teja a cuatro aguas para que las hiladas
    de teja española corran siempre en el sentido de la pendiente en los 4 faldones.
    """
    for obj in objs:
        if obj.type != 'MESH' or not obj.data.materials:
            continue
        if obj.data.materials[0].name != "mat-teja":
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        uv_layer = bm.loops.layers.uv.verify()
        for f in bm.faces:
            n = f.normal
            # Si la pendiente cae hacia ±X (faldones laterales), intercambiar (U, V)
            if abs(n.x) > abs(n.y) and n.z > 0.1:
                for loop in f.loops:
                    co = loop.vert.co
                    loop[uv_layer].uv = (co.y * scale, co.x * scale)
            elif n.z > 0.1:
                for loop in f.loops:
                    co = loop.vert.co
                    loop[uv_layer].uv = (co.x * scale, co.y * scale)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB / .BLEND
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit(
            "Uso: blender -b --factory-startup --python bellas-artes.py -- <salida.glb> [--save-blend <ruta.blend>]"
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

    pc = build_bellas_artes()
    objs = pc.build_objects(scene, materials)

    # Verificar apoyo exacto en Z = 0
    min_z = min(v.co.z for o in objs for v in o.data.vertices)
    if abs(min_z) > 1e-4:
        for o in objs:
            for v in o.data.vertices:
                v.co.z -= min_z
            o.data.update()
        min_z = min(v.co.z for o in objs for v in o.data.vertices)

    # Aplicar librería PBR CC0 compartida + UVs métricos + alineación de tejas en 4 aguas
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from pbr_lib import upgrade_objects_to_pbr
    upgrade_objects_to_pbr(objs, palette_spec=PALETTE_SPEC)
    align_hip_roof_terracotta_uvs(objs, scale=0.45)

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
