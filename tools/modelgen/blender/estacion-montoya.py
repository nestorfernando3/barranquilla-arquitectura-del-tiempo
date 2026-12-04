"""
Generador Blender (bpy + bmesh) de la Estación Montoya (Estación del Ferrocarril de Bolívar)
para Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons):
- photo-1.jpg: Jdvillalobos, CC BY 3.0 (costado corto, esquina ochavada, bajante en Y y escalera)
- photo-2.jpg: Jdvillalobos, CC BY 3.0 (fachada larga con rótulo ESTACION MONTOYA, balcón corrido,
  marquesinas rojas sobre ménsulas de hierro forjado y hastial triangular con mirador)

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Fachada larga principal mirando hacia Blender -Y -> glTF +Z (frontAxis="+z").
- Costado corto hacia Blender +X -> glTF +X; esquina ochavada integrada en (+X, -Y) bajo la
  cubierta principal a cuatro aguas (sin torre octogonal ni techo cónico).
- Fachadas no fotografiadas (-X y +Y en Blender = -X y -Z en glTF) limpias, arquitectónicas
  y simplificadas con evidence="inferred".
- Base del edificio y plaza de ladrillo apoyados exactamente en Z = 0.
- Cada objeto de malla lleva exactamente un material, transformación identidad,
  nombre semántico "estacion-montoya · <parte>" y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python estacion-montoya.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector

SLUG = "estacion-montoya"
DISPLAY_NAME = "Estación Montoya"

# ==============================================================================
# PALETA PBR (calibrada para texturas CC0 en tools/modelgen/blender/textures/)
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


# Nota: brick_diff.jpg ya posee coloración de ladrillo histórico (~0.45 lum media),
# por eso su factor de tinte es marfil cálido muy claro para lograr el ladrillo
# arenoso-crema visible en photo-1 y photo-2 sin oscurecerlo.
PALETTE = {
    "ladrillo":         ("#fff9ee", 0.88, 0.01),  # ladrillo histórico cálido y luminoso de muros
    "ladrillo_mold":    ("#f4e2c7", 0.86, 0.01),  # impostas y filetes de ladrillo
    "sillar":           ("#eedaa0", 0.82, 0.02),  # sillares alternados, recercos y cornisas caliza crema
    "sillar_claro":     ("#f3e7c4", 0.80, 0.02),  # piedra clara de juntas de plaza y basamento
    "techo_rojo":       ("#a6493f", 0.68, 0.10),  # cubierta metálica acanalada rojo óxido/terracota mate
    "marquesina_roja":  ("#c6513e", 0.58, 0.14),  # marquesinas metálicas acanaladas rojo terracota
    "alero_osc":        ("#222629", 0.68, 0.14),  # aleros profundos, tapajuntas, canaletas y plafón oscuro
    "hierro":           ("#1c1f22", 0.38, 0.76),  # hierro forjado negro (balcones, ménsulas, cumbrera, bajantes)
    "madera_verde":     ("#189672", 0.58, 0.04),  # carpintería de madera pintada verde turquesa
    "madera_verde_osc": ("#10664e", 0.68, 0.03),  # lamas de celosía, entrepaños y ranuras verdes oscuras
    "vidrio":           ("#162327", 0.14, 0.22),  # vidrio oscuro reflectante interior (sin ruido)
    "rotulo_fondo":     ("#b2a185", 0.80, 0.03),  # placa rebajada arenisca del rótulo ESTACION MONTOYA
    "rotulo_letra":     ("#3e2b1f", 0.44, 0.44),  # marco y bloques escultóricos bronce oscuro del rótulo
    "plaza_ladrillo":   ("#bf8167", 0.90, 0.01),  # pavimento de ladrillo cálido de la plaza (contexto)
}

PALETTE_SPEC = {
    "mat-ladrillo":         ("brick",      0.48),
    "mat-ladrillo_mold":    ("brick",      0.38),
    "mat-sillar":           ("stone",      0.44),
    "mat-sillar_claro":     ("stone",      0.36),
    "mat-techo_rojo":       ("corrugated", 0.64),
    "mat-marquesina_roja":  ("corrugated", 0.64),
    "mat-alero_osc":        ("wood",       0.32),
    "mat-hierro":           ("metal",      0.22),
    "mat-madera_verde":     ("wood",       0.42),
    "mat-madera_verde_osc": ("wood",       0.45),
    "mat-vidrio":           (None,         0.00),
    "mat-rotulo_fondo":     ("stone",      0.32),
    "mat-rotulo_letra":     ("metal",      0.26),
    "mat-plaza_ladrillo":   ("paving",     0.54),
}


# ==============================================================================
# UTILIDADES BMESH Y COLECTOR SEMÁNTICO (REUTILIZADO DE IGLESIA-SAN-NICOLAS)
# ==============================================================================

class PartCollector:
    """Agrupa bmeshes por (nombre_semántico, material, role, evidence).
    Cada grupo produce un único objeto Blender de un solo material con matriz identidad
    y normales verificadas hacia afuera.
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
        for part_name, mat_key, _, _ in self.buckets:
            part_mat_counts[part_name] = part_mat_counts.get(part_name, 0) + 1

        mat_labels = {
            "ladrillo": "ladrillo",
            "ladrillo_mold": "imposta ladrillo",
            "sillar": "piedra crema",
            "sillar_claro": "juntas claras",
            "techo_rojo": "cubierta roja",
            "marquesina_roja": "lámina acanalada roja",
            "alero_osc": "alero oscuro",
            "hierro": "hierro forjado",
            "madera_verde": "madera turquesa",
            "madera_verde_osc": "lamas turquesa",
            "vidrio": "vidrio oscuro",
            "rotulo_fondo": "placa rótulo",
            "rotulo_letra": "relieve bronce",
            "plaza_ladrillo": "pavimento ladrillo",
        }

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
    """Copia geometría de src a dst (indexando vmap por BMVert) y libera src."""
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


def add_box(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, bevel=0.0):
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
    if abs(rot_z) > 1e-7:
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    bmesh.ops.translate(tmp, vec=(cx, cy, cz), verts=tmp.verts)
    _merge_bmesh(bm, tmp, smooth=False)


def add_box_bounds(bm, x0, x1, y0, y1, z0, z1, bevel=0.0):
    add_box(bm, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5,
            abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), bevel=bevel)


def add_prism_xy(bm, pts_xy, z0, z1, smooth_sides=False):
    """Extruye un polígono 2D (x, y) verticalmente desde z0 hasta z1."""
    if len(pts_xy) < 3 or abs(z1 - z0) <= 1e-5:
        return
    if z0 > z1:
        z0, z1 = z1, z0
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
        fs = tmp.faces.new((bot[i], bot[ni], top[ni], top[i]))
        fs.smooth = smooth_sides
    _merge_bmesh(bm, tmp)


def add_frustum_xy(bm, bot_xy, z0, top_xy, z1, smooth_sides=False):
    """Conecta dos polígonos 2D correspondientes (mismo N, CCW) en z0 y z1 en un tronco sólido cerrado."""
    assert len(bot_xy) == len(top_xy) and len(bot_xy) >= 3
    if z0 > z1:
        z0, z1 = z1, z0
        bot_xy, top_xy = top_xy, bot_xy
    n = len(bot_xy)
    tmp = bmesh.new()
    bot = [tmp.verts.new((x, y, z0)) for x, y in bot_xy]
    top = [tmp.verts.new((x, y, z1)) for x, y in top_xy]
    tmp.faces.new(list(reversed(bot))).smooth = False
    tmp.faces.new(top).smooth = False
    for i in range(n):
        ni = (i + 1) % n
        fs = tmp.faces.new((bot[i], bot[ni], top[ni], top[i]))
        fs.smooth = smooth_sides
    _merge_bmesh(bm, tmp)


def add_slab_3d(bm, top_pts, thickness=0.14, smooth=False):
    """Construye una losa/faldón sólido cerrado a partir de un polígono 3D convexo/planar `top_pts`
    (ordenado CCW visto desde arriba, +Z) extruido verticalmente hacia abajo `thickness` metros.
    """
    n = len(top_pts)
    if n < 3 or thickness <= 1e-5:
        return
    # Verificar orientación en XY (CCW desde +Z)
    area = 0.0
    for i in range(n):
        p0 = top_pts[i]
        p1 = top_pts[(i + 1) % n]
        area += p0[0] * p1[1] - p1[0] * p0[1]
    pts = list(top_pts) if area > 0 else list(reversed(top_pts))

    tmp = bmesh.new()
    top = [tmp.verts.new((x, y, z)) for x, y, z in pts]
    bot = [tmp.verts.new((x, y, z - thickness)) for x, y, z in pts]
    tmp.faces.new(top).smooth = smooth
    tmp.faces.new(list(reversed(bot))).smooth = smooth
    for i in range(n):
        ni = (i + 1) % n
        tmp.faces.new((bot[i], bot[ni], top[ni], top[i])).smooth = False
    _merge_bmesh(bm, tmp)


def add_cyl_pts(bm, p0, p1, r0, r1=None, segs=12, smooth=True):
    """Cilindro o tronco cerrado entre dos puntos 3D cualesquiera p0 -> p1."""
    if r1 is None:
        r1 = r0
    v0 = Vector(p0)
    v1 = Vector(p1)
    axis = v1 - v0
    length = axis.length
    if length <= 1e-5 or max(r0, r1) <= 1e-5:
        return
    u_dir = axis / length
    ref = Vector((0.0, 0.0, 1.0)) if abs(u_dir.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    t1 = u_dir.cross(ref).normalized()
    t2 = u_dir.cross(t1).normalized()

    tmp = bmesh.new()
    ring0 = []
    ring1 = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        radial = t1 * ca + t2 * sa
        ring0.append(tmp.verts.new(v0 + radial * r0))
        ring1.append(tmp.verts.new(v1 + radial * r1))
    tmp.faces.new(list(reversed(ring0))).smooth = False
    tmp.faces.new(ring1).smooth = False
    for i in range(segs):
        ni = (i + 1) % segs
        f = tmp.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i]))
        f.smooth = smooth
    _merge_bmesh(bm, tmp)


# ==============================================================================
# SISTEMA DE COORDENADAS LOCALES POR FACHADA (RIGID BODY, DET = +1)
# ==============================================================================

class FaceFrame:
    """Marco ortonormal de fachada en Blender (X, Y, Z):
    - u: horizontal izquierda->derecha mirando el muro desde afuera.
    - d: proyección hacia afuera del muro (d > 0 sobresale; d < 0 entra al muro).
    - z: vertical arriba (+Z).
    Garantiza determinante +1 para cualquier orientación theta.
    """

    def __init__(self, ox, oy, theta):
        self.ox = ox
        self.oy = oy
        self.theta = theta
        self.ct = math.cos(theta)
        self.st = math.sin(theta)
        # Tangente T = (ct, st), Normal exterior N = (st, -ct)
        self.rot_mat = Matrix.Rotation(theta, 3, 'Z')

    def pt(self, u, d, z):
        wx = self.ox + u * self.ct + d * self.st
        wy = self.oy + u * self.st - d * self.ct
        return Vector((wx, wy, z))

    def _finish_local(self, dst, tmp, smooth=None):
        """Transforma bmesh construido en coordenadas locales (u, y_loc=-d, z) a mundo."""
        if abs(self.theta) > 1e-7:
            bmesh.ops.rotate(tmp, cent=(0.0, 0.0, 0.0), matrix=self.rot_mat, verts=tmp.verts)
        bmesh.ops.translate(tmp, vec=(self.ox, self.oy, 0.0), verts=tmp.verts)
        _merge_bmesh(dst, tmp, smooth=smooth)

    def box(self, bm, u0, u1, d_in, d_out, z0, z1, bevel=0.0):
        """Caja alineada a la fachada: u in [u0,u1], d in [d_in, d_out] (positivo hacia afuera)."""
        if u0 > u1:
            u0, u1 = u1, u0
        if d_in > d_out:
            d_in, d_out = d_out, d_in
        if z0 > z1:
            z0, z1 = z1, z0
        su, sd, sz = u1 - u0, d_out - d_in, z1 - z0
        if su <= 1e-5 or sd <= 1e-5 or sz <= 1e-5:
            return
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=(su, sd, sz), verts=tmp.verts)
        if bevel > 0.0:
            b = min(bevel, su * 0.25, sd * 0.25, sz * 0.25)
            if b > 1e-4:
                bmesh.ops.bevel(
                    tmp, geom=list(tmp.edges), offset=b, offset_type='OFFSET',
                    segments=1, profile=0.5, affect='EDGES', clamp_overlap=True
                )
        # y_loc = -d => centro en y_loc = -(d_in + d_out) * 0.5
        bmesh.ops.translate(tmp, vec=((u0 + u1) * 0.5, -(d_in + d_out) * 0.5, (z0 + z1) * 0.5), verts=tmp.verts)
        self._finish_local(bm, tmp, smooth=False)

    def prism_uz(self, bm, pts_uz, d_in, d_out, smooth_sides=False):
        """Extruye polígono 2D (u, z) entre d_in y d_out (d_out > d_in hacia afuera)."""
        if len(pts_uz) < 3 or abs(d_out - d_in) <= 1e-5:
            return
        if d_in > d_out:
            d_in, d_out = d_out, d_in
        area = 0.0
        n = len(pts_uz)
        for i in range(n):
            ua, za = pts_uz[i]
            ub, zb = pts_uz[(i + 1) % n]
            area += ua * zb - ub * za
        pts = list(pts_uz) if area > 0 else list(reversed(pts_uz))
        y_front = -d_out
        y_back = -d_in
        tmp = bmesh.new()
        front = [tmp.verts.new((u, y_front, z)) for u, z in pts]
        back = [tmp.verts.new((u, y_back, z)) for u, z in pts]
        tmp.faces.new(front).smooth = False
        tmp.faces.new(list(reversed(back))).smooth = False
        for i in range(n):
            ni = (i + 1) % n
            tmp.faces.new((front[ni], front[i], back[i], back[ni])).smooth = smooth_sides
        self._finish_local(bm, tmp)

    def prism_dz(self, bm, pts_dz, u0, u1, smooth_sides=False):
        """Extruye perfil 2D (d, z) (d positivo hacia afuera) a lo largo de u0..u1."""
        if len(pts_dz) < 3 or abs(u1 - u0) <= 1e-5:
            return
        if u0 > u1:
            u0, u1 = u1, u0
        # Convertir (d, z) -> (y_loc=-d, z) y asegurar CCW en (y_loc, z)
        pts_yz = [(-d, z) for d, z in pts_dz]
        area = 0.0
        n = len(pts_yz)
        for i in range(n):
            ya, za = pts_yz[i]
            yb, zb = pts_yz[(i + 1) % n]
            area += ya * zb - yb * za
        if area < 0:
            pts_yz = list(reversed(pts_yz))
        tmp = bmesh.new()
        left = [tmp.verts.new((u0, y, z)) for y, z in pts_yz]
        right = [tmp.verts.new((u1, y, z)) for y, z in pts_yz]
        # Normal +X en right requiere orden CCW en (Y, Z)
        tmp.faces.new(right).smooth = False
        tmp.faces.new(list(reversed(left))).smooth = False
        for i in range(n):
            ni = (i + 1) % n
            tmp.faces.new((left[i], left[ni], right[ni], right[i])).smooth = smooth_sides
        self._finish_local(bm, tmp)

    def swept_strip_dz(self, bm, center_pts_dz, u_center, half_u, half_thick):
        """Barre una barra de sección rectangular a lo largo de una polilínea abierta (d, z)
        para ménsulas curvas y volutas de hierro forjado sin solapamientos ni degenerados.
        """
        n = len(center_pts_dz)
        if n < 2:
            return
        # Calcular normales 2D promediadas en cada vértice de la curva (d, z)
        tangents = []
        for i in range(n):
            if i == 0:
                dd = center_pts_dz[1][0] - center_pts_dz[0][0]
                dz = center_pts_dz[1][1] - center_pts_dz[0][1]
            elif i == n - 1:
                dd = center_pts_dz[-1][0] - center_pts_dz[-2][0]
                dz = center_pts_dz[-1][1] - center_pts_dz[-2][1]
            else:
                dd = center_pts_dz[i + 1][0] - center_pts_dz[i - 1][0]
                dz = center_pts_dz[i + 1][1] - center_pts_dz[i - 1][1]
            ln = math.hypot(dd, dz)
            if ln < 1e-6:
                tangents.append((1.0, 0.0))
            else:
                tangents.append((dd / ln, dz / ln))

        upper = []
        lower = []
        for (d, z), (td, tz) in zip(center_pts_dz, tangents):
            nd, nz = -tz, td
            upper.append((d + nd * half_thick, z + nz * half_thick))
            lower.append((d - nd * half_thick, z - nz * half_thick))

        poly_dz = upper + list(reversed(lower))
        self.prism_dz(bm, poly_dz, u_center - half_u, u_center + half_u, smooth_sides=False)

    def cyl(self, bm, p0_udz, p1_udz, r0, r1=None, segs=10, smooth=True):
        add_cyl_pts(bm, self.pt(*p0_udz), self.pt(*p1_udz), r0, r1, segs=segs, smooth=smooth)


# ==============================================================================
# UTILIDADES DE ARCOS REBAJADOS Y DE MEDIO PUNTO
# ==============================================================================

def segmental_arch_pts(u_center, half_w, spring_z, rise, segs=10):
    """Puntos de un arco rebajado (o medio punto si rise == half_w) de izquierda a derecha."""
    if rise <= 1e-4:
        return [(u_center - half_w, spring_z), (u_center + half_w, spring_z)]
    if abs(rise - half_w) < 1e-3:
        # Medio punto exacto
        pts = []
        for i in range(segs + 1):
            a = math.pi * (1.0 - i / segs)
            pts.append((u_center + half_w * math.cos(a), spring_z + half_w * math.sin(a)))
        return pts
    # Arco circular rebajado: R = (half_w^2 + rise^2) / (2 * rise)
    R = (half_w * half_w + rise * rise) / (2.0 * rise)
    zc = spring_z + rise - R
    ang_half = math.asin(min(0.999, half_w / R))
    pts = []
    for i in range(segs + 1):
        a = (math.pi * 0.5 + ang_half) - (2.0 * ang_half * i / segs)
        pts.append((u_center + R * math.cos(a), zc + R * math.sin(a)))
    return pts


# ==============================================================================
# ELEMENTOS ARQUITECTÓNICOS COMPUESTOS DE ESTACIÓN MONTOYA
# ==============================================================================

def build_perforated_wall(pc, frame, part_name, u_min, u_max, z_bot, z_top,
                          wall_depth, openings, evidence="documented"):
    """Construye un paño de muro de ladrillo con vanos REALMENTE PERFORADOS
    (sin booleanas), usando subdivisiones exactas por bandas horizontales y verticales.
    `openings`: lista de dicts {u0, u1, z0, z1, arch_rise} que NO se solapan en (u, z).
    """
    bm = pc.get(part_name, "ladrillo", "building", evidence)
    d_in = -wall_depth
    d_out = 0.0

    # Recolectar líneas de corte en U
    u_cuts = {round(u_min, 5), round(u_max, 5)}
    for op in openings:
        u_cuts.add(round(op["u0"], 5))
        u_cuts.add(round(op["u1"], 5))
    us = sorted(u_cuts)

    for i in range(len(us) - 1):
        ua, ub = us[i], us[i + 1]
        if ub - ua < 1e-4:
            continue
        umid = (ua + ub) * 0.5
        # Encontrar vanos que abarcan esta franja vertical
        col_ops = [op for op in openings if op["u0"] <= umid <= op["u1"]]
        col_ops.sort(key=lambda o: o["z0"])

        z_cur = z_bot
        for op in col_ops:
            oz0 = op["z0"]
            oz1 = op["z1"]
            rise = op.get("arch_rise", 0.0)
            spring_z = oz1 - rise

            # Antepecho sólido debajo del vano
            if oz0 > z_cur + 1e-4:
                frame.box(bm, ua, ub, d_in, d_out, z_cur, oz0)

            # Enjuta en arco sobre el vano (si hay arco rebajado o de medio punto)
            if rise > 1e-4:
                arch = segmental_arch_pts((ua + ub) * 0.5, (ub - ua) * 0.5, spring_z, rise, segs=10)
                # Polígono de la enjuta desde el arco hasta la parte superior del arco + pequeño margen
                z_cap = oz1 + 0.02
                spandrel = list(arch) + [(ub, z_cap), (ua, z_cap)]
                frame.prism_uz(bm, spandrel, d_in, d_out, smooth_sides=True)
                z_cur = z_cap
            else:
                z_cur = oz1

        # Paño macizo superior por encima del último vano hasta z_top
        if z_top > z_cur + 1e-4:
            frame.box(bm, ua, ub, d_in, d_out, z_cur, z_top)


def build_corner_quoins(pc, frame_a, u_edge_a, dir_a, frame_b, u_edge_b, dir_b,
                        z_bot, z_top, part_name="Sillares y cornisas de piedra",
                        evidence_a="documented", evidence_b="documented",
                        course_h=0.45, long_w=0.68, short_w=0.38, proj=0.055):
    """Construye sillares alternados en piedra crema alrededor de una esquina (90° o 135°).
    En cursos pares es largo en cara A y corto en cara B; en impares se invierte.
    """
    bm_a = pc.get(part_name, "sillar", "building", evidence_a)
    bm_b = pc.get(part_name, "sillar", "building", evidence_b)

    z = z_bot
    idx = 0
    while z + 0.18 < z_top:
        zh1 = min(z + course_h - 0.022, z_top)
        wa = long_w if (idx % 2 == 0) else short_w
        wb = short_w if (idx % 2 == 0) else long_w

        # Sillar sobre cara A (envuelve un poquito pasado la esquina para empalme limpio)
        ua0 = u_edge_a - dir_a * 0.045
        ua1 = u_edge_a + dir_a * wa
        frame_a.box(bm_a, ua0, ua1, -0.05, proj, z, zh1, bevel=0.0)

        # Sillar sobre cara B
        ub0 = u_edge_b - dir_b * 0.045
        ub1 = u_edge_b + dir_b * wb
        frame_b.box(bm_b, ub0, ub1, -0.05, proj, z, zh1, bevel=0.0)

        z += course_h
        idx += 1


def build_arch_surround(bm_stone, frame, u_center, w, z0, z1, arch_rise,
                        jamb_w=0.17, proj=0.048, has_sill=False, sill_h=0.10):
    """Recerco moldurado en piedra caliza crema alrededor de un vano con arco rebajado o de medio punto."""
    hw = w * 0.5
    spring_z = z1 - arch_rise

    # Jambas izquierda y derecha
    frame.box(bm_stone, u_center - hw - jamb_w, u_center - hw, -0.18, proj, z0, spring_z)
    frame.box(bm_stone, u_center + hw, u_center + hw + jamb_w, -0.18, proj, z0, spring_z)

    # Arco superior moldurado (banda curva cerrada de 8 segmentos)
    segs = 8
    inner_pts = segmental_arch_pts(u_center, hw, spring_z, arch_rise, segs=segs)
    outer_pts = segmental_arch_pts(u_center, hw + jamb_w, spring_z, arch_rise + jamb_w * 0.85, segs=segs)
    for i in range(segs):
        quad = [outer_pts[i], inner_pts[i], inner_pts[i + 1], outer_pts[i + 1]]
        frame.prism_uz(bm_stone, quad, -0.18, proj + 0.010, smooth_sides=True)

    # Alféizar saliente si es ventana
    if has_sill:
        frame.box(bm_stone, u_center - hw - jamb_w - 0.04, u_center + hw + jamb_w + 0.04,
                  -0.22, proj + 0.05, z0 - sill_h, z0 + 0.01)


def build_turquoise_door(pc, frame, u_center, w, z0, z1, arch_rise=0.14,
                         style="upper_french", part_name="Puertas y ventanas turquesa",
                         evidence="documented"):
    """Puerta-ventana o portal de madera verde turquesa profundamente rehundido con
    recerco calizo, lamas de ventilación, acristalamiento oscuro y cuarterones.
    Estilos:
    - "upper_french": puerta-ventana alta de doble hoja (lamas arriba, vidrio central, tablero abajo)
    - "ground_double": portal ancho de doble hoja (montante de lamas, 4 vidrios altos, zócalo verde)
    - "ground_main": puerta principal central bajo rótulo (cuarterones sólidos + montante de lamas)
    - "ground_single": puerta angosta de una hoja (montante de lamas + tablero verde)
    - "ground_triple": gran vano de 3 hojas acristaladas (costado derecho de photo-2)
    - "stair_upper" / "stair_lower": ventanas apiladas en arco rebajado de la caja de escalera (photo-1)
    - "gable_arch": puerta-ventana de medio punto con lamas del hastial (photo-2)
    """
    bm_st = pc.get(part_name, "sillar", "building", evidence)
    bm_gr = pc.get(part_name, "madera_verde", "building", evidence)
    bm_dk = pc.get(part_name, "madera_verde_osc", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio", "building", evidence)

    has_sill = style in ("stair_upper",)
    build_arch_surround(bm_st, frame, u_center, w, z0, z1, arch_rise,
                        jamb_w=0.165, proj=0.048, has_sill=has_sill)

    hw = w * 0.5
    spring_z = z1 - arch_rise
    d_door = -0.22   # plano frontal de la hoja (profundamente retranqueada!)
    d_back = -0.32   # fondo interior detrás de la carpintería

    # Marco perimetral de madera verde encajado en el derrame
    fw = 0.065
    frame.box(bm_gr, u_center - hw, u_center - hw + fw, d_door - 0.06, d_door + 0.04, z0, spring_z)
    frame.box(bm_gr, u_center + hw - fw, u_center + hw, d_door - 0.06, d_door + 0.04, z0, spring_z)
    frame.box(bm_gr, u_center - hw, u_center + hw, d_door - 0.06, d_door + 0.04, z0, z0 + 0.05)

    # Fondo interior oscuro/verde cerrando completamente el vano (hasta el arco)
    arch_inner = segmental_arch_pts(u_center, hw - 0.01, spring_z, max(arch_rise - 0.01, 0.0), segs=10)
    back_poly = [(u_center - hw + 0.01, z0)] + arch_inner + [(u_center + hw - 0.01, z0)]
    frame.prism_uz(bm_gl if style != "gable_arch" else bm_dk, back_poly, d_back, d_door - 0.04)

    # Arco de marco superior en madera verde
    if arch_rise > 0.02:
        segs = 10
        a_out = segmental_arch_pts(u_center, hw, spring_z, arch_rise, segs=segs)
        a_in = segmental_arch_pts(u_center, hw - fw, spring_z, max(arch_rise - fw * 0.85, 0.02), segs=segs)
        for i in range(segs):
            frame.prism_uz(bm_gr, [a_out[i], a_in[i], a_in[i + 1], a_out[i + 1]], d_door - 0.04, d_door + 0.03)

    h = z1 - z0
    in_u0 = u_center - hw + fw
    in_u1 = u_center + hw - fw

    if style == "gable_arch":
        # Puerta doble en arco de medio punto totalmente en celosía turquesa (photo-2)
        frame.box(bm_gr, u_center - 0.032, u_center + 0.032, d_door - 0.03, d_door + 0.035, z0, z1 - 0.04)
        # Travesaño en el arranque del arco y lamas horizontales densas
        frame.box(bm_gr, in_u0, in_u1, d_door - 0.03, d_door + 0.03, spring_z - 0.04, spring_z + 0.04)
        n_slats = 16
        for k in range(n_slats):
            zs = z0 + 0.08 + (h - 0.18) * (k / max(n_slats - 1, 1))
            # Recortar ancho al arco si supera spring_z
            if zs <= spring_z:
                uw = hw - fw - 0.01
            else:
                dz = zs - spring_z
                r_a = max(hw - fw - 0.02, 0.05)
                uw = math.sqrt(max(0.0, r_a * r_a - dz * dz))
            if uw > 0.06:
                frame.box(bm_dk, u_center - uw, u_center + uw, d_door - 0.02, d_door + 0.018, zs - 0.016, zs + 0.016)
        return

    if style == "ground_single":
        # Puerta angosta de una sola hoja con montante superior de lamas (extremo izquierdo de photo-1)
        z_trans = z0 + h * 0.72
        frame.box(bm_gr, in_u0, in_u1, d_door - 0.03, d_door + 0.035, z_trans - 0.045, z_trans + 0.045)
        # Panel inferior sólido turquesa con cuarterón rebajado
        frame.box(bm_gr, in_u0, in_u1, d_door - 0.03, d_door + 0.022, z0 + 0.05, z_trans - 0.045)
        frame.box(bm_dk, in_u0 + 0.09, in_u1 - 0.09, d_door + 0.015, d_door + 0.032, z0 + 0.16, z0 + 0.62)
        frame.box(bm_dk, in_u0 + 0.09, in_u1 - 0.09, d_door + 0.015, d_door + 0.032, z0 + 0.72, z_trans - 0.12)
        # Montante superior de lamas horizontales
        for k in range(7):
            zs = z_trans + 0.08 + (spring_z - z_trans - 0.10) * (k / 6.0)
            frame.box(bm_dk, in_u0 + 0.02, in_u1 - 0.02, d_door - 0.02, d_door + 0.02, zs - 0.018, zs + 0.018)
        return

    if style == "ground_main":
        # Puerta central principal de doble hoja con tableros verdes y montante superior de lamas (photo-2 centro)
        z_trans = z0 + h * 0.77
        frame.box(bm_gr, in_u0, in_u1, d_door - 0.03, d_door + 0.04, z_trans - 0.05, z_trans + 0.05)
        # Hojas sólidas verdes
        frame.box(bm_gr, in_u0, in_u1, d_door - 0.03, d_door + 0.025, z0 + 0.05, z_trans - 0.05)
        # Parteluz central
        frame.box(bm_dk, u_center - 0.028, u_center + 0.028, d_door + 0.01, d_door + 0.042, z0 + 0.05, z_trans - 0.05)
        # Cuarterones en relieve en cada hoja (3 filas × 2 hojas)
        for side in (-1, 1):
            lu0 = u_center + (0.07 if side > 0 else -(hw - fw - 0.07))
            lu1 = u_center + ((hw - fw - 0.07) if side > 0 else -0.07)
            for rz0, rz1 in [(z0 + 0.16, z0 + 0.78), (z0 + 0.90, z0 + 1.54), (z0 + 1.66, z_trans - 0.14)]:
                frame.box(bm_dk, lu0, lu1, d_door + 0.016, d_door + 0.036, rz0, rz1)
        # Montante de lamas
        for k in range(6):
            zs = z_trans + 0.08 + (spring_z - z_trans - 0.10) * (k / 5.0)
            frame.box(bm_dk, in_u0 + 0.02, in_u1 - 0.02, d_door - 0.02, d_door + 0.022, zs - 0.018, zs + 0.018)
        return

    if style in ("ground_double", "ground_triple", "stair_upper", "stair_lower"):
        # Puertas/ventanas con montante de lamas, múltiples hojas acristaladas y zócalo verde
        is_stair = style.startswith("stair_")
        n_leaves = 3 if (style == "ground_triple" or is_stair) else 2
        z_trans = z0 + h * (0.76 if not is_stair else 0.74)
        z_kick = z0 + (0.68 if style == "ground_double" else (0.55 if style == "ground_triple" else 0.06))

        # Travesaño de montante
        frame.box(bm_gr, in_u0, in_u1, d_door - 0.03, d_door + 0.038, z_trans - 0.045, z_trans + 0.045)
        # Zócalo macizo inferior verde en puertas de planta baja
        if z_kick > z0 + 0.10:
            frame.box(bm_gr, in_u0, in_u1, d_door - 0.03, d_door + 0.025, z0 + 0.05, z_kick)
            frame.box(bm_gr, in_u0, in_u1, d_door - 0.02, d_door + 0.036, z_kick - 0.04, z_kick + 0.04)

        # Montantes verticales entre hojas y sub-montantes acristalados
        leaf_w = (in_u1 - in_u0) / n_leaves
        for i in range(1, n_leaves):
            ux = in_u0 + i * leaf_w
            frame.box(bm_gr, ux - 0.032, ux + 0.032, d_door - 0.03, d_door + 0.038, z0 + 0.05, z_trans)
        # Sub-divisiones en cada hoja (2 columnas por hoja en double; 1 en triple/stair)
        sub_cols = 2 if style == "ground_double" else 1
        for i in range(n_leaves):
            lx0 = in_u0 + i * leaf_w
            lx1 = lx0 + leaf_w
            if sub_cols == 2:
                lm = (lx0 + lx1) * 0.5
                frame.box(bm_gr, lm - 0.018, lm + 0.018, d_door - 0.02, d_door + 0.026, z_kick, z_trans)
            # Pequeños travesaños horizontales acristalados
            n_rows = 3 if style == "ground_triple" else (2 if style == "stair_upper" else 1)
            for r in range(1, n_rows):
                zr = z_kick + (z_trans - z_kick) * (r / n_rows)
                frame.box(bm_gr, lx0 + 0.02, lx1 - 0.02, d_door - 0.02, d_door + 0.026, zr - 0.018, zr + 0.018)

        # Montante superior de lamas horizontales (bajo el arco)
        n_sl = 5 if not is_stair else 4
        for k in range(n_sl):
            zs = z_trans + 0.07 + (spring_z - z_trans - 0.08) * (k / max(n_sl - 1, 1))
            if zs < z1 - 0.04:
                frame.box(bm_dk, in_u0 + 0.02, in_u1 - 0.02, d_door - 0.02, d_door + 0.02, zs - 0.016, zs + 0.016)
        # Relleno verde en la parte más alta del arco
        if arch_rise > 0.04:
            for k in range(2):
                zs = spring_z + arch_rise * (0.30 + 0.35 * k)
                frac = 1.0 - ((zs - spring_z) / max(arch_rise, 0.05)) ** 1.4
                uw = (hw - fw) * max(frac, 0.0) * 0.92
                if uw > 0.08:
                    frame.box(bm_dk, u_center - uw, u_center + uw, d_door - 0.02, d_door + 0.02, zs - 0.015, zs + 0.015)
        return

    # Estilo por defecto: "upper_french" (puertas-ventana del segundo piso en photo-1 y photo-2)
    # Mitad superior con lamas/vidrio y travesaños, tercio inferior sólido verde, 2 hojas simétricas
    z_kick = z0 + h * 0.34
    z_trans = z0 + h * 0.72
    # Parteluz central y travesaños principales
    frame.box(bm_gr, u_center - 0.032, u_center + 0.032, d_door - 0.03, d_door + 0.038, z0 + 0.04, spring_z)
    frame.box(bm_gr, in_u0, in_u1, d_door - 0.03, d_door + 0.036, z_kick - 0.035, z_kick + 0.035)
    frame.box(bm_gr, in_u0, in_u1, d_door - 0.03, d_door + 0.036, z_trans - 0.035, z_trans + 0.035)
    # Base sólida verde turquesa (entrepaños inferiores con listón medio)
    frame.box(bm_gr, in_u0, in_u1, d_door - 0.03, d_door + 0.022, z0 + 0.05, z_kick)
    for side in (-1, 1):
        lu0 = u_center + (0.06 if side > 0 else -(hw - fw - 0.06))
        lu1 = u_center + ((hw - fw - 0.06) if side > 0 else -0.06)
        frame.box(bm_dk, lu0, lu1, d_door + 0.015, d_door + 0.030, z0 + 0.14, z_kick - 0.10)
        # Sub-montante vertical central en el vidrio de cada hoja
        lm = (lu0 + lu1) * 0.5
        frame.box(bm_gr, lm - 0.015, lm + 0.015, d_door - 0.02, d_door + 0.026, z_kick, z_trans)
    # Dos travesaños horizontales en la zona acristalada
    for frac in (0.35, 0.68):
        zr = z_kick + (z_trans - z_kick) * frac
        frame.box(bm_gr, in_u0, in_u1, d_door - 0.02, d_door + 0.026, zr - 0.016, zr + 0.016)
    # Tercio superior en lamas verdes horizontales (efecto persiana caribeña bajo el arco)
    for k in range(7):
        zs = z_trans + 0.06 + (z1 - 0.08 - z_trans) * (k / 6.0)
        if zs <= spring_z:
            uw = hw - fw - 0.02
        else:
            frac = max(0.0, 1.0 - ((zs - spring_z) / max(arch_rise, 0.05)) ** 1.4)
            uw = (hw - fw) * frac * 0.90
        if uw > 0.08:
            frame.box(bm_dk, u_center - uw, u_center + uw, d_door - 0.02, d_door + 0.020, zs - 0.016, zs + 0.016)


def add_iron_scroll_bracket(bm_iron, frame, u_pos, z_top, proj, drop,
                            bar_u=0.022, bar_t=0.016, slope_drop=0.0):
    """Ménsula curva ornamental de hierro forjado (photo-1 y photo-2):
    pletina vertical en muro, brazo superior, tornapunta cóncava curva y doble voluta en C/S.
    `slope_drop`: caída del brazo superior en la punta (0 para balcón horizontal, >0 para marquesina).
    """
    # 1. Pletina de anclaje al muro
    frame.box(bm_iron, u_pos - bar_u, u_pos + bar_u, -0.02, 0.035, z_top - drop, z_top + 0.02)
    # 2. Brazo superior (horizontal o inclinado siguiendo la marquesina)
    top_pts = [(0.01, z_top), (proj, z_top - slope_drop)]
    frame.swept_strip_dz(bm_iron, top_pts, u_pos, bar_u, bar_t)
    # 3. Tornapunta cóncava principal en arco suave (6 segmentos limpios)
    brace_pts = []
    segs = 6
    d_end = proj * 0.92
    z_end = z_top - slope_drop * 0.92
    for i in range(segs + 1):
        t = i / segs
        c_d = proj * 0.24
        c_z = z_top - drop * 0.24 - slope_drop * 0.30
        dd = (1 - t) ** 2 * 0.02 + 2 * (1 - t) * t * c_d + t ** 2 * d_end
        zz = (1 - t) ** 2 * (z_top - drop) + 2 * (1 - t) * t * c_z + t ** 2 * z_end
        brace_pts.append((dd, zz))
    frame.swept_strip_dz(bm_iron, brace_pts, u_pos, bar_u * 0.85, bar_t * 0.85)

    # 4. Dos volutas enrolladas (C-scrolls) en la enjuta interior de la ménsula
    r1 = min(proj, drop) * 0.18
    c1_d = proj * 0.28
    c1_z = z_top - drop * 0.28 - slope_drop * 0.25
    scroll1 = []
    for i in range(7):
        a = -0.3 * math.pi + i * (1.75 * math.pi / 6.0)
        rad = r1 * (1.0 - 0.32 * (i / 6.0))
        scroll1.append((c1_d + rad * math.cos(a), c1_z + rad * math.sin(a)))
    frame.swept_strip_dz(bm_iron, scroll1, u_pos, bar_u * 0.65, bar_t * 0.65)

    r2 = r1 * 0.66
    c2_d = proj * 0.60
    c2_z = z_top - slope_drop * 0.56 - r2 * 1.15
    scroll2 = []
    for i in range(6):
        a = 0.2 * math.pi + i * (1.65 * math.pi / 5.0)
        rad = r2 * (1.0 - 0.30 * (i / 5.0))
        scroll2.append((c2_d + rad * math.cos(a), c2_z + rad * math.sin(a)))
    frame.swept_strip_dz(bm_iron, scroll2, u_pos, bar_u * 0.60, bar_t * 0.60)


def build_corrugated_canopy(pc, frame, u_center, width, z_wall, proj, drop,
                            bracket_us, part_name="Marquesinas metálicas rojas",
                            evidence="documented"):
    """Marquesina metálica acanalada rojo terracota con nervaduras 3D reales,
    cenefa/canaleta delantera oscura, viguetas inferiores y ménsulas curvas de hierro forjado.
    """
    bm_red = pc.get(part_name, "marquesina_roja", "building", evidence)
    bm_eave = pc.get(part_name, "alero_osc", "building", evidence)
    bm_iron = pc.get(part_name, "hierro", "building", evidence)

    u0 = u_center - width * 0.5
    u1 = u_center + width * 0.5
    z_front = z_wall - drop

    # 1. Placa base inclinada de cubierta roja (sólida de 4 cm de espesor)
    slab_dz = [
        (0.0, z_wall),
        (proj, z_front),
        (proj, z_front - 0.042),
        (0.0, z_wall - 0.042),
    ]
    frame.prism_dz(bm_red, slab_dz, u0, u1)

    # 2. Ondulaciones / nervaduras acanaladas 3D reales bajando por la pendiente
    rib_pitch = 0.205
    n_ribs = max(4, int(round(width / rib_pitch)))
    step = (width - 0.08) / n_ribs
    rib_dz = [
        (0.02, z_wall + 0.024),
        (proj + 0.02, z_front + 0.024),
        (proj + 0.02, z_front - 0.004),
        (0.02, z_wall - 0.004),
    ]
    for i in range(n_ribs + 1):
        ur = u0 + 0.04 + i * step
        frame.prism_dz(bm_red, rib_dz, ur - 0.030, ur + 0.030)

    # 3. Remate superior contra muro (botaguas metálico)
    frame.box(bm_red, u0, u1, -0.02, 0.05, z_wall - 0.02, z_wall + 0.07)

    # 4. Cenefa lateral oscura, viga delantera y canaleta oscura en el borde frontal (photo-1 y photo-2)
    frame.box(bm_eave, u0 - 0.02, u1 + 0.02, proj - 0.06, proj + 0.06, z_front - 0.11, z_front + 0.015, bevel=0.008)
    # Viga/correa horizontal oscura debajo de la marquesina
    frame.box(bm_eave, u0 + 0.02, u1 - 0.02, proj * 0.52 - 0.035, proj * 0.52 + 0.035,
              (z_wall + z_front) * 0.5 - 0.10, (z_wall + z_front) * 0.5 - 0.03)
    # Remates laterales inclinados oscuros
    side_dz = [
        (0.0, z_wall + 0.015),
        (proj + 0.03, z_front + 0.015),
        (proj + 0.03, z_front - 0.095),
        (0.0, z_wall - 0.095),
    ]
    frame.prism_dz(bm_eave, side_dz, u0 - 0.03, u0 + 0.01)
    frame.prism_dz(bm_eave, side_dz, u1 - 0.01, u1 + 0.03)

    # 5. Ménsulas curvas de hierro forjado bajo la marquesina
    br_proj = proj * 0.88
    br_drop = max(0.46, proj * 0.44)
    for ub in bracket_us:
        add_iron_scroll_bracket(bm_iron, frame, ub, z_wall - 0.06, br_proj, br_drop,
                                bar_u=0.020, bar_t=0.015, slope_drop=drop * 0.88)


def build_iron_balcony(pc, frame, u_center, width, z_deck_top, depth,
                       bracket_us, rail_h=0.90, part_name="Balcones y ménsulas de hierro",
                       evidence="documented"):
    """Balcón de hierro forjado: losa moldurada oscura, ménsulas curvas con volutas,
    barrotes verticales finos y cenefa superior continua de rizos/aros forjados (photo-1 y photo-2).
    """
    bm_iron = pc.get(part_name, "hierro", "building", evidence)
    bm_eave = pc.get(part_name, "alero_osc", "building", evidence)

    u0 = u_center - width * 0.5
    u1 = u_center + width * 0.5

    # 1. Losa/plataforma oscura con faldón moldurado escalonado
    frame.box(bm_eave, u0, u1, -0.04, depth, z_deck_top - 0.095, z_deck_top, bevel=0.008)
    frame.box(bm_eave, u0 + 0.05, u1 - 0.05, -0.02, depth - 0.05, z_deck_top - 0.155, z_deck_top - 0.095)

    # 2. Ménsulas curvas de hierro forjado bajo la losa
    br_drop = max(0.40, depth * 0.56)
    for ub in bracket_us:
        add_iron_scroll_bracket(bm_iron, frame, ub, z_deck_top - 0.145, depth * 0.90, br_drop,
                                bar_u=0.019, bar_t=0.014, slope_drop=0.0)

    # 3. Baranda frontal y retornos laterales
    z_bot_rail = z_deck_top + 0.08
    z_sub_rail = z_deck_top + rail_h - 0.14
    z_top_rail = z_deck_top + rail_h
    d_rail = depth - 0.035

    # Pasamanos, barra sub-superior y barra inferior frontales
    frame.box(bm_iron, u0, u1, d_rail - 0.022, d_rail + 0.022, z_top_rail - 0.020, z_top_rail + 0.020)
    frame.box(bm_iron, u0, u1, d_rail - 0.014, d_rail + 0.014, z_sub_rail - 0.012, z_sub_rail + 0.012)
    frame.box(bm_iron, u0, u1, d_rail - 0.014, d_rail + 0.014, z_bot_rail - 0.012, z_bot_rail + 0.012)

    # Retornos laterales hasta el muro
    for us in (u0 + 0.018, u1 - 0.018):
        frame.box(bm_iron, us - 0.020, us + 0.020, -0.02, d_rail + 0.020, z_top_rail - 0.020, z_top_rail + 0.020)
        frame.box(bm_iron, us - 0.013, us + 0.013, -0.02, d_rail, z_sub_rail - 0.012, z_sub_rail + 0.012)
        frame.box(bm_iron, us - 0.013, us + 0.013, -0.02, d_rail, z_bot_rail - 0.012, z_bot_rail + 0.012)
        # Postes esquineros reforzados
        frame.box(bm_iron, us - 0.020, us + 0.020, d_rail - 0.020, d_rail + 0.020, z_deck_top, z_top_rail + 0.025)
        # Barrotes en retorno lateral
        n_side = max(2, int(round((depth - 0.10) / 0.14)))
        for k in range(1, n_side):
            dk = 0.06 + (d_rail - 0.08) * (k / n_side)
            frame.box(bm_iron, us - 0.011, us + 0.011, dk - 0.011, dk + 0.011, z_deck_top, z_top_rail)

    # Barrotes verticales frontales + friso ornamental superior en celosía romboidal (photo-1 y photo-2)
    n_bal = max(8, int(round(width / 0.145)))
    du = (width - 0.04) / n_bal
    ring_z = (z_sub_rail + z_top_rail) * 0.5
    ring_h = (z_top_rail - z_sub_rail) * 0.44
    for i in range(1, n_bal):
        ux = u0 + 0.02 + i * du
        frame.box(bm_iron, ux - 0.011, ux + 0.011, d_rail - 0.011, d_rail + 0.011, z_deck_top, z_top_rail)
    # Friso ornamental continuo en zigzag/arcos cruzados entre z_sub_rail y z_top_rail (muy fiel y liviano!)
    n_zig = max(6, int(round(width / 0.16)))
    dz_u = (width - 0.06) / n_zig
    for i in range(n_zig):
        ua = u0 + 0.03 + i * dz_u
        ub = ua + dz_u
        um = (ua + ub) * 0.5
        # Dos diagonales formando rombos/arcos calados (24 tris por tramo vs 96 tris anteriores!)
        t_bar = 0.010
        frame.prism_uz(bm_iron, [
            (ua, z_sub_rail), (ua + t_bar * 1.4, z_sub_rail),
            (um + t_bar, z_top_rail - 0.01), (um - t_bar, z_top_rail - 0.01),
        ], d_rail - 0.009, d_rail + 0.009)
        frame.prism_uz(bm_iron, [
            (ub - t_bar * 1.4, z_sub_rail), (ub, z_sub_rail),
            (um + t_bar, z_top_rail - 0.01), (um - t_bar, z_top_rail - 0.01),
        ], d_rail - 0.009, d_rail + 0.009)


def build_hanging_lantern(pc, frame, u_pos, z_attach, d_pos=0.46,
                          part_name="Bajantes y faroles de hierro", evidence="documented"):
    """Pequeño farol colgante hexagonal negro bajo cada marquesina alta (photo-1 y photo-2)."""
    bm_iron = pc.get(part_name, "hierro", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio", "building", evidence)

    z_cap = z_attach - 0.14
    z_bot = z_cap - 0.24
    # Varilla de suspensión
    frame.cyl(bm_iron, (u_pos, d_pos, z_attach), (u_pos, d_pos, z_cap + 0.05), 0.012, 0.012, segs=6)
    # Sombrerete cónico hexagonal
    frame.cyl(bm_iron, (u_pos, d_pos, z_cap), (u_pos, d_pos, z_cap + 0.065), 0.105, 0.018, segs=6, smooth=False)
    # Cuerpo de vidrio oscuro hexagonal ligeramente troncocónico
    frame.cyl(bm_gl, (u_pos, d_pos, z_bot + 0.02), (u_pos, d_pos, z_cap), 0.062, 0.088, segs=6, smooth=False)
    # Remate inferior en punta
    frame.cyl(bm_iron, (u_pos, d_pos, z_bot - 0.03), (u_pos, d_pos, z_bot + 0.025), 0.012, 0.068, segs=6, smooth=False)


def build_signboard(pc, frame, u_center, z_bot, z_top, width=5.60):
    """Rótulo horizontal en relieve 'ESTACION MONTOYA' bajo el balcón central (photo-2):
    marco moldurado oscuro, campo rebajado arenisca y bloques escultóricos evocativos (15 letras con espacio).
    """
    bm_bg = pc.get("Rótulo Estación Montoya", "rotulo_fondo", "building", "documented")
    bm_fr = pc.get("Rótulo Estación Montoya", "rotulo_letra", "building", "documented")
    bm_lt = pc.get("Rótulo Estación Montoya", "rotulo_letra", "building", "evocative")

    u0 = u_center - width * 0.5
    u1 = u_center + width * 0.5
    fh = 0.062

    # Placa trasera arenisca cálida (como el fondo del letrero en photo-2)
    frame.box(bm_bg, u0 + fh * 0.5, u1 - fh * 0.5, -0.02, 0.075, z_bot + fh * 0.5, z_top - fh * 0.5)

    # Marco perimetral oscuro en relieve con doble perfil
    frame.box(bm_fr, u0, u1, -0.02, 0.115, z_bot, z_bot + fh, bevel=0.010)
    frame.box(bm_fr, u0, u1, -0.02, 0.115, z_top - fh, z_top, bevel=0.010)
    frame.box(bm_fr, u0, u0 + fh, -0.02, 0.115, z_bot, z_top, bevel=0.010)
    frame.box(bm_fr, u1 - fh, u1, -0.02, 0.115, z_bot, z_top, bevel=0.010)

    # 15 bloques escultóricos estilizados con el ritmo exacto de "ESTACION" (8) + espacio + "MONTOYA" (7)
    # Variación sutil de proporciones arquitectónicas en relieve (evidence="evocative", sin texto distorsionado)
    inner_w = width - 0.48
    slots = 16  # 0..7 = ESTACION, 8 = espacio, 9..15 = MONTOYA
    step = inner_w / slots
    u_start = u_center - inner_w * 0.5 + step * 0.5
    lz0 = z_bot + 0.115
    lz1 = z_top - 0.115
    lm = (lz0 + lz1) * 0.5
    # Perfiles escultóricos sobrios que sugieren el peso visual de cada carácter sin simular tipografía rota
    width_factors = [0.64, 0.58, 0.64, 0.66, 0.64, 0.34, 0.70, 0.66, 0.0,
                     0.78, 0.70, 0.66, 0.64, 0.70, 0.62, 0.66]
    for i in range(slots):
        if i == 8:
            continue
        uc = u_start + i * step
        bw = step * width_factors[i]
        # Bloque principal en relieve limpio con listón central sutil
        frame.box(bm_lt, uc - bw * 0.5, uc + bw * 0.5, 0.070, 0.104, lz0, lz1)
        if bw > 0.14:
            # Pequeño vaciado/marco sugerido con filete superior e inferior discretos
            frame.box(bm_lt, uc - bw * 0.56, uc + bw * 0.56, 0.070, 0.096, lz0, lz0 + 0.032)
            frame.box(bm_lt, uc - bw * 0.56, uc + bw * 0.56, 0.070, 0.096, lz1 - 0.032, lz1)


# ==============================================================================
# CONSTRUCCIÓN INTEGRAL DE ESTACIÓN MONTOYA
# ==============================================================================

def build_estacion_montoya():
    pc = PartCollector()

    # ------------------------------------------------------------------
    # PARÁMETROS GENERALES (verificados contra photo-1 y photo-2)
    # ------------------------------------------------------------------
    Z_PLAZA = 0.08       # nivel superior de la plaza de ladrillo (base en Z = 0.0)
    Z_WALL_TOP = 8.48    # nivel del muro bajo el plafón del alero (H = 8.40 m)
    Z_EAVE_TOP = 8.70    # arranque de los faldones de la cubierta a cuatro aguas
    Z_RIDGE = 10.95      # corona plana de la cubierta a cuatro aguas (sin torre ni cono!)

    X0, X1 = -8.35, 8.35     # ancho total X = 16.70 m
    Y0, Y1 = -6.85, 6.85     # fondo total Y = 13.70 m (frente en -Y -> glTF +Z)
    CH = 2.10                # chaflán de esquina (+X, -Y) = 2.97 m de cara plana

    # Polígono de planta de 5 lados (CCW en XY): esquina ochavada integrada en (+X, -Y)
    footprint = [
        (X0, Y0),            # 0: Frente-Izquierda (-8.35, -6.85)
        (X1 - CH, Y0),       # 1: Inicio chaflán   (+6.25, -6.85) -> largo frente = 14.60 m
        (X1, Y0 + CH),       # 2: Fin chaflán      (+8.35, -4.75) -> chaflán = 2.97 m
        (X1, Y1),            # 3: Fondo-Derecha    (+8.35, +6.85) -> costado corto = 11.60 m
        (X0, Y1),            # 4: Fondo-Izquierda  (-8.35, +6.85) -> fondo = 16.70 m
    ]

    # Marcos de las 5 fachadas (todos con determinante +1)
    u_front_cx = (X0 + (X1 - CH)) * 0.5          # -1.05 (centro exacto de los 14.60 m frontales)
    len_front = (X1 - CH) - X0                   # 14.60 m
    f_front = FaceFrame(u_front_cx, Y0, 0.0)     # mira a -Y (glTF +Z, photo-2)

    ch_cx = (X1 - CH + X1) * 0.5                 # +7.30
    ch_cy = (Y0 + Y0 + CH) * 0.5                 # -5.80
    len_ch = CH * math.sqrt(2.0)                 # 2.9698 m
    f_chamf = FaceFrame(ch_cx, ch_cy, math.pi * 0.25)  # mira a (+X, -Y) (esquina ochavada, photo-1)

    side_cy = ((Y0 + CH) + Y1) * 0.5             # +1.05
    len_side = Y1 - (Y0 + CH)                    # 11.60 m
    f_right = FaceFrame(X1, side_cy, math.pi * 0.5)    # mira a +X (costado corto, photo-1)

    f_back = FaceFrame((X0 + X1) * 0.5, Y1, math.pi)             # mira a +Y (glTF -Z, inferred)
    f_left = FaceFrame(X0, (Y0 + Y1) * 0.5, -math.pi * 0.5)      # mira a -X (glTF -X, inferred)

    # ------------------------------------------------------------------
    # 1. NÚCLEO INTERIOR + MUROS PERFORADOS DE LADRILLO (2 PLANTAS)
    # ------------------------------------------------------------------
    # Núcleo estructural retranqueado 0.34 m hacia adentro: garantiza volumen estanco sin fugas de luz
    def offset_poly_inward(poly, dist):
        # Desplazamiento exacto de los 5 lados hacia adentro
        x0i, x1i = X0 + dist, X1 - dist
        y0i, y1i = Y0 + dist, Y1 - dist
        # Recta del chaflán: x - y = X1 - (Y0 + CH) = 13.10; hacia adentro reduce RHS en dist*sqrt(2)
        c_ch = (X1 - (Y0 + CH)) - dist * math.sqrt(2.0)
        return [
            (x0i, y0i),
            (c_ch + y0i, y0i),
            (x1i, x1i - c_ch),
            (x1i, y1i),
            (x0i, y1i),
        ]

    core_poly = offset_poly_inward(footprint, 0.36)
    bm_core = pc.get("Cuerpo principal de ladrillo", "ladrillo", "building", "inferred")
    add_prism_xy(bm_core, core_poly, 0.0, Z_WALL_TOP + 0.05)

    # Definición de vanos de las 3 fachadas documentadas
    Z_G0, Z_G1 = Z_PLAZA, 3.16
    Z_U0, Z_U1 = 4.98, 7.38
    WALL_D = 0.38

    # Fachada larga frontal (-Y, photo-2): 5 vanos altos + 5 vanos bajos
    front_openings = [
        # Planta baja
        {"u0": -5.05 - 0.66, "u1": -5.05 + 0.66, "z0": Z_G0, "z1": Z_G1, "arch_rise": 0.14, "style": "ground_double"},
        {"u0": -2.18 - 0.66, "u1": -2.18 + 0.66, "z0": Z_G0, "z1": Z_G1, "arch_rise": 0.14, "style": "ground_double"},
        {"u0":  0.00 - 0.74, "u1":  0.00 + 0.74, "z0": Z_G0, "z1": Z_G1 + 0.06, "arch_rise": 0.16, "style": "ground_main"},
        {"u0":  2.18 - 0.66, "u1":  2.18 + 0.66, "z0": Z_G0, "z1": Z_G1, "arch_rise": 0.14, "style": "ground_double"},
        {"u0":  5.05 - 0.88, "u1":  5.05 + 0.88, "z0": Z_G0, "z1": Z_G1, "arch_rise": 0.14, "style": "ground_triple"},
        # Planta alta
        {"u0": -5.05 - 0.59, "u1": -5.05 + 0.59, "z0": Z_U0, "z1": Z_U1, "arch_rise": 0.14, "style": "upper_french"},
        {"u0": -2.18 - 0.59, "u1": -2.18 + 0.59, "z0": Z_U0, "z1": Z_U1, "arch_rise": 0.14, "style": "upper_french"},
        {"u0":  0.00 - 0.59, "u1":  0.00 + 0.59, "z0": Z_U0, "z1": Z_U1, "arch_rise": 0.14, "style": "upper_french"},
        {"u0":  2.18 - 0.59, "u1":  2.18 + 0.59, "z0": Z_U0, "z1": Z_U1, "arch_rise": 0.14, "style": "upper_french"},
        {"u0":  5.05 - 0.59, "u1":  5.05 + 0.59, "z0": Z_U0, "z1": Z_U1, "arch_rise": 0.14, "style": "upper_french"},
    ]
    build_perforated_wall(pc, f_front, "Cuerpo principal de ladrillo",
                          -len_front * 0.5, len_front * 0.5, 0.0, Z_WALL_TOP,
                          WALL_D, front_openings, evidence="documented")

    # Esquina ochavada (+X/-Y, photo-1 derecha): 1 vano bajo + 1 vano alto en arco rebajado
    chamf_openings = [
        {"u0": -0.59, "u1": 0.59, "z0": Z_G0, "z1": Z_G1, "arch_rise": 0.16, "style": "ground_double"},
        {"u0": -0.56, "u1": 0.56, "z0": Z_U0, "z1": Z_U1, "arch_rise": 0.16, "style": "upper_french"},
    ]
    build_perforated_wall(pc, f_chamf, "Esquina ochavada",
                          -len_ch * 0.5, len_ch * 0.5, 0.0, Z_WALL_TOP,
                          WALL_D, chamf_openings, evidence="documented")

    # Costado corto (+X, photo-1): caja de escalera apilada junto al chaflán, 2 puertas dobles + 1 angosta, 3 vanos altos
    right_openings = [
        # Caja de escalera apilada junto al chaflán (u = -3.70, sin marquesina)
        {"u0": -3.70 - 0.66, "u1": -3.70 + 0.66, "z0": Z_G0, "z1": 1.88, "arch_rise": 0.16, "style": "stair_lower"},
        {"u0": -3.70 - 0.66, "u1": -3.70 + 0.66, "z0": 2.24, "z1": 4.44, "arch_rise": 0.18, "style": "stair_upper"},
        # Puertas bajo la marquesina corrida de costado
        {"u0": -1.45 - 0.76, "u1": -1.45 + 0.76, "z0": Z_G0, "z1": Z_G1, "arch_rise": 0.14, "style": "ground_double"},
        {"u0":  2.62 - 0.75, "u1":  2.62 + 0.75, "z0": Z_G0, "z1": Z_G1, "arch_rise": 0.14, "style": "ground_double"},
        {"u0":  4.45 - 0.45, "u1":  4.45 + 0.45, "z0": Z_G0, "z1": Z_G1, "arch_rise": 0.10, "style": "ground_single"},
        # Planta alta (2 vanos en balcón corrido + 1 vano en balcón individual)
        {"u0": -3.70 - 0.59, "u1": -3.70 + 0.59, "z0": Z_U0, "z1": Z_U1, "arch_rise": 0.14, "style": "upper_french"},
        {"u0": -1.45 - 0.59, "u1": -1.45 + 0.59, "z0": Z_U0, "z1": Z_U1, "arch_rise": 0.14, "style": "upper_french"},
        {"u0":  2.80 - 0.59, "u1":  2.80 + 0.59, "z0": Z_U0, "z1": Z_U1, "arch_rise": 0.14, "style": "upper_french"},
    ]
    build_perforated_wall(pc, f_right, "Cuerpo principal de ladrillo",
                          -len_side * 0.5, len_side * 0.5, 0.0, Z_WALL_TOP,
                          WALL_D, right_openings, evidence="documented")

    # Fachadas no fotografiadas (-X y +Y en Blender = -X y -Z en glTF): sobrias, lisas, evidence="inferred"
    bm_inf_brick = pc.get("Cuerpo principal de ladrillo", "ladrillo", "building", "inferred")
    f_back.box(bm_inf_brick, -(X1 - X0) * 0.5, (X1 - X0) * 0.5, -WALL_D, 0.0, 0.0, Z_WALL_TOP)
    f_left.box(bm_inf_brick, -(Y1 - Y0) * 0.5, (Y1 - Y0) * 0.5, -WALL_D, 0.0, 0.0, Z_WALL_TOP)

    # ------------------------------------------------------------------
    # 2. CARPINTERÍAS VERDE TURQUESA Y RECERCOS DE PIEDRA CREMA
    # ------------------------------------------------------------------
    for op in front_openings:
        build_turquoise_door(pc, f_front, (op["u0"] + op["u1"]) * 0.5, op["u1"] - op["u0"],
                             op["z0"], op["z1"], arch_rise=op["arch_rise"], style=op["style"])
    for op in chamf_openings:
        build_turquoise_door(pc, f_chamf, (op["u0"] + op["u1"]) * 0.5, op["u1"] - op["u0"],
                             op["z0"], op["z1"], arch_rise=op["arch_rise"], style=op["style"])
    for op in right_openings:
        build_turquoise_door(pc, f_right, (op["u0"] + op["u1"]) * 0.5, op["u1"] - op["u0"],
                             op["z0"], op["z1"], arch_rise=op["arch_rise"], style=op["style"])

    # ------------------------------------------------------------------
    # 3. SILLARES ALTERNADOS, ZÓCALO, IMPOSTAS Y CORNISA DE PIEDRA CREMA
    # ------------------------------------------------------------------
    # Sillares en las 5 aristas verticales (17 hiladas alternadas largo/corto)
    build_corner_quoins(pc, f_front, -len_front * 0.5, +1.0, f_left, +(Y1 - Y0) * 0.5, -1.0,
                        Z_PLAZA + 0.16, Z_WALL_TOP - 0.24, evidence_a="documented", evidence_b="inferred")
    build_corner_quoins(pc, f_front, +len_front * 0.5, -1.0, f_chamf, -len_ch * 0.5, +1.0,
                        Z_PLAZA + 0.16, Z_WALL_TOP - 0.24, evidence_a="documented", evidence_b="documented",
                        long_w=0.64, short_w=0.38)
    build_corner_quoins(pc, f_chamf, +len_ch * 0.5, -1.0, f_right, -len_side * 0.5, +1.0,
                        Z_PLAZA + 0.16, Z_WALL_TOP - 0.24, evidence_a="documented", evidence_b="documented",
                        long_w=0.64, short_w=0.38)
    build_corner_quoins(pc, f_right, +len_side * 0.5, -1.0, f_back, -(X1 - X0) * 0.5, +1.0,
                        Z_PLAZA + 0.16, Z_WALL_TOP - 0.24, evidence_a="documented", evidence_b="inferred")
    build_corner_quoins(pc, f_back, +(X1 - X0) * 0.5, -1.0, f_left, -(Y1 - Y0) * 0.5, +1.0,
                        Z_PLAZA + 0.16, Z_WALL_TOP - 0.24, evidence_a="inferred", evidence_b="inferred")

    # Cornisa/friso crema superior bajo el alero + imposta de ladrillo + zócalo perimetral
    bm_st_doc = pc.get("Sillares y cornisas de piedra", "sillar", "building", "documented")
    bm_st_inf = pc.get("Sillares y cornisas de piedra", "sillar", "building", "inferred")
    bm_br_mold_doc = pc.get("Cuerpo principal de ladrillo", "ladrillo_mold", "building", "documented")
    bm_br_mold_inf = pc.get("Cuerpo principal de ladrillo", "ladrillo_mold", "building", "inferred")

    for fr, flen, ev in [
        (f_front, len_front, "documented"),
        (f_chamf, len_ch,    "documented"),
        (f_right, len_side,  "documented"),
        (f_back,  X1 - X0,   "inferred"),
        (f_left,  Y1 - Y0,   "inferred"),
    ]:
        bm_st = bm_st_doc if ev == "documented" else bm_st_inf
        bm_bm = bm_br_mold_doc if ev == "documented" else bm_br_mold_inf
        hl = flen * 0.5 + 0.04
        # Cornisa crema superior escalonada justo debajo del plafón del alero oscuro (photo-1 y photo-2)
        fr.box(bm_st, -hl, hl, -0.04, 0.065, Z_WALL_TOP - 0.25, Z_WALL_TOP - 0.08, bevel=0.01)
        fr.box(bm_st, -hl, hl, -0.04, 0.105, Z_WALL_TOP - 0.09, Z_WALL_TOP + 0.02, bevel=0.01)
        # Sutil hilada saliente de ladrillo a mitad de altura (imposta de entrepiso)
        if ev == "inferred":
            fr.box(bm_bm, -hl, hl, -0.02, 0.04, 4.30, 4.46, bevel=0.008)
            fr.box(bm_st, -hl, hl, -0.02, 0.04, Z_PLAZA, Z_PLAZA + 0.34, bevel=0.008)
        else:
            # En muros documentados, sutil listel horizontal de ladrillo bajo la cornisa crema
            fr.box(bm_bm, -hl, hl, -0.02, 0.032, Z_WALL_TOP - 0.34, Z_WALL_TOP - 0.25)

    # ------------------------------------------------------------------
    # 4. CUBIERTA PRINCIPAL A CUATRO AGUAS + ALERO OSCURO PROFUNDO + CUMBRERA
    #    (con encuentro exacto en limahoya con el hastial frontal, sin penetración!)
    # ------------------------------------------------------------------
    Z_RIDGE = 11.15      # corona plana de la cubierta a cuatro aguas (enlaza a ras con la cumbrera del hastial!)
    EAVE_OUT = 0.96

    def offset_poly_outward(dist):
        x0e, x1e = X0 - dist, X1 + dist
        y0e, y1e = Y0 - dist, Y1 + dist
        c_ch = (X1 - (Y0 + CH)) + dist * math.sqrt(2.0)
        return [
            (x0e, y0e),
            (c_ch + y0e, y0e),
            (x1e, x1e - c_ch),
            (x1e, y1e),
            (x0e, y1e),
        ]

    eave_poly = offset_poly_outward(EAVE_OUT)
    eave_lip = offset_poly_outward(EAVE_OUT + 0.08)
    # Corona plana superior proporcional de la cubierta a cuatro aguas (5 lados, chaflán integrado!)
    crown_poly = [
        (-3.55, -1.75),
        ( 2.45, -1.75),
        ( 3.15, -1.05),
        ( 3.15,  1.75),
        (-3.55,  1.75),
    ]

    bm_eave_doc = pc.get("Aleros oscuros y canaletas", "alero_osc", "building", "documented")
    # Plafón y fascia oscura maciza hasta el borde exterior del alero (cero rojo visible desde abajo!)
    add_prism_xy(bm_eave_doc, eave_lip, Z_WALL_TOP - 0.06, Z_EAVE_TOP - 0.02)
    # Moldura oscura de canaleta alrededor del perímetro
    for i in range(5):
        p0 = eave_lip[i]
        p1 = eave_lip[(i + 1) % 5]
        add_cyl_pts(bm_eave_doc, (p0[0], p0[1], Z_EAVE_TOP - 0.05),
                    (p1[0], p1[1], Z_EAVE_TOP - 0.05), 0.072, 0.072, segs=8)

    # Puntos exactos de encuentro en limahoya entre el hastial frontal y el faldón delantero
    # g_valley_hw = 4.55 m en y_eave garantiza que en el plano del muro (y = -6.85) y su reverso (-6.47)
    # la limahoya siga abierta (> 3.50 m > g_hw = 3.45 m) con cero penetración del ladrillo!
    g_valley_hw = 4.55
    g_hw = 3.42
    xg_c = u_front_cx                # -1.05
    xg_l = xg_c - g_valley_hw        # -5.60
    xg_r = xg_c + g_valley_hw        # +3.50
    y_eave_f = eave_lip[0][1]        # -7.89
    y_crown_f = crown_poly[0][1]     # -1.75

    P_FL = (eave_lip[0][0], y_eave_f, Z_EAVE_TOP)
    P_FR = (eave_lip[1][0], y_eave_f, Z_EAVE_TOP)
    P_GL = (xg_l, y_eave_f, Z_EAVE_TOP)
    P_GR = (xg_r, y_eave_f, Z_EAVE_TOP)
    P_V  = (xg_c, y_crown_f, Z_RIDGE)            # vértice de limahoya en el borde de la corona
    P_CFL = (crown_poly[0][0], y_crown_f, Z_RIDGE)
    P_CFR = (crown_poly[1][0], y_crown_f, Z_RIDGE)

    # Faldones de la cubierta principal a cuatro aguas (espesor 0.10 m embutido sobre el plafón oscuro)
    bm_roof = pc.get("Cubierta principal a cuatro aguas", "techo_rojo", "building", "documented")
    add_slab_3d(bm_roof, [P_FL, P_GL, P_V, P_CFL], thickness=0.10)
    add_slab_3d(bm_roof, [P_GR, P_FR, P_CFR, P_V], thickness=0.10)
    for i in (1, 2, 3, 4):
        ni = (i + 1) % 5
        q = [
            (eave_lip[i][0], eave_lip[i][1], Z_EAVE_TOP),
            (eave_lip[ni][0], eave_lip[ni][1], Z_EAVE_TOP),
            (crown_poly[ni][0], crown_poly[ni][1], Z_RIDGE),
            (crown_poly[i][0], crown_poly[i][1], Z_RIDGE),
        ]
        add_slab_3d(bm_roof, q, thickness=0.10)
    # Tapa plana superior de la corona (cerrando el volumen estanco de la cubierta)
    add_prism_xy(bm_roof, crown_poly, Z_RIDGE - 0.22, Z_RIDGE + 0.02)
    crown_in = [(x * 0.96, y * 0.96) for x, y in crown_poly]
    add_frustum_xy(bm_roof, crown_poly, Z_RIDGE, crown_in, Z_RIDGE + 0.06)

    # Limatesas oscuras en las 5 aristas principales + limahoyas del hastial + nervaduras acanaladas
    for i in range(5):
        bp = eave_lip[i]
        tp = crown_poly[i]
        add_cyl_pts(bm_eave_doc, (bp[0], bp[1], Z_EAVE_TOP + 0.04),
                    (tp[0], tp[1], Z_RIDGE + 0.04), 0.062, 0.052, segs=6, smooth=False)
        if i in (1, 2, 3, 4):
            bp2 = eave_lip[(i + 1) % 5]
            tp2 = crown_poly[(i + 1) % 5]
            edge_len = math.hypot(bp2[0] - bp[0], bp2[1] - bp[1])
            n_seams = max(3, int(round(edge_len / 1.25)))
            for k in range(1, n_seams):
                t = k / n_seams
                add_cyl_pts(
                    bm_roof,
                    (bp[0] + (bp2[0] - bp[0]) * t, bp[1] + (bp2[1] - bp[1]) * t, Z_EAVE_TOP + 0.02),
                    (tp[0] + (tp2[0] - tp[0]) * t, tp[1] + (tp2[1] - tp[1]) * t, Z_RIDGE + 0.01),
                    0.024, 0.022, segs=4, smooth=False
                )
    # Nervaduras en alas delantera izquierda y derecha + limahoyas oscuras en el encuentro con el hastial
    for pa, pb, qa, qb in [(P_FL, P_GL, P_CFL, P_V), (P_GR, P_FR, P_V, P_CFR)]:
        for k in range(1, 4):
            t = k / 4.0
            add_cyl_pts(
                bm_roof,
                (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t, Z_EAVE_TOP + 0.02),
                (qa[0] + (qb[0] - qa[0]) * t, qa[1] + (qb[1] - qa[1]) * t, Z_RIDGE + 0.01),
                0.024, 0.022, segs=4, smooth=False
            )
    add_cyl_pts(bm_eave_doc, P_GL, P_V, 0.045, 0.042, segs=6, smooth=False)
    add_cyl_pts(bm_eave_doc, P_GR, P_V, 0.045, 0.042, segs=6, smooth=False)

    # Baranda ornamental de hierro forjado en la cumbrera (photo-1!)
    bm_crest = pc.get("Baranda de cumbrera", "hierro", "building", "documented")
    cx0, cx1 = -3.05, 2.55
    cy0, cy1 = -1.42, 1.42
    zc0 = Z_RIDGE + 0.04
    zc_bot = zc0 + 0.08
    zc_top = zc0 + 0.62
    crest_corners = [(cx0, cy0), (cx1, cy0), (cx1, cy1), (cx0, cy1)]
    for px, py in crest_corners:
        add_box_bounds(bm_crest, px - 0.032, px + 0.032, py - 0.032, py + 0.032, zc0 - 0.04, zc_top + 0.14)
        add_cyl_pts(bm_crest, (px, py, zc_top + 0.14), (px, py, zc_top + 0.22), 0.042, 0.015, segs=6)
    for i in range(4):
        p0 = crest_corners[i]
        p1 = crest_corners[(i + 1) % 4]
        add_cyl_pts(bm_crest, (p0[0], p0[1], zc_top), (p1[0], p1[1], zc_top), 0.024, 0.024, segs=6)
        add_cyl_pts(bm_crest, (p0[0], p0[1], zc_top - 0.10), (p1[0], p1[1], zc_top - 0.10), 0.016, 0.016, segs=6)
        add_cyl_pts(bm_crest, (p0[0], p0[1], zc_bot), (p1[0], p1[1], zc_bot), 0.020, 0.020, segs=6)
        elen = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        nb = max(6, int(round(elen / 0.20)))
        for k in range(1, nb):
            t = k / nb
            bx = p0[0] + (p1[0] - p0[0]) * t
            by = p0[1] + (p1[1] - p0[1]) * t
            add_box_bounds(bm_crest, bx - 0.013, bx + 0.013, by - 0.013, by + 0.013, zc0, zc_top)

    # ------------------------------------------------------------------
    # 5. HASTIAL FRONTAL TRIANGULAR DE LADRILLO + MIRADOR + BALCONCILLO (PHOTO-2)
    # ------------------------------------------------------------------
    p_gab = "Hastial frontal y mirador"
    bm_g_br = pc.get(p_gab, "ladrillo", "building", "documented")
    bm_g_st = pc.get(p_gab, "sillar", "building", "documented")
    bm_g_rf = pc.get(p_gab, "techo_rojo", "building", "documented")
    bm_g_ev = pc.get(p_gab, "alero_osc", "building", "documented")
    bm_g_ir = pc.get(p_gab, "hierro", "building", "documented")

    Z_G_BASE = Z_EAVE_TOP - 0.04   # 8.66 m
    Z_G_PEAK = Z_RIDGE - 0.14      # 11.01 m (estrictamente bajo el faldón rojo del hastial en 11.15 m!)
    GH = Z_G_PEAK - Z_G_BASE       # 2.35 m

    # Tímpano triangular de ladrillo perforado con arco de medio punto para la puerta del mirador
    gd_hw = 0.56                   # media anchura de la puerta del mirador (w = 1.12 m)
    gd_z0 = Z_EAVE_TOP + 0.14      # 8.84 m (apoyada limpia sobre el alero frontal, 100% libre!)
    gd_spring = gd_z0 + 0.80       # 9.64 m
    gd_apex = gd_spring + gd_hw    # arco de medio punto -> 10.20 m

    # Altura de la pendiente de la cubierta del hastial en cualquier u: Z_roof(u) = Z_RIDGE - 2.45 * |u| / g_valley_hw
    # El ladrillo del tímpano sigue Z_G_PEAK - (Z_G_PEAK - Z_G_BASE) * (|u| / g_hw), quedando SIEMPRE por debajo del techo!
    z_slope_at = lambda u_abs: Z_G_PEAK - GH * (u_abs / g_hw)
    # Bloque inferior bajo el umbral del mirador
    f_front.box(bm_g_br, -g_hw, g_hw, -0.36, 0.0, Z_WALL_TOP - 0.04, gd_z0)
    # Triángulos laterales izquierdo y derecho del muro del hastial (estrictamente dentro del valle!)
    f_front.prism_uz(bm_g_br, [(-g_hw, gd_z0), (-gd_hw, gd_z0), (-gd_hw, z_slope_at(gd_hw))], -0.36, 0.0)
    f_front.prism_uz(bm_g_br, [(gd_hw, gd_z0), (g_hw, gd_z0), (gd_hw, z_slope_at(gd_hw))], -0.36, 0.0)
    # Enjuta superior sobre el arco de medio punto hasta el vértice del hastial
    arch_g = segmental_arch_pts(0.0, gd_hw, gd_spring, gd_hw, segs=10)
    spandrel_g = list(arch_g) + [(gd_hw, z_slope_at(gd_hw)), (0.0, Z_G_PEAK), (-gd_hw, z_slope_at(gd_hw))]
    f_front.prism_uz(bm_g_br, spandrel_g, -0.36, 0.0, smooth_sides=True)
    # Respaldo estanco compacto justo detrás del vano del mirador (nunca toca los faldones ni las limahoyas!)
    f_front.box(bm_g_br, -gd_hw - 0.14, gd_hw + 0.14, -0.58, -0.34, gd_z0, gd_apex + 0.10)

    # Moldura inclinada crema (piedra caliza) bordeando las dos pendientes del hastial (photo-2!)
    for side in (-1, 1):
        u_out = side * g_hw
        u_in = side * (g_hw - 0.25)
        trim_poly = [
            (0.0, Z_G_PEAK - 0.02),
            (u_out, Z_G_BASE),
            (u_in, Z_G_BASE),
            (0.0, Z_G_PEAK - 0.22),
        ]
        f_front.prism_uz(bm_g_st, trim_poly, -0.04, 0.065)

    # Dos faldones triangulares EXACTOS de cubierta del hastial conectados en limahoya a P_V (0 sobresaliente!)
    P_PEAK_F = (xg_c, y_eave_f, Z_RIDGE)
    add_slab_3d(bm_g_rf, [P_GL, P_PEAK_F, P_V], thickness=0.10)
    add_slab_3d(bm_g_rf, [P_PEAK_F, P_GR, P_V], thickness=0.10)
    # Nervaduras acanaladas sobre ambos faldones del hastial
    for pe in (P_GL, P_GR):
        for k in range(1, 5):
            t = k / 5.0
            rp = (P_PEAK_F[0] + (P_V[0] - P_PEAK_F[0]) * t,
                  P_PEAK_F[1] + (P_V[1] - P_PEAK_F[1]) * t,
                  Z_RIDGE + 0.02)
            ep = (pe[0] + (P_V[0] - pe[0]) * t,
                  pe[1] + (P_V[1] - pe[1]) * t,
                  Z_EAVE_TOP + (Z_RIDGE - Z_EAVE_TOP) * t + 0.02)
            add_cyl_pts(bm_g_rf, rp, ep, 0.022, 0.022, segs=4, smooth=False)

    # Tapajuntas y alero inclinado oscuro grueso del frente del hastial alineado con P_GL..P_PEAK_F..P_GR (photo-2!)
    g_barge_hw = g_valley_hw + 0.04
    barge_poly = [
        (-g_barge_hw, Z_EAVE_TOP + 0.01),
        (0.0, Z_RIDGE + 0.05),
        (g_barge_hw, Z_EAVE_TOP + 0.01),
        (g_barge_hw - 0.22, Z_EAVE_TOP - 0.16),
        (0.0, Z_RIDGE - 0.22),
        (-g_barge_hw + 0.22, Z_EAVE_TOP - 0.16),
    ]
    f_front.prism_uz(bm_g_ev, barge_poly, 0.80, 1.07)
    # Plafón oscuro inclinado bajo el vuelo delantero del hastial (cierra completamente entre muro y tapajuntas!)
    soffit_poly = [
        (-g_barge_hw + 0.06, Z_EAVE_TOP - 0.04),
        (0.0, Z_RIDGE - 0.06),
        (g_barge_hw - 0.06, Z_EAVE_TOP - 0.04),
        (g_barge_hw - 0.28, Z_EAVE_TOP - 0.18),
        (0.0, Z_RIDGE - 0.24),
        (-g_barge_hw + 0.28, Z_EAVE_TOP - 0.18),
    ]
    f_front.prism_uz(bm_g_ev, soffit_poly, -0.02, 0.84)
    # Caballete oscuro en la cumbrera del hastial hasta la corona
    add_cyl_pts(bm_g_ev, (xg_c, y_eave_f - 0.04, Z_RIDGE + 0.04),
                (xg_c, y_crown_f + 0.05, Z_RIDGE + 0.04), 0.068, 0.062, segs=6, smooth=False)

    # Puerta-ventana turquesa en arco de medio punto con lamas del hastial (photo-2)
    build_turquoise_door(pc, f_front, 0.0, gd_hw * 2.0, gd_z0, gd_apex,
                         arch_rise=gd_hw, style="gable_arch", part_name=p_gab)

    # Balconcillo miniatura de hierro forjado en el hastial (photo-2!)
    build_iron_balcony(pc, f_front, 0.0, 2.02, gd_z0, 0.84,
                       bracket_us=[], rail_h=0.84, part_name=p_gab)
    # Zócalo oscuro moldurado del balconcillo apoyado limpiamente sobre el alero frontal
    f_front.box(bm_g_ev, -1.04, 1.04, -0.04, 0.88, Z_EAVE_TOP - 0.02, gd_z0 - 0.06)
    # Mástil delgado vertical oscuro al costado izquierdo del balconcillo del hastial (photo-2!)
    f_front.cyl(bm_g_ir, (-0.36, 0.80, Z_EAVE_TOP - 0.02), (-0.36, 0.80, Z_RIDGE + 0.88), 0.024, 0.018, segs=6)

    # ------------------------------------------------------------------
    # 6. MARQUESINAS ROJAS ACANALADAS Y BALCONES DE HIERRO FORJADO
    # ------------------------------------------------------------------
    # A. Fachada larga frontal (-Y, photo-2)
    # Marquesina corrida de planta baja (14.24 m de largo, 1.85 m de vuelo, 6 ménsulas en machones)
    build_corrugated_canopy(
        pc, f_front, 0.0, 14.24, z_wall=3.82, proj=1.85, drop=0.60,
        bracket_us=[-6.32, -3.72, -1.14, 1.14, 3.72, 6.32]
    )
    # Marquesinas altas del segundo piso (ala izquierda, bloque central corrido de 3 vanos, ala derecha)
    build_corrugated_canopy(pc, f_front, -5.05, 2.15, z_wall=7.74, proj=0.95, drop=0.30,
                            bracket_us=[-5.92, -4.18])
    build_corrugated_canopy(pc, f_front,  0.00, 6.86, z_wall=7.74, proj=1.00, drop=0.32,
                            bracket_us=[-3.22, -1.09, 1.09, 3.22])
    build_corrugated_canopy(pc, f_front,  5.05, 2.15, z_wall=7.74, proj=0.95, drop=0.30,
                            bracket_us=[4.18, 5.92])
    # Balcones del segundo piso (1+3+1)
    build_iron_balcony(pc, f_front, -5.05, 1.96, Z_U0, 0.76, bracket_us=[-5.84, -4.26])
    build_iron_balcony(pc, f_front,  0.00, 6.50, Z_U0, 0.78,
                       bracket_us=[-3.06, -1.84, -0.62, 0.62, 1.84, 3.06])
    build_iron_balcony(pc, f_front,  5.05, 1.96, Z_U0, 0.76, bracket_us=[4.26, 5.84])
    # Rótulo "ESTACION MONTOYA" entre la marquesina baja y el balcón central
    build_signboard(pc, f_front, 0.0, z_bot=3.86, z_top=4.42, width=5.65)

    # B. Esquina ochavada (+X/-Y, photo-1 derecha)
    build_corrugated_canopy(pc, f_chamf, 0.0, 2.04, z_wall=3.82, proj=0.96, drop=0.36,
                            bracket_us=[-0.86, 0.86])
    build_corrugated_canopy(pc, f_chamf, 0.0, 2.02, z_wall=7.74, proj=0.88, drop=0.28,
                            bracket_us=[-0.84, 0.84])
    build_iron_balcony(pc, f_chamf, 0.0, 1.88, Z_U0, 0.68, bracket_us=[-0.74, 0.74])

    # C. Costado corto (+X, photo-1)
    # Marquesina corrida de planta baja (cubre los 3 tramos lejos del chaflán, respetando la caja de escalera!)
    build_corrugated_canopy(
        pc, f_right, 1.50, 8.30, z_wall=3.82, proj=1.76, drop=0.58,
        bracket_us=[-2.48, -0.25, 1.55, 3.68, 5.34]
    )
    # Marquesinas altas (grupo de 2 vanos junto al chaflán + 1 vano hacia el fondo)
    build_corrugated_canopy(pc, f_right, -2.575, 4.65, z_wall=7.74, proj=0.94, drop=0.30,
                            bracket_us=[-4.72, -3.28, -1.87, -0.43])
    build_corrugated_canopy(pc, f_right,  2.80,  2.20, z_wall=7.74, proj=0.94, drop=0.30,
                            bracket_us=[1.88, 3.72])
    # Balcones altos (balcón corrido de 2 vanos con 5 ménsulas + balcón individual)
    build_iron_balcony(pc, f_right, -2.575, 4.36, Z_U0, 0.76,
                       bracket_us=[-4.55, -3.56, -2.575, -1.59, -0.60])
    build_iron_balcony(pc, f_right,  2.80,  1.96, Z_U0, 0.76, bracket_us=[2.02, 3.58])

    # ------------------------------------------------------------------
    # 7. BAJANTES DE AGUAS LLUVIAS (INCLUYENDO BAJANTE EN Y) Y FAROLES COLGANTES
    # ------------------------------------------------------------------
    bm_pipe = pc.get("Bajantes y faroles de hierro", "hierro", "building", "documented")

    # Bajantes verticales flanqueando el pabellón central de la fachada larga (photo-2)
    for up in (-3.72, 3.72):
        f_front.cyl(bm_pipe, (up, 0.10, Z_PLAZA), (up, 0.10, Z_WALL_TOP - 0.06), 0.060, 0.060, segs=8)
        # Codo superior limpio bajo el plafón hasta la canaleta del alero
        f_front.cyl(bm_pipe, (up, 0.10, Z_WALL_TOP - 0.06), (up, EAVE_OUT - 0.04, Z_WALL_TOP + 0.02), 0.052, 0.052, segs=8)
        for zc in (1.2, 2.6, 5.2, 6.8):
            f_front.box(bm_pipe, up - 0.082, up + 0.082, 0.0, 0.15, zc - 0.028, zc + 0.028)

    # Bajante icónica en Y en el centro del costado corto (photo-1!)
    uy = 0.75
    f_right.cyl(bm_pipe, (uy, 0.10, Z_PLAZA), (uy, 0.10, Z_WALL_TOP - 0.06), 0.062, 0.062, segs=8)
    f_right.cyl(bm_pipe, (uy, 0.10, Z_WALL_TOP - 0.06), (uy, EAVE_OUT - 0.04, Z_WALL_TOP + 0.02), 0.052, 0.052, segs=8)
    # Ramales diagonales en Y recogiendo el agua de las dos marquesinas altas (photo-1!)
    f_right.cyl(bm_pipe, (uy, 0.10, 6.10), (-0.25, 0.24, 7.42), 0.042, 0.042, segs=8)
    f_right.cyl(bm_pipe, (uy, 0.10, 6.10), ( 1.70, 0.24, 7.42), 0.042, 0.042, segs=8)
    # Nudo de unión y abrazaderas
    f_right.cyl(bm_pipe, (uy, 0.10, 6.02), (uy, 0.10, 6.18), 0.085, 0.085, segs=10)
    for zc in (1.2, 2.6, 4.6, 7.3):
        f_right.box(bm_pipe, uy - 0.085, uy + 0.085, 0.0, 0.16, zc - 0.03, zc + 0.03)

    # Bajante vertical junto a la arista del chaflán (photo-1 extremo derecho)
    f_chamf.cyl(bm_pipe, (-len_ch * 0.5 + 0.08, 0.10, Z_PLAZA),
                (-len_ch * 0.5 + 0.08, 0.10, Z_WALL_TOP - 0.02), 0.052, 0.052, segs=8)

    # Faroles colgantes negros bajo cada una de las 9 puertas altas (photo-1 y photo-2)
    for uf in (-5.05, -2.18, 0.0, 2.18, 5.05):
        build_hanging_lantern(pc, f_front, uf, z_attach=7.55, d_pos=0.46)
    build_hanging_lantern(pc, f_chamf, 0.0, z_attach=7.55, d_pos=0.44)
    for ur in (-3.70, -1.45, 2.80):
        build_hanging_lantern(pc, f_right, ur, z_attach=7.55, d_pos=0.46)

    # ------------------------------------------------------------------
    # 8. PLAZA PAVIMENTADA EN LADRILLO CON JUNTAS CLARAS (ROLE="CONTEXT")
    # ------------------------------------------------------------------
    p_plaza = "Plaza de ladrillo"
    bm_pz = pc.get(p_plaza, "plaza_ladrillo", "context", "documented")
    bm_jt = pc.get(p_plaza, "sillar_claro", "context", "documented")

    px0, px1 = -12.0, 12.6
    py0, py1 = -11.4, 9.6
    # Plataforma principal apoyada exactamente en Z = 0.0
    add_box_bounds(bm_pz, px0, px1, py0, py1, 0.0, Z_PLAZA)
    # Bordillo perimetral limpio en piedra clara
    curb_w = 0.24
    add_box_bounds(bm_jt, px0, px1, py0, py0 + curb_w, 0.0, Z_PLAZA + 0.018)
    add_box_bounds(bm_jt, px0, px1, py1 - curb_w, py1, 0.0, Z_PLAZA + 0.018)
    add_box_bounds(bm_jt, px0, px0 + curb_w, py0, py1, 0.0, Z_PLAZA + 0.018)
    add_box_bounds(bm_jt, px1 - curb_w, px1, py0, py1, 0.0, Z_PLAZA + 0.018)

    # Retícula ortogonal de juntas claras en la plaza de ladrillo (exacta a photo-1!)
    x_lines = [-9.0, -6.0, -3.0, 0.0, 3.0, 6.0, 9.0]
    y_lines = [-8.6, -5.6, -2.6, 0.4, 3.4, 6.4]
    for gx in x_lines:
        add_box_bounds(bm_jt, gx - 0.055, gx + 0.055, py0 + curb_w, py1 - curb_w, Z_PLAZA - 0.01, Z_PLAZA + 0.008)
    for gy in y_lines:
        add_box_bounds(bm_jt, px0 + curb_w, px1 - curb_w, gy - 0.055, gy + 0.055, Z_PLAZA - 0.01, Z_PLAZA + 0.008)

    return pc


# ==============================================================================
# PUNTO DE ENTRADA CLI Y EXPORTACIÓN GLB + .BLEND
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit(
            "Uso: blender -b --factory-startup --python estacion-montoya.py -- "
            "<salida.glb> [--save-blend <ruta.blend>]"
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

    # Crear materiales base Principled BSDF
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

    pc = build_estacion_montoya()
    objs = pc.build_objects(scene, materials)

    # Garantizar apoyo exacto en Z = 0.0
    min_z = min(v.co.z for o in objs for v in o.data.vertices)
    if abs(min_z) > 1e-5:
        for o in objs:
            for v in o.data.vertices:
                v.co.z -= min_z
            o.data.update()
        min_z = min(v.co.z for o in objs for v in o.data.vertices)

    # Actualizar todos los materiales a PBR texturizados CC0 + UVs métricos
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from pbr_lib import upgrade_objects_to_pbr
    upgrade_objects_to_pbr(objs, palette_spec=PALETTE_SPEC)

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
