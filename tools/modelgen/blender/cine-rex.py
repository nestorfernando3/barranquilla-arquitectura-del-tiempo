"""
Generador Blender (bpy + bmesh) del Teatro Rex (1935, Manuel Carrerá,
Calle 37 × Carrera 45, Barranquilla) para Barranquilla · Arquitectura del tiempo
(nivel L2).

Fuentes fotográficas verificadas (assets/reference-images/cine-rex/):
- photo-1.jpg: Felipe Restrepo Acosta (2020, CC BY-SA 4.0) — vista principal de
  la esquina curva restaurada en estuco crema, bandas coral/terracota y acentos
  turquesa caribeño; pórtico esquinero con columna central cilíndrica, persianas
  enrollables acanaladas y escalinata de granito; ventanal curvo de cuatro vanos
  enmarcado por paneles geométricos perforados blancos; dos pilonos esquineros
  déco con ranuras y relieves coral; coronamiento escalonado con medallón solar
  concéntrico y monograma tridimensional «ReX»; ambos brazos comerciales de dos
  niveles con pilonos verticales turquesa y remates de arco semicircular.
- photo-2.jpg: Jdvillalobos (2007, dominio público) — vista histórica previa a
  la restauración pictórica que confirma la misma fábrica original de 1935
  (vanos, proporciones, pilonos, medallón solar, monograma ReX y brazos laterales;
  sin la cubierta provisional metálica azul retirada en la restauración 2020).
  Nota curatorial: photo-3.jpg en credits.json corresponde a un teatro homónimo
  en Concepción (Chile) y no se mezcla con la fábrica de Barranquilla.

Criterios curatoriales:
- NO se inventa marquesina de cine ni cúpula/tejado de auditorio.
- La zaga y cubierta plana tras los parapetos se cierran de forma neutra y
  contenida bajo la línea de coronamiento (`evidence="inferred"`).

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Brazo izquierdo (fachada larga a la izquierda en photo-1) mirando a Blender -Y
  -> glTF +Z (`frontAxis: "+z"`).
- Brazo derecho (fachada a la derecha en photo-1) mirando a Blender +X -> glTF +X.
- Esquina curva icónica orientada hacia (+X, -Y) en Blender -> (+X, +Z) en glTF,
  coincidiendo exactamente con la cámara 3/4 de la experiencia Three.js.
- Cada objeto de malla lleva exactamente un material, matriz identidad, prefijo
  "cine-rex · " y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python cine-rex.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix

SLUG = "cine-rex"
DISPLAY_NAME = "Teatro Rex"


# ==============================================================================
# PALETA PBR (sRGB -> lineal calibrada para Three.js NeutralToneMapping & Cycles)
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
    "crema":        ("#f0e6ca", 0.85, 0.02),  # estuco crema cálido principal (photo-1)
    "crema_inf":    ("#ded5bc", 0.90, 0.01),  # estuco neutro de medianeras/zaga inferida
    "coral":        ("#d87b52", 0.84, 0.02),  # coral/terracota: parapetos, pilonos, zócalos y base columna
    "turquesa":     ("#8ec0cc", 0.78, 0.03),  # turquesa caribeño claro: paño curvo, aletas, marcos, capitel
    "turquesa_osc": ("#6196a5", 0.74, 0.04),  # turquesa profundo: estrías, acanaladuras y filetes de sombra
    "calado":       ("#f5f3eb", 0.80, 0.02),  # concreto/yeso blanco de paneles perforados, celosías y disco solar
    "carp_blanca":  ("#f0efe7", 0.56, 0.05),  # carpintería clara reticulada de ventanales
    "vidrio_osc":   ("#22303a", 0.16, 0.18),  # vidrio oscuro reflectante y fondos profundos de vanos/calados
    "persiana":     ("#a2a7ab", 0.44, 0.56),  # persianas metálicas enrollables galvanizadas acanaladas
    "metal_osc":    ("#342f2b", 0.40, 0.60),  # bronce/hierro forjado oscuro: monograma ReX y rieles guía
    "rex_foco":     ("#dfd8c4", 0.28, 0.14),  # cara acanalada / bombillas del monograma ReX
    "granito":      ("#9da0a2", 0.62, 0.04),  # escalinata gris de granito de la esquina
    "techo":        ("#9a9488", 0.92, 0.01),  # cubierta plana de concreto tras parapetos (inferida)
    "anden":        ("#b5afa3", 0.92, 0.01),  # andén peatonal esquinero curvo (contexto)
    "calzada":      ("#6b6965", 0.95, 0.01),  # borde vial de contexto
}


# ==============================================================================
# COLECTOR SEMÁNTICO Y PRIMITIVAS BMESH LIMPIAS (0 NORMALES INVERTIDAS / DEGEN)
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
            "crema": "estuco crema",
            "crema_inf": "estuco neutro",
            "coral": "coral terracota",
            "turquesa": "turquesa caribeño",
            "turquesa_osc": "turquesa acento",
            "calado": "calados blancos",
            "carp_blanca": "carpintería clara",
            "vidrio_osc": "vidrio oscuro",
            "persiana": "persianas acanaladas",
            "metal_osc": "herrajes y monograma",
            "rex_foco": "detalle luminoso",
            "granito": "escalinata granito",
            "techo": "cubierta plana",
            "anden": "andén",
            "calzada": "calzada",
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
    """Copia src en dst mapeando vértices por objeto BMVert (regla crítica bmesh)."""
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
    if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
        return
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=(sx, sy, sz), verts=tmp.verts)
    if bevel > 0.0:
        b = min(bevel, sx * 0.24, sy * 0.24, sz * 0.24)
        if b > 5e-4:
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
    if abs(x1 - x0) <= 1e-4 or abs(y1 - y0) <= 1e-4 or abs(z1 - z0) <= 1e-4:
        return
    add_box(bm, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5,
            abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), bevel=bevel)


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=24, smooth=True, phase=0.0):
    if r_top is None:
        r_top = r_bot
    if z1 - z0 <= 1e-4 or max(r_bot, r_top) <= 1e-4:
        return
    tmp = bmesh.new()
    b_ring = [tmp.verts.new((cx + r_bot * math.cos(phase + 2 * math.pi * i / segs),
                             cy + r_bot * math.sin(phase + 2 * math.pi * i / segs), z0))
              for i in range(segs)]
    t_ring = [tmp.verts.new((cx + r_top * math.cos(phase + 2 * math.pi * i / segs),
                             cy + r_top * math.sin(phase + 2 * math.pi * i / segs), z1))
              for i in range(segs)]
    for i in range(segs):
        ni = (i + 1) % segs
        f = tmp.faces.new((b_ring[i], b_ring[ni], t_ring[ni], t_ring[i]))
        f.smooth = smooth
    tmp.faces.new(list(reversed(b_ring))).smooth = False
    tmp.faces.new(t_ring).smooth = False
    _merge_bmesh(bm, tmp)


def add_disc_oriented(bm, cx, cy, cz, r_front, r_back, thickness, normal_ang_z, segs=40, smooth=True):
    """Cilindro horizontal cuyo eje apunta en dirección normal_ang_z en XY (ej. -pi/4)."""
    if thickness <= 1e-4 or max(r_front, r_back) <= 1e-4:
        return
    nx, ny = math.cos(normal_ang_z), math.sin(normal_ang_z)
    tx, ty = -ny, nx  # tangente horizontal a la derecha
    half = thickness * 0.5
    tmp = bmesh.new()
    back_ring, front_ring = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        # En el plano (T, Z): u = r*ca, dz = r*sa
        back_ring.append(tmp.verts.new((
            cx - half * nx + r_back * ca * tx,
            cy - half * ny + r_back * ca * ty,
            cz + r_back * sa,
        )))
        front_ring.append(tmp.verts.new((
            cx + half * nx + r_front * ca * tx,
            cy + half * ny + r_front * ca * ty,
            cz + r_front * sa,
        )))
    for i in range(segs):
        ni = (i + 1) % segs
        f = tmp.faces.new((back_ring[i], back_ring[ni], front_ring[ni], front_ring[i]))
        f.smooth = smooth
    tmp.faces.new(list(reversed(back_ring))).smooth = False
    tmp.faces.new(front_ring).smooth = False
    _merge_bmesh(bm, tmp)


def add_ring_oriented(bm, cx, cy, cz, r_in, r_out, thickness, normal_ang_z,
                      a0=0.0, a1=2.0 * math.pi, segs=40, smooth=True):
    """Anillo o arco anular vertical orientado con normal en dirección normal_ang_z."""
    if thickness <= 1e-4 or r_out - r_in <= 1e-4:
        return
    nx, ny = math.cos(normal_ang_z), math.sin(normal_ang_z)
    tx, ty = -ny, nx
    half = thickness * 0.5
    full = abs((a1 - a0) - 2.0 * math.pi) < 1e-4
    n_pts = segs if full else segs + 1
    tmp = bmesh.new()
    bi, bo, fi, fo = [], [], [], []
    for i in range(n_pts):
        a = a0 + (a1 - a0) * (i / segs)
        ca, sa = math.cos(a), math.sin(a)
        bi.append(tmp.verts.new((cx - half * nx + r_in * ca * tx, cy - half * ny + r_in * ca * ty, cz + r_in * sa)))
        bo.append(tmp.verts.new((cx - half * nx + r_out * ca * tx, cy - half * ny + r_out * ca * ty, cz + r_out * sa)))
        fi.append(tmp.verts.new((cx + half * nx + r_in * ca * tx, cy + half * ny + r_in * ca * ty, cz + r_in * sa)))
        fo.append(tmp.verts.new((cx + half * nx + r_out * ca * tx, cy + half * ny + r_out * ca * ty, cz + r_out * sa)))

    for i in range(segs):
        ni = (i + 1) % segs if full else i + 1
        # Frente (+N)
        tmp.faces.new((fi[i], fo[i], fo[ni], fi[ni])).smooth = False
        # Reverso (-N)
        tmp.faces.new((bi[ni], bo[ni], bo[i], bi[i])).smooth = False
        # Borde exterior
        tmp.faces.new((bo[i], bo[ni], fo[ni], fo[i])).smooth = smooth
        # Borde interior
        tmp.faces.new((bi[ni], bi[i], fi[i], fi[ni])).smooth = smooth

    if not full:
        tmp.faces.new((bi[0], bo[0], fo[0], fi[0])).smooth = False
        tmp.faces.new((bo[-1], bi[-1], fi[-1], fo[-1])).smooth = False
    _merge_bmesh(bm, tmp)


def add_extruded_poly_xy(bm, pts_xy, z0, z1, smooth_indices=None):
    """Extruye un polígono cerrado simple 2D (x, y) de z0 a z1 garantizando CCW."""
    if len(pts_xy) < 3 or z1 - z0 <= 1e-4:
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


def add_arc_ribbon(bm, cx, cy, r_in, r_out, a0, a1, z0, z1, segs=18, smooth=True):
    """Sector anular vertical extruido de z0 a z1 entre ángulos a0 y a1 (a1 > a0)."""
    if z1 - z0 <= 1e-4 or r_out - r_in <= 1e-4 or abs(a1 - a0) <= 1e-5:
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
    _merge_bmesh(bm, tmp)


def add_arc_to_chord_slab(bm, cx, cy, r_out, a0, a1, chord_d, m_xy, n_xy, t_xy, z0, z1, segs=22):
    """Losa horizontal maciza delimitada al frente por un arco circular y atrás por un plano d=chord_d."""
    if z1 - z0 <= 1e-4:
        return
    pts = []
    # Recorrido antihorario: arco exterior de a0 a a1, luego regreso por el plano trasero
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * (i / segs)
        pts.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
    # Extremos proyectados al plano trasero d = chord_d
    # Para los ángulos a1 (derecha) y a0 (izquierda), proyectar u sobre la cuerda
    for a_end in (a1, a0):
        px = cx + r_out * math.cos(a_end)
        py = cy + r_out * math.sin(a_end)
        u_proj = (px - m_xy[0]) * t_xy[0] + (py - m_xy[1]) * t_xy[1]
        bx = m_xy[0] + u_proj * t_xy[0] + chord_d * n_xy[0]
        by = m_xy[1] + u_proj * t_xy[1] + chord_d * n_xy[1]
        pts.append((bx, by))
    smooth_edges = set(range(0, segs))
    add_extruded_poly_xy(bm, pts, z0, z1, smooth_indices=smooth_edges)


def add_rounded_arch_fin(bm, cx, cy, z_bot, z_arch_base, width, depth, arch_r, rot_z=0.0, segs=14):
    """Pilastra-aleta vertical con remate superior de arco semicircular (pilonos brazo derecho)."""
    if z_arch_base > z_bot + 1e-4:
        add_box(bm, cx, cy, (z_bot + z_arch_base) * 0.5, width, depth, z_arch_base - z_bot, rot_z=rot_z)
    # Semicírculo extruido en el plano (local X = width, local Z = altura) con espesor depth en local Y
    tmp = bmesh.new()
    half_d = depth * 0.5
    front_pts = []
    back_pts = []
    r_use = min(arch_r, width * 0.5)
    for i in range(segs + 1):
        a = math.pi * (i / segs)  # 0 (+X) a pi (-X)
        lx = r_use * math.cos(a)
        lz = z_arch_base + r_use * math.sin(a)
        front_pts.append(tmp.verts.new((lx, -half_d, lz)))
        back_pts.append(tmp.verts.new((lx, +half_d, lz)))
    # Caras frontal y posterior (polígono convexo semicircular)
    tmp.faces.new(front_pts).smooth = False
    tmp.faces.new(list(reversed(back_pts))).smooth = False
    # Base inferior
    tmp.faces.new((back_pts[0], front_pts[0], front_pts[-1], back_pts[-1])).smooth = False
    # Lomo curvo superior
    for i in range(segs):
        f = tmp.faces.new((front_pts[i], back_pts[i], back_pts[i + 1], front_pts[i + 1]))
        f.smooth = True
    if abs(rot_z) > 1e-7:
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    bmesh.ops.translate(tmp, vec=(cx, cy, 0.0), verts=tmp.verts)
    _merge_bmesh(bm, tmp)


def add_concave_saddle_fin(bm, cx, cy, z_bot, z_mid_top, z_horn_top, width, depth, rot_z=0.0, segs=12):
    """Aleta vertical Art Déco con corona escotada cóncava en silla de montar (aleta central R1, photo-1/2)."""
    half_w = width * 0.5
    half_d = depth * 0.5
    tmp = bmesh.new()
    # Perfil superior parabólico cóncavo: z(t) = z_mid_top + (z_horn_top - z_mid_top) * t^2, t in [-1, 1]
    # Construir como cadena de columnas cuadrangulares limpias (evita ngones cóncavos!)
    f_bot, f_top, b_bot, b_top = [], [], [], []
    for i in range(segs + 1):
        t = -1.0 + 2.0 * (i / segs)
        lx = t * half_w
        lz = z_mid_top + (z_horn_top - z_mid_top) * (t * t)
        f_bot.append(tmp.verts.new((lx, -half_d, z_bot)))
        f_top.append(tmp.verts.new((lx, -half_d, lz)))
        b_bot.append(tmp.verts.new((lx, +half_d, z_bot)))
        b_top.append(tmp.verts.new((lx, +half_d, lz)))
    for i in range(segs):
        tmp.faces.new((f_bot[i], f_bot[i + 1], f_top[i + 1], f_top[i])).smooth = False
        tmp.faces.new((b_bot[i + 1], b_bot[i], b_top[i], b_top[i + 1])).smooth = False
        tmp.faces.new((f_top[i], f_top[i + 1], b_top[i + 1], b_top[i])).smooth = True
        tmp.faces.new((b_bot[i], b_bot[i + 1], f_bot[i + 1], f_bot[i])).smooth = False
    tmp.faces.new((b_bot[0], f_bot[0], f_top[0], b_top[0])).smooth = False
    tmp.faces.new((f_bot[-1], b_bot[-1], b_top[-1], f_top[-1])).smooth = False
    if abs(rot_z) > 1e-7:
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    bmesh.ops.translate(tmp, vec=(cx, cy, 0.0), verts=tmp.verts)
    _merge_bmesh(bm, tmp)


# ==============================================================================
# UTILIDADES ARQUITECTÓNICAS REUTILIZABLES (VANOS, PERSIANAS, CALADOS, PILONOS)
# ==============================================================================

def make_wall_placer(origin_x, origin_y, face_axis):
    """Devuelve helper place(bm, u, v_out, zc, su, sv, sz, rot_y=0, bevel=0).
    u corre de izquierda a derecha mirando el muro desde afuera; v_out > 0 sale del muro.
    """
    ang_map = {"-Y": 0.0, "+X": math.pi * 0.5, "+Y": math.pi, "-X": -math.pi * 0.5}
    ang = ang_map[face_axis]
    cs, sn = math.cos(ang), math.sin(ang)

    def place(bm, u, v_out, zc, su, sv, sz, rot_y=0.0, bevel=0.0):
        lx, ly = u, -v_out
        wx = origin_x + lx * cs - ly * sn
        wy = origin_y + lx * sn + ly * cs
        add_box(bm, wx, wy, zc, su, sv, sz, rot_z=ang, rot_y=rot_y, bevel=bevel)

    return place, ang


def add_perforated_wall_strip(bm, place, u_start, u_end, z0, z1, openings, wall_depth=0.40):
    """Construye un paño de muro con vanos REALES perforados (pilares + antepecho + dintel).
    openings: lista de tuplas (u_center, w, z_bot, z_top).
    """
    # Ordenar aberturas por u_center
    ops = sorted(openings, key=lambda o: o[0])
    # Vano a vano: pilar a la izquierda, antepecho abajo, dintel arriba
    cursor = u_start
    v_center = -wall_depth * 0.5
    for uc, w, zb, zt in ops:
        ul = uc - w * 0.5
        ur = uc + w * 0.5
        if ul > cursor + 1e-3:
            place(bm, (cursor + ul) * 0.5, v_center, (z0 + z1) * 0.5, ul - cursor, wall_depth, z1 - z0)
        if zb > z0 + 1e-3:
            place(bm, uc, v_center, (z0 + zb) * 0.5, w, wall_depth, zb - z0)
        if zt < z1 - 1e-3:
            place(bm, uc, v_center, (zt + z1) * 0.5, w, wall_depth, z1 - zt)
        cursor = max(cursor, ur)
    if u_end > cursor + 1e-3:
        place(bm, (cursor + u_end) * 0.5, v_center, (z0 + z1) * 0.5, u_end - cursor, wall_depth, z1 - z0)


def build_recessed_window(pc, part_name, place, uc, z_bot, w, h, cols=2, rows=3,
                          recess=0.26, sill_mat="crema", evidence="documented"):
    """Ventana modernista rehundida con vidrio oscuro, retícula clara 3D y alféizar saliente."""
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)
    bm_sa = pc.get(part_name, "carp_blanca", "building", evidence)
    bm_cr = pc.get(part_name, sill_mat, "building", evidence)

    zc = z_bot + h * 0.5
    # Vidrio oscuro al fondo del derrame
    place(bm_vi, uc, -(recess + 0.03), zc, w + 0.04, 0.06, h + 0.04)
    # Bastidor perimetral y parteluces/travesaños claros
    v_sash = -(recess - 0.025)
    place(bm_sa, uc, v_sash, z_bot + 0.028, w, 0.05, 0.052)
    place(bm_sa, uc, v_sash, z_bot + h - 0.028, w, 0.05, 0.052)
    for c in range(cols + 1):
        u_m = uc - w * 0.5 + w * (c / cols)
        tw = 0.048 if c in (0, cols) else 0.030
        place(bm_sa, u_m, v_sash, zc, tw, 0.05, h)
    for r in range(1, rows):
        zr = z_bot + h * (r / rows)
        place(bm_sa, uc, v_sash, zr, w, 0.042, 0.028)
    # Alféizar sutil sobresaliente
    place(bm_cr, uc, -0.02, z_bot - 0.035, w + 0.14, 0.16, 0.07)


def build_corrugated_shutter(pc, part_name, place, uc, z_bot, w, h, recess=0.34,
                             n_slats=22, evidence="documented"):
    """Persiana metálica enrollable 3D acanalada dentro de un vano comercial rehundido."""
    bm_sh = pc.get(part_name, "persiana", "building", evidence)
    bm_dk = pc.get(part_name, "metal_osc", "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)

    zc = z_bot + h * 0.5
    # Fondo oscuro interior detrás de la persiana
    place(bm_vi, uc, -(recess + 0.08), zc, w + 0.04, 0.05, h + 0.04)
    # Hoja principal de persiana metálica galvanizada
    v_sh = -recess
    place(bm_sh, uc, v_sh, zc, w - 0.04, 0.04, h - 0.02)
    # Relieve real 3D de lamas horizontales acanaladas
    step = (h - 0.12) / max(1, n_slats)
    for k in range(n_slats):
        zs = z_bot + 0.07 + (k + 0.5) * step
        place(bm_sh, uc, v_sh + 0.026, zs, w - 0.06, 0.024, step * 0.44)
    # Rieles laterales oscuros y zócalo inferior metálico
    for side in (-1.0, 1.0):
        place(bm_dk, uc + side * (w * 0.5 - 0.025), v_sh + 0.025, zc, 0.05, 0.06, h)
    place(bm_dk, uc, v_sh + 0.03, z_bot + 0.045, w, 0.06, 0.09)
    place(bm_dk, uc, v_sh + 0.04, z_bot + h - 0.06, w, 0.08, 0.12)


def build_perforated_transom_screen(pc, part_name, place, uc, z_bot, w, h, recess=0.22,
                                    evidence="documented"):
    """Panel perforado / celosía blanca de concreto Art Déco sobre vanos comerciales (photo-1)."""
    bm_ca = pc.get(part_name, "calado", "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)

    zc = z_bot + h * 0.5
    # Fondo oscuro profundo detrás de la celosía para contraste nítido
    place(bm_vi, uc, -(recess + 0.07), zc, w + 0.02, 0.05, h + 0.02)
    v_sc = -(recess - 0.05)
    # Marco blanco perimetral
    place(bm_ca, uc, v_sc, z_bot + 0.03, w, 0.08, 0.06)
    place(bm_ca, uc, v_sc, z_bot + h - 0.03, w, 0.08, 0.06)
    place(bm_ca, uc - w * 0.5 + 0.03, v_sc, zc, 0.06, 0.08, h)
    place(bm_ca, uc + w * 0.5 - 0.03, v_sc, zc, 0.06, 0.08, h)
    # Patrón geométrico perforado Art Déco (celdas con diagonales en rombo/equis)
    n_cells = max(3, int(round(w / 0.24)))
    cell_w = (w - 0.10) / n_cells
    inner_h = h - 0.10
    # Travesaño medio horizontal
    place(bm_ca, uc, v_sc, zc, w - 0.08, 0.065, 0.034)
    diag_len = math.hypot(cell_w, inner_h * 0.5) * 0.94
    diag_ang = math.atan2(inner_h * 0.5, cell_w)
    for i in range(n_cells):
        u_cell = uc - (w - 0.10) * 0.5 + (i + 0.5) * cell_w
        if i > 0:
            place(bm_ca, u_cell - cell_w * 0.5, v_sc, zc, 0.034, 0.07, inner_h)
        # Diagonales geométricas en rombo alternado
        for row_s in (-1.0, 1.0):
            zr = zc + row_s * inner_h * 0.25
            sgn = 1.0 if ((i + (0 if row_s < 0 else 1)) % 2 == 0) else -1.0
            place(bm_ca, u_cell, v_sc, zr, diag_len, 0.055, 0.030, rot_y=sgn * diag_ang)


def build_parapet_slit_vent(pc, part_name, place, uc, zc, w=0.72, h=0.14, evidence="documented"):
    """Ranura horizontal de ventilación con recerco blanco en el parapeto coral (photo-1)."""
    bm_ca = pc.get(part_name, "calado", "building", evidence)
    bm_vi = pc.get(part_name, "vidrio_osc", "building", evidence)
    place(bm_ca, uc, 0.025, zc, w + 0.08, 0.06, h + 0.07)
    place(bm_vi, uc, 0.042, zc, w - 0.02, 0.04, h - 0.02)
    # Pequeñas barritas verticales internas (photo-2 revela 4-5 estrías en cada ventanuco)
    for k in range(1, 5):
        uk = uc - (w - 0.02) * 0.5 + (w - 0.02) * (k / 5.0)
        place(bm_ca, uk, 0.048, zc, 0.025, 0.042, h)


def build_chevron_lattice_strip_vertical(bm_calado, bm_shadow, place, uc, z0, z1, width=0.38,
                                         v_face=0.0, evidence="documented"):
    """Panel vertical de celosía/relieve geométrico blanco en zigzag (flancos del ventanal curvo y portal)."""
    h = z1 - z0
    zc = (z0 + z1) * 0.5
    # Fondo rehundido sombreado
    place(bm_shadow, uc, v_face - 0.04, zc, width - 0.04, 0.05, h)
    # Bordes verticales blancos del canal
    for s in (-1.0, 1.0):
        place(bm_calado, uc + s * (width * 0.5 - 0.025), v_face + 0.015, zc, 0.05, 0.09, h)
    # Motivo de espiga / rombos apilados Art Déco
    step_z = 0.24
    n_steps = max(4, int(round(h / step_z)))
    dz = h / n_steps
    inner_w = width - 0.08
    bar_len = math.hypot(inner_w, dz * 0.88) * 0.96
    ang = math.atan2(dz * 0.88, inner_w)
    for k in range(n_steps):
        zk = z0 + (k + 0.5) * dz
        place(bm_calado, uc, v_face + 0.02, zk, bar_len, 0.075, 0.036, rot_y=+ang)
        place(bm_calado, uc, v_face + 0.02, zk, bar_len, 0.075, 0.036, rot_y=-ang)


def build_pylon_coral_ladder_relief(pc, part_name, place_face, uc, z_bot, z_top, width=0.92,
                                    v_base=0.0, n_slots=7, evidence="documented"):
    """Relieve Art Déco icónico de los pilonos esquineros (photo-1/2):
    espina vertical coral + dos travesaños horizontales coral enmarcando 2 columnas de 7 ranuras rehundidas.
    """
    bm_co = pc.get(part_name, "coral", "building", evidence)
    bm_cr = pc.get(part_name, "crema", "building", evidence)
    bm_sh = pc.get(part_name, "metal_osc", "building", evidence)

    h = z_top - z_bot
    zc = (z_bot + z_top) * 0.5
    # Panel base crema que alberga las dos columnas de ranuras
    place_face(bm_cr, uc, v_base + 0.035, zc + 0.05, width, 0.07, h - 0.14)
    # Dos columnas de 7 ranuras horizontales rehundidas (sombra oscura profunda + listones crema nítidos)
    col_w = width * 0.34
    z_grid0 = z_bot + 0.30
    z_grid1 = z_top - 0.28
    step = (z_grid1 - z_grid0) / n_slots
    for side in (-1.0, 1.0):
        u_col = uc + side * (width * 0.29)
        # Fondo de ranura oscuro delgado
        place_face(bm_sh, u_col, v_base + 0.072, (z_grid0 + z_grid1) * 0.5, col_w - 0.02, 0.018, z_grid1 - z_grid0)
        for k in range(n_slots + 1):
            zk = z_grid0 + k * step
            place_face(bm_cr, u_col, v_base + 0.095, zk, col_w + 0.03, 0.055, step * 0.56)
    # Espina vertical central coral (baja por debajo del travesaño inferior como tótem Art Déco!)
    place_face(bm_co, uc, v_base + 0.11, zc - 0.08, 0.16, 0.09, h + 0.16)
    # Travesaños horizontales coral superior e inferior (sobresalen más allá de las ranuras)
    place_face(bm_co, uc, v_base + 0.105, z_grid1 + 0.11, width + 0.10, 0.085, 0.16)
    place_face(bm_co, uc, v_base + 0.105, z_grid0 - 0.11, width + 0.10, 0.085, 0.16)
    # Prolongación superior de la espina coral
    place_face(bm_co, uc, v_base + 0.105, z_top - 0.03, 0.16, 0.085, 0.28)


# ==============================================================================
# CONSTRUCCIÓN COMPLETA DEL TEATRO REX (1935 — MANUEL CARRERÁ)
# ==============================================================================

def build_cine_rex():
    pc = PartCollector()

    # Geometría maestra en planta (Blender XY, Z arriba):
    # - Brazo izquierdo (fachada Calle mirando a -Y -> glTF +Z): X in [-16.80 .. +2.40]
    # - Brazo derecho (fachada Carrera mirando a +X -> glTF +X): Y in [-1.40 .. +12.20]
    # - Chaflán / proa curva esquinera de 45° conectando P_L=(+2.40,-8.40) y P_R=(+9.40,-1.40)
    X_MIN = -16.80
    X_CHAM = 2.40
    X_MAX = 9.40
    Y_MIN = -8.40
    Y_CHAM = -1.40
    Y_MAX = 12.20

    S2 = 1.0 / math.sqrt(2.0)
    # Centro de la cuerda del chaflán: M = (+5.90, -4.90)
    MX = (X_CHAM + X_MAX) * 0.5   # +5.90
    MY = (Y_MIN + Y_CHAM) * 0.5   # -4.90
    NX, NY = S2, -S2              # normal exterior hacia (+X, -Y) -> glTF (+X, +Z)
    TX, TY = S2, S2               # tangente de izquierda a derecha sobre el chaflán
    CHAM_HALF = (X_MAX - X_CHAM) * S2  # 4.94975 m (ancho total chaflán = 9.90 m)
    ROT_CHAM = math.pi * 0.25          # local +X -> T, local -Y -> N
    ANG_NORM = -math.pi * 0.25         # ángulo polar de la normal N

    # Arco curvo convexo entre los dos pilonos esquineros (u in [-3.65, +3.65])
    W_HALF = 3.65
    S_BOW = 1.05
    R_BOW = (W_HALF * W_HALF + S_BOW * S_BOW) / (2.0 * S_BOW)  # 6.86905 m
    ARC_OFF = R_BOW - S_BOW                                     # 5.81905 m detrás de M
    CX_ARC = MX - ARC_OFF * NX
    CY_ARC = MY - ARC_OFF * NY
    A_HALF = math.asin(W_HALF / R_BOW)                          # 0.56087 rad (32.14 deg)
    A0 = ANG_NORM - A_HALF
    A1 = ANG_NORM + A_HALF

    def cham_to_xy(u, d):
        return (MX + u * TX + d * NX, MY + u * TY + d * NY)

    def place_cham(bm, u, d, zc, su, sd, sz, rot_y=0.0, rot_x=0.0, bevel=0.0):
        wx, wy = cham_to_xy(u, d)
        add_box(bm, wx, wy, zc, su, sd, sz, rot_z=ROT_CHAM, rot_x=rot_x, rot_y=rot_y, bevel=bevel)

    # Cotas verticales (en metros sobre Z=0 calzada)
    Z_SIDEWALK = 0.14
    Z_LANDING = 0.58   # cima de los 3 peldaños de granito en la esquina
    Z_LINTEL = 4.90    # base del dintel curvo / cima del pórtico esquinero
    Z_SILL_UP = 5.76   # antepecho del ventanal curvo superior
    Z_HEAD_UP = 8.40   # cornisa sobre el ventanal curvo
    Z_FRIEZE = 8.84    # cima de la cenefa perforada curva
    Z_ATTIC_TOP = 10.28  # altura media del parapeto coral curvo
    Z_ROOF = 8.72      # cubierta plana inferida oculta tras parapetos

    # ------------------------------------------------------------------
    # 1. ESQUINA CURVA, PÓRTICO CON COLUMNA CENTRAL, PERSIANAS Y ESCALINATA
    # ------------------------------------------------------------------
    p_cor = "Esquina curva y pórtico comercial"
    bm_cor_cr = pc.get(p_cor, "crema", "building", "documented")
    bm_cor_co = pc.get(p_cor, "coral", "building", "documented")
    bm_cor_tq = pc.get(p_cor, "turquesa", "building", "documented")
    bm_cor_td = pc.get(p_cor, "turquesa_osc", "building", "documented")
    bm_cor_gr = pc.get(p_cor, "granito", "building", "documented")

    # 3 peldaños rectos de granito gris en el chaflán de esquina (photo-1/2!)
    for step_i in range(3):
        zs0 = Z_SIDEWALK + step_i * ((Z_LANDING - Z_SIDEWALK) / 3.0)
        zs1 = Z_SIDEWALK + (step_i + 1) * ((Z_LANDING - Z_SIDEWALK) / 3.0)
        d_front = 1.18 - step_i * 0.30
        d_back = -0.70
        place_cham(bm_cor_gr, 0.0, (d_front + d_back) * 0.5, (zs0 + zs1) * 0.5,
                   W_HALF * 2.04, d_front - d_back, zs1 - zs0)
    # Plataforma base maciza bajo los peldaños hasta Z = 0.0 (apoyada limpia)
    place_cham(bm_cor_gr, 0.0, 0.24, Z_SIDEWALK * 0.5, W_HALF * 2.04, 1.88, Z_SIDEWALK)

    # Pórtico profundamente rehundido: pared trasera plana en d = -0.58 con 4 persianas acanaladas
    D_SHUTTER = -0.58
    place_cham_sh = lambda bm, u, v_out, zc, su, sv, sz, rot_y=0.0, bevel=0.0: place_cham(
        bm, u, D_SHUTTER + v_out, zc, su, sv, sz, rot_y=rot_y, bevel=bevel
    )
    # Jamba/fondo estructural del pórtico
    place_cham(bm_cor_cr, 0.0, D_SHUTTER - 0.16, (Z_LANDING + Z_LINTEL) * 0.5,
               W_HALF * 2.06, 0.22, Z_LINTEL - Z_LANDING)
    # 4 persianas enrollables metálicas 3D separadas por rieles verticales finos (photo-1!)
    bay_w = (W_HALF * 2.0 - 0.16) / 4.0  # ~1.785 m cada una
    for bi in range(4):
        u_bay = -W_HALF + 0.08 + (bi + 0.5) * bay_w
        build_corrugated_shutter(pc, p_cor, place_cham_sh, u_bay, Z_LANDING,
                                 bay_w - 0.06, Z_LINTEL - Z_LANDING - 0.04,
                                 recess=0.02, n_slats=30)

    # Columna cilíndrica central del pórtico esquinero (photo-1: base coral facetada,
    # fuste crema liso, capitel Art Déco turquesa escalonado)
    col_x, col_y = cham_to_xy(0.0, 0.72)
    # Pedestal/base coral octogonal con molduras escalonadas (Z = 0.58 .. 1.44)
    add_cyl(bm_cor_co, col_x, col_y, Z_LANDING, Z_LANDING + 0.12, 0.34, 0.34, segs=8, smooth=False, phase=math.pi / 8)
    add_cyl(bm_cor_co, col_x, col_y, Z_LANDING + 0.12, Z_LANDING + 0.62, 0.27, 0.27, segs=8, smooth=False, phase=math.pi / 8)
    # Estrías verticales en relieve sobre el pedestal coral
    for k in range(8):
        ak = k * math.pi * 0.25
        rx = col_x + 0.275 * math.cos(ak)
        ry = col_y + 0.275 * math.sin(ak)
        add_box(bm_cor_co, rx, ry, Z_LANDING + 0.37, 0.055, 0.055, 0.48, rot_z=ak)
    add_cyl(bm_cor_co, col_x, col_y, Z_LANDING + 0.62, Z_LANDING + 0.73, 0.32, 0.32, segs=12, smooth=False)
    add_cyl(bm_cor_co, col_x, col_y, Z_LANDING + 0.73, Z_LANDING + 0.84, 0.29, 0.25, segs=16, smooth=True)
    # Fuste cilíndrico crema (Z = 1.42 .. 4.28)
    add_cyl(bm_cor_cr, col_x, col_y, Z_LANDING + 0.84, 4.28, 0.215, 0.205, segs=24, smooth=True)
    # Capitel escalonado Art Déco en turquesa claro + acentos de sombra (Z = 4.28 .. 4.92, photo-1!)
    add_cyl(bm_cor_tq, col_x, col_y, 4.28, 4.38, 0.25, 0.25, segs=24, smooth=True)
    add_cyl(bm_cor_td, col_x, col_y, 4.38, 4.44, 0.28, 0.28, segs=24, smooth=True)
    add_cyl(bm_cor_tq, col_x, col_y, 4.44, 4.58, 0.32, 0.32, segs=24, smooth=True)
    # Bloques/aletas rectangulares escalonadas del capitel Art Déco
    place_cham(bm_cor_tq, 0.0, 0.72, 4.68, 0.74, 0.56, 0.16)
    place_cham(bm_cor_td, 0.0, 0.72, 4.78, 0.82, 0.62, 0.07)
    place_cham(bm_cor_tq, 0.0, 0.72, 4.86, 0.88, 0.66, 0.10)
    # Remate cilíndrico central del capitel sobresaliendo al frente
    add_cyl(bm_cor_tq, col_x, col_y, 4.56, 4.90, 0.24, 0.24, segs=20, smooth=True)

    # Gran dintel/viga curva crema volada sobre el pórtico (genera la sombra arqueada de photo-1!)
    add_arc_to_chord_slab(bm_cor_cr, CX_ARC, CY_ARC, R_BOW + 0.12, A0, A1,
                          D_SHUTTER - 0.12, (MX, MY), (NX, NY), (TX, TY), Z_LINTEL, Z_SILL_UP, segs=24)
    # Filete inferior saliente del dintel curvo + moldura curva de antepecho superior
    add_arc_ribbon(bm_cor_cr, CX_ARC, CY_ARC, R_BOW + 0.02, R_BOW + 0.18, A0, A1,
                   Z_LINTEL - 0.06, Z_LINTEL + 0.12, segs=24)
    add_arc_ribbon(bm_cor_cr, CX_ARC, CY_ARC, R_BOW + 0.02, R_BOW + 0.20, A0, A1,
                   Z_SILL_UP - 0.10, Z_SILL_UP + 0.04, segs=24)

    # ------------------------------------------------------------------
    # 2. VENTANAL CURVO SUPERIOR (4 VANOS EN PAÑO TURQUESA) Y PANELES PERFORADOS
    # ------------------------------------------------------------------
    p_win = "Ventanal curvo y paneles perforados"
    bm_win_tq = pc.get(p_win, "turquesa", "building", "documented")
    bm_win_cr = pc.get(p_win, "crema", "building", "documented")
    bm_win_ca = pc.get(p_win, "calado", "building", "documented")
    bm_win_sa = pc.get(p_win, "carp_blanca", "building", "documented")
    bm_win_vi = pc.get(p_win, "vidrio_osc", "building", "documented")

    # Paño curvo turquesa con 4 vanos REALES perforados (photo-1/2: 2 exteriores menores, 2 centrales mayores)
    # Ángulos relativos a ANG_NORM en radianes (A_HALF = 0.5608 rad):
    # Paneles perforados verticales ocupan bordes [-A_HALF .. -0.495] y [+0.495 .. +A_HALF]
    A_IN0 = ANG_NORM - 0.495
    A_IN1 = ANG_NORM + 0.495
    R_WALL_OUT = R_BOW - 0.04
    R_WALL_IN = R_BOW - 0.34

    # 4 ventanas: (phi_center, half_span_rad, z_bot, z_top, cols, rows)
    cur_windows = [
        (-0.370, 0.072, 6.08, 7.90, 3, 3),  # ventana exterior izquierda
        (-0.145, 0.095, 5.96, 8.12, 3, 4),  # ventana central izquierda
        (+0.145, 0.095, 5.96, 8.12, 3, 4),  # ventana central derecha
        (+0.370, 0.072, 6.08, 7.90, 3, 3),  # ventana exterior derecha
    ]
    # Fondo curvo interior de cierre detrás de los 4 vanos (vidrio oscuro continuo + muro interior)
    add_arc_ribbon(bm_win_vi, CX_ARC, CY_ARC, R_WALL_IN - 0.08, R_WALL_IN + 0.02,
                   A_IN0, A_IN1, Z_SILL_UP, Z_HEAD_UP, segs=22)

    # Construir los pilares curvos entre ventanas en turquesa y el antepecho corrido en crema (photo-1!)
    # En photo-1, las 4 ventanas descansan directamente sobre el friso crema curvo; el azul-turquesa
    # recubre los pilares entre ventanas y la banda superior bajo el arquitrabe.
    Z_BLUE_BOT = 5.96
    add_arc_ribbon(bm_win_cr, CX_ARC, CY_ARC, R_WALL_IN, R_WALL_OUT + 0.02,
                   A_IN0, A_IN1, Z_SILL_UP, Z_BLUE_BOT, segs=22)
    cursor_a = A_IN0
    for phi_c, hspan, zb, zt, cols, rows in cur_windows:
        al = ANG_NORM + phi_c - hspan
        ar = ANG_NORM + phi_c + hspan
        if al > cursor_a + 1e-4:
            add_arc_ribbon(bm_win_tq, CX_ARC, CY_ARC, R_WALL_IN, R_WALL_OUT,
                           cursor_a, al, Z_BLUE_BOT, Z_HEAD_UP, segs=6)
        # Antepecho crema bajo ventanas exteriores (si zb > Z_BLUE_BOT) y dintel turquesa
        if zb > Z_BLUE_BOT + 1e-4:
            add_arc_ribbon(bm_win_cr, CX_ARC, CY_ARC, R_WALL_IN, R_WALL_OUT + 0.01,
                           al, ar, Z_BLUE_BOT, zb, segs=6)
        add_arc_ribbon(bm_win_tq, CX_ARC, CY_ARC, R_WALL_IN, R_WALL_OUT,
                       al, ar, zt, Z_HEAD_UP, segs=6)
        # Carpintería blanca reticulada curva dentro del vano rehundido
        r_sash = R_WALL_IN + 0.05
        add_arc_ribbon(bm_win_sa, CX_ARC, CY_ARC, r_sash - 0.025, r_sash + 0.025, al, ar, zb, zb + 0.05, segs=6)
        add_arc_ribbon(bm_win_sa, CX_ARC, CY_ARC, r_sash - 0.025, r_sash + 0.025, al, ar, zt - 0.05, zt, segs=6)
        for r_i in range(1, rows):
            zr = zb + (zt - zb) * (r_i / rows)
            add_arc_ribbon(bm_win_sa, CX_ARC, CY_ARC, r_sash - 0.02, r_sash + 0.02,
                           al, ar, zr - 0.015, zr + 0.015, segs=6)
        for c_i in range(cols + 1):
            ac = al + (ar - al) * (c_i / cols)
            wx = CX_ARC + r_sash * math.cos(ac)
            wy = CY_ARC + r_sash * math.sin(ac)
            tw = 0.05 if c_i in (0, cols) else 0.028
            add_box(bm_win_sa, wx, wy, (zb + zt) * 0.5, 0.05, tw, zt - zb, rot_z=ac)
        cursor_a = ar
    if A_IN1 > cursor_a + 1e-4:
        add_arc_ribbon(bm_win_tq, CX_ARC, CY_ARC, R_WALL_IN, R_WALL_OUT,
                       cursor_a, A_IN1, Z_BLUE_BOT, Z_HEAD_UP, segs=6)

    # Pilastra central escalonada Art Déco entre las dos ventanas centrales (photo-1/2!)
    add_arc_ribbon(bm_win_tq, CX_ARC, CY_ARC, R_WALL_OUT - 0.02, R_WALL_OUT + 0.09,
                   ANG_NORM - 0.030, ANG_NORM + 0.030, Z_BLUE_BOT, 7.65, segs=4)
    add_arc_ribbon(bm_win_tq, CX_ARC, CY_ARC, R_WALL_OUT - 0.02, R_WALL_OUT + 0.11,
                   ANG_NORM - 0.044, ANG_NORM + 0.044, 7.65, 8.08, segs=4)
    add_arc_ribbon(bm_win_tq, CX_ARC, CY_ARC, R_WALL_OUT - 0.02, R_WALL_OUT + 0.13,
                   ANG_NORM - 0.058, ANG_NORM + 0.058, 8.08, Z_HEAD_UP, segs=4)

    # Moldura curva crema sobre las 4 ventanas (arquitrabe bajo la cenefa perforada)
    add_arc_ribbon(bm_win_cr, CX_ARC, CY_ARC, R_WALL_IN, R_BOW + 0.14,
                   A_IN0 - 0.01, A_IN1 + 0.01, Z_HEAD_UP - 0.02, Z_HEAD_UP + 0.12, segs=22)
    # Losa estructural de cierre interior de P2 en la proa curva
    add_arc_to_chord_slab(bm_win_cr, CX_ARC, CY_ARC, R_WALL_IN - 0.02, A0, A1,
                          D_SHUTTER - 0.25, (MX, MY), (NX, NY), (TX, TY), Z_HEAD_UP, Z_FRIEZE + 0.06, segs=20)

    # PANELES PERFORADOS GEOMÉTRICOS BLANCOS (U invertida enmarcando el ventanal curvo, photo-1/2!)
    # 1) Dos franjas verticales laterales con celosía geométrica en espiga/rombo
    for side in (-1.0, 1.0):
        a_mid_strip = ANG_NORM + side * 0.526
        a_s0 = ANG_NORM + side * 0.494 if side > 0 else ANG_NORM + side * 0.558
        a_s1 = ANG_NORM + side * 0.558 if side > 0 else ANG_NORM + side * 0.494
        # Canal rehundido crema/oscuro detrás del relieve
        add_arc_ribbon(bm_win_cr, CX_ARC, CY_ARC, R_WALL_IN, R_BOW - 0.02,
                       a_s0, a_s1, Z_SILL_UP - 0.04, Z_FRIEZE + 0.04, segs=4)
        # Borde interior crema vertical separando la celosía de la zona azul
        add_arc_ribbon(bm_win_cr, CX_ARC, CY_ARC, R_WALL_OUT, R_BOW + 0.12,
                       ANG_NORM + side * 0.486, ANG_NORM + side * 0.502,
                       Z_SILL_UP - 0.04, Z_HEAD_UP + 0.12, segs=3)
        # Relieve 3D geométrico blanco en zigzag/rombos (13 módulos verticales)
        n_v = 13
        zv0, zv1 = Z_SILL_UP + 0.04, Z_FRIEZE - 0.04
        dz_v = (zv1 - zv0) / n_v
        strip_w = (R_BOW + 0.03) * 0.056
        bar_l = math.hypot(strip_w, dz_v * 0.90) * 0.96
        ang_d = math.atan2(dz_v * 0.90, strip_w)
        # Normal radial en a_mid_strip -> rot_z = a_mid_strip + pi/2 alinea local X a tangente, local -Y afuera
        rot_strip = a_mid_strip + math.pi * 0.5
        sx_c = CX_ARC + (R_BOW + 0.03) * math.cos(a_mid_strip)
        sy_c = CY_ARC + (R_BOW + 0.03) * math.sin(a_mid_strip)
        for k in range(n_v):
            zk = zv0 + (k + 0.5) * dz_v
            add_box(bm_win_ca, sx_c, sy_c, zk, bar_l, 0.075, 0.038, rot_z=rot_strip, rot_y=+ang_d)
            add_box(bm_win_ca, sx_c, sy_c, zk, bar_l, 0.075, 0.038, rot_z=rot_strip, rot_y=-ang_d)
        # Filetes blancos bordeando la franja vertical
        for da in (-0.026, +0.026):
            aa = a_mid_strip + da
            bx = CX_ARC + (R_BOW + 0.04) * math.cos(aa)
            by = CY_ARC + (R_BOW + 0.04) * math.sin(aa)
            add_box(bm_win_ca, bx, by, (zv0 + zv1) * 0.5, 0.045, 0.085, zv1 - zv0, rot_z=aa + math.pi * 0.5)

    # 2) Cenefa curva horizontal superior perforada (Z = 8.52 .. 8.84) a lo largo de toda la curva!
    add_arc_ribbon(bm_win_cr, CX_ARC, CY_ARC, R_BOW - 0.10, R_BOW + 0.01, A0, A1, Z_HEAD_UP + 0.10, Z_FRIEZE + 0.04, segs=22)
    add_arc_ribbon(bm_win_ca, CX_ARC, CY_ARC, R_BOW - 0.02, R_BOW + 0.09, A0, A1, Z_HEAD_UP + 0.11, Z_HEAD_UP + 0.16, segs=22)
    add_arc_ribbon(bm_win_ca, CX_ARC, CY_ARC, R_BOW - 0.02, R_BOW + 0.09, A0, A1, Z_FRIEZE - 0.02, Z_FRIEZE + 0.03, segs=22)
    n_h = 26
    z_fmid = (Z_HEAD_UP + 0.15 + Z_FRIEZE - 0.02) * 0.5
    h_f = (Z_FRIEZE - 0.02) - (Z_HEAD_UP + 0.15)
    da_h = (A1 - A0 - 0.04) / n_h
    seg_w = (R_BOW + 0.05) * da_h
    bar_hl = math.hypot(seg_w, h_f) * 0.96
    ang_h = math.atan2(h_f, seg_w)
    for k in range(n_h):
        ak = (A0 + 0.02) + (k + 0.5) * da_h
        fx = CX_ARC + (R_BOW + 0.05) * math.cos(ak)
        fy = CY_ARC + (R_BOW + 0.05) * math.sin(ak)
        add_box(bm_win_ca, fx, fy, z_fmid, bar_hl, 0.075, 0.036, rot_z=ak + math.pi * 0.5, rot_y=+ang_h)
        add_box(bm_win_ca, fx, fy, z_fmid, bar_hl, 0.075, 0.036, rot_z=ak + math.pi * 0.5, rot_y=-ang_h)

    # ------------------------------------------------------------------
    # 3. CORONAMIENTO CURVO CORAL, FRONTÓN ESCALONADO, MEDALLÓN SOLAR Y MONOGRAMA ReX
    # ------------------------------------------------------------------
    p_crn = "Coronamiento curvo, emblema solar y monograma RX"
    bm_crn_co = pc.get(p_crn, "coral", "building", "documented")
    bm_crn_cr = pc.get(p_crn, "crema", "building", "documented")
    bm_crn_tq = pc.get(p_crn, "turquesa", "building", "documented")
    bm_crn_td = pc.get(p_crn, "turquesa_osc", "building", "documented")
    bm_crn_ca = pc.get(p_crn, "calado", "building", "documented")
    bm_crn_me = pc.get(p_crn, "metal_osc", "building", "documented")
    bm_crn_fo = pc.get(p_crn, "rex_foco", "building", "documented")

    # Parapeto curvo coral/terracota (photo-1: escalonado sutil junto al frontón y a los pilonos)
    # Segmentado limpiamente para reproducir los pequeños resaltos escalonados del borde superior
    add_arc_ribbon(bm_crn_co, CX_ARC, CY_ARC, R_BOW - 0.34, R_BOW + 0.04, A0, A1, Z_FRIEZE + 0.02, 10.18, segs=24)
    # Escalón más alto flanqueando el frontón central ReX (photo-1!)
    for side in (-1.0, 1.0):
        a_lo = ANG_NORM + (0.21 if side > 0 else -0.32)
        a_hi = ANG_NORM + (0.32 if side > 0 else -0.21)
        add_arc_ribbon(bm_crn_co, CX_ARC, CY_ARC, R_BOW - 0.34, R_BOW + 0.04, a_lo, a_hi, 10.16, 10.42, segs=6)
        # Pequeño escalón junto al pilono esquinero
        a_p0 = ANG_NORM + (0.48 if side > 0 else -0.56)
        a_p1 = ANG_NORM + (0.56 if side > 0 else -0.48)
        add_arc_ribbon(bm_crn_co, CX_ARC, CY_ARC, R_BOW - 0.34, R_BOW + 0.04, a_p0, a_p1, 10.16, 10.34, segs=4)

    # Frontón/tableta central escalonada del monograma ReX (proyecta al frente en el centro del arco!)
    # Ancho = 3.24 m, frente en d = +1.30 m, retrocede sólidamente hasta d = +0.55 m
    TAB_W = 3.24
    TAB_DF = 1.30
    TAB_DB = 0.56
    TAB_DC = (TAB_DF + TAB_DB) * 0.5
    TAB_T = TAB_DF - TAB_DB
    Z_TAB0 = 8.42
    Z_TAB_MID = 11.08
    Z_TAB_EAR = 11.60
    # Cuerpo central crema hasta Z_TAB_MID + dos orejas/hombros laterales escalonados hasta Z_TAB_EAR
    place_cham(bm_crn_cr, 0.0, TAB_DC, (Z_TAB0 + Z_TAB_MID) * 0.5, TAB_W, TAB_T, Z_TAB_MID - Z_TAB0)
    for side in (-1.0, 1.0):
        place_cham(bm_crn_cr, side * 1.34, TAB_DC, (Z_TAB_MID + Z_TAB_EAR) * 0.5, 0.56, TAB_T, Z_TAB_EAR - Z_TAB_MID)
    # Borde moldurado perimetral en turquesa claro (photo-1: contornea TODA la silueta escalonada!)
    B_T = 0.13
    B_DF = TAB_DF + 0.025
    # Base inferior turquesa
    place_cham(bm_crn_tq, 0.0, B_DF - 0.10, Z_TAB0 - 0.03, TAB_W + 0.16, 0.28, 0.12)
    # Dos laterales verticales turquesas
    for side in (-1.0, 1.0):
        place_cham(bm_crn_tq, side * (TAB_W * 0.5 + 0.015), B_DF - 0.08, (Z_TAB0 + Z_TAB_EAR) * 0.5,
                   B_T, 0.24, Z_TAB_EAR - Z_TAB0 + 0.08)
        # Cima de la oreja lateral
        place_cham(bm_crn_tq, side * 1.34, B_DF - 0.08, Z_TAB_EAR + 0.03, 0.68, 0.24, 0.12)
        # Bajada interior de la oreja hasta la terraza media
        place_cham(bm_crn_tq, side * 1.03, B_DF - 0.08, (Z_TAB_MID + Z_TAB_EAR) * 0.5,
                   B_T, 0.24, Z_TAB_EAR - Z_TAB_MID + 0.08)
    # Filete horizontal medio bajo el emblema circular
    place_cham(bm_crn_tq, 0.0, B_DF - 0.08, Z_TAB_MID + 0.03, 2.08, 0.24, 0.12)

    # EMBLEMA CIRCULAR CONCÉNTRICO SOLAR (photo-1/2!)
    # Centrado en u = 0, Z = 11.96, d = TAB_DF - 0.12
    Z_SUN = 11.96
    sun_x, sun_y = cham_to_xy(0.0, TAB_DF - 0.14)
    # 1) Cuna / media luna inferior limpia en U abrazando la mitad inferior del medallón (photo-1/2!)
    # Base inferior discreta que ancla la media luna sobre la tableta escalonada (sin aristas salientes)
    place_cham(bm_crn_ca, 0.0, TAB_DF - 0.17, 11.21, 1.46, 0.24, 0.26)
    # Arco inferior de media luna en turquesa (borde exterior) + canal blanco
    add_ring_oriented(bm_crn_tq, sun_x, sun_y, Z_SUN, 0.72, 0.86, 0.32, ANG_NORM,
                      a0=math.pi * 1.00, a1=math.pi * 2.00, segs=28, smooth=True)
    sx_cr, sy_cr = cham_to_xy(0.0, TAB_DF - 0.06)
    add_ring_oriented(bm_crn_ca, sx_cr, sy_cr, Z_SUN, 0.66, 0.76, 0.20, ANG_NORM,
                      a0=math.pi * 1.02, a1=math.pi * 1.98, segs=24, smooth=True)
    # Dos astas / puntas verticales finas en los extremos de la media luna
    for side in (-1.0, 1.0):
        place_cham(bm_crn_tq, side * 0.79, TAB_DF - 0.14, 11.54, 0.12, 0.32, 0.90)
        place_cham(bm_crn_ca, side * 0.70, TAB_DF - 0.12, 11.46, 0.09, 0.24, 0.68)
    # 2) Anillos concéntricos del medallón circular (exterior turquesa -> blanco -> aro -> sol radial!)
    add_disc_oriented(bm_crn_tq, sun_x, sun_y, Z_SUN, 0.68, 0.68, 0.34, ANG_NORM, segs=44, smooth=True)
    sx2, sy2 = cham_to_xy(0.0, TAB_DF + 0.04)
    add_disc_oriented(bm_crn_ca, sx2, sy2, Z_SUN, 0.59, 0.59, 0.12, ANG_NORM, segs=44, smooth=True)
    sx3, sy3 = cham_to_xy(0.0, TAB_DF + 0.09)
    add_ring_oriented(bm_crn_tq, sx3, sy3, Z_SUN, 0.48, 0.55, 0.06, ANG_NORM, segs=40, smooth=True)
    add_disc_oriented(bm_crn_ca, sx3, sy3, Z_SUN, 0.48, 0.48, 0.05, ANG_NORM, segs=40, smooth=True)
    # Semicírculo superior rehundido oscuro con 9 rayos solares blancos esculpidos en relieve (photo-1/2!)
    sx4, sy4 = cham_to_xy(0.0, TAB_DF + 0.115)
    add_ring_oriented(bm_crn_me, sx4, sy4, Z_SUN, 0.30, 0.46, 0.035, ANG_NORM,
                      a0=0.06, a1=math.pi - 0.06, segs=24, smooth=True)
    for k in range(9):
        ar = 0.20 + (math.pi - 0.40) * (k / 8.0)
        u_r = 0.385 * math.cos(ar)
        z_r = Z_SUN + 0.385 * math.sin(ar)
        place_cham(bm_crn_ca, u_r, TAB_DF + 0.145, z_r, 0.165, 0.055, 0.052, rot_y=-ar)
    # Disco solar interior liso sobresaliente
    add_disc_oriented(bm_crn_ca, sx4, sy4, Z_SUN - 0.01, 0.31, 0.31, 0.065, ANG_NORM, segs=32, smooth=True)

    # MONOGRAMA TRIDIMENSIONAL ESCULPIDO «ReX» EN ZIGZAG ART DÉCO (photo-1 & photo-2!)
    # Montado sobre pernos separadores delante de la tableta crema (d = TAB_DF + 0.15)
    Z_REX = 9.88
    D_REX = TAB_DF + 0.16

    def add_rex_stroke(u0, z0, u1, z1, width=0.14, depth=0.145, bulbs=3):
        du = u1 - u0
        dz = z1 - z0
        length = math.hypot(du, dz)
        if length < 1e-4:
            return
        ang = -math.atan2(dz, du)  # rot_y positivo inclina +X hacia -Z
        um, zm = (u0 + u1) * 0.5, Z_REX + (z0 + z1) * 0.5
        # Cuerpo principal de canal metálico oscuro (bronce/hierro)
        place_cham(bm_crn_me, um, D_REX, zm, length + width * 0.52, depth, width, rot_y=ang)
        # Portalámparas/bombillas discretas espaciadas dentro del canal oscuro (exactas a photo-1!)
        n_b = max(1, bulbs)
        for bi in range(n_b):
            t_b = (bi + 0.5) / n_b
            ub = u0 + du * t_b
            zb = Z_REX + z0 + dz * t_b
            bx, by = cham_to_xy(ub, D_REX + depth * 0.46)
            add_disc_oriented(bm_crn_fo, bx, by, zb, 0.036, 0.036, 0.032, ANG_NORM, segs=10, smooth=True)
        # Perno separador trasero hacia la tableta crema (para sombra diagonal real!)
        place_cham(bm_crn_me, um, TAB_DF + 0.055, zm, 0.042, 0.13, 0.042)

    # Trazo fiel del célebre monograma en zigzag continuo «R-e-X» de Manuel Carrerá:
    # 1. Letra R (izquierda)
    add_rex_stroke(-1.22, -0.54, -1.22, +0.54, bulbs=4)   # fuste vertical izquierdo de la R
    add_rex_stroke(-1.22, +0.52, -0.84, +0.52, bulbs=2)   # barra superior de la R
    add_rex_stroke(-0.84, +0.52, -0.70, +0.34, bulbs=1)   # chaflán superior derecho
    add_rex_stroke(-0.70, +0.34, -0.70, +0.16, bulbs=1)   # tramo vertical derecho del ojo de R
    add_rex_stroke(-0.70, +0.16, -0.88, +0.02, bulbs=1)   # chaflán inferior del ojo de R
    add_rex_stroke(-0.88, +0.02, -1.22, +0.02, bulbs=2)   # barra media horizontal de la R
    add_rex_stroke(-0.90, +0.02, -0.48, -0.50, bulbs=3)   # pierna diagonal de R hacia el primer valle
    # 2. Ligadura en zigzag y bucle romboidal/hexagonal abierto Art Déco «e» central
    add_rex_stroke(-0.48, -0.50, -0.02, +0.04, bulbs=3)   # diagonal ascendente al vértice central
    add_rex_stroke(-0.02, +0.04, -0.25, +0.29, bulbs=2)   # faceta inferior-izquierda del rombo «e»
    add_rex_stroke(-0.25, +0.29, -0.02, +0.56, bulbs=2)   # faceta superior-izquierda del rombo «e»
    add_rex_stroke(-0.02, +0.56, +0.21, +0.29, bulbs=2)   # faceta superior-derecha del rombo «e»
    add_rex_stroke(+0.21, +0.29, -0.02, +0.04, bulbs=2)   # faceta inferior-derecha del rombo «e»
    add_rex_stroke(-0.02, +0.04, +0.44, -0.50, bulbs=3)   # diagonal descendente al segundo valle
    # 3. Letra X (derecha) — bombilla única centrada en el cruce de las dos diagonales
    add_rex_stroke(+0.44, -0.50, +1.18, +0.38, bulbs=5)   # diagonal ascendente de la X
    add_rex_stroke(+0.58, +0.42, +1.28, -0.50, bulbs=4)   # diagonal descendente de la X

    # ------------------------------------------------------------------
    # 4. DOS PILONOS ESQUINEROS MONUMENTALES CON RANURAS Y ALETAS TURQUESA
    # ------------------------------------------------------------------
    p_pyl = "Pilonos esquineros déco con ranuras"
    bm_pyl_cr = pc.get(p_pyl, "crema", "building", "documented")
    bm_pyl_co = pc.get(p_pyl, "coral", "building", "documented")
    bm_pyl_tq = pc.get(p_pyl, "turquesa", "building", "documented")
    bm_pyl_td = pc.get(p_pyl, "turquesa_osc", "building", "documented")

    Z_PYL_TOP = 11.34
    # Cada pilono es un volumen pentagonal esbelto que abraza la esquina obtusa de 135°
    # entre el chaflán y su calle lateral, con remate superior escalonado en 3 niveles (photo-1!).
    # --- PILONO IZQUIERDO (unión Brazo Izquierdo -Y con Chaflán) ---
    pL_out_c0 = cham_to_xy(-W_HALF, +0.18)          # borde derecho en chaflán (encuentro curva)
    pL_out_c1 = cham_to_xy(-CHAM_HALF - 0.14, +0.18)  # arista exterior 135°
    pL_out_s1 = (X_CHAM - 1.32, Y_MIN - 0.18)       # borde izquierdo sobre calle -Y
    pL_in_s1 = (X_CHAM - 1.32, Y_MIN + 0.72)        # respaldo interior esbelto calle
    pL_in_c0 = cham_to_xy(-W_HALF, -0.64)           # respaldo interior esbelto chaflán
    poly_pyl_L = [pL_out_s1, pL_out_c1, pL_out_c0, pL_in_c0, pL_in_s1]
    add_extruded_poly_xy(bm_pyl_cr, poly_pyl_L, 0.0, Z_PYL_TOP)
    # Remate escalonado en 3 niveles con gorro turquesa (photo-1: hombros laterales bajos + centro alto!)
    add_extruded_poly_xy(bm_pyl_tq, poly_pyl_L, Z_PYL_TOP, Z_PYL_TOP + 0.14)
    # Escalón central elevado en turquesa sobre el vértice del pilono izquierdo
    pL_cap_c0 = cham_to_xy(-W_HALF - 0.24, +0.16)
    pL_cap_c1 = cham_to_xy(-CHAM_HALF - 0.12, +0.16)
    pL_cap_s1 = (X_CHAM - 1.04, Y_MIN - 0.16)
    pL_cap_in1 = (X_CHAM - 1.04, Y_MIN + 0.56)
    pL_cap_in0 = cham_to_xy(-W_HALF - 0.24, -0.48)
    add_extruded_poly_xy(bm_pyl_tq, [pL_cap_s1, pL_cap_c1, pL_cap_c0, pL_cap_in0, pL_cap_in1],
                         Z_PYL_TOP + 0.14, Z_PYL_TOP + 0.34)
    # Zócalo coral inferior del pilono izquierdo (Z = 0 .. 1.05) + franja vertical coral hacia la curva
    place_cham(bm_pyl_co, -4.34, +0.20, 0.52, 1.42, 0.14, 1.04)
    add_box_bounds(bm_pyl_co, X_CHAM - 1.36, X_CHAM + 0.12, Y_MIN - 0.22, Y_MIN - 0.08, 0.0, 1.04)
    # Franja vertical coral del flanco interior junto al pórtico (photo-1!)
    place_cham(bm_pyl_co, -W_HALF - 0.18, +0.20, 2.75, 0.34, 0.10, 4.90)

    # Relieve coral escalerilla/cruz en AMBAS caras superiores del Pilono Izquierdo (Z = 9.38 .. 11.35)
    build_pylon_coral_ladder_relief(pc, p_pyl, place_cham, -4.35, 9.38, 11.34, width=0.94, v_base=0.18)
    place_pylL_st, _ = make_wall_placer(X_CHAM - 0.66, Y_MIN - 0.18, "-Y")
    build_pylon_coral_ladder_relief(pc, p_pyl, place_pylL_st, 0.0, 9.38, 11.34, width=0.92, v_base=0.0)

    # Gran aleta vertical turquesa (caja estriada con ménsula inferior) en el borde calle del pilono izquierdo!
    place_finL, _ = make_wall_placer(X_CHAM - 1.24, Y_MIN - 0.18, "-Y")
    place_finL(bm_pyl_tq, 0.0, 0.22, 6.95, 0.56, 0.42, 4.48)
    place_finL(bm_pyl_td, 0.0, 0.43, 6.95, 0.08, 0.06, 4.30)  # acanaladura vertical
    place_finL(bm_pyl_tq, 0.0, 0.16, 9.34, 0.38, 0.30, 0.34)  # remate superior escalonado
    place_finL(bm_pyl_td, 0.0, 0.18, 4.62, 0.48, 0.34, 0.18)  # ménsula inferior escalonada
    place_finL(bm_pyl_tq, 0.0, 0.12, 4.44, 0.34, 0.24, 0.18)

    # --- PILONO DERECHO (unión Brazo Derecho +X con Chaflán — espejo exacto!) ---
    pR_out_c0 = cham_to_xy(+W_HALF, +0.18)
    pR_out_c1 = cham_to_xy(+CHAM_HALF + 0.14, +0.18)
    pR_out_s1 = (X_MAX + 0.18, Y_CHAM + 1.32)
    pR_in_s1 = (X_MAX - 0.72, Y_CHAM + 1.32)
    pR_in_c0 = cham_to_xy(+W_HALF, -0.64)
    poly_pyl_R = [pR_out_c0, pR_out_c1, pR_out_s1, pR_in_s1, pR_in_c0]
    add_extruded_poly_xy(bm_pyl_cr, poly_pyl_R, 0.0, Z_PYL_TOP)
    add_extruded_poly_xy(bm_pyl_tq, poly_pyl_R, Z_PYL_TOP, Z_PYL_TOP + 0.14)
    pR_cap_c0 = cham_to_xy(+W_HALF + 0.24, +0.16)
    pR_cap_c1 = cham_to_xy(+CHAM_HALF + 0.12, +0.16)
    pR_cap_s1 = (X_MAX + 0.16, Y_CHAM + 1.04)
    pR_cap_in1 = (X_MAX - 0.56, Y_CHAM + 1.04)
    pR_cap_in0 = cham_to_xy(+W_HALF + 0.24, -0.48)
    add_extruded_poly_xy(bm_pyl_tq, [pR_cap_c0, pR_cap_c1, pR_cap_s1, pR_cap_in1, pR_cap_in0],
                         Z_PYL_TOP + 0.14, Z_PYL_TOP + 0.34)
    place_cham(bm_pyl_co, +4.34, +0.20, 0.52, 1.42, 0.14, 1.04)
    add_box_bounds(bm_pyl_co, X_MAX + 0.08, X_MAX + 0.22, Y_CHAM - 0.12, Y_CHAM + 1.36, 0.0, 1.04)
    place_cham(bm_pyl_co, +W_HALF + 0.18, +0.20, 2.75, 0.34, 0.10, 4.90)

    # Relieve coral escalerilla/cruz en AMBAS caras superiores del Pilono Derecho
    build_pylon_coral_ladder_relief(pc, p_pyl, place_cham, +4.35, 9.38, 11.34, width=0.94, v_base=0.18)
    place_pylR_st, _ = make_wall_placer(X_MAX + 0.18, Y_CHAM + 0.66, "+X")
    build_pylon_coral_ladder_relief(pc, p_pyl, place_pylR_st, 0.0, 9.38, 11.34, width=0.92, v_base=0.0)

    # Gran aleta vertical turquesa en el borde calle del pilono derecho!
    place_finR, _ = make_wall_placer(X_MAX + 0.18, Y_CHAM + 1.24, "+X")
    place_finR(bm_pyl_tq, 0.0, 0.22, 6.95, 0.56, 0.42, 4.48)
    place_finR(bm_pyl_td, 0.0, 0.43, 6.95, 0.08, 0.06, 4.30)
    place_finR(bm_pyl_tq, 0.0, 0.16, 9.34, 0.38, 0.30, 0.34)
    place_finR(bm_pyl_td, 0.0, 0.18, 4.62, 0.48, 0.34, 0.18)
    place_finR(bm_pyl_tq, 0.0, 0.12, 4.44, 0.34, 0.24, 0.18)

    # ------------------------------------------------------------------
    # 5. BRAZO DERECHO (+X, photo-1/2 derecha): FACHADA, VANOS, PILONOS ARQUEADOS Y LOCALES
    # ------------------------------------------------------------------
    # Sistema local de pared +X: origen en (X_MAX, Y_CHAM + 1.32), u avanza hacia +Y de 0.0 a 12.28 m
    Y_R0 = Y_CHAM + 1.32   # -0.08 m
    R_LEN = Y_MAX - Y_R0   # 12.28 m
    place_R, ang_R = make_wall_placer(X_MAX, Y_R0, "+X")

    p_r_up = "Brazo derecho · fachada y vanos"
    bm_ru_cr = pc.get(p_r_up, "crema", "building", "documented")
    bm_ru_co = pc.get(p_r_up, "coral", "building", "documented")
    bm_ru_tq = pc.get(p_r_up, "turquesa", "building", "documented")
    bm_ru_td = pc.get(p_r_up, "turquesa_osc", "building", "documented")
    bm_ru_vi = pc.get(p_r_up, "vidrio_osc", "building", "documented")

    p_r_lo = "Brazo derecho · locales, persianas y calados"
    bm_rl_cr = pc.get(p_r_lo, "crema", "building", "documented")
    bm_rl_co = pc.get(p_r_lo, "coral", "building", "documented")
    bm_rl_vi = pc.get(p_r_lo, "vidrio_osc", "building", "documented")

    # Planta alta brazo derecho (Z = 4.95 .. 8.46): 6 ventanas en R1 + 2 ventanas en R2 (photo-1/2!)
    r_upper_wins = [
        (0.75, 0.70, 5.55, 7.65, 2, 3),  # junto al pilono esquinero
        (2.15, 0.78, 5.55, 7.65, 2, 3),  # par izquierdo 1
        (3.15, 0.78, 5.55, 7.65, 2, 3),  # par izquierdo 2
        (5.15, 0.78, 5.55, 7.65, 2, 3),  # par derecho 1
        (6.15, 0.78, 5.55, 7.65, 2, 3),  # par derecho 2
        (7.42, 0.72, 5.55, 7.65, 2, 3),  # junto al pilono arqueado #1
        (9.58, 0.74, 5.75, 7.55, 2, 3),  # sección R2 izquierda
        (10.82, 0.74, 5.75, 7.55, 2, 3),  # sección R2 derecha
    ]
    add_perforated_wall_strip(
        bm_ru_cr, place_R, 0.0, R_LEN, 4.95, 8.46,
        [(u, w, zb, zt) for u, w, zb, zt, _, _ in r_upper_wins], wall_depth=0.40
    )
    for uc, w, zb, zt, cols, rows in r_upper_wins:
        sill_m = "turquesa" if uc > 8.6 else "crema"
        build_recessed_window(pc, p_r_up, place_R, uc, zb, w, zt - zb, cols=cols, rows=rows, sill_mat=sill_m)

    # Recerco rectangular azul-turquesa y líneas horizontales streamline en Sección R2 (photo-1!)
    place_R(bm_ru_tq, 10.20, 0.055, 7.76, 2.58, 0.12, 0.42)   # dintel azul R2
    place_R(bm_ru_tq, 10.20, 0.055, 5.54, 2.58, 0.12, 0.42)   # antepecho azul R2
    place_R(bm_ru_tq, 9.04, 0.055, 6.65, 0.28, 0.12, 2.24)    # jamba izq azul R2
    place_R(bm_ru_tq, 10.20, 0.055, 6.65, 0.50, 0.12, 2.24)   # parteluz central azul R2
    place_R(bm_ru_tq, 11.36, 0.055, 6.65, 0.28, 0.12, 2.24)   # jamba der azul R2
    # Dos finas molduras streamline horizontales bajo el recerco azul R2
    place_R(bm_ru_td, 10.20, 0.06, 5.26, 2.66, 0.11, 0.055)
    place_R(bm_ru_td, 10.20, 0.06, 5.14, 2.66, 0.11, 0.055)

    # Cornisa corrida crema entre planta alta y parapeto coral + imposta sutil entre pisos + franja coral
    place_R(bm_ru_cr, R_LEN * 0.5, 0.05, 4.92, R_LEN, 0.12, 0.10)
    place_R(bm_ru_cr, R_LEN * 0.5, 0.06, 8.42, R_LEN, 0.16, 0.12)
    place_R(bm_ru_co, R_LEN * 0.5, -0.18, 9.15, R_LEN, 0.38, 1.38)
    # Pequeños ventanucos rehundidos bajo el parapeto coral (junto al pilono y en R2, photo-1/2!)
    place_R(bm_ru_vi, 0.72, 0.02, 8.22, 0.66, 0.05, 0.34)
    place_R(bm_ru_vi, 10.20, 0.02, 8.20, 0.58, 0.05, 0.30)
    # Ranuras horizontales de ventilación con marco blanco en el parapeto coral R1
    for u_v in (0.72, 2.65, 5.65, 7.35):
        build_parapet_slit_vent(pc, p_r_up, place_R, u_v, 9.28, w=0.76, h=0.12)
    # Almenas escalonadas Art Déco en la cima del parapeto coral de R2 (photo-1/2!)
    for u_m, h_m in [(9.58, 0.24), (10.20, 0.36), (10.82, 0.24)]:
        place_R(bm_ru_co, u_m, -0.18, 9.84 + h_m * 0.5, 0.38, 0.38, h_m)

    # Aleta central turquesa con corona cóncava en silla de montar en medio de R1 (photo-1/2!)
    U_FIN_R1 = 4.15
    add_concave_saddle_fin(bm_ru_tq, X_MAX + 0.11, Y_R0 + U_FIN_R1,
                           z_bot=6.38, z_mid_top=10.12, z_horn_top=10.48,
                           width=0.80, depth=0.24, rot_z=ang_R, segs=12)
    place_R(bm_ru_tq, U_FIN_R1, 0.08, 6.24, 0.56, 0.18, 0.32)

    # Dos altos PILONOS DE ARCO SEMICIRCULAR acanalados (entre R1/R2 y extremo derecho, photo-1/2!)
    for u_ap in (8.36, R_LEN - 0.32):
        # Fuste inferior crema + acento vertical coral
        place_R(bm_ru_cr, u_ap, 0.08, 4.92, 0.62, 0.22, 9.84)
        place_R(bm_ru_co, u_ap - 0.16, 0.18, 2.48, 0.16, 0.08, 4.96)
        # Coronamiento superior con arco semicircular saliente (Z = 6.60 .. 10.72)
        wx_p = X_MAX + 0.12
        wy_p = Y_R0 + u_ap
        add_rounded_arch_fin(bm_ru_tq, wx_p, wy_p, 6.60, 10.38, 0.64, 0.26, 0.32, rot_z=ang_R, segs=16)
        # Estrías verticales internas del pilono arqueado
        for s_g in (-0.14, 0.0, +0.14):
            place_R(bm_ru_cr, u_ap + s_g, 0.23, 8.48, 0.06, 0.06, 3.55)
            place_R(bm_ru_td, u_ap + s_g * 0.5, 0.22, 8.48, 0.03, 0.04, 3.45)

    # Planta baja brazo derecho (Z = 0.0 .. 4.95): 6 vanos comerciales rehundidos + celosías blancas!
    # Aberturas de persianas y celosías superiores separadas por dintel intermedio
    r_shop_bays = [
        (0.75, 0.88, False),  # estrecho junto a esquina (montante de vidrio)
        (2.65, 2.02, True),   # local amplio 1 con celosía blanca
        (5.45, 2.02, True),   # local amplio 2 con celosía blanca
        (7.42, 0.82, True),   # local estrecho con celosía blanca
        (9.58, 1.04, True),   # local R2 izquierda con celosía blanca
        (10.88, 1.04, True),  # local R2 derecha con celosía blanca
    ]
    r_lower_ops = []
    for uc, w, _ in r_shop_bays:
        r_lower_ops.append((uc, w, 0.14, 3.56))
    # Muro de planta baja hasta Z = 3.76 (perforado para las 6 persianas)
    add_perforated_wall_strip(bm_rl_cr, place_R, 0.0, R_LEN, 0.0, 3.76, r_lower_ops, wall_depth=0.44)
    # Franja de calados superiores (Z = 3.76 .. 4.95)
    r_transom_ops = [
        (0.75, 0.88, 3.84, 4.46),
        (2.65, 2.02, 3.84, 4.46),
        (5.45, 2.02, 3.84, 4.46),
        (7.42, 0.82, 3.84, 4.46),
        (10.22, 2.38, 3.84, 4.46),  # calado continuo sobre los 2 locales de R2!
    ]
    add_perforated_wall_strip(bm_rl_cr, place_R, 0.0, R_LEN, 3.76, 4.95, r_transom_ops, wall_depth=0.44)
    # Persianas metálicas 3D en los 6 vanos
    for uc, w, _ in r_shop_bays:
        build_corrugated_shutter(pc, p_r_lo, place_R, uc, 0.14, w, 3.42, recess=0.34, n_slats=22)
    # Montante oscuro de vidrio en el primer vano y celosías geométricas blancas en el resto!
    place_R(bm_rl_vi, 0.75, -0.26, 4.15, 0.86, 0.06, 0.60)
    for uc, w, zb, zt in r_transom_ops[1:]:
        build_perforated_transom_screen(pc, p_r_lo, place_R, uc, zb, w, zt - zb, recess=0.22)
    # Zócalos coral discretos en los pilares de planta baja
    for u_z0, u_z1 in [(0.0, 0.30), (1.20, 1.62), (3.68, 4.42), (6.48, 7.00), (7.85, 8.95), (11.42, R_LEN)]:
        place_R(bm_rl_co, (u_z0 + u_z1) * 0.5, 0.01, 0.24, u_z1 - u_z0, 0.08, 0.48)

    # ------------------------------------------------------------------
    # 6. BRAZO IZQUIERDO (-Y, photo-1/2 izquierda): FACHADA, PORTAL ESCALONADO Y LOCALES
    # ------------------------------------------------------------------
    # En fachada -Y, local +u corre de izquierda (-X) a derecha (+X)!
    # Origen en (X_MIN, Y_MIN), u de 0.0 a L_LEN = (X_CHAM - 1.32) - X_MIN = 17.88 m
    X_L1 = X_CHAM - 1.32   # +1.08 m (encuentro con pilono esquinero izquierdo)
    L_LEN = X_L1 - X_MIN   # 17.88 m
    place_L, ang_L = make_wall_placer(X_MIN, Y_MIN, "-Y")

    p_l_up = "Brazo izquierdo · fachada, portal escalonado y vanos"
    bm_lu_cr = pc.get(p_l_up, "crema", "building", "documented")
    bm_lu_co = pc.get(p_l_up, "coral", "building", "documented")
    bm_lu_tq = pc.get(p_l_up, "turquesa", "building", "documented")
    bm_lu_td = pc.get(p_l_up, "turquesa_osc", "building", "documented")
    bm_lu_ca = pc.get(p_l_up, "calado", "building", "documented")
    bm_lu_vi = pc.get(p_l_up, "vidrio_osc", "building", "documented")

    p_l_lo = "Brazo izquierdo · locales, persianas y calados"
    bm_ll_cr = pc.get(p_l_lo, "crema", "building", "documented")
    bm_ll_co = pc.get(p_l_lo, "coral", "building", "documented")
    bm_ll_vi = pc.get(p_l_lo, "vidrio_osc", "building", "documented")

    # Distribución a lo largo de u in [0 .. 17.88] (0 = extremo lejano izq, 17.88 = pilono esquina):
    # - Sección L2 (extremo izquierdo): u in [0.0 .. 5.80] (dividida por aleta turquesa en u=3.05 y fin en u=0.28)
    # - Portal / Torre escalonada secundaria (photo-1/2!): u in [5.80 .. 8.36] (centro u = 7.08)
    # - Sección L1 (4 ventanas + 4 locales hacia la esquina): u in [8.36 .. 17.88]
    l_upper_wins = [
        (1.05, 0.86, 5.55, 7.65, 2, 3),   # L2 izq
        (2.15, 1.02, 5.55, 7.65, 3, 3),   # L2 centro-izq
        (4.45, 1.38, 5.55, 7.65, 3, 3),   # L2 der (junto al portal)
        (7.08, 1.08, 5.50, 7.98, 2, 4),   # gran vano vertical del Portal Escalonado!
        (9.75, 0.96, 5.55, 7.65, 2, 3),   # L1 ventana 1
        (11.95, 0.96, 5.55, 7.65, 2, 3),  # L1 ventana 2
        (14.15, 0.96, 5.55, 7.65, 2, 3),  # L1 ventana 3
        (16.35, 0.96, 5.55, 7.65, 2, 3),  # L1 ventana 4 (junto al pilono esquinero)
    ]
    add_perforated_wall_strip(
        bm_lu_cr, place_L, 0.0, L_LEN, 4.95, 8.46,
        [(u, w, zb, zt) for u, w, zb, zt, _, _ in l_upper_wins], wall_depth=0.40
    )
    for uc, w, zb, zt, cols, rows in l_upper_wins:
        sill_m = "coral" if abs(uc - 7.08) < 0.1 else ("turquesa" if uc < 5.6 else "crema")
        build_recessed_window(pc, p_l_up, place_L, uc, zb, w, zt - zb, cols=cols, rows=rows, sill_mat=sill_m)

    # Franja/alféizar continuo turquesa en L2 (photo-1!)
    place_L(bm_lu_tq, 2.90, 0.07, 5.26, 5.60, 0.16, 0.24)
    place_L(bm_lu_td, 2.90, 0.08, 5.08, 5.60, 0.14, 0.06)

    # Cornisa crema, imposta sutil entre pisos y parapeto coral corrido del Brazo Izquierdo
    place_L(bm_lu_cr, L_LEN * 0.5, 0.05, 4.92, L_LEN, 0.12, 0.10)
    place_L(bm_lu_cr, L_LEN * 0.5, 0.06, 8.42, L_LEN, 0.16, 0.12)
    place_L(bm_lu_co, 2.90, -0.18, 9.10, 5.80, 0.38, 1.28)          # parapeto coral L2
    place_L(bm_lu_co, 13.12, -0.18, 9.15, 9.52, 0.38, 1.38)         # parapeto coral L1
    # Ranuras horizontales de ventilación con marco blanco en L1 (photo-1/2!)
    for u_v in (9.75, 11.95, 14.15, 16.35):
        build_parapet_slit_vent(pc, p_l_up, place_L, u_v, 9.28, w=0.76, h=0.12)

    # MONUMENTAL PORTAL ESCALONADO SECUNDARIO DEL BRAZO IZQUIERDO (u = 5.80 .. 8.36, photo-1/2!)
    U_POR = 7.08
    # Pilastras crema salientes enmarcando todo el cuerpo vertical del portal (Z = 0 .. 10.35)
    for side in (-1.0, 1.0):
        place_L(bm_lu_cr, U_POR + side * 1.12, 0.12, 5.15, 0.34, 0.26, 10.30)
        place_L(bm_lu_co, U_POR + side * 1.12, 0.14, 0.45, 0.38, 0.28, 0.90)  # zócalo coral
    # Gran remate superior turquesa con hombros redondeados streamline (Z = 8.40 .. 10.62, photo-1/2!)
    place_L(bm_lu_tq, U_POR, 0.14, 9.38, 2.52, 0.30, 1.96)
    place_L(bm_lu_tq, U_POR, 0.14, 10.48, 2.02, 0.30, 0.28)
    for side in (-1.0, 1.0):
        add_rounded_arch_fin(bm_lu_tq, X_MIN + U_POR + side * 1.01, Y_MIN - 0.14,
                             z_bot=10.22, z_arch_base=10.36, width=0.50, depth=0.30, arch_r=0.25,
                             rot_z=ang_L, segs=10)
    place_L(bm_lu_td, U_POR, 0.26, 9.85, 2.10, 0.06, 0.07)
    place_L(bm_lu_td, U_POR, 0.26, 9.65, 2.10, 0.06, 0.07)
    # Recerco coral proyectado del gran vano superior del portal + tira vertical perforada blanca!
    place_L(bm_lu_co, U_POR, 0.12, 8.20, 1.88, 0.24, 0.36)
    place_L(bm_lu_co, U_POR, 0.12, 5.30, 1.88, 0.24, 0.30)
    place_L(bm_lu_co, U_POR - 0.80, 0.12, 6.75, 0.28, 0.24, 2.66)
    place_L(bm_lu_co, U_POR + 0.80, 0.12, 6.75, 0.28, 0.24, 2.66)
    # Franja vertical de celosía blanca geométrica sobre la jamba izquierda del portal (photo-1!)
    build_chevron_lattice_strip_vertical(bm_lu_ca, bm_lu_vi, place_L, U_POR - 0.50, 5.48, 8.02, width=0.30, v_face=0.06)

    # Aletas verticales esbeltas turquesa en medio y extremo de L2 (proporciones exactas a photo-1!)
    for u_f2, w_f2 in [(3.05, 0.34), (0.24, 0.42)]:
        place_L(bm_lu_tq, u_f2, 0.10, 8.84, w_f2, 0.22, 2.48)
        place_L(bm_lu_cr, u_f2, 0.06, 4.86, w_f2 + 0.06, 0.16, 9.72)
        place_L(bm_lu_co, u_f2, 0.08, 0.42, w_f2 + 0.10, 0.18, 0.84)

    # Planta baja brazo izquierdo (Z = 0.0 .. 4.95): locales comerciales con persianas y calados!
    l_shop_bays = [
        (1.55, 1.92, True),   # L2 local 1
        (4.45, 1.92, True),   # L2 local 2
        (7.08, 1.38, True),   # Portal escalonado acceso planta baja
        (9.85, 1.86, True),   # L1 local 1
        (12.25, 1.96, True),  # L1 local 2
        (14.75, 1.96, True),  # L1 local 3
        (16.95, 1.02, False), # L1 vano estrecho junto al pilono esquinero (photo-1!)
    ]
    l_lower_ops = [(uc, w, 0.14, 3.56) for uc, w, _ in l_shop_bays]
    add_perforated_wall_strip(bm_ll_cr, place_L, 0.0, L_LEN, 0.0, 3.76, l_lower_ops, wall_depth=0.44)
    l_transom_ops = [(uc, w, 3.84, 4.46) for uc, w, _ in l_shop_bays]
    add_perforated_wall_strip(bm_ll_cr, place_L, 0.0, L_LEN, 3.76, 4.95, l_transom_ops, wall_depth=0.44)
    for uc, w, has_lat in l_shop_bays:
        build_corrugated_shutter(pc, p_l_lo, place_L, uc, 0.14, w, 3.42, recess=0.34, n_slats=22)
        if has_lat:
            build_perforated_transom_screen(pc, p_l_lo, place_L, uc, 3.84, w, 0.62, recess=0.22)
        else:
            place_L(bm_ll_vi, uc, -0.26, 4.15, w - 0.02, 0.06, 0.60)
    # Zócalos coral discretos en los pilares del Brazo Izquierdo
    for u_z0, u_z1 in [(0.0, 0.56), (2.54, 3.46), (5.44, 5.84), (8.32, 8.90),
                       (10.82, 11.24), (13.26, 13.74), (15.76, 16.42), (17.48, L_LEN)]:
        place_L(bm_ll_co, (u_z0 + u_z1) * 0.5, 0.01, 0.24, u_z1 - u_z0, 0.08, 0.48)

    # ------------------------------------------------------------------
    # 7. VOLUMEN POSTERIOR Y CUBIERTA PLANA INFERIDA (NEUTRA, SIN DOMO NI MARQUESINA)
    # ------------------------------------------------------------------
    p_rear = "Volumen posterior y cubierta plana inferida"
    bm_re_w = pc.get(p_rear, "crema_inf", "building", "inferred")
    bm_re_t = pc.get(p_rear, "techo", "building", "inferred")

    # Núcleo cerrado interior retrasado 0.44 m respecto a ambas fachadas calle y 0.62 m tras el pórtico
    # Garantiza una maqueta 100% sólida/estanca por los 4 costados sin inventar salas ni tejados altos.
    p_in_L = cham_to_xy(-W_HALF, -0.68)
    p_in_R = cham_to_xy(+W_HALF, -0.68)
    core_poly = [
        (X_MIN, Y_MIN + 0.44),
        (X_CHAM - 0.44, Y_MIN + 0.44),
        p_in_L,
        p_in_R,
        (X_MAX - 0.44, Y_CHAM + 0.44),
        (X_MAX - 0.44, Y_MAX),
        (X_MIN, Y_MAX),
    ]
    add_extruded_poly_xy(bm_re_w, core_poly, 0.0, Z_ROOF)

    # Cubierta plana técnica contenida BAJO los parapetos (Z_ROOF = 8.72 m, invisible desde la calle!)
    roof_poly = [
        (X_MIN + 0.24, Y_MIN + 0.44),
        (X_CHAM - 0.44, Y_MIN + 0.44),
        p_in_L,
        p_in_R,
        (X_MAX - 0.44, Y_CHAM + 0.44),
        (X_MAX - 0.44, Y_MAX - 0.24),
        (X_MIN + 0.24, Y_MAX - 0.24),
    ]
    add_extruded_poly_xy(bm_re_t, roof_poly, Z_ROOF - 0.04, Z_ROOF + 0.14)

    # Pretiles traseros neutros y bajos en medianeras ocultas (-X y +Y) sin solapamiento en esquina
    add_box_bounds(bm_re_w, X_MIN, X_MIN + 0.34, Y_MIN + 0.38, Y_MAX, Z_ROOF, Z_ROOF + 0.92)
    add_box_bounds(bm_re_w, X_MIN + 0.34, X_MAX - 0.36, Y_MAX - 0.34, Y_MAX, Z_ROOF, Z_ROOF + 0.92)
    # Murete de respaldo detrás de los parapetos frontales para espesor real en vistas aéreas
    add_box_bounds(bm_re_w, X_MIN + 0.34, X_CHAM - 1.30, Y_MIN + 0.36, Y_MIN + 0.56, Z_ROOF, 9.66)
    add_box_bounds(bm_re_w, X_MAX - 0.56, X_MAX - 0.36, Y_CHAM + 1.30, Y_MAX - 0.34, Z_ROOF, 9.66)
    # Remate sobrio de cornisa perimetral en las dos caras posteriores inferidas (esquina sin z-fighting)
    add_box_bounds(bm_re_w, X_MIN - 0.04, X_MIN + 0.36, Y_MIN + 0.38, Y_MAX + 0.04, Z_ROOF + 0.88, Z_ROOF + 0.98)
    add_box_bounds(bm_re_w, X_MIN + 0.36, X_MAX - 0.36, Y_MAX - 0.36, Y_MAX + 0.04, Z_ROOF + 0.88, Z_ROOF + 0.98)

    # ------------------------------------------------------------------
    # 8. ANDÉN ESQUINERO CURVO Y BORDE VIAL DE CONTEXTO (role="context", Z = 0.0)
    # ------------------------------------------------------------------
    p_ctx = "Andén esquinero curvo y entorno urbano"
    bm_an = pc.get(p_ctx, "anden", "context", "documented")
    bm_ca = pc.get(p_ctx, "calzada", "context", "documented")

    # Andén con esquina ampliamente redondeada siguiendo la intersección de Calle 37 × Carrera 45 (photo-1!)
    SW_W = 2.65
    X_SW0, X_SW1 = X_MIN - 0.80, X_MAX + SW_W
    Y_SW0, Y_SW1 = Y_MIN - SW_W, Y_MAX + 0.80
    R_SW = 6.90
    cx_sw = X_SW1 - R_SW
    cy_sw = Y_SW0 + R_SW
    sw_pts = [(X_SW0, Y_SW0), (cx_sw, Y_SW0)]
    sw_arc_start = len(sw_pts) - 1
    segs_sw = 26
    for i in range(1, segs_sw + 1):
        a = -math.pi * 0.5 + (math.pi * 0.5) * (i / segs_sw)
        sw_pts.append((cx_sw + R_SW * math.cos(a), cy_sw + R_SW * math.sin(a)))
    sw_smooth = set(range(sw_arc_start, sw_arc_start + segs_sw))
    sw_pts.append((X_SW1, Y_SW1))
    sw_pts.append((X_SW0, Y_SW1))
    add_extruded_poly_xy(bm_an, sw_pts, 0.0, Z_SIDEWALK, smooth_indices=sw_smooth)
    # Sardinel / bordillo curvo perimetral discreto en el borde del andén (photo-1!)
    bm_cu = pc.get(p_ctx, "granito", "context", "documented")
    add_arc_ribbon(bm_cu, cx_sw, cy_sw, R_SW - 0.18, R_SW + 0.02, -math.pi * 0.5, 0.0,
                   0.0, Z_SIDEWALK + 0.015, segs=26)
    add_box_bounds(bm_cu, X_SW0, cx_sw, Y_SW0 - 0.02, Y_SW0 + 0.18, 0.0, Z_SIDEWALK + 0.015)
    add_box_bounds(bm_cu, X_SW1 - 0.18, X_SW1 + 0.02, cy_sw, Y_SW1, 0.0, Z_SIDEWALK + 0.015)

    # Borde vial discreto de calzada alrededor de las dos calles documentadas (apoyado en Z = 0.0)
    add_box_bounds(bm_ca, X_SW0 - 0.80, X_SW1 + 2.20, Y_SW0 - 2.20, Y_SW1 + 0.60, 0.0, 0.035)

    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB (Y .BLEND OPCIONAL)
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit(
            "Uso: blender -b --factory-startup --python cine-rex.py -- <salida.glb> [--save-blend <ruta.blend>]"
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

    pc = build_cine_rex()
    objs = pc.build_objects(scene, materials)

    # Garantizar apoyo exacto sobre Z = 0.0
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
        "mat-crema":        ("stucco", 0.44),
        "mat-crema_inf":    ("stucco", 0.38),
        "mat-coral":        ("stucco", 0.46),
        "mat-turquesa":     ("stucco", 0.40),
        "mat-turquesa_osc": ("stucco", 0.42),
        "mat-calado":       ("concrete", 0.46),
        "mat-carp_blanca":  ("metal", 0.18),
        "mat-vidrio_osc":   (None, 0.0),
        "mat-persiana":     ("corrugated", 0.68),
        "mat-metal_osc":    ("metal", 0.34),
        "mat-rex_foco":     (None, 0.0),
        "mat-granito":      ("stone", 0.52),
        "mat-techo":        ("concrete", 0.48),
        "mat-anden":        ("paving", 0.52),
        "mat-calzada":      ("paving", 0.46),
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
