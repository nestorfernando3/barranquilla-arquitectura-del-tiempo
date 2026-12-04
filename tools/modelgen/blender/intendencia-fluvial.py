"""
Generador Blender (bpy + bmesh) del Edificio Intendencia Fluvial (1935, Barranquilla)
para Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons):
- photo-1.jpg: Felipe Restrepo Acosta, CC BY-SA 4.0 — vista tres cuartos esquinera
  (fachada frontal de 5 tramos con pórtico de pilares clásicos pareados + costado
  de 3 tramos con balcón lateral volado sobre ménsulas curvas).
- photo-2.jpg: Jdvillalobos, CC BY-SA 4.0 — elevación frontal de la plaza del Malecón
  (proporciones exactas de 5 tramos, esquineros blancos almohadillados, pilastras
  intermedias con juntas horizontales, celosías blancas sobre ventanas bajas,
  guardapolvos moldeados, parapeto escalonado con remate central y cubierta de teja).
- photo-3.jpg: Fvengoechea, CC BY-SA 3.0 — panorámica fluvial mostrando la fachada
  principal con el pórtico de columnas/pilares y la cubierta de teja española a cuatro
  aguas asomando limpiamente sobre el parapeto.

Reglas curatoriales aplicadas:
- Bloque republicano caribeño regular de dos plantas (sin torre ni cúpula inventadas).
- Estuco azul cielo con esquineros blancos almohadillados alternos, pilastras
  bandeadas, moldura de entrepiso, cornisa denticulada y parapeto escalonado blanco.
- Cubierta visible de teja española de barro cocido a cuatro aguas tras el parapeto.
- Pórtico frontal de pilares clásicos pareados con capiteles corintios/compuestos
  sosteniendo balcón superior con balaustrada, más balcones laterales en voladizo
  (incluyendo el costado +X) sobre ménsulas curvas con balaustrada.
- Ventanas verticales profundas con carpintería verde oscuro (cuadrícula 4×6 arriba),
  rejas de hierro forjado abajo, celosías blancas caladas, alféizares y guardapolvos.
- Muro posterior resuelto de forma arquitectónica limpia y simplificada (inferred) y
  explanada fluvial pavimentada de contexto apoyada exactamente en Z = 0.

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Fachada principal mirando hacia Blender -Y -> glTF +Z (frontAxis="+z").
- Base del edificio y explanada apoyadas exactamente en Z = 0.
- Cada objeto de malla lleva exactamente un material, transformación identidad,
  nombre semántico "intendencia-fluvial · <parte>" y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python intendencia-fluvial.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector

SLUG = "intendencia-fluvial"
DISPLAY_NAME = "Intendencia Fluvial"


# ==============================================================================
# PALETA PBR (sRGB -> lineal; compensada para multiplicación en pbr_lib.py)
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
    "azul_estuco":    ("#9ac4e8", 0.85, 0.02),  # estuco azul cielo característico de la Intendencia
    "azul_sombra":    ("#7ca8cf", 0.88, 0.02),  # azul ligeramente más profundo (frisos, tablero central, zaga)
    "blanco_moldura": ("#f7f5ef", 0.78, 0.02),  # blanco cálido nítido: esquineros, pilastras, cornisa, pórtico, balaustradas
    "blanco_zocalo":  ("#e9e6de", 0.88, 0.02),  # zócalo perimetral, podio del pórtico y losas de balcón
    "teja_terracota": ("#efb49c", 0.82, 0.02),  # tinte cálido sobre terracotta_diff.jpg (#a06848) -> rojo barro soleado
    "teja_cumbrera":  ("#d88f74", 0.84, 0.02),  # barro cocido más intenso para cumbrera y limatesas
    "madera_verde":   ("#2b4542", 0.62, 0.04),  # carpintería republicana verde botella oscuro (hojas, puertas, parteluces)
    "hierro_reja":    ("#22282d", 0.42, 0.74),  # rejas de hierro forjado y faroles murales
    "vidrio_osc":     ("#1c2b38", 0.16, 0.18),  # vidrio oscuro liso reflectante (sin ruido PBR)
    "plaza_piso":     ("#cbbba6", 0.90, 0.01),  # explanada fluvial pavimentada en piedra beige cálida (contexto)
    "plaza_bordillo": ("#a69d90", 0.88, 0.02),  # bordillo pétreo del paseo fluvial (contexto)
}

PALETTE_SPEC = {
    "mat-azul_estuco":    ("stucco",     0.42),
    "mat-azul_sombra":    ("stucco",     0.44),
    "mat-blanco_moldura": ("stucco",     0.34),
    "mat-blanco_zocalo":  ("concrete",   0.42),
    "mat-teja_terracota": ("terracotta", 0.72),
    "mat-teja_cumbrera":  ("terracotta", 0.65),
    "mat-madera_verde":   ("wood",       0.48),
    "mat-hierro_reja":    ("metal",      0.32),
    "mat-vidrio_osc":     (None,         0.00),
    "mat-plaza_piso":     ("paving",     0.50),
    "mat-plaza_bordillo": ("stone",      0.48),
}


# ==============================================================================
# UTILIDADES BMESH CON GARANTÍA DE NORMALES HACIA AFUERA Y CERO DEGENERADOS
# ==============================================================================

class PartCollector:
    """Agrupa bmeshes por (nombre_semántico, material, role, evidence).
    Cada grupo produce un único objeto Blender de un solo material con
    transformación identidad y normales verificadas hacia afuera.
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
            "azul_estuco":    "estuco azul",
            "azul_sombra":    "paño azul",
            "blanco_moldura": "moldura blanca",
            "blanco_zocalo":  "zócalo blanco",
            "teja_terracota": "teja terracota",
            "teja_cumbrera":  "cumbrera teja",
            "madera_verde":   "carpintería madera",
            "hierro_reja":    "hierro forjado",
            "vidrio_osc":     "vidrio oscuro",
            "plaza_piso":     "pavimento plaza",
            "plaza_bordillo": "bordillo piedra",
        }

        objs = []
        for (part_name, mat_key, role, evidence), bm in self.buckets.items():
            # Cada primitiva ya entra cerrada con normales verificadas hacia afuera.
            # Evitamos remove_doubles global para no soldar caras coplanares no-manifold
            # entre sólidos adyacentes, lo cual podría invertir normales.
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
    """Copia geometría de src a dst indexando vmap por objeto BMVert (nunca v.index)
    y garantiza normales salientes en src antes de fusionar.
    """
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


def add_box(bm, cx, cy, cz, sx, sy, sz, rot_x=0.0, rot_y=0.0, rot_z=0.0, bevel=0.0):
    """Caja sólida cerrada centrada en (cx, cy, cz) con tamaño (sx, sy, sz)."""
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
    xa, xb = (x0, x1) if x0 <= x1 else (x1, x0)
    ya, yb = (y0, y1) if y0 <= y1 else (y1, y0)
    za, zb = (z0, z1) if z0 <= z1 else (z1, z0)
    add_box(bm, (xa + xb) * 0.5, (ya + yb) * 0.5, (za + zb) * 0.5,
            xb - xa, yb - ya, zb - za, bevel=bevel)


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=16, smooth=True, phase=0.0):
    """Cilindro o tronco de cono cerrado de z0 a z1."""
    if r_top is None:
        r_top = r_bot
    if z1 - z0 <= 1e-4 or max(r_bot, r_top) <= 1e-4:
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
            f = tmp.faces.new((b_ring[i], b_ring[ni], t_ring[ni], t_ring[i]))
            f.smooth = smooth
        tmp.faces.new(list(reversed(b_ring))).smooth = False
        tmp.faces.new(t_ring).smooth = False
    elif len(b_ring) == segs and len(t_ring) == 1:
        for i in range(segs):
            ni = (i + 1) % segs
            f = tmp.faces.new((b_ring[i], b_ring[ni], t_ring[0]))
            f.smooth = smooth
        tmp.faces.new(list(reversed(b_ring))).smooth = False
    elif len(b_ring) == 1 and len(t_ring) == segs:
        for i in range(segs):
            ni = (i + 1) % segs
            f = tmp.faces.new((b_ring[0], t_ring[ni], t_ring[i]))
            f.smooth = smooth
        tmp.faces.new(t_ring).smooth = False
    _merge_bmesh(bm, tmp)


def add_lathe(bm, cx, cy, profile_rz, segs=12, smooth=True, phase=0.0):
    """Sólido de revolución cerrado desde lista de (r, z) ordenada de abajo a arriba."""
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
        tmp.faces.new(rings[-1]).smooth = False
    _merge_bmesh(bm, tmp)


def add_prism_xz(bm, pts_xz, y0, y1, cx=0.0, cz=0.0, rot_z=0.0, pivot=(0.0, 0.0), smooth_sides=False):
    """Extruye un polígono 2D (x, z) a lo largo de Y de y0 a y1."""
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
    if abs(rot_z) > 1e-7:
        px, py = pivot
        bmesh.ops.rotate(tmp, cent=(px, py, 0.0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    _merge_bmesh(bm, tmp)


def add_beam_3d(bm, p0, p1, half_w, half_h, flat_up=Vector((0.0, 0.0, 1.0))):
    """Prisma rectangular cerrado orientado de p0 a p1 (para tejas, limatesas y rejas diagonales)."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    length = d.length
    if length < 1e-4:
        return
    axis = d / length
    up_ref = flat_up
    if abs(axis.dot(up_ref)) > 0.98:
        up_ref = Vector((1.0, 0.0, 0.0))
    side = axis.cross(up_ref).normalized()
    up = side.cross(axis).normalized()

    corners_local = [(-half_w, -half_h), (half_w, -half_h), (half_w, half_h), (-half_w, half_h)]
    tmp = bmesh.new()
    r0 = [tmp.verts.new(v0 + side * sx + up * sz) for sx, sz in corners_local]
    r1 = [tmp.verts.new(v1 + side * sx + up * sz) for sx, sz in corners_local]
    tmp.faces.new(list(reversed(r0))).smooth = False
    tmp.faces.new(r1).smooth = False
    for i in range(4):
        ni = (i + 1) % 4
        tmp.faces.new((r0[i], r0[ni], r1[ni], r1[i])).smooth = False
    _merge_bmesh(bm, tmp)


def add_barrel_tile_rib(bm, p0, p1, r_w, r_h, normal_hint):
    """Teja canal/lomo trapezoidal (perfil curvo de 5 caras) entre p0 y p1 sobre faldón inclinado."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    if d.length < 1e-4:
        return
    axis = d.normalized()
    n_up = Vector(normal_hint).normalized()
    side = axis.cross(n_up).normalized()
    n_up = side.cross(axis).normalized()
    # Perfil abovedado (4 puntos arriba + base plana)
    prof = [
        (-r_w,        0.0),
        (-r_w * 0.62, r_h * 0.78),
        (0.0,         r_h),
        (r_w * 0.62,  r_h * 0.78),
        (r_w,         0.0),
    ]
    tmp = bmesh.new()
    a0 = [tmp.verts.new(v0 + side * sx + n_up * sz) for sx, sz in prof]
    a1 = [tmp.verts.new(v1 + side * sx + n_up * sz) for sx, sz in prof]
    tmp.faces.new(list(reversed(a0))).smooth = False
    tmp.faces.new(a1).smooth = False
    n = len(prof)
    for i in range(n):
        ni = (i + 1) % n
        f = tmp.faces.new((a0[i], a0[ni], a1[ni], a1[i]))
        f.smooth = (i < n - 1)
    _merge_bmesh(bm, tmp)


def add_hip_roof_solid(bm, x_half, y_half, z_base, z_ridge, ridge_half_x, skirt_z=0.35):
    """Cubierta maciza cerrada a cuatro aguas con falda inferior en z_base - skirt_z."""
    tmp = bmesh.new()
    zb = z_base - skirt_z
    # 4 vértices inferiores, 4 de alero y 2 de cumbrera
    b0 = tmp.verts.new((-x_half, -y_half, zb))
    b1 = tmp.verts.new((+x_half, -y_half, zb))
    b2 = tmp.verts.new((+x_half, +y_half, zb))
    b3 = tmp.verts.new((-x_half, +y_half, zb))

    e0 = tmp.verts.new((-x_half, -y_half, z_base))
    e1 = tmp.verts.new((+x_half, -y_half, z_base))
    e2 = tmp.verts.new((+x_half, +y_half, z_base))
    e3 = tmp.verts.new((-x_half, +y_half, z_base))

    rl = tmp.verts.new((-ridge_half_x, 0.0, z_ridge))
    rr = tmp.verts.new((+ridge_half_x, 0.0, z_ridge))

    # Base y faldón perimetral
    tmp.faces.new((b3, b2, b1, b0)).smooth = False
    tmp.faces.new((b0, b1, e1, e0)).smooth = False
    tmp.faces.new((b1, b2, e2, e1)).smooth = False
    tmp.faces.new((b2, b3, e3, e2)).smooth = False
    tmp.faces.new((b3, b0, e0, e3)).smooth = False
    # 4 aguas inclinadas
    tmp.faces.new((e0, e1, rr, rl)).smooth = False  # frente (-Y)
    tmp.faces.new((e1, e2, rr)).smooth = False      # costado +X
    tmp.faces.new((e2, e3, rl, rr)).smooth = False  # posterior (+Y)
    tmp.faces.new((e3, e0, rl)).smooth = False      # costado -X
    _merge_bmesh(bm, tmp, smooth=False)


# ==============================================================================
# PIEZAS ARQUITECTÓNICAS REPUBLICANAS CARIBEÑAS
# ==============================================================================

def add_republican_baluster(bm, cx, cy, z0, z1, r_base=0.068):
    """Balaustre republicano barranquillero de sección cuadrada/octogonal torneada
    (perfil fiel a photo-1 y photo-2: pedestal, vientre facetado y cuello superior).
    """
    h = z1 - z0
    prof = [
        (r_base * 1.10, z0),
        (r_base * 1.10, z0 + h * 0.11),
        (r_base * 0.78, z0 + h * 0.19),
        (r_base * 1.06, z0 + h * 0.36),
        (r_base * 1.08, z0 + h * 0.54),
        (r_base * 0.80, z0 + h * 0.72),
        (r_base * 0.66, z0 + h * 0.82),
        (r_base * 0.96, z0 + h * 0.91),
        (r_base * 1.06, z1),
    ]
    # Sección hexagonal rotada 30° -> estética tallada de cemento/piedra republicana y presupuesto óptimo
    add_lathe(bm, cx, cy, prof, segs=6, smooth=False, phase=math.pi / 6.0)


def add_corinthian_pier(pc, part_name, cx, cy, z_base, z_top, shaft_w=0.44, engaged_y=False, evidence="documented"):
    """Pilar clásico cuadrado del pórtico frontal (photo-1 & photo-3):
    basa ática cuadrada escalonada, fuste cuadrado con paneles rehundidos en las
    caras visibles, collarín y capitel corintio/compuesto con doble corona de hojas
    de acanto, volutas angulares y ábaco moldeado.
    """
    bm_bl = pc.get(part_name, "blanco_moldura", "building", evidence)
    bm_az = pc.get(part_name, "blanco_zocalo", "building", evidence)

    hw = shaft_w * 0.5
    # 1. Basa moldeada escalonada (z_base .. z_base + 0.28)
    add_box_bounds(bm_bl, cx - hw - 0.08, cx + hw + 0.08, cy - hw - 0.08, cy + hw + 0.08,
                   z_base, z_base + 0.11)
    add_box_bounds(bm_bl, cx - hw - 0.05, cx + hw + 0.05, cy - hw - 0.05, cy + hw + 0.05,
                   z_base + 0.11, z_base + 0.20)
    add_box_bounds(bm_bl, cx - hw - 0.025, cx + hw + 0.025, cy - hw - 0.025, cy + hw + 0.025,
                   z_base + 0.20, z_base + 0.27)

    # 2. Fuste cuadrado con marco/panel rehundido en las 4 caras (z_shaft0 .. z_cap0)
    z_sh0 = z_base + 0.27
    z_cap0 = z_top - 0.50
    # Núcleo interior del fuste
    core_w = hw - 0.026
    add_box_bounds(bm_az, cx - core_w, cx + core_w, cy - core_w, cy + core_w, z_sh0, z_cap0)
    # 4 esquinas/marcos salientes del fuste dejando panel vertical rehundido en cada cara
    corner_t = 0.085
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0 = cx + sx * hw - (corner_t if sx > 0 else 0.0)
            x1 = cx + sx * hw + (0.0 if sx > 0 else corner_t)
            y0 = cy + sy * hw - (corner_t if sy > 0 else 0.0)
            y1 = cy + sy * hw + (0.0 if sy > 0 else corner_t)
            add_box_bounds(bm_bl, x0, x1, y0, y1, z_sh0, z_cap0)
    # Cabecera y pie del marco del fuste
    add_box_bounds(bm_bl, cx - hw, cx + hw, cy - hw, cy + hw, z_sh0, z_sh0 + 0.14)
    add_box_bounds(bm_bl, cx - hw, cx + hw, cy - hw, cy + hw, z_cap0 - 0.14, z_cap0)

    # 3. Collarín / astrágalo (z_cap0 .. z_cap0 + 0.07)
    add_box_bounds(bm_bl, cx - hw - 0.035, cx + hw + 0.035, cy - hw - 0.035, cy + hw + 0.035,
                   z_cap0, z_cap0 + 0.065)

    # 4. Capitel corintio/compuesto cuadrado (z_cap0 + 0.065 .. z_top)
    z_bell0 = z_cap0 + 0.065
    z_ab0 = z_top - 0.12
    # Campana ensanchada (cálato)
    add_lathe(bm_bl, cx, cy, [
        (hw * 1.18, z_bell0),
        (hw * 1.28, z_bell0 + 0.14),
        (hw * 1.42, z_ab0),
    ], segs=4, smooth=False, phase=math.pi / 4.0)

    # Dos coronas de hojas de acanto talladas en relieve en los 4 frentes + esquinas
    for tier_z, leaf_h, proj_r, offsets in [
        (z_bell0 + 0.08, 0.16, hw + 0.055, (-0.11, 0.0, 0.11)),
        (z_bell0 + 0.21, 0.15, hw + 0.082, (-0.13, 0.0, 0.13)),
    ]:
        for off in offsets:
            # Frente -Y y atrás +Y
            add_box(bm_bl, cx + off, cy - proj_r, tier_z, 0.072, 0.065, leaf_h, rot_x=math.radians(-14))
            if not engaged_y:
                add_box(bm_bl, cx + off, cy + proj_r, tier_z, 0.072, 0.065, leaf_h, rot_x=math.radians(14))
            # Costados ±X
            add_box(bm_bl, cx - proj_r, cy + off, tier_z, 0.065, 0.072, leaf_h, rot_y=math.radians(14))
            add_box(bm_bl, cx + proj_r, cy + off, tier_z, 0.065, 0.072, leaf_h, rot_y=math.radians(-14))

    # 4 volutas angulares enrolladas bajo las esquinas del ábaco (claramente visibles en p1_portico!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            if engaged_y and sy > 0:
                continue
            vx = cx + sx * (hw + 0.085)
            vy = cy + sy * (hw + 0.085)
            add_cyl(bm_bl, vx, vy, z_ab0 - 0.11, z_ab0 + 0.01, 0.062, 0.068, segs=6, smooth=True)
            add_box(bm_bl, vx, vy, z_ab0 - 0.055, 0.09, 0.09, 0.085, rot_z=math.pi / 4.0)

    # Ábaco superior moldeado en 2 escalones
    add_box_bounds(bm_bl, cx - hw - 0.095, cx + hw + 0.095, cy - hw - 0.095, cy + hw + 0.095,
                   z_ab0, z_ab0 + 0.055)
    add_box_bounds(bm_bl, cx - hw - 0.125, cx + hw + 0.125, cy - hw - 0.125, cy + hw + 0.125,
                   z_ab0 + 0.055, z_top, bevel=0.010)


def add_scroll_corbel(bm, x_wall, y_center, z_bot, z_top, proj_x, width_y=0.22, sign_x=1.0):
    """Ménsula clásica curva en S soportando el balcón lateral volado (p1_side_flank.jpg)."""
    # Perfil curvo en el plano XZ proyectado hacia sign_x * proj_x
    h = z_top - z_bot
    pts = [
        (0.0, 0.0),
        (0.0, h),
        (sign_x * proj_x, h),
        (sign_x * proj_x, h * 0.78),
        (sign_x * proj_x * 0.86, h * 0.64),
        (sign_x * proj_x * 0.64, h * 0.56),
        (sign_x * proj_x * 0.44, h * 0.40),
        (sign_x * proj_x * 0.34, h * 0.22),
        (sign_x * proj_x * 0.18, h * 0.06),
    ]
    add_prism_xz(bm, pts, y_center - width_y * 0.5, y_center + width_y * 0.5, cx=x_wall, cz=z_bot)
    # Voluta/rodillo decorativo delantero y trasero
    add_box_bounds(bm,
                   x_wall + sign_x * proj_x * 0.78, x_wall + sign_x * (proj_x + 0.03),
                   y_center - width_y * 0.58, y_center + width_y * 0.58,
                   z_bot + h * 0.68, z_bot + h * 0.86, bevel=0.018)
    add_box_bounds(bm,
                   x_wall + sign_x * 0.02, x_wall + sign_x * proj_x * 0.40,
                   y_center - width_y * 0.56, y_center + width_y * 0.56,
                   z_bot + h * 0.12, z_bot + h * 0.32, bevel=0.016)


def add_lattice_transom(pc, part_name, orientation, coord_face, u_center, z0, z1, width,
                        outward_sign, evidence="documented"):
    """Celosía blanca geométrica calada sobre los vanos de planta baja
    (p1_corner_windows.jpg & p2_left_bays.jpg: retícula diagonal blanca sobre fondo rehundido oscuro).
    orientation: 'Y' (muro normal a Y, varía X) o 'X' (muro normal a X, varía Y).
    """
    bm_bl = pc.get(part_name, "blanco_moldura", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_osc", "building", evidence)

    hw = width * 0.5
    h = z1 - z0
    t_bar = 0.024
    # Profundidad dentro del vano (coord_face es la cara exterior del muro azul)
    d_back = coord_face - outward_sign * 0.18
    d_lat = coord_face - outward_sign * 0.08
    d_front = coord_face - outward_sign * 0.02

    def box_uv(bm, u0, u1, d0, d1, zb0, zb1):
        if orientation == 'Y':
            add_box_bounds(bm, u0, u1, d0, d1, zb0, zb1)
        else:
            add_box_bounds(bm, d0, d1, u0, u1, zb0, zb1)

    # Fondo oscuro del hueco de ventilación
    box_uv(bm_gl, u_center - hw, u_center + hw, d_back, d_back + outward_sign * 0.04, z0, z1)
    # Marco blanco interior de la celosía
    fr = 0.045
    box_uv(bm_bl, u_center - hw, u_center + hw, d_lat, d_front, z0, z0 + fr)
    box_uv(bm_bl, u_center - hw, u_center + hw, d_lat, d_front, z1 - fr, z1)
    box_uv(bm_bl, u_center - hw, u_center - hw + fr, d_lat, d_front, z0 + fr, z1 - fr)
    box_uv(bm_bl, u_center + hw - fr, u_center + hw, d_lat, d_front, z0 + fr, z1 - fr)
    # Travesaño medio horizontal
    zm = (z0 + z1) * 0.5
    box_uv(bm_bl, u_center - hw + fr, u_center + hw - fr, d_lat, d_front - outward_sign * 0.01, zm - 0.016, zm + 0.016)

    # Barras diagonales en celosía de rombos (estilo caribeño calado de photo-1/2!)
    n_cells = max(3, int(round((width - 2 * fr) / 0.19)))
    inner_w = width - 2 * fr
    cell_w = inner_w / n_cells
    d_mid = (d_lat + d_front) * 0.5
    for i in range(n_cells):
        ua = u_center - inner_w * 0.5 + i * cell_w
        ub = ua + cell_w
        za = z0 + fr
        zb = z1 - fr
        if orientation == 'Y':
            add_beam_3d(bm_bl, (ua, d_mid, za), (ub, d_mid, zb), t_bar * 0.65, 0.028)
            add_beam_3d(bm_bl, (ua, d_mid, zb), (ub, d_mid, za), t_bar * 0.65, 0.028)
        else:
            add_beam_3d(bm_bl, (d_mid, ua, za), (d_mid, ub, zb), t_bar * 0.65, 0.028)
            add_beam_3d(bm_bl, (d_mid, ua, zb), (d_mid, ub, za), t_bar * 0.65, 0.028)


def add_molded_hood(bm_bl, orientation, coord_face, u_center, z_bot, width, outward_sign,
                    proj=0.25, h_total=0.25):
    """Guardapolvo / dintel clásico moldeado de 3 escalones sobre ventanas y celosías."""
    hw = width * 0.5

    def box_uv(u0, u1, d0, d1, z0, z1, bevel=0.0):
        if orientation == 'Y':
            add_box_bounds(bm_bl, u0, u1, d0, d1, z0, z1, bevel=bevel)
        else:
            add_box_bounds(bm_bl, d0, d1, u0, u1, z0, z1, bevel=bevel)

    # Escalón 1 (moldura de apoyo inferior)
    box_uv(u_center - hw + 0.07, u_center + hw - 0.07,
           coord_face - outward_sign * 0.03, coord_face + outward_sign * (proj * 0.45),
           z_bot, z_bot + h_total * 0.30)
    # Escalón 2 (garganta / gola)
    box_uv(u_center - hw + 0.03, u_center + hw - 0.03,
           coord_face - outward_sign * 0.03, coord_face + outward_sign * (proj * 0.72),
           z_bot + h_total * 0.30, z_bot + h_total * 0.60)
    # Escalón 3 (corona saliente nítida tipo tejadillo)
    box_uv(u_center - hw, u_center + hw,
           coord_face - outward_sign * 0.03, coord_face + outward_sign * proj,
           z_bot + h_total * 0.60, z_bot + h_total)


def add_molded_sill(bm_bl, orientation, coord_face, u_center, z_top, width, outward_sign,
                    proj=0.22, h_total=0.22):
    """Alféizar clásico moldeado bajo las ventanas del segundo piso (p1_corner_windows & p2_left_bays)."""
    hw = width * 0.5

    def box_uv(u0, u1, d0, d1, z0, z1, bevel=0.0):
        if orientation == 'Y':
            add_box_bounds(bm_bl, u0, u1, d0, d1, z0, z1, bevel=bevel)
        else:
            add_box_bounds(bm_bl, d0, d1, u0, u1, z0, z1, bevel=bevel)

    # Repisa superior saliente
    box_uv(u_center - hw, u_center + hw,
           coord_face - outward_sign * 0.30, coord_face + outward_sign * proj,
           z_top - h_total * 0.38, z_top)
    # Moldura media retranqueada
    box_uv(u_center - hw + 0.05, u_center + hw - 0.05,
           coord_face - outward_sign * 0.04, coord_face + outward_sign * (proj * 0.66),
           z_top - h_total * 0.72, z_top - h_total * 0.38)
    # Filete inferior
    box_uv(u_center - hw + 0.09, u_center + hw - 0.09,
           coord_face - outward_sign * 0.04, coord_face + outward_sign * (proj * 0.40),
           z_top - h_total, z_top - h_total * 0.72)


def add_upper_casement_window(pc, part_name, orientation, coord_face, u_center, z0, z1, width,
                              outward_sign, cols=4, rows=6, has_sill=True, has_hood=True,
                              evidence="documented"):
    """Ventana alta republicana rehundida con carpintería de madera verde oscuro en cuadrícula 4×6,
    vidrio oscuro reflectante, alféizar moldeado y dintel saliente.
    """
    bm_bl = pc.get(part_name, "blanco_moldura", "building", evidence)
    bm_wd = pc.get(part_name, "madera_verde", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_osc", "building", evidence)

    hw = width * 0.5
    d_glass = coord_face - outward_sign * 0.25
    d_frame_in = coord_face - outward_sign * 0.28
    d_frame_out = coord_face - outward_sign * 0.19

    def box_uv(bm, u0, u1, d0, d1, zb0, zb1):
        if orientation == 'Y':
            add_box_bounds(bm, u0, u1, d0, d1, zb0, zb1)
        else:
            add_box_bounds(bm, d0, d1, u0, u1, zb0, zb1)

    # Paño acristalado oscuro rehundido
    box_uv(bm_gl, u_center - hw + 0.04, u_center + hw - 0.04,
           d_glass - outward_sign * 0.02, d_glass + outward_sign * 0.015, z0 + 0.04, z1 - 0.04)

    # Marco perimetral de madera verde oscuro
    ft = 0.068
    box_uv(bm_wd, u_center - hw, u_center - hw + ft, d_frame_in, d_frame_out, z0, z1)
    box_uv(bm_wd, u_center + hw - ft, u_center + hw, d_frame_in, d_frame_out, z0, z1)
    box_uv(bm_wd, u_center - hw + ft, u_center + hw - ft, d_frame_in, d_frame_out, z0, z0 + ft)
    box_uv(bm_wd, u_center - hw + ft, u_center + hw - ft, d_frame_in, d_frame_out, z1 - ft, z1)

    # Parteluz central doble de las dos hojas practicables
    if cols >= 2:
        box_uv(bm_wd, u_center - 0.036, u_center + 0.036, d_frame_in, d_frame_out + outward_sign * 0.015, z0 + ft, z1 - ft)

    # Retícula de palillos (4 columnas × 6 filas en photo-1 y photo-2!)
    d_m_in = d_glass - outward_sign * 0.008
    d_m_out = d_glass + outward_sign * 0.042
    inner_w = width - 2 * ft
    inner_h = (z1 - z0) - 2 * ft
    for c in range(1, cols):
        if cols % 2 == 0 and c == cols // 2:
            continue
        uc = u_center - inner_w * 0.5 + c * (inner_w / cols)
        box_uv(bm_wd, uc - 0.018, uc + 0.018, d_m_in, d_m_out, z0 + ft, z1 - ft)
    for r in range(1, rows):
        zr = z0 + ft + r * (inner_h / rows)
        box_uv(bm_wd, u_center - hw + ft, u_center + hw - ft, d_m_in, d_m_out, zr - 0.018, zr + 0.018)

    if has_sill:
        add_molded_sill(bm_bl, orientation, coord_face, u_center, z0, width + 0.42, outward_sign,
                        proj=0.22, h_total=0.22)
    if has_hood:
        add_molded_hood(bm_bl, orientation, coord_face, u_center, z1 + 0.08, width + 0.36, outward_sign,
                        proj=0.17, h_total=0.16)


def add_ground_grilled_window(pc, part_name, orientation, coord_face, u_center, z0, z1, width,
                              outward_sign, has_transom=True, has_hood=True, evidence="documented"):
    """Ventana alta de planta baja rehundida con hoja verde oscuro, vidrio interior,
    reja de hierro forjado ornamental, celosía blanca superior y guardapolvo moldeado.
    """
    bm_bl = pc.get(part_name, "blanco_moldura", "building", evidence)
    bm_wd = pc.get(part_name, "madera_verde", "building", evidence)
    bm_fe = pc.get(part_name, "hierro_reja", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_osc", "building", evidence)

    hw = width * 0.5
    d_glass = coord_face - outward_sign * 0.27
    d_wood_in = coord_face - outward_sign * 0.30
    d_wood_out = coord_face - outward_sign * 0.21
    d_grille = coord_face - outward_sign * 0.11

    def box_uv(bm, u0, u1, d0, d1, zb0, zb1):
        if orientation == 'Y':
            add_box_bounds(bm, u0, u1, d0, d1, zb0, zb1)
        else:
            add_box_bounds(bm, d0, d1, u0, u1, zb0, zb1)

    # Fondo vidrio oscuro + carpintería interior verde oscuro
    box_uv(bm_gl, u_center - hw + 0.04, u_center + hw - 0.04,
           d_glass - outward_sign * 0.02, d_glass + outward_sign * 0.015, z0 + 0.04, z1 - 0.04)
    ft = 0.065
    box_uv(bm_wd, u_center - hw, u_center - hw + ft, d_wood_in, d_wood_out, z0, z1)
    box_uv(bm_wd, u_center + hw - ft, u_center + hw, d_wood_in, d_wood_out, z0, z1)
    box_uv(bm_wd, u_center - hw + ft, u_center + hw - ft, d_wood_in, d_wood_out, z0, z0 + ft)
    box_uv(bm_wd, u_center - hw + ft, u_center + hw - ft, d_wood_in, d_wood_out, z1 - ft, z1)
    box_uv(bm_wd, u_center - 0.032, u_center + 0.032, d_wood_in, d_wood_out, z0 + ft, z1 - ft)
    for frac in (0.28, 0.56, 0.80):
        zh = z0 + (z1 - z0) * frac
        box_uv(bm_wd, u_center - hw + ft, u_center + hw - ft, d_wood_in, d_wood_out, zh - 0.022, zh + 0.022)

    # Reja de hierro forjado dentro del derrame (photo-1 & photo-2)
    gt = 0.014
    gd = 0.026
    # Marco de hierro
    box_uv(bm_fe, u_center - hw + 0.02, u_center - hw + 0.055, d_grille - gd, d_grille + gd, z0 + 0.02, z1 - 0.02)
    box_uv(bm_fe, u_center + hw - 0.055, u_center + hw - 0.02, d_grille - gd, d_grille + gd, z0 + 0.02, z1 - 0.02)
    # 7 barrotes verticales
    n_bars = 7
    for i in range(n_bars):
        ub = u_center - hw + 0.12 + i * ((width - 0.24) / (n_bars - 1))
        box_uv(bm_fe, ub - gt, ub + gt, d_grille - gt, d_grille + gt, z0 + 0.02, z1 - 0.02)
    # 5 platinas horizontales + banda ornamental de cruces/rombos en el medio y arriba
    h_span = z1 - z0
    for frac in (0.04, 0.24, 0.50, 0.76, 0.94):
        zb = z0 + h_span * frac
        box_uv(bm_fe, u_center - hw + 0.03, u_center + hw - 0.03, d_grille - 0.016, d_grille + 0.016, zb - 0.018, zb + 0.018)
    # Banda ornamental central de rombos forjados (evoca forja republicana sin exceso de triángulos)
    for z_band0, z_band1 in [(z0 + h_span * 0.44, z0 + h_span * 0.56)]:
        for i in range(n_bars - 1):
            ua = u_center - hw + 0.12 + i * ((width - 0.24) / (n_bars - 1))
            ub = u_center - hw + 0.12 + (i + 1) * ((width - 0.24) / (n_bars - 1))
            if orientation == 'Y':
                add_beam_3d(bm_fe, (ua, d_grille, z_band0), (ub, d_grille, z_band1), 0.010, 0.012)
                add_beam_3d(bm_fe, (ua, d_grille, z_band1), (ub, d_grille, z_band0), 0.010, 0.012)
            else:
                add_beam_3d(bm_fe, (d_grille, ua, z_band0), (d_grille, ub, z_band1), 0.010, 0.012)
                add_beam_3d(bm_fe, (d_grille, ua, z_band1), (d_grille, ub, z_band0), 0.010, 0.012)

    # Pequeña repisa blanca en la base de la ventana sobre el zócalo
    box_uv(bm_bl, u_center - hw - 0.06, u_center + hw + 0.06,
           coord_face - outward_sign * 0.26, coord_face + outward_sign * 0.12, z0 - 0.08, z0 + 0.01)

    if has_transom:
        add_lattice_transom(pc, part_name, orientation, coord_face, u_center,
                            z1 + 0.26, z1 + 0.66, width, outward_sign, evidence=evidence)
    if has_hood:
        add_molded_hood(bm_bl, orientation, coord_face, u_center, z1 + 0.78, width + 0.48,
                        outward_sign, proj=0.25, h_total=0.25)


def add_double_door(pc, part_name, orientation, coord_face, u_center, z0, z1, width,
                    outward_sign, has_transom=False, has_hood=False, evidence="documented"):
    """Puerta republicana de doble hoja en madera verde oscuro con tableros inferiores,
    acristalamiento superior con rejilla metálica y montante.
    """
    bm_bl = pc.get(part_name, "blanco_moldura", "building", evidence)
    bm_wd = pc.get(part_name, "madera_verde", "building", evidence)
    bm_fe = pc.get(part_name, "hierro_reja", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_osc", "building", evidence)

    hw = width * 0.5
    d_in = coord_face - outward_sign * 0.30
    d_mid = coord_face - outward_sign * 0.22
    d_out = coord_face - outward_sign * 0.18

    def box_uv(bm, u0, u1, d0, d1, zb0, zb1):
        if orientation == 'Y':
            add_box_bounds(bm, u0, u1, d0, d1, zb0, zb1)
        else:
            add_box_bounds(bm, d0, d1, u0, u1, zb0, zb1)

    # Marco exterior de madera
    ft = 0.075
    box_uv(bm_wd, u_center - hw, u_center - hw + ft, d_in, d_out, z0, z1)
    box_uv(bm_wd, u_center + hw - ft, u_center + hw, d_in, d_out, z0, z1)
    box_uv(bm_wd, u_center - hw + ft, u_center + hw - ft, d_in, d_out, z1 - ft, z1)
    # Montante superior de la puerta
    z_tr = z1 - 0.46
    box_uv(bm_wd, u_center - hw + ft, u_center + hw - ft, d_in, d_out, z_tr - 0.05, z_tr + 0.03)
    # Batiente central vertical
    box_uv(bm_wd, u_center - 0.04, u_center + 0.04, d_in, d_out + outward_sign * 0.015, z0, z_tr)
    # Zócalo y tableros macizos inferiores de las hojas (0 .. 0.92 m sobre z0)
    z_pan = z0 + 0.92
    box_uv(bm_wd, u_center - hw + ft, u_center + hw - ft, d_in, d_mid, z0, z_pan)
    # Moldura de tableros en relieve en cada hoja
    leaf_w = hw - ft - 0.06
    for s in (-1, 1):
        uc = u_center + s * (0.04 + leaf_w * 0.5)
        box_uv(bm_wd, uc - leaf_w * 0.34, uc + leaf_w * 0.34, d_mid, d_out, z0 + 0.16, z_pan - 0.12)
    # Vidrio oscuro superior + rejilla de hierro en las dos hojas
    box_uv(bm_gl, u_center - hw + ft, u_center + hw - ft, d_in + outward_sign * 0.02, d_mid, z_pan, z1 - ft)
    for s in (-1, 1):
        for k in (0.28, 0.50, 0.72):
            ub = u_center + s * (0.04 + (hw - ft - 0.04) * k)
            box_uv(bm_fe, ub - 0.011, ub + 0.011, d_mid, d_out + outward_sign * 0.01, z_pan + 0.02, z_tr - 0.04)
    for r in (1, 2, 3):
        zr = z_pan + r * (z_tr - z_pan) / 4.0
        box_uv(bm_fe, u_center - hw + ft, u_center + hw - ft, d_mid, d_out + outward_sign * 0.01, zr - 0.012, zr + 0.012)
    # Rejilla en el montante superior
    for i in range(-3, 4):
        ub = u_center + i * ((width - 0.24) / 7.0)
        box_uv(bm_fe, ub - 0.010, ub + 0.010, d_mid, d_out, z_tr + 0.03, z1 - ft)

    if has_transom:
        add_lattice_transom(pc, part_name, orientation, coord_face, u_center,
                            z1 + 0.24, z1 + 0.64, width, outward_sign, evidence=evidence)
    if has_hood:
        add_molded_hood(bm_bl, orientation, coord_face, u_center, z1 + 0.76, width + 0.44,
                        outward_sign, proj=0.25, h_total=0.25)


def add_perforated_wall_strip(bm, orientation, d0, d1, u0, u1, z0, z1, holes):
    """Construye un paño de muro macizo con huecos rectangulares REALES (derrames profundos).
    holes: lista de tuplas (hu0, hu1, hz0, hz1) estrictamente contenidas en [u0,u1] x [z0,z1].
    Particiona el plano (u, z) en rejilla cartesiana limpia y omite celdas dentro de huecos.
    """
    us = sorted(set([u0, u1] + [v for h in holes for v in (h[0], h[1]) if u0 < v < u1]))
    zs = sorted(set([z0, z1] + [v for h in holes for v in (h[2], h[3]) if z0 < v < z1]))
    for i in range(len(us) - 1):
        ua, ub = us[i], us[i + 1]
        if ub - ua < 1e-4:
            continue
        um = 0.5 * (ua + ub)
        for j in range(len(zs) - 1):
            za, zb = zs[j], zs[j + 1]
            if zb - za < 1e-4:
                continue
            zm = 0.5 * (za + zb)
            inside = any(h[0] < um < h[1] and h[2] < zm < h[3] for h in holes)
            if not inside:
                if orientation == 'Y':
                    add_box_bounds(bm, ua, ub, d0, d1, za, zb)
                else:
                    add_box_bounds(bm, d0, d1, ua, ub, za, zb)


def add_wall_lantern(bm_fe, bm_gl, x, y, z, outward_y=-1.0):
    """Pequeño farol mural colonial de hierro forjado junto al balcón frontal (p1_portico & p2_center)."""
    # Brazo curvo y placa a la pared
    add_box_bounds(bm_fe, x - 0.03, x + 0.03, y - 0.02, y + 0.02, z - 0.08, z + 0.08)
    yl = y + outward_y * 0.22
    add_beam_3d(bm_fe, (x, y, z + 0.04), (x, yl, z + 0.10), 0.012, 0.012)
    add_beam_3d(bm_fe, (x, y, z - 0.05), (x, yl * 0.5 + y * 0.5, z + 0.05), 0.010, 0.010)
    # Cuerpo hexagonal del farol y sombrerete
    add_cyl(bm_gl, x, yl, z - 0.14, z + 0.02, 0.055, 0.078, segs=6, smooth=False)
    add_cyl(bm_fe, x, yl, z + 0.02, z + 0.11, 0.105, 0.015, segs=6, smooth=False)
    add_cyl(bm_fe, x, yl, z - 0.18, z - 0.14, 0.018, 0.052, segs=6, smooth=False)


# ==============================================================================
# CONSTRUCCIÓN COMPLETA DE LA INTENDENCIA FLUVIAL
# ==============================================================================

def build_intendencia_fluvial():
    pc = PartCollector()

    # ------------------------------------------------------------------
    # DIMENSIONES MAESTRAS (verificadas sobre rejillas de photo-1, photo-2, photo-3)
    # ------------------------------------------------------------------
    X_HALF = 10.20          # Ancho total: 20.40 m (5 tramos)
    Y_HALF = 6.30           # Fondo total: 12.60 m (3 tramos laterales)
    Y_FRONT = -Y_HALF       # Fachada principal al río: Blender -Y -> glTF +Z
    Y_REAR = +Y_HALF        # Fachada posterior hacia la plaza: Blender +Y -> glTF -Z
    WALL_T = 0.42           # Espesor real de muro de mampostería para derrames profundos

    # Cotas verticales (Z = 0.00 en la base de la explanada y el zócalo)
    Z_PLAZA_TOP   = 0.06
    Z_PLINTH_TOP  = 0.62    # Zócalo blanco corrido
    Z_GWIN_BOT    = 0.62    # Ventanas planta baja nacen sobre el zócalo (photo-1/2!)
    Z_GWIN_TOP    = 3.04    # Altura vano bajo: 2.42 m
    Z_BELT_BOT    = 4.38    # Moldura de entrepiso
    Z_BELT_TOP    = 4.62
    Z_UWIN_BOT    = 5.20    # Ventanas segundo piso
    Z_UWIN_TOP    = 7.56    # Altura vano alto: 2.36 m
    Z_FRIEZE_BOT  = 8.32    # Arquitrabe/friso bajo cornisa
    Z_CORNICE_BOT = 8.58
    Z_CORNICE_TOP = 9.04    # Coronamiento de cornisa principal
    Z_PARAPET_TOP = 9.96    # Tope de albardilla blanca del parapeto
    Z_PIER_TOP    = 10.14   # Machones elevados del parapeto escalonado (proporción exacta photo-2/3!)
    Z_CREST_TOP   = 10.40   # Remate escalonado central

    # Cubierta a cuatro aguas visible sobre el parapeto (photo-3 & photo-2)
    Z_ROOF_EAVE   = 9.52
    Z_ROOF_RIDGE  = 11.84
    RIDGE_HALF_X  = 3.95

    # Ejes de tramos y pilastras (5 tramos frontales, 3 tramos laterales)
    FRONT_BAY_XS   = [-7.68, -4.02, 0.0, +4.02, +7.68]
    FRONT_PIL_XS   = [-5.85, -2.19, +2.19, +5.85]
    SIDE_BAY_YS    = [-3.74, 0.0, +3.74]
    SIDE_PIL_YS    = [-1.87, +1.87]
    WIN_W          = 1.34   # Ancho estándar de ventanas republicanas

    # ------------------------------------------------------------------
    # 1. CUERPO PRINCIPAL DE DOS PLANTAS (muros perforados + núcleo + zócalo)
    # ------------------------------------------------------------------
    p_body = "Cuerpo principal de dos plantas"
    bm_b_az = pc.get(p_body, "azul_estuco", "building", "documented")
    bm_b_zo = pc.get(p_body, "blanco_zocalo", "building", "documented")
    bm_b_bl = pc.get(p_body, "blanco_moldura", "building", "documented")

    # Núcleo interior sólido retranqueado 0.44 m tras los muros exteriores
    # (cierra el volumen herméticamente sin bloquear ningún derrame de ventana!)
    add_box_bounds(bm_b_az, -X_HALF + WALL_T + 0.02, X_HALF - WALL_T - 0.02,
                   Y_FRONT + WALL_T + 0.02, Y_REAR - WALL_T - 0.02,
                   0.0, Z_ROOF_EAVE)
    # Losa superior interior cerrando bajo la cubierta (inferred)
    bm_core_inf = pc.get("Estructura interior y base de cubierta", "blanco_zocalo", "building", "inferred")
    add_box_bounds(bm_core_inf, -X_HALF + 0.24, X_HALF - 0.24,
                   Y_FRONT + 0.24, Y_REAR - 0.24, Z_CORNICE_TOP - 0.14, Z_ROOF_EAVE + 0.02)

    # Muro FRONTAL perforado (-Y = Y_FRONT .. Y_FRONT + WALL_T)
    front_holes = []
    # 4 tramos laterales (ventanas bajas + celosías + ventanas altas)
    for bx in (-7.68, -4.02, +4.02, +7.68):
        front_holes.append((bx - WIN_W * 0.5, bx + WIN_W * 0.5, Z_GWIN_BOT, Z_GWIN_TOP))
        front_holes.append((bx - WIN_W * 0.5, bx + WIN_W * 0.5, Z_GWIN_TOP + 0.26, Z_GWIN_TOP + 0.66))
        front_holes.append((bx - WIN_W * 0.5, bx + WIN_W * 0.5, Z_UWIN_BOT, Z_UWIN_TOP))
    # Tramo central frontal: puerta principal + 2 ventanitas laterales bajas + celosías
    front_holes.append((-0.78, +0.78, 0.42, Z_GWIN_TOP))
    front_holes.append((-0.78, +0.78, Z_GWIN_TOP + 0.24, Z_GWIN_TOP + 0.64))
    for sx in (-1.28, +1.28):
        front_holes.append((sx - 0.19, sx + 0.19, 0.62, Z_GWIN_TOP))
        front_holes.append((sx - 0.19, sx + 0.19, Z_GWIN_TOP + 0.24, Z_GWIN_TOP + 0.64))
    # Tramo central superior (tras el balcón frontal): puerta francesa central + 2 ranuras verticales estrechas (p1_portico!)
    front_holes.append((-0.60, +0.60, 4.75, Z_UWIN_TOP))
    for sx in (-1.14, +1.14):
        front_holes.append((sx - 0.15, sx + 0.15, 5.18, Z_UWIN_TOP))

    add_perforated_wall_strip(bm_b_az, 'Y', Y_FRONT, Y_FRONT + WALL_T,
                              -X_HALF, X_HALF, 0.0, Z_CORNICE_TOP, front_holes)

    # Muros LATERALES perforados (-X documentado en photo-1 y +X simétrico con balcón volado)
    for sign_x in (-1.0, +1.0):
        side_holes = []
        for by in SIDE_BAY_YS:
            if abs(by) < 0.01:
                # Tramo central lateral: puerta baja + celosía + puerta alta hacia el balcón volado
                side_holes.append((by - 0.66, by + 0.66, 0.06, Z_GWIN_TOP))
                side_holes.append((by - 0.66, by + 0.66, Z_GWIN_TOP + 0.26, Z_GWIN_TOP + 0.66))
                side_holes.append((by - 0.62, by + 0.62, 4.82, Z_UWIN_TOP))
            else:
                # Tramos extremos laterales: ventana baja + celosía + ventana alta
                side_holes.append((by - WIN_W * 0.5, by + WIN_W * 0.5, Z_GWIN_BOT, Z_GWIN_TOP))
                side_holes.append((by - WIN_W * 0.5, by + WIN_W * 0.5, Z_GWIN_TOP + 0.26, Z_GWIN_TOP + 0.66))
                side_holes.append((by - WIN_W * 0.5, by + WIN_W * 0.5, Z_UWIN_BOT, Z_UWIN_TOP))
        x_out = sign_x * X_HALF
        x_in = sign_x * (X_HALF - WALL_T)
        add_perforated_wall_strip(bm_b_az, 'X', x_in, x_out,
                                  Y_FRONT + WALL_T, Y_REAR - WALL_T, 0.0, Z_CORNICE_TOP, side_holes)

    # Zócalo blanco corrido perimetral (Z = 0.00 .. Z_PLINTH_TOP, apoya firme en Z = 0)
    # Frente (-Y): a izquierda y derecha del pórtico
    for xa, xb in [(-X_HALF - 0.09, -2.56), (+2.56, +X_HALF + 0.09)]:
        add_box_bounds(bm_b_zo, xa, xb, Y_FRONT - 0.09, Y_FRONT + 0.04, 0.0, Z_PLINTH_TOP - 0.07)
        add_box_bounds(bm_b_bl, xa, xb, Y_FRONT - 0.11, Y_FRONT + 0.04, Z_PLINTH_TOP - 0.07, Z_PLINTH_TOP, bevel=0.012)
    # Costados (±X): interrumpido únicamente en la puerta central (Y = -0.68 .. +0.68)
    for sign_x in (-1.0, +1.0):
        xa = sign_x * (X_HALF - 0.04)
        xb = sign_x * (X_HALF + 0.09)
        xc = sign_x * (X_HALF + 0.11)
        for ya, yb in [(Y_FRONT - 0.09, -0.68), (+0.68, Y_REAR + 0.09)]:
            add_box_bounds(bm_b_zo, xa, xb, ya, yb, 0.0, Z_PLINTH_TOP - 0.07)
            add_box_bounds(bm_b_bl, xa, xc, ya, yb, Z_PLINTH_TOP - 0.07, Z_PLINTH_TOP, bevel=0.012)

    # ------------------------------------------------------------------
    # 2. ESQUINEROS BLANCOS ALMOHADILLADOS Y PILASTRAS BANDEADAS
    # ------------------------------------------------------------------
    p_quoins = "Esquineros y pilastras almohadilladas"
    bm_q_bl = pc.get(p_quoins, "blanco_moldura", "building", "documented")

    # Cursos horizontales exactos (9 hiladas en planta baja, 8 hiladas en planta alta — photo-1/2!)
    def build_rustication_courses(z_start, z_end, n_courses, start_long=True):
        step = (z_end - z_start) / n_courses
        gap = 0.026
        courses = []
        for i in range(n_courses):
            za = z_start + i * step + gap * 0.5
            zb = z_start + (i + 1) * step - gap * 0.5
            is_long = ((i % 2 == 0) == start_long)
            courses.append((za, zb, is_long))
        return courses

    g_courses = build_rustication_courses(Z_PLINTH_TOP, Z_BELT_BOT, 9, start_long=True)
    u_courses = build_rustication_courses(Z_BELT_TOP, Z_FRIEZE_BOT, 8, start_long=False)
    all_courses = g_courses + u_courses

    # 4 esquineros blancos envolventes (alternando largo 1.08 m / corto 0.84 m!)
    q_proj = 0.078
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            cx_edge = sx * X_HALF
            cy_edge = sy * Y_HALF
            # Núcleo de fondo blanco continuo en la junta para que no se asome azul por la grieta
            add_box_bounds(bm_q_bl,
                           cx_edge - sx * 0.80, cx_edge + sx * 0.025,
                           cy_edge - sy * 0.80, cy_edge + sy * 0.025,
                           Z_PLINTH_TOP, Z_FRIEZE_BOT)
            for za, zb, is_long in all_courses:
                w_x = 1.08 if is_long else 0.84
                w_y = 0.84 if is_long else 1.08
                # Brazo en L sin solape coplanar (elimina todo z-fighting en la arista esquinera!)
                # Brazo sobre el frente/posterior (cubre la esquina completa)
                add_box_bounds(bm_q_bl,
                               cx_edge - sx * w_x, cx_edge + sx * q_proj,
                               cy_edge - sy * 0.14, cy_edge + sy * q_proj,
                               za, zb)
                # Brazo sobre el costado (arranca limpiamente donde termina el brazo frontal)
                add_box_bounds(bm_q_bl,
                               cx_edge - sx * 0.14, cx_edge + sx * q_proj,
                               cy_edge - sy * w_y, cy_edge - sy * 0.14,
                               za, zb)

    # Pilastras intermedias almohadilladas (4 frontales, 2 en cada costado)
    pil_w = 0.62
    pil_proj = 0.068
    for px in FRONT_PIL_XS:
        # Base continua tras las juntas
        add_box_bounds(bm_q_bl, px - pil_w * 0.48, px + pil_w * 0.48,
                       Y_FRONT - 0.025, Y_FRONT + 0.03, Z_PLINTH_TOP, Z_FRIEZE_BOT)
        for za, zb, _ in all_courses:
            add_box_bounds(bm_q_bl, px - pil_w * 0.5, px + pil_w * 0.5,
                           Y_FRONT - pil_proj, Y_FRONT + 0.02, za, zb)

    for sign_x in (-1.0, +1.0):
        x_face = sign_x * X_HALF
        for py in SIDE_PIL_YS:
            add_box_bounds(bm_q_bl, x_face - sign_x * 0.03, x_face + sign_x * 0.025,
                           py - pil_w * 0.48, py + pil_w * 0.48, Z_PLINTH_TOP, Z_FRIEZE_BOT)
            for za, zb, _ in all_courses:
                add_box_bounds(bm_q_bl, x_face - sign_x * 0.02, x_face + sign_x * pil_proj,
                               py - pil_w * 0.5, py + pil_w * 0.5, za, zb)

    # ------------------------------------------------------------------
    # 3. MOLDURA DE ENTREPISO, CORNISA DENTICULADA Y PARAPETO ESCALONADO
    # ------------------------------------------------------------------
    p_corn = "Cornisa, moldura de entrepiso y parapeto escalonado"
    bm_c_bl = pc.get(p_corn, "blanco_moldura", "building", "documented")
    bm_c_az = pc.get(p_corn, "azul_estuco", "building", "documented")
    bm_c_as = pc.get(p_corn, "azul_sombra", "building", "documented")

    # 3A. Moldura continua de entrepiso (3 escalones blancos rodeando los 4 frentes)
    add_box_bounds(bm_c_bl, -X_HALF - 0.11, X_HALF + 0.11, Y_FRONT - 0.11, Y_REAR + 0.11,
                   Z_BELT_BOT, Z_BELT_BOT + 0.07)
    add_box_bounds(bm_c_bl, -X_HALF - 0.18, X_HALF + 0.18, Y_FRONT - 0.18, Y_REAR + 0.18,
                   Z_BELT_BOT + 0.07, Z_BELT_TOP - 0.05, bevel=0.010)
    add_box_bounds(bm_c_bl, -X_HALF - 0.14, X_HALF + 0.14, Y_FRONT - 0.14, Y_REAR + 0.14,
                   Z_BELT_TOP - 0.05, Z_BELT_TOP)

    # 3B. Arquitrabe/friso superior + cornisa denticulada volada (Z = 8.32 .. 9.04)
    # Banda de arquitrabe blanca continua
    add_box_bounds(bm_c_bl, -X_HALF - 0.09, X_HALF + 0.09, Y_FRONT - 0.09, Y_REAR + 0.09,
                   Z_FRIEZE_BOT, Z_CORNICE_BOT)
    # Fondo continuo blanco de la faja de dentículos (evita huecos negros entre dentículos!)
    add_box_bounds(bm_c_bl, -X_HALF - 0.17, X_HALF + 0.17, Y_FRONT - 0.17, Y_REAR + 0.17,
                   Z_CORNICE_BOT, Z_CORNICE_BOT + 0.21)
    # Filete de apoyo bajo los dentículos
    add_box_bounds(bm_c_bl, -X_HALF - 0.21, X_HALF + 0.21, Y_FRONT - 0.21, Y_REAR + 0.21,
                   Z_CORNICE_BOT, Z_CORNICE_BOT + 0.065)
    # Hilera fina y cálida de DENTÍCULOS clásicos sobresaliendo limpiamente del fondo blanco
    zd0 = Z_CORNICE_BOT + 0.065
    zd1 = Z_CORNICE_BOT + 0.195
    n_dent_x = 58
    for i in range(n_dent_x):
        dx = -(X_HALF + 0.15) + (i + 0.5) * (2.0 * (X_HALF + 0.15) / n_dent_x)
        add_box_bounds(bm_c_bl, dx - 0.072, dx + 0.072, Y_FRONT - 0.255, Y_FRONT - 0.165, zd0, zd1)
        add_box_bounds(bm_c_bl, dx - 0.072, dx + 0.072, Y_REAR + 0.165, Y_REAR + 0.255, zd0, zd1)
    n_dent_y = 36
    for j in range(n_dent_y):
        dy = -(Y_HALF + 0.15) + (j + 0.5) * (2.0 * (Y_HALF + 0.15) / n_dent_y)
        add_box_bounds(bm_c_bl, -X_HALF - 0.255, -X_HALF - 0.165, dy - 0.072, dy + 0.072, zd0, zd1)
        add_box_bounds(bm_c_bl, +X_HALF + 0.165, +X_HALF + 0.255, dy - 0.072, dy + 0.072, zd0, zd1)

    # Gran corona y cimacio saliente de la cornisa (vuelo de 0.48 m!)
    add_box_bounds(bm_c_bl, -X_HALF - 0.34, X_HALF + 0.34, Y_FRONT - 0.34, Y_REAR + 0.34,
                   Z_CORNICE_BOT + 0.195, Z_CORNICE_TOP - 0.16)
    add_box_bounds(bm_c_bl, -X_HALF - 0.48, X_HALF + 0.48, Y_FRONT - 0.48, Y_REAR + 0.48,
                   Z_CORNICE_TOP - 0.16, Z_CORNICE_TOP, bevel=0.015)

    # 3C. PARAPETO ESCALONADO CON REMATE CENTRAL Y GÁRGOLAS DE DESAGÜE (Z = 9.04 .. 10.52)
    pt = 0.42  # espesor del parapeto perimetral (hueco al centro para que nazca la teja!)
    # Base blanca del parapeto (4 muros formando anillo abierto arriba!)
    add_box_bounds(bm_c_bl, -X_HALF - 0.06, X_HALF + 0.06, Y_FRONT - 0.06, Y_FRONT + pt, Z_CORNICE_TOP, Z_CORNICE_TOP + 0.22)
    add_box_bounds(bm_c_bl, -X_HALF - 0.06, X_HALF + 0.06, Y_REAR - pt, Y_REAR + 0.06, Z_CORNICE_TOP, Z_CORNICE_TOP + 0.22)
    add_box_bounds(bm_c_bl, -X_HALF - 0.06, -X_HALF + pt, Y_FRONT + pt, Y_REAR - pt, Z_CORNICE_TOP, Z_CORNICE_TOP + 0.22)
    add_box_bounds(bm_c_bl, +X_HALF - pt, +X_HALF + 0.06, Y_FRONT + pt, Y_REAR - pt, Z_CORNICE_TOP, Z_CORNICE_TOP + 0.22)

    # Paños azules del parapeto + albardilla blanca corrida
    add_box_bounds(bm_c_az, -X_HALF + 0.02, X_HALF - 0.02, Y_FRONT, Y_FRONT + pt - 0.04, Z_CORNICE_TOP + 0.22, Z_PARAPET_TOP - 0.11)
    add_box_bounds(bm_c_az, -X_HALF + 0.02, X_HALF - 0.02, Y_REAR - pt + 0.04, Y_REAR, Z_CORNICE_TOP + 0.22, Z_PARAPET_TOP - 0.11)
    add_box_bounds(bm_c_az, -X_HALF, -X_HALF + pt - 0.04, Y_FRONT + pt - 0.04, Y_REAR - pt + 0.04, Z_CORNICE_TOP + 0.22, Z_PARAPET_TOP - 0.11)
    add_box_bounds(bm_c_az, +X_HALF - pt + 0.04, +X_HALF, Y_FRONT + pt - 0.04, Y_REAR - pt + 0.04, Z_CORNICE_TOP + 0.22, Z_PARAPET_TOP - 0.11)

    # Albardilla blanca continua coronando el parapeto
    add_box_bounds(bm_c_bl, -X_HALF - 0.08, X_HALF + 0.08, Y_FRONT - 0.08, Y_FRONT + pt + 0.04, Z_PARAPET_TOP - 0.11, Z_PARAPET_TOP, bevel=0.012)
    add_box_bounds(bm_c_bl, -X_HALF - 0.08, X_HALF + 0.08, Y_REAR - pt - 0.04, Y_REAR + 0.08, Z_PARAPET_TOP - 0.11, Z_PARAPET_TOP, bevel=0.012)
    add_box_bounds(bm_c_bl, -X_HALF - 0.08, -X_HALF + pt + 0.04, Y_FRONT + pt + 0.04, Y_REAR - pt - 0.04, Z_PARAPET_TOP - 0.11, Z_PARAPET_TOP, bevel=0.012)
    add_box_bounds(bm_c_bl, +X_HALF - pt - 0.04, +X_HALF + 0.08, Y_FRONT + pt + 0.04, Y_REAR - pt - 0.04, Z_PARAPET_TOP - 0.11, Z_PARAPET_TOP, bevel=0.012)

    # Machones blancos elevados en las 4 esquinas y sobre TODAS las pilastras (efecto escalonado/almenado!)
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            x0, x1 = sx * X_HALF - sx * 0.94, sx * X_HALF + sx * 0.08
            y0, y1 = sy * Y_HALF - sy * 0.94, sy * Y_HALF + sy * 0.08
            # Brazos en L estrictamente sin solape coplanar en la esquina
            add_box_bounds(bm_c_bl, x0, x1, sy * Y_HALF - sy * 0.44, sy * Y_HALF + sy * 0.08, Z_CORNICE_TOP, Z_PIER_TOP - 0.10)
            add_box_bounds(bm_c_bl, sx * X_HALF - sx * 0.44, sx * X_HALF + sx * 0.08, y0, sy * Y_HALF - sy * 0.44, Z_CORNICE_TOP, Z_PIER_TOP - 0.10)
            add_box_bounds(bm_c_bl, x0 - sx * 0.04, x1 + sx * 0.04, sy * Y_HALF - sy * 0.48, sy * Y_HALF + sy * 0.12, Z_PIER_TOP - 0.10, Z_PIER_TOP, bevel=0.012)
            add_box_bounds(bm_c_bl, sx * X_HALF - sx * 0.48, sx * X_HALF + sx * 0.12, y0 - sy * 0.04, sy * Y_HALF - sy * 0.48, Z_PIER_TOP - 0.10, Z_PIER_TOP, bevel=0.012)

    # Machones sobre pilastras frontales y posteriores
    for px in FRONT_PIL_XS:
        is_center_pair = abs(abs(px) - 2.19) < 0.1
        z_ptop = Z_PIER_TOP + (0.08 if is_center_pair else 0.0)
        for y_sign in (-1.0, +1.0):
            yf = y_sign * Y_HALF
            add_box_bounds(bm_c_bl, px - 0.36, px + 0.36, yf - y_sign * 0.44, yf + y_sign * 0.09, Z_CORNICE_TOP, z_ptop - 0.10)
            add_box_bounds(bm_c_bl, px - 0.42, px + 0.42, yf - y_sign * 0.48, yf + y_sign * 0.13, z_ptop - 0.10, z_ptop, bevel=0.012)

    # Machones sobre pilastras laterales (±X)
    for sign_x in (-1.0, +1.0):
        xf = sign_x * X_HALF
        for py in SIDE_PIL_YS:
            add_box_bounds(bm_c_bl, xf - sign_x * 0.44, xf + sign_x * 0.09, py - 0.36, py + 0.36, Z_CORNICE_TOP, Z_PIER_TOP - 0.10)
            add_box_bounds(bm_c_bl, xf - sign_x * 0.48, xf + sign_x * 0.13, py - 0.42, py + 0.42, Z_PIER_TOP - 0.10, Z_PIER_TOP, bevel=0.012)

    # Remate central escalonado con cartela azul enmarcada en blanco (p1_portico, p2_center, p3_building!)
    for y_sign in (-1.0, +1.0):
        yf = y_sign * Y_HALF
        y_in = yf - y_sign * 0.40
        y_out = yf + y_sign * 0.04
        # Tablero azul elevado en el centro con hombros escalonados
        add_box_bounds(bm_c_as, -1.86, +1.86, y_in, y_out, Z_CORNICE_TOP + 0.22, Z_CREST_TOP - 0.18)
        add_box_bounds(bm_c_as, -1.48, +1.48, y_in, y_out, Z_CREST_TOP - 0.18, Z_CREST_TOP - 0.04)
        # Marco blanco escalonado que bordea las muescas superiores (idéntico a p2_center.jpg!)
        y_trim = yf + y_sign * 0.095
        add_box_bounds(bm_c_bl, -1.56, +1.56, y_in - y_sign * 0.04, y_trim, Z_CREST_TOP - 0.08, Z_CREST_TOP + 0.02, bevel=0.010)
        for sx in (-1.0, +1.0):
            # Escalón vertical y hombro horizontal del marco central
            add_box_bounds(bm_c_bl, sx * 1.44, sx * 1.56, y_in, y_trim, Z_CREST_TOP - 0.34, Z_CREST_TOP - 0.06)
            add_box_bounds(bm_c_bl, sx * 1.56, sx * 1.88, y_in, y_trim, Z_CREST_TOP - 0.34, Z_CREST_TOP - 0.24)
            add_box_bounds(bm_c_bl, sx * 1.76, sx * 1.88, y_in, y_trim, Z_CORNICE_TOP + 0.20, Z_CREST_TOP - 0.24)

    # Pequeñas gárgolas / desagües blancos de aguas lluvias saliendo del parapeto (visibles en p1_side_flank y p2_left_bays!)
    for bx in (-7.68, -4.02, +4.02, +7.68):
        for y_sign in (-1.0, +1.0):
            yf = y_sign * Y_HALF
            add_box_bounds(bm_c_bl, bx - 0.10, bx + 0.10, yf - y_sign * 0.02, yf + y_sign * 0.32,
                           Z_CORNICE_TOP + 0.14, Z_CORNICE_TOP + 0.27)
    for sign_x in (-1.0, +1.0):
        xf = sign_x * X_HALF
        for by in SIDE_BAY_YS:
            add_box_bounds(bm_c_bl, xf - sign_x * 0.02, xf + sign_x * 0.32, by - 0.10, by + 0.10,
                           Z_CORNICE_TOP + 0.14, Z_CORNICE_TOP + 0.27)

    # ------------------------------------------------------------------
    # 4. PÓRTICO FRONTAL DE PILARES CLÁSICOS PAREADOS (photo-1 & photo-3)
    # ------------------------------------------------------------------
    p_port = "Pórtico frontal de columnas clásicas"
    bm_p_bl = pc.get(p_port, "blanco_moldura", "building", "documented")
    bm_p_zo = pc.get(p_port, "blanco_zocalo", "building", "documented")
    bm_p_az = pc.get(p_port, "azul_sombra", "building", "documented")

    Y_PORT_OUT = -8.14      # Proyección del pórtico: 1.84 m desde Y_FRONT = -6.30
    X_PORT_HALF = 2.58      # Ancho total: 5.16 m (alineado con pilastras ±2.19)
    Z_PORT_FLOOR = 0.42
    Z_PORT_ENT_BOT = 3.98
    Z_PORT_DECK = 4.72

    # Podio del pórtico + peldaños frontales de acceso (apoyado exactamente en Z = 0)
    add_box_bounds(bm_p_zo, -X_PORT_HALF, X_PORT_HALF, Y_PORT_OUT, Y_FRONT + 0.08, 0.0, Z_PORT_FLOOR)
    # 3 peldaños frontales centrados hacia el vano de acceso
    for step_i, (sz0, sz1, sy_out) in enumerate([
        (0.00, 0.14, Y_PORT_OUT - 0.56),
        (0.14, 0.28, Y_PORT_OUT - 0.36),
        (0.28, 0.42, Y_PORT_OUT - 0.16),
    ]):
        add_box_bounds(bm_p_zo, -1.24, +1.24, sy_out, Y_PORT_OUT + 0.04, sz0, sz1)

    # Pedestales gemelos compartidos para cada par de pilares frontales (p1_portico & p3_building!)
    Z_PED_TOP = 0.64
    for sx in (-1.0, +1.0):
        px_out = sx * 2.30
        px_in = sx * 1.38
        xa, xb = min(px_out, px_in) - 0.32, max(px_out, px_in) + 0.32
        add_box_bounds(bm_p_zo, xa, xb, Y_PORT_OUT - 0.06, Y_PORT_OUT + 0.62, 0.0, Z_PED_TOP - 0.08)
        add_box_bounds(bm_p_bl, xa - 0.04, xb + 0.04, Y_PORT_OUT - 0.10, Y_PORT_OUT + 0.66, Z_PED_TOP - 0.08, Z_PED_TOP, bevel=0.012)
        # Murete/banca baja lateral del pórtico entre pilar frontal y pilastra trasera (p1_portico!)
        add_box_bounds(bm_p_zo, sx * 2.02, sx * 2.54, Y_PORT_OUT + 0.58, Y_FRONT + 0.04, 0.0, Z_PED_TOP - 0.08)
        add_box_bounds(bm_p_bl, sx * 1.98, sx * 2.58, Y_PORT_OUT + 0.56, Y_FRONT + 0.04, Z_PED_TOP - 0.08, Z_PED_TOP, bevel=0.010)

        # PAR DE PILARES FRONTALES CON CAPITEL CORINTIO/COMPUESTO (exterior e interior!)
        add_corinthian_pier(pc, p_port, px_out, Y_PORT_OUT + 0.28, Z_PED_TOP, Z_PORT_ENT_BOT, shaft_w=0.44, evidence="documented")
        add_corinthian_pier(pc, p_port, px_in,  Y_PORT_OUT + 0.28, Z_PED_TOP, Z_PORT_ENT_BOT, shaft_w=0.44, evidence="documented")
        # Pilastra adosada trasera contra el muro azul del edificio
        add_corinthian_pier(pc, p_port, px_out, Y_FRONT - 0.16, Z_PED_TOP, Z_PORT_ENT_BOT, shaft_w=0.42, engaged_y=True, evidence="documented")

    # Entablamento clásico del pórtico (Z = 4.04 .. 4.80) con paneles azules rehundidos en el friso (p1_portico!)
    # Arquitrabe escalonado
    add_box_bounds(bm_p_bl, -X_PORT_HALF - 0.06, X_PORT_HALF + 0.06, Y_PORT_OUT - 0.06, Y_FRONT + 0.06,
                   Z_PORT_ENT_BOT, Z_PORT_ENT_BOT + 0.16, bevel=0.010)
    # Friso blanco principal
    add_box_bounds(bm_p_bl, -X_PORT_HALF, X_PORT_HALF, Y_PORT_OUT, Y_FRONT + 0.06,
                   Z_PORT_ENT_BOT + 0.16, Z_PORT_DECK - 0.22)
    # 3 paneles azules rehundidos/enmarcados en el friso frontal (p1_portico!)
    for pa, pb in [(-2.36, -1.32), (-1.04, +1.04), (+1.32, +2.36)]:
        add_box_bounds(bm_p_az, pa, pb, Y_PORT_OUT - 0.015, Y_PORT_OUT + 0.04, Z_PORT_ENT_BOT + 0.24, Z_PORT_DECK - 0.30)
        # Filetes blancos enmarcando el panel azul
        add_box_bounds(bm_p_bl, pa - 0.05, pb + 0.05, Y_PORT_OUT - 0.045, Y_PORT_OUT + 0.01, Z_PORT_ENT_BOT + 0.20, Z_PORT_ENT_BOT + 0.25)
        add_box_bounds(bm_p_bl, pa - 0.05, pb + 0.05, Y_PORT_OUT - 0.045, Y_PORT_OUT + 0.01, Z_PORT_DECK - 0.31, Z_PORT_DECK - 0.26)
        add_box_bounds(bm_p_bl, pa - 0.05, pa, Y_PORT_OUT - 0.045, Y_PORT_OUT + 0.01, Z_PORT_ENT_BOT + 0.25, Z_PORT_DECK - 0.31)
        add_box_bounds(bm_p_bl, pb, pb + 0.05, Y_PORT_OUT - 0.045, Y_PORT_OUT + 0.01, Z_PORT_ENT_BOT + 0.25, Z_PORT_DECK - 0.31)
    # 2 paneles azules en los frisos laterales del pórtico (claramente visible en p1_portico!)
    for sx in (-1.0, +1.0):
        xf = sx * X_PORT_HALF
        add_box_bounds(bm_p_az, xf - sx * 0.03, xf + sx * 0.015, Y_PORT_OUT + 0.24, Y_FRONT - 0.24, Z_PORT_ENT_BOT + 0.24, Z_PORT_DECK - 0.30)
        add_box_bounds(bm_p_bl, xf - sx * 0.01, xf + sx * 0.045, Y_PORT_OUT + 0.20, Y_FRONT - 0.20, Z_PORT_ENT_BOT + 0.20, Z_PORT_ENT_BOT + 0.25)
        add_box_bounds(bm_p_bl, xf - sx * 0.01, xf + sx * 0.045, Y_PORT_OUT + 0.20, Y_FRONT - 0.20, Z_PORT_DECK - 0.31, Z_PORT_DECK - 0.26)
        add_box_bounds(bm_p_bl, xf - sx * 0.01, xf + sx * 0.045, Y_PORT_OUT + 0.20, Y_PORT_OUT + 0.25, Z_PORT_ENT_BOT + 0.25, Z_PORT_DECK - 0.31)
        add_box_bounds(bm_p_bl, xf - sx * 0.01, xf + sx * 0.045, Y_FRONT - 0.25, Y_FRONT - 0.20, Z_PORT_ENT_BOT + 0.25, Z_PORT_DECK - 0.31)

    # Cornisa saliente del pórtico (losa del balcón frontal superior)
    add_box_bounds(bm_p_bl, -X_PORT_HALF - 0.14, X_PORT_HALF + 0.14, Y_PORT_OUT - 0.14, Y_FRONT + 0.06,
                   Z_PORT_DECK - 0.22, Z_PORT_DECK - 0.11, bevel=0.010)
    add_box_bounds(bm_p_bl, -X_PORT_HALF - 0.24, X_PORT_HALF + 0.24, Y_PORT_OUT - 0.24, Y_FRONT + 0.06,
                   Z_PORT_DECK - 0.11, Z_PORT_DECK, bevel=0.014)

    # Puerta principal de doble hoja + dos ventanillas estrechas + celosías dentro del pórtico
    add_double_door(pc, p_port, 'Y', Y_FRONT, 0.0, Z_PORT_FLOOR, Z_GWIN_TOP, 1.56,
                    outward_sign=-1.0, has_transom=True, has_hood=False, evidence="documented")
    for sx in (-1.28, +1.28):
        add_ground_grilled_window(pc, p_port, 'Y', Y_FRONT, sx, 0.62, Z_GWIN_TOP, 0.38,
                                  outward_sign=-1.0, has_transom=True, has_hood=False, evidence="documented")

    # ------------------------------------------------------------------
    # 5. BALCÓN FRONTAL SUPERIOR CON BALAUSTRADA (photo-1 & photo-3)
    # ------------------------------------------------------------------
    p_fbal = "Balcón frontal sobre el pórtico"
    bm_fb_bl = pc.get(p_fbal, "blanco_moldura", "building", "documented")
    bm_fb_zo = pc.get(p_fbal, "blanco_zocalo", "building", "documented")
    bm_fb_fe = pc.get(p_fbal, "hierro_reja", "building", "documented")
    bm_fb_gl = pc.get(p_fbal, "vidrio_osc", "building", "documented")

    Z_BAL_BASE_TOP = Z_PORT_DECK + 0.22    # 5.02 m
    Z_BAL_RAIL_BOT = Z_PORT_DECK + 0.90    # 5.70 m
    Z_BAL_TOP      = Z_PORT_DECK + 1.04    # 5.84 m
    Y_BAL_FRONT    = Y_PORT_OUT + 0.16     # -7.98 m (centro de la balaustrada frontal)
    X_BAL_SIDE     = X_PORT_HALF - 0.16    # ±2.42 m (centro de los retornos laterales)

    # Piso del balcón
    add_box_bounds(bm_fb_zo, -X_BAL_SIDE, X_BAL_SIDE, Y_BAL_FRONT, Y_FRONT + 0.04, Z_PORT_DECK, Z_PORT_DECK + 0.05)

    # Zócalo y pasamanos de la balaustrada frontal (3 lados)
    add_box_bounds(bm_fb_bl, -X_BAL_SIDE - 0.15, X_BAL_SIDE + 0.15, Y_BAL_FRONT - 0.14, Y_BAL_FRONT + 0.14, Z_PORT_DECK, Z_BAL_BASE_TOP)
    add_box_bounds(bm_fb_bl, -X_BAL_SIDE - 0.18, X_BAL_SIDE + 0.18, Y_BAL_FRONT - 0.18, Y_BAL_FRONT + 0.18, Z_BAL_RAIL_BOT, Z_BAL_TOP, bevel=0.012)
    for sx in (-1.0, +1.0):
        xc = sx * X_BAL_SIDE
        add_box_bounds(bm_fb_bl, xc - 0.14, xc + 0.14, Y_BAL_FRONT + 0.14, Y_FRONT + 0.04, Z_PORT_DECK, Z_BAL_BASE_TOP)
        add_box_bounds(bm_fb_bl, xc - 0.18, xc + 0.18, Y_BAL_FRONT + 0.18, Y_FRONT + 0.04, Z_BAL_RAIL_BOT, Z_BAL_TOP, bevel=0.012)

    # 4 pedestales frontales + 2 medios pedestales contra el muro (dividiendo en 3 tramos frontales + 2 laterales!)
    for px in (-X_BAL_SIDE, -1.16, +1.16, +X_BAL_SIDE):
        add_box_bounds(bm_fb_bl, px - 0.18, px + 0.18, Y_BAL_FRONT - 0.18, Y_BAL_FRONT + 0.18, Z_PORT_DECK, Z_BAL_TOP + 0.02, bevel=0.010)
        add_box_bounds(bm_fb_bl, px - 0.21, px + 0.21, Y_BAL_FRONT - 0.21, Y_BAL_FRONT + 0.21, Z_BAL_TOP - 0.08, Z_BAL_TOP + 0.04, bevel=0.012)
    for sx in (-1.0, +1.0):
        xc = sx * X_BAL_SIDE
        add_box_bounds(bm_fb_bl, xc - 0.18, xc + 0.18, Y_FRONT - 0.28, Y_FRONT + 0.04, Z_PORT_DECK, Z_BAL_TOP + 0.02, bevel=0.010)

    # Balaustres torneados en los 3 tramos frontales (4 + 8 + 4 = 16) y 2 retornos laterales (5 + 5 = 10)
    for xa, xb, n_b in [(-X_BAL_SIDE + 0.22, -1.16 - 0.22, 4), (-1.16 + 0.22, +1.16 - 0.22, 8), (+1.16 + 0.22, +X_BAL_SIDE - 0.22, 4)]:
        for i in range(n_b):
            bx = xa + (i + 0.5) * (xb - xa) / n_b
            add_republican_baluster(bm_fb_bl, bx, Y_BAL_FRONT, Z_BAL_BASE_TOP, Z_BAL_RAIL_BOT, r_base=0.068)
    for sx in (-1.0, +1.0):
        xc = sx * X_BAL_SIDE
        ya, yb = Y_BAL_FRONT + 0.22, Y_FRONT - 0.32
        for j in range(5):
            by = ya + (j + 0.5) * (yb - ya) / 5
            add_republican_baluster(bm_fb_bl, xc, by, Z_BAL_BASE_TOP, Z_BAL_RAIL_BOT, r_base=0.068)

    # Puerta francesa central + 2 ventanitas verticales estrechas + 2 faroles murales (p1_portico!)
    add_double_door(pc, p_fbal, 'Y', Y_FRONT, 0.0, 4.75, Z_UWIN_TOP, 1.20,
                    outward_sign=-1.0, has_transom=False, has_hood=False, evidence="documented")
    for sx in (-1.14, +1.14):
        add_upper_casement_window(pc, p_fbal, 'Y', Y_FRONT, sx, 5.18, Z_UWIN_TOP, 0.30,
                                  outward_sign=-1.0, cols=1, rows=5, has_sill=False, has_hood=False, evidence="documented")
    for sx in (-1.46, +1.46):
        add_wall_lantern(bm_fb_fe, bm_fb_gl, sx, Y_FRONT - 0.01, 6.72, outward_y=-1.0)

    # ------------------------------------------------------------------
    # 6. BALCONES LATERALES VOLADOS SOBRE MÉNSULAS CURVAS (+X y -X, photo-1!)
    # ------------------------------------------------------------------
    p_sbal = "Balcones laterales en voladizo"
    bm_sb_bl = pc.get(p_sbal, "blanco_moldura", "building", "documented")
    bm_sb_zo = pc.get(p_sbal, "blanco_zocalo", "building", "documented")

    SBAL_PROJ = 0.94
    SBAL_HW   = 1.24  # Ancho total along Y: 2.48 m (centrado en Y = 0.0)
    Z_SBAL_SLAB0 = 4.56
    Z_SBAL_SLAB1 = 4.82
    Z_SBAL_BASE1 = 5.02
    Z_SBAL_RAIL0 = 5.68
    Z_SBAL_TOP   = 5.82

    for sign_x in (-1.0, +1.0):
        x_w = sign_x * X_HALF
        x_out = sign_x * (X_HALF + SBAL_PROJ)
        x_bal = sign_x * (X_HALF + SBAL_PROJ - 0.14)

        # 2 Ménsulas curvas en S bajo los extremos del balcón (p1_side_flank.jpg!)
        for sy in (-0.98, +0.98):
            add_scroll_corbel(bm_sb_bl, x_w, sy, 3.92, Z_SBAL_SLAB0 + 0.02, SBAL_PROJ - 0.06, width_y=0.22, sign_x=sign_x)

        # Losa volada moldeada en dos escalones
        add_box_bounds(bm_sb_bl, x_w - sign_x * 0.06, x_out - sign_x * 0.06,
                       -SBAL_HW + 0.04, SBAL_HW - 0.04, Z_SBAL_SLAB0, Z_SBAL_SLAB0 + 0.13)
        add_box_bounds(bm_sb_bl, x_w - sign_x * 0.06, x_out + sign_x * 0.05,
                       -SBAL_HW - 0.05, SBAL_HW + 0.05, Z_SBAL_SLAB0 + 0.13, Z_SBAL_SLAB1, bevel=0.012)
        add_box_bounds(bm_sb_zo, x_w, x_bal, -SBAL_HW + 0.14, SBAL_HW - 0.14, Z_SBAL_SLAB1, Z_SBAL_SLAB1 + 0.04)

        # Zócalo y pasamanos de la balaustrada volada (3 lados)
        add_box_bounds(bm_sb_bl, x_bal - 0.13, x_bal + 0.13, -SBAL_HW, SBAL_HW, Z_SBAL_SLAB1, Z_SBAL_BASE1)
        add_box_bounds(bm_sb_bl, x_bal - 0.16, x_bal + 0.16, -SBAL_HW - 0.04, SBAL_HW + 0.04, Z_SBAL_RAIL0, Z_SBAL_TOP, bevel=0.012)
        for sy in (-1.0, +1.0):
            yc = sy * (SBAL_HW - 0.13)
            add_box_bounds(bm_sb_bl, x_w - sign_x * 0.04, x_bal, yc - 0.13, yc + 0.13, Z_SBAL_SLAB1, Z_SBAL_BASE1)
            add_box_bounds(bm_sb_bl, x_w - sign_x * 0.04, x_bal, yc - 0.16, yc + 0.16, Z_SBAL_RAIL0, Z_SBAL_TOP, bevel=0.012)
            # Pedestales esquineros del balcón lateral
            add_box_bounds(bm_sb_bl, x_bal - 0.16, x_bal + 0.16, yc - 0.16, yc + 0.16, Z_SBAL_SLAB1, Z_SBAL_TOP + 0.02, bevel=0.010)
            # 2 balaustres por retorno lateral
            for k in range(2):
                bx = x_w + sign_x * (0.20 + k * 0.28)
                add_republican_baluster(bm_sb_bl, bx, yc, Z_SBAL_BASE1, Z_SBAL_RAIL0, r_base=0.062)

        # 7 balaustres frontales en el balcón lateral
        ya, yb = -SBAL_HW + 0.34, SBAL_HW - 0.34
        for j in range(7):
            by = ya + (j + 0.5) * (yb - ya) / 7
            add_republican_baluster(bm_sb_bl, x_bal, by, Z_SBAL_BASE1, Z_SBAL_RAIL0, r_base=0.062)

        # Puerta baja de acceso lateral + celosía + guardapolvo, y puerta alta hacia el balcón lateral
        add_double_door(pc, p_sbal, 'X', x_w, 0.0, 0.06, Z_GWIN_TOP, 1.32,
                        outward_sign=sign_x, has_transom=True, has_hood=True, evidence="documented")
        add_double_door(pc, p_sbal, 'X', x_w, 0.0, 4.82, Z_UWIN_TOP, 1.24,
                        outward_sign=sign_x, has_transom=False, has_hood=False, evidence="documented")
        add_molded_hood(bm_sb_bl, 'X', x_w, 0.0, Z_UWIN_TOP + 0.08, 1.62, sign_x, proj=0.17, h_total=0.16)

    # ------------------------------------------------------------------
    # 7. VENTANAS, RECERCOS, CELOSÍAS Y REJAS (FRENTE Y COSTADOS)
    # ------------------------------------------------------------------
    p_wins = "Ventanas, recercos, celosías y rejas"

    # 4 tramos laterales del frente (4 ventanas bajas + 4 altas)
    for bx in (-7.68, -4.02, +4.02, +7.68):
        add_ground_grilled_window(pc, p_wins, 'Y', Y_FRONT, bx, Z_GWIN_BOT, Z_GWIN_TOP, WIN_W,
                                  outward_sign=-1.0, has_transom=True, has_hood=True, evidence="documented")
        add_upper_casement_window(pc, p_wins, 'Y', Y_FRONT, bx, Z_UWIN_BOT, Z_UWIN_TOP, WIN_W,
                                  outward_sign=-1.0, cols=4, rows=6, has_sill=True, has_hood=True, evidence="documented")

    # Tramos extremos de los dos costados (2 × 2 bajas + 2 × 2 altas)
    for sign_x in (-1.0, +1.0):
        x_w = sign_x * X_HALF
        for by in (-3.74, +3.74):
            add_ground_grilled_window(pc, p_wins, 'X', x_w, by, Z_GWIN_BOT, Z_GWIN_TOP, WIN_W,
                                      outward_sign=sign_x, has_transom=True, has_hood=True, evidence="documented")
            add_upper_casement_window(pc, p_wins, 'X', x_w, by, Z_UWIN_BOT, Z_UWIN_TOP, WIN_W,
                                      outward_sign=sign_x, cols=4, rows=6, has_sill=True, has_hood=True, evidence="documented")

    # ------------------------------------------------------------------
    # 8. CUBIERTA VISIBLE DE TEJA ESPAÑOLA A CUATRO AGUAS (photo-3 & photo-2)
    # ------------------------------------------------------------------
    p_roof = "Cubierta de teja española a cuatro aguas"
    bm_r_tej = pc.get(p_roof, "teja_terracota", "building", "documented")
    bm_r_cum = pc.get(p_roof, "teja_cumbrera", "building", "documented")

    ROOF_XH = X_HALF - 0.34   # 9.86 m (encaja limpiamente tras el parapeto de 0.42 m!)
    ROOF_YH = Y_HALF - 0.34   # 5.96 m

    # Base maciza de la cubierta a cuatro aguas (asoma ~1.84 m sobre el parapeto, idéntico a photo-3!)
    add_hip_roof_solid(bm_r_tej, ROOF_XH, ROOF_YH, Z_ROOF_EAVE, Z_ROOF_RIDGE, RIDGE_HALF_X, skirt_z=0.36)

    # Hiladas reales 3D de teja española acanalada en los 4 faldones!
    slope_dy = ROOF_YH
    slope_dz = Z_ROOF_RIDGE - Z_ROOF_EAVE
    n_front_norm = Vector((0.0, -slope_dz, slope_dy)).normalized()
    n_rear_norm  = Vector((0.0, +slope_dz, slope_dy)).normalized()
    end_dx = ROOF_XH - RIDGE_HALF_X
    n_left_norm  = Vector((-slope_dz, 0.0, end_dx)).normalized()
    n_right_norm = Vector((+slope_dz, 0.0, end_dx)).normalized()

    # Costillas de teja en faldones frontal (-Y) y posterior (+Y) — terminan limpiamente dentro de las limatesas
    n_ribs_long = 32
    for i in range(n_ribs_long):
        t = (i + 0.5) / n_ribs_long
        rx = -ROOF_XH + 0.42 + t * (2.0 * (ROOF_XH - 0.42))
        if abs(rx) <= RIDGE_HALF_X:
            frac = 0.99
        else:
            frac = max(0.0, (ROOF_XH - abs(rx) - 0.14) / end_dx)
        if frac < 0.10:
            continue
        z_top_r = Z_ROOF_EAVE + slope_dz * frac
        for y_sign, n_hint in [(-1.0, n_front_norm), (+1.0, n_rear_norm)]:
            y_bot = y_sign * ROOF_YH
            y_top = y_sign * ROOF_YH * (1.0 - frac)
            if abs(y_bot - y_top) > 0.45:
                add_barrel_tile_rib(bm_r_tej, (rx, y_bot, Z_ROOF_EAVE - 0.015),
                                    (rx, y_top, z_top_r - 0.015), 0.13, 0.072, n_hint)

    # Costillas de teja en faldones laterales (-X y +X)
    n_ribs_short = 18
    for j in range(n_ribs_short):
        t = (j + 0.5) / n_ribs_short
        ry = -ROOF_YH + 0.42 + t * (2.0 * (ROOF_YH - 0.42))
        frac = max(0.0, (ROOF_YH - abs(ry) - 0.14) / ROOF_YH)
        if frac < 0.10:
            continue
        z_top_r = Z_ROOF_EAVE + slope_dz * frac
        for x_sign, n_hint in [(-1.0, n_left_norm), (+1.0, n_right_norm)]:
            x_bot = x_sign * ROOF_XH
            x_top = x_sign * (ROOF_XH - end_dx * frac)
            if abs(x_bot - x_top) > 0.45:
                add_barrel_tile_rib(bm_r_tej, (x_bot, ry, Z_ROOF_EAVE - 0.015),
                                    (x_top, ry, z_top_r - 0.015), 0.13, 0.072, n_hint)

    # Cumbrera principal horizontal + 4 limatesas de teja caballete
    add_barrel_tile_rib(bm_r_cum, (-RIDGE_HALF_X - 0.14, 0.0, Z_ROOF_RIDGE - 0.02),
                        (+RIDGE_HALF_X + 0.14, 0.0, Z_ROOF_RIDGE - 0.02), 0.20, 0.15, Vector((0, 0, 1)))
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            p_eave = Vector((sx * ROOF_XH, sy * ROOF_YH, Z_ROOF_EAVE - 0.01))
            p_ridge = Vector((sx * RIDGE_HALF_X, 0.0, Z_ROOF_RIDGE - 0.01))
            n_hip = Vector((sx * 0.25, sy * 0.25, 1.0)).normalized()
            add_barrel_tile_rib(bm_r_cum, p_eave, p_ridge, 0.19, 0.13, n_hip)

    # ------------------------------------------------------------------
    # 9. FACHADA POSTERIOR ARQUITECTÓNICA SIMPLIFICADA (evidence="inferred")
    #    Composición sobria de 5 tramos inspirada en photo-2.jpg
    # ------------------------------------------------------------------
    p_rear = "Fachada posterior arquitectónica simplificada"
    bm_re_az = pc.get(p_rear, "azul_estuco", "building", "inferred")
    bm_re_bl = pc.get(p_rear, "blanco_moldura", "building", "inferred")
    bm_re_zo = pc.get(p_rear, "blanco_zocalo", "building", "inferred")

    # Muro posterior perforado limpio (5 tramos, Y = Y_REAR - WALL_T .. Y_REAR)
    rear_holes = []
    for bx in (-7.68, -4.02, +4.02, +7.68):
        rear_holes.append((bx - WIN_W * 0.5, bx + WIN_W * 0.5, Z_GWIN_BOT, Z_GWIN_TOP))
        rear_holes.append((bx - WIN_W * 0.5, bx + WIN_W * 0.5, Z_UWIN_BOT, Z_UWIN_TOP))
    # Acceso posterior central retranqueado y tres vanos altos (simplificados)
    rear_holes.append((-0.82, +0.82, 0.06, 3.30))
    rear_holes.append((-0.52, +0.52, 4.82, Z_UWIN_TOP))

    add_perforated_wall_strip(bm_re_az, 'Y', Y_REAR - WALL_T, Y_REAR,
                              -X_HALF, X_HALF, 0.0, Z_CORNICE_TOP, rear_holes)

    # Zócalo blanco posterior y pilastras verticales sobrias posteriores
    for xa, xb in [(-X_HALF - 0.09, -0.86), (+0.86, +X_HALF + 0.09)]:
        add_box_bounds(bm_re_zo, xa, xb, Y_REAR - 0.04, Y_REAR + 0.09, 0.0, Z_PLINTH_TOP - 0.07)
        add_box_bounds(bm_re_bl, xa, xb, Y_REAR - 0.04, Y_REAR + 0.11, Z_PLINTH_TOP - 0.07, Z_PLINTH_TOP)
    for px in FRONT_PIL_XS:
        add_box_bounds(bm_re_bl, px - pil_w * 0.5, px + pil_w * 0.5, Y_REAR - 0.02, Y_REAR + pil_proj, Z_PLINTH_TOP, Z_BELT_BOT)
        add_box_bounds(bm_re_bl, px - pil_w * 0.5, px + pil_w * 0.5, Y_REAR - 0.02, Y_REAR + pil_proj, Z_BELT_TOP, Z_FRIEZE_BOT)

    # Ventanas posteriores sobrias (retícula 2×4 simplificada)
    for bx in (-7.68, -4.02, +4.02, +7.68):
        add_upper_casement_window(pc, p_rear, 'Y', Y_REAR, bx, Z_GWIN_BOT, Z_GWIN_TOP, WIN_W,
                                  outward_sign=+1.0, cols=2, rows=3, has_sill=False, has_hood=True, evidence="inferred")
        add_upper_casement_window(pc, p_rear, 'Y', Y_REAR, bx, Z_UWIN_BOT, Z_UWIN_TOP, WIN_W,
                                  outward_sign=+1.0, cols=2, rows=4, has_sill=True, has_hood=True, evidence="inferred")

    # Acceso posterior retranqueado + balconcillo simplificado con dentículos (evoca photo-2.jpg)
    add_double_door(pc, p_rear, 'Y', Y_REAR - 0.08, 0.0, 0.06, 3.04, 1.44,
                    outward_sign=+1.0, has_transom=False, has_hood=True, evidence="inferred")
    add_box_bounds(bm_re_bl, -1.96, +1.96, Y_REAR - 0.04, Y_REAR + 0.80, 4.56, 4.82)
    for i in range(7):
        dx = -1.68 + i * (3.36 / 6.0)
        add_box_bounds(bm_re_bl, dx - 0.07, dx + 0.07, Y_REAR + 0.02, Y_REAR + 0.62, 4.38, 4.56)
    # Antepecho calado arquitectónico simplificado del balcón posterior (con retornos laterales cerrados)
    add_box_bounds(bm_re_bl, -1.84, +1.84, Y_REAR + 0.56, Y_REAR + 0.76, 4.82, 5.02)
    add_box_bounds(bm_re_bl, -1.88, +1.88, Y_REAR + 0.54, Y_REAR + 0.78, 5.64, 5.78)
    for sx in (-1.0, +1.0):
        xc = sx * 1.74
        add_box_bounds(bm_re_bl, xc - 0.12, xc + 0.12, Y_REAR - 0.02, Y_REAR + 0.54, 4.82, 5.78)
    for px in (-1.74, -0.62, +0.62, +1.74):
        add_box_bounds(bm_re_bl, px - 0.15, px + 0.15, Y_REAR + 0.54, Y_REAR + 0.78, 4.82, 5.80)
    for xa, xb, n_b in [(-1.54, -0.82, 3), (-0.42, +0.42, 4), (+0.82, +1.54, 3)]:
        for i in range(n_b):
            bx = xa + (i + 0.5) * (xb - xa) / n_b
            add_box_bounds(bm_re_bl, bx - 0.055, bx + 0.055, Y_REAR + 0.60, Y_REAR + 0.72, 5.02, 5.64)
    add_upper_casement_window(pc, p_rear, 'Y', Y_REAR, 0.0, 4.82, Z_UWIN_TOP, 1.04,
                              outward_sign=+1.0, cols=2, rows=4, has_sill=False, has_hood=True, evidence="inferred")

    # ------------------------------------------------------------------
    # 10. PLAZA Y PASEO FLUVIAL DE CONTEXTO (role="context", rasante Z = 0)
    # ------------------------------------------------------------------
    p_plaza = "Plaza y paseo fluvial de contexto"
    bm_pz_p = pc.get(p_plaza, "plaza_piso", "context", "documented")
    bm_pz_b = pc.get(p_plaza, "plaza_bordillo", "context", "documented")

    # Explanada fluvial apoyada exactamente en Z = 0.00 .. 0.06 m
    PX_HALF = 13.80
    PY_FRONT = -11.40
    PY_REAR = +9.60
    add_box_bounds(bm_pz_p, -PX_HALF, PX_HALF, PY_FRONT, PY_REAR, 0.0, Z_PLAZA_TOP)

    # Bordillo pétreo perimetral del malecón y andén lateral (apoyado en Z = 0.00)
    add_box_bounds(bm_pz_b, -PX_HALF - 0.22, PX_HALF + 0.22, PY_FRONT - 0.28, PY_FRONT + 0.06, 0.0, Z_PLAZA_TOP + 0.035)
    add_box_bounds(bm_pz_b, -PX_HALF - 0.22, PX_HALF + 0.22, PY_REAR - 0.04, PY_REAR + 0.20, 0.0, Z_PLAZA_TOP + 0.025)
    add_box_bounds(bm_pz_b, -PX_HALF - 0.22, -PX_HALF + 0.06, PY_FRONT + 0.06, PY_REAR - 0.04, 0.0, Z_PLAZA_TOP + 0.025)
    add_box_bounds(bm_pz_b, +PX_HALF - 0.06, +PX_HALF + 0.22, PY_FRONT + 0.06, PY_REAR - 0.04, 0.0, Z_PLAZA_TOP + 0.025)

    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB (Y .BLEND OPCIONAL)
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit("Uso: blender -b --factory-startup --python intendencia-fluvial.py -- <salida.glb> [--save-blend <ruta.blend>]")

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

    # Crear materiales base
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

    pc = build_intendencia_fluvial()
    objs = pc.build_objects(scene, materials)

    # Garantizar apoyo exacto en Z = 0.0
    min_z = min(v.co.z for o in objs for v in o.data.vertices)
    if abs(min_z) > 1e-5:
        for o in objs:
            for v in o.data.vertices:
                v.co.z -= min_z
            o.data.update()
        min_z = min(v.co.z for o in objs for v in o.data.vertices)

    # Actualizar materiales a PBR texturizado CC0 + UVs métricos
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from pbr_lib import upgrade_objects_to_pbr
    upgrade_objects_to_pbr(objs, palette_spec=PALETTE_SPEC)

    total_tris = sum(len(o.data.polygons) for o in objs)
    print(f"[blender] {SLUG}: {len(objs)} nodos, {total_tris} triángulos, min_z={min_z:.6f}")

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
