"""
Generador Blender (bpy + bmesh) del Edificio Scadta (c. 1936–1939, Manuel Carrerá,
antigua sede SCADTA / Centro Comercial Avianca, Barranquilla) para
Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons):
- photo-1.jpg: Jdvillalobos (2026, CC BY-SA 4.0) — fachada esquinera completa en
  estuco crema cálido envejecido, bandas horizontales blancas, dos balcones curvos
  apilados en la ochava central, dos proas curvas con ventanales metálicos
  segmentados, aleros volados continuos y parapeto escalonado con dos remates
  cilíndricos verticales (sin mirador independiente de azotea).
- photo-2.jpg: Jdvillalobos (2007, dominio público) — vista histórica complementaria
  que documenta el extremo izquierdo completo (3 vanos planos + proa curva),
  los 3 ventanucos de entrepiso sobre el alero de planta baja, los 5 vanos
  comerciales con recercos y persianas, y el portal tripartito de la ochava.

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Ala izquierda corta (3 tramos planos + proa curva izq.) mirando a Blender -Y -> glTF +Z.
- Ala derecha larga (7 tramos planos + proa curva der.) mirando a Blender +X -> glTF +X.
- Esquina icónica (ochava a 45° flanqueada por dos proas curvas simétricas)
  orientada hacia (+X, -Y) en Blender -> (+X, +Z) en glTF, recibiendo de frente
  la cámara 3/4 inicial de Three.js.
- Cada objeto de malla lleva exactamente un material, transformación identidad,
  nombre semántico "edificio-scadta · <parte>" y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python edificio-scadta.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix

SLUG = "edificio-scadta"
DISPLAY_NAME = "Edificio Scadta"


# ==============================================================================
# PALETA PBR (sRGB -> lineal, calibrada a photo-1.jpg y mapas CC0 de pbr_lib.py)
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
    "estuco_crema":   ("#eae0ba", 0.86, 0.02),  # estuco crema-arena cálido principal (photo-1)
    "estuco_base":    ("#dad0aa", 0.88, 0.02),  # estuco arena levemente más cálido en planta baja comercial
    "banda_blanca":   ("#faf8f1", 0.68, 0.03),  # bandas horizontales blancas, filetes, remates y albardillas
    "soffit_losa":    ("#c8c1ae", 0.88, 0.02),  # cielorraso / intradós sombreado de aleros y balcones volados
    "balcon_stucco":  ("#dcd5bf", 0.88, 0.02),  # estuco envejecido de los dos balcones curvos apilados
    "estuco_neutro":  ("#d2cbb7", 0.88, 0.02),  # derrames profundos de vanos y medianeras inferidas
    "carp_ventana":   ("#f0ede4", 0.48, 0.24),  # carpintería metálica reticulada pintada blanco-marfil
    "vidrio_osc":     ("#1e2b33", 0.14, 0.20),  # acristalamiento oscuro reflectante (sin ruido de estuco)
    "sombra_local":   ("#181c20", 0.92, 0.02),  # interior profundo sombreado de locales y portal esquinero
    "persiana":       ("#8c918e", 0.46, 0.54),  # persianas metálicas enrollables acanaladas (corrugated PBR)
    "hierro_osc":     ("#303639", 0.48, 0.54),  # rejas geométricas déco del portal, marcos y entrepiso
    "zocalo_osc":     ("#4c4a43", 0.90, 0.02),  # zócalo bajo de protección en base de machones comerciales
    "techo_concreto": ("#a6a296", 0.92, 0.01),  # losa plana limpia de azotea (concrete PBR)
    "anden":          ("#bab4a6", 0.90, 0.01),  # andén curvo esquinero (paving PBR, contexto)
    "sardinel":       ("#878278", 0.92, 0.01),  # sardinel de borde curvo en concreto/piedra (contexto)
    "calzada":        ("#61605c", 0.94, 0.01),  # faja sobria de calzada a nivel Z = 0 (contexto)
}


# ==============================================================================
# COLECTOR SEMÁNTICO Y PRIMITIVAS BMESH DE PRECISIÓN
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
            "estuco_crema":   "estuco crema",
            "estuco_base":    "estuco basamento",
            "banda_blanca":   "bandas blancas",
            "soffit_losa":    "intradós de losas",
            "balcon_stucco":  "balcones estuco",
            "estuco_neutro":  "estuco neutro",
            "carp_ventana":   "carpintería metálica",
            "vidrio_osc":     "vidrio oscuro",
            "sombra_local":   "recinto interior",
            "persiana":       "persianas metálicas",
            "hierro_osc":     "rejas y herrería",
            "zocalo_osc":     "zócalo",
            "techo_concreto": "cubierta concreto",
            "anden":          "andén",
            "sardinel":       "sardinel",
            "calzada":        "calzada",
        }

        objs = []
        for (part_name, mat_key, role, evidence), bm in self.buckets.items():
            # Triangulación limpia sin soldar sólidos independientes (evita bordes no-manifold)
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
    """Copia un bmesh sólido ya orientado hacia `dst` preservando suavizado y sin fusionar islas."""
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
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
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
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_arc_ribbon(bm, cx, cy, r_in, r_out, a0, a1, z0, z1, segs=18, smooth=True):
    """Sector anular vertical extruido de z0 a z1 entre ángulos a0 < a1 (radianes en XY)."""
    if z1 - z0 <= 1e-5 or r_out - r_in <= 1e-5 or abs(a1 - a0) <= 1e-6:
        return
    if a1 < a0:
        a0, a1 = a1, a0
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
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_star_extruded_poly_xy(bm, pts_xy, hub_xy, z0, z1, smooth_edges=None):
    """Extruye un polígono 2D estrella-convexo respecto a `hub_xy` de z0 a z1,
    triangulando las tapas explícitamente desde `hub_xy` para garantizar 0 normales
    invertidas y 0 triángulos degenerados incluso en perfiles curvos complejos.
    """
    if len(pts_xy) < 3 or z1 - z0 <= 1e-5:
        return
    # Limpiar puntos duplicados consecutivos
    clean = []
    for p in pts_xy:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-5:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 1e-5:
        clean.pop()
    n = len(clean)
    if n < 3:
        return

    # Verificar sentido antihorario
    area = 0.0
    for i in range(n):
        xa, ya = clean[i]
        xb, yb = clean[(i + 1) % n]
        area += xa * yb - xb * ya
    if area < 0:
        clean = list(reversed(clean))
        if smooth_edges is not None:
            smooth_edges = {(n - 2 - i) % n for i in smooth_edges}

    hx, hy = hub_xy
    tmp = bmesh.new()
    bot = [tmp.verts.new((x, y, z0)) for x, y in clean]
    top = [tmp.verts.new((x, y, z1)) for x, y in clean]
    hb = tmp.verts.new((hx, hy, z0))
    ht = tmp.verts.new((hx, hy, z1))

    for i in range(n):
        ni = (i + 1) % n
        xa, ya = clean[i]
        xb, yb = clean[ni]
        cross = (xa - hx) * (yb - hy) - (ya - hy) * (xb - hx)
        if cross <= 1e-6:
            raise ValueError(f"Polígono no estrella-convexo en arista {i}: cross={cross:.6f}")
        # Tapa superior (+Z) y tapa inferior (-Z)
        tmp.faces.new((ht, top[i], top[ni])).smooth = False
        tmp.faces.new((hb, bot[ni], bot[i])).smooth = False
        # Cara lateral exterior
        f = tmp.faces.new((bot[i], bot[ni], top[ni], top[i]))
        f.smooth = (smooth_edges is not None and i in smooth_edges)

    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_strip_extruded(bm, outer_pts, inner_pts, z0, z1, smooth_outer_segs=None,
                       close_ends=True):
    """Extruye una franja (cinta o antepecho) definida por dos polilíneas emparejadas
    `outer_pts` (borde exterior en orden antihorario) e `inner_pts` (borde interior
    correspondiente punto a punto). 100% quads limpios, 0 ngons cóncavos.
    """
    n = len(outer_pts)
    assert len(inner_pts) == n and n >= 2
    if z1 - z0 <= 1e-5:
        return
    tmp = bmesh.new()
    bo = [tmp.verts.new((x, y, z0)) for x, y in outer_pts]
    bi = [tmp.verts.new((x, y, z0)) for x, y in inner_pts]
    to = [tmp.verts.new((x, y, z1)) for x, y in outer_pts]
    ti = [tmp.verts.new((x, y, z1)) for x, y in inner_pts]

    for i in range(n - 1):
        is_sm = (smooth_outer_segs is not None and i in smooth_outer_segs)
        tmp.faces.new((bo[i], bo[i + 1], to[i + 1], to[i])).smooth = is_sm
        tmp.faces.new((bi[i + 1], bi[i], ti[i], ti[i + 1])).smooth = is_sm
        tmp.faces.new((to[i], to[i + 1], ti[i + 1], ti[i])).smooth = False
        tmp.faces.new((bi[i], bi[i + 1], bo[i + 1], bo[i])).smooth = False
    if close_ends:
        tmp.faces.new((bi[0], bo[0], to[0], ti[0])).smooth = False
        tmp.faces.new((bo[-1], bi[-1], ti[-1], to[-1])).smooth = False
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


# ==============================================================================
# PARÁMETROS GEOMÉTRICOS DEL EDIFICIO SCADTA (DERIVADOS DE PHOTO-1 Y PHOTO-2)
# ==============================================================================

# Huella en L de esquina urbana (Blender XY, metros)
X_MIN, X_MAX = -10.20, 10.20    # Ancho total X = 20.40 m (ala izquierda corta)
Y_MIN, Y_MAX = -15.30, 15.30    # Fondo total Y = 30.60 m (ala derecha larga)
X_INNER = -1.30                 # Límite interior del ala derecha (fondo 11.50 m)
Y_INNER = -3.30                 # Límite interior del ala izquierda (fondo 12.00 m)

# Esquina icónica: ochava plana a 45° flanqueada por dos proas curvas simétricas
R_PROW = 2.25                   # Radio de cada proa curva lateral
D_OFFSET = 8.30                 # Desplazamiento desde la esquina nominal (+X_MAX, Y_MIN)
CL_X, CL_Y = X_MAX - D_OFFSET, Y_MIN + R_PROW   # Centro proa izquierda: (+1.90, -13.05)
CR_X, CR_Y = X_MAX - R_PROW, Y_MIN + D_OFFSET   # Centro proa derecha:   (+7.95,  -7.00)

SQRT2_2 = math.sqrt(0.5)
MC_X, MC_Y = (CL_X + CR_X) * 0.5, (CL_Y + CR_Y) * 0.5  # Punto medio entre centros: (+4.925, -10.025)

# Ochava plana central retranqueada 0.42 m respecto a la tangente de las proas curvas
CHAMFER_RECESS = 0.42
D_WALL = R_PROW - CHAMFER_RECESS                         # 1.83 m desde (MC_X, MC_Y) hacia (+s, -s)
THETA_EXTRA = math.acos(D_WALL / R_PROW)                 # ~35.575°
A_L_START = -math.pi * 0.5                               # -90° (tangente a ala izquierda y = Y_MIN)
A_L_END   = -math.pi * 0.25 + THETA_EXTRA                # -9.425° (encuentro exacto con ochava plana)
A_R_START = -math.pi * 0.25 - THETA_EXTRA                # -80.575° (encuentro exacto con ochava plana)
A_R_END   = 0.0                                          # 0° (tangente a ala derecha x = X_MAX)

# Puntos exactos de intersección proa-ochava y centro de la ochava plana
PL_INT = (CL_X + R_PROW * math.cos(A_L_END),   CL_Y + R_PROW * math.sin(A_L_END))
PR_INT = (CR_X + R_PROW * math.cos(A_R_START), CR_Y + R_PROW * math.sin(A_R_START))
PCH_CTR = (MC_X + D_WALL * SQRT2_2, MC_Y - D_WALL * SQRT2_2)
W_CHAMFER = math.hypot(PR_INT[0] - PL_INT[0], PR_INT[1] - PL_INT[1])  # ~5.937 m

# Ángulos de los ventanales curvos en las dos proas simétricas (arco de ~50° = 1.96 m)
A_L_WIN0, A_L_WIN1 = math.radians(-78.0), math.radians(-28.0)
A_R_WIN0, A_R_WIN1 = math.radians(-62.0), math.radians(-12.0)

# Cotas verticales (Z en metros; calzada en Z = 0.00, andén en Z = 0.14)
Z_WALK          = 0.14
Z_PLINTH        = 0.38
Z_P1_OPEN_TOP   = 3.04
Z_MARQ_BOT      = 3.72
Z_MARQ_TOP      = 3.92

Z_MEZZ_BOT      = 3.96
Z_MEZZ_TOP      = 4.52

Z_P2_SILL       = 5.42
Z_P2_WIN_TOP    = 7.04
Z_EAVE2_BOT     = 7.22
Z_EAVE2_TOP     = 7.37

Z_P3_SILL       = 8.86
Z_P3_WIN_TOP    = 10.44
Z_EAVE3_BOT     = 10.62
Z_EAVE3_TOP     = 10.79

Z_ROOF_DECK     = 10.92
Z_PAR_WING_TOP  = 12.16
Z_COP_WING_TOP  = 12.26
Z_PAR_CH_TOP    = 12.82
Z_COP_CH_TOP    = 12.92

# Centros de vanos planos documentados en photo-1 y photo-2
# Ala izquierda (-Y): 3 vanos planos + 1 proa curva
LEFT_WIN_XS = [-7.35, -3.75, -0.15]
LEFT_WIN_W  = 2.12
# Ala derecha (+X): 7 vanos planos + 1 proa curva
RIGHT_WIN_YS = [-4.60, -1.55, 1.50, 4.55, 7.60, 10.65, 13.70]
RIGHT_WIN_W  = 1.86

# Hub estrella-convexo verificado del bloque de esquina
CORNER_HUB = (X_INNER + 1.00, Y_INNER - 1.00)


def chamfer_to_world(u, v_out):
    """Convierte coordenadas locales de la ochava central (u a lo largo izq->der,
    v_out hacia afuera de la fachada) a coordenadas mundo (x, y) en Blender."""
    wx = PCH_CTR[0] + u * SQRT2_2 + v_out * SQRT2_2
    wy = PCH_CTR[1] + u * SQRT2_2 - v_out * SQRT2_2
    return wx, wy


def add_chamfer_box(bm, u, v_out, zc, su, sv, sz, bevel=0.0):
    """Coloca una caja alineada con la ochava a 45° (u=ancho, v_out=saliente, z=alto)."""
    wx, wy = chamfer_to_world(u, v_out)
    add_box(bm, wx, wy, zc, su, sv, sz, rot_z=math.pi * 0.25, bevel=bevel)


def corner_block_poly(segs=16, inset=0.0):
    """Polígono exterior del bloque esquinero [X_INNER..X_MAX] x [Y_MIN..Y_INNER]
    con proa izquierda + ochava plana retranqueada + proa derecha.
    Si inset > 0, desplaza los bordes exteriores de calle hacia adentro (para núcleo interior).
    """
    r = max(0.3, R_PROW - inset)
    d_w = max(0.2, D_WALL - inset)
    # Recalcular intersección si hay inset
    ratio = max(-0.99, min(0.99, d_w / r))
    th = math.acos(ratio)
    al1 = -math.pi * 0.25 + th
    ar0 = -math.pi * 0.25 - th

    pts = [(X_INNER, Y_INNER), (X_INNER, Y_MIN + inset)]
    # Borde recto hasta tangente proa izquierda
    pts.append((CL_X, Y_MIN + inset))
    smooth_edges = set()

    # Proa curva izquierda (de -90° a al1)
    arc1_start = len(pts) - 1
    for i in range(1, segs + 1):
        a = A_L_START + (al1 - A_L_START) * (i / segs)
        pts.append((CL_X + r * math.cos(a), CL_Y + r * math.sin(a)))
    for k in range(arc1_start, arc1_start + segs):
        smooth_edges.add(k)

    # Tramo recto de la ochava central hasta ar0 en proa derecha
    pts.append((CR_X + r * math.cos(ar0), CR_Y + r * math.sin(ar0)))

    # Proa curva derecha (de ar0 a 0°)
    arc2_start = len(pts) - 1
    for i in range(1, segs + 1):
        a = ar0 + (A_R_END - ar0) * (i / segs)
        pts.append((CR_X + r * math.cos(a), CR_Y + r * math.sin(a)))
    for k in range(arc2_start, arc2_start + segs):
        smooth_edges.add(k)

    # Cierre al borde interior del bloque esquinero
    pts.append((X_MAX - inset, Y_INNER))
    return pts, smooth_edges


def add_full_L_layer(bm, z0, z1, inset_street=0.0, inset_rear=0.0, segs=16):
    """Agrega una capa sólida completa en forma de L (3 piezas convexas/estrella-convexas
    sin solapamientos en bordes de calle): ala izquierda, bloque esquinero y ala derecha.
    """
    # Pieza A: Cola del ala izquierda
    add_box_bounds(bm, X_MIN + inset_rear, X_INNER, Y_MIN + inset_street, Y_INNER - inset_rear, z0, z1)
    # Pieza B: Cola del ala derecha
    add_box_bounds(bm, X_INNER + inset_rear, X_MAX - inset_street, Y_INNER, Y_MAX - inset_rear, z0, z1)
    # Pieza C: Bloque esquinero con proas gemelas y ochava
    pts, sm = corner_block_poly(segs=segs, inset=inset_street)
    add_star_extruded_poly_xy(bm, pts, CORNER_HUB, z0, z1, smooth_edges=sm)


# ==============================================================================
# ELEMENTOS ARQUITECTÓNICOS ESPECIALIZADOS DE EDIFICIO SCADTA
# ==============================================================================

def add_wall_with_windows(pc, part_name, z0, z1, face_axis, span_start, span_end,
                          win_centers, win_w, wall_coord, wall_depth=0.34,
                          add_speed_lines=True, cols=4, rows=3, evidence="documented"):
    """Construye una banda de fachada con VANOS REALMENTE PERFORADOS (machones entre ventanas,
    derrame profundo de 0.24 m, vidrio oscuro rehundido, retícula metálica multi-cuadro y
    los 2 filetes blancos horizontales Streamline sobre cada machón).
    face_axis: '-Y' (ala izquierda, corre en X) o '+X' (ala derecha, corre en Y).
    """
    bm_cr = pc.get(part_name, "estuco_crema", "building", evidence)
    bm_bl = pc.get(part_name, "banda_blanca", "building", evidence)
    bm_ne = pc.get(part_name, "estuco_neutro", "building", evidence)
    bm_cp = pc.get(part_name, "carp_ventana", "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)

    h = z1 - z0
    zc = (z0 + z1) * 0.5
    sorted_ws = sorted(win_centers)

    # Intervalos sólidos (machones) entre vanos
    solid_spans = []
    cur = span_start
    for wc in sorted_ws:
        w0 = wc - win_w * 0.5
        w1 = wc + win_w * 0.5
        if w0 - cur > 0.02:
            solid_spans.append((cur, w0))
        cur = w1
    if span_end - cur > 0.02:
        solid_spans.append((cur, span_end))

    def place_on_face(bm, s0, s1, out0, out1, zb, zt):
        """s: coordenada a lo largo de la fachada; out: positivo hacia AFUERA del muro."""
        if s1 - s0 <= 1e-4 or out1 - out0 <= 1e-4 or zt - zb <= 1e-4:
            return
        if face_axis == "-Y":
            # Muro en y = wall_coord, afuera es -Y (y menor)
            add_box_bounds(bm, s0, s1, wall_coord - out1, wall_coord - out0, zb, zt)
        else:
            # Muro en x = wall_coord, afuera es +X (x mayor)
            add_box_bounds(bm, wall_coord + out0, wall_coord + out1, s0, s1, zb, zt)

    # 1. Machones sólidos de estuco crema + 2 filetes blancos horizontales Streamline (photo-1/2!)
    for s0, s1 in solid_spans:
        place_on_face(bm_cr, s0, s1, -wall_depth, 0.0, z0, z1)
        if add_speed_lines:
            # Dos bandas blancas en relieve a 1/3 y 2/3 de la altura del vano
            for frac in (0.33, 0.67):
                zb_line = z0 + h * frac - 0.055
                zt_line = z0 + h * frac + 0.055
                place_on_face(bm_bl, s0, s1, -0.01, 0.062, zb_line, zt_line)

    # 2. Cada ventana rehundida con derrame real, alféizar blanco y retícula 4x3
    recess = 0.24
    for wc in sorted_ws:
        w0 = wc - win_w * 0.5
        w1 = wc + win_w * 0.5
        # Derrame superior, inferior y jambas (revestimiento neutro para sombra nítida)
        place_on_face(bm_ne, w0, w0 + 0.03, -recess, 0.0, z0, z1)
        place_on_face(bm_ne, w1 - 0.03, w1, -recess, 0.0, z0, z1)
        place_on_face(bm_ne, w0, w1, -recess, 0.0, z1 - 0.03, z1)
        # Alféizar saliente discreto en concreto/estuco blanco
        place_on_face(bm_bl, w0 - 0.04, w1 + 0.04, -recess, 0.055, z0 - 0.05, z0 + 0.025)

        # Vidrio oscuro rehundido
        place_on_face(bm_vi, w0 + 0.02, w1 - 0.02, -recess - 0.03, -recess + 0.02, z0 + 0.02, z1 - 0.02)

        # Carpintería metálica reticulada multi-cuadro (bastidor + montantes + travesaños)
        f_in = -recess + 0.015
        f_out = -recess + 0.068
        # Marcos superior e inferior
        place_on_face(bm_cp, w0 + 0.02, w1 - 0.02, f_in, f_out, z0 + 0.02, z0 + 0.075)
        place_on_face(bm_cp, w0 + 0.02, w1 - 0.02, f_in, f_out, z1 - 0.075, z1 - 0.02)
        # Montantes verticales (extremos y eje central más robustos)
        for c in range(cols + 1):
            sc = w0 + 0.02 + (win_w - 0.04) * (c / cols)
            th = 0.052 if c in (0, cols) or (cols % 2 == 0 and c == cols // 2) else 0.030
            place_on_face(bm_cp, sc - th * 0.5, sc + th * 0.5, f_in, f_out, z0 + 0.02, z1 - 0.02)
        # Travesaños horizontales (transom superior robusto al 72% + travesaño intermedio al 36%)
        for frac, th in ((0.36, 0.030), (0.72, 0.048)):
            zr = z0 + h * frac
            place_on_face(bm_cp, w0 + 0.02, w1 - 0.02, f_in, f_out, zr - th * 0.5, zr + th * 0.5)


def add_curved_prow_window_band(pc, part_name, cx, cy, a_start, a_win0, a_win1, a_end,
                                z0, z1, evidence="documented"):
    """Construye el tambor curvo de la zona de ventanas en una proa (izquierda o derecha):
    dos machones curvos laterales con los 2 filetes blancos Streamline + ventanal curvo
    rehundido de 6 columnas x 3 filas en carpintería metálica (photo-1 y photo-2!).
    """
    bm_cr = pc.get(part_name, "estuco_crema", "building", evidence)
    bm_bl = pc.get(part_name, "banda_blanca", "building", evidence)
    bm_ne = pc.get(part_name, "estuco_neutro", "building", evidence)
    bm_cp = pc.get(part_name, "carp_ventana", "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)

    h = z1 - z0
    zc = (z0 + z1) * 0.5
    wall_t = 0.34
    recess = 0.24

    # 1. Dos machones curvos laterales en estuco crema + 2 filetes blancos curvos en relieve
    for pa0, pa1, nseg in ((a_start, a_win0, 6), (a_win1, a_end, 8)):
        if pa1 - pa0 > 0.01:
            add_arc_ribbon(bm_cr, cx, cy, R_PROW - wall_t, R_PROW, pa0, pa1, z0, z1, segs=nseg)
            for frac in (0.33, 0.67):
                zb_l = z0 + h * frac - 0.055
                zt_l = z0 + h * frac + 0.055
                add_arc_ribbon(bm_bl, cx, cy, R_PROW - 0.01, R_PROW + 0.062, pa0, pa1, zb_l, zt_l, segs=nseg)

    # 2. Ventanal curvo segmentado rehundido (6 columnas x 3 filas)
    n_arc = 14
    # Alféizar curvo blanco y derrame superior
    add_arc_ribbon(bm_bl, cx, cy, R_PROW - recess, R_PROW + 0.055, a_win0 - 0.02, a_win1 + 0.02,
                   z0 - 0.05, z0 + 0.025, segs=n_arc)
    add_arc_ribbon(bm_ne, cx, cy, R_PROW - recess, R_PROW, a_win0, a_win1, z1 - 0.03, z1, segs=n_arc)
    # Vidrio oscuro curvo rehundido
    add_arc_ribbon(bm_vi, cx, cy, R_PROW - recess - 0.03, R_PROW - recess + 0.02,
                   a_win0, a_win1, z0 + 0.02, z1 - 0.02, segs=n_arc)

    # Bastidores y travesaños curvos horizontales
    r_f_in = R_PROW - recess + 0.015
    r_f_out = R_PROW - recess + 0.068
    add_arc_ribbon(bm_cp, cx, cy, r_f_in, r_f_out, a_win0, a_win1, z0 + 0.02, z0 + 0.075, segs=n_arc)
    add_arc_ribbon(bm_cp, cx, cy, r_f_in, r_f_out, a_win0, a_win1, z1 - 0.075, z1 - 0.02, segs=n_arc)
    for frac, th in ((0.36, 0.030), (0.72, 0.048)):
        zr = z0 + h * frac
        add_arc_ribbon(bm_cp, cx, cy, r_f_in, r_f_out, a_win0, a_win1, zr - th * 0.5, zr + th * 0.5, segs=n_arc)

    # 7 montantes radiales (6 columnas de vidrio, con divisiones principales cada 2 columnas)
    cols = 6
    r_mid = (r_f_in + r_f_out) * 0.5
    rad_d = r_f_out - r_f_in
    for c in range(cols + 1):
        a = a_win0 + (a_win1 - a_win0) * (c / cols)
        th = 0.054 if c in (0, 2, 4, 6) else 0.030
        px = cx + r_mid * math.cos(a)
        py = cy + r_mid * math.sin(a)
        # Orientado radialmente: sx = radial, sy = tangencial
        add_box(bm_cp, px, py, zc, rad_d, th, h - 0.04, rot_z=a)


def add_sweeping_wing_eave(pc, part_name, side, z0, z1, proj=0.80, evidence="documented"):
    """Construye uno de los dos aleros horizontales volados tipo ala de avión (P2 o P3)
    que corren por toda la calle, barren la proa curva correspondiente y rematan con
    punta redondeada en voladizo junto a la ochava central sin cruzar los balcones.
    side: 'left' o 'right'.
    """
    bm_sf = pc.get(part_name, "soffit_losa", "building", evidence)
    bm_bl = pc.get(part_name, "banda_blanca", "building", evidence)

    r_out = R_PROW + proj
    r_in = R_PROW - 0.25
    fascia_t = 0.075
    n_arc = 22

    # Construir polilínea exterior e interior en orden antihorario (izq -> der)
    outer = []
    inner = []
    smooth_segs = set()

    if side == "left":
        # 1. Tramo recto a lo largo del ala izquierda (-Y) desde X_MIN hasta CL_X
        outer.append((X_MIN, Y_MIN - proj))
        inner.append((X_MIN, Y_MIN + 0.22))
        outer.append((CL_X, Y_MIN - proj))
        inner.append((CL_X, Y_MIN + 0.22))

        # 2. Barrido curvo alrededor de la proa izquierda hasta ángulo de punta volada (-4°)
        a_tip = math.radians(-4.0)
        arc_base = len(outer) - 1
        for i in range(1, n_arc + 1):
            a = A_L_START + (a_tip - A_L_START) * (i / n_arc)
            ca, sa = math.cos(a), math.sin(a)
            outer.append((CL_X + r_out * ca, CL_Y + r_out * sa))
            inner.append((CL_X + r_in * ca,  CL_Y + r_in * sa))
        for k in range(arc_base, arc_base + n_arc):
            smooth_segs.add(k)

        # 3. Retorno aerodinámico suave en arco de cuarto de círculo hacia la ochava central
        # (termina limpio ~0.80 m más allá del pliegue, dejando ~0.60 m libres antes del balcón)
        p_tip = outer[-1]
        p_tip_in = inner[-1]
        # Convertir p_tip a coordenadas locales (u_t, v_t) de la ochava para retorno exacto!
        u_t = (p_tip[0] - PCH_CTR[0]) * SQRT2_2 + (p_tip[1] - PCH_CTR[1]) * SQRT2_2
        v_t = (p_tip[0] - PCH_CTR[0]) * SQRT2_2 - (p_tip[1] - PCH_CTR[1]) * SQRT2_2
        u_end = u_t + min(0.32, max(0.18, v_t * 0.72))
        n_ret = 8
        ret_base = len(outer) - 1
        for k in range(1, n_ret + 1):
            t = k / n_ret
            ang_r = t * math.pi * 0.5
            # Elipse tangente en p_tip que entra suave y perpendicular al muro de la ochava
            u_cur = u_t + (u_end - u_t) * math.sin(ang_r)
            v_cur = max(0.0, v_t * math.cos(ang_r))
            outer.append(chamfer_to_world(u_cur, v_cur))
            p_in_end = chamfer_to_world(u_end, -0.22)
            inner.append((p_tip_in[0] * (1.0 - t) + p_in_end[0] * t,
                          p_tip_in[1] * (1.0 - t) + p_in_end[1] * t))
        for k in range(ret_base, ret_base + n_ret):
            smooth_segs.add(k)

    else:  # side == "right" (simetría especular exacta sobre la diagonal a 45°)
        a_tip = math.radians(-86.0)
        p_tip = (CR_X + r_out * math.cos(a_tip), CR_Y + r_out * math.sin(a_tip))
        p_tip_in = (CR_X + r_in * math.cos(a_tip), CR_Y + r_in * math.sin(a_tip))
        u_t = (p_tip[0] - PCH_CTR[0]) * SQRT2_2 + (p_tip[1] - PCH_CTR[1]) * SQRT2_2
        v_t = (p_tip[0] - PCH_CTR[0]) * SQRT2_2 - (p_tip[1] - PCH_CTR[1]) * SQRT2_2
        u_start = u_t - min(0.32, max(0.18, v_t * 0.72))
        p_in_start = chamfer_to_world(u_start, -0.22)

        # 1. Arranque aerodinámico suave en arco desde el muro de la ochava hasta p_tip
        n_ret = 8
        outer.append(chamfer_to_world(u_start, 0.0))
        inner.append(p_in_start)
        ret_base = 0
        for k in range(1, n_ret + 1):
            t = k / n_ret
            ang_r = (1.0 - t) * math.pi * 0.5
            u_cur = u_t - (u_t - u_start) * math.sin(ang_r)
            v_cur = max(0.0, v_t * math.cos(ang_r))
            outer.append(chamfer_to_world(u_cur, v_cur))
            inner.append((p_in_start[0] * (1.0 - t) + p_tip_in[0] * t,
                          p_in_start[1] * (1.0 - t) + p_tip_in[1] * t))
        for k in range(ret_base, ret_base + n_ret):
            smooth_segs.add(k)

        # 2. Barrido curvo alrededor de la proa derecha desde -86° hasta 0°
        arc_base = len(outer) - 1
        for i in range(1, n_arc + 1):
            a = a_tip + (A_R_END - a_tip) * (i / n_arc)
            ca, sa = math.cos(a), math.sin(a)
            outer.append((CR_X + r_out * ca, CR_Y + r_out * sa))
            inner.append((CR_X + r_in * ca,  CR_Y + r_in * sa))
        for k in range(arc_base, arc_base + n_arc):
            smooth_segs.add(k)

        # 3. Tramo recto a lo largo del ala derecha (+X) hasta Y_MAX
        outer.append((X_MAX + proj, Y_MAX))
        inner.append((X_MAX - 0.22, Y_MAX))

    # Losa principal + intradós sombreado (retranqueada 2 cm respecto a la fascia blanca)
    add_strip_extruded(bm_sf, outer, inner, z0, z1 - 0.025, smooth_outer_segs=smooth_segs)

    # Fascia blanca perimetral nítida (el filo aerodinámico blanco que brilla en photo-1!)
    fascia_inner = []
    for (ox, oy), (ix, iy) in zip(outer, inner):
        dx, dy = ix - ox, iy - oy
        dist = math.hypot(dx, dy)
        if dist > 1e-4:
            f = min(fascia_t / dist, 0.45)
            fascia_inner.append((ox + dx * f, oy + dy * f))
        else:
            fascia_inner.append((ix, iy))
    # Desplazar fascia exterior 1.5 cm hacia afuera para lectura limpia sin Z-fighting
    fascia_outer = []
    for (ox, oy), (ix, iy) in zip(outer, inner):
        dx, dy = ox - ix, oy - iy
        dist = math.hypot(dx, dy)
        if dist > 1e-4:
            fascia_outer.append((ox + dx / dist * 0.018, oy + dy / dist * 0.018))
        else:
            fascia_outer.append((ox, oy))
    add_strip_extruded(bm_bl, fascia_outer, fascia_inner, z0 - 0.008, z1 + 0.012,
                       smooth_outer_segs=smooth_segs)


def add_continuous_p1_marquee(pc, part_name, z0, z1, proj=0.72, evidence="documented"):
    """Marquesina / alero horizontal continuo sobre la planta baja comercial: corre
    sin interrupción desde X_MIN, dobla la curva izquierda, cruza recto sobre el portal
    'Centro Comercial Avianca', dobla la curva derecha y recorre toda el ala derecha.
    """
    bm_sf = pc.get(part_name, "soffit_losa", "building", evidence)
    bm_bl = pc.get(part_name, "banda_blanca", "building", evidence)

    r_out = R_PROW + proj
    # Anclar borde interior bien adentro del plano retranqueado de la ochava (D_WALL = 1.83 > 1.50)
    r_in = R_PROW - 0.75
    n_arc = 14

    outer = [(X_MIN, Y_MIN - proj), (CL_X, Y_MIN - proj)]
    inner = [(X_MIN, Y_MIN + 0.75), (CL_X, Y_MIN + 0.75)]
    smooth_segs = set()

    # Curva izquierda de -90° a -45° (tangente a la ochava)
    b1 = len(outer) - 1
    for i in range(1, n_arc + 1):
        a = -math.pi * 0.5 + (math.pi * 0.25) * (i / n_arc)
        ca, sa = math.cos(a), math.sin(a)
        outer.append((CL_X + r_out * ca, CL_Y + r_out * sa))
        inner.append((CL_X + r_in * ca,  CL_Y + r_in * sa))
    for k in range(b1, b1 + n_arc):
        smooth_segs.add(k)

    # Tramo recto continuo sobre la ochava central hasta -45° de la proa derecha
    outer.append((CR_X + r_out * SQRT2_2, CR_Y - r_out * SQRT2_2))
    inner.append((CR_X + r_in * SQRT2_2,  CR_Y - r_in * SQRT2_2))

    # Curva derecha de -45° a 0°
    b2 = len(outer) - 1
    for i in range(1, n_arc + 1):
        a = -math.pi * 0.25 + (math.pi * 0.25) * (i / n_arc)
        ca, sa = math.cos(a), math.sin(a)
        outer.append((CR_X + r_out * ca, CR_Y + r_out * sa))
        inner.append((CR_X + r_in * ca,  CR_Y + r_in * sa))
    for k in range(b2, b2 + n_arc):
        smooth_segs.add(k)

    # Tramo recto a lo largo del ala derecha hasta Y_MAX
    outer.append((X_MAX + proj, Y_MAX))
    inner.append((X_MAX - 0.75, Y_MAX))

    add_strip_extruded(bm_sf, outer, inner, z0, z1 - 0.025, smooth_outer_segs=smooth_segs)

    # Fascia blanca continua en todo el borde exterior del alero
    fascia_t = 0.08
    f_out, f_in = [], []
    for (ox, oy), (ix, iy) in zip(outer, inner):
        dx, dy = ix - ox, iy - oy
        d = math.hypot(dx, dy)
        if d > 1e-4:
            f_in.append((ox + dx / d * fascia_t, oy + dy / d * fascia_t))
            f_out.append((ox - dx / d * 0.018, oy - dy / d * 0.018))
        else:
            f_in.append((ix, iy))
            f_out.append((ox, oy))
    add_strip_extruded(bm_bl, f_out, f_in, z0 - 0.01, z1 + 0.015, smooth_outer_segs=smooth_segs)


def build_stacked_curved_balcony(pc, part_name, z_slab, w_bal=3.26, d_bal=1.10,
                                 h_parapet=0.76, r_corner=0.35, h_door=2.26,
                                 evidence="documented"):
    """Construye uno de los DOS balcones curvos volados apilados de la ochava central
    (P2 y P3 en photo-1 y photo-2): losa volada con cielorraso sombreado, antepecho
    macizo continuo con esquinas suavemente redondeadas, pasamanos/albardilla blanca,
    piso interior y puerta-ventana francesa rehundida de 8 paneles + montante superior.
    """
    bm_sf = pc.get(part_name, "soffit_losa", "building", evidence)
    bm_ba = pc.get(part_name, "balcon_stucco", "building", evidence)
    bm_bl = pc.get(part_name, "banda_blanca", "building", evidence)
    bm_fl = pc.get(part_name, "techo_concreto", "building", evidence)
    bm_ne = pc.get(part_name, "estuco_neutro", "building", evidence)
    bm_cp = pc.get(part_name, "carp_ventana", "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)

    hw = w_bal * 0.5
    rc = min(r_corner, hw * 0.45, d_bal * 0.48)
    par_t = 0.17
    segs_c = 10

    def rounded_u_curve(half_w, depth, rad, v_back=-0.08):
        """Polilínea en U en coordenadas locales (u, v_out) de izquierda a derecha."""
        pts = [(-half_w, v_back), (-half_w, depth - rad)]
        sm = set()
        # Esquina izquierda redondeada: centro (-half_w + rad, depth - rad), ángulo 180° -> 90°
        c1x, c1y = -half_w + rad, depth - rad
        b1 = len(pts) - 1
        for i in range(1, segs_c + 1):
            a = math.pi - (math.pi * 0.5) * (i / segs_c)
            pts.append((c1x + rad * math.cos(a), c1y + rad * math.sin(a)))
        for k in range(b1, b1 + segs_c):
            sm.add(k)
        # Tramo frontal hasta esquina derecha
        pts.append((half_w - rad, depth))
        c2x, c2y = half_w - rad, depth - rad
        b2 = len(pts) - 1
        for i in range(1, segs_c + 1):
            a = math.pi * 0.5 - (math.pi * 0.5) * (i / segs_c)
            pts.append((c2x + rad * math.cos(a), c2y + rad * math.sin(a)))
        for k in range(b2, b2 + segs_c):
            sm.add(k)
        pts.append((half_w, v_back))
        return pts, sm

    # 1. Losa volada maciza con intradós sombreado retranqueado 2 cm (para que el estuco continuo
    # del antepecho envuelva todo el frente exterior sin corte bitono, igual a photo-1!)
    slab_local, slab_sm = rounded_u_curve(hw - 0.02, d_bal - 0.02, max(0.10, rc - 0.02), v_back=-0.16)
    slab_world = [chamfer_to_world(u, v) for u, v in slab_local]
    hub_slab = chamfer_to_world(0.0, d_bal * 0.35)
    add_star_extruded_poly_xy(bm_sf, slab_world, hub_slab, z_slab, z_slab + 0.19, smooth_edges=slab_sm)

    # Piso interior del balcón (ligeramente remetido dentro del antepecho)
    fl_local, _ = rounded_u_curve(hw - par_t + 0.02, d_bal - par_t + 0.02, max(0.08, rc - par_t + 0.02), v_back=-0.06)
    fl_world = [chamfer_to_world(u, v) for u, v in fl_local]
    add_star_extruded_poly_xy(bm_fl, fl_world, hub_slab, z_slab + 0.17, z_slab + 0.21)

    # 2. Antepecho curvo continuo en U (envuelve desde z_slab hasta z_par1 en un solo paño de estuco!)
    out_loc, sm_u = rounded_u_curve(hw, d_bal, rc, v_back=-0.08)
    in_loc, _ = rounded_u_curve(hw - par_t, d_bal - par_t, max(0.08, rc - par_t), v_back=-0.08)
    out_w = [chamfer_to_world(u, v) for u, v in reversed(out_loc)]
    in_w = [chamfer_to_world(u, v) for u, v in reversed(in_loc)]
    n_p = len(out_loc)
    sm_rev = {n_p - 2 - k for k in sm_u}

    z_par1 = z_slab + 0.19 + h_parapet
    # Envolvente inferior continua del faldón de losa (baja hasta z_slab + 0.015 con intradós limpio)
    add_strip_extruded(bm_ba, out_w, in_w, z_slab + 0.012, z_par1, smooth_outer_segs=sm_rev)

    # 3. Moldura/albardilla blanca doble escalonada coronando el antepecho (fiel a crop1_corner_balconies)
    cop_sub_out, sm_cs = rounded_u_curve(hw + 0.018, d_bal + 0.018, rc + 0.018, v_back=-0.08)
    cop_sub_in, _ = rounded_u_curve(hw - par_t - 0.01, d_bal - par_t - 0.01,
                                    max(0.06, rc - par_t - 0.01), v_back=-0.08)
    add_strip_extruded(bm_bl,
                       [chamfer_to_world(u, v) for u, v in reversed(cop_sub_out)],
                       [chamfer_to_world(u, v) for u, v in reversed(cop_sub_in)],
                       z_par1 - 0.035, z_par1 + 0.01,
                       smooth_outer_segs={len(cop_sub_out) - 2 - k for k in sm_cs})

    cop_out_loc, sm_c = rounded_u_curve(hw + 0.045, d_bal + 0.045, rc + 0.045, v_back=-0.08)
    cop_in_loc, _ = rounded_u_curve(hw - par_t - 0.025, d_bal - par_t - 0.025,
                                    max(0.06, rc - par_t - 0.025), v_back=-0.08)
    cop_out_w = [chamfer_to_world(u, v) for u, v in reversed(cop_out_loc)]
    cop_in_w = [chamfer_to_world(u, v) for u, v in reversed(cop_in_loc)]
    sm_crev = {len(cop_out_loc) - 2 - k for k in sm_c}
    add_strip_extruded(bm_bl, cop_out_w, cop_in_w, z_par1 + 0.01, z_par1 + 0.08, smooth_outer_segs=sm_crev)

    # 4. Puerta-ventana francesa rehundida detrás del balcón (8 columnas x 2 filas + montante superior)
    w_door = w_bal - 0.44
    z_d0 = z_slab + 0.20
    z_d1 = z_d0 + h_door
    z_dc = (z_d0 + z_d1) * 0.5
    recess = 0.28

    # Derrames profundos + dintel de hormigón sobresaliente discreto
    add_chamfer_box(bm_ne, -w_door * 0.5 - 0.03, -recess * 0.5, z_dc, 0.06, recess, h_door)
    add_chamfer_box(bm_ne, +w_door * 0.5 + 0.03, -recess * 0.5, z_dc, 0.06, recess, h_door)
    add_chamfer_box(bm_bl, 0.0, -recess * 0.42, z_d1 + 0.03, w_door + 0.16, recess + 0.08, 0.09)
    # Vidrio oscuro rehundido
    add_chamfer_box(bm_vi, 0.0, -recess, z_dc, w_door, 0.05, h_door)

    # Carpintería blanca multipanel (4 hojas dobles = 8 paneles de ancho + montante superior horizontal)
    v_sash = -recess + 0.045
    z_transom = z_d1 - 0.42
    # Bastidor perimetral + gran travesaño horizontal del montante
    add_chamfer_box(bm_cp, 0.0, v_sash, z_d0 + 0.04, w_door, 0.055, 0.08)
    add_chamfer_box(bm_cp, 0.0, v_sash, z_d1 - 0.035, w_door, 0.055, 0.07)
    add_chamfer_box(bm_cp, 0.0, v_sash, z_transom, w_door, 0.065, 0.075)
    # Travesaños medios de las puertas francesas
    for z_bar in (z_par1 + 0.36, z_par1 + 0.80):
        if z_bar < z_transom - 0.12:
            add_chamfer_box(bm_cp, 0.0, v_sash, z_bar, w_door, 0.045, 0.035)
    # 9 montantes verticales de las 4 hojas (8 columnas de vidrio)
    for c in range(9):
        uc = -w_door * 0.5 + w_door * (c / 8.0)
        th = 0.060 if c in (0, 2, 4, 6, 8) else 0.032
        add_chamfer_box(bm_cp, uc, v_sash, (z_d0 + z_transom) * 0.5, th, 0.055, z_transom - z_d0)
    # 5 montantes del montante superior (4 vidrios apaisados)
    for c in range(5):
        uc = -w_door * 0.5 + w_door * (c / 4.0)
        add_chamfer_box(bm_cp, uc, v_sash, (z_transom + z_d1) * 0.5, 0.042, 0.050, z_d1 - z_transom)


def build_commercial_bay(pc, part_name, face_axis, wall_coord, s_center, w_bay,
                         shutter_mode="closed", evidence="documented"):
    """Vano comercial de planta baja con marco rehundido en estuco (photo-2),
    zócalo oscuro, derrame real, caja de persiana y persiana metálica acanalada
    ('closed', 'half' u 'open').
    """
    bm_bs = pc.get(part_name, "estuco_base", "building", evidence)
    bm_bl = pc.get(part_name, "banda_blanca", "building", evidence)
    bm_sh = pc.get(part_name, "persiana", "building", evidence)
    bm_hi = pc.get(part_name, "hierro_osc", "building", evidence)
    bm_so = pc.get(part_name, "sombra_local", "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)

    def place(bm, s0, s1, out0, out1, zb, zt):
        if s1 - s0 <= 1e-4 or out1 - out0 <= 1e-4 or zt - zb <= 1e-4:
            return
        if face_axis == "-Y":
            add_box_bounds(bm, s0, s1, wall_coord - out1, wall_coord - out0, zb, zt)
        else:
            add_box_bounds(bm, wall_coord + out0, wall_coord + out1, s0, s1, zb, zt)

    s0 = s_center - w_bay * 0.5
    s1 = s_center + w_bay * 0.5
    recess = 0.36
    z0 = Z_WALK
    z1 = Z_P1_OPEN_TOP

    # Recerco perimetral fino blanco-crema visible en photo-2 alrededor de cada vano comercial
    place(bm_bl, s0 - 0.06, s0 + 0.02, -0.02, 0.032, z0, z1 + 0.06)
    place(bm_bl, s1 - 0.02, s1 + 0.06, -0.02, 0.032, z0, z1 + 0.06)
    place(bm_bl, s0 - 0.06, s1 + 0.06, -0.02, 0.032, z1, z1 + 0.065)

    # Derrames laterales y techo del nicho comercial
    place(bm_bs, s0, s0 + 0.05, -recess, 0.0, z0, z1)
    place(bm_bs, s1 - 0.05, s1, -recess, 0.0, z0, z1)
    place(bm_bs, s0, s1, -recess, 0.0, z1 - 0.05, z1)

    # Fondo interior oscuro del local
    place(bm_so, s0 + 0.04, s1 - 0.04, -recess - 0.04, -recess + 0.03, z0, z1 - 0.04)

    # Caja superior enrollable y guías metálicas laterales
    place(bm_hi, s0 + 0.04, s1 - 0.04, -0.24, -0.08, z1 - 0.34, z1 - 0.04)
    place(bm_hi, s0 + 0.04, s0 + 0.10, -0.22, -0.12, z0, z1 - 0.04)
    place(bm_hi, s1 - 0.10, s1 - 0.04, -0.22, -0.12, z0, z1 - 0.04)

    z_sh_top = z1 - 0.34
    if shutter_mode == "closed":
        # Persiana metálica acanalada cerrada con lamas horizontales en relieve
        place(bm_sh, s0 + 0.09, s1 - 0.09, -0.20, -0.15, z0 + 0.03, z_sh_top)
        n_slats = 11
        for k in range(n_slats):
            zs = z0 + 0.14 + k * ((z_sh_top - z0 - 0.24) / n_slats)
            place(bm_hi, s0 + 0.09, s1 - 0.09, -0.155, -0.132, zs, zs + 0.024)
    elif shutter_mode == "half":
        # Persiana a media altura dejando ver el local sombreado abajo
        z_mid = z0 + (z_sh_top - z0) * 0.52
        place(bm_sh, s0 + 0.09, s1 - 0.09, -0.20, -0.15, z_mid, z_sh_top)
        for k in range(5):
            zs = z_mid + 0.10 + k * ((z_sh_top - z_mid - 0.18) / 5.0)
            place(bm_hi, s0 + 0.09, s1 - 0.09, -0.155, -0.132, zs, zs + 0.024)
        # Barra inferior de tiro
        place(bm_hi, s0 + 0.09, s1 - 0.09, -0.20, -0.12, z_mid - 0.04, z_mid + 0.02)
    else:
        # Local comercial abierto con vitrina superior acristalada y marco metálico
        z_tr = z_sh_top - 0.42
        place(bm_vi, s0 + 0.10, s1 - 0.10, -0.24, -0.19, z_tr, z_sh_top)
        place(bm_hi, s0 + 0.09, s1 - 0.09, -0.23, -0.16, z_tr - 0.03, z_tr + 0.03)
        # Umbral metálico en piso
        place(bm_hi, s0 + 0.05, s1 - 0.05, -0.28, -0.02, z0, z0 + 0.04)


def build_mezzanine_transom(pc, part_name, x_center, w_win=2.02, evidence="documented"):
    """Ventanuco horizontal bajo de entrepiso sobre el alero de planta baja del ala izquierda
    (los 3 vanos apaisados con reja reticulada visibles en photo-1 y photo-2!).
    """
    bm_ne = pc.get(part_name, "estuco_neutro", "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)
    bm_hi = pc.get(part_name, "hierro_osc", "building", evidence)

    x0 = x_center - w_win * 0.5
    x1 = x_center + w_win * 0.5
    recess = 0.22
    z0, z1 = Z_MEZZ_BOT, Z_MEZZ_TOP

    # Derrames + vidrio oscuro rehundido
    add_box_bounds(bm_ne, x0, x0 + 0.03, Y_MIN, Y_MIN + recess, z0, z1)
    add_box_bounds(bm_ne, x1 - 0.03, x1, Y_MIN, Y_MIN + recess, z0, z1)
    add_box_bounds(bm_ne, x0, x1, Y_MIN, Y_MIN + recess, z1 - 0.03, z1)
    add_box_bounds(bm_vi, x0 + 0.02, x1 - 0.02, Y_MIN + recess - 0.02, Y_MIN + recess + 0.03, z0, z1 - 0.02)

    # Retícula metálica oscura 6x2
    y_g0, y_g1 = Y_MIN + 0.09, Y_MIN + 0.14
    add_box_bounds(bm_hi, x0 + 0.02, x1 - 0.02, y_g0, y_g1, z0, z0 + 0.04)
    add_box_bounds(bm_hi, x0 + 0.02, x1 - 0.02, y_g0, y_g1, z1 - 0.04, z1)
    add_box_bounds(bm_hi, x0 + 0.02, x1 - 0.02, y_g0, y_g1, (z0 + z1) * 0.5 - 0.018, (z0 + z1) * 0.5 + 0.018)
    for c in range(7):
        xc = x0 + 0.02 + (w_win - 0.04) * (c / 6.0)
        th = 0.036 if c in (0, 3, 6) else 0.022
        add_box_bounds(bm_hi, xc - th * 0.5, xc + th * 0.5, y_g0, y_g1, z0, z1)


# ==============================================================================
# CONSTRUCCIÓN INTEGRAL DEL EDIFICIO SCADTA
# ==============================================================================

def build_edificio_scadta():
    pc = PartCollector()

    # ------------------------------------------------------------------
    # 1. BASAMENTO COMERCIAL P1, PORTAL DE OCHAVA Y ALERO CORRIDO INFERIOR
    # ------------------------------------------------------------------
    p_p1 = "Basamento comercial, persianas y acceso esquinero"
    bm_p1_bs = pc.get(p_p1, "estuco_base", "building", "documented")
    bm_p1_zo = pc.get(p_p1, "zocalo_osc", "building", "documented")
    bm_p1_bl = pc.get(p_p1, "banda_blanca", "building", "documented")
    bm_p1_so = pc.get(p_p1, "sombra_local", "building", "documented")
    bm_p1_hi = pc.get(p_p1, "hierro_osc", "building", "documented")
    bm_p1_sh = pc.get(p_p1, "persiana", "building", "documented")

    # Núcleo interior sólido de planta baja (retranqueado 0.45 m en alas y 1.32 m en el bloque
    # esquinero para abrir el vestíbulo comercial profundo real del portal 'Centro Comercial Avianca'!)
    add_box_bounds(bm_p1_bs, X_MIN, X_INNER, Y_MIN + 0.45, Y_INNER, 0.0, Z_P1_OPEN_TOP)
    add_box_bounds(bm_p1_bs, X_INNER, X_MAX - 0.45, Y_INNER, Y_MAX, 0.0, Z_P1_OPEN_TOP)
    pts_p1c, sm_p1c = corner_block_poly(segs=14, inset=1.32)
    add_star_extruded_poly_xy(bm_p1_bs, pts_p1c, CORNER_HUB, 0.0, Z_P1_OPEN_TOP, smooth_edges=sm_p1c)
    # Friso superior continuo de planta baja (sobre los vanos comerciales hasta el alero)
    add_full_L_layer(bm_p1_bs, Z_P1_OPEN_TOP, Z_MARQ_BOT, inset_street=0.0, inset_rear=0.0, segs=16)

    # Machones de planta baja del ala izquierda (-Y) y sus 5 vanos comerciales (photo-2!)
    left_shops = [
        (-8.60, 2.05, "closed"),
        (-6.10, 1.95, "open"),
        (-3.75, 1.75, "closed"),
        (-1.55, 1.75, "closed"),
        (+0.85, 2.05, "half"),
    ]
    # Machones sólidos entre los 5 vanos del ala izquierda
    cur_x = X_MIN
    for sx, sw, mode in left_shops:
        x0, x1 = sx - sw * 0.5, sx + sw * 0.5
        if x0 - cur_x > 0.02:
            add_box_bounds(bm_p1_bs, cur_x, x0, Y_MIN, Y_MIN + 0.48, 0.0, Z_P1_OPEN_TOP)
            add_box_bounds(bm_p1_zo, cur_x, x0, Y_MIN - 0.015, Y_MIN + 0.04, 0.0, Z_PLINTH)
        build_commercial_bay(pc, p_p1, "-Y", Y_MIN, sx, sw, shutter_mode=mode)
        cur_x = x1
    if CL_X - cur_x > 0.02:
        add_box_bounds(bm_p1_bs, cur_x, CL_X, Y_MIN, Y_MIN + 0.48, 0.0, Z_P1_OPEN_TOP)
        add_box_bounds(bm_p1_zo, cur_x, CL_X, Y_MIN - 0.015, Y_MIN + 0.04, 0.0, Z_PLINTH)

    # Machones de planta baja del ala derecha (+X) y sus 8 vanos comerciales (photo-1!)
    right_shops = [
        (-5.40, 2.05, "open"),
        (-2.65, 2.00, "closed"),
        (+0.10, 2.00, "half"),
        (+2.85, 2.00, "closed"),
        (+5.60, 2.00, "open"),
        (+8.35, 2.00, "closed"),
        (+11.10, 2.00, "half"),
        (+13.85, 1.95, "closed"),
    ]
    cur_y = CR_Y
    for sy, sw, mode in right_shops:
        y0, y1 = sy - sw * 0.5, sy + sw * 0.5
        if y0 - cur_y > 0.02:
            add_box_bounds(bm_p1_bs, X_MAX - 0.48, X_MAX, cur_y, y0, 0.0, Z_P1_OPEN_TOP)
            add_box_bounds(bm_p1_zo, X_MAX - 0.04, X_MAX + 0.015, cur_y, y0, 0.0, Z_PLINTH)
        build_commercial_bay(pc, p_p1, "+X", X_MAX, sy, sw, shutter_mode=mode)
        cur_y = y1
    if Y_MAX - cur_y > 0.02:
        add_box_bounds(bm_p1_bs, X_MAX - 0.48, X_MAX, cur_y, Y_MAX, 0.0, Z_P1_OPEN_TOP)
        add_box_bounds(bm_p1_zo, X_MAX - 0.04, X_MAX + 0.015, cur_y, Y_MAX, 0.0, Z_PLINTH)

    # Tambores curvos de planta baja en ambas proas CON vano comercial curvo rehundido
    # (fiel a photo-1 y photo-2, evitando un tambor ciego demasiado ancho junto al portal!)
    def add_curved_ground_shop(cx, cy, a_s, a_e, shop_a0, shop_a1):
        # Machones curvos laterales en estuco + zócalo oscuro
        add_arc_ribbon(bm_p1_bs, cx, cy, R_PROW - 0.48, R_PROW, a_s, shop_a0, 0.0, Z_P1_OPEN_TOP, segs=6)
        add_arc_ribbon(bm_p1_zo, cx, cy, R_PROW - 0.02, R_PROW + 0.015, a_s, shop_a0, 0.0, Z_PLINTH, segs=6)
        add_arc_ribbon(bm_p1_bs, cx, cy, R_PROW - 0.48, R_PROW, shop_a1, a_e, 0.0, Z_P1_OPEN_TOP, segs=8)
        add_arc_ribbon(bm_p1_zo, cx, cy, R_PROW - 0.02, R_PROW + 0.015, shop_a1, a_e, 0.0, Z_PLINTH, segs=8)
        # Vano comercial curvo rehundido con recerco blanco, vitrina/persiana y caja superior
        add_arc_ribbon(bm_p1_bl, cx, cy, R_PROW - 0.02, R_PROW + 0.032, shop_a0 - 0.02, shop_a1 + 0.02,
                       Z_P1_OPEN_TOP, Z_P1_OPEN_TOP + 0.065, segs=10)
        add_arc_ribbon(bm_p1_so, cx, cy, R_PROW - 0.42, R_PROW - 0.34, shop_a0, shop_a1,
                       Z_WALK, Z_P1_OPEN_TOP, segs=10)
        add_arc_ribbon(bm_p1_hi, cx, cy, R_PROW - 0.26, R_PROW - 0.12, shop_a0, shop_a1,
                       Z_P1_OPEN_TOP - 0.36, Z_P1_OPEN_TOP - 0.04, segs=10)
        # Persiana curva a media altura + marco metálico
        z_sh_t = Z_P1_OPEN_TOP - 0.36
        z_sh_m = Z_WALK + (z_sh_t - Z_WALK) * 0.48
        add_arc_ribbon(bm_p1_sh, cx, cy, R_PROW - 0.22, R_PROW - 0.17, shop_a0 + 0.02, shop_a1 - 0.02,
                       z_sh_m, z_sh_t, segs=10)
        for k in range(5):
            zs = z_sh_m + 0.08 + k * ((z_sh_t - z_sh_m - 0.16) / 5.0)
            add_arc_ribbon(bm_p1_hi, cx, cy, R_PROW - 0.175, R_PROW - 0.15, shop_a0 + 0.02, shop_a1 - 0.02,
                           zs, zs + 0.022, segs=10)

    add_curved_ground_shop(CL_X, CL_Y, A_L_START, A_L_END, math.radians(-82.0), math.radians(-42.0))
    add_curved_ground_shop(CR_X, CR_Y, A_R_START, A_R_END, math.radians(-48.0), math.radians(-8.0))

    # PORTAL TRIPARTITO DE LA OCHAVA CENTRAL ("Centro Comercial Avianca", photo-1/2!)
    w_portal = 4.76
    hw_ch = W_CHAMFER * 0.5
    # Pilares macizos flanqueando el portal en los extremos de la ochava (a paño exacto v_out=0!)
    side_w = hw_ch - w_portal * 0.5
    if side_w > 0.05:
        for sgn in (-1.0, 1.0):
            u_c = sgn * (w_portal * 0.5 + side_w * 0.5)
            add_chamfer_box(bm_p1_bs, u_c, -0.24, Z_P1_OPEN_TOP * 0.5, side_w + 0.04, 0.48, Z_P1_OPEN_TOP)
            add_chamfer_box(bm_p1_zo, u_c, 0.005, Z_PLINTH * 0.5, side_w + 0.04, 0.03, Z_PLINTH)

    # Vestíbulo comercial profundo (1.35 m) con paredes laterales en estuco sombreado, plafón y fondo
    bm_p1_ne = pc.get(p_p1, "estuco_neutro", "building", "documented")
    add_chamfer_box(bm_p1_so, 0.0, -1.25, (Z_WALK + Z_P1_OPEN_TOP) * 0.5, w_portal, 0.16, Z_P1_OPEN_TOP - Z_WALK)
    add_chamfer_box(bm_p1_ne, -w_portal * 0.5 - 0.04, -0.68, (Z_WALK + Z_P1_OPEN_TOP) * 0.5, 0.08, 1.32, Z_P1_OPEN_TOP - Z_WALK)
    add_chamfer_box(bm_p1_ne, +w_portal * 0.5 + 0.04, -0.68, (Z_WALK + Z_P1_OPEN_TOP) * 0.5, 0.08, 1.32, Z_P1_OPEN_TOP - Z_WALK)
    add_chamfer_box(bm_p1_ne, 0.0, -0.68, Z_P1_OPEN_TOP - 0.04, w_portal, 1.32, 0.08)
    # Persiana interior parcial al fondo del zaguán comercial (visible en photo-2)
    add_chamfer_box(bm_p1_sh, -0.45, -1.12, (Z_WALK + 2.45) * 0.5, 1.12, 0.06, 2.30)
    # Umbral de acceso del vestíbulo
    add_chamfer_box(bm_p1_zo, 0.0, -0.58, Z_WALK + 0.025, w_portal, 1.25, 0.05)

    # Dos columnas cilíndricas en el portal tripartito (u = ±1.06 m) con collarín y basa
    for u_col in (-1.06, +1.06):
        cx_c, cy_c = chamfer_to_world(u_col, -0.18)
        add_cyl(bm_p1_bs, cx_c, cy_c, Z_WALK, Z_P1_OPEN_TOP, 0.165, 0.165, segs=18, smooth=True)
        add_cyl(bm_p1_zo, cx_c, cy_c, Z_WALK, Z_PLINTH, 0.185, 0.185, segs=18, smooth=True)
        add_cyl(bm_p1_bl, cx_c, cy_c, Z_P1_OPEN_TOP - 0.10, Z_P1_OPEN_TOP, 0.185, 0.195, segs=18, smooth=True)

    # Dos rejas laterales Art Déco de retícula geométrica (flanqueando el acceso central, photo-2!)
    for sgn in (-1.0, 1.0):
        u_mid = sgn * 1.76
        gr_w = 1.06
        gr_h = Z_P1_OPEN_TOP - Z_WALK
        zc_g = Z_WALK + gr_h * 0.5
        # Marco exterior de reja
        add_chamfer_box(bm_p1_hi, u_mid, -0.14, Z_WALK + 0.04, gr_w, 0.06, 0.08)
        add_chamfer_box(bm_p1_hi, u_mid, -0.14, Z_P1_OPEN_TOP - 0.04, gr_w, 0.06, 0.08)
        for c in range(4):
            uc = u_mid - gr_w * 0.5 + gr_w * (c / 3.0)
            th = 0.048 if c in (0, 3) else 0.030
            add_chamfer_box(bm_p1_hi, uc, -0.14, zc_g, th, 0.05, gr_h)
        for r in range(1, 8):
            zr = Z_WALK + gr_h * (r / 8.0)
            add_chamfer_box(bm_p1_hi, u_mid, -0.14, zr, gr_w, 0.045, 0.028)

    # Sutil listel horizontal arquitectónico en el friso sobre el portal (sin rótulo moderno)
    add_chamfer_box(bm_p1_bl, 0.0, 0.025, Z_P1_OPEN_TOP + 0.04, w_portal + 0.24, 0.06, 0.07)

    # Alero / marquesina horizontal continua de planta baja envolviendo toda la esquina
    add_continuous_p1_marquee(pc, "Alero corrido y bandas horizontales blancas",
                              Z_MARQ_BOT, Z_MARQ_TOP, proj=0.74)

    # ------------------------------------------------------------------
    # 2. SEGUNDA PLANTA P2: ANTEPECHOS, ENTREPISO, VENTANAS Y ALERO VOLADO P2
    # ------------------------------------------------------------------
    p_p2 = "Segunda planta, ventanales segmentados y filetes blancos"
    bm_p2_cr = pc.get(p_p2, "estuco_crema", "building", "documented")
    bm_p2_bl = pc.get(p_p2, "banda_blanca", "building", "documented")

    # Antepecho inferior de P2: zona de los 3 ventanucos de entrepiso en ala izquierda (Z 3.92..4.54)
    # Bloque interior retranqueado en la franja de entrepiso del ala izquierda para perforación real
    add_box_bounds(bm_p2_cr, X_MIN, X_INNER, Y_MIN + 0.28, Y_INNER, Z_MARQ_TOP, Z_MEZZ_TOP + 0.04)
    add_box_bounds(bm_p2_cr, X_INNER, X_MAX, Y_INNER, Y_MAX, Z_MARQ_TOP, Z_MEZZ_TOP + 0.04)
    pts_c0, sm_c0 = corner_block_poly(segs=16, inset=0.0)
    # Machones de antepecho entre los 3 ventanucos de entrepiso del ala izquierda (photo-1/2!)
    mezz_xs = [-6.80, -3.30, +0.35]
    mezz_w = 2.02
    # En bloque esquinero, el tercer ventanuco cae en x = [-0.66 .. +1.36] sobre y = Y_MIN;
    # resolvemos el tramo recto de y = Y_MIN con machones limpios + bloque esquinero retranqueado 0.28 m en Y_MIN!
    pts_cm, sm_cm = corner_block_poly(segs=16, inset=0.28)
    add_star_extruded_poly_xy(bm_p2_cr, pts_cm, CORNER_HUB, Z_MARQ_TOP, Z_MEZZ_TOP + 0.04, smooth_edges=sm_cm)
    # Tambores curvos y ochava a paño en Z_MARQ_TOP..Z_MEZZ_TOP+0.04
    add_arc_ribbon(bm_p2_cr, CL_X, CL_Y, R_PROW - 0.34, R_PROW, A_L_START, A_L_END, Z_MARQ_TOP, Z_MEZZ_TOP + 0.04, segs=16)
    add_arc_ribbon(bm_p2_cr, CR_X, CR_Y, R_PROW - 0.34, R_PROW, A_R_START, A_R_END, Z_MARQ_TOP, Z_MEZZ_TOP + 0.04, segs=16)
    add_chamfer_box(bm_p2_cr, 0.0, -0.17, (Z_MARQ_TOP + Z_MEZZ_TOP + 0.04) * 0.5, W_CHAMFER + 0.06, 0.34, Z_MEZZ_TOP + 0.04 - Z_MARQ_TOP)
    add_box_bounds(bm_p2_cr, X_MAX - 0.34, X_MAX, CR_Y, Y_INNER, Z_MARQ_TOP, Z_MEZZ_TOP + 0.04)

    # Machones del antepecho izquierdo flanqueando los 3 ventanucos de entrepiso
    cx_m = X_MIN
    for mx in mezz_xs:
        m0, m1 = mx - mezz_w * 0.5, mx + mezz_w * 0.5
        if m0 - cx_m > 0.02:
            add_box_bounds(bm_p2_cr, cx_m, m0, Y_MIN, Y_MIN + 0.34, Z_MARQ_TOP, Z_MEZZ_TOP + 0.04)
        build_mezzanine_transom(pc, p_p2, mx, w_win=mezz_w)
        cx_m = m1
    if CL_X - cx_m > 0.02:
        add_box_bounds(bm_p2_cr, cx_m, CL_X, Y_MIN, Y_MIN + 0.34, Z_MARQ_TOP, Z_MEZZ_TOP + 0.04)

    # Franja maciza continua del antepecho P2 (desde encima del entrepiso hasta el alféizar de ventanas P2)
    add_full_L_layer(bm_p2_cr, Z_MEZZ_TOP + 0.04, Z_P2_SILL, inset_street=0.0, inset_rear=0.0, segs=16)

    # Banda de ventanas de P2 (Z_P2_SILL .. Z_P2_WIN_TOP):
    # Núcleo interior retranqueado 0.35 m detrás de todos los vanos
    add_full_L_layer(bm_p2_cr, Z_P2_SILL, Z_P2_WIN_TOP, inset_street=0.36, inset_rear=0.0, segs=14)
    # Ala izquierda: 3 ventanas planas + 2 filetes blancos horizontales por machón
    add_wall_with_windows(pc, p_p2, Z_P2_SILL, Z_P2_WIN_TOP, "-Y", X_MIN, CL_X,
                          LEFT_WIN_XS, LEFT_WIN_W, Y_MIN, add_speed_lines=True, cols=4, rows=3)
    # Ala derecha: 7 ventanas planas + 2 filetes blancos horizontales por machón
    add_wall_with_windows(pc, p_p2, Z_P2_SILL, Z_P2_WIN_TOP, "+X", CR_Y, Y_MAX,
                          RIGHT_WIN_YS, RIGHT_WIN_W, X_MAX, add_speed_lines=True, cols=4, rows=3)
    # Proas curvas gemelas: ventanales curvos segmentados 6x3 + filetes curvos blancos
    add_curved_prow_window_band(pc, p_p2, CL_X, CL_Y, A_L_START, A_L_WIN0, A_L_WIN1, A_L_END,
                                Z_P2_SILL, Z_P2_WIN_TOP)
    add_curved_prow_window_band(pc, p_p2, CR_X, CR_Y, A_R_START, A_R_WIN0, A_R_WIN1, A_R_END,
                                Z_P2_SILL, Z_P2_WIN_TOP)

    # Muro de la ochava central en P2 (a paño exacto v_out = 0.000 flanqueando el balcón inferior!)
    w_bal_door = 3.26 - 0.44
    for sgn in (-1.0, 1.0):
        pier_w = W_CHAMFER * 0.5 - w_bal_door * 0.5
        u_c = sgn * (w_bal_door * 0.5 + pier_w * 0.5)
        add_chamfer_box(bm_p2_cr, u_c, -0.18, (Z_P2_SILL + Z_P2_WIN_TOP) * 0.5,
                        pier_w + 0.04, 0.36, Z_P2_WIN_TOP - Z_P2_SILL)

    # Dintel macizo continuo sobre ventanas P2 bajo el alero P2
    add_full_L_layer(bm_p2_cr, Z_P2_WIN_TOP, Z_EAVE2_BOT, inset_street=0.0, inset_rear=0.0, segs=16)
    # Filete horizontal continuo sutil bajo el alféizar de P2 (línea continua en alas y proas)
    add_box_bounds(bm_p2_bl, X_MIN, CL_X, Y_MIN - 0.03, Y_MIN + 0.01, Z_P2_SILL - 0.045, Z_P2_SILL)
    add_box_bounds(bm_p2_bl, X_MAX - 0.01, X_MAX + 0.03, CR_Y, Y_MAX, Z_P2_SILL - 0.045, Z_P2_SILL)
    add_arc_ribbon(bm_p2_bl, CL_X, CL_Y, R_PROW - 0.01, R_PROW + 0.03, A_L_START, A_L_END, Z_P2_SILL - 0.045, Z_P2_SILL, segs=16)
    add_arc_ribbon(bm_p2_bl, CR_X, CR_Y, R_PROW - 0.01, R_PROW + 0.03, A_R_START, A_R_END, Z_P2_SILL - 0.045, Z_P2_SILL, segs=16)

    # Aleros volados aerodinámicos de P2 (ala izq + proa izq, ala der + proa der; paran ante los balcones!)
    p_band = "Alero corrido y bandas horizontales blancas"
    add_sweeping_wing_eave(pc, p_band, "left",  Z_EAVE2_BOT, Z_EAVE2_TOP, proj=0.80)
    add_sweeping_wing_eave(pc, p_band, "right", Z_EAVE2_BOT, Z_EAVE2_TOP, proj=0.80)

    # ------------------------------------------------------------------
    # 3. TERCERA PLANTA P3: ANTEPECHO, VENTANAS, FILETES BLANCOS Y ALERO SUPERIOR P3
    # ------------------------------------------------------------------
    p_p3 = "Tercera planta, ventanales segmentados y coronamiento"
    bm_p3_cr = pc.get(p_p3, "estuco_crema", "building", "documented")
    bm_p3_bl = pc.get(p_p3, "banda_blanca", "building", "documented")

    # Banda maciza de antepecho de P3 (Z_EAVE2_BOT .. Z_P3_SILL)
    add_full_L_layer(bm_p3_cr, Z_EAVE2_BOT, Z_P3_SILL, inset_street=0.0, inset_rear=0.0, segs=16)

    # Banda de ventanas de P3 (Z_P3_SILL .. Z_P3_WIN_TOP): núcleo interior retranqueado
    add_full_L_layer(bm_p3_cr, Z_P3_SILL, Z_P3_WIN_TOP, inset_street=0.36, inset_rear=0.0, segs=14)
    add_wall_with_windows(pc, p_p3, Z_P3_SILL, Z_P3_WIN_TOP, "-Y", X_MIN, CL_X,
                          LEFT_WIN_XS, LEFT_WIN_W, Y_MIN, add_speed_lines=True, cols=4, rows=3)
    add_wall_with_windows(pc, p_p3, Z_P3_SILL, Z_P3_WIN_TOP, "+X", CR_Y, Y_MAX,
                          RIGHT_WIN_YS, RIGHT_WIN_W, X_MAX, add_speed_lines=True, cols=4, rows=3)
    add_curved_prow_window_band(pc, p_p3, CL_X, CL_Y, A_L_START, A_L_WIN0, A_L_WIN1, A_L_END,
                                Z_P3_SILL, Z_P3_WIN_TOP)
    add_curved_prow_window_band(pc, p_p3, CR_X, CR_Y, A_R_START, A_R_WIN0, A_R_WIN1, A_R_END,
                                Z_P3_SILL, Z_P3_WIN_TOP)

    # Muro de la ochava central en P3 (a paño exacto v_out = 0.000 flanqueando el balcón superior)
    for sgn in (-1.0, 1.0):
        pier_w = W_CHAMFER * 0.5 - w_bal_door * 0.5
        u_c = sgn * (w_bal_door * 0.5 + pier_w * 0.5)
        add_chamfer_box(bm_p3_cr, u_c, -0.18, (Z_P3_SILL + Z_P3_WIN_TOP) * 0.5,
                        pier_w + 0.04, 0.36, Z_P3_WIN_TOP - Z_P3_SILL)

    # Dintel macizo continuo sobre ventanas P3 hasta el alero superior
    add_full_L_layer(bm_p3_cr, Z_P3_WIN_TOP, Z_EAVE3_TOP, inset_street=0.0, inset_rear=0.0, segs=16)
    # Filete horizontal sutil en el alféizar de P3
    add_box_bounds(bm_p3_bl, X_MIN, CL_X, Y_MIN - 0.03, Y_MIN + 0.01, Z_P3_SILL - 0.045, Z_P3_SILL)
    add_box_bounds(bm_p3_bl, X_MAX - 0.01, X_MAX + 0.03, CR_Y, Y_MAX, Z_P3_SILL - 0.045, Z_P3_SILL)
    add_arc_ribbon(bm_p3_bl, CL_X, CL_Y, R_PROW - 0.01, R_PROW + 0.03, A_L_START, A_L_END, Z_P3_SILL - 0.045, Z_P3_SILL, segs=16)
    add_arc_ribbon(bm_p3_bl, CR_X, CR_Y, R_PROW - 0.01, R_PROW + 0.03, A_R_START, A_R_END, Z_P3_SILL - 0.045, Z_P3_SILL, segs=16)

    # Aleros volados superiores de P3 (ligeramente más pronunciados, 0.84 m, photo-1!)
    add_sweeping_wing_eave(pc, p_band, "left",  Z_EAVE3_BOT, Z_EAVE3_TOP, proj=0.84)
    add_sweeping_wing_eave(pc, p_band, "right", Z_EAVE3_BOT, Z_EAVE3_TOP, proj=0.84)

    # ------------------------------------------------------------------
    # 4. DOS BALCONES CURVOS VOLADOS APILADOS DE LA OCHAVA CENTRAL (P2 Y P3)
    # ------------------------------------------------------------------
    p_bal = "Dos balcones curvos volados apilados de esquina"
    # Balcón inferior (P2): antepecho remata alineado al alféizar P2 (Z = 5.56..5.63)
    build_stacked_curved_balcony(pc, p_bal, z_slab=4.62, w_bal=3.26, d_bal=1.10,
                                 h_parapet=0.75, r_corner=0.36, h_door=2.28)
    # Balcón superior (P3): antepecho remata alineado al alféizar P3 (Z = 9.00..9.08)
    build_stacked_curved_balcony(pc, p_bal, z_slab=8.06, w_bal=3.26, d_bal=1.10,
                                 h_parapet=0.75, r_corner=0.36, h_door=2.24)

    # ------------------------------------------------------------------
    # 5. PARAPETO PERIMETRAL REDONDEADO, REMATE ESCALONADO Y AZOTEA LIMPIA
    #    (SIN mirador independiente de azotea — fiel a photo-1 y photo-2!)
    # ------------------------------------------------------------------
    p_par = "Parapeto perimetral curvo y remate escalonado de esquina"
    bm_par_cr = pc.get(p_par, "estuco_crema", "building", "documented")
    bm_par_bl = pc.get(p_par, "banda_blanca", "building", "documented")

    par_t = 0.36
    # Parapeto recto + curvo del ala izquierda (Z_EAVE3_TOP .. Z_PAR_WING_TOP)
    add_box_bounds(bm_par_cr, X_MIN, CL_X, Y_MIN, Y_MIN + par_t, Z_EAVE3_TOP, Z_PAR_WING_TOP)
    add_arc_ribbon(bm_par_cr, CL_X, CL_Y, R_PROW - par_t, R_PROW, A_L_START, A_L_END,
                   Z_EAVE3_TOP, Z_PAR_WING_TOP, segs=18)
    # Albardilla blanca superior del ala izquierda + proa curva izquierda
    add_box_bounds(bm_par_bl, X_MIN - 0.02, CL_X, Y_MIN - 0.03, Y_MIN + par_t + 0.03,
                   Z_PAR_WING_TOP, Z_COP_WING_TOP)
    add_arc_ribbon(bm_par_bl, CL_X, CL_Y, R_PROW - par_t - 0.03, R_PROW + 0.03, A_L_START, A_L_END,
                   Z_PAR_WING_TOP, Z_COP_WING_TOP, segs=18)

    # Parapeto curvo + recto del ala derecha
    add_arc_ribbon(bm_par_cr, CR_X, CR_Y, R_PROW - par_t, R_PROW, A_R_START, A_R_END,
                   Z_EAVE3_TOP, Z_PAR_WING_TOP, segs=18)
    add_box_bounds(bm_par_cr, X_MAX - par_t, X_MAX, CR_Y, Y_MAX, Z_EAVE3_TOP, Z_PAR_WING_TOP)
    # Albardilla blanca superior del ala derecha + proa curva derecha
    add_arc_ribbon(bm_par_bl, CR_X, CR_Y, R_PROW - par_t - 0.03, R_PROW + 0.03, A_R_START, A_R_END,
                   Z_PAR_WING_TOP, Z_COP_WING_TOP, segs=18)
    add_box_bounds(bm_par_bl, X_MAX - par_t - 0.03, X_MAX + 0.03, CR_Y, Y_MAX + 0.02,
                   Z_PAR_WING_TOP, Z_COP_WING_TOP)

    # Remate escalonado central de la ochava (+0.66 m más alto que las alas, photo-1/2!)
    add_chamfer_box(bm_par_cr, 0.0, -par_t * 0.5, (Z_EAVE3_TOP + Z_PAR_CH_TOP) * 0.5,
                    W_CHAMFER + 0.14, par_t, Z_PAR_CH_TOP - Z_EAVE3_TOP)
    add_chamfer_box(bm_par_bl, 0.0, -par_t * 0.5, (Z_PAR_CH_TOP + Z_COP_CH_TOP) * 0.5,
                    W_CHAMFER + 0.20, par_t + 0.06, Z_COP_CH_TOP - Z_PAR_CH_TOP)

    # DOS REMATES CILÍNDRICOS VERTICALES ART DÉCO sobre el coronamiento central (photo-1 y photo-2!)
    for u_fin in (-1.52, +1.52):
        fx, fy = chamfer_to_world(u_fin, 0.08)
        # Fuste cilíndrico adosado al remate central
        add_cyl(bm_par_cr, fx, fy, 12.10, 12.98, 0.135, 0.135, segs=16, smooth=True)
        # Collarín inferior y sombrerete superior blancos
        add_cyl(bm_par_bl, fx, fy, 12.04, 12.12, 0.165, 0.155, segs=16, smooth=True)
        add_cyl(bm_par_bl, fx, fy, 12.96, 13.07, 0.155, 0.170, segs=16, smooth=True)

    # ------------------------------------------------------------------
    # 6. AZOTEA PLANA DE CONCRETO Y MEDIANERAS POSTERIORES NEUTRAS (inferred)
    # ------------------------------------------------------------------
    p_roof = "Azotea plana limpia y medianeras posteriores inferidas"
    bm_rf_t = pc.get(p_roof, "techo_concreto", "building", "inferred")
    bm_rf_n = pc.get(p_roof, "estuco_neutro", "building", "inferred")
    bm_rf_b = pc.get(p_roof, "banda_blanca", "building", "inferred")

    # Losa plana de azotea (concrete PBR, oculta limpia tras los parapetos; CERO mirador!)
    add_full_L_layer(bm_rf_t, Z_EAVE3_TOP - 0.08, Z_ROOF_DECK,
                     inset_street=par_t - 0.02, inset_rear=0.28, segs=14)
    # Juntas sutiles de concreto y brocal perimetral ultra-bajo de escorrentía (totalmente oculto tras parapeto)
    add_box_bounds(bm_rf_t, X_MIN + 0.55, X_INNER - 0.25, Y_INNER - 0.55, Y_INNER - 0.36, Z_ROOF_DECK, Z_ROOF_DECK + 0.08)
    add_box_bounds(bm_rf_t, X_INNER + 0.36, X_INNER + 0.55, Y_INNER - 0.25, Y_MAX - 0.55, Z_ROOF_DECK, Z_ROOF_DECK + 0.08)

    # Parapeto posterior sobrio y bajo (Z = Z_EAVE3_TOP..11.58, SIN solapamientos coplanares en esquinas!)
    z_rpar = 11.58
    z_rcop = 11.66
    rt = 0.30
    sk = 0.014
    # 1. Medianera izquierda extrema (-X): termina en Y_INNER - rt
    add_box_bounds(bm_rf_n, X_MIN + 0.02, X_MIN + rt, Y_MIN + par_t, Y_INNER - rt, Z_EAVE3_TOP, z_rpar)
    add_box_bounds(bm_rf_b, X_MIN - 0.025, X_MIN + rt + 0.02, Y_MIN + par_t, Y_INNER - rt - 0.02, z_rpar, z_rcop)
    # 2. Borde interior trasero del ala izquierda (y = Y_INNER): cubre [X_MIN + 0.02 .. X_INNER - sk]
    add_box_bounds(bm_rf_n, X_MIN + 0.02, X_INNER - sk, Y_INNER - rt, Y_INNER - 0.02, Z_EAVE3_TOP, z_rpar)
    add_box_bounds(bm_rf_b, X_MIN - 0.025, X_INNER - 0.025, Y_INNER - rt - 0.02, Y_INNER + 0.025, z_rpar, z_rcop)
    # 3. Borde interior trasero del ala derecha (x = X_INNER): cubre [Y_INNER - rt .. Y_MAX - rt]
    add_box_bounds(bm_rf_n, X_INNER + 0.02, X_INNER + rt, Y_INNER - rt, Y_MAX - rt, Z_EAVE3_TOP, z_rpar)
    add_box_bounds(bm_rf_b, X_INNER - 0.025, X_INNER + rt + 0.02, Y_INNER - rt - 0.02, Y_MAX - rt - 0.02, z_rpar, z_rcop)
    # 4. Medianera trasera extrema del ala derecha (+Y): cubre [X_INNER + 0.02 .. X_MAX - par_t]
    add_box_bounds(bm_rf_n, X_INNER + 0.02, X_MAX - par_t, Y_MAX - rt, Y_MAX - 0.02, Z_EAVE3_TOP, z_rpar)
    add_box_bounds(bm_rf_b, X_INNER - 0.025, X_MAX - par_t, Y_MAX - rt - 0.02, Y_MAX + 0.025, z_rpar, z_rcop)

    # Paños exteriores monolíticos limpios neutros de medianeras/zaga inferidas (0.0 -> z_rpar, 0 solapes!)
    add_box_bounds(bm_rf_n, X_MIN - sk, X_MIN + 0.02, Y_MIN + par_t, Y_INNER + sk, 0.0, z_rpar)
    add_box_bounds(bm_rf_n, X_MIN - sk, X_MIN + 0.02, Y_MIN + 0.04, Y_MIN + par_t, 0.0, Z_EAVE3_TOP)
    add_box_bounds(bm_rf_n, X_MIN + 0.02, X_INNER - sk, Y_INNER - 0.02, Y_INNER + sk, 0.0, z_rpar)
    add_box_bounds(bm_rf_n, X_INNER - sk, X_INNER + 0.02, Y_INNER - 0.02, Y_MAX + sk, 0.0, z_rpar)
    add_box_bounds(bm_rf_n, X_INNER + 0.02, X_MAX - par_t, Y_MAX - 0.02, Y_MAX + sk, 0.0, z_rpar)
    add_box_bounds(bm_rf_n, X_MAX - par_t, X_MAX - 0.04, Y_MAX - 0.02, Y_MAX + sk, 0.0, Z_EAVE3_TOP)

    # ------------------------------------------------------------------
    # 7. ANDÉN CURVO ESQUINERO, SARDINEL Y CALZADA DE CONTEXTO (role="context")
    # ------------------------------------------------------------------
    p_ctx = "Andén curvo esquinero y entorno urbano"
    bm_an = pc.get(p_ctx, "anden", "context", "documented")
    bm_sa = pc.get(p_ctx, "sardinel", "context", "documented")
    bm_ca = pc.get(p_ctx, "calzada", "context", "documented")

    # Andén urbano paralelo a ambas calles con gran esquina redondeada (Z = 0.00 .. 0.14)
    w_walk = 2.55
    x_w0, x_w1 = X_MIN - 0.50, X_MAX + w_walk
    y_w0, y_w1 = Y_MIN - w_walk, Y_MAX + 0.50
    r_walk = 5.40
    cw_x, cw_y = x_w1 - r_walk, y_w0 + r_walk

    walk_pts = [(x_w0, y_w0), (cw_x, y_w0)]
    walk_sm = set()
    wb = len(walk_pts) - 1
    n_ws = 24
    for i in range(1, n_ws + 1):
        a = -math.pi * 0.5 + (math.pi * 0.5) * (i / n_ws)
        walk_pts.append((cw_x + r_walk * math.cos(a), cw_y + r_walk * math.sin(a)))
    for k in range(wb, wb + n_ws):
        walk_sm.add(k)
    walk_pts.extend([(x_w1, y_w1), (x_w0, y_w1)])
    add_star_extruded_poly_xy(bm_an, walk_pts, (0.0, 0.0), 0.0, Z_WALK, smooth_edges=walk_sm)

    # Sardinel perimetral curvo de concreto/piedra bordeando el andén (Z = 0.00 .. 0.155)
    curb_t = 0.22
    c_out = [(x_w0, y_w0), (cw_x, y_w0)]
    c_in = [(x_w0, y_w0 + curb_t), (cw_x, y_w0 + curb_t)]
    c_sm = set()
    cb = len(c_out) - 1
    for i in range(1, n_ws + 1):
        a = -math.pi * 0.5 + (math.pi * 0.5) * (i / n_ws)
        ca, sa = math.cos(a), math.sin(a)
        c_out.append((cw_x + r_walk * ca, cw_y + r_walk * sa))
        c_in.append((cw_x + (r_walk - curb_t) * ca, cw_y + (r_walk - curb_t) * sa))
    for k in range(cb, cb + n_ws):
        c_sm.add(k)
    c_out.append((x_w1, y_w1))
    c_in.append((x_w1 - curb_t, y_w1))
    add_strip_extruded(bm_sa, c_out, c_in, 0.0, Z_WALK + 0.015, smooth_outer_segs=c_sm)

    # Faja sobria de calzada alrededor de las dos calles documentadas (Z = 0.00 .. 0.03)
    add_box_bounds(bm_ca, x_w0 - 0.60, x_w1 + 2.10, y_w0 - 2.10, y_w1 + 0.60, 0.0, 0.03)

    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB / .BLEND CON PBR CC0
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit(
            "Uso: blender -b --factory-startup --python edificio-scadta.py -- "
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

    pc = build_edificio_scadta()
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
        "mat-estuco_crema":   ("stucco", 0.46),
        "mat-estuco_base":    ("stucco", 0.50),
        "mat-banda_blanca":   ("stucco", 0.30),
        "mat-soffit_losa":    ("concrete", 0.48),
        "mat-balcon_stucco":  ("stucco", 0.54),
        "mat-estuco_neutro":  ("stucco", 0.40),
        "mat-carp_ventana":   ("metal", 0.24),
        "mat-vidrio_osc":     (None, 0.0),
        "mat-sombra_local":   (None, 0.0),
        "mat-persiana":       ("corrugated", 0.68),
        "mat-hierro_osc":     ("metal", 0.34),
        "mat-zocalo_osc":     ("concrete", 0.52),
        "mat-techo_concreto": ("concrete", 0.50),
        "mat-anden":          ("paving", 0.52),
        "mat-sardinel":       ("stone", 0.56),
        "mat-calzada":        ("concrete", 0.44),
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
