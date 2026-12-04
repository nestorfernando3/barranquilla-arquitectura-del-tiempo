"""
Generador Blender (bpy + bmesh) del Hotel El Prado (1930, Burdette Higgins /
Karl C. Parrish, barrio El Prado, Barranquilla) para
Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons):
- photo-1.jpg: Jdvillalobos, CC BY-SA 4.0 — vista de jardín y patio hacia la
  piscina central, la torre central y las galerías arqueadas en U.
- photo-2.jpg: Jdvillalobos, CC BY-SA 4.0 — panorámica de la piscina central
  enmarcada por las alas bajas en U con arcadas profundas, balaustradas,
  tejadillo de teja española, galería arqueada superior y escalinata lateral.
- photo-3.jpg: Jdvillalobos, CC BY-SA 4.0 — escorzo exterior del estuco crema,
  molduras blancas de entrepiso, vanos altos y torre central.
- photo-4.jpg: Jdvillalobos, dominio público — fachada exterior con vanos
  arqueados en planta baja, ventanas altas rectangulares y pórtico vehicular
  arqueado con cubierta de teja española (porte-cochère).

Criterios curatoriales respetados:
- Conjunto neocolonial español / republicano tropical en U de tres alas bajas
  de dos plantas en estuco crema-beige cálido en torno a la piscina central.
- Arcadas y loggias genuinamente huecas y profundas (corredor transitable en
  sombra), con columnas/pilares moldurados, arcos de medio punto con arquivoltas
  blancas, balaustradas clásicas torneadas y puertas francesas de madera.
- Torre central sobresaliendo EXACTAMENTE UNA PLANTA sobre las alas laterales,
  con portal principal en arco, terraza con balaustrada, ventanas triples en
  arco con recercos blancos, cornisa denticulada y cubierta inclinada de teja.
- Cubiertas inclinadas de teja española a cuatro aguas con aleros volados,
  canecillos de madera, cumbreras y limatesas.
- Piscina de contexto con agua turquesa ondulada, borde elevado de travertino,
  fuente escalonada, escalerillas metálicas, senderos con bandas de ladrillo y
  jardineras tropicales discretas (sin salones interiores, ampliaciones ni
  toldos de tela como geometría permanente).

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Fachada principal (apertura del patio en U y piscina) mirando hacia Blender -Y
  -> glTF +Z (frontAxis="+z").
- Base apoyada exactamente en Z = 0.0.
- Cada objeto de malla lleva exactamente un material, transformación identidad,
  nombre semántico "hotel-el-prado · <parte>" y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python hotel-el-prado.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector

SLUG = "hotel-el-prado"
DISPLAY_NAME = "Hotel El Prado"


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


# Nota: terracotta_diff.jpg (media ~0.63/0.41/0.29) y brick_diff.jpg (~0.59/0.50/0.42)
# ya poseen pigmentación cálida propia, por lo que su tinte multiplicador se calibra
# luminoso para conservar el rojo-terracota soleado de las fotografías.
PALETTE = {
    "estuco_crema":    ("#efe3cb", 0.85, 0.02),  # estuco crema-beige soleado (alas, torre, arcos)
    "estuco_sombra":   ("#ddd0b6", 0.88, 0.02),  # crema cálido atenuado (muros internos de loggia y zócalo)
    "moldura_blanca":  ("#faf6ec", 0.78, 0.03),  # marfil claro (arquivoltas, cornisas, capiteles, balaustradas, alféizares)
    "teja_espanola":   ("#ee9f7e", 0.84, 0.02),  # cubierta de teja española de barro cocido (terracotta PBR)
    "teja_cumbrera":   ("#da8666", 0.86, 0.02),  # tejas de cumbrera, limatesas y boquilla de alero
    "madera_caoba":    ("#5b351f", 0.62, 0.04),  # caoba oscura (puertas francesas, canecillos, vigas de galería)
    "vidrio_galeria":  ("#1a2936", 0.15, 0.18),  # acristalamiento oscuro reflectante en vanos y puertas
    "carp_blanca":     ("#f5f0e5", 0.72, 0.03),  # palillería blanca de puertas francesas y lunetos radiales
    "travertino":      ("#e5ddcc", 0.82, 0.02),  # piedra travertino clara (borde piscina, escalinatas, bordillos)
    "agua_piscina":    ("#1bc8ee", 0.13, 0.05),  # agua turquesa luminosa con ondas (water_pool PBR)
    "azulejo_piscina": ("#1b6ba0", 0.30, 0.05),  # cerámica azul cobalto del vaso y fuente de piscina
    "pavimento_patio": ("#c6beb1", 0.90, 0.01),  # gravilla lavada / terraza de senderos del patio (paving PBR)
    "ladrillo_patio":  ("#e0997d", 0.88, 0.02),  # bandas de ladrillo rojo en senderos y acceso vehicular (brick PBR)
    "hierro_forjado":  ("#232629", 0.42, 0.68),  # barandas de hierro forjado
    "acero_piscina":   ("#d2d9df", 0.20, 0.88),  # escalerillas de acero inoxidable en la piscina
    "jardin_cesped":   ("#4f7b3b", 0.92, 0.01),  # césped recortado de jardineras de borde (contexto)
    "jardin_follaje":  ("#39622b", 0.86, 0.01),  # arbustos tropicales bajos y discretos (contexto)
}

PALETTE_SPEC = {
    "mat-estuco_crema":    ("stucco", 0.36),
    "mat-estuco_sombra":   ("stucco", 0.40),
    "mat-moldura_blanca":  ("stucco", 0.24),
    "mat-teja_espanola":   ("terracotta", 0.78),
    "mat-teja_cumbrera":   ("terracotta", 0.64),
    "mat-madera_caoba":    ("wood", 0.48),
    "mat-vidrio_galeria":  (None, 0.0),
    "mat-carp_blanca":     ("wood", 0.22),
    "mat-travertino":      ("stone", 0.48),
    "mat-agua_piscina":    ("water_pool", 0.50),
    "mat-azulejo_piscina": ("stone", 0.24),
    "mat-pavimento_patio": ("paving", 0.54),
    "mat-ladrillo_patio":  ("brick", 0.62),
    "mat-hierro_forjado":  ("metal", 0.34),
    "mat-acero_piscina":   ("metal", 0.18),
    "mat-jardin_cesped":   ("stucco", 0.44),
    "mat-jardin_follaje":  ("stucco", 0.48),
}


# ==============================================================================
# UTILIDADES BMESH CON NORMALES VERIFICADAS Y SÓLIDOS CERRADOS
# ==============================================================================

class PartCollector:
    """Agrupa bmeshes por (nombre_semántico, material, role, evidence).
    Cada grupo produce un único objeto Blender de un solo material con
    transformación identidad, cero degenerados y cero normales invertidas.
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

        mat_labels = {
            "estuco_crema":    "estuco crema",
            "estuco_sombra":   "estuco galería",
            "moldura_blanca":  "moldura blanca",
            "teja_espanola":   "teja española",
            "teja_cumbrera":   "cumbrera teja",
            "madera_caoba":    "madera caoba",
            "vidrio_galeria":  "vidrio",
            "carp_blanca":     "palillería blanca",
            "travertino":      "travertino",
            "agua_piscina":    "agua turquesa",
            "azulejo_piscina": "azulejo piscina",
            "pavimento_patio": "pavimento",
            "ladrillo_patio":  "banda ladrillo",
            "hierro_forjado":  "hierro forjado",
            "acero_piscina":   "acero inox",
            "jardin_cesped":   "césped",
            "jardin_follaje":  "follaje bajo",
        }

        objs = []
        for (part_name, mat_key, role, evidence), bm in self.buckets.items():
            # Cada primitiva ya es un sólido cerrado con normales orientadas hacia afuera.
            # Usar ngon_method='EAR_CLIP' garantiza que cualquier polígono respete su contorno exacto.
            bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='EAR_CLIP')

            bad_faces = [f for f in bm.faces if not f.is_valid or f.calc_area() < 1e-7]
            if bad_faces:
                bmesh.ops.delete(bm, geom=bad_faces, context='FACES')
            orphan_verts = [v for v in bm.verts if len(v.link_faces) == 0]
            if orphan_verts:
                bmesh.ops.delete(bm, geom=orphan_verts, context='VERTS')

            if len(bm.faces) == 0:
                bm.free()
                continue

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


def _merge_bmesh(dst, src, smooth=None, recalc=True):
    """Copia geometría de src a dst (vmap por objeto BMVert!), asegurando normales
    hacia afuera por sólido independiente, y libera src.
    """
    if recalc and len(src.faces) > 0:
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


def add_box(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, bevel=0.0):
    """Caja cerrada centrada en (cx, cy, cz) con tamaño (sx, sy, sz)."""
    if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
        return
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=(sx, sy, sz), verts=tmp.verts)
    if bevel > 0.0:
        b = min(bevel, sx * 0.25, sy * 0.25, sz * 0.25)
        if b > 5e-4:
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


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=12, smooth=True, phase=0.0):
    """Cilindro o tronco de cono cerrado vertical de z0 a z1."""
    if r_top is None:
        r_top = r_bot
    h = z1 - z0
    if h <= 1e-4 or max(r_bot, r_top) <= 1e-4:
        return
    tmp = bmesh.new()
    rings = []
    for z, r in [(z0, r_bot), (z1, r_top)]:
        if r > 1e-4:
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
            tmp.faces.new((b_ring[i], b_ring[ni], t_ring[ni], t_ring[i])).smooth = smooth
        tmp.faces.new(list(reversed(b_ring))).smooth = False
        tmp.faces.new(t_ring).smooth = False
    elif len(b_ring) == segs and len(t_ring) == 1:
        apex = t_ring[0]
        for i in range(segs):
            ni = (i + 1) % segs
            tmp.faces.new((b_ring[i], b_ring[ni], apex)).smooth = smooth
        tmp.faces.new(list(reversed(b_ring))).smooth = False
    elif len(b_ring) == 1 and len(t_ring) == segs:
        apex = b_ring[0]
        for i in range(segs):
            ni = (i + 1) % segs
            tmp.faces.new((apex, t_ring[ni], t_ring[i])).smooth = smooth
        tmp.faces.new(t_ring).smooth = False
    _merge_bmesh(bm, tmp)


def add_lathe(bm, cx, cy, profile_rz, segs=6, smooth=True, phase=0.0):
    """Sólido de revolución cerrado a partir de (r, z) ordenados de abajo a arriba."""
    tmp = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r <= 1e-4:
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
        if len(r0) == segs and len(r1) == segs:
            for i in range(segs):
                ni = (i + 1) % segs
                tmp.faces.new((r0[i], r0[ni], r1[ni], r1[i])).smooth = smooth
        elif len(r0) == 1 and len(r1) == segs:
            for i in range(segs):
                ni = (i + 1) % segs
                tmp.faces.new((r0[0], r1[ni], r1[i])).smooth = smooth
        elif len(r0) == segs and len(r1) == 1:
            for i in range(segs):
                ni = (i + 1) % segs
                tmp.faces.new((r0[i], r0[ni], r1[0])).smooth = smooth
    if len(rings[-1]) == segs:
        tmp.faces.new(rings[-1]).smooth = False
    _merge_bmesh(bm, tmp)


def add_beam(bm, p0, p1, radius, segs=6, smooth=True):
    """Tubo/cilindro cerrado entre dos puntos 3D arbitrarios p0 y p1."""
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length <= 1e-4 or radius <= 1e-4:
        return
    z_ax = dv / length
    up = Vector((0.0, 0.0, 1.0)) if abs(z_ax.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    x_ax = up.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()

    tmp = bmesh.new()
    r0, r1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        off = (x_ax * math.cos(a) + y_ax * math.sin(a)) * radius
        r0.append(tmp.verts.new(v0 + off))
        r1.append(tmp.verts.new(v1 + off))
    for i in range(segs):
        ni = (i + 1) % segs
        tmp.faces.new((r0[i], r0[ni], r1[ni], r1[i])).smooth = smooth
    tmp.faces.new(list(reversed(r0))).smooth = False
    tmp.faces.new(r1).smooth = False
    _merge_bmesh(bm, tmp)


def add_prism_xz(bm, pts_xz, y0, y1, cx=0.0, cz=0.0, smooth_sides=False):
    """Extruye un polígono 2D CONVEXO (x, z) en XZ a lo largo de Y de y0 a y1."""
    if len(pts_xz) < 3 or abs(y1 - y0) <= 1e-4:
        return
    if y0 > y1:
        y0, y1 = y1, y0
    area = 0.0
    n = len(pts_xz)
    for i in range(n):
        xa, za = pts_xz[i]
        xb, zb = pts_xz[(i + 1) % n]
        area += xa * zb - xb * za
    if abs(area) < 1e-7:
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
    _merge_bmesh(bm, tmp)


def add_prism_yz(bm, pts_yz, x0, x1, cy=0.0, cz=0.0, smooth_sides=False):
    """Extruye un polígono 2D CONVEXO (y, z) en YZ a lo largo de X de x0 a x1."""
    if len(pts_yz) < 3 or abs(x1 - x0) <= 1e-4:
        return
    if x0 > x1:
        x0, x1 = x1, x0
    area = 0.0
    n = len(pts_yz)
    for i in range(n):
        ya, za = pts_yz[i]
        yb, zb = pts_yz[(i + 1) % n]
        area += ya * zb - yb * za
    if abs(area) < 1e-7:
        return
    pts = list(pts_yz) if area > 0 else list(reversed(pts_yz))

    tmp = bmesh.new()
    v_neg = [tmp.verts.new((x0, cy + y, cz + z)) for y, z in pts]
    v_pos = [tmp.verts.new((x1, cy + y, cz + z)) for y, z in pts]
    tmp.faces.new(list(reversed(v_neg))).smooth = False
    tmp.faces.new(v_pos).smooth = False
    for i in range(n):
        ni = (i + 1) % n
        tmp.faces.new((v_neg[i], v_neg[ni], v_pos[ni], v_pos[i])).smooth = smooth_sides
    _merge_bmesh(bm, tmp)


def add_sloped_slab(bm, top_pts, thickness=0.16):
    """Losa inclinada cerrada (triángulo o cuadrilátero) extruida verticalmente
    hacia abajo (-Z) para lograr limatesas y limahoyas a 45° perfectamente limpias.
    """
    n = len(top_pts)
    if n < 3 or thickness <= 1e-4:
        return
    area = 0.0
    for i in range(n):
        xa, ya = top_pts[i][0], top_pts[i][1]
        xb, yb = top_pts[(i + 1) % n][0], top_pts[(i + 1) % n][1]
        area += xa * yb - xb * ya
    if abs(area) < 1e-7:
        return
    pts = list(top_pts) if area > 0 else list(reversed(top_pts))

    tmp = bmesh.new()
    top_v = [tmp.verts.new((p[0], p[1], p[2])) for p in pts]
    bot_v = [tmp.verts.new((p[0], p[1], p[2] - thickness)) for p in pts]
    tmp.faces.new(top_v).smooth = False
    tmp.faces.new(list(reversed(bot_v))).smooth = False
    for i in range(n):
        ni = (i + 1) % n
        tmp.faces.new((bot_v[i], bot_v[ni], top_v[ni], top_v[i])).smooth = False
    _merge_bmesh(bm, tmp)


def round_arch_pts(half_w, spring_z, segs=10, rise=None):
    """Puntos de un arco de medio punto (o rebajado si rise != half_w) de -half_w a +half_w."""
    r_z = half_w if rise is None else rise
    pts = []
    for i in range(segs + 1):
        ang = math.pi * (1.0 - i / segs)
        pts.append((half_w * math.cos(ang), spring_z + r_z * math.sin(ang)))
    return pts


def add_round_arch_band_x(bm, cx, y0, y1, half_w_in, spring_z, thickness,
                          segs=10, rise=None, extend_down=0.0):
    """Arquivolta / moldura semicircular abierta orientada sobre el eje X (fachada -Y/+Y)."""
    if y0 > y1:
        y0, y1 = y1, y0
    r_z = half_w_in if rise is None else rise
    inner = round_arch_pts(half_w_in, spring_z, segs=segs, rise=r_z)
    outer = round_arch_pts(half_w_in + thickness, spring_z, segs=segs, rise=r_z + thickness)
    if extend_down > 1e-4:
        inner = [(-half_w_in, spring_z - extend_down)] + inner + [(half_w_in, spring_z - extend_down)]
        outer = [(-half_w_in - thickness, spring_z - extend_down)] + outer + [(half_w_in + thickness, spring_z - extend_down)]

    tmp = bmesh.new()
    n = len(inner)
    fi = [tmp.verts.new((cx + u, y0, z)) for u, z in inner]
    fo = [tmp.verts.new((cx + u, y0, z)) for u, z in outer]
    bi = [tmp.verts.new((cx + u, y1, z)) for u, z in inner]
    bo = [tmp.verts.new((cx + u, y1, z)) for u, z in outer]
    for i in range(n - 1):
        tmp.faces.new((fo[i], fi[i], fi[i + 1], fo[i + 1])).smooth = False
        tmp.faces.new((bi[i], bo[i], bo[i + 1], bi[i + 1])).smooth = False
        tmp.faces.new((fi[i], bi[i], bi[i + 1], fi[i + 1])).smooth = True
        tmp.faces.new((bo[i], fo[i], fo[i + 1], bo[i + 1])).smooth = True
    tmp.faces.new((fo[0], bo[0], bi[0], fi[0])).smooth = False
    tmp.faces.new((fi[-1], bi[-1], bo[-1], fo[-1])).smooth = False
    _merge_bmesh(bm, tmp)


def add_round_arch_band_y(bm, cy, x0, x1, half_w_in, spring_z, thickness,
                          segs=10, rise=None, extend_down=0.0):
    """Arquivolta / moldura semicircular abierta orientada sobre el eje Y (fachada -X/+X)."""
    if x0 > x1:
        x0, x1 = x1, x0
    r_z = half_w_in if rise is None else rise
    inner = round_arch_pts(half_w_in, spring_z, segs=segs, rise=r_z)
    outer = round_arch_pts(half_w_in + thickness, spring_z, segs=segs, rise=r_z + thickness)
    if extend_down > 1e-4:
        inner = [(-half_w_in, spring_z - extend_down)] + inner + [(half_w_in, spring_z - extend_down)]
        outer = [(-half_w_in - thickness, spring_z - extend_down)] + outer + [(half_w_in + thickness, spring_z - extend_down)]

    tmp = bmesh.new()
    n = len(inner)
    li = [tmp.verts.new((x0, cy + u, z)) for u, z in inner]
    lo = [tmp.verts.new((x0, cy + u, z)) for u, z in outer]
    ri = [tmp.verts.new((x1, cy + u, z)) for u, z in inner]
    ro = [tmp.verts.new((x1, cy + u, z)) for u, z in outer]
    for i in range(n - 1):
        tmp.faces.new((li[i], lo[i], lo[i + 1], li[i + 1])).smooth = False
        tmp.faces.new((ro[i], ri[i], ri[i + 1], ro[i + 1])).smooth = False
        tmp.faces.new((ri[i], li[i], li[i + 1], ri[i + 1])).smooth = True
        tmp.faces.new((lo[i], ro[i], ro[i + 1], lo[i + 1])).smooth = True
    tmp.faces.new((li[0], ri[0], ro[0], lo[0])).smooth = False
    tmp.faces.new((lo[-1], ro[-1], ri[-1], li[-1])).smooth = False
    _merge_bmesh(bm, tmp)


# ==============================================================================
# COMPONENTES ARQUITECTÓNICOS DEL HOTEL EL PRADO
# ==============================================================================

def add_wall_with_round_arch_x(bm, cx, y0, y1, z0, z1, wall_hw, open_hw,
                               open_z0, spring_z, rise=None, segs=10):
    """Tramo de muro sólido sobre eje X (fachada -Y/+Y) con vano en arco de medio
    punto GENUINAMENTE PERFORADO construido exclusivamente con prismas de quads
    estrictamente CONVEXOS (perfil semicircular impecable sin puentes triangulares).
    """
    if y0 > y1:
        y0, y1 = y1, y0
    r_z = open_hw if rise is None else rise
    # Antepecho inferior si existe
    if open_z0 > z0 + 1e-4:
        add_box_bounds(bm, cx - wall_hw, cx + wall_hw, y0, y1, z0, open_z0)
    # Jambas laterales completas hasta z1 (evita cóncavos en las esquinas!)
    if wall_hw > open_hw + 1e-4:
        add_box_bounds(bm, cx - wall_hw, cx - open_hw, y0, y1, open_z0, z1)
        add_box_bounds(bm, cx + open_hw, cx + wall_hw, y0, y1, open_z0, z1)

    # Enjuta sobre el arco dividida en una sola malla cerrada de franjas verticales convexas
    arch = round_arch_pts(open_hw, spring_z, segs=segs, rise=r_z)
    tmp = bmesh.new()
    n = len(arch)
    fa = [tmp.verts.new((cx + u, y0, z)) for u, z in arch]
    ft = [tmp.verts.new((cx + u, y0, z1)) for u, _ in arch]
    ba = [tmp.verts.new((cx + u, y1, z)) for u, z in arch]
    bt = [tmp.verts.new((cx + u, y1, z1)) for u, _ in arch]

    for i in range(n - 1):
        # Cara frontal (-Y) y trasera (+Y): trapecios estrictamente convexos!
        tmp.faces.new((fa[i], fa[i + 1], ft[i + 1], ft[i])).smooth = False
        tmp.faces.new((ba[i + 1], ba[i], bt[i], bt[i + 1])).smooth = False
        # Intrados suave del arco (mirando hacia el hueco interior)
        tmp.faces.new((fa[i + 1], fa[i], ba[i], ba[i + 1])).smooth = True
        # Cara superior en z1
        tmp.faces.new((ft[i], ft[i + 1], bt[i + 1], bt[i])).smooth = False
    # Tapas verticales laterales en ±open_hw (cierran el sólido 100% manifold)
    tmp.faces.new((fa[0], ft[0], bt[0], ba[0])).smooth = False
    tmp.faces.new((fa[-1], ba[-1], bt[-1], ft[-1])).smooth = False
    _merge_bmesh(bm, tmp)


def add_wall_with_round_arch_y(bm, cy, x0, x1, z0, z1, wall_hw, open_hw,
                               open_z0, spring_z, rise=None, segs=10):
    """Tramo de muro sólido sobre eje Y (fachada -X/+X) con vano en arco de medio
    punto GENUINAMENTE PERFORADO usando franjas verticales estrictamente convexas.
    """
    if x0 > x1:
        x0, x1 = x1, x0
    r_z = open_hw if rise is None else rise
    if open_z0 > z0 + 1e-4:
        add_box_bounds(bm, x0, x1, cy - wall_hw, cy + wall_hw, z0, open_z0)
    if wall_hw > open_hw + 1e-4:
        add_box_bounds(bm, x0, x1, cy - wall_hw, cy - open_hw, open_z0, z1)
        add_box_bounds(bm, x0, x1, cy + open_hw, cy + wall_hw, open_z0, z1)

    arch = round_arch_pts(open_hw, spring_z, segs=segs, rise=r_z)
    tmp = bmesh.new()
    n = len(arch)
    la = [tmp.verts.new((x0, cy + u, z)) for u, z in arch]
    lt = [tmp.verts.new((x0, cy + u, z1)) for u, _ in arch]
    ra = [tmp.verts.new((x1, cy + u, z)) for u, z in arch]
    rt = [tmp.verts.new((x1, cy + u, z1)) for u, _ in arch]

    for i in range(n - 1):
        tmp.faces.new((la[i + 1], la[i], lt[i], lt[i + 1])).smooth = False
        tmp.faces.new((ra[i], ra[i + 1], rt[i + 1], rt[i])).smooth = False
        tmp.faces.new((la[i], la[i + 1], ra[i + 1], ra[i])).smooth = True
        tmp.faces.new((lt[i + 1], lt[i], rt[i], rt[i + 1])).smooth = False
    tmp.faces.new((la[0], ra[0], rt[0], lt[0])).smooth = False
    tmp.faces.new((la[-1], lt[-1], rt[-1], ra[-1])).smooth = False
    _merge_bmesh(bm, tmp)


def add_arcade_pier_decor(bm_white, cx, cy, z_floor, z_spring, w_x=0.44, w_y=0.44):
    """Basa escalonada e imposta clásica blanca para cada pilar de loggia."""
    hx, hy = w_x * 0.5, w_y * 0.5
    add_box_bounds(bm_white, cx - hx - 0.055, cx + hx + 0.055,
                   cy - hy - 0.055, cy + hy + 0.055, z_floor, z_floor + 0.16)
    add_box_bounds(bm_white, cx - hx - 0.03, cx + hx + 0.03,
                   cy - hy - 0.03, cy + hy + 0.03, z_floor + 0.16, z_floor + 0.24)
    add_box_bounds(bm_white, cx - hx - 0.04, cx + hx + 0.04,
                   cy - hy - 0.04, cy + hy + 0.04, z_spring - 0.16, z_spring - 0.07)
    add_box_bounds(bm_white, cx - hx - 0.08, cx + hx + 0.08,
                   cy - hy - 0.08, cy + hy + 0.08, z_spring - 0.07, z_spring + 0.03)


def add_turned_baluster(bm, cx, cy, z0, z1, r_max=0.055, segs=5):
    """Balaustre clásico neocolonial torneado (perfil estilizado de 5 anillos)."""
    h = z1 - z0
    if h <= 0.15:
        return
    prof = [
        (r_max * 0.88, z0),
        (r_max * 0.48, z0 + h * 0.18),
        (r_max * 1.00, z0 + h * 0.46),
        (r_max * 0.45, z0 + h * 0.78),
        (r_max * 0.88, z1),
    ]
    add_lathe(bm, cx, cy, prof, segs=segs, smooth=True)


def add_balustrade_x(bm_white, x0, x1, cy, z_base, height=0.88, n_bal=4, segs=5):
    """Tramo de balaustrada clásica a lo largo de X (zócalo, balaustres y pasamanos)."""
    span = x1 - x0
    if span < 0.25:
        return
    z_rail_b = z_base + 0.13
    z_rail_t = z_base + height - 0.11
    add_box_bounds(bm_white, x0, x1, cy - 0.11, cy + 0.11, z_base, z_rail_b)
    add_box_bounds(bm_white, x0, x1, cy - 0.135, cy + 0.135, z_rail_t, z_base + height)
    step = span / (n_bal + 1)
    for k in range(1, n_bal + 1):
        add_turned_baluster(bm_white, x0 + k * step, cy, z_rail_b - 0.01, z_rail_t + 0.01,
                            r_max=0.052, segs=segs)


def add_balustrade_y(bm_white, y0, y1, cx, z_base, height=0.88, n_bal=4, segs=5):
    """Tramo de balaustrada clásica a lo largo de Y."""
    span = y1 - y0
    if span < 0.25:
        return
    z_rail_b = z_base + 0.13
    z_rail_t = z_base + height - 0.11
    add_box_bounds(bm_white, cx - 0.11, cx + 0.11, y0, y1, z_base, z_rail_b)
    add_box_bounds(bm_white, cx - 0.135, cx + 0.135, y0, y1, z_rail_t, z_base + height)
    step = span / (n_bal + 1)
    for k in range(1, n_bal + 1):
        add_turned_baluster(bm_white, cx, y0 + k * step, z_rail_b - 0.01, z_rail_t + 0.01,
                            r_max=0.052, segs=segs)


def add_arched_french_door_x(pc, part_name, cx, y_wall, facing_sign, z_bot,
                             half_w, spring_z, frame_mat="madera_caoba",
                             muntin_mat="carp_blanca", evidence="documented",
                             fanlight=True, add_surround=False, kick_h=0.60,
                             arch_segs=6, simple=False):
    """Puerta o ventana francesa en arco con vidrio reflectante, palillería blanca
    y luneto radial en abanico. Si kick_h == 0 funciona como ventana acristalada completa.
    """
    bm_fr = pc.get(part_name, frame_mat, "building", evidence)
    bm_mu = pc.get(part_name, muntin_mat, "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_galeria", "building", evidence)

    y_out = y_wall + facing_sign * 0.02
    y_in = y_wall - facing_sign * 0.14
    y0, y1 = min(y_out, y_in), max(y_out, y_in)
    yg0 = min(y_wall - facing_sign * 0.08, y_wall - facing_sign * 0.16)
    yg1 = max(y_wall - facing_sign * 0.08, y_wall - facing_sign * 0.16)
    ym0 = min(y_wall - facing_sign * 0.03, y_wall - facing_sign * 0.09)
    ym1 = max(y_wall - facing_sign * 0.03, y_wall - facing_sign * 0.09)

    # Vidrio oscuro convexo con arco semicircular
    arch = round_arch_pts(half_w * 0.96, spring_z, segs=arch_segs)
    pts_gl = [(-half_w * 0.96, z_bot)] + arch + [(half_w * 0.96, z_bot)]
    add_prism_xz(bm_gl, pts_gl, yg0, yg1, cx=cx)

    # Marco perimetral y parteluz central
    fw = 0.072
    add_box_bounds(bm_fr, cx - half_w, cx - half_w + fw, y0, y1, z_bot, spring_z)
    add_box_bounds(bm_fr, cx + half_w - fw, cx + half_w, y0, y1, z_bot, spring_z)
    add_box_bounds(bm_fr, cx - half_w, cx + half_w, y0, y1, spring_z - 0.06, spring_z + 0.04)
    add_box_bounds(bm_fr, cx - 0.04, cx + 0.04, ym0, ym1, z_bot, spring_z)
    if not (add_surround and frame_mat == muntin_mat) and not simple:
        add_round_arch_band_x(bm_fr, cx, y0, y1, half_w - fw, spring_z, fw, segs=arch_segs)

    z_kick = z_bot + kick_h
    if kick_h > 0.08:
        add_box_bounds(bm_fr, cx - half_w + fw * 0.5, cx + half_w - fw * 0.5, ym0, ym1, z_bot, z_kick)
    else:
        add_box_bounds(bm_fr, cx - half_w, cx + half_w, y0, y1, z_bot, z_bot + 0.06)
        z_kick = z_bot + 0.06

    # Palillería cuadriculada limpia en cada hoja
    if not simple:
        for side in (-1, 1):
            lx0 = cx + (0.04 if side > 0 else -half_w + fw)
            lx1 = cx + (half_w - fw if side > 0 else -0.04)
            mx = 0.5 * (lx0 + lx1)
            add_box_bounds(bm_mu, mx - 0.016, mx + 0.016, ym0, ym1, z_kick, spring_z - 0.05)
    n_rows = 2 if simple else (3 if (spring_z - z_kick) > 1.35 else 2)
    for k in range(1, n_rows):
        zh = z_kick + (spring_z - 0.05 - z_kick) * (k / float(n_rows))
        add_box_bounds(bm_mu, cx - half_w + fw, cx + half_w - fw, ym0, ym1, zh - 0.016, zh + 0.016)

    # Luneto radial limpio en abanico (3 radios + cubo central)
    if fanlight:
        r_fan = half_w - fw
        add_box_bounds(bm_mu, cx - r_fan * 0.24, cx + r_fan * 0.24, ym0, ym1, spring_z, spring_z + r_fan * 0.22)
        for k in (1, 2, 3):
            ang = math.pi * k / 4.0
            ca, sa = math.cos(ang), math.sin(ang)
            nx, nz = -sa * 0.016, ca * 0.016
            r0, r1 = r_fan * 0.16, r_fan * 0.98
            pts_sp = [
                (r0 * ca - nx, spring_z + r0 * sa - nz),
                (r1 * ca - nx, spring_z + r1 * sa - nz),
                (r1 * ca + nx, spring_z + r1 * sa + nz),
                (r0 * ca + nx, spring_z + r0 * sa + nz),
            ]
            add_prism_xz(bm_mu, pts_sp, ym0, ym1, cx=cx)

    if add_surround:
        bm_wh = pc.get(part_name, "moldura_blanca", "building", evidence)
        ys0 = min(y_wall, y_wall + facing_sign * 0.085)
        ys1 = max(y_wall, y_wall + facing_sign * 0.085)
        add_round_arch_band_x(bm_wh, cx, ys0, ys1, half_w, spring_z, 0.125, segs=arch_segs,
                              extend_down=spring_z - z_bot)


def add_arched_french_door_y(pc, part_name, cy, x_wall, facing_sign, z_bot,
                             half_w, spring_z, frame_mat="madera_caoba",
                             muntin_mat="carp_blanca", evidence="documented",
                             fanlight=True, add_surround=False, kick_h=0.60,
                             arch_segs=6, simple=False):
    """Puerta o ventana francesa en arco orientada sobre fachadas ±X."""
    bm_fr = pc.get(part_name, frame_mat, "building", evidence)
    bm_mu = pc.get(part_name, muntin_mat, "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_galeria", "building", evidence)

    x_out = x_wall + facing_sign * 0.02
    x_in = x_wall - facing_sign * 0.14
    x0, x1 = min(x_out, x_in), max(x_out, x_in)
    xg0 = min(x_wall - facing_sign * 0.08, x_wall - facing_sign * 0.16)
    xg1 = max(x_wall - facing_sign * 0.08, x_wall - facing_sign * 0.16)
    xm0 = min(x_wall - facing_sign * 0.03, x_wall - facing_sign * 0.09)
    xm1 = max(x_wall - facing_sign * 0.03, x_wall - facing_sign * 0.09)

    arch = round_arch_pts(half_w * 0.96, spring_z, segs=arch_segs)
    pts_gl = [(-half_w * 0.96, z_bot)] + arch + [(half_w * 0.96, z_bot)]
    add_prism_yz(bm_gl, pts_gl, xg0, xg1, cy=cy)

    fw = 0.072
    add_box_bounds(bm_fr, x0, x1, cy - half_w, cy - half_w + fw, z_bot, spring_z)
    add_box_bounds(bm_fr, x0, x1, cy + half_w - fw, cy + half_w, z_bot, spring_z)
    add_box_bounds(bm_fr, x0, x1, cy - half_w, cy + half_w, spring_z - 0.06, spring_z + 0.04)
    add_box_bounds(bm_fr, xm0, xm1, cy - 0.04, cy + 0.04, z_bot, spring_z)
    if not (add_surround and frame_mat == muntin_mat) and not simple:
        add_round_arch_band_y(bm_fr, cy, x0, x1, half_w - fw, spring_z, fw, segs=arch_segs)

    z_kick = z_bot + kick_h
    if kick_h > 0.08:
        add_box_bounds(bm_fr, xm0, xm1, cy - half_w + fw * 0.5, cy + half_w - fw * 0.5, z_bot, z_kick)
    else:
        add_box_bounds(bm_fr, x0, x1, cy - half_w, cy + half_w, z_bot, z_bot + 0.06)
        z_kick = z_bot + 0.06

    if not simple:
        for side in (-1, 1):
            ly0 = cy + (0.04 if side > 0 else -half_w + fw)
            ly1 = cy + (half_w - fw if side > 0 else -0.04)
            my = 0.5 * (ly0 + ly1)
            add_box_bounds(bm_mu, xm0, xm1, my - 0.016, my + 0.016, z_kick, spring_z - 0.05)
    n_rows = 2 if simple else (3 if (spring_z - z_kick) > 1.35 else 2)
    for k in range(1, n_rows):
        zh = z_kick + (spring_z - 0.05 - z_kick) * (k / float(n_rows))
        add_box_bounds(bm_mu, xm0, xm1, cy - half_w + fw, cy + half_w - fw, zh - 0.016, zh + 0.016)

    if fanlight:
        r_fan = half_w - fw
        add_box_bounds(bm_mu, xm0, xm1, cy - r_fan * 0.24, cy + r_fan * 0.24, spring_z, spring_z + r_fan * 0.22)
        for k in (1, 2, 3):
            ang = math.pi * k / 4.0
            ca, sa = math.cos(ang), math.sin(ang)
            ny, nz = -sa * 0.016, ca * 0.016
            r0, r1 = r_fan * 0.16, r_fan * 0.98
            pts_sp = [
                (r0 * ca - ny, spring_z + r0 * sa - nz),
                (r1 * ca - ny, spring_z + r1 * sa - nz),
                (r1 * ca + ny, spring_z + r1 * sa + nz),
                (r0 * ca + ny, spring_z + r0 * sa + nz),
            ]
            add_prism_yz(bm_mu, pts_sp, xm0, xm1, cy=cy)

    if add_surround:
        bm_wh = pc.get(part_name, "moldura_blanca", "building", evidence)
        xs0 = min(x_wall, x_wall + facing_sign * 0.085)
        xs1 = max(x_wall, x_wall + facing_sign * 0.085)
        add_round_arch_band_y(bm_wh, cy, xs0, xs1, half_w, spring_z, 0.125, segs=arch_segs,
                              extend_down=spring_z - z_bot)


def add_ext_rect_window_x(pc, part_name, cx, y_wall, facing_sign, z0, z1, half_w,
                          evidence="documented"):
    """Ventana exterior rectangular retranqueada con alféizar blanco moldurado (photo-3/4)."""
    bm_wh = pc.get(part_name, "moldura_blanca", "building", evidence)
    bm_fr = pc.get(part_name, "madera_caoba", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_galeria", "building", evidence)

    ya = min(y_wall, y_wall + facing_sign * 0.07)
    yb = max(y_wall, y_wall + facing_sign * 0.07)
    ys_a = min(y_wall - facing_sign * 0.04, y_wall + facing_sign * 0.16)
    ys_b = max(y_wall - facing_sign * 0.04, y_wall + facing_sign * 0.16)
    add_box_bounds(bm_wh, cx - half_w - 0.12, cx + half_w + 0.12, ys_a, ys_b, z0 - 0.10, z0 + 0.02)
    add_box_bounds(bm_wh, cx - half_w - 0.09, cx + half_w + 0.09, ya, yb, z1 - 0.01, z1 + 0.09)
    add_box_bounds(bm_wh, cx - half_w - 0.07, cx - half_w, ya, yb, z0, z1)
    add_box_bounds(bm_wh, cx + half_w, cx + half_w + 0.07, ya, yb, z0, z1)

    # Marco de madera retranqueado y vidrio
    yg0 = min(y_wall - facing_sign * 0.13, y_wall - facing_sign * 0.21)
    yg1 = max(y_wall - facing_sign * 0.13, y_wall - facing_sign * 0.21)
    yf0 = min(y_wall - facing_sign * 0.06, y_wall - facing_sign * 0.14)
    yf1 = max(y_wall - facing_sign * 0.06, y_wall - facing_sign * 0.14)
    add_box_bounds(bm_gl, cx - half_w + 0.03, cx + half_w - 0.03, yg0, yg1, z0 + 0.03, z1 - 0.03)
    fw = 0.055
    add_box_bounds(bm_fr, cx - half_w, cx - half_w + fw, yf0, yf1, z0, z1)
    add_box_bounds(bm_fr, cx + half_w - fw, cx + half_w, yf0, yf1, z0, z1)
    add_box_bounds(bm_fr, cx - 0.026, cx + 0.026, yf0, yf1, z0, z1)
    zm = z0 + (z1 - z0) * 0.55
    add_box_bounds(bm_fr, cx - half_w + fw, cx + half_w - fw, yf0, yf1, zm - 0.024, zm + 0.024)


def add_ext_rect_window_y(pc, part_name, cy, x_wall, facing_sign, z0, z1, half_w,
                          evidence="documented"):
    """Ventana exterior rectangular retranqueada en fachadas ±X."""
    bm_wh = pc.get(part_name, "moldura_blanca", "building", evidence)
    bm_fr = pc.get(part_name, "madera_caoba", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_galeria", "building", evidence)

    xa = min(x_wall, x_wall + facing_sign * 0.07)
    xb = max(x_wall, x_wall + facing_sign * 0.07)
    xs_a = min(x_wall - facing_sign * 0.04, x_wall + facing_sign * 0.16)
    xs_b = max(x_wall - facing_sign * 0.04, x_wall + facing_sign * 0.16)
    add_box_bounds(bm_wh, xs_a, xs_b, cy - half_w - 0.12, cy + half_w + 0.12, z0 - 0.10, z0 + 0.02)
    add_box_bounds(bm_wh, xa, xb, cy - half_w - 0.09, cy + half_w + 0.09, z1 - 0.01, z1 + 0.09)
    add_box_bounds(bm_wh, xa, xb, cy - half_w - 0.07, cy - half_w, z0, z1)
    add_box_bounds(bm_wh, xa, xb, cy + half_w, cy + half_w + 0.07, z0, z1)

    xg0 = min(x_wall - facing_sign * 0.13, x_wall - facing_sign * 0.21)
    xg1 = max(x_wall - facing_sign * 0.13, x_wall - facing_sign * 0.21)
    xf0 = min(x_wall - facing_sign * 0.06, x_wall - facing_sign * 0.14)
    xf1 = max(x_wall - facing_sign * 0.06, x_wall - facing_sign * 0.14)
    add_box_bounds(bm_gl, xg0, xg1, cy - half_w + 0.03, cy + half_w - 0.03, z0 + 0.03, z1 - 0.03)
    fw = 0.055
    add_box_bounds(bm_fr, xf0, xf1, cy - half_w, cy - half_w + fw, z0, z1)
    add_box_bounds(bm_fr, xf0, xf1, cy + half_w - fw, cy + half_w, z0, z1)
    add_box_bounds(bm_fr, xf0, xf1, cy - 0.026, cy + 0.026, z0, z1)
    zm = z0 + (z1 - z0) * 0.55
    add_box_bounds(bm_fr, xf0, xf1, cy - half_w + fw, cy + half_w - fw, zm - 0.024, zm + 0.024)


def add_wall_strip_with_rect_windows_x(bm_wall, x0, x1, y0, y1, z0, z1, win_centers, win_hw, win_z0, win_z1):
    """Muro sólido en X con huecos rectangulares realmente perforados en y0..y1."""
    if win_z0 > z0 + 1e-4:
        add_box_bounds(bm_wall, x0, x1, y0, y1, z0, win_z0)
    if z1 > win_z1 + 1e-4:
        add_box_bounds(bm_wall, x0, x1, y0, y1, win_z1, z1)
    cursor = x0
    for wx in sorted(win_centers):
        wl, wr = wx - win_hw, wx + win_hw
        if wl > cursor + 1e-4:
            add_box_bounds(bm_wall, cursor, wl, y0, y1, win_z0, win_z1)
        cursor = wr
    if x1 > cursor + 1e-4:
        add_box_bounds(bm_wall, cursor, x1, y0, y1, win_z0, win_z1)


def add_wall_strip_with_rect_windows_y(bm_wall, y0, y1, x0, x1, z0, z1, win_centers, win_hw, win_z0, win_z1):
    """Muro sólido en Y con huecos rectangulares realmente perforados en x0..x1."""
    if win_z0 > z0 + 1e-4:
        add_box_bounds(bm_wall, x0, x1, y0, y1, z0, win_z0)
    if z1 > win_z1 + 1e-4:
        add_box_bounds(bm_wall, x0, x1, y0, y1, win_z1, z1)
    cursor = y0
    for wy in sorted(win_centers):
        wl, wr = wy - win_hw, wy + win_hw
        if wl > cursor + 1e-4:
            add_box_bounds(bm_wall, x0, x1, cursor, wl, win_z0, win_z1)
        cursor = wr
    if y1 > cursor + 1e-4:
        add_box_bounds(bm_wall, x0, x1, cursor, y1, win_z0, win_z1)


def add_wall_strip_with_arches_x(bm_wall, x0, x1, y0, y1, z0, z1, arch_centers,
                                 open_hw, open_z0, spring_z, segs=8):
    """Muro sólido en X con múltiples vanos en arco de medio punto perforados."""
    cursor = x0
    for wx in sorted(arch_centers):
        wl, wr = wx - open_hw, wx + open_hw
        if wl > cursor + 1e-4:
            add_box_bounds(bm_wall, cursor, wl, y0, y1, z0, z1)
        add_wall_with_round_arch_x(bm_wall, wx, y0, y1, z0, z1, open_hw, open_hw,
                                   open_z0, spring_z, segs=segs)
        cursor = wr
    if x1 > cursor + 1e-4:
        add_box_bounds(bm_wall, cursor, x1, y0, y1, z0, z1)


def add_wall_strip_with_arches_y(bm_wall, y0, y1, x0, x1, z0, z1, arch_centers,
                                 open_hw, open_z0, spring_z, segs=8):
    """Muro sólido en Y con múltiples vanos en arco de medio punto perforados."""
    cursor = y0
    for wy in sorted(arch_centers):
        wl, wr = wy - open_hw, wy + open_hw
        if wl > cursor + 1e-4:
            add_box_bounds(bm_wall, x0, x1, cursor, wl, z0, z1)
        add_wall_with_round_arch_y(bm_wall, wy, x0, x1, z0, z1, open_hw, open_hw,
                                   open_z0, spring_z, segs=segs)
        cursor = wr
    if y1 > cursor + 1e-4:
        add_box_bounds(bm_wall, x0, x1, cursor, y1, z0, z1)


def add_hip_roof_rect(bm_tile, bm_ridge, bm_wood, x0, x1, y0, y1,
                      z_eave, z_ridge, thickness=0.18, rafter_spacing=0.80,
                      add_eave_tiles=True):
    """Cubierta inclinada a cuatro aguas (hip roof) cerrada con cumbrera, limatesas,
    canecillos de madera en aleros y boquillas de teja española.
    """
    wx = x1 - x0
    wy = y1 - y0
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)

    if wx >= wy:
        half_span = wy * 0.5
        rx0 = x0 + half_span
        rx1 = x1 - half_span
        if rx1 < rx0 + 0.05:
            rx0 = rx1 = cx
        p_sw = (x0, y0, z_eave)
        p_se = (x1, y0, z_eave)
        p_ne = (x1, y1, z_eave)
        p_nw = (x0, y1, z_eave)
        r_w = (rx0, cy, z_ridge)
        r_e = (rx1, cy, z_ridge)

        add_sloped_slab(bm_tile, [p_sw, p_se, r_e, r_w], thickness=thickness)
        add_sloped_slab(bm_tile, [p_ne, p_nw, r_w, r_e], thickness=thickness)
        add_sloped_slab(bm_tile, [p_nw, p_sw, r_w], thickness=thickness)
        add_sloped_slab(bm_tile, [p_se, p_ne, r_e], thickness=thickness)

        add_beam(bm_ridge, (rx0 - 0.04, cy, z_ridge + 0.05), (rx1 + 0.04, cy, z_ridge + 0.05), 0.095, segs=6)
        for corner, rp in [(p_sw, r_w), (p_nw, r_w), (p_se, r_e), (p_ne, r_e)]:
            add_beam(bm_ridge, (corner[0], corner[1], corner[2] + 0.04),
                     (rp[0], rp[1], rp[2] + 0.04), 0.075, segs=5)
    else:
        half_span = wx * 0.5
        ry0 = y0 + half_span
        ry1 = y1 - half_span
        if ry1 < ry0 + 0.05:
            ry0 = ry1 = cy
        p_sw = (x0, y0, z_eave)
        p_se = (x1, y0, z_eave)
        p_ne = (x1, y1, z_eave)
        p_nw = (x0, y1, z_eave)
        r_s = (cx, ry0, z_ridge)
        r_n = (cx, ry1, z_ridge)

        add_sloped_slab(bm_tile, [p_nw, p_sw, r_s, r_n], thickness=thickness)
        add_sloped_slab(bm_tile, [p_se, p_ne, r_n, r_s], thickness=thickness)
        add_sloped_slab(bm_tile, [p_sw, p_se, r_s], thickness=thickness)
        add_sloped_slab(bm_tile, [p_ne, p_nw, r_n], thickness=thickness)

        add_beam(bm_ridge, (cx, ry0 - 0.04, z_ridge + 0.05), (cx, ry1 + 0.04, z_ridge + 0.05), 0.095, segs=6)
        for corner, rp in [(p_sw, r_s), (p_se, r_s), (p_nw, r_n), (p_ne, r_n)]:
            add_beam(bm_ridge, (corner[0], corner[1], corner[2] + 0.04),
                     (rp[0], rp[1], rp[2] + 0.04), 0.075, segs=5)

    if bm_wood is not None and rafter_spacing > 0:
        z_raf = z_eave - thickness - 0.04
        nx = max(2, int(wx / rafter_spacing))
        for i in range(1, nx):
            rx = x0 + wx * (i / nx)
            add_box_bounds(bm_wood, rx - 0.036, rx + 0.036, y0 + 0.08, y0 + 0.60, z_raf - 0.045, z_raf + 0.06)
            add_box_bounds(bm_wood, rx - 0.036, rx + 0.036, y1 - 0.60, y1 - 0.08, z_raf - 0.045, z_raf + 0.06)
        ny = max(2, int(wy / rafter_spacing))
        for i in range(1, ny):
            ry = y0 + wy * (i / ny)
            add_box_bounds(bm_wood, x0 + 0.08, x0 + 0.60, ry - 0.036, ry + 0.036, z_raf - 0.045, z_raf + 0.06)
            add_box_bounds(bm_wood, x1 - 0.60, x1 - 0.08, ry - 0.036, ry + 0.036, z_raf - 0.045, z_raf + 0.06)

    if add_eave_tiles:
        tile_step = 0.54
        nx = max(3, int(wx / tile_step))
        for i in range(nx):
            tx = x0 + (i + 0.5) * (wx / nx)
            add_beam(bm_ridge, (tx, y0 - 0.02, z_eave + 0.01), (tx, y0 + 0.28, z_eave + 0.14), 0.052, segs=4)
            add_beam(bm_ridge, (tx, y1 + 0.02, z_eave + 0.01), (tx, y1 - 0.28, z_eave + 0.14), 0.052, segs=4)
        ny = max(3, int(wy / tile_step))
        for i in range(ny):
            ty = y0 + (i + 0.5) * (wy / ny)
            add_beam(bm_ridge, (x0 - 0.02, ty, z_eave + 0.01), (x0 + 0.28, ty, z_eave + 0.14), 0.052, segs=4)
            add_beam(bm_ridge, (x1 + 0.02, ty, z_eave + 0.01), (x1 - 0.28, ty, z_eave + 0.14), 0.052, segs=4)


def add_tropical_rosette(bm_fol, cx, cy, z0, radius=0.58, height=0.42):
    """Roseta tropical arquitectónica baja (estilo agave/helecho del patio en photo-1)."""
    # Dos coronas superpuestas de frondas estilizadas apuntando ligeramente hacia arriba
    for tier, (n_fronds, r_f, h_f, phase) in enumerate([
        (6, radius, height * 0.65, 0.0),
        (5, radius * 0.62, height, math.pi / 6.0),
    ]):
        for k in range(n_fronds):
            a = phase + 2.0 * math.pi * k / n_fronds
            ca, sa = math.cos(a), math.sin(a)
            p_base = (cx + ca * 0.04, cy + sa * 0.04, z0 + 0.03)
            p_tip = (cx + ca * r_f, cy + sa * r_f, z0 + h_f)
            add_beam(bm_fol, p_base, p_tip, 0.085 if tier == 0 else 0.068, segs=4, smooth=False)


# ==============================================================================
# CONSTRUCCIÓN COMPLETA DEL HOTEL EL PRADO
# ==============================================================================

def build_hotel_el_prado():
    pc = PartCollector()

    # --------------------------------------------------------------------------
    # COTAS MAESTRAS EN METROS (Blender: -Y frente/patio, +Y fondo, +Z arriba)
    # --------------------------------------------------------------------------
    Z_GROUND = 0.00
    Z_COURTYARD = 0.12       # nivel superior de senderos pavimentados del patio
    Z_F1 = 0.72              # piso de la loggia y planta baja elevada (+0.60 m sobre patio)
    Z_IMP1 = 3.12            # imposta / arranque de arcos planta baja
    Z_F1_TOP = 4.55          # cornisa de la loggia baja
    Z_PENT_EAVE = 4.50       # alero exterior del tejadillo de planta baja
    Z_PENT_TOP = 5.30        # encuentro superior del tejadillo contra planta alta
    Z_F2 = 4.65              # losa estructural planta alta
    Z_F2_SILL = 5.32         # moldura de apoyo de la galería superior
    Z_IMP2 = 6.62            # arranque de arcos de la galería superior
    Z_F2_TOP = 8.12          # cornisa superior de las 3 alas de dos plantas
    Z_WING_EAVE = 8.05       # alero de las cubiertas a cuatro aguas de las alas
    Z_WING_RIDGE = 9.75      # cumbrera de las cubiertas de las alas
    Z_TOWER_TOP = 11.75      # coronación de la torre central (EXACTAMENTE 1 planta = +3.63 m!)
    Z_TOWER_EAVE = 11.68     # alero de la cubierta de la torre
    Z_TOWER_RIDGE = 13.75    # cumbrera de la cubierta de teja de la torre

    # Planta en U simétrica respecto a X = 0
    X_ARCADE = 9.60          # línea central de pilares de loggias laterales (Oeste -9.60, Este +9.60)
    X_UPPER_IN = 11.60       # cara interior de la planta alta (retranqueada 2.00 m tras la arcada baja)
    X_OUTER = 16.20          # fachada exterior lateral (Oeste -16.20, Este +16.20)
    Y_ARCADE_BACK = 2.80     # línea central de pilares de la loggia baja posterior
    Y_UPPER_BACK = 4.80      # cara interior de la planta alta posterior
    Y_BACK_OUT = 9.40        # fachada exterior posterior
    Y_FRONT_END = -12.80     # remate frontal de las alas occidental y oriental

    # Torre central (sobresale sutilmente 0.60 m hacia patio y calle para absorber aleros)
    X_TOWER = 4.50           # ancho total 9.00 m (-4.50..+4.50)
    Y_TOWER_F = 4.20         # frente de pisos 2 y 3 de la torre (en patio)
    Y_TOWER_B = 10.00        # respaldo de la torre (en fachada posterior)
    Y_PORTAL_F = 2.25        # plano frontal del pabellón del portal de acceso (planta baja)

    # ==========================================================================
    # 1. BASAMENTO ELEVADO Y ESCALINATAS DE ACCESO
    # ==========================================================================
    p_base = "Basamento y escalinatas de acceso"
    bm_b_est = pc.get(p_base, "estuco_sombra", "building", "documented")
    bm_b_trv = pc.get(p_base, "travertino", "building", "documented")
    bm_b_wh = pc.get(p_base, "moldura_blanca", "building", "documented")
    bm_b_fe = pc.get(p_base, "hierro_forjado", "building", "documented")

    # Podio sólido bajo las tres alas (desde Z=0.0 hasta Z=0.72 para apoyo perfecto)
    add_box_bounds(bm_b_est, -X_OUTER, X_OUTER, Y_ARCADE_BACK - 0.26, Y_BACK_OUT, Z_GROUND, Z_F1 - 0.06)
    add_box_bounds(bm_b_est, -X_TOWER - 0.08, X_TOWER + 0.08, Y_PORTAL_F - 0.08, Y_ARCADE_BACK, Z_GROUND, Z_F1 - 0.06)
    add_box_bounds(bm_b_est, -X_OUTER, -X_ARCADE + 0.26, Y_FRONT_END - 0.26, Y_ARCADE_BACK - 0.24, Z_GROUND, Z_F1 - 0.06)
    add_box_bounds(bm_b_est, X_ARCADE - 0.26, X_OUTER, Y_FRONT_END - 0.26, Y_ARCADE_BACK - 0.24, Z_GROUND, Z_F1 - 0.06)

    # Losa de piso de galería en travertino (Z = 0.66..0.72)
    add_box_bounds(bm_b_trv, -X_OUTER - 0.06, X_OUTER + 0.06, Y_ARCADE_BACK - 0.34, Y_BACK_OUT + 0.06, Z_F1 - 0.06, Z_F1)
    add_box_bounds(bm_b_trv, -X_TOWER - 0.14, X_TOWER + 0.14, Y_PORTAL_F - 0.16, Y_ARCADE_BACK - 0.32, Z_F1 - 0.06, Z_F1)
    add_box_bounds(bm_b_trv, -X_OUTER - 0.06, -X_ARCADE + 0.34, Y_FRONT_END - 0.34, Y_ARCADE_BACK - 0.32, Z_F1 - 0.06, Z_F1)
    add_box_bounds(bm_b_trv, X_ARCADE - 0.34, X_OUTER + 0.06, Y_FRONT_END - 0.34, Y_ARCADE_BACK - 0.32, Z_F1 - 0.06, Z_F1)

    # Moldura blanca continua en el borde del podio exterior
    add_box_bounds(bm_b_wh, -X_OUTER - 0.09, X_OUTER + 0.09, Y_BACK_OUT - 0.04, Y_BACK_OUT + 0.09, Z_F1 - 0.09, Z_F1 + 0.01)
    for side in (-1, 1):
        xo = side * X_OUTER
        add_box_bounds(bm_b_wh, min(xo, xo + side * 0.09), max(xo, xo + side * 0.09),
                       Y_FRONT_END - 0.08, Y_BACK_OUT + 0.09, Z_F1 - 0.09, Z_F1 + 0.01)

    # Escalinata ceremonial central del portal hacia la piscina (4 peldaños, ancho 4.20 m)
    for step in range(4):
        zs0 = Z_COURTYARD + step * 0.15
        ys_front = Y_PORTAL_F - 0.16 - (4 - step) * 0.34
        add_box_bounds(bm_b_trv, -2.10, 2.10, ys_front, Y_PORTAL_F - 0.10, zs0, zs0 + 0.15)
    for side in (-1, 1):
        cx_w = side * 2.26
        add_box_bounds(bm_b_wh, cx_w - 0.18, cx_w + 0.18, Y_PORTAL_F - 1.62, Y_PORTAL_F - 0.10,
                       Z_COURTYARD, Z_F1 + 0.18)
        add_box_bounds(bm_b_trv, cx_w - 0.22, cx_w + 0.22, Y_PORTAL_F - 1.66, Y_PORTAL_F - 1.24,
                       Z_COURTYARD, Z_F1 + 0.28)

    # Escalinatas laterales de las alas (estilo acceso La Cabaña en photo-2, tramo Y = -8.90)
    STAIR_Y_CENTER = -8.90
    for side in (-1, 1):
        x_start = side * (X_ARCADE - 0.30)
        for step in range(4):
            zs0 = Z_COURTYARD + step * 0.15
            x_edge = x_start - side * (4 - step) * 0.32
            add_box_bounds(bm_b_trv, min(x_edge, x_start), max(x_edge, x_start),
                           STAIR_Y_CENTER - 1.04, STAIR_Y_CENTER + 1.04, zs0, zs0 + 0.15)
        for dy_r in (-1.06, 1.06):
            yr = STAIR_Y_CENTER + dy_r
            p_top = (x_start, yr, Z_F1 + 0.88)
            p_bot = (x_start - side * 1.32, yr, Z_COURTYARD + 0.86)
            add_beam(bm_b_fe, p_top, p_bot, 0.024, segs=5)
            add_beam(bm_b_fe, (p_top[0], yr, Z_F1 + 0.45), (p_bot[0], yr, Z_COURTYARD + 0.45), 0.016, segs=5)
            for frac in (0.0, 0.50, 1.0):
                px = p_top[0] + (p_bot[0] - p_top[0]) * frac
                zb = Z_F1 - 0.60 * frac
                zt = p_top[2] + (p_bot[2] - p_top[2]) * frac
                add_beam(bm_b_fe, (px, yr, zb), (px, yr, zt), 0.018, segs=5)

    # ==========================================================================
    # 2. LOGGIAS ARQUEADAS BAJAS GENUINAMENTE HUECAS (ARCADAS PROFUNDAS)
    # ==========================================================================
    PIER_T = 0.44
    ARCADE_HALF_T = PIER_T * 0.5
    p_bal = "Balaustradas clásicas de galerías"
    bm_bal = pc.get(p_bal, "moldura_blanca", "building", "documented")

    # --- 2A. Loggia baja del ala posterior ---
    p_log_b = "Loggia arqueada baja del ala posterior"
    bm_lb_est = pc.get(p_log_b, "estuco_crema", "building", "documented")
    bm_lb_wh = pc.get(p_log_b, "moldura_blanca", "building", "documented")
    bm_lb_som = pc.get(p_log_b, "estuco_sombra", "building", "documented")
    bm_lb_mad = pc.get(p_log_b, "madera_caoba", "building", "documented")

    y_lb0 = Y_ARCADE_BACK - ARCADE_HALF_T
    y_lb1 = Y_ARCADE_BACK + ARCADE_HALF_T

    for side in (-1, 1):
        bay_w = (X_ARCADE - X_TOWER) / 2.0  # 2.55 m
        for k in range(2):
            cx = side * (X_TOWER + (k + 0.5) * bay_w)
            wall_hw = bay_w * 0.5
            open_hw = wall_hw - PIER_T * 0.5  # 1.055 m
            add_wall_with_round_arch_x(bm_lb_est, cx, y_lb0, y_lb1, Z_F1, Z_F1_TOP - 0.16,
                                       wall_hw, open_hw, Z_F1, Z_IMP1, segs=10)
            add_round_arch_band_x(bm_lb_wh, cx, y_lb0 - 0.06, y_lb0 + 0.04, open_hw, Z_IMP1, 0.12, segs=10)
            add_box_bounds(bm_lb_wh, cx - 0.08, cx + 0.08, y_lb0 - 0.09, y_lb0 + 0.04,
                           Z_IMP1 + open_hw - 0.04, Z_IMP1 + open_hw + 0.17)
            add_balustrade_x(bm_bal, cx - open_hw + 0.01, cx + open_hw - 0.01,
                             Y_ARCADE_BACK, Z_F1, height=0.88, n_bal=4, segs=5)

        for px in (side * (X_TOWER + bay_w), side * X_ARCADE):
            add_arcade_pier_decor(bm_lb_wh, px, Y_ARCADE_BACK, Z_F1, Z_IMP1, PIER_T, PIER_T)

        x_a, x_b = sorted([side * X_TOWER, side * (X_ARCADE + ARCADE_HALF_T)])
        add_box_bounds(bm_lb_wh, x_a, x_b, y_lb0 - 0.09, y_lb1 + 0.04, Z_F1_TOP - 0.16, Z_F1_TOP)

        x_ca, x_cb = sorted([side * X_TOWER, side * X_UPPER_IN])
        add_box_bounds(bm_lb_som, x_ca, x_cb, y_lb1 - 0.02, Y_UPPER_BACK + 0.20, Z_F1_TOP - 0.18, Z_F1_TOP + 0.05)
        for bx in (side * (X_TOWER + bay_w), side * X_ARCADE):
            add_box_bounds(bm_lb_mad, bx - 0.09, bx + 0.09, y_lb1, Y_UPPER_BACK + 0.15, Z_F1_TOP - 0.34, Z_F1_TOP - 0.16)

    # --- 2B. Loggias bajas de alas occidental (-X) y oriental (+X) ---
    SIDE_BAYS = 6
    SIDE_BAY_W = (Y_ARCADE_BACK - Y_FRONT_END) / SIDE_BAYS  # 2.60 m

    for side, part_side in [(-1, "Loggia arqueada baja del ala occidental"),
                            (1, "Loggia arqueada baja del ala oriental")]:
        bm_ls_est = pc.get(part_side, "estuco_crema", "building", "documented")
        bm_ls_wh = pc.get(part_side, "moldura_blanca", "building", "documented")
        bm_ls_som = pc.get(part_side, "estuco_sombra", "building", "documented")
        bm_ls_mad = pc.get(part_side, "madera_caoba", "building", "documented")

        cx_line = side * X_ARCADE
        x_l0 = cx_line - ARCADE_HALF_T
        x_l1 = cx_line + ARCADE_HALF_T
        x_face = cx_line - side * ARCADE_HALF_T

        for k in range(SIDE_BAYS):
            cy = Y_ARCADE_BACK - (k + 0.5) * SIDE_BAY_W
            wall_hw = SIDE_BAY_W * 0.5
            open_hw = wall_hw - PIER_T * 0.5  # 1.08 m
            add_wall_with_round_arch_y(bm_ls_est, cy, x_l0, x_l1, Z_F1, Z_F1_TOP - 0.16,
                                       wall_hw, open_hw, Z_F1, Z_IMP1, segs=10)
            xa_b = min(x_face, x_face - side * 0.06)
            xb_b = max(x_face + side * 0.04, x_face - side * 0.06)
            add_round_arch_band_y(bm_ls_wh, cy, xa_b, xb_b, open_hw, Z_IMP1, 0.12, segs=10)
            xk0 = min(x_face - side * 0.09, x_face + side * 0.04)
            xk1 = max(x_face - side * 0.09, x_face + side * 0.04)
            add_box_bounds(bm_ls_wh, xk0, xk1, cy - 0.08, cy + 0.08,
                           Z_IMP1 + open_hw - 0.04, Z_IMP1 + open_hw + 0.17)

            if abs(cy - STAIR_Y_CENTER) > 0.3:
                add_balustrade_y(bm_bal, cy - open_hw + 0.01, cy + open_hw - 0.01,
                                 cx_line, Z_F1, height=0.88, n_bal=4, segs=5)

        for k in range(1, SIDE_BAYS + 1):
            py = Y_ARCADE_BACK - k * SIDE_BAY_W
            add_arcade_pier_decor(bm_ls_wh, cx_line, py, Z_F1, Z_IMP1, PIER_T, PIER_T)

        # Arco abierto de remate frontal en el extremo sur de cada galería (Y = Y_FRONT_END)
        x_ret_in = side * (X_ARCADE + ARCADE_HALF_T)
        x_ret_out = side * X_UPPER_IN
        cx_ret = 0.5 * (x_ret_in + x_ret_out)
        hw_ret = abs(x_ret_out - x_ret_in) * 0.5
        open_ret = hw_ret - 0.12
        y_rf0 = Y_FRONT_END - ARCADE_HALF_T
        y_rf1 = Y_FRONT_END + ARCADE_HALF_T
        add_wall_with_round_arch_x(bm_ls_est, cx_ret, y_rf0, y_rf1, Z_F1, Z_F1_TOP - 0.16,
                                   hw_ret, open_ret, Z_F1, Z_IMP1 + 0.25, segs=10)
        add_round_arch_band_x(bm_ls_wh, cx_ret, y_rf0 - 0.06, y_rf0 + 0.04, open_ret, Z_IMP1 + 0.25, 0.10, segs=10)
        add_balustrade_x(bm_bal, cx_ret - open_ret + 0.01, cx_ret + open_ret - 0.01,
                         Y_FRONT_END, Z_F1, height=0.88, n_bal=3, segs=5)
        add_box_bounds(bm_ls_wh, min(x_ret_in - side * 0.48, x_ret_out), max(x_ret_in - side * 0.48, x_ret_out),
                       y_rf0 - 0.09, y_rf1 + 0.04, Z_F1_TOP - 0.16, Z_F1_TOP)

        xc0 = min(x_l0, x_face - side * 0.09)
        xc1 = max(x_l1, x_face - side * 0.09)
        add_box_bounds(bm_ls_wh, xc0, xc1, Y_FRONT_END - ARCADE_HALF_T - 0.06,
                       Y_ARCADE_BACK - ARCADE_HALF_T + 0.04, Z_F1_TOP - 0.16, Z_F1_TOP)

        x_in0, x_in1 = sorted([side * (X_ARCADE + ARCADE_HALF_T - 0.02), side * (X_UPPER_IN + 0.20)])
        add_box_bounds(bm_ls_som, x_in0, x_in1, Y_FRONT_END + ARCADE_HALF_T - 0.02, Y_UPPER_BACK + 0.05,
                       Z_F1_TOP - 0.18, Z_F1_TOP + 0.05)
        for k in range(SIDE_BAYS):
            by = Y_ARCADE_BACK - k * SIDE_BAY_W
            add_box_bounds(bm_ls_mad, x_in0, x_in1, by - 0.09, by + 0.09, Z_F1_TOP - 0.34, Z_F1_TOP - 0.16)

    # ==========================================================================
    # 3. CUERPOS PRINCIPALES DE LAS TRES ALAS DE DOS PLANTAS + MUROS DE GALERÍA
    # ==========================================================================
    p_wing_b = "Ala posterior de dos plantas"
    p_wing_w = "Ala occidental de dos plantas"
    p_wing_e = "Ala oriental de dos plantas"
    p_doors = "Puertas francesas y carpintería de galerías"
    p_extw = "Ventanales exteriores de habitaciones"

    bm_wb_est = pc.get(p_wing_b, "estuco_crema", "building", "documented")
    bm_wb_som = pc.get(p_wing_b, "estuco_sombra", "building", "documented")
    bm_wb_wh = pc.get(p_wing_b, "moldura_blanca", "building", "documented")

    # --- 3A. Cuerpo sólido del ala posterior (respetando la galería superior HUECA!) ---
    for side in (-1, 1):
        xa, xb = sorted([side * X_TOWER, side * X_UPPER_IN])
        # Planta baja sólida detrás del corredor bajo (Y = +5.08..+9.06, Z = 0.72..4.65)
        add_box_bounds(bm_wb_som, xa, xb, Y_UPPER_BACK + 0.28, Y_BACK_OUT - 0.34, Z_F1, Z_F2)
        # Planta alta sólida detrás de la galería superior HUECA (Y = +6.22..+9.06, Z = 4.65..8.02!)
        add_box_bounds(bm_wb_som, xa, xb, Y_UPPER_BACK + 1.42, Y_BACK_OUT - 0.34, Z_F2, Z_F2_TOP - 0.10)

        # Muro interior de galería baja (Y = +4.80..+5.08) perforado para 2 puertas francesas
        bay_w = (X_ARCADE - X_TOWER) / 2.0
        for k in range(2):
            cx = side * (X_TOWER + (k + 0.5) * bay_w)
            add_wall_with_round_arch_x(bm_wb_som, cx, Y_UPPER_BACK, Y_UPPER_BACK + 0.28,
                                       Z_F1, Z_F2 + 0.05, bay_w * 0.5, 0.82, Z_F1, 2.75, segs=6)
            add_arched_french_door_x(pc, p_doors, cx, Y_UPPER_BACK + 0.06, -1, Z_F1,
                                     0.80, 2.75, frame_mat="madera_caoba", muntin_mat="carp_blanca",
                                     simple=True)
        x_ca, x_cb = sorted([side * X_ARCADE, side * X_UPPER_IN])
        add_box_bounds(bm_wb_som, x_ca, x_cb, Y_UPPER_BACK, Y_UPPER_BACK + 0.28, Z_F1, Z_F2 + 0.05)

        # Fachada posterior exterior del ala trasera (Y = +9.06..+9.40) con vanos perforados
        bx_wins = [side * 6.50, side * 9.50, side * 12.80]
        x_ea, x_eb = sorted([side * X_TOWER, side * X_OUTER])
        add_wall_strip_with_arches_x(bm_wb_est, x_ea, x_eb, Y_BACK_OUT - 0.34, Y_BACK_OUT,
                                     Z_F1, Z_F2, bx_wins, 0.72, Z_F1 + 0.35, 2.78, segs=6)
        for wx in bx_wins:
            add_arched_french_door_x(pc, p_extw, wx, Y_BACK_OUT - 0.06, +1, Z_F1 + 0.35,
                                     0.70, 2.78, frame_mat="carp_blanca", muntin_mat="carp_blanca",
                                     add_surround=True, kick_h=0.42, simple=True)
        add_wall_strip_with_rect_windows_x(bm_wb_est, x_ea, x_eb, Y_BACK_OUT - 0.34, Y_BACK_OUT,
                                           Z_F2, Z_F2_TOP - 0.14, bx_wins, 0.62, 5.55, 7.18)
        for wx in bx_wins:
            add_ext_rect_window_x(pc, p_extw, wx, Y_BACK_OUT, +1, 5.55, 7.18, 0.62)

        add_box_bounds(bm_wb_wh, x_ea, x_eb, Y_BACK_OUT - 0.04, Y_BACK_OUT + 0.14, Z_F2 - 0.14, Z_F2 + 0.10)
        add_box_bounds(bm_wb_wh, x_ea, x_eb, Y_BACK_OUT - 0.06, Y_BACK_OUT + 0.18, Z_F2_TOP - 0.24, Z_F2_TOP)

    # --- 3B. Cuerpos sólidos de las alas occidental y oriental ---
    EXT_SIDE_WINS_Y = [-10.80, -7.60, -4.40, -1.20, 2.00, 5.20, 7.80]
    for side, p_wname in [(-1, p_wing_w), (1, p_wing_e)]:
        bm_ws_est = pc.get(p_wname, "estuco_crema", "building", "documented")
        bm_ws_som = pc.get(p_wname, "estuco_sombra", "building", "documented")
        bm_ws_wh = pc.get(p_wname, "moldura_blanca", "building", "documented")

        xi0, xi1 = sorted([side * (X_UPPER_IN + 0.28), side * (X_OUTER - 0.34)])
        add_box_bounds(bm_ws_som, xi0, xi1, Y_FRONT_END + 0.34, Y_BACK_OUT - 0.32, Z_F1, Z_F2)
        xu0, xu1 = sorted([side * 13.45, side * (X_OUTER - 0.34)])
        add_box_bounds(bm_ws_som, xu0, xu1, Y_FRONT_END + 0.34, Y_BACK_OUT - 0.32, Z_F2, Z_F2_TOP - 0.10)

        xw0, xw1 = sorted([side * X_UPPER_IN, side * (X_UPPER_IN + 0.30)])
        for k in range(SIDE_BAYS):
            cy = Y_ARCADE_BACK - (k + 0.5) * SIDE_BAY_W
            add_wall_with_round_arch_y(bm_ws_som, cy, xw0, xw1, Z_F1, Z_F2 + 0.05,
                                       SIDE_BAY_W * 0.5, 0.84, Z_F1, 2.78, segs=6)
            add_arched_french_door_y(pc, p_doors, cy, side * (X_UPPER_IN + 0.06), -side, Z_F1,
                                     0.82, 2.78, frame_mat="madera_caoba", muntin_mat="carp_blanca",
                                     simple=True)
        add_box_bounds(bm_ws_som, xw0, xw1, Y_ARCADE_BACK, Y_UPPER_BACK + 0.04, Z_F1, Z_F2 + 0.05)

        # Fachada exterior larga con arcos verdaderos en planta baja y ventanas altas (photo-3/4)
        xe0, xe1 = sorted([side * (X_OUTER - 0.34), side * X_OUTER])
        add_wall_strip_with_arches_y(bm_ws_est, Y_FRONT_END, Y_BACK_OUT, xe0, xe1,
                                     Z_F1, Z_F2, EXT_SIDE_WINS_Y, 0.74, Z_F1 + 0.32, 2.80, segs=6)
        for wy in EXT_SIDE_WINS_Y:
            add_arched_french_door_y(pc, p_extw, wy, side * (X_OUTER - 0.06), side, Z_F1 + 0.32,
                                     0.72, 2.80, frame_mat="carp_blanca", muntin_mat="carp_blanca",
                                     add_surround=True, kick_h=0.42, simple=True)
        add_wall_strip_with_rect_windows_y(bm_ws_est, Y_FRONT_END, Y_BACK_OUT, xe0, xe1,
                                           Z_F2, Z_F2_TOP - 0.14, EXT_SIDE_WINS_Y, 0.62, 5.55, 7.18)
        for wy in EXT_SIDE_WINS_Y:
            add_ext_rect_window_y(pc, p_extw, wy, side * X_OUTER, side, 5.55, 7.18, 0.62)

        xm0 = min(side * X_OUTER, side * (X_OUTER + 0.15))
        xm1 = max(side * X_OUTER, side * (X_OUTER + 0.15))
        add_box_bounds(bm_ws_wh, xm0, xm1, Y_FRONT_END - 0.08, Y_BACK_OUT + 0.14, Z_F2 - 0.14, Z_F2 + 0.10)
        xm2 = min(side * X_OUTER, side * (X_OUTER + 0.19))
        xm3 = max(side * X_OUTER, side * (X_OUTER + 0.19))
        add_box_bounds(bm_ws_wh, xm2, xm3, Y_FRONT_END - 0.14, Y_BACK_OUT + 0.18, Z_F2_TOP - 0.24, Z_F2_TOP)

        # Fachada frontal del extremo sur de cada ala (Y = -12.80..-12.46, |X| = 11.60..16.20)
        xf0, xf1 = sorted([side * X_UPPER_IN, side * X_OUTER])
        cx_end = 0.5 * (xf0 + xf1)
        add_wall_with_round_arch_x(bm_ws_est, cx_end, Y_FRONT_END, Y_FRONT_END + 0.36,
                                   Z_F1, Z_F2, (X_OUTER - X_UPPER_IN) * 0.5, 0.85, Z_F1 + 0.10, 2.95, segs=10)
        add_arched_french_door_x(pc, p_extw, cx_end, Y_FRONT_END + 0.06, -1, Z_F1 + 0.10,
                                 0.83, 2.95, frame_mat="carp_blanca", muntin_mat="carp_blanca",
                                 add_surround=True, kick_h=0.45)
        add_wall_with_round_arch_x(bm_ws_est, cx_end, Y_FRONT_END, Y_FRONT_END + 0.36,
                                   Z_F2, Z_F2_TOP - 0.14, (X_OUTER - X_UPPER_IN) * 0.5, 0.82, 5.42, 6.68, segs=10)
        add_arched_french_door_x(pc, p_extw, cx_end, Y_FRONT_END + 0.06, -1, 5.42,
                                 0.80, 6.68, frame_mat="madera_caoba", muntin_mat="carp_blanca",
                                 add_surround=True, kick_h=0.0)
        add_balustrade_x(bm_bal, cx_end - 0.80, cx_end + 0.80, Y_FRONT_END - 0.12, 5.34, height=0.68, n_bal=3, segs=5)
        add_box_bounds(bm_ws_wh, xf0 - 0.08, xf1 + 0.08, Y_FRONT_END - 0.14, Y_FRONT_END + 0.04, Z_F2 - 0.14, Z_F2 + 0.10)
        add_box_bounds(bm_ws_wh, xf0 - 0.12, xf1 + 0.12, Y_FRONT_END - 0.18, Y_FRONT_END + 0.04, Z_F2_TOP - 0.24, Z_F2_TOP)

    # ==========================================================================
    # 4. LOGGIA ARQUEADA SUPERIOR EN U (100% HUECA EN LAS TRES ALAS, PHOTO-2!)
    # ==========================================================================
    p_log_u = "Loggia arqueada superior en U"
    bm_lu_est = pc.get(p_log_u, "estuco_crema", "building", "documented")
    bm_lu_som = pc.get(p_log_u, "estuco_sombra", "building", "documented")
    bm_lu_wh = pc.get(p_log_u, "moldura_blanca", "building", "documented")

    U_WALL_T = 0.36
    # --- 4A. Galería superior del ala posterior (3 arcos huecos por flanco!) ---
    for side in (-1, 1):
        x_c0, x_c1 = sorted([side * 11.10, side * X_UPPER_IN])
        add_box_bounds(bm_lu_est, x_c0, x_c1, Y_UPPER_BACK, Y_UPPER_BACK + U_WALL_T, Z_F2, Z_F2_TOP - 0.18)

        bay_ub = 2.20
        for k in range(3):
            cx = side * (X_TOWER + (k + 0.5) * bay_ub)
            open_hw = 0.86
            add_wall_with_round_arch_x(bm_lu_est, cx, Y_UPPER_BACK, Y_UPPER_BACK + U_WALL_T,
                                       Z_F2, Z_F2_TOP - 0.18, bay_ub * 0.5, open_hw,
                                       Z_F2_SILL, Z_IMP2, segs=8)
            add_round_arch_band_x(bm_lu_wh, cx, Y_UPPER_BACK - 0.05, Y_UPPER_BACK + 0.03,
                                  open_hw, Z_IMP2, 0.09, segs=8)
            add_balustrade_x(bm_bal, cx - open_hw + 0.01, cx + open_hw - 0.01,
                             Y_UPPER_BACK + 0.16, Z_F2_SILL, height=0.76, n_bal=3, segs=5)
            # Puerta francesa retranqueada en la sombra del corredor superior (Y = +6.15)
            add_arched_french_door_x(pc, p_doors, cx, Y_UPPER_BACK + 1.38, -1, Z_F2_SILL - 0.10,
                                     0.62, 6.72, frame_mat="madera_caoba", muntin_mat="carp_blanca",
                                     fanlight=False, kick_h=0.38, simple=True)

        x_ga, x_gb = sorted([side * X_TOWER, side * X_UPPER_IN])
        add_box_bounds(bm_lu_som, x_ga, x_gb, Y_UPPER_BACK + U_WALL_T - 0.02, Y_UPPER_BACK + 1.44, Z_F2, Z_F2_SILL)
        add_box_bounds(bm_lu_som, x_ga, x_gb, Y_UPPER_BACK + U_WALL_T - 0.02, Y_UPPER_BACK + 1.44, Z_F2_TOP - 0.30, Z_F2_TOP - 0.08)
        add_box_bounds(bm_lu_wh, x_ga, x_gb, Y_UPPER_BACK - 0.08, Y_UPPER_BACK + 0.08, Z_F2_SILL - 0.10, Z_F2_SILL + 0.03)
        add_box_bounds(bm_lu_wh, x_ga, x_gb, Y_UPPER_BACK - 0.14, Y_UPPER_BACK + 0.12, Z_F2_TOP - 0.22, Z_F2_TOP)

    # --- 4B. Galerías superiores de las alas occidental y oriental (7 arcos huecos cada una) ---
    U_SIDE_BAYS = 7
    U_SIDE_BAY_W = 2.36
    Y_US_START = Y_UPPER_BACK - 0.54
    for side in (-1, 1):
        xu_a, xu_b = sorted([side * X_UPPER_IN, side * (X_UPPER_IN + U_WALL_T)])
        x_uface = side * X_UPPER_IN
        add_box_bounds(bm_lu_est, xu_a, xu_b, Y_US_START, Y_UPPER_BACK, Z_F2, Z_F2_TOP - 0.18)
        add_box_bounds(bm_lu_est, xu_a, xu_b, Y_FRONT_END, Y_US_START - U_SIDE_BAYS * U_SIDE_BAY_W, Z_F2, Z_F2_TOP - 0.18)

        for k in range(U_SIDE_BAYS):
            cy = Y_US_START - (k + 0.5) * U_SIDE_BAY_W
            open_hw = 0.92
            add_wall_with_round_arch_y(bm_lu_est, cy, xu_a, xu_b, Z_F2, Z_F2_TOP - 0.18,
                                       U_SIDE_BAY_W * 0.5, open_hw, Z_F2_SILL, Z_IMP2, segs=8)
            xa_b = min(x_uface, x_uface - side * 0.05)
            xb_b = max(x_uface + side * 0.03, x_uface - side * 0.05)
            add_round_arch_band_y(bm_lu_wh, cy, xa_b, xb_b, open_hw, Z_IMP2, 0.09, segs=8)
            add_balustrade_y(bm_bal, cy - open_hw + 0.01, cy + open_hw - 0.01,
                             side * (X_UPPER_IN + 0.16), Z_F2_SILL, height=0.76, n_bal=3, segs=5)
            add_arched_french_door_y(pc, p_doors, cy, side * 13.42, -side, Z_F2_SILL - 0.10,
                                     0.64, 6.74, frame_mat="madera_caoba", muntin_mat="carp_blanca",
                                     fanlight=False, kick_h=0.38, simple=True)

        x_ca, x_cb = sorted([side * (X_UPPER_IN + U_WALL_T - 0.02), side * 13.50])
        add_box_bounds(bm_lu_som, x_ca, x_cb, Y_FRONT_END + 0.30, Y_UPPER_BACK + 1.44, Z_F2, Z_F2_SILL)
        add_box_bounds(bm_lu_som, x_ca, x_cb, Y_FRONT_END + 0.30, Y_UPPER_BACK + 1.44, Z_F2_TOP - 0.30, Z_F2_TOP - 0.08)
        x_m0 = min(x_uface - side * 0.08, x_uface + side * 0.08)
        x_m1 = max(x_uface - side * 0.08, x_uface + side * 0.08)
        add_box_bounds(bm_lu_wh, x_m0, x_m1, Y_FRONT_END, Y_UPPER_BACK + 0.06, Z_F2_SILL - 0.10, Z_F2_SILL + 0.03)
        x_m2 = min(x_uface - side * 0.14, x_uface + side * 0.12)
        x_m3 = max(x_uface - side * 0.14, x_uface + side * 0.12)
        add_box_bounds(bm_lu_wh, x_m2, x_m3, Y_FRONT_END - 0.08, Y_UPPER_BACK + 0.10, Z_F2_TOP - 0.22, Z_F2_TOP)

    # ==========================================================================
    # 5. PORTAL PRINCIPAL EN ARCO Y TERRAZA CENTRAL CON BALAUSTRADA (PLANTA 1-2)
    # ==========================================================================
    p_portal = "Portal principal en arco y terraza central"
    bm_pt_est = pc.get(p_portal, "estuco_crema", "building", "documented")
    bm_pt_som = pc.get(p_portal, "estuco_sombra", "building", "documented")
    bm_pt_wh = pc.get(p_portal, "moldura_blanca", "building", "documented")
    bm_pt_mad = pc.get(p_portal, "madera_caoba", "building", "documented")

    yp0, yp1 = Y_PORTAL_F, Y_PORTAL_F + 0.56
    # Gran arco central triunfal (claro 3.20 m, medio punto perfecto!)
    add_wall_with_round_arch_x(bm_pt_est, 0.0, yp0, yp1, Z_F1, Z_F1_TOP + 0.12,
                               2.10, 1.60, Z_F1, 2.68, segs=14)
    add_round_arch_band_x(bm_pt_wh, 0.0, yp0 - 0.08, yp0 + 0.05, 1.60, 2.68, 0.16, segs=14)
    add_round_arch_band_x(bm_pt_wh, 0.0, yp0 - 0.12, yp0 - 0.04, 1.68, 2.68, 0.08, segs=14)
    add_box_bounds(bm_pt_wh, -0.14, 0.14, yp0 - 0.16, yp0 + 0.05, 4.18, 4.52)

    for side in (-1, 1):
        cx_s = side * 3.30
        add_wall_with_round_arch_x(bm_pt_est, cx_s, yp0, yp1, Z_F1, Z_F1_TOP + 0.12,
                                   1.20, 0.74, Z_F1, 3.05, segs=10)
        add_round_arch_band_x(bm_pt_wh, cx_s, yp0 - 0.06, yp0 + 0.04, 0.74, 3.05, 0.11, segs=10)
        add_balustrade_x(bm_bal, cx_s - 0.73, cx_s + 0.73, yp0 + 0.28, Z_F1, height=0.88, n_bal=3, segs=5)

        for px in (side * 1.92, side * 4.28):
            add_box_bounds(bm_pt_est, px - 0.22, px + 0.22, yp0 - 0.14, yp0 + 0.06, Z_F1 + 0.18, Z_F1_TOP - 0.14)
            add_box_bounds(bm_pt_wh, px - 0.28, px + 0.28, yp0 - 0.20, yp0 + 0.08, Z_F1, Z_F1 + 0.22)
            add_box_bounds(bm_pt_wh, px - 0.28, px + 0.28, yp0 - 0.20, yp0 + 0.08, 2.58, 2.74)
            add_box_bounds(bm_pt_wh, px - 0.30, px + 0.30, yp0 - 0.22, yp0 + 0.08, Z_F1_TOP - 0.22, Z_F1_TOP - 0.04)

        xs0, xs1 = sorted([side * (X_TOWER - 0.44), side * X_TOWER])
        add_wall_with_round_arch_y(bm_pt_est, 3.50, xs0, xs1, Z_F1, Z_F1_TOP + 0.12,
                                   0.72, 0.56, Z_F1, 3.10, segs=8)

    # Entablamento blanco y terraza central con balaustrada (photo-1 y photo-2!)
    add_box_bounds(bm_pt_wh, -X_TOWER - 0.16, X_TOWER + 0.16, yp0 - 0.20, Y_TOWER_F + 0.10,
                   Z_F1_TOP + 0.02, Z_F1_TOP + 0.26, bevel=0.02)
    add_box_bounds(bm_pt_som, -X_TOWER + 0.10, X_TOWER - 0.10, yp0 + 0.10, Y_TOWER_F + 0.10,
                   Z_F1_TOP - 0.16, Z_F1_TOP + 0.04)
    for vx in (-2.0, 0.0, 2.0):
        add_box_bounds(bm_pt_mad, vx - 0.10, vx + 0.10, yp1, Y_TOWER_F + 0.08, Z_F1_TOP - 0.34, Z_F1_TOP - 0.16)

    z_terr = Z_F1_TOP + 0.26
    for px in (-4.42, -1.75, 1.75, 4.42):
        add_box_bounds(bm_pt_wh, px - 0.20, px + 0.20, yp0 - 0.10, yp0 + 0.30, z_terr, z_terr + 0.94)
        add_box_bounds(bm_pt_wh, px - 0.24, px + 0.24, yp0 - 0.14, yp0 + 0.34, z_terr + 0.88, z_terr + 0.98)
    add_balustrade_x(bm_bal, -4.22, -1.95, yp0 + 0.10, z_terr, height=0.88, n_bal=4, segs=5)
    add_balustrade_x(bm_bal, -1.55, 1.55, yp0 + 0.10, z_terr, height=0.88, n_bal=5, segs=5)
    add_balustrade_x(bm_bal, 1.95, 4.22, yp0 + 0.10, z_terr, height=0.88, n_bal=4, segs=5)
    for side in (-1, 1):
        add_balustrade_y(bm_bal, yp0 + 0.30, Y_TOWER_F - 0.05, side * 4.38, z_terr, height=0.88, n_bal=3, segs=5)

    # Gran portón francés doble de caoba en el fondo sombreado del vestíbulo
    add_wall_with_round_arch_x(bm_pt_som, 0.0, Y_TOWER_F, Y_TOWER_F + 0.42, Z_F1, Z_F1_TOP + 0.15,
                               X_TOWER, 1.42, Z_F1, 2.88, segs=12)
    add_arched_french_door_x(pc, p_doors, 0.0, Y_TOWER_F + 0.08, -1, Z_F1, 1.40, 2.88,
                             frame_mat="madera_caoba", muntin_mat="carp_blanca",
                             fanlight=True, add_surround=True, arch_segs=10)

    # ==========================================================================
    # 6. TORRE CENTRAL DE TRES NIVELES (EXACTAMENTE 1 PLANTA MÁS ALTA!)
    # ==========================================================================
    p_tower = "Torre central de tres niveles"
    bm_tw_est = pc.get(p_tower, "estuco_crema", "building", "documented")
    bm_tw_som = pc.get(p_tower, "estuco_sombra", "building", "documented")
    bm_tw_wh = pc.get(p_tower, "moldura_blanca", "building", "documented")

    p_tw_win = "Ventanas triples en arco de la torre"
    bm_tww_wh = pc.get(p_tw_win, "moldura_blanca", "building", "documented")

    add_box_bounds(bm_tw_som, -X_TOWER + 0.40, X_TOWER - 0.40,
                   Y_TOWER_F + 0.40, Y_TOWER_B - 0.40, Z_F1, Z_TOWER_TOP - 0.15)
    add_box_bounds(bm_tw_est, -X_TOWER, X_TOWER, Y_TOWER_F + 0.40, Y_TOWER_B - 0.40, Z_F1, Z_F2)
    # Acceso posterior de la torre bajo el porte-cochère
    add_wall_with_round_arch_x(bm_tw_est, 0.0, Y_TOWER_B - 0.42, Y_TOWER_B, Z_F1, Z_F2,
                               X_TOWER, 1.45, Z_F1, 2.95, segs=10)
    add_arched_french_door_x(pc, p_doors, 0.0, Y_TOWER_B - 0.08, +1, Z_F1, 1.42, 2.95,
                             frame_mat="madera_caoba", muntin_mat="carp_blanca",
                             fanlight=True, add_surround=True)

    # --- 6A. Nivel 2 de la torre (Z = 4.65..8.12): 3 puertas francesas arqueadas ---
    TW2_XS = [-2.40, 0.0, 2.40]
    TW_W_HW = 0.72
    add_box_bounds(bm_tw_est, -X_TOWER, -3.60, Y_TOWER_F, Y_TOWER_F + 0.42, Z_F2, Z_F2_TOP)
    add_box_bounds(bm_tw_est, 3.60, X_TOWER, Y_TOWER_F, Y_TOWER_F + 0.42, Z_F2, Z_F2_TOP)
    for wx in TW2_XS:
        add_wall_with_round_arch_x(bm_tw_est, wx, Y_TOWER_F, Y_TOWER_F + 0.42, Z_F2, Z_F2_TOP,
                                   1.20, TW_W_HW, Z_F2 + 0.16, 6.72, segs=10)
        add_arched_french_door_x(pc, p_doors, wx, Y_TOWER_F + 0.08, -1, Z_F2 + 0.16,
                                 TW_W_HW - 0.02, 6.72, frame_mat="madera_caoba", muntin_mat="carp_blanca",
                                 fanlight=True, add_surround=True, kick_h=0.52)

    # Muro posterior Nivel 2 de la torre (ventanas acristaladas despejadas sobre el porte-cochère)
    add_box_bounds(bm_tw_est, -X_TOWER, -3.60, Y_TOWER_B - 0.42, Y_TOWER_B, Z_F2, Z_F2_TOP)
    add_box_bounds(bm_tw_est, 3.60, X_TOWER, Y_TOWER_B - 0.42, Y_TOWER_B, Z_F2, Z_F2_TOP)
    for wx in TW2_XS:
        add_wall_with_round_arch_x(bm_tw_est, wx, Y_TOWER_B - 0.42, Y_TOWER_B, Z_F2, Z_F2_TOP,
                                   1.20, 0.64, 5.72, 6.76, segs=10)
        add_arched_french_door_x(pc, p_extw, wx, Y_TOWER_B - 0.08, +1, 5.72,
                                 0.62, 6.76, frame_mat="madera_caoba", muntin_mat="carp_blanca",
                                 fanlight=True, add_surround=True, kick_h=0.0)
        add_box_bounds(bm_tw_wh, wx - 0.78, wx + 0.78, Y_TOWER_B - 0.04, Y_TOWER_B + 0.16, 5.60, 5.72)

    for side in (-1, 1):
        xs0, xs1 = sorted([side * (X_TOWER - 0.42), side * X_TOWER])
        add_box_bounds(bm_tw_est, xs0, xs1, Y_TOWER_F + 0.40, Y_TOWER_B - 0.40, Z_F2, Z_WING_RIDGE + 0.15)

    # Moldura blanca perimetral separando piso 2 del cuerpo superior (+1 planta)
    add_box_bounds(bm_tw_wh, -X_TOWER - 0.14, X_TOWER + 0.14, Y_TOWER_F - 0.14, Y_TOWER_B + 0.14,
                   Z_F2_TOP - 0.10, Z_F2_TOP + 0.14)

    # --- 6B. Nivel 3 de la torre (Z = 8.26..11.75): VENTANAS TRIPLES EN ARCO ---
    Z_TW3_SILL = 9.04
    Z_TW3_SPRING = 10.14
    TW3_XS = [-2.18, 0.0, 2.18]
    TW3_OPEN_HW = 0.70

    for y_face, f_sign, y_a, y_b in [
        (Y_TOWER_F, -1, Y_TOWER_F, Y_TOWER_F + 0.42),
        (Y_TOWER_B, +1, Y_TOWER_B - 0.42, Y_TOWER_B),
    ]:
        add_box_bounds(bm_tw_est, -X_TOWER, -3.27, y_a, y_b, Z_F2_TOP + 0.12, Z_TOWER_TOP - 0.45)
        add_box_bounds(bm_tw_est, 3.27, X_TOWER, y_a, y_b, Z_F2_TOP + 0.12, Z_TOWER_TOP - 0.45)

        for wx in TW3_XS:
            add_wall_with_round_arch_x(bm_tw_est, wx, y_a, y_b, Z_F2_TOP + 0.12, Z_TOWER_TOP - 0.45,
                                       1.09, TW3_OPEN_HW, Z_TW3_SILL, Z_TW3_SPRING, segs=12)
            ya_r = min(y_face, y_face + f_sign * 0.10)
            yb_r = max(y_face, y_face + f_sign * 0.10)
            add_round_arch_band_x(bm_tww_wh, wx, ya_r, yb_r, TW3_OPEN_HW, Z_TW3_SPRING, 0.14, segs=12,
                                  extend_down=Z_TW3_SPRING - Z_TW3_SILL)
            add_box_bounds(bm_tww_wh, wx - 0.09, wx + 0.09,
                           min(y_face, y_face + f_sign * 0.14), max(y_face, y_face + f_sign * 0.14),
                           Z_TW3_SPRING + TW3_OPEN_HW - 0.03, Z_TW3_SPRING + TW3_OPEN_HW + 0.18)
            # Ventanas acristaladas de altura completa (kick_h = 0.0!) con luneto radial
            add_arched_french_door_x(pc, p_tw_win, wx, y_face - f_sign * 0.12, f_sign, Z_TW3_SILL,
                                     TW3_OPEN_HW - 0.03, Z_TW3_SPRING,
                                     frame_mat="madera_caoba", muntin_mat="carp_blanca",
                                     fanlight=True, kick_h=0.0, arch_segs=10)

        yr0 = min(y_face - f_sign * 0.04, y_face + f_sign * 0.22)
        yr1 = max(y_face - f_sign * 0.04, y_face + f_sign * 0.22)
        add_box_bounds(bm_tww_wh, -3.20, 3.20, yr0, yr1, Z_TW3_SILL - 0.14, Z_TW3_SILL + 0.02)
        for mx in (-2.95, -1.09, 1.09, 2.95):
            add_box_bounds(bm_tww_wh, mx - 0.10, mx + 0.10,
                           min(y_face, y_face + f_sign * 0.18), max(y_face, y_face + f_sign * 0.18),
                           Z_TW3_SILL - 0.34, Z_TW3_SILL - 0.12)
            if abs(mx) < 2.0:
                add_cyl(bm_tww_wh, mx, y_face + f_sign * 0.09, Z_TW3_SILL + 0.02, Z_TW3_SPRING - 0.08,
                        0.09, 0.082, segs=8, smooth=True)
                add_box_bounds(bm_tww_wh, mx - 0.14, mx + 0.14,
                               min(y_face, y_face + f_sign * 0.18), max(y_face, y_face + f_sign * 0.18),
                               Z_TW3_SPRING - 0.10, Z_TW3_SPRING + 0.03)

    # Costados Nivel 3 de la torre (X = ±4.50): ventanas geminadas en arco sobre la cumbrera
    for side in (-1, 1):
        xs0, xs1 = sorted([side * (X_TOWER - 0.42), side * X_TOWER])
        x_sf = side * X_TOWER
        add_box_bounds(bm_tw_est, xs0, xs1, Y_TOWER_F + 0.40, 5.70, Z_WING_RIDGE + 0.05, Z_TOWER_TOP - 0.45)
        add_box_bounds(bm_tw_est, xs0, xs1, 8.50, Y_TOWER_B - 0.40, Z_WING_RIDGE + 0.05, Z_TOWER_TOP - 0.45)
        for wy in (6.40, 7.80):
            add_wall_with_round_arch_y(bm_tw_est, wy, xs0, xs1, Z_WING_RIDGE + 0.05, Z_TOWER_TOP - 0.45,
                                       0.70, 0.48, 9.88, 10.48, segs=10)
            xa_r = min(x_sf, x_sf + side * 0.09)
            xb_r = max(x_sf, x_sf + side * 0.09)
            add_round_arch_band_y(bm_tww_wh, wy, xa_r, xb_r, 0.48, 10.48, 0.11, segs=10,
                                  extend_down=10.48 - 9.88)
            add_arched_french_door_y(pc, p_tw_win, wy, x_sf - side * 0.10, side, 9.88,
                                     0.46, 10.48, frame_mat="madera_caoba", muntin_mat="carp_blanca",
                                     fanlight=False, kick_h=0.0)
        xr0 = min(x_sf, x_sf + side * 0.18)
        xr1 = max(x_sf, x_sf + side * 0.18)
        add_box_bounds(bm_tww_wh, xr0, xr1, 5.78, 8.42, 9.78, 9.90)

    # Pilastras esquineras sutiles del 3er nivel de la torre
    for sx in (-1, 1):
        for sy in (-1, 1):
            px = sx * (X_TOWER - 0.24)
            py = Y_TOWER_F + 0.24 if sy < 0 else Y_TOWER_B - 0.24
            add_box_bounds(bm_tw_est, px - 0.30, px + 0.30, py - 0.30, py + 0.30,
                           Z_F2_TOP + 0.14, Z_TOWER_TOP - 0.45)

    # Entablamento, friso con dentículos y cornisa escalonada blanca de la torre
    add_box_bounds(bm_tw_wh, -X_TOWER - 0.12, X_TOWER + 0.12, Y_TOWER_F - 0.12, Y_TOWER_B + 0.12, 11.24, 11.38)
    add_box_bounds(bm_tw_est, -X_TOWER - 0.04, X_TOWER + 0.04, Y_TOWER_F - 0.04, Y_TOWER_B + 0.04, 11.38, 11.56)
    add_box_bounds(bm_tw_wh, -X_TOWER - 0.22, X_TOWER + 0.22, Y_TOWER_F - 0.22, Y_TOWER_B + 0.22,
                   11.56, Z_TOWER_TOP, bevel=0.02)
    for dx in range(-9, 10):
        px = dx * 0.46
        add_box_bounds(bm_tw_wh, px - 0.08, px + 0.08, Y_TOWER_F - 0.16, Y_TOWER_F + 0.02, 11.40, 11.56)
        add_box_bounds(bm_tw_wh, px - 0.08, px + 0.08, Y_TOWER_B - 0.02, Y_TOWER_B + 0.16, 11.40, 11.56)
    for dy in range(-5, 6):
        py = 0.5 * (Y_TOWER_F + Y_TOWER_B) + dy * 0.48
        add_box_bounds(bm_tw_wh, -X_TOWER - 0.16, -X_TOWER + 0.02, py - 0.08, py + 0.08, 11.40, 11.56)
        add_box_bounds(bm_tw_wh, X_TOWER - 0.02, X_TOWER + 0.16, py - 0.08, py + 0.08, 11.40, 11.56)

    # ==========================================================================
    # 7. CUBIERTAS DE TEJA ESPAÑOLA (ALAS EN U, TEJADILLO BAJO Y TORRE)
    # ==========================================================================
    # --- 7A. Cubierta inclinada a cuatro aguas en U con limatesas/limahoyas a 45° ---
    p_roof_u = "Cubierta de teja española de las alas en U"
    bm_ru_tj = pc.get(p_roof_u, "teja_espanola", "building", "documented")
    bm_ru_cu = pc.get(p_roof_u, "teja_cumbrera", "building", "documented")
    bm_ru_md = pc.get(p_roof_u, "madera_caoba", "building", "documented")
    bm_ru_est = pc.get(p_roof_u, "estuco_crema", "building", "documented")
    bm_ru_wh = pc.get(p_roof_u, "moldura_blanca", "building", "documented")

    EAVE_OV = 0.55
    X_OE = X_OUTER + EAVE_OV          # 16.75
    X_IE = X_UPPER_IN - EAVE_OV       # 11.05
    X_RD = 0.5 * (X_OE + X_IE)        # 13.90 (half-span = 2.85 m)
    Y_OE_B = Y_BACK_OUT + EAVE_OV     # 9.95
    Y_IE_B = Y_UPPER_BACK - EAVE_OV   # 4.25
    Y_RD_B = 0.5 * (Y_OE_B + Y_IE_B)  # 7.10  (half-span = 2.85 m)
    Y_FE = Y_FRONT_END - EAVE_OV      # -13.35
    Y_RD_F = Y_FE + 2.85              # -10.50

    R_THICK = 0.18
    for side in (-1, 1):
        add_sloped_slab(bm_ru_tj, [
            (side * X_OE, Y_FE, Z_WING_EAVE),
            (side * X_OE, Y_OE_B, Z_WING_EAVE),
            (side * X_RD, Y_RD_B, Z_WING_RIDGE),
            (side * X_RD, Y_RD_F, Z_WING_RIDGE),
        ], thickness=R_THICK)
        add_sloped_slab(bm_ru_tj, [
            (side * X_IE, Y_FE, Z_WING_EAVE),
            (side * X_IE, Y_IE_B, Z_WING_EAVE),
            (side * X_RD, Y_RD_B, Z_WING_RIDGE),
            (side * X_RD, Y_RD_F, Z_WING_RIDGE),
        ], thickness=R_THICK)
        add_sloped_slab(bm_ru_tj, [
            (side * X_OE, Y_FE, Z_WING_EAVE),
            (side * X_IE, Y_FE, Z_WING_EAVE),
            (side * X_RD, Y_RD_F, Z_WING_RIDGE),
        ], thickness=R_THICK)
        x_tw_in = side * (X_TOWER - 0.02)
        add_sloped_slab(bm_ru_tj, [
            (side * X_OE, Y_OE_B, Z_WING_EAVE),
            (x_tw_in, Y_OE_B, Z_WING_EAVE),
            (x_tw_in, Y_RD_B, Z_WING_RIDGE),
            (side * X_RD, Y_RD_B, Z_WING_RIDGE),
        ], thickness=R_THICK)
        add_sloped_slab(bm_ru_tj, [
            (side * X_IE, Y_IE_B, Z_WING_EAVE),
            (x_tw_in, Y_IE_B, Z_WING_EAVE),
            (x_tw_in, Y_RD_B, Z_WING_RIDGE),
            (side * X_RD, Y_RD_B, Z_WING_RIDGE),
        ], thickness=R_THICK)

        # Cumbreras y limatesas de teja española
        add_beam(bm_ru_cu, (side * X_RD, Y_RD_F - 0.03, Z_WING_RIDGE + 0.05),
                 (side * X_RD, Y_RD_B + 0.03, Z_WING_RIDGE + 0.05), 0.10, segs=6)
        add_beam(bm_ru_cu, (side * X_RD, Y_RD_B, Z_WING_RIDGE + 0.05),
                 (x_tw_in, Y_RD_B, Z_WING_RIDGE + 0.05), 0.10, segs=6)
        add_beam(bm_ru_cu, (side * X_OE, Y_OE_B, Z_WING_EAVE + 0.04),
                 (side * X_RD, Y_RD_B, Z_WING_RIDGE + 0.04), 0.08, segs=5)
        add_beam(bm_ru_cu, (side * X_OE, Y_FE, Z_WING_EAVE + 0.04),
                 (side * X_RD, Y_RD_F, Z_WING_RIDGE + 0.04), 0.08, segs=5)
        add_beam(bm_ru_cu, (side * X_IE, Y_FE, Z_WING_EAVE + 0.04),
                 (side * X_RD, Y_RD_F, Z_WING_RIDGE + 0.04), 0.08, segs=5)
        add_beam(bm_ru_cu, (side * X_IE, Y_IE_B, Z_WING_EAVE + 0.02),
                 (side * X_RD, Y_RD_B, Z_WING_RIDGE + 0.02), 0.055, segs=5)

        # Canecillos de madera (rafter tails) bajo todos los aleros
        z_raf = Z_WING_EAVE - R_THICK - 0.04
        for k in range(21):
            ry = Y_FE + 0.55 + k * 1.12
            if ry < Y_OE_B - 0.25:
                xo0, xo1 = sorted([side * (X_OE - 0.60), side * (X_OE - 0.06)])
                add_box_bounds(bm_ru_md, xo0, xo1, ry - 0.038, ry + 0.038, z_raf - 0.045, z_raf + 0.06)
            if ry < Y_IE_B - 0.15:
                xi0, xi1 = sorted([side * (X_IE + 0.06), side * (X_IE + 0.60)])
                add_box_bounds(bm_ru_md, xi0, xi1, ry - 0.038, ry + 0.038, z_raf - 0.045, z_raf + 0.06)
        for k in range(11):
            rx = side * (X_TOWER + 0.45 + k * 1.12)
            if abs(rx) < X_OE - 0.25:
                add_box_bounds(bm_ru_md, rx - 0.038, rx + 0.038, Y_OE_B - 0.60, Y_OE_B - 0.06, z_raf - 0.045, z_raf + 0.06)
            if abs(rx) < X_IE - 0.15:
                add_box_bounds(bm_ru_md, rx - 0.038, rx + 0.038, Y_IE_B + 0.06, Y_IE_B + 0.60, z_raf - 0.045, z_raf + 0.06)
        for k in range(5):
            rx = side * (X_IE + 0.55 + k * 1.12)
            add_box_bounds(bm_ru_md, rx - 0.038, rx + 0.038, Y_FE + 0.06, Y_FE + 0.60, z_raf - 0.045, z_raf + 0.06)

        # Boquillas de teja española en aleros visibles del patio y frentes
        for k in range(23):
            ty = Y_FE + 0.36 + k * 0.75
            if ty < Y_IE_B - 0.08:
                add_beam(bm_ru_cu, (side * (X_IE - 0.02), ty, Z_WING_EAVE + 0.01),
                         (side * (X_IE + 0.30), ty, Z_WING_EAVE + 0.17), 0.054, segs=4)
        for k in range(9):
            tx = side * (X_TOWER + 0.36 + k * 0.72)
            if abs(tx) < X_IE - 0.08:
                add_beam(bm_ru_cu, (tx, Y_IE_B - 0.02, Z_WING_EAVE + 0.01),
                         (tx, Y_IE_B + 0.30, Z_WING_EAVE + 0.17), 0.054, segs=4)
        for k in range(7):
            tx = side * (X_IE + 0.42 + k * 0.78)
            if abs(tx) < X_OE - 0.10:
                add_beam(bm_ru_cu, (tx, Y_FE - 0.02, Z_WING_EAVE + 0.01),
                         (tx, Y_FE + 0.30, Z_WING_EAVE + 0.17), 0.054, segs=4)

        # Lucarna / respiradero a dos aguas sobre las alas laterales (photo-2!)
        # Anidada limpiamente bajo la cumbrera (9.36 < 9.75) y sobre el sofito inclinado
        dy_dorm = -3.80
        x_d_front = side * (X_IE + 0.68)
        x_d_back = side * (X_IE + 1.56)
        z_d_bot = 8.48
        z_d_eave = 9.02
        z_d_peak = 9.36
        add_box_bounds(bm_ru_est, min(x_d_front, x_d_back), max(x_d_front, x_d_back),
                       dy_dorm - 0.46, dy_dorm + 0.46, z_d_bot, z_d_eave)
        xr_a = min(x_d_front, x_d_front - side * 0.06)
        xr_b = max(x_d_front, x_d_front - side * 0.06)
        add_box_bounds(bm_ru_md, xr_a, xr_b, dy_dorm - 0.24, dy_dorm + 0.24, z_d_bot + 0.14, z_d_eave - 0.05)
        add_prism_yz(bm_ru_wh, [(-0.50, z_d_eave - 0.02), (0.50, z_d_eave - 0.02), (0.0, z_d_peak - 0.02)],
                     min(x_d_front - side * 0.04, x_d_front + side * 0.08),
                     max(x_d_front - side * 0.04, x_d_front + side * 0.08), cy=dy_dorm)
        x_df_ov = side * (X_IE + 0.56)
        x_db_ov = side * (X_IE + 1.72)
        add_sloped_slab(bm_ru_tj, [
            (x_df_ov, dy_dorm - 0.56, z_d_eave),
            (x_db_ov, dy_dorm - 0.56, z_d_eave),
            (x_db_ov, dy_dorm, z_d_peak),
            (x_df_ov, dy_dorm, z_d_peak),
        ], thickness=0.08)
        add_sloped_slab(bm_ru_tj, [
            (x_df_ov, dy_dorm, z_d_peak),
            (x_db_ov, dy_dorm, z_d_peak),
            (x_db_ov, dy_dorm + 0.56, z_d_eave),
            (x_df_ov, dy_dorm + 0.56, z_d_eave),
        ], thickness=0.08)
        add_beam(bm_ru_cu, (x_df_ov, dy_dorm, z_d_peak + 0.03), (x_db_ov, dy_dorm, z_d_peak + 0.03), 0.05, segs=5)

    # --- 7B. Tejadillo de teja española sobre la galería baja en U (photo-1 y photo-2!) ---
    p_pent = "Tejadillo de teja de la galería baja"
    bm_pn_tj = pc.get(p_pent, "teja_espanola", "building", "documented")
    bm_pn_cu = pc.get(p_pent, "teja_cumbrera", "building", "documented")
    bm_pn_md = pc.get(p_pent, "madera_caoba", "building", "documented")
    bm_pn_est = pc.get(p_pent, "estuco_crema", "building", "documented")

    X_PE = X_ARCADE - 0.50         # 9.10
    Y_PE_B = Y_ARCADE_BACK - 0.50  # 2.30
    Y_PE_F = Y_FRONT_END - 0.36    # -13.16

    for side in (-1, 1):
        add_sloped_slab(bm_pn_tj, [
            (side * X_PE, Y_PE_F, Z_PENT_EAVE),
            (side * X_PE, Y_PE_B, Z_PENT_EAVE),
            (side * X_UPPER_IN, Y_UPPER_BACK, Z_PENT_TOP),
            (side * X_UPPER_IN, Y_PE_F, Z_PENT_TOP),
        ], thickness=0.14)
        x_pt = side * (X_TOWER - 0.02)
        add_sloped_slab(bm_pn_tj, [
            (side * X_PE, Y_PE_B, Z_PENT_EAVE),
            (x_pt, Y_PE_B, Z_PENT_EAVE),
            (x_pt, Y_UPPER_BACK, Z_PENT_TOP),
            (side * X_UPPER_IN, Y_UPPER_BACK, Z_PENT_TOP),
        ], thickness=0.14)
        add_beam(bm_pn_cu, (side * X_PE, Y_PE_B, Z_PENT_EAVE + 0.02),
                 (side * X_UPPER_IN, Y_UPPER_BACK, Z_PENT_TOP + 0.02), 0.055, segs=5)
        add_prism_xz(bm_pn_est, [
            (side * (X_ARCADE - 0.16), Z_F1_TOP - 0.05),
            (side * X_UPPER_IN, Z_F1_TOP - 0.05),
            (side * X_UPPER_IN, Z_PENT_TOP - 0.10),
        ], Y_FRONT_END - 0.18, Y_FRONT_END + 0.18)

        z_praf = Z_PENT_EAVE - 0.17
        for k in range(21):
            ty = Y_PE_F + 0.34 + k * 0.74
            if ty < Y_PE_B - 0.05:
                add_beam(bm_pn_cu, (side * (X_PE - 0.02), ty, Z_PENT_EAVE + 0.01),
                         (side * (X_PE + 0.32), ty, Z_PENT_EAVE + 0.12), 0.052, segs=4)
                if k % 2 == 0:
                    xo0, xo1 = sorted([side * (X_PE + 0.05), side * (X_PE + 0.56)])
                    add_box_bounds(bm_pn_md, xo0, xo1, ty - 0.034, ty + 0.034, z_praf - 0.04, z_praf + 0.05)
        for k in range(6):
            tx = side * (X_TOWER + 0.38 + k * 0.74)
            if abs(tx) < X_PE - 0.05:
                add_beam(bm_pn_cu, (tx, Y_PE_B - 0.02, Z_PENT_EAVE + 0.01),
                         (tx, Y_PE_B + 0.32, Z_PENT_EAVE + 0.12), 0.052, segs=4)
                if k % 2 == 0:
                    add_box_bounds(bm_pn_md, tx - 0.034, tx + 0.034, Y_PE_B + 0.05, Y_PE_B + 0.56, z_praf - 0.04, z_praf + 0.05)

    # --- 7C. Cubierta inclinada de teja de la torre central ---
    p_roof_t = "Cubierta inclinada de teja de la torre"
    bm_rt_tj = pc.get(p_roof_t, "teja_espanola", "building", "documented")
    bm_rt_cu = pc.get(p_roof_t, "teja_cumbrera", "building", "documented")
    bm_rt_md = pc.get(p_roof_t, "madera_caoba", "building", "documented")

    add_hip_roof_rect(bm_rt_tj, bm_rt_cu, bm_rt_md,
                      -X_TOWER - 0.62, X_TOWER + 0.62,
                      Y_TOWER_F - 0.62, Y_TOWER_B + 0.62,
                      Z_TOWER_EAVE, Z_TOWER_RIDGE, thickness=0.18,
                      rafter_spacing=0.80, add_eave_tiles=True)

    # ==========================================================================
    # 8. PÓRTICO VEHICULAR POSTERIOR (PORTE-COCHÈRE, DOCUMENTADO EN PHOTO-4!)
    # ==========================================================================
    p_pc = "Pórtico vehicular posterior (porte-cochère)"
    bm_pc_est = pc.get(p_pc, "estuco_crema", "building", "documented")
    bm_pc_wh = pc.get(p_pc, "moldura_blanca", "building", "documented")
    bm_pc_trv = pc.get(p_pc, "travertino", "building", "documented")
    bm_pc_tj = pc.get(p_pc, "teja_espanola", "building", "documented")
    bm_pc_cu = pc.get(p_pc, "teja_cumbrera", "building", "documented")
    bm_pc_md = pc.get(p_pc, "madera_caoba", "building", "documented")

    PC_HW = 3.55
    Y_PC_OUT = Y_TOWER_B + 3.45  # +13.45
    Z_PC_TOP = 4.35              # despejado bajo las ventanas altas de la torre (alféizar en 5.60!)

    add_wall_with_round_arch_x(bm_pc_est, 0.0, Y_PC_OUT - 0.52, Y_PC_OUT, Z_COURTYARD, Z_PC_TOP - 0.20,
                               PC_HW, 2.25, Z_COURTYARD, 2.25, rise=1.45, segs=12)
    add_round_arch_band_x(bm_pc_wh, 0.0, Y_PC_OUT - 0.04, Y_PC_OUT + 0.08, 2.25, 2.25, 0.16,
                          rise=1.45, segs=12)
    cy_pc = 0.5 * (Y_TOWER_B + Y_PC_OUT - 0.25)
    for side in (-1, 1):
        xs0, xs1 = sorted([side * (PC_HW - 0.56), side * PC_HW])
        add_wall_with_round_arch_y(bm_pc_est, cy_pc, xs0, xs1, Z_COURTYARD, Z_PC_TOP - 0.20,
                                   1.72, 1.18, Z_COURTYARD, 2.55, rise=1.12, segs=10)
        add_round_arch_band_y(bm_pc_wh, cy_pc,
                              min(side * PC_HW, side * (PC_HW + 0.08)),
                              max(side * PC_HW, side * (PC_HW + 0.08)),
                              1.18, 2.55, 0.15, rise=1.12, segs=10)
        px = side * (PC_HW - 0.28)
        add_box_bounds(bm_pc_trv, px - 0.36, px + 0.36, Y_PC_OUT - 0.62, Y_PC_OUT + 0.10, Z_COURTYARD, 0.72)
        add_box_bounds(bm_pc_wh, px - 0.34, px + 0.34, Y_PC_OUT - 0.58, Y_PC_OUT + 0.08, 2.18, 2.34)

    add_box_bounds(bm_pc_wh, -PC_HW - 0.14, PC_HW + 0.14, Y_TOWER_B - 0.04, Y_PC_OUT + 0.14, Z_PC_TOP - 0.22, Z_PC_TOP)
    add_box_bounds(bm_pc_est, -PC_HW + 0.20, PC_HW - 0.20, Y_TOWER_B, Y_PC_OUT - 0.20, Z_PC_TOP - 0.38, Z_PC_TOP - 0.18)
    for step in range(4):
        zs0 = Z_COURTYARD + step * 0.15
        add_box_bounds(bm_pc_trv, -2.0, 2.0, Y_TOWER_B, Y_TOWER_B + 0.32 * (4 - step), zs0, zs0 + 0.15)
    add_hip_roof_rect(bm_pc_tj, bm_pc_cu, bm_pc_md,
                      -PC_HW - 0.48, PC_HW + 0.48,
                      Y_TOWER_B - 0.05, Y_PC_OUT + 0.48,
                      Z_PC_TOP - 0.04, Z_PC_TOP + 1.02, thickness=0.14,
                      rafter_spacing=0.82, add_eave_tiles=True)

    # ==========================================================================
    # 9. PATIO CENTRAL, PISCINA TURQUESA, SENDEROS Y JARDINERAS (role="context")
    # ==========================================================================
    p_walk = "Senderos pavimentados del patio"
    bm_wk_pv = pc.get(p_walk, "pavimento_patio", "context", "documented")
    bm_wk_br = pc.get(p_walk, "ladrillo_patio", "context", "documented")
    bm_wk_tr = pc.get(p_walk, "travertino", "context", "documented")

    X_SITE = 17.60
    Y_SITE_F = -15.40
    Y_SITE_B = 15.20

    # Plataforma general apoyada estrictamente en Z = 0.00
    add_box_bounds(bm_wk_pv, -X_SITE, X_SITE, Y_SITE_F, Y_SITE_B, Z_GROUND, Z_COURTYARD)
    add_box_bounds(bm_wk_tr, -X_SITE - 0.18, X_SITE + 0.18, Y_SITE_F - 0.18, Y_SITE_F, Z_GROUND, Z_COURTYARD + 0.03)
    add_box_bounds(bm_wk_tr, -X_SITE - 0.18, X_SITE + 0.18, Y_SITE_B, Y_SITE_B + 0.18, Z_GROUND, Z_COURTYARD + 0.03)
    add_box_bounds(bm_wk_tr, -X_SITE - 0.18, -X_SITE, Y_SITE_F, Y_SITE_B, Z_GROUND, Z_COURTYARD + 0.03)
    add_box_bounds(bm_wk_tr, X_SITE, X_SITE + 0.18, Y_SITE_F, Y_SITE_B, Z_GROUND, Z_COURTYARD + 0.03)

    # Retícula ordenada y contenida de bandas de ladrillo rojo en los senderos del patio (photo-1/2!)
    Z_BR_TOP = Z_COURTYARD + 0.012
    X_GRID_MAX = 8.45
    Y_GRID_MIN = -14.30
    Y_GRID_MAX = 1.90
    # Marco exterior limpio de ladrillo rodeando todo el pavimento del patio
    add_box_bounds(bm_wk_br, -X_GRID_MAX - 0.13, X_GRID_MAX + 0.13, Y_GRID_MIN - 0.13, Y_GRID_MIN + 0.13, Z_COURTYARD - 0.01, Z_BR_TOP)
    add_box_bounds(bm_wk_br, -X_GRID_MAX - 0.13, X_GRID_MAX + 0.13, Y_GRID_MAX - 0.13, Y_GRID_MAX + 0.13, Z_COURTYARD - 0.01, Z_BR_TOP)
    add_box_bounds(bm_wk_br, -X_GRID_MAX - 0.13, -X_GRID_MAX + 0.13, Y_GRID_MIN, Y_GRID_MAX, Z_COURTYARD - 0.01, Z_BR_TOP)
    add_box_bounds(bm_wk_br, X_GRID_MAX - 0.13, X_GRID_MAX + 0.13, Y_GRID_MIN, Y_GRID_MAX, Z_COURTYARD - 0.01, Z_BR_TOP)
    # Bandas interiores enmarcando el paseo axial, la piscina y los laterales
    for bx in (-6.30, -1.35, 1.35, 6.30):
        add_box_bounds(bm_wk_br, bx - 0.11, bx + 0.11, Y_GRID_MIN, Y_GRID_MAX, Z_COURTYARD - 0.01, Z_BR_TOP)
    for by in (-11.30, -8.50, -4.30, -0.10):
        add_box_bounds(bm_wk_br, -X_GRID_MAX, X_GRID_MAX, by - 0.11, by + 0.11, Z_COURTYARD - 0.01, Z_BR_TOP)
    # Calzada vehicular de ladrillo bajo el porte-cochère posterior (photo-4!)
    add_box_bounds(bm_wk_br, -X_SITE + 0.40, X_SITE - 0.40, Y_BACK_OUT + 0.40, Y_SITE_B - 0.30, Z_COURTYARD - 0.01, Z_BR_TOP)

    # --- 9B. Piscina central del patio (agua turquesa ondulada, water_pool PBR!) ---
    POOL_HX = 4.85
    POOL_Y0 = -7.60
    POOL_Y1 = -1.00
    Z_COPING = 0.34
    Z_WATER = 0.25

    p_pool = "Piscina central del patio"
    bm_pl_wa = pc.get(p_pool, "agua_piscina", "context", "documented")
    bm_pl_az = pc.get(p_pool, "azulejo_piscina", "context", "documented")

    add_box_bounds(bm_pl_az, -POOL_HX - 0.06, POOL_HX + 0.06, POOL_Y0 - 0.06, POOL_Y1 + 0.06, 0.08, Z_WATER - 0.02)
    add_box_bounds(bm_pl_az, -POOL_HX - 0.06, POOL_HX + 0.06, POOL_Y0 - 0.06, POOL_Y0 + 0.02, 0.08, Z_COPING - 0.02)
    add_box_bounds(bm_pl_az, -POOL_HX - 0.06, POOL_HX + 0.06, POOL_Y1 - 0.02, POOL_Y1 + 0.06, 0.08, Z_COPING - 0.02)
    add_box_bounds(bm_pl_az, -POOL_HX - 0.06, -POOL_HX + 0.02, POOL_Y0, POOL_Y1, 0.08, Z_COPING - 0.02)
    add_box_bounds(bm_pl_az, POOL_HX - 0.02, POOL_HX + 0.06, POOL_Y0, POOL_Y1, 0.08, Z_COPING - 0.02)

    # Lámina de agua turquesa con suaves ondas cerradas (10x7 quads)
    nx_w, ny_w = 10, 7
    tmp_w = bmesh.new()
    top_grid, bot_grid = [], []
    for iy in range(ny_w + 1):
        row_t, row_b = [], []
        vf = iy / ny_w
        wy = POOL_Y0 + (POOL_Y1 - POOL_Y0) * vf
        for ix in range(nx_w + 1):
            uf = ix / nx_w
            wx = -POOL_HX + (2.0 * POOL_HX) * uf
            edge = math.sin(uf * math.pi) * math.sin(vf * math.pi)
            dz = 0.015 * edge * (
                math.sin(wx * 1.65 + wy * 1.15) * 0.6 +
                math.cos(wx * 2.40 - wy * 1.95) * 0.4
            )
            row_t.append(tmp_w.verts.new((wx, wy, Z_WATER + dz)))
            row_b.append(tmp_w.verts.new((wx, wy, Z_WATER - 0.06)))
        top_grid.append(row_t)
        bot_grid.append(row_b)

    for iy in range(ny_w):
        for ix in range(nx_w):
            tmp_w.faces.new((top_grid[iy][ix], top_grid[iy][ix + 1],
                             top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix])).smooth = True
            tmp_w.faces.new((bot_grid[iy][ix], bot_grid[iy + 1][ix],
                             bot_grid[iy + 1][ix + 1], bot_grid[iy][ix + 1])).smooth = False
    for ix in range(nx_w):
        tmp_w.faces.new((bot_grid[0][ix], bot_grid[0][ix + 1], top_grid[0][ix + 1], top_grid[0][ix])).smooth = False
        tmp_w.faces.new((top_grid[ny_w][ix], top_grid[ny_w][ix + 1], bot_grid[ny_w][ix + 1], bot_grid[ny_w][ix])).smooth = False
    for iy in range(ny_w):
        tmp_w.faces.new((top_grid[iy][0], top_grid[iy + 1][0], bot_grid[iy + 1][0], bot_grid[iy][0])).smooth = False
        tmp_w.faces.new((bot_grid[iy][nx_w], bot_grid[iy + 1][nx_w], top_grid[iy + 1][nx_w], top_grid[iy][nx_w])).smooth = False
    _merge_bmesh(bm_pl_wa, tmp_w)

    # --- 9C. Brocal elevado de travertino, fuente escalonada y escalerillas (photo-2!) ---
    p_rim = "Borde travertino y fuente de la piscina"
    bm_rm_tr = pc.get(p_rim, "travertino", "context", "documented")
    bm_rm_az = pc.get(p_rim, "azulejo_piscina", "context", "documented")
    bm_rm_wh = pc.get(p_rim, "moldura_blanca", "context", "documented")
    bm_rm_st = pc.get(p_rim, "acero_piscina", "context", "documented")

    RIM_W = 0.56
    add_box_bounds(bm_rm_tr, -POOL_HX - RIM_W, POOL_HX + RIM_W, POOL_Y0 - RIM_W, POOL_Y0 + 0.02,
                   Z_COURTYARD, Z_COPING, bevel=0.02)
    add_box_bounds(bm_rm_tr, -POOL_HX - RIM_W, POOL_HX + RIM_W, POOL_Y1 - 0.02, POOL_Y1 + RIM_W,
                   Z_COURTYARD, Z_COPING, bevel=0.02)
    add_box_bounds(bm_rm_tr, -POOL_HX - RIM_W, -POOL_HX + 0.02, POOL_Y0, POOL_Y1,
                   Z_COURTYARD, Z_COPING, bevel=0.02)
    add_box_bounds(bm_rm_tr, POOL_HX - 0.02, POOL_HX + RIM_W, POOL_Y0, POOL_Y1,
                   Z_COURTYARD, Z_COPING, bevel=0.02)

    # Fuente escalonada azul cobalto y blanco (photo-2!)
    add_box_bounds(bm_rm_az, -1.28, 1.28, POOL_Y1 - 0.12, POOL_Y1 + 0.48, Z_COPING - 0.02, Z_COPING + 0.22)
    add_box_bounds(bm_rm_wh, -1.34, 1.34, POOL_Y1 - 0.16, POOL_Y1 + 0.52, Z_COPING + 0.22, Z_COPING + 0.28)
    add_box_bounds(bm_rm_az, -0.76, 0.76, POOL_Y1, POOL_Y1 + 0.44, Z_COPING + 0.28, Z_COPING + 0.52)
    add_box_bounds(bm_rm_wh, -0.82, 0.82, POOL_Y1 - 0.04, POOL_Y1 + 0.48, Z_COPING + 0.52, Z_COPING + 0.58)
    add_round_arch_band_x(bm_rm_wh, 0.0, POOL_Y1 + 0.08, POOL_Y1 + 0.36, 0.22, Z_COPING + 0.58, 0.16, segs=8)
    add_prism_xz(bm_rm_az, round_arch_pts(0.24, Z_COPING + 0.58, segs=8) + [(0.24, Z_COPING + 0.56), (-0.24, Z_COPING + 0.56)],
                 POOL_Y1 + 0.12, POOL_Y1 + 0.34, cx=0.0)

    # Escalerillas de acero inoxidable en el borde frontal (photo-2!)
    for lx_c in (-1.95, 1.95):
        for dx_r in (-0.24, 0.24):
            rx = lx_c + dx_r
            pts_lad = [
                (rx, POOL_Y0 - 0.34, Z_COPING),
                (rx, POOL_Y0 - 0.34, Z_COPING + 0.52),
                (rx, POOL_Y0 - 0.22, Z_COPING + 0.68),
                (rx, POOL_Y0 + 0.02, Z_COPING + 0.68),
                (rx, POOL_Y0 + 0.14, Z_COPING + 0.52),
                (rx, POOL_Y0 + 0.14, Z_WATER - 0.04),
            ]
            for i in range(len(pts_lad) - 1):
                add_beam(bm_rm_st, pts_lad[i], pts_lad[i + 1], 0.022, segs=5)

    # --- 9D. Jardineras tropicales discretas en primer plano y bordes laterales ---
    p_gard = "Jardineras tropicales de borde"
    bm_gd_tr = pc.get(p_gard, "travertino", "context", "documented")
    bm_gd_gr = pc.get(p_gard, "jardin_cesped", "context", "documented")
    bm_gd_fl = pc.get(p_gard, "jardin_follaje", "context", "documented")

    for side in (-1, 1):
        gx0, gx1 = sorted([side * 1.65, side * 5.95])
        gy0, gy1 = -13.60, -9.20
        add_box_bounds(bm_gd_tr, gx0 - 0.15, gx1 + 0.15, gy0 - 0.15, gy0, Z_COURTYARD, Z_COURTYARD + 0.12)
        add_box_bounds(bm_gd_tr, gx0 - 0.15, gx1 + 0.15, gy1, gy1 + 0.15, Z_COURTYARD, Z_COURTYARD + 0.12)
        add_box_bounds(bm_gd_tr, gx0 - 0.15, gx0, gy0, gy1, Z_COURTYARD, Z_COURTYARD + 0.12)
        add_box_bounds(bm_gd_tr, gx1, gx1 + 0.15, gy0, gy1, Z_COURTYARD, Z_COURTYARD + 0.12)
        add_box_bounds(bm_gd_gr, gx0, gx1, gy0, gy1, Z_COURTYARD, Z_COURTYARD + 0.085)

        # Conjunto vegetal tropical arquitectónico bajo (rosetas discretas < 0.55 m, photo-1!)
        cx_g = 0.5 * (gx0 + gx1)
        cy_g = 0.5 * (gy0 + gy1)
        add_tropical_rosette(bm_gd_fl, cx_g, cy_g, Z_COURTYARD + 0.08, radius=0.66, height=0.44)
        add_tropical_rosette(bm_gd_fl, cx_g - 0.92, cy_g + 0.25, Z_COURTYARD + 0.08, radius=0.44, height=0.32)
        add_tropical_rosette(bm_gd_fl, cx_g + 0.92, cy_g - 0.22, Z_COURTYARD + 0.08, radius=0.44, height=0.32)

        # Franjas ajardinadas discretas a lo largo de los costados exteriores (photo-4!)
        sx0, sx1 = sorted([side * (X_OUTER + 0.30), side * (X_SITE - 0.22)])
        add_box_bounds(bm_gd_tr, min(sx0, sx1) - 0.08, max(sx0, sx1) + 0.08,
                       Y_FRONT_END - 0.20, Y_BACK_OUT + 0.20, Z_COURTYARD, Z_COURTYARD + 0.10)
        add_box_bounds(bm_gd_gr, sx0, sx1, Y_FRONT_END - 0.10, Y_BACK_OUT + 0.10, Z_COURTYARD, Z_COURTYARD + 0.13)
        cx_h = 0.5 * (sx0 + sx1)
        for hy in (-11.0, -7.2, -3.4, 0.4, 4.2, 7.6):
            add_box_bounds(bm_gd_fl, cx_h - 0.34, cx_h + 0.34, hy - 0.95, hy + 0.95,
                           Z_COURTYARD + 0.12, Z_COURTYARD + 0.54)

    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB (Y .BLEND OPCIONAL)
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit(
            "Uso: blender -b --factory-startup --python hotel-el-prado.py -- "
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

    pc = build_hotel_el_prado()
    objs = pc.build_objects(scene, materials)

    # Verificar apoyo exacto en Z = 0.0
    min_z = min(v.co.z for o in objs for v in o.data.vertices)
    if abs(min_z) > 1e-4:
        for o in objs:
            for v in o.data.vertices:
                v.co.z -= min_z
            o.data.update()
        min_z = min(v.co.z for o in objs for v in o.data.vertices)

    # Conectar texturas PBR CC0 y proyectar UVs métricos sin distorsión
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
