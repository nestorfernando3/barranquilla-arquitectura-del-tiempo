"""
Generador Blender (bpy + bmesh) de la Antigua Aduana (1919–1921, Leslie O. Arbouin,
Carrera 50 / frente fluvial de Barranquilla) para Barranquilla · Arquitectura del
tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons, CC BY-SA 4.0):
- photo-1.jpg: Felipe Restrepo Acosta — vista tres cuartos derecha de la fachada
  principal amarilla ocre con pórtico neoclásico, 6 vanos por ala, áticos
  esquineros acanalados, guardapolvos oscuros inclinados y arranque del ala baja.
- photo-2.jpg: Felipe Restrepo Acosta — vista tres cuartos izquierda completa
  desde el extremo norte hasta la galería baja oriental y el pabellón esquinero
  cupulado con tambor, cúpula de 8 nervaduras blancas y linterna octogonal.
- photo-3.jpg: Felipe Restrepo Acosta — primer plano del pórtico monumental
  tetrástilo (4 columnas gigantes con plinto ocre, basa ática blanca, tercio
  inferior blanco acanalado, fuste ocre liso y capitel blanco, más 2 pilastras
  antae posteriores), inscripción "ADMINISTRACION DE LA ADUANA", frontón
  triangular denticulado, balconcillos abalaustrados, rejas y guardapolvos.
- photo-4.jpg: Jdvillalobos — elevación frontal completa desde Carrera 50:
  simetría estricta (6 vanos a cada lado del pórtico, alternando puertas con
  montante tripartito y ventanas altas con reja), portal central verde oscuro
  con clave esculpida y ausencia de torre de reloj central.

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Fachada principal mirando hacia Blender -Y -> glTF +Z (frontAxis="+z").
- Base del edificio y andén apoyados exactamente en Z = 0.00.
- Cada objeto de malla lleva exactamente un material PBR, transformación
  identidad, nombre semántico "antigua-aduana · <parte>" y extras {role, evidence}.

Uso:
  blender -b --factory-startup --python antigua-aduana.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector

SLUG = "antigua-aduana"
DISPLAY_NAME = "Antigua Aduana"


# ==============================================================================
# PALETA PBR (sRGB -> lineal para render fiel con NeutralToneMapping y Cycles)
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
    "ocre_fachada":      ("#e6ae1e", 0.82, 0.02),  # estuco amarillo ocre saturado (cuerpo principal, columnas, cúpula)
    "ocre_zocalo":       ("#c99017", 0.86, 0.02),  # ocre más profundo para zócalo corrido y plintos
    "ocre_inferido":     ("#cda64c", 0.88, 0.01),  # ocre neutro sobrio para zaga y testeros inferidos
    "moldura_blanca":    ("#f7f3e8", 0.75, 0.02),  # caliza/estuco blanco nítido (recercos, cornisas, fustes estriados, nervaduras)
    "relieve_blanco":    ("#fbf8f0", 0.72, 0.02),  # blanco esculpido (capiteles, balaustres, medallones, claves, inscripción)
    "madera_oscura":     ("#3c2517", 0.58, 0.04),  # carpintería y postigos de madera oscura en vanos y puertas
    "puerta_verde":      ("#1d452e", 0.54, 0.05),  # portón central verde aduanero (documentado en photo-4)
    "vidrio_osc":        ("#16212a", 0.16, 0.18),  # acristalamiento oscuro interior reflectante
    "guardapolvo":       ("#232528", 0.48, 0.44),  # guardapolvos metálicos acanalados oscuros inclinados
    "hierro_reja":       ("#1e2022", 0.44, 0.58),  # rejas de hierro forjado y escuadras diagonales de soporte
    "cubierta_techo":    ("#8d8575", 0.90, 0.01),  # cubierta plana y faldones ocultos tras parapeto
    "piedra_grada":      ("#97948e", 0.82, 0.02),  # peldaño de granito gris en acceso del pórtico (photo-3)
    "anden":             ("#b99577", 0.88, 0.01),  # andén peatonal pavimentado de Carrera 50 (contexto)
    "calzada":           ("#765f54", 0.93, 0.01),  # franja de calzada adoquinada de contexto
}


# ==============================================================================
# UTILIDADES BMESH CON NORMALES VERIFICADAS Y CERO TRIÁNGULOS DEGENERADOS
# ==============================================================================

class PartCollector:
    """Agrupa bmeshes por (nombre_semántico, material, role, evidence)."""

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
            "ocre_fachada": "estuco ocre",
            "ocre_zocalo": "zócalo ocre",
            "ocre_inferido": "muro neutro",
            "moldura_blanca": "molduras blancas",
            "relieve_blanco": "relieve blanco",
            "madera_oscura": "carpintería madera",
            "puerta_verde": "portón verde",
            "vidrio_osc": "vidrio oscuro",
            "guardapolvo": "guardapolvos metálicos",
            "hierro_reja": "rejas y herrajes",
            "cubierta_techo": "cubierta",
            "piedra_grada": "grada granito",
            "anden": "andén pavimentado",
            "calzada": "calzada",
        }

        objs = []
        for (part_name, mat_key, role, evidence), bm in self.buckets.items():
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')

            bad_faces = [
                f for f in bm.faces
                if (not f.is_valid)
                or f.calc_area() < 1e-7
                or any(e.calc_length() < 1e-5 for e in f.edges)
            ]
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
    if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
        return
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=(sx, sy, sz), verts=tmp.verts)
    if bevel > 0.0:
        b = min(bevel, sx * 0.22, sy * 0.22, sz * 0.22)
        if b > 2e-4:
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


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=16, smooth=True, phase=0.0):
    if r_top is None:
        r_top = r_bot
    if z1 - z0 <= 1e-4 or max(r_bot, r_top) <= 1e-4:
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
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_lathe(bm, cx, cy, profile_rz, segs=18, smooth=True, phase=0.0, flat_steps=None):
    """Sólido de revolución cerrado a partir de lista (r, z) ordenada de abajo a arriba."""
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
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_prism_xy(bm, pts_xy, z0, z1, smooth_sides=False):
    """Extruye un polígono 2D (x, y) cerrado desde z0 hasta z1."""
    if len(pts_xy) < 3 or z1 - z0 <= 1e-4:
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
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_prism_xz(bm, pts_xz, y0, y1, cx=0.0, cz=0.0, rot_z=0.0, pivot=(0.0, 0.0), smooth_sides=False):
    """Extruye un polígono 2D (x, z) en el plano XZ a lo largo de Y de y0 a y1."""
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
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_prism_yz(bm, pts_yz, x0, x1, smooth_sides=False):
    """Extruye un polígono 2D (y, z) en el plano YZ a lo largo de X de x0 a x1."""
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
    pts = list(pts_yz) if area > 0 else list(reversed(pts_yz))

    tmp = bmesh.new()
    left = [tmp.verts.new((x0, y, z)) for y, z in pts]
    right = [tmp.verts.new((x1, y, z)) for y, z in pts]
    tmp.faces.new(list(reversed(left))).smooth = False
    tmp.faces.new(right).smooth = False
    for i in range(n):
        ni = (i + 1) % n
        tmp.faces.new((left[i], left[ni], right[ni], right[i])).smooth = smooth_sides
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_ring_xz(bm, cx, cz, y0, y1, r_in, r_out, segs=18, rot_z=0.0, pivot=(0.0, 0.0)):
    """Anillo circular en el plano XZ (medallones de friso y óculos de linterna)."""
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
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_arch_band_xz(bm, cx, cz_spring, y0, y1, r_in, r_out, segs=12, rot_z=0.0, pivot=(0.0, 0.0)):
    """Moldura semicircular superior (0..pi) en plano XZ extruida de y0 a y1."""
    if y0 > y1:
        y0, y1 = y1, y0
    tmp = bmesh.new()
    fi, fo, bi, bo = [], [], [], []
    for i in range(segs + 1):
        a = math.pi * (i / segs)
        ca, sa = math.cos(a), math.sin(a)
        fi.append(tmp.verts.new((cx + r_in * ca, y0, cz_spring + r_in * sa)))
        fo.append(tmp.verts.new((cx + r_out * ca, y0, cz_spring + r_out * sa)))
        bi.append(tmp.verts.new((cx + r_in * ca, y1, cz_spring + r_in * sa)))
        bo.append(tmp.verts.new((cx + r_out * ca, y1, cz_spring + r_out * sa)))
    for i in range(segs):
        tmp.faces.new((fo[i], fo[i + 1], fi[i + 1], fi[i])).smooth = False
        tmp.faces.new((bi[i], bi[i + 1], bo[i + 1], bo[i])).smooth = False
        tmp.faces.new((fo[i + 1], bo[i + 1], bo[i], fo[i])).smooth = True
        tmp.faces.new((fi[i], bi[i], bi[i + 1], fi[i + 1])).smooth = True
    tmp.faces.new((fi[0], fo[0], bo[0], bi[0])).smooth = False
    tmp.faces.new((fo[-1], fi[-1], bi[-1], bo[-1])).smooth = False
    if abs(rot_z) > 1e-7:
        px, py = pivot
        bmesh.ops.rotate(tmp, cent=(px, py, 0.0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=tmp.verts)
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_fluted_drum(bm, cx, cy, z0, z1, r_out, r_in, n_flutes=18):
    """Tercio inferior blanco de columna con 18 estrías verticales reales y apófigo."""
    ang_profile = [
        (0.00, r_out),
        (0.32, r_in),
        (0.68, r_in),
    ]
    n_ring = n_flutes * len(ang_profile)
    cap_h = 0.065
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
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(bm, tmp)


def add_turned_baluster(bm, cx, cy, z0, z1, r_max=0.044, segs=6):
    """Balaustre clásico torneado para los balconcillos blancos (photo-3)."""
    h = z1 - z0
    prof = [
        (r_max * 0.86, z0),
        (r_max * 0.56, z0 + h * 0.14),
        (r_max * 1.00, z0 + h * 0.38),
        (r_max * 0.46, z0 + h * 0.72),
        (r_max * 0.86, z0 + h * 0.90),
        (r_max * 0.86, z1),
    ]
    add_lathe(bm, cx, cy, prof, segs=segs, smooth=True, flat_steps={4})


def add_relief_inscription(bm, text, cx, y_front, cz, char_h=0.22, char_w=0.14,
                           pitch=0.195, stroke=0.028, depth=0.036):
    """Genera letras geométricas 3D limpias en relieve (100% sólidas, 0 degeneradas)
    para la inscripción documental 'ADMINISTRACION DE LA ADUANA' sobre el friso."""
    # Cada glifo se define como lista de segmentos normalizados (u0, v0, u1, v1) en [0..1]x[0..1]
    GLYPHS = {
        "A": [(0.05, 0.0, 0.45, 1.0), (0.95, 0.0, 0.55, 1.0), (0.22, 0.36, 0.78, 0.36)],
        "C": [(0.92, 0.94, 0.14, 0.94), (0.14, 0.94, 0.14, 0.06), (0.14, 0.06, 0.92, 0.06)],
        "D": [(0.14, 0.0, 0.14, 1.0), (0.14, 0.94, 0.68, 0.94), (0.68, 0.94, 0.90, 0.70),
              (0.90, 0.70, 0.90, 0.30), (0.90, 0.30, 0.68, 0.06), (0.68, 0.06, 0.14, 0.06)],
        "E": [(0.14, 0.0, 0.14, 1.0), (0.14, 0.94, 0.90, 0.94), (0.14, 0.50, 0.78, 0.50), (0.14, 0.06, 0.90, 0.06)],
        "I": [(0.50, 0.0, 0.50, 1.0), (0.22, 0.94, 0.78, 0.94), (0.22, 0.06, 0.78, 0.06)],
        "L": [(0.16, 0.0, 0.16, 1.0), (0.16, 0.06, 0.90, 0.06)],
        "M": [(0.08, 0.0, 0.08, 1.0), (0.92, 0.0, 0.92, 1.0), (0.08, 0.96, 0.50, 0.34), (0.92, 0.96, 0.50, 0.34)],
        "N": [(0.12, 0.0, 0.12, 1.0), (0.88, 0.0, 0.88, 1.0), (0.12, 0.96, 0.88, 0.04)],
        "O": [(0.14, 0.06, 0.14, 0.94), (0.86, 0.06, 0.86, 0.94), (0.14, 0.94, 0.86, 0.94), (0.14, 0.06, 0.86, 0.06)],
        "R": [(0.14, 0.0, 0.14, 1.0), (0.14, 0.94, 0.84, 0.94), (0.84, 0.94, 0.84, 0.52),
              (0.14, 0.52, 0.84, 0.52), (0.48, 0.52, 0.88, 0.0)],
        "S": [(0.88, 0.94, 0.14, 0.94), (0.14, 0.94, 0.14, 0.52), (0.14, 0.52, 0.86, 0.52),
              (0.86, 0.52, 0.86, 0.06), (0.86, 0.06, 0.12, 0.06)],
        "T": [(0.06, 0.94, 0.94, 0.94), (0.50, 0.0, 0.50, 0.94)],
        "U": [(0.14, 0.06, 0.14, 1.0), (0.86, 0.06, 0.86, 1.0), (0.14, 0.06, 0.86, 0.06)],
    }

    total_w = (len(text) - 1) * pitch + char_w
    x_start = cx - total_w * 0.5
    z_bot = cz - char_h * 0.5

    for idx, ch in enumerate(text):
        segs = GLYPHS.get(ch)
        if not segs:
            continue
        gx = x_start + idx * pitch
        for u0, v0, u1, v1 in segs:
            x0, z0 = gx + u0 * char_w, z_bot + v0 * char_h
            x1, z1 = gx + u1 * char_w, z_bot + v1 * char_h
            dx, dz = x1 - x0, z1 - z0
            length = math.hypot(dx, dz) + stroke * 0.6
            if length < 1e-4:
                continue
            ang_y = -math.atan2(dz, dx)
            add_box(bm, (x0 + x1) * 0.5, y_front - depth * 0.5, (z0 + z1) * 0.5,
                    length, depth, stroke, rot_y=ang_y)


# ==============================================================================
# PIEZAS ARQUITECTÓNICAS NEOCLÁSICAS DE LA ANTIGUA ADUANA
# ==============================================================================

def build_wing_pilaster(pc, part_name, x_center, width, y_wall, z_plinth_top, z_cap_top,
                        proj=0.14, evidence="documented"):
    """Pilastra gigante neoclásica (photo-1..4) que sube sin interrupción del zócalo al capitel."""
    bm_oc = pc.get(part_name, "ocre_fachada", "building", evidence)
    bm_bl = pc.get(part_name, "moldura_blanca", "building", evidence)
    bm_rl = pc.get(part_name, "relieve_blanco", "building", evidence)

    x0 = x_center - width * 0.5
    x1 = x_center + width * 0.5
    yf = y_wall - proj

    # Base blanca moldurada apoyada sobre la moldura del zócalo
    add_box_bounds(bm_bl, x0 - 0.06, x1 + 0.06, yf - 0.06, y_wall + 0.02, z_plinth_top, z_plinth_top + 0.13)
    add_box_bounds(bm_bl, x0 - 0.035, x1 + 0.035, yf - 0.035, y_wall + 0.02, z_plinth_top + 0.13, z_plinth_top + 0.25)

    # Fuste ocre vertical limpio entre base y capitel
    z_cap_bot = z_cap_top - 0.56
    add_box_bounds(bm_oc, x0, x1, yf, y_wall + 0.02, z_plinth_top + 0.25, z_cap_bot)

    # Capitel blanco esculpido (collarín + friso tallado con rosetas + ábaco escalonado, photo-3)
    add_box_bounds(bm_bl, x0 - 0.03, x1 + 0.03, yf - 0.03, y_wall + 0.02, z_cap_bot, z_cap_bot + 0.08)
    add_box_bounds(bm_rl, x0 - 0.02, x1 + 0.02, yf - 0.025, y_wall + 0.02, z_cap_bot + 0.08, z_cap_bot + 0.34)
    # 4 relieves tallados en la faja del capitel
    n_tabs = 4 if width < 0.72 else 5
    for k in range(n_tabs):
        tx = x0 + 0.08 + (width - 0.16) * (k / max(1, n_tabs - 1))
        add_box(bm_bl, tx, yf - 0.042, z_cap_bot + 0.21, 0.065, 0.035, 0.17)
    # Ábaco blanco saliente escalonado
    add_box_bounds(bm_bl, x0 - 0.06, x1 + 0.06, yf - 0.07, y_wall + 0.02, z_cap_bot + 0.34, z_cap_bot + 0.45)
    add_box_bounds(bm_bl, x0 - 0.09, x1 + 0.09, yf - 0.11, y_wall + 0.02, z_cap_bot + 0.45, z_cap_top)


def build_keystone_console(bm_rl, cx, y_wall, z_bot, width=0.22, height=0.38, proj=0.10):
    """Clave/ménsula blanca esculpida centrada sobre cada vano de planta baja (photo-3)."""
    add_box_bounds(bm_rl, cx - width * 0.38, cx + width * 0.38, y_wall - proj * 0.65, y_wall + 0.02,
                   z_bot, z_bot + height * 0.58)
    add_box_bounds(bm_rl, cx - width * 0.48, cx + width * 0.48, y_wall - proj * 0.90, y_wall + 0.02,
                   z_bot + height * 0.58, z_bot + height * 0.84)
    add_box_bounds(bm_rl, cx - width * 0.58, cx + width * 0.58, y_wall - proj * 1.12, y_wall + 0.02,
                   z_bot + height * 0.84, z_bot + height)


def build_ground_door_bay(pc, part_name, cx, y_wall, w_open=1.28, z_floor=0.12,
                          z_door_top=3.02, z_transom_top=3.70, is_main_portal=False,
                          evidence="documented"):
    """Vano de puerta en planta baja con derrame real, carpintería oscura, reja metálica,
    montante tripartito con balaustres blancos y clave esculpida (photo-3 y photo-4)."""
    bm_bl = pc.get(part_name, "moldura_blanca", "building", evidence)
    bm_rl = pc.get(part_name, "relieve_blanco", "building", evidence)
    bm_wd = pc.get(part_name, "puerta_verde" if is_main_portal else "madera_oscura", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_osc", "building", evidence)
    bm_ir = pc.get(part_name, "hierro_reja", "building", evidence)

    y_rec = y_wall + 0.20  # derrame real de 20 cm hacia el interior del muro
    hw = w_open * 0.5

    # Fondo acristalado oscuro y hojas de puerta de madera con cuarterones y montantes
    add_box_bounds(bm_gl, cx - hw, cx + hw, y_rec - 0.02, y_rec + 0.04, z_floor, z_door_top)
    # Bastidor perimetral y hojas dobles
    frame = 0.085
    add_box_bounds(bm_wd, cx - hw, cx - hw + frame, y_rec - 0.05, y_rec + 0.02, z_floor, z_door_top)
    add_box_bounds(bm_wd, cx + hw - frame, cx + hw, y_rec - 0.05, y_rec + 0.02, z_floor, z_door_top)
    add_box_bounds(bm_wd, cx - 0.045, cx + 0.045, y_rec - 0.055, y_rec + 0.02, z_floor, z_door_top)
    add_box_bounds(bm_wd, cx - hw, cx + hw, y_rec - 0.05, y_rec + 0.02, z_floor, z_floor + 0.58)
    add_box_bounds(bm_wd, cx - hw, cx + hw, y_rec - 0.05, y_rec + 0.02, z_door_top - 0.10, z_door_top)
    # Retícula interior de cuarterones acristalados (2 subcolumnas por hoja x 4 filas)
    for side in (-1, 1):
        lx = cx + side * (hw * 0.5)
        add_box_bounds(bm_wd, lx - 0.022, lx + 0.022, y_rec - 0.04, y_rec, z_floor + 0.58, z_door_top - 0.10)
    for k in range(1, 5):
        zk = z_floor + 0.58 + (z_door_top - 0.68 - z_floor) * (k / 5.0)
        add_box_bounds(bm_wd, cx - hw + frame, cx + hw - frame, y_rec - 0.04, y_rec, zk - 0.022, zk + 0.022)

    # Reja decorativa de hierro forjado oscuro frente a la puerta (photo-3)
    y_gr = y_wall + 0.06
    n_bars = 7 if is_main_portal else 6
    for i in range(n_bars):
        bx = cx - hw + 0.07 + (w_open - 0.14) * (i / (n_bars - 1))
        add_box(bm_ir, bx, y_gr, (z_floor + z_door_top) * 0.5, 0.024, 0.024, z_door_top - z_floor - 0.04)
    for zh in (z_floor + 0.10, z_floor + 0.72, z_door_top - 0.42, z_door_top - 0.25, z_door_top - 0.08):
        add_box(bm_ir, cx, y_gr, zh, w_open - 0.02, 0.028, 0.030)
    # Friso ornamental en zig-zag superior de la reja
    for i in range(n_bars - 1):
        bx0 = cx - hw + 0.07 + (w_open - 0.14) * ((i + 0.5) / (n_bars - 1))
        sgn = 1 if (i % 2 == 0) else -1
        add_box(bm_ir, bx0, y_gr, z_door_top - 0.25, 0.02, 0.02, 0.30, rot_y=math.radians(28 * sgn))

    if is_main_portal:
        # Marco blanco monumental del portal central + cabeza de león / cartela esculpida + cornisa (photo-3)
        mw = 0.16
        add_box_bounds(bm_bl, cx - hw - mw, cx - hw + 0.01, y_wall - 0.07, y_wall + 0.22, z_floor, z_door_top + 0.12)
        add_box_bounds(bm_bl, cx + hw - 0.01, cx + hw + mw, y_wall - 0.07, y_wall + 0.22, z_floor, z_door_top + 0.12)
        add_box_bounds(bm_bl, cx - hw - mw - 0.04, cx + hw + mw + 0.04, y_wall - 0.09, y_wall + 0.22, z_door_top, z_door_top + 0.16)
        # Escudo / clave de león esculpida centrada sobre el dintel (photo-3!)
        z_em = z_door_top + 0.44
        add_box_bounds(bm_rl, cx - 0.24, cx + 0.24, y_wall - 0.12, y_wall + 0.02, z_door_top + 0.16, z_door_top + 0.72, bevel=0.04)
        add_ring_xz(bm_bl, cx, z_em, y_wall - 0.17, y_wall - 0.10, 0.08, 0.16, segs=12)
        # Cornisa clásica volada del portal central
        add_box_bounds(bm_bl, cx - hw - mw - 0.12, cx + hw + mw + 0.12, y_wall - 0.16, y_wall + 0.02, z_door_top + 0.72, z_door_top + 0.84)
        add_box_bounds(bm_bl, cx - hw - mw - 0.20, cx + hw + mw + 0.20, y_wall - 0.24, y_wall + 0.02, z_door_top + 0.84, z_door_top + 0.96, bevel=0.015)
    else:
        # Dintel blanco sobre la puerta + montante tripartito con 2 balaustres blancos (bays_detail.jpg!)
        add_box_bounds(bm_bl, cx - hw - 0.04, cx + hw + 0.04, y_wall - 0.05, y_wall + 0.20, z_door_top, z_door_top + 0.12)
        z_t0 = z_door_top + 0.12
        z_t1 = z_transom_top
        # Vidrio/celosía clara de fondo del montante tripartito + marco blanco perimetral
        add_box_bounds(bm_gl, cx - hw + 0.06, cx + hw - 0.06, y_rec - 0.02, y_rec + 0.03, z_t0, z_t1)
        add_box_bounds(bm_bl, cx - hw - 0.04, cx - hw + 0.07, y_wall - 0.04, y_wall + 0.18, z_t0, z_t1)
        add_box_bounds(bm_bl, cx + hw - 0.07, cx + hw + 0.04, y_wall - 0.04, y_wall + 0.18, z_t0, z_t1)
        add_box_bounds(bm_bl, cx - hw - 0.06, cx + hw + 0.06, y_wall - 0.06, y_wall + 0.20, z_t1, z_t1 + 0.10)
        # 2 balaustres blancos torneados dividiendo el montante en 3 luces (exacto a bays_detail.jpg!)
        for bx in (cx - w_open * 0.17, cx + w_open * 0.17):
            add_turned_baluster(bm_rl, bx, y_wall + 0.08, z_t0, z_t1, r_max=0.042, segs=6)
        # Clave esculpida blanca sobre el montante
        build_keystone_console(bm_rl, cx, y_wall, z_t1 + 0.04, width=0.22, height=0.38, proj=0.10)


def build_ground_window_bay(pc, part_name, cx, y_wall, w_open=1.22, z_sill=1.10, z_head=3.68,
                            evidence="documented"):
    """Ventana alta vertical de planta baja con reja de hierro forjado, madera oscura y clave blanca."""
    bm_bl = pc.get(part_name, "moldura_blanca", "building", evidence)
    bm_rl = pc.get(part_name, "relieve_blanco", "building", evidence)
    bm_wd = pc.get(part_name, "madera_oscura", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_osc", "building", evidence)
    bm_ir = pc.get(part_name, "hierro_reja", "building", evidence)

    y_rec = y_wall + 0.20
    hw = w_open * 0.5

    # Alféizar y lengüetas laterales de dintel blanco (exacto a bays_detail.jpg!)
    add_box_bounds(bm_bl, cx - hw - 0.06, cx + hw + 0.06, y_wall - 0.07, y_wall + 0.22, z_sill - 0.09, z_sill)
    add_box_bounds(bm_bl, cx - hw - 0.20, cx - hw + 0.02, y_wall - 0.05, y_wall + 0.02, z_head - 0.12, z_head + 0.04)
    add_box_bounds(bm_bl, cx + hw - 0.02, cx + hw + 0.20, y_wall - 0.05, y_wall + 0.02, z_head - 0.12, z_head + 0.04)
    add_box_bounds(bm_bl, cx - hw - 0.04, cx + hw + 0.04, y_wall - 0.05, y_wall + 0.20, z_head, z_head + 0.11)
    # Clave esculpida blanca centrada sobre el dintel
    build_keystone_console(bm_rl, cx, y_wall, z_head + 0.02, width=0.22, height=0.38, proj=0.10)

    # Fondo acristalado oscuro + carpintería de madera oscura de doble hoja
    add_box_bounds(bm_gl, cx - hw, cx + hw, y_rec - 0.02, y_rec + 0.04, z_sill, z_head)
    add_box_bounds(bm_wd, cx - hw, cx - hw + 0.075, y_rec - 0.05, y_rec + 0.02, z_sill, z_head)
    add_box_bounds(bm_wd, cx + hw - 0.075, cx + hw, y_rec - 0.05, y_rec + 0.02, z_sill, z_head)
    add_box_bounds(bm_wd, cx - 0.04, cx + 0.04, y_rec - 0.055, y_rec + 0.02, z_sill, z_head)
    add_box_bounds(bm_wd, cx - hw, cx + hw, y_rec - 0.05, y_rec + 0.02, z_sill, z_sill + 0.08)
    add_box_bounds(bm_wd, cx - hw, cx + hw, y_rec - 0.05, y_rec + 0.02, z_head - 0.08, z_head)
    for side in (-1, 1):
        add_box_bounds(bm_wd, cx + side * hw * 0.5 - 0.02, cx + side * hw * 0.5 + 0.02,
                       y_rec - 0.04, y_rec, z_sill + 0.08, z_head - 0.08)
    for k in range(1, 5):
        zk = z_sill + (z_head - z_sill) * (k / 5.0)
        add_box_bounds(bm_wd, cx - hw + 0.07, cx + hw - 0.07, y_rec - 0.04, y_rec, zk - 0.02, zk + 0.02)

    # Reja de hierro forjado oscuro con friso superior calado (bays_detail.jpg)
    y_gr = y_wall + 0.05
    n_bars = 6
    for i in range(n_bars):
        bx = cx - hw + 0.06 + (w_open - 0.12) * (i / (n_bars - 1))
        add_box(bm_ir, bx, y_gr, (z_sill + z_head) * 0.5, 0.022, 0.022, z_head - z_sill - 0.02)
    for zh in (z_sill + 0.08, z_sill + 0.85, z_head - 0.40, z_head - 0.23, z_head - 0.06):
        add_box(bm_ir, cx, y_gr, zh, w_open - 0.02, 0.026, 0.028)
    for i in range(n_bars - 1):
        bx0 = cx - hw + 0.06 + (w_open - 0.12) * ((i + 0.5) / (n_bars - 1))
        sgn = 1 if (i % 2 == 0) else -1
        add_box(bm_ir, bx0, y_gr, z_head - 0.23, 0.018, 0.018, 0.28, rot_y=math.radians(28 * sgn))


def build_upper_window_bay(pc, part_name, cx, y_wall, w_open=1.22, z_sill=5.02, z_head=8.16,
                           has_balconette=True, has_awning=True, rot_z=0.0, pivot=None,
                           evidence="documented"):
    """Ventana vertical de planta alta con recerco blanco moldurado, balconcillo abalaustrado,
    postigos de madera oscura, vidrio rehundido y guardapolvo metálico oscuro inclinado
    con soportes diagonales (photo-1, photo-2, photo-3)."""
    bm_bl = pc.get(part_name, "moldura_blanca", "building", evidence)
    bm_rl = pc.get(part_name, "relieve_blanco", "building", evidence)
    bm_wd = pc.get(part_name, "madera_oscura", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_osc", "building", evidence)
    bm_aw = pc.get(part_name, "guardapolvo", "building", evidence)
    bm_ir = pc.get(part_name, "hierro_reja", "building", evidence)

    if pivot is None:
        pivot = (cx, y_wall)
    cs, sn = math.cos(rot_z), math.sin(rot_z)
    px, py = pivot

    def place_box(bm, u, v_out, zc, su, sv, sz, tilt_x=0.0):
        lx, ly = u, -v_out
        wx = px + (cx - px + lx) * cs - (y_wall - py + ly) * sn
        wy = py + (cx - px + lx) * sn + (y_wall - py + ly) * cs
        add_box(bm, wx, wy, zc, su, sv, sz, rot_z=rot_z, rot_x=tilt_x)

    def place_baluster(bm, u, v_out, zb, zt):
        lx, ly = u, -v_out
        wx = px + (cx - px + lx) * cs - (y_wall - py + ly) * sn
        wy = py + (cx - px + lx) * sn + (y_wall - py + ly) * cs
        add_turned_baluster(bm, wx, wy, zb, zt, r_max=0.042, segs=6)

    hw = w_open * 0.5
    h = z_head - z_sill
    zc = (z_sill + z_head) * 0.5
    mw = 0.14

    # Alféizar corrido blanco + recerco blanco moldurado en jambas y dintel (bays_detail.jpg)
    place_box(bm_bl, 0.0, 0.05, z_sill - 0.06, w_open + mw * 2.5, 0.28, 0.12)
    place_box(bm_bl, -(hw + mw * 0.5), 0.03, zc + 0.06, mw, 0.24, h + 0.14)
    place_box(bm_bl, +(hw + mw * 0.5), 0.03, zc + 0.06, mw, 0.24, h + 0.14)
    place_box(bm_bl, 0.0, 0.03, z_head + 0.075, w_open + mw * 2.0, 0.24, 0.15)
    # Filete exterior del recerco blanco (doble escalón neoclásico)
    place_box(bm_bl, -(hw + mw + 0.025), 0.05, zc + 0.08, 0.05, 0.07, h + 0.20)
    place_box(bm_bl, +(hw + mw + 0.025), 0.05, zc + 0.08, 0.05, 0.07, h + 0.20)
    place_box(bm_bl, 0.0, 0.05, z_head + 0.165, w_open + mw * 2.0 + 0.10, 0.07, 0.055)

    # Fondo acristalado oscuro rehundido + carpintería y postigos de madera oscura
    v_rec = -0.20
    place_box(bm_gl, 0.0, v_rec - 0.01, zc, w_open, 0.05, h)
    place_box(bm_wd, -(hw - 0.04), v_rec + 0.02, zc, 0.08, 0.07, h)
    place_box(bm_wd, +(hw - 0.04), v_rec + 0.02, zc, 0.08, 0.07, h)
    place_box(bm_wd, 0.0, v_rec + 0.025, zc, 0.07, 0.07, h)
    place_box(bm_wd, 0.0, v_rec + 0.02, z_head - 0.05, w_open, 0.07, 0.10)
    place_box(bm_wd, 0.0, v_rec + 0.02, z_sill + 0.05, w_open, 0.07, 0.10)
    # Postigos interiores entreabiertos de madera en las jambas del vano (visible en photo-3)
    place_box(bm_wd, -(hw - 0.09), v_rec + 0.08, zc + 0.25, 0.05, 0.14, h - 0.72)
    place_box(bm_wd, +(hw - 0.09), v_rec + 0.08, zc + 0.25, 0.05, 0.14, h - 0.72)
    # Travesaños horizontales de carpintería
    for frac in (0.34, 0.62, 0.84):
        place_box(bm_wd, 0.0, v_rec + 0.02, z_sill + h * frac, w_open - 0.14, 0.055, 0.045)

    # Balconcillo blanco abalaustrado encajado en la base del vano (photo-3!)
    if has_balconette:
        z_b0 = z_sill
        z_b1 = z_sill + 0.78
        place_box(bm_bl, 0.0, -0.02, z_b0 + 0.05, w_open + 0.02, 0.16, 0.10)
        place_box(bm_bl, 0.0, 0.00, z_b1 - 0.055, w_open + 0.06, 0.19, 0.11)
        n_bal = 7
        for i in range(n_bal):
            u = -(hw - 0.11) + (w_open - 0.22) * (i / (n_bal - 1))
            place_baluster(bm_rl, u, -0.02, z_b0 + 0.10, z_b1 - 0.11)

    # Guardapolvo metálico oscuro inclinado con faldón frontal y soportes diagonales (photo-1..3!)
    if has_awning:
        awn_w = w_open + 0.20
        awn_len = 0.86
        tilt = math.radians(27.0)  # rot_x positivo inclina el borde exterior (-Y) hacia abajo
        # Plano principal inclinado del guardapolvo (corrugated PBR)
        z_attach = z_head - 0.10
        v_mid = 0.04 + awn_len * 0.48 * math.cos(tilt)
        z_mid = z_attach - awn_len * 0.48 * math.sin(tilt)
        place_box(bm_aw, 0.0, v_mid, z_mid, awn_w, awn_len, 0.042, tilt_x=tilt)
        # Costillas/ondulaciones discretas en relieve sobre la lámina inclinada
        for k in range(5):
            uk = -awn_w * 0.42 + (awn_w * 0.84) * (k / 4.0)
            place_box(bm_aw, uk, v_mid, z_mid + 0.020, 0.032, awn_len * 0.96, 0.024, tilt_x=tilt)
        # Faldón vertical frontal del guardapolvo + remate curvo lateral
        v_tip = 0.04 + awn_len * 0.96 * math.cos(tilt)
        z_tip = z_attach - awn_len * 0.96 * math.sin(tilt)
        place_box(bm_aw, 0.0, v_tip, z_tip - 0.075, awn_w, 0.032, 0.15)
        # Faldones triangulares laterales (cortinas rígidas de extremo) y escuadras diagonales
        for side in (-1, 1):
            u_s = side * (awn_w * 0.475)
            # Riostra diagonal de hierro desde la jamba hasta la punta del guardapolvo
            place_box(bm_ir, u_s, 0.04 + v_tip * 0.48, z_tip - 0.22,
                      0.032, 0.78, 0.032, tilt_x=math.radians(-30.0))
            # Placa de anclaje vertical a la jamba
            place_box(bm_ir, u_s, 0.04, z_attach - 0.34, 0.045, 0.05, 0.68)


def build_portico_column(pc, cx, cy, z_base=0.12, z_architrave=8.88):
    """Construye una de las 4 columnas gigantes monumentales del pórtico central (photo-3!):
    - Plinto cuadrado ocre + moldura blanca superior (0.12 .. 1.02)
    - Basa ática torneada blanca (1.02 .. 1.44)
    - Tercio inferior BLANCO con 20 estrías verticales reales (1.44 .. 3.84)
    - Fuste superior OCRE AMARILLO liso con éntasis clásico (3.84 .. 8.30)
    - Capitel clásico blanco esculpido con collarín, equino labrado y ábaco (8.30 .. 8.88)
    """
    p_col = "Pórtico central — columnas monumentales"
    bm_pl = pc.get(p_col, "ocre_zocalo", "building", "documented")
    bm_oc = pc.get(p_col, "ocre_fachada", "building", "documented")
    bm_bl = pc.get(p_col, "moldura_blanca", "building", "documented")
    bm_rl = pc.get(p_col, "relieve_blanco", "building", "documented")

    # 1. Plinto cuadrado ocre anclado desde Z = 0.00 hasta Z = 0.96 + moldura blanca
    add_box_bounds(bm_pl, cx - 0.52, cx + 0.52, cy - 0.52, cy + 0.52, 0.00, 0.94, bevel=0.01)
    add_box_bounds(bm_bl, cx - 0.54, cx + 0.54, cy - 0.54, cy + 0.54, 0.94, 1.03)

    # 2. Basa ática clásica blanca torneada (1.03 .. 1.44)
    attic = [
        (0.515, 1.03),
        (0.525, 1.09),
        (0.495, 1.15),
        (0.422, 1.22),
        (0.422, 1.29),
        (0.470, 1.35),
        (0.450, 1.40),
        (0.375, 1.44),
    ]
    add_lathe(bm_bl, cx, cy, attic, segs=18, smooth=True, flat_steps={0, 6})

    # 3. Tercio inferior BLANCO acanalado (18 estrías profundas reales, 1.44 .. 3.84 — photo-3!)
    add_fluted_drum(bm_bl, cx, cy, 1.44, 3.84, r_out=0.375, r_in=0.338, n_flutes=18)

    # 4. Fuste superior OCRE AMARILLO liso con éntasis clásico (3.84 .. 8.30)
    shaft_prof = [
        (0.368, 3.84),
        (0.364, 4.90),
        (0.354, 6.10),
        (0.340, 7.30),
        (0.326, 8.22),
        (0.334, 8.30),
    ]
    add_lathe(bm_oc, cx, cy, shaft_prof, segs=20, smooth=True)

    # 5. Capitel blanco clásico esculpido (collarín + equino foliado/acanalado + ábaco, 8.30 .. 8.88)
    cap_prof = [
        (0.335, 8.30),
        (0.365, 8.35),
        (0.335, 8.40),
        (0.352, 8.55),
        (0.420, 8.65),
        (0.475, 8.74),
    ]
    add_lathe(bm_rl, cx, cy, cap_prof, segs=18, smooth=True, flat_steps={0, 2})
    # 12 pétalos/lengüetas clásicas alrededor del cuello y equino del capitel
    for i in range(12):
        a = 2.0 * math.pi * i / 12.0
        px = cx + 0.372 * math.cos(a)
        py = cy + 0.372 * math.sin(a)
        add_box(bm_bl, px, py, 8.53, 0.062, 0.055, 0.22, rot_z=a)
    # Ábaco cuadrado blanco escalonado
    add_box_bounds(bm_bl, cx - 0.47, cx + 0.47, cy - 0.47, cy + 0.47, 8.72, 8.80)
    add_box_bounds(bm_bl, cx - 0.51, cx + 0.51, cy - 0.51, cy + 0.51, 8.80, z_architrave)


def build_single_story_bay(pc, part_name, cx, y_wall, bay_w, kind="window",
                           z_floor=0.12, z_cornice=5.10, evidence="documented"):
    """Vano de las alas bajas laterales (dome_detail.jpg y right_end_detail.jpg):
    - kind='window': ventana rectangular con reja + recerco blanco + montante calado de 2 filas.
    - kind='arch_door': puerta vertical con marco blanco en arco de medio punto y luneto radial.
    """
    bm_bl = pc.get(part_name, "moldura_blanca", "building", evidence)
    bm_wd = pc.get(part_name, "madera_oscura", "building", evidence)
    bm_gl = pc.get(part_name, "vidrio_osc", "building", evidence)
    bm_ir = pc.get(part_name, "hierro_reja", "building", evidence)

    y_rec = y_wall + 0.16

    if kind == "window":
        w = min(bay_w - 0.44, 1.32)
        hw = w * 0.5
        z0, z1 = 1.48, 3.22
        z_t0, z_t1 = 3.30, 3.84
        # Marco blanco ancho perimetral (exacto a right_end_detail.jpg y dome_detail.jpg!)
        mw = 0.15
        add_box_bounds(bm_bl, cx - hw - mw, cx - hw, y_wall - 0.05, y_wall + 0.18, z0 - 0.10, z_t1 + 0.14)
        add_box_bounds(bm_bl, cx + hw, cx + hw + mw, y_wall - 0.05, y_wall + 0.18, z0 - 0.10, z_t1 + 0.14)
        add_box_bounds(bm_bl, cx - hw - mw, cx + hw + mw, y_wall - 0.05, y_wall + 0.18, z0 - 0.12, z0)
        add_box_bounds(bm_bl, cx - hw - mw, cx + hw + mw, y_wall - 0.05, y_wall + 0.18, z1, z_t0)
        add_box_bounds(bm_bl, cx - hw - mw, cx + hw + mw, y_wall - 0.05, y_wall + 0.18, z_t1, z_t1 + 0.14)
        # Ventana oscura con reja
        add_box_bounds(bm_gl, cx - hw, cx + hw, y_rec - 0.02, y_rec + 0.04, z0, z1)
        for i in range(6):
            bx = cx - hw + 0.08 + (w - 0.16) * (i / 5.0)
            add_box(bm_ir, bx, y_wall + 0.04, (z0 + z1) * 0.5, 0.022, 0.022, z1 - z0)
        for zh in (z0 + 0.35, (z0 + z1) * 0.5, z1 - 0.35):
            add_box(bm_ir, cx, y_wall + 0.04, zh, w, 0.024, 0.024)
        # Montante calado superior de 2 filas x 6 huecos (right_end_detail.jpg!)
        add_box_bounds(bm_gl, cx - hw, cx + hw, y_rec - 0.02, y_rec + 0.04, z_t0, z_t1)
        add_box_bounds(bm_bl, cx - hw, cx + hw, y_wall + 0.02, y_wall + 0.12, (z_t0 + z_t1) * 0.5 - 0.03, (z_t0 + z_t1) * 0.5 + 0.03)
        for c in range(1, 6):
            ux = cx - hw + w * (c / 6.0)
            add_box_bounds(bm_bl, ux - 0.025, ux + 0.025, y_wall + 0.02, y_wall + 0.12, z_t0, z_t1)
    else:
        # Puerta alta con marco blanco de arco de medio punto (dome_detail.jpg!)
        w = min(bay_w - 0.56, 1.04)
        hw = w * 0.5
        z_sp = 3.22
        mw = 0.13
        # Jambas blancas y arco de medio punto
        add_box_bounds(bm_bl, cx - hw - mw, cx - hw, y_wall - 0.05, y_wall + 0.18, z_floor, z_sp)
        add_box_bounds(bm_bl, cx + hw, cx + hw + mw, y_wall - 0.05, y_wall + 0.18, z_floor, z_sp)
        add_arch_band_xz(bm_bl, cx, z_sp, y_wall - 0.05, y_wall + 0.18, hw, hw + mw, segs=12)
        add_box_bounds(bm_bl, cx - hw - 0.02, cx + hw + 0.02, y_wall - 0.03, y_wall + 0.16, z_sp - 0.06, z_sp + 0.04)
        # Fondo oscuro semicircular y puerta oscura
        add_box_bounds(bm_gl, cx - hw, cx + hw, y_rec - 0.02, y_rec + 0.04, z_floor, z_sp)
        pts_lun = [(hw * math.cos(math.pi * i / 12.0), hw * math.sin(math.pi * i / 12.0)) for i in range(13)]
        add_prism_xz(bm_gl, pts_lun, y_rec - 0.02, y_rec + 0.04, cx=cx, cz=z_sp)
        # Hojas oscuras de puerta + 3 radios blancos del luneto
        add_box_bounds(bm_wd, cx - hw + 0.04, cx - 0.03, y_rec - 0.04, y_rec, z_floor, z_sp - 0.06)
        add_box_bounds(bm_wd, cx + 0.03, cx + hw - 0.04, y_rec - 0.04, y_rec, z_floor, z_sp - 0.06)
        for ang_deg in (45, 90, 135):
            a = math.radians(ang_deg)
            rx = cx + hw * 0.5 * math.cos(a)
            rz = z_sp + hw * 0.5 * math.sin(a)
            add_box(bm_bl, rx, y_wall + 0.06, rz, hw * 0.92, 0.05, 0.036, rot_y=-(a))


# ==============================================================================
# PABELLÓN ESQUINERO CUPULADO (photo-2 / dome_detail.jpg)
# ==============================================================================

def build_corner_domed_pavilion(pc, cx, cy, y_front, z_eave=5.10, z_parapet=5.82):
    """Pabellón esquinero octogonal/ochavado en el extremo oriental (+X) con:
    - Cuerpo bajo ochavado con pilastras blancas pareadas, arcos y parapeto moldurado.
    - Tambor octogonal con vanos arqueados rehundidos y cornisas blancas.
    - Cúpula clásica amarilla ocre de 8 gajos con 8 nervaduras blancas salientes (photo-2!).
    - Linterna octogonal con óculos circulares blancos en las 8 caras + cupulín blanco y remate.
    """
    p_pav = "Pabellón esquinero — cuerpo y pilastras"
    p_drum = "Pabellón esquinero — tambor con arcos"
    p_dome = "Pabellón esquinero — cúpula nervada y linterna"

    bm_poc = pc.get(p_pav, "ocre_fachada", "building", "documented")
    bm_pzo = pc.get(p_pav, "ocre_zocalo", "building", "documented")
    bm_pbl = pc.get(p_pav, "moldura_blanca", "building", "documented")
    bm_pgl = pc.get(p_pav, "vidrio_osc", "building", "documented")
    bm_pir = pc.get(p_pav, "hierro_reja", "building", "documented")
    bm_ptc = pc.get(p_pav, "cubierta_techo", "building", "inferred")

    bm_doc = pc.get(p_drum, "ocre_fachada", "building", "documented")
    bm_dbl = pc.get(p_drum, "moldura_blanca", "building", "documented")
    bm_dgl = pc.get(p_drum, "vidrio_osc", "building", "documented")

    bm_coc = pc.get(p_dome, "ocre_fachada", "building", "documented")
    bm_cbl = pc.get(p_dome, "moldura_blanca", "building", "documented")
    bm_crl = pc.get(p_dome, "relieve_blanco", "building", "documented")
    bm_cgl = pc.get(p_dome, "vidrio_osc", "building", "documented")

    # 1. Planta octogonal/ochavada del pabellón bajo (extiende de cx-2.40 a cx+2.40, frente en y_front-0.16)
    half = 2.48
    ch = 0.92  # chaflán clásico de esquina
    y0 = y_front - 0.16
    y1 = y0 + half * 2.0
    x0 = cx - half
    x1 = cx + half
    pts_base = [
        (x0, y0),
        (x1 - ch, y0),
        (x1, y0 + ch),
        (x1, y1 - ch),
        (x1 - ch, y1),
        (x0, y1),
    ]
    # Zócalo y cuerpo principal del pabellón
    pts_zoc = [
        (x0 - 0.04, y0 - 0.05),
        (x1 - ch + 0.02, y0 - 0.05),
        (x1 + 0.05, y0 + ch - 0.02),
        (x1 + 0.05, y1 - ch + 0.02),
        (x1 - ch + 0.02, y1 + 0.05),
        (x0 - 0.04, y1 + 0.05),
    ]
    add_prism_xy(bm_pzo, pts_zoc, 0.00, 0.78)
    add_prism_xy(bm_pbl, pts_zoc, 0.78, 0.88)
    add_prism_xy(bm_poc, pts_base, 0.88, z_eave)

    # Entablamento y cornisa blanca envolvente del pabellón
    pts_cor = [
        (x0 - 0.12, y0 - 0.16),
        (x1 - ch + 0.06, y0 - 0.16),
        (x1 + 0.16, y0 + ch - 0.06),
        (x1 + 0.16, y1 - ch + 0.06),
        (x1 - ch + 0.06, y1 + 0.16),
        (x0 - 0.12, y1 + 0.16),
    ]
    add_prism_xy(bm_pbl, pts_zoc, z_eave - 0.42, z_eave - 0.30)
    add_prism_xy(bm_poc, pts_base, z_eave - 0.30, z_eave)
    add_prism_xy(bm_pbl, pts_cor, z_eave, z_eave + 0.24)
    # Parapeto del pabellón + cubierta plana
    add_prism_xy(bm_poc, pts_base, z_eave + 0.24, z_parapet)
    add_prism_xy(bm_pbl, pts_zoc, z_parapet, z_parapet + 0.10)
    add_prism_xy(bm_ptc, pts_base, z_parapet - 0.12, z_parapet - 0.04)

    # Pilastras blancas pareadas y vanos arqueados en frente (-Y), chaflán (45°) y flanco (+X)
    # Cara frontal (-Y): centrada en cx - 0.35
    def add_pavilion_arch_face(fx, fy, rot_z, face_w=1.40):
        cs, sn = math.cos(rot_z), math.sin(rot_z)
        def pb(bm, u, v_out, zc, su, sv, sz):
            lx, ly = u, -v_out
            add_box(bm, fx + lx * cs - ly * sn, fy + lx * sn + ly * cs, zc, su, sv, sz, rot_z=rot_z)
        # Par de pilastras flanqueando el arco
        for side in (-1, 1):
            u_p = side * (face_w * 0.5 + 0.24)
            pb(bm_pbl, u_p, 0.06, 2.75, 0.28, 0.14, 3.65)
            pb(bm_pbl, u_p, 0.08, 1.02, 0.34, 0.18, 0.24)
            pb(bm_pbl, u_p, 0.09, 4.62, 0.36, 0.20, 0.22)
        # Arco clásico y vano oscuro con reja
        r_a = face_w * 0.42
        z_sp = 3.25
        pb(bm_pgl, 0.0, 0.01, (0.95 + z_sp) * 0.5, r_a * 2.0, 0.08, z_sp - 0.95)
        pts_lun = [(r_a * math.cos(math.pi * i / 10.0), r_a * math.sin(math.pi * i / 10.0)) for i in range(11)]
        add_prism_xz(bm_pgl, pts_lun, fy - 0.04, fy + 0.04, cx=fx, cz=z_sp, rot_z=rot_z, pivot=(fx, fy))
        add_arch_band_xz(bm_pbl, fx, z_sp, fy - 0.09, fy + 0.03, r_a, r_a + 0.14, segs=10, rot_z=rot_z, pivot=(fx, fy))
        pb(bm_pbl, -(r_a + 0.07), 0.04, (0.95 + z_sp) * 0.5, 0.14, 0.12, z_sp - 0.95)
        pb(bm_pbl, +(r_a + 0.07), 0.04, (0.95 + z_sp) * 0.5, 0.14, 0.12, z_sp - 0.95)
        for i in range(5):
            u_b = -r_a + 0.10 + (r_a * 2.0 - 0.20) * (i / 4.0)
            pb(bm_pir, u_b, 0.05, (0.98 + z_sp) * 0.5, 0.022, 0.022, z_sp - 1.00)

    add_pavilion_arch_face(cx - 0.38, y0, 0.0, face_w=1.35)
    add_pavilion_arch_face(x1, cy, math.pi * 0.5, face_w=1.35)
    # Pilastras en el chaflán 45°
    ch_mx, ch_my = x1 - ch * 0.5, y0 + ch * 0.5
    add_box(bm_pbl, ch_mx + 0.05, ch_my - 0.05, 2.85, 0.95, 0.12, 3.80, rot_z=math.pi * 0.25)
    add_box(bm_poc, ch_mx + 0.06, ch_my - 0.06, 2.85, 0.62, 0.14, 3.30, rot_z=math.pi * 0.25)

    # 2. TAMBOR OCTOGONAL CON VANOS ARQUEADOS (Z = 5.82 .. 7.82)
    dcx, dcy = cx, cy
    z_d0 = z_parapet
    z_d1 = 7.82
    r_drum = 2.34
    phase_oct = math.pi / 8.0  # caras planas alineadas con los 4 ejes cardinales + 4 diagonales!

    # Base moldurada y tambor octogonal principal
    add_cyl(bm_dbl, dcx, dcy, z_d0, z_d0 + 0.22, r_drum + 0.10, r_drum + 0.06, segs=8, smooth=False, phase=phase_oct)
    add_cyl(bm_doc, dcx, dcy, z_d0 + 0.22, z_d1 - 0.22, r_drum, r_drum, segs=8, smooth=False, phase=phase_oct)
    # Cornisa blanca octogonal del tambor
    add_cyl(bm_dbl, dcx, dcy, z_d1 - 0.22, z_d1 - 0.10, r_drum + 0.06, r_drum + 0.08, segs=8, smooth=False, phase=phase_oct)
    add_cyl(bm_dbl, dcx, dcy, z_d1 - 0.10, z_d1 + 0.06, r_drum + 0.14, r_drum + 0.16, segs=8, smooth=False, phase=phase_oct)

    # 8 vanos arqueados con recerco blanco + pilastrillas esquineras en todas las caras del tambor
    apothem_drum = r_drum * math.cos(math.pi / 8.0)
    for k in range(8):
        ang = k * (math.pi / 4.0)  # normal exterior de la cara k
        rot_face = ang + math.pi * 0.5  # alinea local -Y con (cos(ang), sin(ang))
        fx = dcx + apothem_drum * math.cos(ang)
        fy = dcy + apothem_drum * math.sin(ang)
        cs, sn = math.cos(rot_face), math.sin(rot_face)

        def dp(bm, u, v_out, zc, su, sv, sz):
            lx, ly = u, -v_out
            add_box(bm, fx + lx * cs - ly * sn, fy + lx * sn + ly * cs, zc, su, sv, sz, rot_z=rot_face)

        # Vano arqueado oscuro con marco blanco en la faceta del tambor
        z_a0 = z_d0 + 0.42
        z_sp = z_d0 + 1.15
        r_op = 0.40
        dp(bm_dgl, 0.0, 0.02, (z_a0 + z_sp) * 0.5, r_op * 2.0, 0.06, z_sp - z_a0)
        pts_l = [(r_op * math.cos(math.pi * i / 8.0), r_op * math.sin(math.pi * i / 8.0)) for i in range(9)]
        add_prism_xz(bm_dgl, pts_l, fy - 0.04, fy + 0.04, cx=fx, cz=z_sp, rot_z=rot_face, pivot=(fx, fy))
        add_arch_band_xz(bm_dbl, fx, z_sp, fy - 0.08, fy + 0.02, r_op, r_op + 0.11, segs=8, rot_z=rot_face, pivot=(fx, fy))
        dp(bm_dbl, -(r_op + 0.055), 0.04, (z_a0 + z_sp) * 0.5, 0.11, 0.09, z_sp - z_a0)
        dp(bm_dbl, +(r_op + 0.055), 0.04, (z_a0 + z_sp) * 0.5, 0.11, 0.09, z_sp - z_a0)
        dp(bm_dbl, 0.0, 0.05, z_a0 - 0.045, r_op * 2.0 + 0.28, 0.11, 0.09)

        # Pilastrilla blanca en cada arista octogonal del tambor
        ang_c = phase_oct + k * (math.pi / 4.0)
        ex = dcx + (r_drum + 0.02) * math.cos(ang_c)
        ey = dcy + (r_drum + 0.02) * math.sin(ang_c)
        add_box(bm_dbl, ex, ey, (z_d0 + z_d1) * 0.5, 0.15, 0.15, z_d1 - z_d0 - 0.18, rot_z=ang_c)

    # 3. CÚPULA CLÁSICA AMARILLA OCRE DE 8 GAJOS CON 8 NERVADURAS BLANCAS (Z = 7.88 .. 10.62, dome_detail.jpg!)
    z_c0 = z_d1 + 0.06
    z_c1 = 10.62
    r_c0 = 2.22
    r_c1 = 0.94
    n_rings = 10
    dome_prof = []
    for i in range(n_rings + 1):
        t = i / n_rings
        theta = t * (math.pi * 0.48)
        r = r_c1 + (r_c0 - r_c1) * math.cos(theta)
        z = z_c0 + (z_c1 - z_c0) * math.sin(theta)
        dome_prof.append((r, z))
    # Cúpula lisa clásica (24 segmentos para curvatura impecable)
    add_lathe(bm_coc, dcx, dcy, dome_prof, segs=24, smooth=True, phase=phase_oct)
    # Anillo moldurado blanco en base y collar superior de la cúpula
    add_cyl(bm_cbl, dcx, dcy, z_c0 - 0.02, z_c0 + 0.12, r_c0 + 0.08, r_c0 + 0.04, segs=24, smooth=True)
    add_cyl(bm_cbl, dcx, dcy, z_c1 - 0.10, z_c1 + 0.08, r_c1 + 0.12, r_c1 + 0.10, segs=8, smooth=False, phase=phase_oct)

    # 8 NERVADURAS BLANCAS SALIENTES siguiendo el meridiano de la cúpula (exacto a dome_detail.jpg!)
    for k in range(8):
        ang = phase_oct + k * (math.pi / 4.0)
        ca, sa = math.cos(ang), math.sin(ang)
        for i in range(n_rings):
            r0, z0 = dome_prof[i]
            r1, z1 = dome_prof[i + 1]
            rm = (r0 + r1) * 0.5 + 0.045
            zm = (z0 + z1) * 0.5
            dr = r1 - r0
            dz = z1 - z0
            seg_len = math.hypot(dr, dz) + 0.05
            # Inclinación tangente al meridiano (rot_y local alrededor de tangente -> usar rot_x tras rot_z)
            # Con rot_z = ang + pi/2, local -Y apunta hacia afuera (ca, sa) y local +Z apunta arriba
            # Inclinar eje Z hacia afuera/adentro: slope_ang = atan2(-dr, dz)
            slope_ang = math.atan2(-dr, dz)
            add_box(bm_cbl, dcx + rm * ca, dcy + rm * sa, zm,
                    0.135, 0.11, seg_len, rot_z=ang + math.pi * 0.5, rot_x=-slope_ang)

    # 4. LINTERNA OCTOGONAL CON ÓCULOS CIRCULARES BLANCOS + CUPULÍN BLANCO (Z = 10.62 .. 12.76, dome_detail.jpg!)
    z_l0 = z_c1 + 0.06
    z_l1 = 11.86
    r_lan = 0.94
    add_cyl(bm_coc, dcx, dcy, z_l0, z_l1, r_lan, r_lan, segs=8, smooth=False, phase=phase_oct)
    # Cornisa blanca superior de la linterna
    add_cyl(bm_cbl, dcx, dcy, z_l1 - 0.06, z_l1 + 0.08, r_lan + 0.12, r_lan + 0.14, segs=8, smooth=False, phase=phase_oct)

    # Pilastrillas de arista y 8 óculos circulares blancos (exacto a dome_detail.jpg!)
    apothem_lan = r_lan * math.cos(math.pi / 8.0)
    z_oc = (z_l0 + z_l1) * 0.5
    for k in range(8):
        ang = k * (math.pi / 4.0)
        rot_face = ang + math.pi * 0.5
        fx = dcx + apothem_lan * math.cos(ang)
        fy = dcy + apothem_lan * math.sin(ang)
        # Fondo circular oscuro + anillo blanco del óculo
        pts_d = [(0.21 * math.cos(2.0 * math.pi * i / 12), 0.21 * math.sin(2.0 * math.pi * i / 12)) for i in range(12)]
        add_prism_xz(bm_cgl, pts_d, fy - 0.03, fy + 0.03, cx=fx, cz=z_oc, rot_z=rot_face, pivot=(fx, fy))
        add_ring_xz(bm_crl, fx, z_oc, fy - 0.065, fy + 0.02, 0.20, 0.28, segs=12, rot_z=rot_face, pivot=(fx, fy))
        # Pilastrilla blanca en cada esquina de la linterna
        ang_c = phase_oct + k * (math.pi / 4.0)
        add_box(bm_cbl, dcx + (r_lan + 0.02) * math.cos(ang_c), dcy + (r_lan + 0.02) * math.sin(ang_c),
                z_oc, 0.10, 0.10, z_l1 - z_l0, rot_z=ang_c)

    # Cupulín piramidal octogonal blanco + remate/pináculo clásico (Z = 11.94 .. 12.76)
    cap_prof = [
        (r_lan + 0.08, z_l1 + 0.08),
        (r_lan * 0.72, z_l1 + 0.30),
        (r_lan * 0.36, z_l1 + 0.52),
        (0.08,         z_l1 + 0.64),
        (0.00,         z_l1 + 0.68),
    ]
    add_lathe(bm_cbl, dcx, dcy, cap_prof, segs=8, smooth=False, phase=phase_oct)
    # Finial clásico torneado en la cúspide
    finial_prof = [
        (0.11, z_l1 + 0.62),
        (0.06, z_l1 + 0.70),
        (0.10, z_l1 + 0.77),
        (0.07, z_l1 + 0.83),
        (0.00, z_l1 + 0.90),
    ]
    add_lathe(bm_crl, dcx, dcy, finial_prof, segs=10, smooth=True)


# ==============================================================================
# CONSTRUCCIÓN COMPLETA DE LA ANTIGUA ADUANA
# ==============================================================================

def build_antigua_aduana():
    pc = PartCollector()

    # Sistema global centrado cerca de X = 0 para órbita equilibrada:
    # - Ala baja izquierda (arranque 1 vano):  X = -27.80 .. -24.80
    # - Cuerpo principal 2 plantas (39.6 m):   X = -24.80 .. +14.80 (pórtico centrado en X_P = -5.00)
    # - Ala baja derecha (galería 5 vanos):    X = +14.80 .. +23.60
    # - Pabellón esquinero cupulado (+X):      X = +23.60 .. +28.48 (centro X_DOME = +26.00)
    X_P = -5.00
    X_MAIN_L = X_P - 19.80   # -24.80
    X_MAIN_R = X_P + 19.80   # +14.80

    Y_FRONT = -6.00          # plano principal de fachada (-Y en Blender -> +Z en glTF)
    Y_RISALIT = -6.18        # ligero resalto de los 2 cuerpos extremos (Bays L6 y R6)
    Y_PORTICO_WALL = -5.85   # muro retranqueado del pórtico central
    Y_COL = -7.55            # eje de las 4 columnas monumentales del pórtico
    Y_BACK = +6.00           # plano trasero del cuerpo principal (profundidad 12.0 m)

    Z_SIDEWALK = 0.12
    Z_PLINTH_TOP = 0.88      # coronación de la moldura blanca del zócalo
    Z_BELT_BOT = 4.24        # base de la imposta blanca entre pisos
    Z_BELT_TOP = 4.54        # tope de la imposta blanca entre pisos
    Z_CAP_TOP = 8.88         # tope de capiteles y arranque del arquitrabe
    Z_ENT_ARCH = 9.10        # tope del arquitrabe blanco
    Z_ENT_FRIEZE = 9.68      # tope del friso ocre con medallones
    Z_CORNICE_TOP = 10.18    # tope de la cornisa denticulada blanca
    Z_PARAPET_TOP = 10.94    # coronación del parapeto corrido de las alas (oculta cubierta baja)

    # Definición exacta de los 12 vanos de las alas (6 izquierda + 6 derecha) y sus pilastras:
    # Cada tupla: (x_center, bay_w, ground_kind, is_risalit)
    wing_bays = [
        # Ala izquierda (L6 extremo .. L1 junto al pórtico)
        (X_P - 17.90, 1.32, "window", True),   # L6 (pabellón extremo)
        (X_P - 15.075, 1.26, "door", False),   # L5
        (X_P - 12.725, 1.22, "window", False), # L4
        (X_P - 10.375, 1.26, "door", False),   # L3
        (X_P - 8.025, 1.22, "window", False),  # L2
        (X_P - 5.675, 1.26, "door", False),    # L1
        # Ala derecha (R1 junto al pórtico .. R6 extremo)
        (X_P + 5.675, 1.26, "door", False),    # R1
        (X_P + 8.025, 1.22, "window", False),  # R2
        (X_P + 10.375, 1.26, "door", False),   # R3
        (X_P + 12.725, 1.22, "window", False), # R4
        (X_P + 15.075, 1.26, "door", False),   # R5
        (X_P + 17.90, 1.32, "window", True),   # R6 (pabellón extremo)
    ]

    # Pilastras gigantes (x_center, width, y_wall) — CERO cruces con ningún vano ni recerco!
    wing_pilasters = [
        # Ala izquierda
        (X_P - 19.35, 0.90, Y_RISALIT),  # esquina exterior L6
        (X_P - 16.55, 0.68, Y_RISALIT),  # borde interior L6
        (X_P - 13.90, 0.56, Y_FRONT),    # entre L5 y L4
        (X_P - 11.55, 0.56, Y_FRONT),    # entre L4 y L3
        (X_P - 9.20,  0.56, Y_FRONT),    # entre L3 y L2
        (X_P - 6.85,  0.56, Y_FRONT),    # entre L2 y L1
        (X_P - 4.70,  0.34, Y_FRONT),    # media pilastra junto al pórtico izq
        # Ala derecha
        (X_P + 4.70,  0.34, Y_FRONT),    # media pilastra junto al pórtico der
        (X_P + 6.85,  0.56, Y_FRONT),    # entre R1 y R2
        (X_P + 9.20,  0.56, Y_FRONT),    # entre R2 y R3
        (X_P + 11.55, 0.56, Y_FRONT),    # entre R3 y R4
        (X_P + 13.90, 0.56, Y_FRONT),    # entre R4 y R5
        (X_P + 16.55, 0.68, Y_RISALIT),  # borde interior R6
        (X_P + 19.35, 0.90, Y_RISALIT),  # esquina exterior R6
    ]

    # Aserción estricta: ninguna pilastra puede tocar ni cruzar ningún recerco de ventana o puerta
    for px, pw, _ in wing_pilasters:
        p0, p1 = px - pw * 0.5, px + pw * 0.5
        for bx, bw, _, _ in wing_bays:
            o0, o1 = bx - bw * 0.5 - 0.16, bx + bw * 0.5 + 0.16
            assert p1 <= o0 + 1e-4 or p0 >= o1 - 1e-4, (
                f"Pilastra [{p0:.2f},{p1:.2f}] cruza vano [{o0:.2f},{o1:.2f}]!"
            )

    # ------------------------------------------------------------------
    # 1. CUERPO PRINCIPAL DE DOS PLANTAS (FACHADA CON DERRAMES REALES + ZÓCALO)
    # ------------------------------------------------------------------
    p_body = "Cuerpo principal neoclásico de dos plantas"
    bm_bo = pc.get(p_body, "ocre_fachada", "building", "documented")
    bm_bz = pc.get(p_body, "ocre_zocalo", "building", "documented")
    bm_bb = pc.get(p_body, "moldura_blanca", "building", "documented")

    # Núcleo interior sólido detrás de todos los derrames frontales Y laterales
    add_box_bounds(bm_bo, X_MAIN_L + 0.30, X_MAIN_R - 0.30, Y_FRONT + 0.44, Y_BACK - 0.25, 0.00, Z_CAP_TOP)

    # Construcción limpia del frente de fachada con derrames profundos reales (SIN solapes!)
    def build_facade_bay_wall(x0, x1, y_face, bx, bw, g_kind, u_w=None):
        """Construye un tramo de fachada [x0..x1] de profundidad 0.44 m perforado exactamente
        en el vano inferior y el vano superior (derrames reales de 20-24 cm)."""
        if u_w is None:
            u_w = bw
        y_in = Y_FRONT + 0.44
        # Tramo bajo: Z = 0.00 .. 3.70
        g_z0 = Z_SIDEWALK if g_kind == "door" else 1.10
        g_z1 = 3.70 if g_kind == "door" else 3.68
        # Zócalo continuo bajo ventanas y a los lados de puertas
        if g_kind == "door":
            add_box_bounds(bm_bz, x0, bx - bw * 0.5, y_face - 0.06, y_in, 0.00, 0.78)
            add_box_bounds(bm_bz, bx + bw * 0.5, x1, y_face - 0.06, y_in, 0.00, 0.78)
            add_box_bounds(bm_bb, x0, bx - bw * 0.5 + 0.01, y_face - 0.10, y_face + 0.02, 0.78, Z_PLINTH_TOP)
            add_box_bounds(bm_bb, bx + bw * 0.5 - 0.01, x1, y_face - 0.10, y_face + 0.02, 0.78, Z_PLINTH_TOP)
            # Machones junto a la puerta (Z = 0.78 .. g_z1)
            add_box_bounds(bm_bo, x0, bx - bw * 0.5, y_face, y_in, 0.78, g_z1)
            add_box_bounds(bm_bo, bx + bw * 0.5, x1, y_face, y_in, 0.78, g_z1)
        else:
            add_box_bounds(bm_bz, x0, x1, y_face - 0.06, y_in, 0.00, 0.78)
            add_box_bounds(bm_bb, x0, x1, y_face - 0.10, y_face + 0.02, 0.78, Z_PLINTH_TOP)
            add_box_bounds(bm_bo, x0, x1, y_face, y_in, 0.78, g_z0)
            add_box_bounds(bm_bo, x0, bx - bw * 0.5, y_face, y_in, g_z0, g_z1)
            add_box_bounds(bm_bo, bx + bw * 0.5, x1, y_face, y_in, g_z0, g_z1)

        # Franja entrepisos sólida (Z = g_z1 .. 5.02) + imposta blanca moldurada (entre pilastras!)
        add_box_bounds(bm_bo, x0, x1, y_face, y_in, g_z1, 5.02)
        add_box_bounds(bm_bb, x0, x1, y_face - 0.07, y_face + 0.02, Z_BELT_BOT, Z_BELT_BOT + 0.11)
        add_box_bounds(bm_bb, x0, x1, y_face - 0.10, y_face + 0.02, Z_BELT_BOT + 0.11, Z_BELT_TOP - 0.08)
        add_box_bounds(bm_bb, x0, x1, y_face - 0.06, y_face + 0.02, Z_BELT_TOP - 0.08, Z_BELT_TOP)

        # Tramo superior: Z = 5.02 .. 8.16 (machones laterales) + dintel superior 8.16 .. Z_CAP_TOP
        add_box_bounds(bm_bo, x0, bx - u_w * 0.5, y_face, y_in, 5.02, 8.16)
        add_box_bounds(bm_bo, bx + u_w * 0.5, x1, y_face, y_in, 5.02, 8.16)
        add_box_bounds(bm_bo, x0, x1, y_face, y_in, 8.16, Z_CAP_TOP)

    # Intervalos exactos sin solapes de los 12 tramos de las alas
    wing_spans = [
        # Ala izquierda
        (X_MAIN_L,     X_P - 16.25, Y_RISALIT),  # L6
        (X_P - 16.25,  X_P - 13.90, Y_FRONT),    # L5
        (X_P - 13.90,  X_P - 11.55, Y_FRONT),    # L4
        (X_P - 11.55,  X_P - 9.20,  Y_FRONT),    # L3
        (X_P - 9.20,   X_P - 6.85,  Y_FRONT),    # L2
        (X_P - 6.85,   X_P - 4.55,  Y_FRONT),    # L1
        # Ala derecha
        (X_P + 4.55,   X_P + 6.85,  Y_FRONT),    # R1
        (X_P + 6.85,   X_P + 9.20,  Y_FRONT),    # R2
        (X_P + 9.20,   X_P + 11.55, Y_FRONT),    # R3
        (X_P + 11.55,  X_P + 13.90, Y_FRONT),    # R4
        (X_P + 13.90,  X_P + 16.25, Y_FRONT),    # R5
        (X_P + 16.25,  X_MAIN_R,    Y_RISALIT),  # R6
    ]
    for (x0, x1, yf), (bx, bw, g_kind, _) in zip(wing_spans, wing_bays):
        build_facade_bay_wall(x0, x1, yf, bx, bw, g_kind, u_w=1.22 if bw <= 1.26 else 1.28)

    # Costados altos visibles del cuerpo principal 2 plantas (photo-1 y photo-2: 2 ventanas altas con derrames reales!)
    for side, x_flank in ((-1, X_MAIN_L), (+1, X_MAIN_R)):
        # Muro lateral perforado limpiamente en los 2 vanos superiores (fy = -2.90 y +1.20, w=1.18, Z=5.55..8.10)
        x_in = x_flank - side * 0.30
        xa, xb = min(x_flank, x_in), max(x_flank, x_in)
        # Tramo inferior sólido (0 .. 5.55) y dintel superior sólido (8.10 .. Z_CAP_TOP)
        add_box_bounds(bm_bo, xa, xb, Y_RISALIT, Y_BACK, 0.00, 5.55)
        add_box_bounds(bm_bo, xa, xb, Y_RISALIT, Y_BACK, 8.10, Z_CAP_TOP)
        # Machones verticales entre los 2 vanos laterales (derrames reales de 30 cm!)
        add_box_bounds(bm_bo, xa, xb, Y_RISALIT, -2.90 - 0.59, 5.55, 8.10)
        add_box_bounds(bm_bo, xa, xb, -2.90 + 0.59, +1.20 - 0.59, 5.55, 8.10)
        add_box_bounds(bm_bo, xa, xb, +1.20 + 0.59, Y_BACK, 5.55, 8.10)
        # Retorno de imposta y moldura en el costado alto visible
        x_m0, x_m1 = (x_flank - 0.08, x_flank + 0.02) if side == -1 else (x_flank - 0.02, x_flank + 0.08)
        add_box_bounds(bm_bb, x_m0, x_m1, Y_RISALIT - 0.05, Y_BACK + 0.04, Z_ENT_ARCH - 0.22, Z_ENT_ARCH)
        # Ventanas superiores laterales con derrame real (documentada la delantera en photo-1 y photo-2!)
        rot_flank = -math.pi * 0.5 if side == -1 else math.pi * 0.5
        for fy in (-2.90, +1.20):
            build_upper_window_bay(
                pc, "Vanos superiores y guardapolvos oscuros",
                x_flank, fy, w_open=1.18, z_sill=5.55, z_head=8.10,
                has_balconette=False, has_awning=(fy < 0.0),
                rot_z=rot_flank, pivot=(x_flank, fy),
                evidence="documented" if fy < 0.0 else "inferred"
            )

    # ------------------------------------------------------------------
    # 2. PILASTRAS GIGANTES DE FACHADA (14 PILASTRAS CON BASAS Y CAPITELES BLANCOS)
    # ------------------------------------------------------------------
    p_pil = "Pilastras gigantes con basas y capiteles"
    for px, pw, yf in wing_pilasters:
        build_wing_pilaster(pc, p_pil, px, pw, yf, Z_PLINTH_TOP, Z_CAP_TOP, proj=0.14)

    # ------------------------------------------------------------------
    # 3. VANOS DE PLANTA BAJA Y PLANTA ALTA EN AMBAS ALAS
    # ------------------------------------------------------------------
    p_g = "Vanos de planta baja — puertas con montante y rejas"
    p_u = "Vanos superiores, balconcillos y guardapolvos oscuros"
    for (bx, bw, g_kind, is_ris), (_, _, yf) in zip(wing_bays, wing_spans):
        if g_kind == "door":
            build_ground_door_bay(pc, p_g, bx, yf, w_open=bw, z_floor=Z_SIDEWALK,
                                  z_door_top=3.02, z_transom_top=3.70, is_main_portal=False)
        else:
            build_ground_window_bay(pc, p_g, bx, yf, w_open=bw, z_sill=1.10, z_head=3.68)
        build_upper_window_bay(pc, p_u, bx, yf, w_open=1.22 if bw <= 1.26 else 1.28,
                               z_sill=5.02, z_head=8.16, has_balconette=True, has_awning=True)

    # ------------------------------------------------------------------
    # 4. ENTABLAMENTO CONTINUO, MEDALLONES CIRCULARES, CORNISA DENTICULADA Y PARAPETO
    # ------------------------------------------------------------------
    p_ent = "Entablamento, medallones circulares y cornisa denticulada"
    bm_eo = pc.get(p_ent, "ocre_fachada", "building", "documented")
    bm_eb = pc.get(p_ent, "moldura_blanca", "building", "documented")
    bm_er = pc.get(p_ent, "relieve_blanco", "building", "documented")

    def build_entablature_run(x0, x1, y_face, z_base=Z_CAP_TOP):
        # Arquitrabe blanco saliente
        add_box_bounds(bm_eb, x0, x1, y_face - 0.16, y_face + 0.30, z_base, Z_ENT_ARCH)
        # Friso ocre amarillo
        add_box_bounds(bm_eo, x0, x1, y_face - 0.10, y_face + 0.30, Z_ENT_ARCH, Z_ENT_FRIEZE)
        # Filete blanco bajo cornisa + banda de dentículos 3D + cornisa volada escalonada
        add_box_bounds(bm_eb, x0, x1, y_face - 0.18, y_face + 0.30, Z_ENT_FRIEZE, Z_ENT_FRIEZE + 0.08)
        # Dentículos blancos nítidos a lo largo de toda la cornisa
        span = x1 - x0
        n_dent = max(3, int(span / 0.30))
        for k in range(n_dent):
            dx = x0 + 0.12 + (span - 0.24) * (k / max(1, n_dent - 1))
            add_box(bm_er, dx, y_face - 0.22, Z_ENT_FRIEZE + 0.15, 0.10, 0.12, 0.12)
        # Corona y cimacio de la cornisa proyectada
        add_box_bounds(bm_eb, x0 - 0.04, x1 + 0.04, y_face - 0.36, y_face + 0.32, Z_ENT_FRIEZE + 0.21, Z_ENT_FRIEZE + 0.36)
        add_box_bounds(bm_eb, x0 - 0.06, x1 + 0.06, y_face - 0.44, y_face + 0.34, Z_ENT_FRIEZE + 0.36, Z_CORNICE_TOP)

    # Tramos de entablamento (pabellones extremos + alas principales, sin solapes!)
    build_entablature_run(X_MAIN_L - 0.02, X_P - 16.25, Y_RISALIT)
    build_entablature_run(X_P - 16.25, X_P - 4.55, Y_FRONT)
    build_entablature_run(X_P + 4.55, X_P + 16.25, Y_FRONT)
    build_entablature_run(X_P + 16.25, X_MAIN_R + 0.02, Y_RISALIT)

    # Retorno del entablamento y cornisa blanca por los dos flancos laterales (-X y +X)
    for side, x_flank in ((-1, X_MAIN_L), (+1, X_MAIN_R)):
        xa = x_flank - 0.42 if side == -1 else x_flank - 0.30
        xb = x_flank + 0.30 if side == -1 else x_flank + 0.42
        add_box_bounds(bm_eb, xa + (0.24 if side == -1 else 0.0), xb - (0.0 if side == -1 else 0.24),
                       Y_RISALIT - 0.16, Y_BACK + 0.10, Z_CAP_TOP, Z_ENT_ARCH)
        add_box_bounds(bm_eo, x_flank - (0.10 if side == -1 else 0.28), x_flank + (0.28 if side == -1 else 0.10),
                       Y_RISALIT - 0.10, Y_BACK + 0.08, Z_ENT_ARCH, Z_ENT_FRIEZE)
        add_box_bounds(bm_eb, xa, xb, Y_RISALIT - 0.44, Y_BACK + 0.18, Z_ENT_FRIEZE + 0.12, Z_CORNICE_TOP)
        # Medallón circular blanco en la esquina lateral del friso (visible en photo-1 y photo-2!)
        add_ring_xz(bm_er, x_flank + side * 0.12, (Z_ENT_ARCH + Z_ENT_FRIEZE) * 0.5,
                    Y_RISALIT + 0.35 - 0.04, Y_RISALIT + 0.35 + 0.04, 0.10, 0.17, segs=14,
                    rot_z=math.pi * 0.5, pivot=(x_flank + side * 0.12, Y_RISALIT + 0.35))

    # Medallones circulares blancos alineados exactamente sobre el eje de cada pilastra (bays_detail.jpg!)
    z_med = (Z_ENT_ARCH + Z_ENT_FRIEZE) * 0.5
    for px, _, yf in wing_pilasters:
        if abs(px - X_P) < 5.0:
            continue  # los del pórtico van sobre el friso adelantado del pórtico
        add_ring_xz(bm_er, px, z_med, yf - 0.16, yf - 0.08, 0.11, 0.185, segs=12)

    # ------------------------------------------------------------------
    # 5. PARAPETO ABIERTO Y ÁTICOS ESQUINEROS ACANALADOS (photo-1, photo-2, photo-4!)
    # ------------------------------------------------------------------
    p_par = "Parapeto de cubierta y áticos esquineros acanalados"
    bm_po = pc.get(p_par, "ocre_fachada", "building", "documented")
    bm_pb = pc.get(p_par, "moldura_blanca", "building", "documented")
    bm_pr = pc.get(p_par, "relieve_blanco", "building", "documented")

    # Parapeto abierto corrido sobre las alas principales (con albardilla blanca superior)
    for x0, x1 in ((X_P - 16.25, X_P - 4.95), (X_P + 4.95, X_P + 16.25)):
        add_box_bounds(bm_po, x0, x1, Y_FRONT - 0.12, Y_FRONT + 0.24, Z_CORNICE_TOP, Z_PARAPET_TOP - 0.10)
        add_box_bounds(bm_pb, x0, x1, Y_FRONT - 0.17, Y_FRONT + 0.28, Z_PARAPET_TOP - 0.10, Z_PARAPET_TOP, bevel=0.01)

    # Dos áticos esquineros elevados (sobre L6 y R6) con panel recuadrado y 4 estrías verticales blancas a cada lado!
    Z_ATTIC_TOP = 11.62
    for x0, x1 in ((X_MAIN_L, X_P - 16.25), (X_P + 16.25, X_MAIN_R)):
        cx_a = (x0 + x1) * 0.5
        w_a = x1 - x0
        # Muro del ático elevado
        add_box_bounds(bm_po, x0, x1, Y_RISALIT - 0.12, Y_RISALIT + 0.30, Z_CORNICE_TOP, Z_ATTIC_TOP - 0.10)
        # Albardilla blanca superior
        add_box_bounds(bm_pb, x0 - 0.04, x1 + 0.04, Y_RISALIT - 0.18, Y_RISALIT + 0.34, Z_ATTIC_TOP - 0.10, Z_ATTIC_TOP, bevel=0.012)
        # Dos pilastrones laterales con 4 nervaduras verticales blancas (triglifos exactos de left_wing_detail/right_end_detail!)
        for side in (-1, 1):
            px_s = (x0 + 0.34) if side == -1 else (x1 - 0.34)
            add_box_bounds(bm_pb, px_s - 0.32, px_s + 0.32, Y_RISALIT - 0.17, Y_RISALIT - 0.10,
                           Z_CORNICE_TOP + 0.04, Z_ATTIC_TOP - 0.02)
            for k in range(4):
                rx = px_s - 0.21 + 0.42 * (k / 3.0)
                add_box_bounds(bm_pr, rx - 0.032, rx + 0.032, Y_RISALIT - 0.22, Y_RISALIT - 0.15,
                               Z_CORNICE_TOP + 0.08, Z_ATTIC_TOP - 0.04)
        # Marco blanco interior horizontal sobre el paño ocre central del ático
        add_box_bounds(bm_pb, x0 + 0.78, x1 - 0.78, Y_RISALIT - 0.16, Y_RISALIT - 0.10,
                       Z_CORNICE_TOP + 0.22, Z_CORNICE_TOP + 0.30)
        add_box_bounds(bm_pb, x0 + 0.78, x1 - 0.78, Y_RISALIT - 0.16, Y_RISALIT - 0.10,
                       Z_ATTIC_TOP - 0.34, Z_ATTIC_TOP - 0.26)
        add_box_bounds(bm_pb, x0 + 0.78, x0 + 0.86, Y_RISALIT - 0.16, Y_RISALIT - 0.10,
                       Z_CORNICE_TOP + 0.22, Z_ATTIC_TOP - 0.26)
        add_box_bounds(bm_pb, x1 - 0.86, x1 - 0.78, Y_RISALIT - 0.16, Y_RISALIT - 0.10,
                       Z_CORNICE_TOP + 0.22, Z_ATTIC_TOP - 0.26)

    # Retorno del parapeto lateral + hastial triangular ocre suave en ambos flancos (visible en photo-1 y photo-2!)
    for side, x_flank in ((-1, X_MAIN_L), (+1, X_MAIN_R)):
        xa = x_flank if side == -1 else x_flank - 0.32
        xb = x_flank + 0.32 if side == -1 else x_flank
        add_box_bounds(bm_po, xa, xb, Y_RISALIT + 0.30, Y_BACK, Z_CORNICE_TOP, Z_PARAPET_TOP - 0.08)
        add_box_bounds(bm_pb, xa - 0.03, xb + 0.03, Y_RISALIT + 0.30, Y_BACK + 0.04, Z_PARAPET_TOP - 0.08, Z_PARAPET_TOP)
        # Hastial triangular ocre discreto detrás del ático esquinero (al ras de photo-1/photo-2, sin asomar sobre el parapeto frontal!)
        pts_gable = [(-3.60, Z_PARAPET_TOP - 0.08), (4.60, Z_PARAPET_TOP - 0.08), (0.50, 11.42)]
        add_prism_yz(bm_po, pts_gable, xa, xb)
        slope_g = math.atan2(11.42 - (Z_PARAPET_TOP - 0.08), 4.10)
        add_box(bm_pb, (xa + xb) * 0.5, -1.55, (Z_PARAPET_TOP - 0.08 + 11.42) * 0.5 + 0.02, 0.38, 4.18, 0.08, rot_x=slope_g)
        add_box(bm_pb, (xa + xb) * 0.5, +2.55, (Z_PARAPET_TOP - 0.08 + 11.42) * 0.5 + 0.02, 0.38, 4.18, 0.08, rot_x=-slope_g)

    # ------------------------------------------------------------------
    # 6. PÓRTICO CENTRAL MONUMENTAL TETRÁSTILO + FRONTÓN "ADMINISTRACION DE LA ADUANA" (photo-3!)
    # ------------------------------------------------------------------
    p_port = "Pórtico central — entablamento, frontón e inscripción"
    bm_pto = pc.get(p_port, "ocre_fachada", "building", "documented")
    bm_ptb = pc.get(p_port, "moldura_blanca", "building", "documented")
    bm_ptr = pc.get(p_port, "relieve_blanco", "building", "documented")
    bm_ptg = pc.get(p_port, "piedra_grada", "building", "documented")

    # Muro retranqueado del pórtico (3 vanos: ventana izq, portal central verde, ventana der)
    port_spans = [
        (X_P - 4.55, X_P - 1.45, X_P - 2.55, 1.16, "window"),
        (X_P - 1.45, X_P + 1.45, X_P,        1.44, "door"),
        (X_P + 1.45, X_P + 4.55, X_P + 2.55, 1.16, "window"),
    ]
    for x0, x1, bx, bw, g_kind in port_spans:
        build_facade_bay_wall(x0, x1, Y_PORTICO_WALL, bx, bw, g_kind, u_w=1.18 if g_kind == "window" else 1.28)
        if g_kind == "door":
            build_ground_door_bay(pc, "Pórtico central — portal principal", bx, Y_PORTICO_WALL,
                                  w_open=bw, z_floor=0.26, z_door_top=3.18, is_main_portal=True)
        else:
            build_ground_window_bay(pc, p_g, bx, Y_PORTICO_WALL, w_open=bw, z_sill=1.10, z_head=3.68)
        build_upper_window_bay(pc, p_u, bx, Y_PORTICO_WALL,
                               w_open=1.18 if g_kind == "window" else 1.28,
                               z_sill=5.02, z_head=8.16, has_balconette=True, has_awning=True)

    # 2 pilastras antae posteriores en el muro del pórtico alineadas detrás de las columnas extremas
    for x_ant in (X_P - 4.05, X_P + 4.05):
        build_wing_pilaster(pc, "Pórtico central — columnas monumentales", x_ant, 0.56,
                            Y_PORTICO_WALL, Z_PLINTH_TOP, Z_CAP_TOP, proj=0.14)

    # Peldaño/umbral de granito gris en el acceso central entre columnas 2 y 3 (photo-3!)
    add_box_bounds(bm_ptg, X_P - 1.55, X_P + 1.55, Y_COL - 0.56, Y_PORTICO_WALL + 0.16, 0.00, 0.26, bevel=0.015)

    # 4 Columnas gigantes monumentales (photo-1, photo-2, photo-3, photo-4!)
    col_xs = (X_P - 3.75, X_P - 1.35, X_P + 1.35, X_P + 3.75)
    for cx_c in col_xs:
        build_portico_column(pc, cx_c, Y_COL, z_base=Z_SIDEWALK, z_architrave=Z_CAP_TOP)

    # Plafón / cielorraso sólido del pórtico + vigas transversales sobre columnas
    x_pe0, x_pe1 = X_P - 4.82, X_P + 4.82
    y_pe_front = Y_COL - 0.52  # -8.07
    add_box_bounds(bm_pto, x_pe0 + 0.16, x_pe1 - 0.16, y_pe_front + 0.14, Y_PORTICO_WALL + 0.10, Z_CAP_TOP, Z_ENT_FRIEZE)
    # Vigas de arquitrabe blancas bajo el plafón
    for cx_c in col_xs:
        add_box_bounds(bm_ptb, cx_c - 0.36, cx_c + 0.36, y_pe_front + 0.08, Y_PORTICO_WALL + 0.05, Z_CAP_TOP - 0.06, Z_CAP_TOP + 0.04)

    # Entablamento monumental adelantado del pórtico (arquitrabe + friso con inscripción + cornisa denticulada)
    # Arquitrabe blanco envolvente (frente y retornos laterales)
    add_box_bounds(bm_ptb, x_pe0 - 0.06, x_pe1 + 0.06, y_pe_front - 0.10, Y_FRONT + 0.10, Z_CAP_TOP, Z_ENT_ARCH)
    # Friso ocre amarillo
    add_box_bounds(bm_pto, x_pe0, x_pe1, y_pe_front - 0.02, Y_FRONT + 0.10, Z_ENT_ARCH, Z_ENT_FRIEZE)
    # Inscripción 3D en relieve blanco "ADMINISTRACION DE LA ADUANA" (exacta a photo-3!)
    add_relief_inscription(bm_ptr, "ADMINISTRACION DE LA ADUANA", X_P, y_pe_front - 0.02,
                           (Z_ENT_ARCH + Z_ENT_FRIEZE) * 0.5,
                           char_h=0.25, char_w=0.165, pitch=0.225, stroke=0.032, depth=0.048)
    # Medallones circulares blancos en extremos del friso del pórtico + retornos laterales (photo-3!)
    for side in (-1, 1):
        add_ring_xz(bm_ptr, X_P + side * 4.22, z_med, y_pe_front - 0.08, y_pe_front, 0.11, 0.185, segs=12)
        x_ret = x_pe0 if side == -1 else x_pe1
        add_ring_xz(bm_ptr, x_ret + side * 0.04, z_med, y_pe_front + 0.48 - 0.04, y_pe_front + 0.48 + 0.04,
                    0.10, 0.17, segs=12, rot_z=math.pi * 0.5, pivot=(x_ret + side * 0.04, y_pe_front + 0.48))

    # Cornisa horizontal denticulada del pórtico
    add_box_bounds(bm_ptb, x_pe0 - 0.10, x_pe1 + 0.10, y_pe_front - 0.16, Y_FRONT + 0.10, Z_ENT_FRIEZE, Z_ENT_FRIEZE + 0.09)
    n_pdent = 30
    for k in range(n_pdent):
        dx = (x_pe0 - 0.04) + (x_pe1 - x_pe0 + 0.08) * (k / (n_pdent - 1))
        add_box(bm_ptr, dx, y_pe_front - 0.21, Z_ENT_FRIEZE + 0.16, 0.10, 0.12, 0.12)
    add_box_bounds(bm_ptb, x_pe0 - 0.18, x_pe1 + 0.18, y_pe_front - 0.36, Y_FRONT + 0.12, Z_ENT_FRIEZE + 0.22, Z_CORNICE_TOP)

    # FRONTÓN TRIANGULAR CLÁSICO CON TÍMPANO REHUNDIDO, CORNISA RAMPANTE DENTICULADA Y CORONA PLANA (photo-3!)
    z_ped0 = Z_CORNICE_TOP
    z_ped_peak = 12.56
    ped_hw = 4.96
    crown_hw = 0.72  # remate plano sutil en la cúspide exactamente como en photo-3 y photo-4!
    # Tímpano ocre sólido encajado limpiamente bajo la cornisa rampante y la corona (CERO huecos al cielo!)
    pts_tymp = [
        (-ped_hw + 0.18, z_ped0),
        (+ped_hw - 0.18, z_ped0),
        (+crown_hw * 0.92, z_ped_peak + 0.02),
        (-crown_hw * 0.92, z_ped_peak + 0.02),
    ]
    add_prism_xz(bm_pto, pts_tymp, y_pe_front + 0.02, Y_FRONT + 0.24, cx=X_P, cz=0.0)
    # Respaldo sólido del parapeto detrás del frontón (cierra limpia la silueta trasera y lateral)
    add_box_bounds(bm_pto, x_pe0 + 0.12, x_pe1 - 0.12, Y_FRONT - 0.10, Y_FRONT + 0.28, z_ped0, Z_PARAPET_TOP + 0.35)
    add_box_bounds(bm_ptb, x_pe0 + 0.08, x_pe1 - 0.08, Y_FRONT - 0.14, Y_FRONT + 0.32, Z_PARAPET_TOP + 0.35, Z_PARAPET_TOP + 0.45)

    # Molduras blancas rampantes (cornisa doble escalonada + marco interior del tímpano + dentículos rampantes)
    for side in (-1, 1):
        x_bot = X_P + side * ped_hw
        x_top = X_P + side * crown_hw
        dx_r = x_top - x_bot
        dz_r = z_ped_peak - z_ped0
        r_len = math.hypot(dx_r, dz_r) + 0.22
        ang_r = -math.atan2(dz_r, dx_r)
        xm = (x_bot + x_top) * 0.5
        zm = (z_ped0 + z_ped_peak) * 0.5
        # Cornisa rampante principal blanca (corona + cimacio volado)
        add_box(bm_ptb, xm, y_pe_front - 0.20, zm + 0.05, r_len, 0.58, 0.22, rot_y=ang_r)
        add_box(bm_ptb, xm, y_pe_front - 0.28, zm + 0.18, r_len + 0.12, 0.68, 0.14, rot_y=ang_r)
        # Filete interior blanco recuadrando el tímpano
        add_box(bm_ptr, xm - side * 0.12, y_pe_front - 0.04, zm - 0.15, r_len * 0.90, 0.16, 0.08, rot_y=ang_r)
        # Dentículos blancos bajo la cornisa rampante
        for k in range(1, 13):
            t = k / 13.0
            dx = x_bot + dx_r * t
            dz = z_ped0 + dz_r * t - 0.10
            add_box(bm_ptr, dx, y_pe_front - 0.14, dz, 0.09, 0.11, 0.11, rot_y=ang_r)
    # Corona plana horizontal blanca en el vértice del frontón (cierra rasante con el tímpano!)
    add_box_bounds(bm_ptb, X_P - crown_hw - 0.10, X_P + crown_hw + 0.10,
                   y_pe_front - 0.62, y_pe_front + 0.20, z_ped_peak - 0.06, z_ped_peak + 0.26)
    # Filete horizontal interior blanco cerrando el vértice del tímpano bajo la corona
    add_box_bounds(bm_ptr, X_P - crown_hw * 0.90, X_P + crown_hw * 0.90,
                   y_pe_front - 0.12, y_pe_front + 0.04, z_ped_peak - 0.22, z_ped_peak - 0.06)

    # ------------------------------------------------------------------
    # 7. ALA BAJA DERECHA (GALERÍA 5 VANOS) + ARRANQUE ALA BAJA IZQUIERDA (photo-1, photo-2, photo-4)
    # ------------------------------------------------------------------
    p_low = "Alas bajas laterales — galería de arcos y ventanas"
    bm_lo = pc.get(p_low, "ocre_fachada", "building", "documented")
    bm_lz = pc.get(p_low, "ocre_zocalo", "building", "documented")
    bm_lb = pc.get(p_low, "moldura_blanca", "building", "documented")
    bm_lr = pc.get(p_low, "relieve_blanco", "building", "documented")
    bm_lt = pc.get(p_low, "cubierta_techo", "building", "inferred")

    Y_LOW_FRONT = -5.62  # ligeramente retranqueada respecto a la esquina del cuerpo de 2 plantas (photo-1/2!)
    Y_LOW_BACK = -0.82   # alineada exactamente con la cara trasera del pabellón esquinero cupulado (4.80 m de fondo)
    Z_LOW_CORNICE = 5.10
    Z_LOW_PARAPET = 5.76

    def build_low_wing(x0, x1, bays_spec, evidence="documented"):
        # Núcleo sólido interior detrás de los derrames de la galería baja (termina antes del muro trasero inferido)
        add_box_bounds(bm_lo, x0, x1, Y_LOW_FRONT + 0.24, Y_LOW_BACK - 0.22, 0.00, Z_LOW_CORNICE)
        # Arquitrabe, friso y cornisa blanca
        add_box_bounds(bm_lb, x0, x1, Y_LOW_FRONT - 0.10, Y_LOW_FRONT + 0.24, Z_LOW_CORNICE - 0.56, Z_LOW_CORNICE - 0.46)
        add_box_bounds(bm_lo, x0, x1, Y_LOW_FRONT - 0.06, Y_LOW_FRONT + 0.24, Z_LOW_CORNICE - 0.46, Z_LOW_CORNICE - 0.14)
        add_box_bounds(bm_lb, x0, x1, Y_LOW_FRONT - 0.22, Y_LOW_FRONT + 0.24, Z_LOW_CORNICE - 0.14, Z_LOW_CORNICE + 0.08)
        # Parapeto abierto con paneles blancos recuadrados + medallón central (right_end_detail.jpg!)
        add_box_bounds(bm_lo, x0, x1, Y_LOW_FRONT - 0.06, Y_LOW_FRONT + 0.20, Z_LOW_CORNICE + 0.08, Z_LOW_PARAPET - 0.08)
        add_box_bounds(bm_lb, x0, x1, Y_LOW_FRONT - 0.10, Y_LOW_FRONT + 0.24, Z_LOW_PARAPET - 0.08, Z_LOW_PARAPET)
        # Cubierta plana interior detrás del parapeto
        add_box_bounds(bm_lt, x0 + 0.10, x1 - 0.10, Y_LOW_FRONT + 0.20, Y_LOW_BACK - 0.20, Z_LOW_CORNICE - 0.08, Z_LOW_CORNICE + 0.04)
        # Albardilla blanca limpia sobre el pretil trasero
        add_box_bounds(bm_lb, x0, x1, Y_LOW_BACK - 0.25, Y_LOW_BACK + 0.03, Z_LOW_PARAPET - 0.12, Z_LOW_PARAPET - 0.04)

        n_b = len(bays_spec)
        bw_step = (x1 - x0) / n_b
        y_in = Y_LOW_FRONT + 0.24
        for i, kind in enumerate(bays_spec):
            sx0 = x0 + i * bw_step
            sx1 = x0 + (i + 1) * bw_step
            bx = (sx0 + sx1) * 0.5
            # Muro frontal perforado limpiamente alrededor de cada ventana o puerta arqueada (derrames reales!)
            if kind == "window":
                hw = min(bw_step - 0.44, 1.32) * 0.5
                add_box_bounds(bm_lz, sx0, sx1, Y_LOW_FRONT - 0.05, y_in, 0.00, 0.72)
                add_box_bounds(bm_lb, sx0, sx1, Y_LOW_FRONT - 0.08, Y_LOW_FRONT + 0.02, 0.72, 0.80)
                add_box_bounds(bm_lo, sx0, sx1, Y_LOW_FRONT, y_in, 0.72, 1.48)
                add_box_bounds(bm_lo, sx0, bx - hw, Y_LOW_FRONT, y_in, 1.48, 3.84)
                add_box_bounds(bm_lo, bx + hw, sx1, Y_LOW_FRONT, y_in, 1.48, 3.84)
                add_box_bounds(bm_lo, sx0, sx1, Y_LOW_FRONT, y_in, 3.84, Z_LOW_CORNICE - 0.56)
            else:
                hw = min(bw_step - 0.56, 1.04) * 0.5
                mw_d = 0.13
                add_box_bounds(bm_lz, sx0, bx - hw - mw_d, Y_LOW_FRONT - 0.05, y_in, 0.00, 0.72)
                add_box_bounds(bm_lz, bx + hw + mw_d, sx1, Y_LOW_FRONT - 0.05, y_in, 0.00, 0.72)
                add_box_bounds(bm_lb, sx0, bx - hw - mw_d, Y_LOW_FRONT - 0.08, Y_LOW_FRONT + 0.02, 0.72, 0.80)
                add_box_bounds(bm_lb, bx + hw + mw_d, sx1, Y_LOW_FRONT - 0.08, Y_LOW_FRONT + 0.02, 0.72, 0.80)
                add_box_bounds(bm_lo, sx0, bx - hw, Y_LOW_FRONT, y_in, 0.72, 3.22 + hw)
                add_box_bounds(bm_lo, bx + hw, sx1, Y_LOW_FRONT, y_in, 0.72, 3.22 + hw)
                add_box_bounds(bm_lo, sx0, sx1, Y_LOW_FRONT, y_in, 3.22 + hw, Z_LOW_CORNICE - 0.56)
                # Enjutas ocres al ras en las esquinas superiores del arco de medio punto
                r_sp = hw + 0.04
                pts_sp_l = [(-r_sp, 0.0), (-r_sp, r_sp), (0.0, r_sp)] + [
                    (r_sp * math.cos(math.pi * (0.5 + 0.5 * k / 6.0)),
                     r_sp * math.sin(math.pi * (0.5 + 0.5 * k / 6.0)))
                    for k in range(1, 6)
                ]
                pts_sp_r = [(0.0, r_sp), (r_sp, r_sp), (r_sp, 0.0)] + [
                    (r_sp * math.cos(math.pi * (0.5 * k / 6.0)),
                     r_sp * math.sin(math.pi * (0.5 * k / 6.0)))
                    for k in range(1, 6)
                ]
                add_prism_xz(bm_lo, pts_sp_l, Y_LOW_FRONT, y_in, cx=bx, cz=3.22)
                add_prism_xz(bm_lo, pts_sp_r, Y_LOW_FRONT, y_in, cx=bx, cz=3.22)
            build_single_story_bay(pc, p_low, bx, Y_LOW_FRONT, bw_step, kind=kind,
                                   z_floor=Z_SIDEWALK, z_cornice=Z_LOW_CORNICE, evidence=evidence)
            # Recuadro blanco + medallón en el parapeto de cada tramo (right_end_detail.jpg)
            px0, px1 = sx0 + 0.24, sx1 - 0.24
            zc_p = (Z_LOW_CORNICE + 0.08 + Z_LOW_PARAPET - 0.08) * 0.5
            add_box_bounds(bm_lb, px0, px1, Y_LOW_FRONT - 0.10, Y_LOW_FRONT - 0.05, zc_p - 0.14, zc_p - 0.09)
            add_box_bounds(bm_lb, px0, px1, Y_LOW_FRONT - 0.10, Y_LOW_FRONT - 0.05, zc_p + 0.09, zc_p + 0.14)
            add_ring_xz(bm_lr, bx, zc_p, Y_LOW_FRONT - 0.11, Y_LOW_FRONT - 0.05, 0.07, 0.12, segs=12)

        # Pilastras blancas acanaladas separando cada tramo de la galería baja (dome_detail.jpg!)
        for i in range(n_b + 1):
            px = x0 + i * bw_step
            if i == 0:
                px += 0.16
            elif i == n_b:
                px -= 0.16
            add_box_bounds(bm_lb, px - 0.15, px + 0.15, Y_LOW_FRONT - 0.12, Y_LOW_FRONT + 0.02, 0.78, Z_LOW_CORNICE - 0.56)
            add_box_bounds(bm_lb, px - 0.19, px + 0.19, Y_LOW_FRONT - 0.16, Y_LOW_FRONT + 0.02, Z_LOW_CORNICE - 0.66, Z_LOW_CORNICE - 0.54)
            add_box_bounds(bm_lb, px - 0.19, px + 0.19, Y_LOW_FRONT - 0.15, Y_LOW_FRONT + 0.02, 0.78, 0.96)
            # Pilastrón de parapeto encima de cada pilastra
            add_box_bounds(bm_lb, px - 0.16, px + 0.16, Y_LOW_FRONT - 0.12, Y_LOW_FRONT + 0.22,
                           Z_LOW_CORNICE + 0.08, Z_LOW_PARAPET + 0.04)

    # Galería derecha (5 vanos alternados ventana/arco conduciendo al pabellón cupulado, dome_detail.jpg!)
    X_WING_R1 = X_MAIN_R + 8.80  # +23.60
    build_low_wing(X_MAIN_R, X_WING_R1, ["window", "arch_door", "window", "arch_door", "window"])

    # Arranque del ala baja izquierda (1 vano documentado en photo-1, photo-2, photo-4!)
    X_WING_L0 = X_MAIN_L - 3.00  # -27.80
    build_low_wing(X_WING_L0, X_MAIN_L, ["window"])
    # Cierre lateral izquierdo limpio (evidencia: inferred)
    p_rear = "Zaga posterior, cubierta y cierres inferidos"
    bm_ri = pc.get(p_rear, "ocre_inferido", "building", "inferred")
    bm_rt = pc.get(p_rear, "cubierta_techo", "building", "inferred")
    bm_rb = pc.get(p_rear, "moldura_blanca", "building", "inferred")
    add_box_bounds(bm_ri, X_WING_L0 - 0.04, X_WING_L0 + 0.18, Y_LOW_FRONT, Y_LOW_BACK, 0.00, Z_LOW_PARAPET - 0.12)
    add_box_bounds(bm_rb, X_WING_L0 - 0.06, X_WING_L0 + 0.20, Y_LOW_FRONT - 0.04, Y_LOW_BACK + 0.03, Z_LOW_PARAPET - 0.12, Z_LOW_PARAPET - 0.04)

    # ------------------------------------------------------------------
    # 8. PABELLÓN ESQUINERO CUPULADO (+X, photo-2 / dome_detail.jpg!)
    # ------------------------------------------------------------------
    build_corner_domed_pavilion(pc, cx=X_WING_R1 + 2.40, cy=Y_LOW_FRONT + 2.32,
                                y_front=Y_LOW_FRONT, z_eave=Z_LOW_CORNICE, z_parapet=5.84)

    # ------------------------------------------------------------------
    # 9. ZAGA POSTERIOR NEUTRA Y CUBIERTA DEL CUERPO PRINCIPAL (evidence="inferred")
    # ------------------------------------------------------------------
    # Muro posterior sobrio con zócalo y cornisa simples (sin inventar vanos no fotografiados)
    add_box_bounds(bm_ri, X_MAIN_L + 0.02, X_MAIN_R - 0.02, Y_BACK - 0.28, Y_BACK, 0.00, Z_CORNICE_TOP)
    add_box_bounds(bm_rb, X_MAIN_L + 0.02, X_MAIN_R - 0.02, Y_BACK - 0.02, Y_BACK + 0.08, 0.00, 0.84)
    add_box_bounds(bm_rb, X_MAIN_L + 0.02, X_MAIN_R - 0.02, Y_BACK - 0.02, Y_BACK + 0.14, Z_ENT_FRIEZE + 0.10, Z_CORNICE_TOP)
    # Pretil posterior continuo
    add_box_bounds(bm_ri, X_MAIN_L + 0.02, X_MAIN_R - 0.02, Y_BACK - 0.30, Y_BACK, Z_CORNICE_TOP, Z_PARAPET_TOP - 0.08)
    add_box_bounds(bm_rb, X_MAIN_L + 0.02, X_MAIN_R - 0.02, Y_BACK - 0.34, Y_BACK + 0.04, Z_PARAPET_TOP - 0.08, Z_PARAPET_TOP)

    # Losa de cubierta y cubierta baja a dos aguas oculta tras el parapeto (al ras de photo-1/2/4!)
    add_box_bounds(bm_rt, X_MAIN_L + 0.30, X_MAIN_R - 0.30, Y_FRONT + 0.22, Y_BACK - 0.28, Z_PARAPET_TOP - 0.28, Z_PARAPET_TOP - 0.18)
    pts_roof = [(-3.60, Z_PARAPET_TOP - 0.18), (4.60, Z_PARAPET_TOP - 0.18), (0.50, 11.34)]
    add_prism_yz(bm_rt, pts_roof, X_MAIN_L + 0.30, X_MAIN_R - 0.30)

    # Cierres traseros limpios de ambas alas bajas (sin solapes coplanares con bm_lo!)
    add_box_bounds(bm_ri, X_WING_L0 + 0.18, X_MAIN_L, Y_LOW_BACK - 0.22, Y_LOW_BACK, 0.00, Z_LOW_PARAPET - 0.12)
    add_box_bounds(bm_ri, X_MAIN_R, X_WING_R1, Y_LOW_BACK - 0.22, Y_LOW_BACK, 0.00, Z_LOW_PARAPET - 0.12)

    # ------------------------------------------------------------------
    # 10. ANDÉN PEATONAL PAVIMENTADO Y BORDE DE CALZADA (role="context", flush Z = 0)
    # ------------------------------------------------------------------
    p_ctx = "Andén peatonal y paseo de Carrera 50"
    bm_an = pc.get(p_ctx, "anden", "context", "documented")
    bm_ca = pc.get(p_ctx, "calzada", "context", "documented")

    X_CTX_L = X_WING_L0 - 1.60   # -29.40
    X_CTX_R = X_WING_R1 + 6.40   # +30.00
    Y_CTX_F = Y_COL - 3.05       # -10.60
    Y_CTX_B = Y_BACK + 1.20      # +7.20

    # Andén peatonal elevado 12 cm con borde achaflanado, apoyado exactamente en Z = 0.00
    add_box_bounds(bm_an, X_CTX_L, X_CTX_R, Y_CTX_F, Y_CTX_B, 0.00, Z_SIDEWALK, bevel=0.015)
    # Franja sobria de calzada adoquinada frente al andén (Carrera 50, photo-1 y photo-4)
    add_box_bounds(bm_ca, X_CTX_L - 0.80, X_CTX_R + 0.80, Y_CTX_F - 1.90, Y_CTX_F + 0.05, 0.00, 0.04)

    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB + .BLEND
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit(
            "Uso: blender -b --factory-startup --python antigua-aduana.py -- <salida.glb> [--save-blend <ruta.blend>]"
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

    pc = build_antigua_aduana()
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
        "mat-ocre_fachada":   ("stucco", 0.42),
        "mat-ocre_zocalo":    ("stucco", 0.48),
        "mat-ocre_inferido":  ("stucco", 0.35),
        "mat-moldura_blanca": ("stone", 0.36),
        "mat-relieve_blanco": ("stone", 0.32),
        "mat-madera_oscura":  ("wood", 0.48),
        "mat-puerta_verde":   ("wood", 0.44),
        "mat-vidrio_osc":     (None, None),
        "mat-guardapolvo":    ("corrugated", 0.65),
        "mat-hierro_reja":    ("metal", 0.34),
        "mat-cubierta_techo": ("concrete", 0.42),
        "mat-piedra_grada":   ("stone", 0.48),
        "mat-anden":          ("paving", 0.52),
        "mat-calzada":        ("paving", 0.46),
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
