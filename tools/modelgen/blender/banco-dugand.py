"""
Generador Blender (bpy + bmesh) del Edificio Banco Dugand (1920-1922, Leslie Arbouin,
Centro Histórico de Barranquilla) para Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons, CC BY-SA 4.0):
- photo-1.jpg: Jdvillalobos (2026-02-18) — fachada completa de templo neoclásico
  con escalinata, 8 columnas gigantes en 4 pares gemelos (tercio inferior acanalado,
  collarín ornamental, tambores superiores almohadillados), pilastras esquineras
  almohadilladas, entablamento monumental horizontal con dentículos y ático con
  balaustrada y 4 pedestales (sin frontón triangular).
- photo-4.jpg: Jdvillalobos — detalle en alta resolución de capiteles jónicos/Scamozzi
  con volutas en espiral, cielorraso artesonado con rosetones, 8 discos sobre el
  arquitrabe, friso con metopas esculpidas sobre los pares de columnas, dentículos,
  modillones, balaustrada de balaustres torneados con 4 pedestales y cresterías, y
  portal central con cornisa denticulada y escudo ovalado entre volutas en S.
  (Las vistas interiores photo-2/5/6/8/9 no se modelan como geometría exterior.)

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Fachada principal mirando hacia Blender -Y -> glTF +Z (frontAxis="+z").
- Base del edificio y andén apoyados exactamente en Z = 0.
- Cada objeto de malla lleva exactamente un material, transformación identidad,
  nombre semántico "banco-dugand · <parte>" y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python banco-dugand.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix

SLUG = "banco-dugand"
DISPLAY_NAME = "Edificio Banco Dugand"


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
    "estuco_claro":  ("#efe7d7", 0.84, 0.02),  # estuco marfil-calizo soleado (fustes, arquitrabe, ático)
    "piedra_caliza": ("#e0d6c2", 0.88, 0.02),  # piedra caliza crema cálida (pilastras, muro pórtico, estrías)
    "relieve":       ("#f7f2e6", 0.78, 0.03),  # blanco cálido esculpido (capiteles, volutas, dentículos, escudo, cresterías)
    "piedra_sombra": ("#c9bfb0", 0.90, 0.02),  # piedra travertino/granito (escalinata, zócalo ático, fondos artesonado)
    "muro_inferido": ("#d7cfc0", 0.90, 0.01),  # medianeras laterales y zaga neutras (evidence: inferred)
    "azotea":        ("#a49c8e", 0.93, 0.01),  # losa plana de cubierta tras el ático
    "vidrio_osc":    ("#1c2832", 0.18, 0.16),  # acristalamiento oscuro de ventanales y montantes
    "hierro_osc":    ("#252729", 0.46, 0.56),  # rejas de hierro forjado, montantes y carpintería metálica
    "madera_puerta": ("#4f3827", 0.62, 0.04),  # portón de madera noble en acceso central
    "bronce":        ("#77603c", 0.36, 0.72),  # herrajes y zócalos de bronce patinado del portón
    "anden":         ("#bfb8aa", 0.92, 0.01),  # andén urbano de contexto (role: context)
    "calzada":       ("#6f6d67", 0.95, 0.01),  # borde de calzada de contexto (role: context)
}


# ==============================================================================
# UTILIDADES BMESH PARA ARQUITECTURA NEOCLÁSICA ESCULPIDA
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
            "estuco_claro": "estuco marfil",
            "piedra_caliza": "piedra caliza",
            "relieve": "relieve esculpido",
            "piedra_sombra": "piedra base",
            "muro_inferido": "medianera neutra",
            "azotea": "cubierta plana",
            "vidrio_osc": "vidrio oscuro",
            "hierro_osc": "rejas y carpintería",
            "madera_puerta": "portón madera",
            "bronce": "herrajes bronce",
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
    """Copia src en dst indexando vmap por objeto BMVert (nunca v.index)."""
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


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=16, smooth=True, phase=0.0):
    if r_top is None:
        r_top = r_bot
    if z1 - z0 <= 1e-5 or max(r_bot, r_top) <= 1e-5:
        return
    tmp = bmesh.new()
    b_ring = [tmp.verts.new((cx + r_bot * math.cos(phase + 2.0 * math.pi * i / segs),
                             cy + r_bot * math.sin(phase + 2.0 * math.pi * i / segs), z0))
              for i in range(segs)]
    t_ring = [tmp.verts.new((cx + r_top * math.cos(phase + 2.0 * math.pi * i / segs),
                             cy + r_top * math.sin(phase + 2.0 * math.pi * i / segs), z1))
              for i in range(segs)]
    for i in range(segs):
        ni = (i + 1) % segs
        f = tmp.faces.new((b_ring[i], b_ring[ni], t_ring[ni], t_ring[i]))
        f.smooth = smooth
    tmp.faces.new(list(reversed(b_ring))).smooth = False
    tmp.faces.new(t_ring).smooth = False
    _merge_bmesh(bm, tmp)


def add_lathe(bm, cx, cy, profile_rz, segs=18, smooth=True, phase=0.0, flat_steps=None):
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
        is_sm = smooth and (flat_steps is None or k not in flat_steps)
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


def add_prism_xy(bm, pts_xy, z0, z1, smooth_sides=False):
    """Extruye un polígono 2D (x, y) cerrado desde z0 hasta z1."""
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
        tmp.faces.new((bot[i], bot[ni], top[ni], top[i])).smooth = smooth_sides
    _merge_bmesh(bm, tmp)


def add_disk_xz(bm, cx, cz, y0, y1, rx, rz=None, segs=16, rot_z=0.0, pivot=(0.0, 0.0)):
    if rz is None:
        rz = rx
    pts = [(rx * math.cos(2.0 * math.pi * i / segs), rz * math.sin(2.0 * math.pi * i / segs))
           for i in range(segs)]
    add_prism_xz(bm, pts, y0, y1, cx=cx, cz=cz, rot_z=rot_z, pivot=pivot, smooth_sides=True)


def add_oval_ring_xz(bm, cx, cz, y0, y1, rx_in, rz_in, rx_out, rz_out, segs=20):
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
        tmp.faces.new((fo[ni], bo[ni], bo[i], fo[i])).smooth = True
        tmp.faces.new((fi[i], bi[i], bi[ni], fi[ni])).smooth = True
    _merge_bmesh(bm, tmp)


def add_swept_ribbon_xz(bm, pts_xz, half_w, y0, y1, cx=0.0, cy_off=0.0, cz=0.0,
                        rot_z=0.0, pivot=(0.0, 0.0), smooth_sides=False):
    """Barre una cinta rectangular cerrada a lo largo de una polilínea 2D en XZ."""
    if len(pts_xz) < 2:
        return
    if y0 > y1:
        y0, y1 = y1, y0
    n = len(pts_xz)
    normals = []
    for i in range(n):
        tx, tz = 0.0, 0.0
        if i > 0:
            dx = pts_xz[i][0] - pts_xz[i - 1][0]
            dz = pts_xz[i][1] - pts_xz[i - 1][1]
            L = math.hypot(dx, dz)
            if L > 1e-6:
                tx += dx / L
                tz += dz / L
        if i < n - 1:
            dx = pts_xz[i + 1][0] - pts_xz[i][0]
            dz = pts_xz[i + 1][1] - pts_xz[i][1]
            L = math.hypot(dx, dz)
            if L > 1e-6:
                tx += dx / L
                tz += dz / L
        L = math.hypot(tx, tz)
        nx, nz = (0.0, 1.0) if L < 1e-6 else (-tz / L, tx / L)
        normals.append((nx, nz))

    tmp = bmesh.new()
    fl, fr, bl, br = [], [], [], []
    for i, (px, pz) in enumerate(pts_xz):
        nx, nz = normals[i]
        hw = half_w[i] if isinstance(half_w, (list, tuple)) else half_w
        lx, lz = cx + px + nx * hw, cz + pz + nz * hw
        rx, rz = cx + px - nx * hw, cz + pz - nz * hw
        fl.append(tmp.verts.new((lx, y0 + cy_off, lz)))
        fr.append(tmp.verts.new((rx, y0 + cy_off, rz)))
        bl.append(tmp.verts.new((lx, y1 + cy_off, lz)))
        br.append(tmp.verts.new((rx, y1 + cy_off, rz)))

    for i in range(n - 1):
        tmp.faces.new((fr[i], fr[i + 1], fl[i + 1], fl[i])).smooth = False
        tmp.faces.new((bl[i], bl[i + 1], br[i + 1], br[i])).smooth = False
        tmp.faces.new((fl[i], fl[i + 1], bl[i + 1], bl[i])).smooth = smooth_sides
        tmp.faces.new((br[i], br[i + 1], fr[i + 1], fr[i])).smooth = smooth_sides
    tmp.faces.new((fl[0], bl[0], br[0], fr[0])).smooth = False
    tmp.faces.new((fr[-1], br[-1], bl[-1], fl[-1])).smooth = False

    if abs(rot_z) > 1e-7:
        px, py = pivot
        bmesh.ops.rotate(tmp, cent=(px, py, 0.0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


# ==============================================================================
# PIEZAS ESCULPIDAS DEL ORDEN GIGANTE JÓNICO / SCAMOZZI
# ==============================================================================

def add_fluted_drum(bm, cx, cy, z0, z1, r_out, r_in, n_flutes=20):
    """Tercio inferior del fuste con 20 estrías verticales profundas reales y remate apófigo."""
    ang_profile = [
        (0.00, r_out),
        (0.19, r_out),
        (0.45, r_in),
        (0.74, r_in),
    ]
    n_ring = n_flutes * len(ang_profile)
    cap_h = 0.075
    z_levels = [
        (z0,         0.0),
        (z0 + cap_h, 1.0),
        (z1 - cap_h, 1.0),
        (z1,         0.0),
    ]

    tmp = bmesh.new()
    rings = []
    for z, depth_k in z_levels:
        ring = []
        for fi in range(n_flutes):
            base_a = 2.0 * math.pi * fi / n_flutes
            step_a = 2.0 * math.pi / n_flutes
            for frac, r_target in ang_profile:
                a = base_a + step_a * frac
                r = r_out + (r_target - r_out) * depth_k
                ring.append(tmp.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z)))
        rings.append(ring)

    tmp.faces.new(list(reversed(rings[0]))).smooth = False
    tmp.faces.new(rings[-1]).smooth = False
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(n_ring):
            ni = (i + 1) % n_ring
            f = tmp.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.smooth = False
    _merge_bmesh(bm, tmp)


def build_giant_column(pc, cx, cy, z_base):
    """Construye una de las 8 columnas gigantes del Banco Dugand (foto-1 y foto-4):
    - Plinto cuadrado + basa ática torneada (z_base .. z_base + 0.58)
    - Tercio inferior estriado de 20 canales reales (z_base + 0.58 .. z_base + 3.16)
    - Collarín ornamental con astrágalos y corona tallada (z_base + 3.16 .. z_base + 3.44)
    - Fuste superior en 8 tambores de piedra con juntas horizontales y éntasis (z_base + 3.44 .. z_base + 7.66)
    - Capitel jónico/Scamozzi de 4 volutas espirales 3D, equino tallado y ábaco (z_base + 7.66 .. z_base + 8.40)
    """
    p_low = "Columnata pareada — basas, estrías y collarines"
    p_up = "Columnata pareada — tambores almohadillados"
    p_cap = "Capiteles jónicos con volutas en espiral"

    bm_plinth = pc.get(p_low, "piedra_sombra", "building", "documented")
    bm_base = pc.get(p_low, "estuco_claro", "building", "documented")
    bm_flute = pc.get(p_low, "piedra_caliza", "building", "documented")
    bm_collar = pc.get(p_low, "relieve", "building", "documented")
    bm_shaft = pc.get(p_up, "estuco_claro", "building", "documented")
    bm_cap_r = pc.get(p_cap, "relieve", "building", "documented")
    bm_cap_e = pc.get(p_cap, "estuco_claro", "building", "documented")

    # 1. Plinto cuadrado y basa ática clásica
    z_plinth_top = z_base + 0.16
    add_box_bounds(bm_plinth, cx - 0.59, cx + 0.59, cy - 0.59, cy + 0.59, z_base, z_plinth_top, bevel=0.012)

    z_attic_top = z_base + 0.58
    attic_prof = [
        (0.575, z_plinth_top),
        (0.585, z_plinth_top + 0.05),
        (0.575, z_plinth_top + 0.11),
        (0.525, z_plinth_top + 0.14),
        (0.480, z_plinth_top + 0.20),
        (0.478, z_plinth_top + 0.26),
        (0.520, z_plinth_top + 0.30),
        (0.538, z_plinth_top + 0.34),
        (0.522, z_plinth_top + 0.37),
        (0.480, z_plinth_top + 0.39),
        (0.465, z_attic_top),
    ]
    add_lathe(bm_base, cx, cy, attic_prof, segs=18, smooth=True, flat_steps={0, 3, 9})

    # 2. Tercio inferior estriado (20 estrías profundas reales, foto-1!)
    z_flute_top = z_base + 3.16
    add_fluted_drum(bm_flute, cx, cy, z_attic_top, z_flute_top, r_out=0.465, r_in=0.412, n_flutes=20)

    # 3. Collarín ornamental tallado entre el tramo acanalado y el fuste liso (foto-1!)
    z_collar_top = z_base + 3.44
    collar_prof = [
        (0.466, z_flute_top),
        (0.488, z_flute_top + 0.025),
        (0.488, z_flute_top + 0.055),
        (0.460, z_flute_top + 0.075),
        (0.460, z_flute_top + 0.205),
        (0.490, z_flute_top + 0.225),
        (0.494, z_flute_top + 0.255),
        (0.458, z_collar_top),
    ]
    add_lathe(bm_collar, cx, cy, collar_prof, segs=18, smooth=False)
    # 16 pétalos/óvalos tallados rodeando la faja del collarín (prismas limpios, 12 tris c/u)
    n_petals = 16
    z_pet = z_flute_top + 0.14
    for i in range(n_petals):
        a = 2.0 * math.pi * i / n_petals
        px = cx + 0.468 * math.cos(a)
        py = cy + 0.468 * math.sin(a)
        add_box(bm_collar, px, py, z_pet, 0.058, 0.11, 0.105, rot_z=a)

    # 4. Fuste superior en 8 tambores de piedra con juntas horizontales y éntasis (foto-4!)
    z_shaft_top = z_base + 7.66
    n_drums = 8
    r_bot = 0.452
    r_top = 0.402
    drum_h = (z_shaft_top - z_collar_top) / n_drums
    groove_h = 0.028
    groove_d = 0.025

    shaft_prof = []
    flat_steps = set()
    for d in range(n_drums):
        zd0 = z_collar_top + d * drum_h
        zd1 = z_collar_top + (d + 1) * drum_h
        t0 = d / n_drums
        t1 = (d + 1) / n_drums
        rd0 = r_bot + (r_top - r_bot) * (t0 ** 1.15)
        rd1 = r_bot + (r_top - r_bot) * (t1 ** 1.15)
        if d == 0:
            shaft_prof.append((rd0, zd0))
        else:
            flat_steps.add(len(shaft_prof) - 1)
            shaft_prof.append((rd0 - groove_d, zd0))
            flat_steps.add(len(shaft_prof) - 1)
            shaft_prof.append((rd0, zd0 + groove_h * 0.5))
        if d < n_drums - 1:
            shaft_prof.append((rd1, zd1 - groove_h * 0.5))
        else:
            shaft_prof.append((rd1, zd1))
    add_lathe(bm_shaft, cx, cy, shaft_prof, segs=18, smooth=True, flat_steps=flat_steps)

    # 5. Capitel jónico/Scamozzi esculpido con 4 volutas espirales 3D (foto-4!)
    z_cap0 = z_shaft_top            # 8.32 m
    z_cap1 = z_base + 8.40          # 9.06 m

    # 5a. Astrágalo de collarín + equino acampanado
    echinus_prof = [
        (0.404, z_cap0),
        (0.448, z_cap0 + 0.025),
        (0.448, z_cap0 + 0.055),
        (0.415, z_cap0 + 0.080),
        (0.458, z_cap0 + 0.165),
        (0.508, z_cap0 + 0.285),
        (0.520, z_cap0 + 0.365),
        (0.480, z_cap0 + 0.420),
    ]
    add_lathe(bm_cap_e, cx, cy, echinus_prof, segs=16, smooth=True, flat_steps={0, 1, 2, 6})

    # 12 ovas talladas (ovolo / egg-and-dart) rodeando el equino (prismas facetados limpios)
    z_egg = z_cap0 + 0.23
    for i in range(12):
        a = 2.0 * math.pi * i / 12.0 + math.pi / 12.0
        ex = cx + 0.478 * math.cos(a)
        ey = cy + 0.478 * math.sin(a)
        add_box(bm_cap_r, ex, ey, z_egg, 0.088, 0.11, 0.17, rot_z=a)

    # 5b. Almohadilla central / canalis que enlaza las 4 volutas con el fuste
    add_box_bounds(bm_cap_e, cx - 0.52, cx + 0.52, cy - 0.44, cy + 0.44,
                   z_cap0 + 0.35, z_cap0 + 0.58)
    # Moldura curva / festón colgante del canalis entre las dos volutas (frente y revés)
    for side_y in (-1, 1):
        add_box(bm_cap_r, cx, cy + side_y * 0.46, z_cap0 + 0.45, 0.58, 0.08, 0.095)
        add_box(bm_cap_r, cx, cy + side_y * 0.48, z_cap0 + 0.53, 0.76, 0.08, 0.070)

    # 5c. Cuatro volutas diagonales Scamozzi con espiral 3D de 2.15 vueltas + botón central!
    # dx = ±0.485 acerca las volutas internas de cada par gemelo (~0.06 m de luz, idéntico a foto-4!)
    z_vol = z_cap0 + 0.33
    corners = [
        (-0.485, -0.43, math.radians(-22), -1),  # frente-izquierda
        (+0.485, -0.43, math.radians(+22), +1),  # frente-derecha
        (-0.485, +0.43, math.radians(-158), +1), # atrás-izquierda
        (+0.485, +0.43, math.radians(+158), -1), # atrás-derecha
    ]
    for dx, dy, yaw, sgn in corners:
        vx = cx + dx
        vy = cy + dy
        diag_a = math.atan2(dy, dx)
        # Cuello de unión sólido entre equino/canalis y cojinete de la voluta
        add_box(bm_cap_e, cx + dx * 0.56, cy + dy * 0.56, z_vol + 0.08,
                0.40, 0.24, 0.27, rot_z=diag_a)
        # Tambor/cojinete circular de la voluta
        add_disk_xz(bm_cap_e, vx, z_vol, vy - 0.072, vy + 0.092, 0.205, 0.215,
                    segs=12, rot_z=yaw, pivot=(vx, vy))

        # Cinta espiral 3D en relieve sobre la cara frontal de la voluta (18 tramos, cero solape)
        n_sp = 18
        turns = 2.10
        sp_pts = []
        sp_hw = []
        for k in range(n_sp):
            t = k / (n_sp - 1)
            theta = math.pi * 0.55 - sgn * (t * turns * 2.0 * math.pi)
            rad = 0.202 * (1.0 - t) + 0.050 * t
            sp_pts.append((rad * math.cos(theta), rad * math.sin(theta)))
            sp_hw.append(0.0175 * (1.0 - 0.30 * t))
        add_swept_ribbon_xz(bm_cap_r, sp_pts, sp_hw, vy - 0.116, vy - 0.064,
                            cx=vx, cz=z_vol, rot_z=yaw, pivot=(vx, vy), smooth_sides=False)
        # Botón central (oculus)
        add_disk_xz(bm_cap_r, vx, z_vol, vy - 0.126, vy - 0.064, 0.042, 0.042,
                    segs=8, rot_z=yaw, pivot=(vx, vy))

    # 5d. Ábaco clásico de lados ligeramente cóncavos y moldura en dos niveles
    def add_concave_abacus_tier(bm, z0, z1, half_s, indent):
        pts = [
            (-half_s, -half_s + 0.07),
            (-half_s + 0.07, -half_s),
            (0.0, -half_s + indent),
            (half_s - 0.07, -half_s),
            (half_s, -half_s + 0.07),
            (half_s - indent, 0.0),
            (half_s, half_s - 0.07),
            (half_s - 0.07, half_s),
            (0.0, half_s - indent),
            (-half_s + 0.07, half_s),
            (-half_s, half_s - 0.07),
            (-half_s + indent, 0.0),
        ]
        add_prism_xy(bm, [(cx + x, cy + y) for x, y in pts], z0, z1, smooth_sides=False)

    add_concave_abacus_tier(bm_cap_e, z_cap0 + 0.56, z_cap0 + 0.64, 0.59, 0.045)
    add_concave_abacus_tier(bm_cap_r, z_cap0 + 0.64, z_cap1,        0.66, 0.055)


# ==============================================================================
# BALAUSTRE CLÁSICO TORNEADO Y CRESTERÍA ESCULPIDA DE PEDESTALES
# ==============================================================================

def add_baluster(bm, cx, cy, z0, z1, r_scale=1.0):
    """Balaustre clásico torneado en ánfora (foto-4: 32 balaustres en ático)."""
    h = z1 - z0
    add_box_bounds(bm, cx - 0.062 * r_scale, cx + 0.062 * r_scale,
                   cy - 0.062 * r_scale, cy + 0.062 * r_scale, z0, z0 + h * 0.11)
    add_box_bounds(bm, cx - 0.060 * r_scale, cx + 0.060 * r_scale,
                   cy - 0.060 * r_scale, cy + 0.060 * r_scale, z1 - h * 0.10, z1)
    prof = [
        (0.056 * r_scale, z0 + h * 0.11),
        (0.044 * r_scale, z0 + h * 0.21),
        (0.072 * r_scale, z0 + h * 0.42),
        (0.052 * r_scale, z0 + h * 0.62),
        (0.036 * r_scale, z0 + h * 0.76),
        (0.054 * r_scale, z1 - h * 0.10),
    ]
    add_lathe(bm, cx, cy, prof, segs=8, smooth=True)


def add_acroterion_crest(bm_r, bm_e, cx, y_front, z_base, width=1.04, height=0.40):
    """Crestería clásica maciza esculpida (palmeta/concha + volutas laterales) sobre cada pedestal."""
    y0 = y_front
    y1 = y_front + 0.22
    # Zócalo moldurado del remate
    add_box_bounds(bm_e, cx - width * 0.50, cx + width * 0.50, y0, y1, z_base, z_base + 0.07)
    # Tímpano curvo macizo de respaldo (evita silueta calada o frágil a contraluz, fiel a foto-4!)
    crest_pts = [
        (-width * 0.46, 0.06),
        (-width * 0.34, 0.18),
        (-width * 0.16, 0.32),
        (0.0,           height * 0.94),
        (+width * 0.16, 0.32),
        (+width * 0.34, 0.18),
        (+width * 0.46, 0.06),
    ]
    add_prism_xz(bm_e, crest_pts, y0 + 0.03, y1, cx=cx, cz=z_base)
    # Relieve frontal de concha/palmeta central + corona + volutas laterales
    add_disk_xz(bm_r, cx, z_base + height * 0.46, y0 - 0.03, y0 + 0.06, 0.16, 0.18, segs=10)
    add_disk_xz(bm_r, cx, z_base + height * 0.86, y0 - 0.025, y0 + 0.06, 0.10, 0.09, segs=8)
    for side in (-1, 1):
        pts = []
        for i in range(7):
            t = i / 6.0
            px = side * (0.14 + 0.34 * t)
            pz = 0.09 + height * (0.52 * (1.0 - t) ** 1.5 + 0.08 * math.sin(t * math.pi))
            pts.append((px, pz))
        add_swept_ribbon_xz(bm_r, pts, 0.038, y0 - 0.028, y0 + 0.05, cx=cx, cz=z_base)
        add_disk_xz(bm_r, cx + side * 0.45, z_base + 0.12, y0 - 0.03, y0 + 0.05, 0.065, 0.065, segs=8)


# ==============================================================================
# CONSTRUCCIÓN INTEGRAL DEL EDIFICIO BANCO DUGAND
# ==============================================================================

def build_banco_dugand():
    pc = PartCollector()

    # ------------------------------------------------------------------
    # DIMENSIONES MAESTRAS (verificadas contra photo-1.jpg y photo-4.jpg)
    # ------------------------------------------------------------------
    COL_XS = [-8.41, -6.99, -3.87, -2.45, 2.45, 3.87, 6.99, 8.41]
    PAIR_CENTERS = [-7.70, -3.16, 3.16, 7.70]
    BAY_CENTERS_SIDE = [-5.43, 5.43]

    X_BODY = 9.95             # cara exterior de las pilastras esquineras y medianeras laterales
    Y_BACK = 6.50             # medianera posterior neutra (inferred)
    Y_WALL = -5.60            # plano del muro rehundido de fachada bajo el pórtico
    Y_PIER_FRONT = -6.95      # plano frontal de las pilastras esquineras almohadilladas
    Y_COL = -7.05             # eje longitudinal de las 8 columnas gigantes
    Y_ARCH_FRONT = -7.46      # plano frontal del arquitrabe / friso

    # Elevaciones Z (apoyo exacto en Z = 0.00)
    Z_DECK = 0.66             # cima del estilóbato / suelo del pórtico (3 peldaños)
    Z_CAP_TOP = 9.06          # cima de los ábacos de las columnas (altura columna = 8.40 m = 9.1 D)
    Z_ARCH_TOP = 9.66         # cima del arquitrabe (0.60 m)
    Z_FRIEZE_TOP = 10.34      # cima del friso esculpido (0.68 m)
    Z_DENTIL_TOP = 10.88      # cima de banda de dentículos y modillones (0.54 m)
    Z_CORNICE_TOP = 11.36     # cima de la gran cornisa clásica (0.48 m)
    Z_ATTIC_BASE = 11.62      # cima del zócalo del ático
    Z_BAL_TOP = 12.40         # cima del pasamanos de balaustrada
    Z_PED_TOP = 12.50         # cima de los 4 pedestales (cresterías llegan a 12.90 m)

    # ------------------------------------------------------------------
    # 1. ESCALINATA Y ESTILÓBATO DE PIEDRA (Z = 0.00 .. 0.66, documented)
    # ------------------------------------------------------------------
    p_stylo = "Escalinata y estilóbato"
    bm_st_s = pc.get(p_stylo, "piedra_sombra", "building", "documented")
    bm_st_c = pc.get(p_stylo, "piedra_caliza", "building", "documented")

    # 3 peldaños corridos de piedra apoyados exactamente en Z = 0.00 (sin solape coplanar con zócalos!)
    add_box_bounds(bm_st_s, -X_BODY - 0.18, X_BODY + 0.18, -8.36, Y_WALL + 0.06, 0.00, 0.24, bevel=0.012)
    add_box_bounds(bm_st_c, -X_BODY - 0.10, X_BODY + 0.10, -8.02, Y_WALL + 0.06, 0.24, 0.45, bevel=0.012)
    add_box_bounds(bm_st_s, -X_BODY - 0.02, X_BODY + 0.02, -7.68, Y_WALL + 0.06, 0.45, Z_DECK, bevel=0.012)
    # Solado claro superior del pórtico (elevado 0.008 m dentro del pórtico, cero z-fighting)
    add_box_bounds(bm_st_c, -X_BODY + 0.06, X_BODY - 0.06, -7.62, Y_WALL + 0.04, Z_DECK - 0.02, Z_DECK + 0.006)

    # ------------------------------------------------------------------
    # 2. OCHO COLUMNAS GIGANTES EN CUATRO PARES GEMELOS (Z = 0.66 .. 9.06)
    # ------------------------------------------------------------------
    for cx in COL_XS:
        build_giant_column(pc, cx, Y_COL, Z_DECK)

    # ------------------------------------------------------------------
    # 3. PILASTRAS ESQUINERAS ALMOHADILLADAS (izq y der, foto-1!)
    # ------------------------------------------------------------------
    p_piers = "Pilastras esquineras almohadilladas"
    bm_pi_c = pc.get(p_piers, "piedra_caliza", "building", "documented")
    bm_pi_e = pc.get(p_piers, "estuco_claro", "building", "documented")
    bm_pi_s = pc.get(p_piers, "piedra_sombra", "building", "documented")

    for side in (-1, 1):
        px0 = 8.95 if side > 0 else -X_BODY
        px1 = X_BODY if side > 0 else -8.95
        # Núcleo sólido interior de la pilastra (retranqueado 0.02 m en AMBAS caras X para cero coplanaridad!)
        add_box_bounds(bm_pi_s, px0 + 0.02, px1 - 0.02, Y_PIER_FRONT + 0.04, Y_WALL + 0.08, Z_DECK, Z_CAP_TOP)
        # Base moldeada de la pilastra
        add_box_bounds(bm_pi_s, px0 - 0.04, px1 + 0.04, Y_PIER_FRONT - 0.08, Y_WALL + 0.06, Z_DECK, Z_DECK + 0.42)
        add_box_bounds(bm_pi_e, px0 - 0.02, px1 + 0.02, Y_PIER_FRONT - 0.05, Y_WALL + 0.06, Z_DECK + 0.42, Z_DECK + 0.58)
        # 15 hiladas horizontales de sillares almohadillados
        n_courses = 15
        z_r0 = Z_DECK + 0.58
        z_r1 = Z_CAP_TOP - 0.34
        ch = (z_r1 - z_r0) / n_courses
        for c in range(n_courses):
            zc0 = z_r0 + c * ch + 0.017
            zc1 = z_r0 + (c + 1) * ch - 0.017
            add_box_bounds(bm_pi_c, px0, px1, Y_PIER_FRONT, Y_WALL + 0.07, zc0, zc1)
        # Imposta / capitel superior de pilastra bajo el arquitrabe
        add_box_bounds(bm_pi_e, px0 - 0.05, px1 + 0.05, Y_PIER_FRONT - 0.06, Y_WALL + 0.07, Z_CAP_TOP - 0.34, Z_CAP_TOP - 0.16)
        add_box_bounds(bm_pi_e, px0 - 0.08, px1 + 0.08, Y_PIER_FRONT - 0.10, Y_WALL + 0.07, Z_CAP_TOP - 0.16, Z_CAP_TOP)

    # ------------------------------------------------------------------
    # 4. MURO REHUNDIDO DEL PÓRTICO CON ALMOHADILLADO Y PILASTRAS ADOSADAS
    # ------------------------------------------------------------------
    p_wall = "Muro rehundido del pórtico"
    bm_w_c = pc.get(p_wall, "piedra_caliza", "building", "documented")
    bm_w_e = pc.get(p_wall, "estuco_claro", "building", "documented")
    bm_w_s = pc.get(p_wall, "piedra_sombra", "building", "documented")
    bm_w_r = pc.get(p_wall, "relieve", "building", "documented")

    # Núcleo continuo trasero tras los vanos (cierre hermético en y = Y_WALL + 0.48 .. Y_WALL + 0.90)
    add_box_bounds(bm_w_s, -X_BODY + 0.06, X_BODY - 0.06, Y_WALL + 0.48, Y_WALL + 0.90, Z_DECK, Z_CAP_TOP + 0.10)

    # 4 macizos verticales del muro rehundido entre los 3 vanos
    wall_pillars = [
        (-9.03, -6.37),   # detrás del Par 1 (embebido 8 cm en pilastra izq)
        (-4.49, -1.76),   # detrás del Par 2
        (+1.76, +4.49),   # detrás del Par 3
        (+6.37, +9.03),   # detrás del Par 4 (embebido 8 cm en pilastra der)
    ]
    for wx0, wx1 in wall_pillars:
        # Núcleo retranqueado 0.035 m detrás de las hiladas almohadilladas
        add_box_bounds(bm_w_s, wx0, wx1, Y_WALL + 0.035, Y_WALL + 0.48, Z_DECK, Z_CAP_TOP)
        # 15 hiladas de almohadillado horizontal en el muro del pórtico (foto-4!)
        n_c = 15
        z0w, z1w = Z_DECK + 0.56, Z_CAP_TOP - 0.26
        ch = (z1w - z0w) / n_c
        for c in range(n_c):
            add_box_bounds(bm_w_c, wx0, wx1, Y_WALL, Y_WALL + 0.06,
                           z0w + c * ch + 0.016, z0w + (c + 1) * ch - 0.016)
        # Zócalo corrido bajo del muro
        add_box_bounds(bm_w_s, wx0, wx1, Y_WALL - 0.055, Y_WALL + 0.05, Z_DECK, Z_DECK + 0.56)

    # Dinteles superiores sobre los 3 ventanales altos (z = 8.38 .. Z_CAP_TOP, sin solapar pilares en Y!)
    for lx0, lx1 in ((-6.43, -4.43), (-1.82, +1.82), (+4.43, +6.43)):
        add_box_bounds(bm_w_c, lx0, lx1, Y_WALL + 0.018, Y_WALL + 0.48, 8.38, Z_CAP_TOP)
    # Imposta corrida bajo el cielorraso artesonado
    add_box_bounds(bm_w_e, -8.94, 8.94, Y_WALL - 0.08, Y_WALL - 0.005, Z_CAP_TOP - 0.24, Z_CAP_TOP)

    # Jambas bajas (Z_DECK .. 4.08) y dintel central (4.08 .. 5.29) SIN solape coplanar entre sí!
    for side in (-1, 1):
        xa = side * 1.08
        xb = side * 1.82
        add_box_bounds(bm_w_c, min(xa, xb), max(xa, xb), Y_WALL + 0.018, Y_WALL + 0.48, Z_DECK, 4.08)
    add_box_bounds(bm_w_c, -1.82, 1.82, Y_WALL + 0.018, Y_WALL + 0.48, 4.08, 5.29)

    # Contrapilastras planas (base y capitel) adosadas detrás de cada par de columnas
    for px in PAIR_CENTERS:
        add_box_bounds(bm_w_e, px - 1.08, px + 1.08, Y_WALL - 0.075, Y_WALL - 0.005, Z_DECK, Z_DECK + 0.55)
        add_box_bounds(bm_w_e, px - 1.08, px + 1.08, Y_WALL - 0.105, Y_WALL - 0.005, Z_CAP_TOP - 0.30, Z_CAP_TOP - 0.01)

    # Tramos laterales: jambas (Z_DECK .. 3.92) + faja de entrepiso (3.92 .. 5.09) SIN solape coplanar!
    for bx in BAY_CENTERS_SIDE:
        for side in (-1, 1):
            xa = bx + side * 0.80
            xb = bx + side * 1.00
            add_box_bounds(bm_w_c, min(xa, xb), max(xa, xb), Y_WALL + 0.018, Y_WALL + 0.48, Z_DECK, 3.92)
        add_box_bounds(bm_w_c, bx - 1.00, bx + 1.00, Y_WALL + 0.018, Y_WALL + 0.48, 3.92, 5.09)
        # Recerco clásico del vano inferior (jambas hasta 3.92, dintel 3.92 .. 4.24 -> cero solape!)
        add_box_bounds(bm_w_e, bx - 0.96, bx - 0.80, Y_WALL - 0.08, Y_WALL + 0.04, Z_DECK, 3.92)
        add_box_bounds(bm_w_e, bx + 0.80, bx + 0.96, Y_WALL - 0.08, Y_WALL + 0.04, Z_DECK, 3.92)
        add_box_bounds(bm_w_e, bx - 0.96, bx + 0.96, Y_WALL - 0.08, Y_WALL + 0.04, 3.92, 4.24)
        # Cornisa/guardapolvo moldeado sobre el vano inferior lateral (z = 4.24 .. 4.46)
        add_box_bounds(bm_w_e, bx - 1.04, bx + 1.04, Y_WALL - 0.15, Y_WALL + 0.04, 4.24, 4.34)
        add_box_bounds(bm_w_r, bx - 1.12, bx + 1.12, Y_WALL - 0.24, Y_WALL + 0.04, 4.34, 4.47)
        # Clave central esculpida con volutas sobre el vano lateral (crop_p4_side_bay.jpg!)
        add_box_bounds(bm_w_r, bx - 0.11, bx + 0.11, Y_WALL - 0.19, Y_WALL - 0.02, 3.88, 4.26)
        add_box_bounds(bm_w_r, bx - 0.28, bx + 0.28, Y_WALL - 0.14, Y_WALL - 0.02, 4.10, 4.24)
        # Alféizar de la ventana superior y faja continua con 4 rosetas cuadradas (z = 4.47 .. 5.09)!
        add_box_bounds(bm_w_e, bx - 0.98, bx + 0.98, Y_WALL - 0.12, Y_WALL + 0.04, 4.96, 5.09)
        for k in range(4):
            rx = bx - 0.68 + k * (1.36 / 3.0)
            add_box_bounds(bm_w_e, rx - 0.16, rx + 0.16, Y_WALL - 0.065, Y_WALL + 0.03, 4.54, 4.90)
            add_disk_xz(bm_w_r, rx, 4.72, Y_WALL - 0.098, Y_WALL - 0.04, 0.085, 0.085, segs=8)

    # ------------------------------------------------------------------
    # 5. PORTAL CENTRAL MONUMENTAL Y ESCUDO CON VOLUTAS EN S (foto-4!)
    # ------------------------------------------------------------------
    p_port = "Portal central y escudo con volutas"
    bm_po_e = pc.get(p_port, "estuco_claro", "building", "documented")
    bm_po_r = pc.get(p_port, "relieve", "building", "documented")
    bm_po_m = pc.get(p_port, "madera_puerta", "building", "documented")
    bm_po_h = pc.get(p_port, "hierro_osc", "building", "documented")
    bm_po_b = pc.get(p_port, "bronce", "building", "documented")
    bm_po_v = pc.get(p_port, "vidrio_osc", "building", "documented")

    # 5a. Jambas molduradas y pilastras del portal central (jambas hasta 4.08, dintel 4.08..4.48 -> cero solape!)
    for side in (-1, 1):
        xa, xb = (1.08, 1.32) if side > 0 else (-1.32, -1.08)
        add_box_bounds(bm_po_e, xa, xb, Y_WALL - 0.12, Y_WALL + 0.06, Z_DECK, 4.08)
        xp0, xp1 = (1.32, 1.64) if side > 0 else (-1.64, -1.32)
        add_box_bounds(bm_po_e, xp0, xp1, Y_WALL - 0.16, Y_WALL + 0.05, Z_DECK, 4.48)
        # Ménsula / consola esculpida lateral (z = 3.80 .. 4.46, crop_p4_portal_cartouche.jpg!)
        mx = side * 1.48
        add_box_bounds(bm_po_r, mx - 0.13, mx + 0.13, Y_WALL - 0.28, Y_WALL - 0.14, 4.12, 4.47)
        add_box_bounds(bm_po_r, mx - 0.105, mx + 0.105, Y_WALL - 0.24, Y_WALL - 0.14, 3.82, 4.12)
        add_disk_xz(bm_po_r, mx, 4.30, Y_WALL - 0.30, Y_WALL - 0.22, 0.088, 0.088, segs=8)

    # Dintel moldeado del vano + clave central esculpida (cierra completamente hasta z = 4.48!)
    add_box_bounds(bm_po_e, -1.32, 1.32, Y_WALL - 0.13, Y_WALL + 0.06, 4.08, 4.48)
    add_box_bounds(bm_po_r, -0.14, 0.14, Y_WALL - 0.21, Y_WALL - 0.10, 4.04, 4.44)

    # Friso del portal con dos rosetas cuadradas y placa central (arranca limpiamente en z = 4.48!)
    add_box_bounds(bm_po_e, -1.68, 1.68, Y_WALL - 0.18, Y_WALL + 0.05, 4.48, 5.06)
    add_box_bounds(bm_po_r, -1.72, 1.72, Y_WALL - 0.23, Y_WALL - 0.15, 4.46, 4.55)
    add_box_bounds(bm_po_r, -1.74, 1.74, Y_WALL - 0.24, Y_WALL - 0.15, 4.96, 5.06)
    add_box_bounds(bm_po_r, -1.16, 1.16, Y_WALL - 0.20, Y_WALL - 0.14, 4.62, 4.90)
    for side in (-1, 1):
        rx = side * 1.46
        add_box_bounds(bm_po_e, rx - 0.16, rx + 0.16, Y_WALL - 0.21, Y_WALL - 0.14, 4.62, 4.90)
        add_disk_xz(bm_po_r, rx, 4.76, Y_WALL - 0.24, Y_WALL - 0.18, 0.085, 0.085, segs=8)

    # Cornisa denticulada volada del portal (z = 5.06 .. 5.39, proyectando 0.46 m!)
    add_box_bounds(bm_po_e, -1.78, 1.78, Y_WALL - 0.28, Y_WALL + 0.04, 5.06, 5.14)
    for k in range(19):
        dx = -1.68 + k * (3.36 / 18.0)
        add_box_bounds(bm_po_r, dx - 0.044, dx + 0.044, Y_WALL - 0.34, Y_WALL - 0.22, 5.14, 5.23)
    add_box_bounds(bm_po_r, -1.86, 1.86, Y_WALL - 0.42, Y_WALL + 0.04, 5.23, 5.32)
    add_box_bounds(bm_po_r, -1.92, 1.92, Y_WALL - 0.46, Y_WALL + 0.04, 5.32, 5.39)

    # 5b. Escudo ovalado esculpido con frontón partido en volutas cóncavas en S (crop_p4_portal_cartouche.jpg!)
    z_cart0 = 5.39
    add_box_bounds(bm_po_e, -1.58, 1.58, Y_WALL - 0.30, Y_WALL - 0.04, z_cart0, z_cart0 + 0.085)
    for side in (-1, 1):
        # Remates verticales tallados en los dos extremos (x = ±1.48)
        add_box_bounds(bm_po_r, side * 1.48 - 0.10, side * 1.48 + 0.10,
                       Y_WALL - 0.26, Y_WALL - 0.06, z_cart0 + 0.08, z_cart0 + 0.38)
        # Curva cóncava elegante en S (cuello de cisne real de foto-4: cae hacia la cornisa y sube al escudo!)
        s_pts = []
        s_hw = []
        tymp_top = []
        for i in range(13):
            t = i / 12.0
            px = side * (1.36 * (1.0 - t) + 0.36 * t)
            # t=0 (extremo exterior): rizo a z=0.22; t=0.30 (depresión cóncava): baja a z=0.14; t=1.0 (escudo): sube a z=0.58!
            pz = 0.22 * (1.0 - t) ** 3 + 0.06 * 3 * t * (1.0 - t) ** 2 + 0.62 * 3 * (t ** 2) * (1.0 - t) + 0.56 * (t ** 3)
            s_pts.append((px, pz))
            s_hw.append(0.052 + 0.012 * math.sin(t * math.pi))
            tymp_top.append((px, max(0.10, pz - 0.03)))
        add_swept_ribbon_xz(bm_po_r, s_pts, s_hw, Y_WALL - 0.31, Y_WALL - 0.10, cx=0.0, cz=z_cart0)
        # Respaldo escultórico que sigue exactamente la silueta cóncava en S (deja ver el vidrio oscuro detrás!)
        tymp_pts = [(side * 1.36, 0.08)] + tymp_top + [(side * 0.36, 0.08)]
        add_prism_xz(bm_po_e, tymp_pts, Y_WALL - 0.23, Y_WALL - 0.08, cx=0.0, cz=z_cart0)
        # Volutas espirales terminales exterior e interior
        add_disk_xz(bm_po_r, side * 1.27, z_cart0 + 0.22, Y_WALL - 0.33, Y_WALL - 0.11, 0.095, 0.095, segs=10)
        add_disk_xz(bm_po_r, side * 0.44, z_cart0 + 0.56, Y_WALL - 0.32, Y_WALL - 0.11, 0.078, 0.078, segs=10)

    # Escudo ovalado central con marco en relieve, cresta floral y blasón interior (z = 5.44 .. 6.40)
    z_sh = z_cart0 + 0.46
    add_oval_ring_xz(bm_po_r, 0.0, z_sh, Y_WALL - 0.38, Y_WALL - 0.10, 0.29, 0.35, 0.41, 0.47, segs=20)
    add_disk_xz(bm_po_e, 0.0, z_sh, Y_WALL - 0.31, Y_WALL - 0.10, 0.31, 0.37, segs=18)
    add_box(bm_po_r, 0.0, Y_WALL - 0.33, z_sh, 0.12, 0.055, 0.46, rot_y=math.radians(32))
    add_disk_xz(bm_po_r, 0.0, z_sh - 0.06, Y_WALL - 0.35, Y_WALL - 0.28, 0.13, 0.11, segs=10)
    add_disk_xz(bm_po_r, 0.0, z_sh + 0.46, Y_WALL - 0.37, Y_WALL - 0.14, 0.15, 0.12, segs=10)
    for side in (-1, 1):
        add_disk_xz(bm_po_r, side * 0.35, z_sh + 0.36, Y_WALL - 0.36, Y_WALL - 0.14, 0.09, 0.09, segs=8)

    # 5c. Portón doble rehundido de madera + reja superior de hierro forjado (crop_p1_portal.jpg!)
    y_door = Y_WALL + 0.38
    add_box_bounds(bm_po_v, -1.075, 1.075, y_door + 0.05, Y_WALL + 0.475, Z_DECK, 4.075)
    add_box_bounds(bm_po_m, -1.06, -0.02, y_door - 0.04, y_door + 0.05, Z_DECK, 3.28)
    add_box_bounds(bm_po_m, +0.02, +1.06, y_door - 0.04, y_door + 0.05, Z_DECK, 3.28)
    for side in (-1, 1):
        lx = side * 0.54
        add_box_bounds(bm_po_b, lx - 0.44, lx + 0.44, y_door - 0.065, y_door - 0.025, Z_DECK + 0.02, Z_DECK + 0.28)
        for zp0, zp1 in ((1.10, 1.92), (2.06, 3.08)):
            add_box_bounds(bm_po_h, lx - 0.36, lx + 0.36, y_door - 0.062, y_door - 0.032, zp0, zp1)
            add_box_bounds(bm_po_m, lx - 0.28, lx + 0.28, y_door - 0.078, y_door - 0.045, zp0 + 0.08, zp1 - 0.08)
        add_box_bounds(bm_po_b, side * 0.14 - 0.025, side * 0.14 + 0.025, y_door - 0.098, y_door - 0.035, 1.80, 2.08)
    add_box_bounds(bm_po_h, -1.07, 1.07, y_door - 0.08, y_door + 0.05, 3.26, 3.38)
    add_box_bounds(bm_po_h, -1.07, 1.07, y_door - 0.06, y_door + 0.04, 3.98, 4.06)
    for k in range(11):
        gx = -0.96 + k * (1.92 / 10.0)
        add_box_bounds(bm_po_h, gx - 0.018, gx + 0.018, y_door - 0.05, y_door + 0.01, 3.38, 4.02)
    add_box_bounds(bm_po_h, -1.04, 1.04, y_door - 0.05, y_door + 0.01, 3.68, 3.72)

    # ------------------------------------------------------------------
    # 6. VENTANALES SUPERIORES Y VANOS LATERALES CON REJAS DE HIERRO
    # ------------------------------------------------------------------
    p_win = "Vanos y ventanales del pórtico"
    bm_wi_v = pc.get(p_win, "vidrio_osc", "building", "documented")
    bm_wi_h = pc.get(p_win, "hierro_osc", "building", "documented")
    bm_wi_e = pc.get(p_win, "estuco_claro", "building", "documented")

    y_glass = Y_WALL + 0.28

    # 6a. Gran ventanal superior central (x = -1.75..+1.75, z = 5.28..8.38, 7x3 cuadros, foto-4!)
    add_box_bounds(bm_wi_v, -1.75, 1.75, y_glass, Y_WALL + 0.47, 5.28, 8.375)
    for k in range(8):
        mx = -1.73 + k * (3.46 / 7.0)
        thick = 0.052 if k in (0, 7) else 0.035
        add_box_bounds(bm_wi_h, mx - thick * 0.5, mx + thick * 0.5, y_glass - 0.045, y_glass + 0.025, 5.28, 8.375)
    for r in range(4):
        mz = 5.30 + r * (3.05 / 3.0)
        thick = 0.052 if r in (0, 3) else 0.035
        add_box_bounds(bm_wi_h, -1.75, 1.75, y_glass - 0.045, y_glass + 0.025, mz - thick * 0.5, mz + thick * 0.5)
    add_box_bounds(bm_wi_e, -1.86, 1.86, Y_WALL - 0.055, Y_WALL + 0.04, 8.36, 8.50)

    # 6b. Ventanales superiores laterales + vanos bajos con reja de hierro (foto-1 & crop_p4_side_bay.jpg!)
    for bx in BAY_CENTERS_SIDE:
        add_box_bounds(bm_wi_v, bx - 0.93, bx + 0.93, y_glass, Y_WALL + 0.47, 5.08, 8.375)
        for k in range(5):
            mx = (bx - 0.91) + k * (1.82 / 4.0)
            thick = 0.052 if k in (0, 4) else 0.035
            add_box_bounds(bm_wi_h, mx - thick * 0.5, mx + thick * 0.5, y_glass - 0.045, y_glass + 0.025, 5.08, 8.375)
        for r in range(5):
            mz = 5.10 + r * (3.25 / 4.0)
            thick = 0.052 if r in (0, 4) else 0.035
            add_box_bounds(bm_wi_h, bx - 0.93, bx + 0.93, y_glass - 0.045, y_glass + 0.025, mz - thick * 0.5, mz + thick * 0.5)
        add_box_bounds(bm_wi_e, bx - 1.02, bx + 1.02, Y_WALL - 0.055, Y_WALL + 0.04, 8.36, 8.50)

        # Vano bajo lateral (x = bx ± 0.795, z = Z_DECK .. 3.915) con reja de hierro forjado
        add_box_bounds(bm_wi_v, bx - 0.795, bx + 0.795, Y_WALL + 0.35, Y_WALL + 0.47, Z_DECK, 3.915)
        y_gr = Y_WALL + 0.16
        add_box_bounds(bm_wi_h, bx - 0.78, bx + 0.78, y_gr - 0.03, y_gr + 0.03, Z_DECK + 0.02, Z_DECK + 0.09)
        add_box_bounds(bm_wi_h, bx - 0.78, bx + 0.78, y_gr - 0.03, y_gr + 0.03, 3.84, 3.91)
        for k in range(9):
            gx = (bx - 0.72) + k * (1.44 / 8.0)
            add_box_bounds(bm_wi_h, gx - 0.017, gx + 0.017, y_gr - 0.022, y_gr + 0.022, Z_DECK + 0.06, 3.88)
        for rz in (1.28, 1.92, 2.56, 3.20, 3.56):
            add_box_bounds(bm_wi_h, bx - 0.76, bx + 0.76, y_gr - 0.025, y_gr + 0.025, rz - 0.018, rz + 0.018)
        for side in (-1, 1):
            add_box(bm_wi_h, bx + side * 0.56, y_gr, 3.70, 0.36, 0.035, 0.035, rot_y=side * math.radians(38))

    # ------------------------------------------------------------------
    # 7. ENTABLAMENTO: ARQUITRABE, 8 DISCOS Y ARTESONADO DEL PÓRTICO (Z = 9.06 .. 9.66)
    # ------------------------------------------------------------------
    p_arch = "Entablamento — arquitrabe y artesonado"
    bm_ar_e = pc.get(p_arch, "estuco_claro", "building", "documented")
    bm_ar_r = pc.get(p_arch, "relieve", "building", "documented")
    bm_ar_s = pc.get(p_arch, "piedra_sombra", "building", "documented")

    # 3 platabandas escalonadas del arquitrabe frontal (retornan limpiamente hasta Y_WALL + 0.09)
    add_box_bounds(bm_ar_e, -X_BODY - 0.08, X_BODY + 0.08, Y_ARCH_FRONT,        Y_WALL + 0.09, Z_CAP_TOP,        Z_CAP_TOP + 0.18)
    add_box_bounds(bm_ar_e, -X_BODY - 0.13, X_BODY + 0.13, Y_ARCH_FRONT - 0.05, Y_WALL + 0.09, Z_CAP_TOP + 0.18, Z_CAP_TOP + 0.38)
    add_box_bounds(bm_ar_e, -X_BODY - 0.18, X_BODY + 0.18, Y_ARCH_FRONT - 0.10, Y_WALL + 0.09, Z_CAP_TOP + 0.38, Z_ARCH_TOP - 0.08)
    add_box_bounds(bm_ar_r, -X_BODY - 0.25, X_BODY + 0.25, Y_ARCH_FRONT - 0.19, Y_WALL + 0.09, Z_ARCH_TOP - 0.08, Z_ARCH_TOP)

    # 8 Discos / medallones circulares elevados sobre el eje de cada columna (crop_p4_capitals_coffers.jpg!)
    for cx in COL_XS:
        add_disk_xz(bm_ar_r, cx, Z_CAP_TOP + 0.34, Y_ARCH_FRONT - 0.22, Y_ARCH_FRONT - 0.03, 0.21, 0.21, segs=16)

    # Cielorraso artesonado bajo el pórtico (12 casetones rehundidos con rosetón floral, foto-4!)
    y_cof0 = -6.72
    y_cof1 = Y_WALL + 0.01
    z_beam_bot = Z_CAP_TOP - 0.15
    add_box_bounds(bm_ar_e, -8.94, 8.94, y_cof0 - 0.16, y_cof0 + 0.08, z_beam_bot, Z_CAP_TOP)
    add_box_bounds(bm_ar_e, -8.94, 8.94, y_cof1 - 0.14, y_cof1 + 0.02, z_beam_bot, Z_CAP_TOP)
    for cx in COL_XS:
        add_box_bounds(bm_ar_e, cx - 0.24, cx + 0.24, y_cof0 + 0.07, y_cof1 - 0.13, z_beam_bot, Z_CAP_TOP)

    def add_coffer_row(x0, x1, n_coffers):
        span = x1 - x0
        cw = span / n_coffers
        yc = (y_cof0 + 0.08 + y_cof1 - 0.14) * 0.5
        cd = (y_cof1 - 0.14) - (y_cof0 + 0.08)
        for i in range(n_coffers):
            cx_k = x0 + (i + 0.5) * cw
            if i > 0:
                xd = x0 + i * cw
                add_box_bounds(bm_ar_e, xd - 0.09, xd + 0.09, y_cof0 + 0.07, y_cof1 - 0.13, z_beam_bot, Z_CAP_TOP)
            iw = cw * 0.5 - 0.10
            id_h = cd * 0.5 - 0.04
            t_in = 0.09
            z_step = z_beam_bot + 0.06
            add_box_bounds(bm_ar_s, cx_k - iw, cx_k + iw, yc - id_h, yc - id_h + t_in, z_step, Z_CAP_TOP)
            add_box_bounds(bm_ar_s, cx_k - iw, cx_k + iw, yc + id_h - t_in, yc + id_h, z_step, Z_CAP_TOP)
            add_box_bounds(bm_ar_s, cx_k - iw, cx_k - iw + t_in, yc - id_h + t_in, yc + id_h - t_in, z_step, Z_CAP_TOP)
            add_box_bounds(bm_ar_s, cx_k + iw - t_in, cx_k + iw, yc - id_h + t_in, yc + id_h - t_in, z_step, Z_CAP_TOP)
            r_ros = min(iw, id_h) * 0.52
            add_cyl(bm_ar_r, cx_k, yc, Z_CAP_TOP - 0.08, Z_CAP_TOP, r_ros, r_ros * 0.85, segs=10, smooth=False)
            add_cyl(bm_ar_r, cx_k, yc, Z_CAP_TOP - 0.11, Z_CAP_TOP - 0.075, r_ros * 0.45, r_ros * 0.35, segs=8, smooth=False)

    add_coffer_row(-2.21, +2.21, 4)
    add_coffer_row(-6.75, -4.11, 2)
    add_coffer_row(+4.11, +6.75, 2)
    for px in PAIR_CENTERS:
        add_coffer_row(px - 0.48, px + 0.48, 1)

    # ------------------------------------------------------------------
    # 8. ENTABLAMENTO: FRISO ESCULPIDO, DENTÍCULOS, MODILLONES Y CORNISA (Z = 9.66 .. 11.36)
    # ------------------------------------------------------------------
    p_ent = "Entablamento — friso, dentículos y cornisa"
    bm_en_e = pc.get(p_ent, "estuco_claro", "building", "documented")
    bm_en_r = pc.get(p_ent, "relieve", "building", "documented")
    bm_en_s = pc.get(p_ent, "piedra_sombra", "building", "documented")

    # Cuerpo macizo del friso (cierra herméticamente hasta Y_WALL + 0.12)
    add_box_bounds(bm_en_e, -X_BODY - 0.14, X_BODY + 0.14, Y_ARCH_FRONT - 0.06, Y_WALL + 0.12, Z_ARCH_TOP, Z_FRIEZE_TOP)

    zf0 = Z_ARCH_TOP + 0.08
    zf1 = Z_FRIEZE_TOP - 0.08
    zfc = (zf0 + zf1) * 0.5
    yf_face = Y_ARCH_FRONT - 0.06

    def add_framed_panel_front(bm_frame, x0, x1, y_f, z0, z1, t=0.052, proj=0.055):
        add_box_bounds(bm_frame, x0, x1, y_f - proj, y_f + 0.02, z0, z0 + t)
        add_box_bounds(bm_frame, x0, x1, y_f - proj, y_f + 0.02, z1 - t, z1)
        add_box_bounds(bm_frame, x0, x0 + t, y_f - proj, y_f + 0.02, z0 + t, z1 - t)
        add_box_bounds(bm_frame, x1 - t, x1, y_f - proj, y_f + 0.02, z0 + t, z1 - t)

    # 8 metopas esculpidas (2 sobre cada par de columnas) con guirnalda/roleos clásicos curvos (foto-4!)
    for cx in COL_XS:
        add_framed_panel_front(bm_en_r, cx - 0.62, cx + 0.62, yf_face, zf0, zf1, t=0.05, proj=0.062)
        # Florón ovalado central
        add_disk_xz(bm_en_r, cx, zfc, yf_face - 0.082, yf_face + 0.01, 0.12, 0.11, segs=10)
        # Roleos curvos en guirnalda simétricos a izquierda y derecha
        for side in (-1, 1):
            sw_pts = []
            for i in range(6):
                t = i / 5.0
                px = side * (0.14 + 0.36 * t)
                pz = -0.055 * math.sin(t * math.pi) + 0.04 * (t - 0.5)
                sw_pts.append((px, pz))
            add_swept_ribbon_xz(bm_en_r, sw_pts, 0.032, yf_face - 0.068, yf_face + 0.01, cx=cx, cz=zfc)
            add_disk_xz(bm_en_r, cx + side * 0.45, zfc + 0.02, yf_face - 0.075, yf_face + 0.01, 0.058, 0.058, segs=8)

    # 3 paneles horizontales lisos enmarcados sobre los 3 vanos abiertos
    for bx0, bx1 in ((-6.24, -4.62), (-1.70, +1.70), (+4.62, +6.24)):
        add_framed_panel_front(bm_en_r, bx0, bx1, yf_face, zf0, zf1, t=0.05, proj=0.055)
        add_box_bounds(bm_en_s, bx0 + 0.055, bx1 - 0.055, yf_face - 0.018, yf_face + 0.01, zf0 + 0.055, zf1 - 0.055)

    # Molduras de transición + DENTÍCULOS densos + MODILLONES refinados (Z = 10.34 .. 10.88, foto-4!)
    add_box_bounds(bm_en_e, -X_BODY - 0.22, X_BODY + 0.22, Y_ARCH_FRONT - 0.16, Y_WALL + 0.12, Z_FRIEZE_TOP, Z_FRIEZE_TOP + 0.12)
    add_box_bounds(bm_en_s, -X_BODY - 0.26, X_BODY + 0.26, Y_ARCH_FRONT - 0.20, Y_WALL + 0.12, Z_FRIEZE_TOP + 0.12, Z_DENTIL_TOP)
    add_box_bounds(bm_en_r, -X_BODY - 0.28, X_BODY + 0.28, Y_ARCH_FRONT - 0.24, Y_WALL + 0.10, Z_FRIEZE_TOP + 0.08, Z_FRIEZE_TOP + 0.16)

    # Hilera densa de DENTÍCULOS frontales (68 piezas) + 6 retornos por lado
    z_d0 = Z_FRIEZE_TOP + 0.16    # 10.50
    z_d1 = Z_FRIEZE_TOP + 0.36    # 10.70
    n_dent_f = 68
    x_d_span = X_BODY + 0.28
    for i in range(n_dent_f):
        dx = -x_d_span + (i + 0.5) * (2.0 * x_d_span / n_dent_f)
        add_box_bounds(bm_en_r, dx - 0.070, dx + 0.070, Y_ARCH_FRONT - 0.36, Y_ARCH_FRONT - 0.18, z_d0, z_d1)
    for side in (-1, 1):
        for j in range(6):
            dy = Y_ARCH_FRONT - 0.10 + j * 0.32
            if dy > Y_WALL - 0.08:
                break
            xa, xb = side * (X_BODY + 0.24), side * (X_BODY + 0.40)
            add_box_bounds(bm_en_r, min(xa, xb), max(xa, xb), dy - 0.070, dy + 0.070, z_d0, z_d1)

    # Moldura sobre los dentículos (z = 10.70 .. 10.74)
    add_box_bounds(bm_en_e, -X_BODY - 0.40, X_BODY + 0.40, Y_ARCH_FRONT - 0.38, Y_WALL + 0.10, z_d1, z_d1 + 0.04)

    # Hilera refinada de MODILLONES clásicos bajo el vuelo de la cornisa (42 frontales + 5 laterales, foto-4!)
    z_m0 = z_d1 + 0.035
    z_m1 = Z_DENTIL_TOP + 0.005
    n_mod_f = 42
    x_m_span = X_BODY + 0.34
    for i in range(n_mod_f):
        mx = -x_m_span + (i + 0.5) * (2.0 * x_m_span / n_mod_f)
        add_box_bounds(bm_en_r, mx - 0.088, mx + 0.088, Y_ARCH_FRONT - 0.64, Y_ARCH_FRONT - 0.26, z_m0 + 0.055, z_m1)
        add_box_bounds(bm_en_r, mx - 0.072, mx + 0.072, Y_ARCH_FRONT - 0.50, Y_ARCH_FRONT - 0.26, z_m0, z_m0 + 0.060)
    for side in (-1, 1):
        for j in range(4):
            dy = Y_ARCH_FRONT - 0.12 + j * 0.48
            if dy > Y_WALL - 0.12:
                break
            xa, xb = side * (X_BODY + 0.28), side * (X_BODY + 0.64)
            xc = side * (X_BODY + 0.50)
            add_box_bounds(bm_en_r, min(xa, xb), max(xa, xb), dy - 0.085, dy + 0.085, z_m0 + 0.055, z_m1)
            add_box_bounds(bm_en_r, min(xa, xc), max(xa, xc), dy - 0.070, dy + 0.070, z_m0, z_m0 + 0.060)

    # Gran CORNISA CLÁSICA VOLADA (corona + cimacio + goterón, Z = 10.88 .. 11.36)
    add_box_bounds(bm_en_e, -X_BODY - 0.70, X_BODY + 0.70, Y_ARCH_FRONT - 0.76, Y_WALL + 0.12, Z_DENTIL_TOP, Z_DENTIL_TOP + 0.23, bevel=0.012)
    add_box_bounds(bm_en_r, -X_BODY - 0.78, X_BODY + 0.78, Y_ARCH_FRONT - 0.86, Y_WALL + 0.12, Z_DENTIL_TOP + 0.23, Z_CORNICE_TOP - 0.10, bevel=0.015)
    add_box_bounds(bm_en_e, -X_BODY - 0.84, X_BODY + 0.84, Y_ARCH_FRONT - 0.92, Y_WALL + 0.12, Z_CORNICE_TOP - 0.10, Z_CORNICE_TOP, bevel=0.010)

    # ------------------------------------------------------------------
    # 9. ÁTICO BALAUSTRADA Y 4 PEDESTALES CON CRESTERÍAS (Z = 11.36 .. 12.90)
    # ------------------------------------------------------------------
    p_att = "Ático balaustrada y pedestales con crestería"
    bm_at_e = pc.get(p_att, "estuco_claro", "building", "documented")
    bm_at_r = pc.get(p_att, "relieve", "building", "documented")
    bm_at_s = pc.get(p_att, "piedra_sombra", "building", "documented")

    y_at_f = Y_ARCH_FRONT - 0.14     # -7.60 m
    y_at_b = Y_ARCH_FRONT + 0.38     # -7.08 m

    # Zócalo corrido del ático sobre la cornisa (Z = 11.36 .. 11.62)
    add_box_bounds(bm_at_s, -X_BODY + 0.01, X_BODY - 0.01, y_at_f - 0.03, y_at_b + 0.03, Z_CORNICE_TOP, Z_ATTIC_BASE)

    # 4 Pedestales clásicos alineados sobre los 4 pares de columnas (x = ±7.70, ±3.16)
    ped_half_w = 1.22
    for px in PAIR_CENTERS:
        add_box_bounds(bm_at_s, px - ped_half_w - 0.04, px + ped_half_w + 0.04,
                       y_at_f - 0.08, y_at_b + 0.05, Z_CORNICE_TOP + 0.005, Z_ATTIC_BASE + 0.06)
        add_box_bounds(bm_at_e, px - ped_half_w, px + ped_half_w,
                       y_at_f - 0.04, y_at_b + 0.02, Z_ATTIC_BASE + 0.06, Z_PED_TOP - 0.14)
        add_framed_panel_front(bm_at_r, px - ped_half_w + 0.14, px + ped_half_w - 0.14,
                               y_at_f - 0.04, Z_ATTIC_BASE + 0.14, Z_PED_TOP - 0.22, t=0.055, proj=0.05)
        add_box_bounds(bm_at_r, px - ped_half_w - 0.06, px + ped_half_w + 0.06,
                       y_at_f - 0.10, y_at_b + 0.06, Z_PED_TOP - 0.14, Z_PED_TOP)
        add_acroterion_crest(bm_at_r, bm_at_e, px, y_at_f - 0.05, Z_PED_TOP, width=1.04, height=0.40)

    # 3 Tramos de balaustrada real (9 izq + 14 centro + 9 der = 32 balaustres torneados!)
    bal_runs = [
        (-7.70 + ped_half_w, -3.16 - ped_half_w, 9,  0.94),
        (-3.16 + ped_half_w, +3.16 - ped_half_w, 14, 1.00),
        (+3.16 + ped_half_w, +7.70 - ped_half_w, 9,  0.94),
    ]
    z_rail_bot = Z_ATTIC_BASE + 0.10
    z_rail_top = Z_BAL_TOP - 0.14
    yc_bal = (y_at_f + y_at_b) * 0.5
    for rx0, rx1, n_bal, r_sc in bal_runs:
        add_box_bounds(bm_at_e, rx0, rx1, y_at_f, y_at_b, Z_ATTIC_BASE, z_rail_bot)
        add_box_bounds(bm_at_e, rx0, rx1, y_at_f - 0.04, y_at_b + 0.03, z_rail_top, Z_BAL_TOP)
        span = rx1 - rx0
        for i in range(n_bal):
            bx = rx0 + (i + 0.5) * (span / n_bal)
            add_baluster(bm_at_r, bx, yc_bal, z_rail_bot, z_rail_top, r_scale=r_sc)

    # Cierre lateral sólido del pretil en los extremos izquierdo y derecho (x = ±8.92 .. ±X_BODY)
    for side in (-1, 1):
        xa = side * (7.70 + ped_half_w)
        xb = side * X_BODY
        add_box_bounds(bm_at_e, min(xa, xb), max(xa, xb), y_at_f - 0.02, y_at_b + 0.02, Z_CORNICE_TOP + 0.005, Z_BAL_TOP - 0.04)
        add_box_bounds(bm_at_r, min(xa, xb) - 0.03, max(xa, xb) + 0.03, y_at_f - 0.06, y_at_b + 0.05, Z_BAL_TOP - 0.04, Z_BAL_TOP + 0.06)

    # ------------------------------------------------------------------
    # 10. VOLUMEN PRINCIPAL, MEDIANERAS NEUTRAS Y CUBIERTA PLANA (inferred)
    # ------------------------------------------------------------------
    p_rear = "Volumen principal, medianeras y cubierta inferida"
    bm_re_m = pc.get(p_rear, "muro_inferido", "building", "inferred")
    bm_re_s = pc.get(p_rear, "piedra_sombra", "building", "inferred")
    bm_re_t = pc.get(p_rear, "azotea", "building", "inferred")

    # Cuerpo principal cerrado del salón bancario:
    # Arranca en y = Y_WALL + 0.50 (detrás de TODOS los vanos rehundidos del pórtico!) hasta Y_BACK = +6.50,
    # más dos retornos laterales macizos en x = ±(8.98..X_BODY) que enlazan limpiamente con las pilastras esquineras!
    Z_ROOF_DECK = Z_CORNICE_TOP - 0.16  # 11.20 m
    add_box_bounds(bm_re_m, -X_BODY, X_BODY, Y_WALL + 0.50, Y_BACK, 0.00, Z_ROOF_DECK)
    # Enlace lateral hermético detrás de las dos pilastras esquineras (y = Y_WALL + 0.075 .. Y_WALL + 0.50)
    add_box_bounds(bm_re_m, -X_BODY, -8.98, Y_WALL + 0.075, Y_WALL + 0.50, 0.00, Z_ROOF_DECK)
    add_box_bounds(bm_re_m, +8.98, +X_BODY, Y_WALL + 0.075, Y_WALL + 0.50, 0.00, Z_ROOF_DECK)
    # Cierre superior macizo tras el entablamento entre y = Y_WALL + 0.08 y Y_WALL + 0.50 (z = Z_CAP_TOP .. Z_ROOF_DECK)
    add_box_bounds(bm_re_m, -8.98, +8.98, Y_WALL + 0.08, Y_WALL + 0.50, Z_CAP_TOP, Z_ROOF_DECK)

    # Losa maciza de cubierta (azotea plana continua desde detrás del ático hasta el pretil trasero!)
    # Nota: el tramo delantero (y = y_at_b .. Y_WALL + 0.08) queda sellado a Z = Z_CORNICE_TOP - 0.02
    # y la azotea principal detrás a Z = Z_ROOF_DECK + 0.04 (cero solapes coplanares y cero huecos!).
    add_box_bounds(bm_re_t, -X_BODY + 0.36, X_BODY - 0.36, Y_WALL + 0.14, Y_BACK - 0.36, Z_ROOF_DECK, Z_ROOF_DECK + 0.06)
    # Escalón de enlace limpio de cubierta entre el dorso del ático y la azotea trasera
    add_box_bounds(bm_re_t, -X_BODY + 0.36, X_BODY - 0.36, y_at_b + 0.04, Y_WALL + 0.14, Z_CORNICE_TOP - 0.08, Z_CORNICE_TOP + 0.01)

    # Pretiles laterales y posterior sin solape en esquinas (laterales llegan hasta Y_BACK - 0.34,
    # trasero corre de -X_BODY a +X_BODY en Y_BACK - 0.34 .. Y_BACK -> CERO z-fighting!).
    Z_SIDE_PARAPET = 12.15
    # Pretiles laterales izquierdo y derecho (desde y_at_b + 0.02 hasta Y_BACK - 0.34)
    add_box_bounds(bm_re_m, -X_BODY, -X_BODY + 0.34, y_at_b + 0.02, Y_BACK - 0.34, Z_ROOF_DECK, Z_SIDE_PARAPET)
    add_box_bounds(bm_re_m,  X_BODY - 0.34, X_BODY,  y_at_b + 0.02, Y_BACK - 0.34, Z_ROOF_DECK, Z_SIDE_PARAPET)
    # Pretil posterior continuo de esquina a esquina
    add_box_bounds(bm_re_m, -X_BODY, X_BODY, Y_BACK - 0.34, Y_BACK, Z_ROOF_DECK, Z_SIDE_PARAPET)

    # Albardilla perimetral limpia sin solapes en esquinas
    add_box_bounds(bm_re_s, -X_BODY - 0.04, -X_BODY + 0.38, y_at_b + 0.04, Y_BACK - 0.38, Z_SIDE_PARAPET, Z_SIDE_PARAPET + 0.09)
    add_box_bounds(bm_re_s,  X_BODY - 0.38,  X_BODY + 0.04, y_at_b + 0.04, Y_BACK - 0.38, Z_SIDE_PARAPET, Z_SIDE_PARAPET + 0.09)
    add_box_bounds(bm_re_s, -X_BODY - 0.04,  X_BODY + 0.04, Y_BACK - 0.38, Y_BACK + 0.04, Z_SIDE_PARAPET, Z_SIDE_PARAPET + 0.09)

    # Zócalo e imposta sobrios en las medianeras laterales y posterior (SIN cruzar los vanos del pórtico!)
    add_box_bounds(bm_re_s, -X_BODY - 0.05, -X_BODY + 0.02, Y_WALL + 0.09, Y_BACK + 0.05, 0.00, Z_DECK + 0.56)
    add_box_bounds(bm_re_s,  X_BODY - 0.02,  X_BODY + 0.05, Y_WALL + 0.09, Y_BACK + 0.05, 0.00, Z_DECK + 0.56)
    add_box_bounds(bm_re_s, -X_BODY + 0.02,  X_BODY - 0.02, Y_BACK - 0.02, Y_BACK + 0.05, 0.00, Z_DECK + 0.56)
    add_box_bounds(bm_re_s, -X_BODY - 0.05, -X_BODY + 0.02, Y_WALL + 0.14, Y_BACK + 0.05, Z_ROOF_DECK - 0.24, Z_ROOF_DECK)
    add_box_bounds(bm_re_s,  X_BODY - 0.02,  X_BODY + 0.05, Y_WALL + 0.14, Y_BACK + 0.05, Z_ROOF_DECK - 0.24, Z_ROOF_DECK)
    add_box_bounds(bm_re_s, -X_BODY + 0.02,  X_BODY - 0.02, Y_BACK - 0.02, Y_BACK + 0.05, Z_ROOF_DECK - 0.24, Z_ROOF_DECK)

    # ------------------------------------------------------------------
    # 11. ANDÉN URBANO Y BORDE DE CALZADA DE CONTEXTO (role="context")
    # ------------------------------------------------------------------
    p_ctx = "Andén urbano y borde de calle"
    bm_an = pc.get(p_ctx, "anden", "context", "documented")
    bm_ca = pc.get(p_ctx, "calzada", "context", "documented")

    # Andén frontal y perimetral limpio apoyado exactamente en Z = 0.00
    add_box_bounds(bm_an, -X_BODY - 1.60, X_BODY + 1.60, -10.50, Y_BACK + 1.10, 0.00, 0.11, bevel=0.01)
    # Borde sobrio de calzada
    add_box_bounds(bm_ca, -X_BODY - 2.10, X_BODY + 2.10, -12.00, Y_BACK + 1.50, 0.00, 0.035)

    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB (Y .BLEND OPCIONAL)
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit("Uso: blender -b --factory-startup --python banco-dugand.py -- <salida.glb> [--save-blend <ruta.blend>]")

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

    pc = build_banco_dugand()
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
        "mat-piedra_clara": ("stone", 0.45),
        "mat-piedra_media": ("stone", 0.50),
        "mat-piedra_sombra": ("stone", 0.50),
        "mat-ornamento": ("stone", 0.38),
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
