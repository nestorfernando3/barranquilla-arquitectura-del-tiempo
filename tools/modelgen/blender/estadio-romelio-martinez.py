"""
Generador Blender (bpy + bmesh) del Estadio Romelio Martínez (1934, Barranquilla)
para Barranquilla · Arquitectura del tiempo (nivel L2).

Fuentes fotográficas (Wikimedia Commons):
- photo-1.jpg: José David Villalobos (PD-self) — vista exterior oblicua del
  pabellón art déco escalonado, torre esquinera con celosías perforadas,
  muro exterior curvo ocre y crema con pilastras, arquería baja, franja
  corrida de ventanales altos, cornisa, antepecho continuo de celosías déco,
  columnata superior bajo cubierta curva y reja perimetral de hierro negro.
- photo-2.jpg: Jdvillalobos (CC BY 3.0) — primer plano del pabellón déco:
  coronamiento escalonado con moldura ocre, celosías cuadradas y verticales
  con patrón geométrico en X + cuadro inscrito, loggia abierta con balcón
  volado de 4 módulos sobre ménsulas escalonadas y detalle estructural de la
  cubierta nervada de hormigón armado sobre columnas con cartelas.
- photo-3.jpg: Jdvillalobos (CC BY 3.0) — vista interior histórica (pre-reforma
  2010s) de la tribuna cubierta completa: cubierta curva continua en voladizo
  sobre 9 ejes de columnas, graderías escalonadas con bloques cromáticos
  (rojo, amarillo, verde bandera de Barranquilla), pasillos con barandas,
  antepecho superior de celosías caladas, cancha y pabellón déco a la derecha.
- photo-4.jpg: Hdedea (CC BY-SA 3.0) — referencia de perímetro exterior; los
  murales pictóricos de Carnaval NO se modelan como relieve 3D.

Convenciones:
- Unidades en metros; Blender +Z arriba -> glTF +Y arriba (export_yup=True).
- Quiralidad 100% fiel a la realidad (sin espejado):
  * Lado cancha / tribuna abierta mirando a Blender -Y -> glTF +Z (frontAxis="+z").
  * Pabellón Art Déco escalonado en el extremo derecho (+X), con su fachada
    esculpida de balcón volado y cresta escalonada mirando a +X.
  * Fachada exterior curva (muro ocre, pilastras crema, arquería, ventanal
    corrido, celosía continua y reja perimetral) mirando a Blender +Y -> glTF -Z.
  * Así, la vista 3/4 derecha (+X, -Y, +Z) coincide con photo-2 + photo-3 y
    la vista 3/4 posterior-derecha (+X, +Y, +Z) coincide exactamente con photo-1.
- Cada objeto de malla lleva exactamente un material PBR, transformación
  identidad, nombre semántico "estadio-romelio-martinez · <parte>" y
  extras {role, evidence}.

Uso:
  blender -b --factory-startup --python estadio-romelio-martinez.py -- <salida.glb> [--save-blend <archivo.blend>]
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Matrix, Vector

SLUG = "estadio-romelio-martinez"
DISPLAY_NAME = "Estadio Romelio Martínez"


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
    "estuco_crema":     ("#f0ebe0", 0.84, 0.02),  # pilares, pilastras, cornisas y pabellón déco
    "estuco_ocre":      ("#c7a052", 0.87, 0.02),  # paños ocres exteriores, franja y moldura déco
    "celosia_blanca":   ("#f6f3eb", 0.78, 0.02),  # celosías perforadas prefabricadas y muntins
    "hormigon_techo":   ("#b8b5ac", 0.88, 0.02),  # cubierta curva de hormigón, vigas y columnas
    "hormigon_osc":     ("#7a7870", 0.90, 0.02),  # plafón nervado, graderías y pasillos de concreto
    "hormigon_base":    ("#cfc9bc", 0.89, 0.02),  # zócalo, antepecho de cancha y basamentos
    "asiento_rojo":     ("#983d36", 0.86, 0.02),  # gradería pintada rojo bandera de Barranquilla
    "asiento_amarillo": ("#d6af3e", 0.86, 0.02),  # gradería pintada amarillo dorado
    "asiento_verde":    ("#2f614a", 0.86, 0.02),  # gradería pintada verde esmeralda
    "borde_techo":      ("#6b4536", 0.62, 0.28),  # remate metálico/botaguas del borde de cubierta
    "metal_reja":       ("#2a2e31", 0.44, 0.64),  # rejas de hierro forjado, portones y barandas
    "vidrio_osc":       ("#1e2b35", 0.18, 0.16),  # acristalamiento de ventanal corrido y vanos
    "muro_piedra":      ("#9e9483", 0.91, 0.02),  # murete y pilares de piedra del cerramiento
    "ladrillo_borde":   ("#a45940", 0.86, 0.02),  # remate de ladrillo sobre el murete de reja
    "cesped":           ("#557a41", 0.92, 0.01),  # césped de la cancha abreviada de contexto
    "linea_cal":        ("#f3f1e9", 0.84, 0.01),  # líneas blancas de demarcación de cancha
    "pista_tierra":     ("#b9ab92", 0.93, 0.01),  # franja de pista / borde de cancha
    "anden":            ("#b5afa2", 0.92, 0.01),  # andén curvo exterior de contexto
}


# ==============================================================================
# UTILIDADES BMESH CON GARANTÍA DE NORMALES Y TOPOLOGÍA LIMPIA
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
            "estuco_crema": "estuco crema",
            "estuco_ocre": "estuco ocre",
            "celosia_blanca": "celosía concreto",
            "hormigon_techo": "hormigón estructural",
            "hormigon_osc": "hormigón oscuro",
            "hormigon_base": "zócalo hormigón",
            "asiento_rojo": "gradería roja",
            "asiento_amarillo": "gradería amarilla",
            "asiento_verde": "gradería verde",
            "borde_techo": "borde metálico",
            "metal_reja": "hierro y barandas",
            "vidrio_osc": "vidrio oscuro",
            "muro_piedra": "basamento piedra",
            "ladrillo_borde": "remate ladrillo",
            "cesped": "césped",
            "linea_cal": "demarcación blanca",
            "pista_tierra": "borde de pista",
            "anden": "andén exterior",
        }

        objs = []
        for (part_name, mat_key, role, evidence), bm in self.buckets.items():
            # Cada primitiva ya entra cerrada con normales verificadas hacia afuera;
            # triangular sin soldar sólidos adyacentes evita caras internas no-manifold.
            bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')

            bad_faces = [f for f in bm.faces if not f.is_valid or f.calc_area() < 1e-6]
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
    """Copia un bmesh ya verificado dentro de `dst` (vmap indexado por objeto BMVert)."""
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


def _finalize_tmp(tmp, dst, smooth=None):
    """Asegura normales salientes consistentes en un sólido cerrado antes de fusionar."""
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    _merge_bmesh(dst, tmp, smooth=smooth)


def add_box(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, rot_x=0.0, rot_y=0.0, bevel=0.0):
    if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
        return
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=(sx, sy, sz), verts=tmp.verts)
    if bevel > 0.0:
        b = min(bevel, sx * 0.22, sy * 0.22, sz * 0.22)
        if b > 2e-3:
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
    _finalize_tmp(tmp, bm, smooth=False)


def add_cyl(bm, cx, cy, z0, z1, r_bot, r_top=None, segs=12, smooth=True):
    if r_top is None:
        r_top = r_bot
    if z1 - z0 <= 1e-4 or max(r_bot, r_top) <= 1e-4:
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
    _finalize_tmp(tmp, bm)


def add_beam_between(bm, p0, p1, width, height):
    """Viga o barra rectangular cerrada orientada entre los puntos 3D p0 y p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    length = d.length
    if length <= 1e-4 or width <= 1e-4 or height <= 1e-4:
        return
    dx = d.normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(dx.z) < 0.96 else Vector((0.0, 1.0, 0.0))
    dy = up_ref.cross(dx).normalized()
    dz = dx.cross(dy).normalized()
    mid = (v0 + v1) * 0.5
    rot = Matrix((
        (dx.x, dy.x, dz.x),
        (dx.y, dy.y, dz.y),
        (dx.z, dy.z, dz.z),
    ))
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=(length, width, height), verts=tmp.verts)
    bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=rot, verts=tmp.verts)
    bmesh.ops.translate(tmp, vec=mid, verts=tmp.verts)
    _finalize_tmp(tmp, bm, smooth=False)


# ==============================================================================
# SISTEMA DE COORDENADAS CURVO DE LA TRIBUNA + MARCO LOCAL DEL PABELLÓN
# ==============================================================================

# Arco suave de la tribuna (cóncavo hacia la cancha -Y, convexo hacia la calle +Y):
# - ARC_R = 82.0 m al eje del muro exterior de la tribuna.
# - 8 tramos estructurales de 4.10 m c/u (32.8 m) + voladizo izq. 2.8 m + pabellón 3.9 m ≈ 39.5 m.
ARC_CX = 0.25
ARC_R = 82.0
ARC_CY = 4.20 - ARC_R  # en theta=0, muro exterior en Y = +4.20

N_BAYS = 8
BAY_DTHETA = 4.10 / ARC_R  # 0.050 rad (~2.865°) por tramo
THETA_0 = -0.220           # eje columna 0 (izquierda, -X)
THETA_END = THETA_0 + N_BAYS * BAY_DTHETA  # +0.180 rad (unión con el pabellón déco)
THETA_WING_L = THETA_0 - (2.85 / ARC_R)    # extremo volado izquierdo de cubierta (photo-3!)


def arc_pt(theta, dr=0.0, z=0.0):
    """Punto 3D sobre el arco de la tribuna.
    theta crece hacia +X (pabellón); dr > 0 sale hacia la calle (+Y), dr < 0 entra a la cancha (-Y).
    """
    r = ARC_R + dr
    return (ARC_CX + r * math.sin(theta), ARC_CY + r * math.cos(theta), z)


def roof_z_top(dr):
    """Perfil parabólico curvo de la cubierta de hormigón armado (dr de -9.90 a +1.35)."""
    dr_f, dr_b = -9.90, 1.35
    u = max(0.0, min(1.0, (dr - dr_f) / (dr_b - dr_f)))
    # Alta en el borde volado hacia cancha (9.95 m), caída suave con arqueo hacia la calle (8.45 m)
    return 9.95 - 1.50 * u + 0.34 * 4.0 * u * (1.0 - u)


def add_arc_box(bm, theta, dr, cz, s_tan, s_rad, sz, bevel=0.0):
    """Caja alineada tangencialmente al arco de la tribuna en (theta, dr, cz)."""
    x, y, _ = arc_pt(theta, dr, cz)
    add_box(bm, x, y, cz, s_tan, s_rad, sz, rot_z=-theta, bevel=bevel)


def add_swept_arc_profile(bm, thetas, profile_rz, smooth_sides=False):
    """Barre un polígono cerrado 2D [(dr, z), ...] a lo largo de la secuencia `thetas`,
    cerrando ambas tapas extremas con garantía de normales hacia afuera.
    """
    n_t = len(thetas)
    n_p = len(profile_rz)
    if n_t < 2 or n_p < 3:
        return

    # Orientación antihoraria en el plano (dr, z)
    area = 0.0
    for j in range(n_p):
        r0, z0 = profile_rz[j]
        r1, z1 = profile_rz[(j + 1) % n_p]
        area += r0 * z1 - r1 * z0
    prof = list(profile_rz) if area > 0 else list(reversed(profile_rz))

    tmp = bmesh.new()
    rings = []
    for th in thetas:
        ring = [tmp.verts.new(arc_pt(th, dr, z)) for dr, z in prof]
        rings.append(ring)

    for i in range(n_t - 1):
        r_cur = rings[i]
        r_nxt = rings[i + 1]
        for j in range(n_p):
            nj = (j + 1) % n_p
            f = tmp.faces.new((r_cur[j], r_cur[nj], r_nxt[nj], r_nxt[j]))
            f.smooth = smooth_sides

    # Tapas extremas (triangulación segura para polígonos potencialmente no convexos)
    tmp.faces.new(list(reversed(rings[0]))).smooth = False
    tmp.faces.new(rings[-1]).smooth = False
    _finalize_tmp(tmp, bm)


def add_arc_quad_wall(bm, th0, th1, dr0, dr1, z0, z1, segs=4, smooth=False):
    """Franja prismática curva cerrada entre [th0..th1], [dr0..dr1], [z0..z1]."""
    if th1 <= th0 + 1e-6 or dr1 <= dr0 + 1e-5 or z1 <= z0 + 1e-5:
        return
    thetas = [th0 + (th1 - th0) * (i / segs) for i in range(segs + 1)]
    prof = [(dr0, z0), (dr1, z0), (dr1, z1), (dr0, z1)]
    add_swept_arc_profile(bm, thetas, prof, smooth_sides=smooth)


class LocalFrame:
    """Marco rígido local (u, v, z) -> mundo (x, y, z) para el Pabellón Art Déco."""

    def __init__(self, ox, oy, rot_z):
        self.ox = ox
        self.oy = oy
        self.rot_z = rot_z
        self.cs = math.cos(rot_z)
        self.sn = math.sin(rot_z)

    def pt(self, u, v, z):
        wx = self.ox + u * self.cs - v * self.sn
        wy = self.oy + u * self.sn + v * self.cs
        return (wx, wy, z)

    def box(self, bm, u0, u1, v0, v1, z0, z1, bevel=0.0):
        cu = (u0 + u1) * 0.5
        cv = (v0 + v1) * 0.5
        cz = (z0 + z1) * 0.5
        su, sv, sz = abs(u1 - u0), abs(v1 - v0), abs(z1 - z0)
        wx, wy, wz = self.pt(cu, cv, cz)
        add_box(bm, wx, wy, wz, su, sv, sz, rot_z=self.rot_z, bevel=bevel)

    def box_rot_local(self, bm, cu, cv, cz, su, sv, sz, rx=0.0, ry=0.0, rz=0.0):
        """Caja con rotación local adicional (útil para diagonales de celosías)."""
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=(su, sv, sz), verts=tmp.verts)
        if abs(rx) > 1e-7:
            bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(rx, 3, 'X'), verts=tmp.verts)
        if abs(ry) > 1e-7:
            bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(ry, 3, 'Y'), verts=tmp.verts)
        if abs(rz) > 1e-7:
            bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(rz, 3, 'Z'), verts=tmp.verts)
        bmesh.ops.translate(tmp, vec=(cu, cv, cz), verts=tmp.verts)
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(self.rot_z, 3, 'Z'), verts=tmp.verts)
        bmesh.ops.translate(tmp, vec=(self.ox, self.oy, 0.0), verts=tmp.verts)
        _finalize_tmp(tmp, bm, smooth=False)


# ==============================================================================
# MOTIVO ART DÉCO DOCUMENTADO: CELOSÍA PERFORADA EN X + CUADRO INSCRITO (photo-1/2)
# ==============================================================================

def add_deco_celosia_panel(bm, origin_xyz, axis_w, axis_n, w, h, depth=0.14,
                           frame_t=0.055, bar_t=0.044):
    """Construye una placa cuadrada/rectangular perforada de celosía Art Déco del
    Estadio Romelio Martínez (photo-1/2): marco exterior + aspa diagonal en X +
    cuadro interior concéntrico, con profundidades escalonadas para evitar
    coplanaridad (0 z-fighting, 0 normales invertidas).

    origin_xyz: centro 3D de la placa.
    axis_w: vector unitario horizontal en el plano de la placa.
    axis_n: vector unitario normal saliente al plano de la placa.
    """
    aw = Vector(axis_w).normalized()
    an = Vector(axis_n).normalized()
    az = Vector((0.0, 0.0, 1.0))
    c = Vector(origin_xyz)

    def place_bar(dw, dn, dz, sw, sn, sz, tilt_in_plane=0.0):
        # Construye caja en el plano (aw, an, az) con inclinación opcional en el plano (aw, az)
        ca, sa = math.cos(tilt_in_plane), math.sin(tilt_in_plane)
        ex = aw * ca + az * sa
        ey = an
        ez = -aw * sa + az * ca
        rot = Matrix((
            (ex.x, ey.x, ez.x),
            (ex.y, ey.y, ez.y),
            (ex.z, ey.z, ez.z),
        ))
        pos = c + aw * dw + an * dn + az * dz
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=(sw, sn, sz), verts=tmp.verts)
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=rot, verts=tmp.verts)
        bmesh.ops.translate(tmp, vec=pos, verts=tmp.verts)
        _finalize_tmp(tmp, bm, smooth=False)

    iw = max(0.08, w - 2.0 * frame_t)
    ih = max(0.08, h - 2.0 * frame_t)

    # 1. Marco perimetral exterior (profundidad completa)
    place_bar(0.0, 0.0, +(h - frame_t) * 0.5, w, depth, frame_t)
    place_bar(0.0, 0.0, -(h - frame_t) * 0.5, w, depth, frame_t)
    place_bar(-(w - frame_t) * 0.5, 0.0, 0.0, frame_t, depth, ih)
    place_bar(+(w - frame_t) * 0.5, 0.0, 0.0, frame_t, depth, ih)

    # 2. Cuadro interior concéntrico (~54% del vano interior, profundidad 86%)
    d_sq = depth * 0.86
    sq_w = iw * 0.54
    sq_h = ih * 0.54
    place_bar(0.0, 0.0, +(sq_h - bar_t) * 0.5, sq_w, d_sq, bar_t)
    place_bar(0.0, 0.0, -(sq_h - bar_t) * 0.5, sq_w, d_sq, bar_t)
    place_bar(-(sq_w - bar_t) * 0.5, 0.0, 0.0, bar_t, d_sq, max(0.04, sq_h - 2.0 * bar_t))
    place_bar(+(sq_w - bar_t) * 0.5, 0.0, 0.0, bar_t, d_sq, max(0.04, sq_h - 2.0 * bar_t))

    # 3. Aspa diagonal en X (dos barras cruzadas, profundidad 72% para cruce limpio)
    d_x = depth * 0.72
    diag_len = math.hypot(iw, ih) * 0.96
    ang = math.atan2(ih, iw)
    place_bar(0.0, 0.0, 0.0, diag_len, d_x, bar_t, tilt_in_plane=+ang)
    place_bar(0.0, 0.0, 0.0, diag_len, d_x * 0.90, bar_t, tilt_in_plane=-ang)


# ==============================================================================
# 1. CUBIERTA CURVA VOLADA EN HORMIGÓN ARMADO + COSTILLAS + COLUMNATA (photo-2/3)
# ==============================================================================

def build_grandstand_roof_and_structure(pc):
    p_roof = "Cubierta curva en voladizo de la tribuna"
    bm_top = pc.get(p_roof, "hormigon_techo", "building", "documented")
    bm_sof = pc.get(p_roof, "hormigon_osc", "building", "documented")
    bm_rim = pc.get(p_roof, "borde_techo", "building", "documented")

    # 1A. Cáscara curva parabólica continua de hormigón armado (32 tramos suaves)
    n_seg_th = 32
    thetas = [THETA_WING_L + (THETA_END - THETA_WING_L) * (i / n_seg_th) for i in range(n_seg_th + 1)]
    dr_samples = [-9.90 + (1.35 - (-9.90)) * (k / 10.0) for k in range(11)]
    slab_t = 0.20

    # Perfil cerrado de la cáscara parabólica (borde superior + borde inferior)
    shell_prof = [(dr, roof_z_top(dr)) for dr in dr_samples]
    shell_prof += [(dr, roof_z_top(dr) - slab_t) for dr in reversed(dr_samples)]
    add_swept_arc_profile(bm_top, thetas, shell_prof, smooth_sides=True)

    # Remate metálico/botaguas oscuro continuo en los bordes (photo-2 borde superior!)
    for dr_edge, w_edge in ((-9.86, 0.16), (1.31, 0.16)):
        zt = roof_z_top(dr_edge)
        rim_prof = [
            (dr_edge - w_edge * 0.5, zt - 0.02),
            (dr_edge + w_edge * 0.5, zt - 0.02),
            (dr_edge + w_edge * 0.5, zt + 0.09),
            (dr_edge - w_edge * 0.5, zt + 0.09),
        ]
        add_swept_arc_profile(bm_rim, thetas, rim_prof, smooth_sides=True)

    # Viga de borde gruesa al encuentro con el pabellón (photo-2: viga de hormigón escalonada!)
    # Se extiende exactamente hasta THETA_END + 0.0005 para empotrarse limpia en la cara u=0 del pabellón
    fascia_prof = [
        (-9.88, roof_z_top(-9.88) - 0.04),
        (-9.88, roof_z_top(-9.88) - 0.56),
        (-6.80, roof_z_top(-6.80) - 0.72),
        (-6.75, roof_z_top(-6.75) - 0.84),
        (-4.85, roof_z_top(-4.85) - 0.94),
        (-3.65, roof_z_top(-3.65) - 0.94),
        (-0.80, roof_z_top(-0.80) - 0.78),
        (1.32,  roof_z_top(1.32) - 0.42),
        (1.32,  roof_z_top(1.32) - 0.04),
    ]
    add_swept_arc_profile(bm_top, [THETA_END - 0.0055, THETA_END + 0.0005], fascia_prof, smooth_sides=False)
    # Juntas sutiles de dilatación / nervaduras bajas sobre el extradós de la cubierta curva
    for i_j in range(1, N_BAYS):
        tj = THETA_0 + i_j * BAY_DTHETA
        jt_prof = [(dr, roof_z_top(dr) + 0.045) for dr in dr_samples[::2]]
        jt_prof += [(dr, roof_z_top(dr) - 0.02) for dr in reversed(dr_samples[::2])]
        add_swept_arc_profile(bm_sof, [tj - 0.0009, tj + 0.0009], jt_prof, smooth_sides=False)
    # Remate botaguas en el borde extremo izquierdo (voladizo libre)
    th_tip = [THETA_WING_L, THETA_WING_L + 0.0025]
    tip_prof = [(dr, roof_z_top(dr) + 0.08) for dr in dr_samples[::2]]
    tip_prof += [(dr, roof_z_top(dr) - 0.24) for dr in reversed(dr_samples[::2])]
    add_swept_arc_profile(bm_rim, th_tip, tip_prof, smooth_sides=False)

    # 1B. Correas y vigas longitudinales continuas bajo la cáscara (photo-2 plafón nervado!)
    # Viga longitudinal principal sobre el eje de columnas intermedias (dr = -4.25)
    z_mg = roof_z_top(-4.25) - slab_t
    mg_prof = [(-4.46, z_mg - 0.56), (-4.04, z_mg - 0.56), (-4.04, z_mg + 0.02), (-4.46, z_mg + 0.02)]
    add_swept_arc_profile(bm_sof, thetas, mg_prof, smooth_sides=False)

    # Viga longitudinal trasera sobre la columnata exterior (dr = 0.0)
    z_rg = roof_z_top(0.0) - slab_t
    rg_prof = [(-0.20, z_rg - 0.42), (0.20, z_rg - 0.42), (0.20, z_rg + 0.02), (-0.20, z_rg + 0.02)]
    add_swept_arc_profile(bm_sof, thetas, rg_prof, smooth_sides=False)

    # 4 correas longitudinales paralelas conformando el casetonado estructural (photo-2)
    for dr_p in (-8.30, -6.30, -2.50, -1.20):
        zp = roof_z_top(dr_p) - slab_t
        p_prof = [(dr_p - 0.11, zp - 0.26), (dr_p + 0.11, zp - 0.26),
                  (dr_p + 0.11, zp + 0.02), (dr_p - 0.11, zp + 0.02)]
        add_swept_arc_profile(bm_sof, thetas, p_prof, smooth_sides=False)

    # 1C. 9 Costillas transversales estructurales acarteladas + 18 Columnas (doble columnata!)
    p_cols = "Columnata y costillas estructurales de la tribuna"
    bm_col = pc.get(p_cols, "hormigon_techo", "building", "documented")
    bm_col_dk = pc.get(p_cols, "hormigon_osc", "building", "documented")
    bm_col_cr = pc.get(p_cols, "estuco_crema", "building", "documented")

    for i in range(N_BAYS + 1):
        th = THETA_0 + i * BAY_DTHETA

        # Costilla transversal acartelada desde voladizo frontal hasta alero exterior
        # En i == N_BAYS la gran viga de cierre de hormigón visto (fascia_prof) cumple esta función sin solaparse
        if i < N_BAYS:
            rib_w = 0.34 / ARC_R
            rib_thetas = [th - rib_w * 0.5, th + rib_w * 0.5]
            rib_prof = [
                (-9.65, roof_z_top(-9.65) - slab_t + 0.02),
                (-9.65, roof_z_top(-9.65) - slab_t - 0.24),
                (-6.50, roof_z_top(-6.50) - slab_t - 0.46),
                (-4.65, roof_z_top(-4.65) - slab_t - 0.68),
                (-3.85, roof_z_top(-3.85) - slab_t - 0.68),
                (-0.45, roof_z_top(-0.45) - slab_t - 0.48),
                (1.18,  roof_z_top(1.18) - slab_t - 0.26),
                (1.18,  roof_z_top(1.18) - slab_t + 0.02),
            ]
            add_swept_arc_profile(bm_col_dk, rib_thetas, rib_prof, smooth_sides=False)

        # Columna intermedia principal (dr = -4.25, emerge desde la gradería media!)
        # La última línea (i == N_BAYS) queda embebida en el borde del pabellón; mantenemos i=0..7 libres + i=8 adosada
        z_col_top = roof_z_top(-4.25) - slab_t - 0.56
        z_col_bot = 2.60  # anclada dentro de la gradería maciza
        add_arc_box(bm_col, th, -4.25, (z_col_bot + z_col_top) * 0.5,
                    0.46, 0.52, z_col_top - z_col_bot, bevel=0.04)
        # Cartelas escalonadas Art Déco en la cabeza de cada columna (photo-2!)
        add_arc_box(bm_col_dk, th, -4.25, z_col_top - 0.14, 0.88, 0.94, 0.28)
        add_arc_box(bm_col_dk, th, -4.25, z_col_top - 0.34, 0.64, 0.70, 0.18)
        # Basamento/pedestal de columna sobre la grada
        add_arc_box(bm_col_dk, th, -4.25, 3.15, 0.58, 0.64, 0.42)

        # Columna trasera de la galería alta (dr = 0.0, sobre los machones de la celosía, photo-1!)
        if i < N_BAYS:
            z_rc_bot = 7.12
            z_rc_top = roof_z_top(0.0) - slab_t - 0.40
            add_arc_box(bm_col_cr, th, 0.0, (z_rc_bot + z_rc_top) * 0.5,
                        0.40, 0.40, z_rc_top - z_rc_bot, bevel=0.02)
            # Cartela superior bajo la viga del alero (photo-1)
            add_arc_box(bm_col, th, 0.18, z_rc_top - 0.12, 0.48, 0.86, 0.24)


# ==============================================================================
# 2. GRADERÍAS ESCALONADAS, COLORES BARRANQUILLA, PASILLOS Y BARANDAS (photo-3)
# ==============================================================================

def build_bleachers_and_seating(pc):
    p_grad = "Graderías escalonadas de hormigón y asientos históricos"
    bm_con = pc.get(p_grad, "hormigon_osc", "building", "documented")
    bm_bas = pc.get(p_grad, "hormigon_base", "building", "documented")
    bm_red = pc.get(p_grad, "asiento_rojo", "building", "documented")
    bm_yel = pc.get(p_grad, "asiento_amarillo", "building", "documented")
    bm_grn = pc.get(p_grad, "asiento_verde", "building", "documented")
    bm_met = pc.get("Barandas metálicas de gradería y pasillos", "metal_reja", "building", "documented")

    # Ángulo útil de la gradería (desde 1.0 m a la izq. de Col 0 hasta el pabellón)
    th_g0 = THETA_0 - (1.05 / ARC_R)
    th_g1 = THETA_END
    n_seg = 28
    g_thetas = [th_g0 + (th_g1 - th_g0) * (k / n_seg) for k in range(n_seg + 1)]

    # 2A. Muro antepecho frontal de separación con la cancha (Z = 0.0 .. 1.05 m, photo-3)
    add_arc_quad_wall(bm_bas, th_g0, th_g1, -9.00, -8.65, 0.0, 1.04, segs=n_seg)
    add_arc_quad_wall(bm_bas, th_g0, th_g1, -9.05, -8.60, 1.04, 1.12, segs=n_seg)

    # 2B. Cuerpo estructural inclinado bajo las graderías (cierre macizo hasta Z = 0.0)
    n_tiers = 13
    dr_start = -8.65
    dr_end = -1.15
    z_start = 0.95
    tier_d = (dr_end - dr_start) / n_tiers  # ~0.577 m
    tier_h = 0.35                           # altura por grada -> Z_top = 0.95 + 13*0.35 = 5.50 m
    z_top_walk = z_start + n_tiers * tier_h

    # Perfil escalonado continuo de hormigón (de dr_start a dr = -0.22 incluyendo pasillo superior)
    bleach_prof = [(dr_start, 0.0), (-0.22, 0.0), (-0.22, z_top_walk), (dr_end, z_top_walk)]
    for t in range(n_tiers - 1, -1, -1):
        r0 = dr_start + t * tier_d
        r1 = r0 + tier_d
        zt = z_start + t * tier_h
        bleach_prof.append((r1, zt))
        bleach_prof.append((r0, zt))
    add_swept_arc_profile(bm_con, g_thetas, bleach_prof, smooth_sides=False)

    # Muro lateral izquierdo escalonado de cierre de la gradería (photo-3 izquierda)
    end_th = [th_g0 - (0.30 / ARC_R), th_g0]
    wall_l_prof = [(dr_start - 0.35, 0.0), (-0.20, 0.0), (-0.20, z_top_walk + 0.95),
                   (dr_end, z_top_walk + 0.95), (dr_start - 0.35, 1.40)]
    add_swept_arc_profile(bm_bas, end_th, wall_l_prof, smooth_sides=False)

    # 2C. 4 Bloques cromáticos de graderías (Rojo - Amarillo - Verde bandera de Barranquilla, photo-3!)
    # Cada bloque cubre 2 tramos estructurales, separado por 3 pasillos escalonados de 1.15 m
    aisle_half = 0.58 / ARC_R
    sector_bounds = [
        (THETA_0 - (0.60 / ARC_R), THETA_0 + 2 * BAY_DTHETA - aisle_half),
        (THETA_0 + 2 * BAY_DTHETA + aisle_half, THETA_0 + 4 * BAY_DTHETA - aisle_half),
        (THETA_0 + 4 * BAY_DTHETA + aisle_half, THETA_0 + 6 * BAY_DTHETA - aisle_half),
        (THETA_0 + 6 * BAY_DTHETA + aisle_half, THETA_0 + 8 * BAY_DTHETA - (0.95 / ARC_R)),
    ]

    for s_th0, s_th1 in sector_bounds:
        s_span = s_th1 - s_th0
        # Franja central verde (tiers 4, 5, 6 en el 52% central de cada sector, photo-3!)
        g_th0 = s_th0 + s_span * 0.24
        g_th1 = s_th1 - s_span * 0.24
        for t in range(n_tiers):
            r0 = dr_start + t * tier_d + 0.06
            r1 = r0 + tier_d - 0.14
            zb = z_start + t * tier_h
            zt = zb + 0.11  # banco de concreto pintado sobre la grada

            if t <= 2 or t >= 9:
                # Hileras inferiores y superiores en rojo barranquillero
                add_arc_quad_wall(bm_red, s_th0, s_th1, r0, r1, zb, zt, segs=4)
            elif 4 <= t <= 6:
                # Hileras centrales: amarillo a ambos lados y verde al centro
                add_arc_quad_wall(bm_yel, s_th0, g_th0 - 0.001, r0, r1, zb, zt, segs=2)
                add_arc_quad_wall(bm_grn, g_th0, g_th1, r0, r1, zb, zt, segs=3)
                add_arc_quad_wall(bm_yel, g_th1 + 0.001, s_th1, r0, r1, zb, zt, segs=2)
            else:
                # Hileras intermedias (3, 7, 8) en amarillo dorado
                add_arc_quad_wall(bm_yel, s_th0, s_th1, r0, r1, zb, zt, segs=4)

    # 2D. Escalones intermedios y barandas metálicas tubulares en pasillos y respaldo (photo-2/3)
    aisle_thetas = [
        THETA_0 + 2 * BAY_DTHETA,
        THETA_0 + 4 * BAY_DTHETA,
        THETA_0 + 6 * BAY_DTHETA,
        THETA_END - (0.48 / ARC_R),
    ]
    for a_th in aisle_thetas:
        # Baranda metálica inclinada central del pasillo con parales cada 2 gradas
        p_bot = arc_pt(a_th, dr_start + 0.30, z_start + 0.92)
        p_top = arc_pt(a_th, dr_end - 0.20, z_top_walk + 0.92)
        add_beam_between(bm_met, p_bot, p_top, 0.048, 0.048)
        p_bot_m = arc_pt(a_th, dr_start + 0.30, z_start + 0.50)
        p_top_m = arc_pt(a_th, dr_end - 0.20, z_top_walk + 0.50)
        add_beam_between(bm_met, p_bot_m, p_top_m, 0.032, 0.032)
        for k in range(0, n_tiers + 1, 2):
            dr_k = dr_start + k * tier_d + 0.12
            z_k = z_start + k * tier_h
            x_k, y_k, _ = arc_pt(a_th, dr_k, z_k)
            add_box(bm_met, x_k, y_k, z_k + 0.46, 0.042, 0.042, 0.94, rot_z=-a_th)

    # Baranda metálica superior de seguridad a lo largo del pasillo trasero interno (dr = -0.35)
    z_rail_top = z_top_walk + 1.02
    z_rail_mid = z_top_walk + 0.54
    for i in range(n_seg):
        ta = g_thetas[i]
        tb = g_thetas[i + 1]
        add_beam_between(bm_met, arc_pt(ta, -0.36, z_rail_top), arc_pt(tb, -0.36, z_rail_top), 0.045, 0.045)
        add_beam_between(bm_met, arc_pt(ta, -0.36, z_rail_mid), arc_pt(tb, -0.36, z_rail_mid), 0.032, 0.032)
    for k in range(0, n_seg + 1, 2):
        tk = g_thetas[k]
        xk, yk, _ = arc_pt(tk, -0.36, z_top_walk)
        add_box(bm_met, xk, yk, z_top_walk + 0.51, 0.04, 0.04, 1.02, rot_z=-tk)


# ==============================================================================
# 3. FACHADA EXTERIOR CURVA OCRE Y CREMA, ARQUERÍA, VENTANAL Y CELOSÍA (photo-1)
# ==============================================================================

def build_curved_exterior_facade(pc):
    p_wall = "Fachada exterior curva ocre y crema de la tribuna"
    bm_cr = pc.get(p_wall, "estuco_crema", "building", "documented")
    bm_oc = pc.get(p_wall, "estuco_ocre", "building", "documented")
    bm_bs = pc.get(p_wall, "hormigon_base", "building", "documented")
    bm_gl = pc.get(p_wall, "vidrio_osc", "building", "documented")
    bm_mu = pc.get(p_wall, "celosia_blanca", "building", "documented")
    bm_me = pc.get("Portones metálicos y accesos de la tribuna", "metal_reja", "building", "documented")

    p_cel = "Celosía continua perforada de la galería superior"
    bm_cel = pc.get(p_cel, "celosia_blanca", "building", "documented")
    bm_cel_cr = pc.get(p_cel, "estuco_crema", "building", "documented")

    # Cierre lateral izquierdo del muro exterior
    th_w0 = THETA_0 - (0.35 / ARC_R)
    th_w1 = THETA_END

    # Zócalo continuo inferior (Z = 0.0 .. 0.36 m) y fajas horizontales crema
    add_arc_quad_wall(bm_bs, th_w0, th_w1, -0.24, 0.28, 0.0, 0.36, segs=24)
    # Banda horizontal crema entre arquería baja y ventanal corrido (Z = 2.45 .. 2.75 m)
    add_arc_quad_wall(bm_cr, th_w0, th_w1, -0.22, 0.26, 2.45, 2.75, segs=24)
    # Dintel corrido crema sobre el ventanal corrido (Z = 3.55 .. 3.85 m)
    add_arc_quad_wall(bm_cr, th_w0, th_w1, -0.22, 0.26, 3.55, 3.85, segs=24)
    # Cornisa exterior proyectada bajo la celosía continua (Z = 5.65 .. 6.10 m, photo-1!)
    add_arc_quad_wall(bm_cr, th_w0, th_w1, -0.24, 0.34, 5.65, 5.95, segs=24)
    add_arc_quad_wall(bm_cr, th_w0, th_w1, -0.24, 0.44, 5.95, 6.10, segs=24)

    # Por cada uno de los 8 tramos estructurales de la fachada curva (photo-1!):
    for b in range(N_BAYS):
        th_a = THETA_0 + b * BAY_DTHETA
        th_b = th_a + BAY_DTHETA
        th_m = (th_a + th_b) * 0.5

        # Pilastras estructurales crema sobresalientes (eje izquierdo de cada tramo)
        add_arc_box(bm_cr, th_a, 0.08, 2.85, 0.54, 0.46, 5.70)
        add_arc_box(bm_bs, th_a, 0.12, 0.36, 0.64, 0.54, 0.72)

        # Margen interior entre caras de pilastras
        m_th = 0.27 / ARC_R
        t0 = th_a + m_th
        t1 = th_b - m_th
        t_mid = (t0 + t1) * 0.5

        # 3A. NIVEL INFERIOR (Z = 0.36 .. 2.45 m): Arquería rítmica de 2 vanos arqueados por tramo!
        # Tramos 3 y 6 (accesos de espectadores): portal rehundido con portón de hierro forjado!
        is_entrance_bay = (b in (3, 6))
        # Parteluz central crema dividiendo los dos arcos del tramo
        add_arc_box(bm_cr, t_mid, 0.08, 1.40, 0.34, 0.42, 2.12)

        for sub in range(2):
            st0 = t0 if sub == 0 else (t_mid + 0.17 / ARC_R)
            st1 = (t_mid - 0.17 / ARC_R) if sub == 0 else t1
            stm = (st0 + st1) * 0.5
            span_m = (st1 - st0) * ARC_R

            # Arco de medio punto / rebajado suave con enjuta limpia en curva (photo-1 / photo-4!)
            n_arch = 12
            z_spring = 1.92
            arch_rise = 0.44
            # Construir enjuta curva continua sobre el arco con perfil suavizado
            half_th = (st1 - st0) * 0.5
            for k in range(n_arch):
                a0 = math.pi * (k / n_arch)
                a1 = math.pi * ((k + 1) / n_arch)
                # Ordenado de izquierda (a=pi) a derecha (a=0) -> cos va de -1 a +1
                ta0 = stm - half_th * math.cos(a0)
                ta1 = stm - half_th * math.cos(a1)
                za0 = z_spring + arch_rise * math.sin(a0)
                za1 = z_spring + arch_rise * math.sin(a1)
                # Prisma trapezoidal limpio cerrando la enjuta sobre el intradós curvo
                tmp = bmesh.new()
                p_in_00 = tmp.verts.new(arc_pt(ta0, 0.06, za0))
                p_in_10 = tmp.verts.new(arc_pt(ta1, 0.06, za1))
                p_in_11 = tmp.verts.new(arc_pt(ta1, 0.06, 2.46))
                p_in_01 = tmp.verts.new(arc_pt(ta0, 0.06, 2.46))
                p_out_00 = tmp.verts.new(arc_pt(ta0, 0.25, za0))
                p_out_10 = tmp.verts.new(arc_pt(ta1, 0.25, za1))
                p_out_11 = tmp.verts.new(arc_pt(ta1, 0.25, 2.46))
                p_out_01 = tmp.verts.new(arc_pt(ta0, 0.25, 2.46))
                tmp.faces.new((p_out_00, p_out_10, p_out_11, p_out_01)).smooth = False
                tmp.faces.new((p_in_10, p_in_00, p_in_01, p_in_11)).smooth = False
                tmp.faces.new((p_in_00, p_in_10, p_out_10, p_out_00)).smooth = True
                tmp.faces.new((p_out_01, p_out_11, p_in_11, p_in_01)).smooth = False
                tmp.faces.new((p_in_00, p_out_00, p_out_01, p_in_01)).smooth = False
                tmp.faces.new((p_out_10, p_in_10, p_in_11, p_out_11)).smooth = False
                _finalize_tmp(tmp, bm_cr)
                # Moldura fina de arquivolta siguiendo la curva del arco
                p_m0 = arc_pt(ta0, 0.265, za0)
                p_m1 = arc_pt(ta1, 0.265, za1)
                add_beam_between(bm_cr, p_m0, p_m1, 0.055, 0.065)

            if is_entrance_bay and sub == 1:
                # Vano profundo de acceso con portón doble de hierro forjado (metal PBR!)
                add_arc_quad_wall(bm_gl, st0, st1, -0.22, -0.08, 0.0, 2.42, segs=2)
                # Marco y barrotes del portón doble metálico
                add_arc_box(bm_me, stm, 0.12, 2.15, span_m - 0.06, 0.05, 0.06)
                add_arc_box(bm_me, stm, 0.12, 1.10, span_m - 0.06, 0.05, 0.05)
                add_arc_box(bm_me, stm, 0.12, 0.22, span_m - 0.06, 0.05, 0.06)
                n_bars = 9
                for kb in range(n_bars):
                    tb = st0 + (st1 - st0) * ((kb + 0.5) / n_bars)
                    add_arc_box(bm_me, tb, 0.12, 1.15, 0.032, 0.035, 2.10)
            else:
                # Paño rehundido de estuco ocre (photo-1!)
                add_arc_quad_wall(bm_oc, st0, st1, -0.18, 0.08, 0.36, 2.44, segs=2)

        # 3B. VENTANAL CORRIDO MULTI-CUADRO (Z = 2.75 .. 3.55 m, photo-1!)
        add_arc_quad_wall(bm_gl, t0, t1, -0.16, 0.04, 2.75, 3.55, segs=3)
        # Retícula blanca de carpintería (2 filas x 10 columnas por tramo, photo-1)
        add_arc_quad_wall(bm_mu, t0, t1, 0.04, 0.12, 3.13, 3.17, segs=3)
        add_arc_quad_wall(bm_mu, t0, t1, 0.04, 0.12, 2.75, 2.80, segs=3)
        add_arc_quad_wall(bm_mu, t0, t1, 0.04, 0.12, 3.50, 3.55, segs=3)
        n_mull = 10
        for km in range(1, n_mull):
            tm = t0 + (t1 - t0) * (km / n_mull)
            add_arc_box(bm_mu, tm, 0.08, 3.15, 0.038, 0.08, 0.80)

        # 3C. GRAN PAÑO OCRE SUPERIOR con esquinas escalonadas Art Déco (Z = 3.85 .. 5.65 m, photo-1!)
        add_arc_quad_wall(bm_oc, t0, t1, -0.20, 0.08, 3.85, 5.65, segs=3)
        # Escalonamiento Art Déco sutil en ambas esquinas superiores del recuadro crema (photo-1!)
        for side_s in (-1, 1):
            for step_k, (sw, sh) in enumerate([(0.34, 0.12), (0.20, 0.24), (0.10, 0.36)]):
                ts = (t0 + (sw * 0.5) / ARC_R) if side_s == -1 else (t1 - (sw * 0.5) / ARC_R)
                add_arc_box(bm_cr, ts, 0.16, 5.65 - sh * 0.5, sw, 0.18, sh)

        # 3D. ANTEPECHO CONTINUO DE CELOSÍA PERFORADA ART DÉCO (Z = 6.10 .. 7.15 m, photo-1 & photo-3!)
        # Machón principal de esquina de tramo (soporta la columna trasera superior)
        add_arc_box(bm_cel_cr, th_a, 0.02, 6.64, 0.52, 0.44, 1.08)
        add_arc_box(bm_cel_cr, th_a, 0.02, 7.20, 0.58, 0.50, 0.08)
        # Machón intermedio al centro del tramo (como en photo-1: 2 paneles + machón + 2 paneles!)
        add_arc_box(bm_cel_cr, th_m, 0.02, 6.64, 0.34, 0.32, 1.08)
        add_arc_box(bm_cel_cr, th_m, 0.02, 7.20, 0.40, 0.38, 0.08)

        # Riel inferior y pasamanos superior de la balaustrada calada
        add_arc_quad_wall(bm_cel_cr, t0, t1, -0.10, 0.14, 6.10, 6.24, segs=3)
        add_arc_quad_wall(bm_cel_cr, t0, t1, -0.12, 0.16, 7.06, 7.18, segs=3)

        # 4 módulos perforados de celosía en X + cuadro por tramo (32 módulos totales!)
        sub_bays = [
            (th_a + 0.26 / ARC_R, th_m - 0.17 / ARC_R),
            (th_m + 0.17 / ARC_R, th_b - 0.26 / ARC_R),
        ]
        for sb0, sb1 in sub_bays:
            sb_m = (sb0 + sb1) * 0.5
            # Pequeño parteluz central entre los 2 cuadros de cada sub-tramo
            add_arc_box(bm_cel_cr, sb_m, 0.02, 6.65, 0.10, 0.18, 0.84)
            for p_idx in range(2):
                pa = sb0 if p_idx == 0 else (sb_m + 0.05 / ARC_R)
                pb = (sb_m - 0.05 / ARC_R) if p_idx == 0 else sb1
                pm = (pa + pb) * 0.5
                pw = (pb - pa) * ARC_R - 0.02
                cx, cy, _ = arc_pt(pm, 0.02, 6.65)
                aw = (math.cos(pm), -math.sin(pm), 0.0)
                an = (math.sin(pm), math.cos(pm), 0.0)
                add_deco_celosia_panel(bm_cel, (cx, cy, 6.65), aw, an,
                                       w=pw, h=0.80, depth=0.14, frame_t=0.05, bar_t=0.042)

    # Cierre final izquierdo de la balaustrada calada
    add_arc_box(bm_cel_cr, THETA_0, 0.02, 6.64, 0.54, 0.46, 1.08)


# ==============================================================================
# 4. PABELLÓN ART DÉCO ESCALONADO Y TORRE ESQUINERA (photo-1, photo-2, photo-3)
# ==============================================================================

def build_art_deco_pavilion(pc):
    p_pav = "Pabellón Art Déco escalonado y torre lateral"
    bm_cr = pc.get(p_pav, "estuco_crema", "building", "documented")
    bm_oc = pc.get(p_pav, "estuco_ocre", "building", "documented")
    bm_bs = pc.get(p_pav, "hormigon_base", "building", "documented")
    bm_dk = pc.get(p_pav, "hormigon_osc", "building", "documented")
    bm_gl = pc.get(p_pav, "vidrio_osc", "building", "documented")
    bm_me = pc.get("Portones metálicos y accesos de la tribuna", "metal_reja", "building", "documented")

    p_cel = "Celosías perforadas y balcón volado del pabellón déco"
    bm_cel = pc.get(p_cel, "celosia_blanca", "building", "documented")
    bm_cel_cr = pc.get(p_cel, "estuco_crema", "building", "documented")
    bm_cel_oc = pc.get(p_cel, "estuco_ocre", "building", "documented")

    # Marco local anclado exactamente al extremo +X de la tribuna (THETA_END, dr = 0)
    ox, oy, _ = arc_pt(THETA_END, 0.0, 0.0)
    F = LocalFrame(ox, oy, -THETA_END)

    # Dimensiones fieles a photo-1 & photo-2:
    # u ∈ [0.0, 3.90] (ancho saliente desde el remate de la tribuna hacia +X)
    # v ∈ [-7.35, +0.95] (profundidad = 8.30 m: de -7.35 lado cancha a +0.95 esquina calle)
    U0, U1 = 0.0, 3.90
    V_FLD, V_STR = -7.35, 0.95

    # Vectores unitarios de las 3 caras expuestas del pabellón (para celosías 3D)
    cs, sn = F.cs, F.sn
    # +u (normal fachada principal del pabellón), +v (normal cara calle), -v (normal cara cancha)
    vec_u = (cs, sn, 0.0)
    vec_v = (-sn, cs, 0.0)
    vec_neg_v = (sn, -cs, 0.0)
    vec_neg_u = (-cs, -sn, 0.0)

    def place_pav_celosia(bm_target, cu, cv, cz, face, w, h, depth=0.14, frame_t=0.052, bar_t=0.042):
        wx, wy, wz = F.pt(cu, cv, cz)
        if face == "+u":
            aw, an = vec_v, vec_u
        elif face == "+v":
            aw, an = vec_u, vec_v
        elif face == "-v":
            aw, an = vec_u, vec_neg_v
        else:
            aw, an = vec_v, vec_neg_u
        add_deco_celosia_panel(bm_target, (wx, wy, wz), aw, an, w, h, depth, frame_t, bar_t)

    # ------------------------------------------------------------------
    # 4A. CUERPO BASE ESTRUCTURAL, ZÓCALO ESCALONADO Y ALETAS VERTICALES
    # ------------------------------------------------------------------
    # Núcleo macizo inferior (Z = 0.0 .. 6.20 m), retranqueado respecto a los pilares crema
    F.box(bm_oc, U0, U1 - 0.18, V_FLD + 0.16, V_STR - 0.16, 0.0, 6.22)
    # Losa de piso de la loggia abierta superior (Z = 5.95 .. 6.25 m) y cielo raso (Z = 8.95 .. 9.15 m)
    F.box(bm_dk, U0, U1 - 0.08, V_FLD + 0.12, V_STR - 0.12, 5.95, 6.24)
    F.box(bm_dk, U0, U1 - 0.08, V_FLD + 0.12, V_STR - 0.12, 8.92, 9.14)
    # Muro trasero profundo de la loggia abierta (u = 0.0 .. 1.25 m, deja 2.65 m de sombra real!)
    F.box(bm_dk, U0, 1.25, V_FLD + 0.55, V_STR - 0.55, 6.22, 8.94)
    # Calados interiores de bloques ventilados sobre el fondo sombreado de la loggia (photo-2!)
    for row_z in (6.85, 7.65):
        for col_v in (-6.10, -4.35, -3.55, -2.75, -1.95):
            F.box(bm_cr, 1.24, 1.32, col_v - 0.30, col_v + 0.30, row_z - 0.24, row_z + 0.24)
            F.box(bm_gl, 1.27, 1.34, col_v - 0.22, col_v + 0.22, row_z - 0.16, row_z + 0.16)
            F.box(bm_cr, 1.30, 1.35, col_v - 0.03, col_v + 0.03, row_z - 0.22, row_z + 0.22)
            F.box(bm_cr, 1.30, 1.35, col_v - 0.28, col_v + 0.28, row_z - 0.03, row_z + 0.03)

    # 4 GRANDES PILARES / ALETAS VERTICALES CREMA EN LA FACHADA PRINCIPAL (+u, photo-1 & photo-2!)
    # Corren de Z = 0.0 a Z = 9.08 m; los pilares de esquina ocupan SOLO las esquinas (u = 2.45 .. U1+0.14)
    # para dejar abiertas y legibles las hendiduras/ventanos de las caras calle (+v) y cancha (-v)!
    piers_v = [
        (V_FLD, -6.58, 2.48),  # Pilar 1: esquina lado cancha
        (-5.72, -4.90, 2.85),  # Pilar 2: flanco izquierdo loggia central
        (-1.60, -0.78, 2.85),  # Pilar 3: flanco derecho loggia central
        (0.05,  V_STR, 2.38),  # Pilar 4: gran pilar esquinero lado calle
    ]
    for idx_p, (va, vb, u_back) in enumerate(piers_v):
        F.box(bm_cr, u_back, U1 + 0.14, va, vb, 0.0, 9.08, bevel=0.015)
        # Zócalo escalonado saliente en la base de cada pilar (Z = 0.0 .. 1.05 m, photo-1!)
        F.box(bm_bs, u_back - 0.04, U1 + 0.26, va - 0.08, vb + 0.08, 0.0, 0.72)
        F.box(bm_cr, u_back - 0.02, U1 + 0.20, va - 0.04, vb + 0.04, 0.72, 1.04)

    # Franja vertical ocre rehundida en el canto esquinero del gran Pilar 4 (photo-1!)
    F.box(bm_oc, U1 - 0.35, U1 + 0.16, 0.28, 0.72, 1.04, 9.04)
    # Gran zócalo esquinero continuo bajo el pilar 4 (photo-1 abajo derecha)
    F.box(bm_bs, 2.30, U1 + 0.28, -0.05, V_STR + 0.20, 0.0, 0.85)

    # ------------------------------------------------------------------
    # 4B. FACHADA PRINCIPAL (+u): PAÑO OCRE CON ESQUINAS ESCALONADAS + VANO/REJA + BALCONES VOLADOS
    # ------------------------------------------------------------------
    # Enmarque crema superior y esquinas escalonadas Art Déco del gran paño central (photo-1/2!)
    F.box(bm_cr, U1 - 0.18, U1 + 0.06, -4.92, -1.58, 5.42, 6.20)
    for side_v in (-4.90, -1.60):
        sgn = 1.0 if side_v < -3.0 else -1.0
        for sw, sh in [(0.38, 0.14), (0.24, 0.28), (0.12, 0.42)]:
            va = side_v if sgn > 0 else side_v - sw
            vb = side_v + sw if sgn > 0 else side_v
            F.box(bm_cr, U1 - 0.16, U1 + 0.06, va, vb, 5.42 - sh, 5.44)

    # Portal bajo rehundido con portón de hierro forjado en el zócalo del acceso (metal PBR!)
    F.box(bm_gl, U1 - 0.26, U1 - 0.12, -4.25, -2.25, 0.0, 2.75)
    F.box(bm_cr, U1 - 0.20, U1 + 0.02, -4.40, -4.22, 0.0, 2.90)
    F.box(bm_cr, U1 - 0.20, U1 + 0.02, -2.28, -2.10, 0.0, 2.90)
    F.box(bm_cr, U1 - 0.20, U1 + 0.06, -4.44, -2.06, 2.74, 2.96)
    # Hojas de hierro forjado del portón monumental
    F.box(bm_me, U1 - 0.14, U1 - 0.08, -4.22, -2.28, 2.66, 2.72)
    F.box(bm_me, U1 - 0.14, U1 - 0.08, -4.22, -2.28, 1.38, 1.44)
    F.box(bm_me, U1 - 0.14, U1 - 0.08, -4.22, -2.28, 0.12, 0.18)
    for kb in range(11):
        vk = -4.16 + 1.82 * (kb / 10.0)
        bw = 0.045 if kb in (0, 5, 10) else 0.028
        F.box(bm_me, U1 - 0.13, U1 - 0.09, vk - bw * 0.5, vk + bw * 0.5, 0.12, 2.72)

    # BALCÓN VOLADO CENTRAL DE 4 MÓDULOS DE CELOSÍA SOBRE MÉNSULAS ESCALONADAS (photo-1 & photo-2!)
    v_bc0, v_bc1 = -4.98, -1.52
    F.box(bm_cel_cr, U1 - 0.10, U1 + 0.68, v_bc0, v_bc1, 6.18, 6.32)
    F.box(bm_cel_cr, U1 - 0.05, U1 + 0.60, v_bc0 + 0.06, v_bc1 - 0.06, 6.06, 6.18)
    for vm in (-4.18, -2.32):
        F.box(bm_cel_cr, U1 - 0.05, U1 + 0.50, vm - 0.15, vm + 0.15, 5.88, 6.08)
        F.box(bm_cel_cr, U1 - 0.05, U1 + 0.34, vm - 0.12, vm + 0.12, 5.70, 5.90)
        F.box(bm_cel_cr, U1 - 0.05, U1 + 0.20, vm - 0.10, vm + 0.10, 5.56, 5.72)
    F.box(bm_cel_cr, U1 + 0.48, U1 + 0.68, v_bc0, v_bc1, 7.16, 7.28)
    F.box(bm_cel_cr, U1 + 0.08, U1 + 0.64, v_bc0, v_bc0 + 0.14, 6.32, 7.18)
    F.box(bm_cel_cr, U1 + 0.08, U1 + 0.64, v_bc1 - 0.14, v_bc1, 6.32, 7.18)
    n_bal_mod = 4
    inner_bc0, inner_bc1 = v_bc0 + 0.16, v_bc1 - 0.16
    mod_w = (inner_bc1 - inner_bc0) / n_bal_mod
    for m in range(n_bal_mod):
        mv = inner_bc0 + (m + 0.5) * mod_w
        place_pav_celosia(bm_cel, U1 + 0.56, mv, 6.74, "+u",
                          w=mod_w - 0.08, h=0.82, depth=0.14, frame_t=0.05, bar_t=0.042)
        if m > 0:
            sv = inner_bc0 + m * mod_w
            F.box(bm_cel_cr, U1 + 0.49, U1 + 0.64, sv - 0.04, sv + 0.04, 6.32, 7.16)

    # BALCONCILLOS VOLADOS LATERALES (1 módulo de celosía en cada vano angosto, photo-1 & photo-2!)
    for (va, vb) in ((-6.62, -5.68), (-0.82, 0.08)):
        vm = (va + vb) * 0.5
        vw = (vb - va) - 0.18
        F.box(bm_cel_cr, U1 - 0.05, U1 + 0.56, va, vb, 6.18, 6.30)
        F.box(bm_cel_cr, U1 - 0.05, U1 + 0.46, va + 0.05, vb - 0.05, 6.02, 6.18)
        F.box(bm_cel_cr, U1 + 0.36, U1 + 0.56, va, vb, 7.16, 7.26)
        F.box(bm_cel_cr, U1 + 0.08, U1 + 0.52, va, va + 0.11, 6.30, 7.16)
        F.box(bm_cel_cr, U1 + 0.08, U1 + 0.52, vb - 0.11, vb, 6.30, 7.16)
        place_pav_celosia(bm_cel, U1 + 0.46, vm, 6.73, "+u",
                          w=vw, h=0.82, depth=0.13, frame_t=0.048, bar_t=0.040)

    # Ventanuco inferior con celosía perforada en el vano derecho de la fachada +u (photo-1!)
    F.box(bm_gl, U1 - 0.24, U1 - 0.14, -0.78, 0.04, 2.38, 3.24)
    F.box(bm_cr, U1 - 0.18, U1 + 0.06, -0.82, 0.08, 2.26, 2.38)
    F.box(bm_cr, U1 - 0.18, U1 + 0.06, -0.82, 0.08, 3.24, 3.36)
    place_pav_celosia(bm_cel, U1 - 0.02, -0.37, 2.81, "+u", w=0.72, h=0.82, depth=0.12)

    # ------------------------------------------------------------------
    # 4C. CARA LATERAL CALLE (+v = V_STR, torre esquinera de photo-1!)
    # ------------------------------------------------------------------
    # Pilar izquierdo de unión con la fachada curva de tribuna (u = 0.0 .. 1.38)
    F.box(bm_cr, U0, 1.38, 0.05, V_STR + 0.12, 0.0, 9.08, bevel=0.015)
    F.box(bm_bs, U0 - 0.04, 1.44, 0.02, V_STR + 0.22, 0.0, 0.85)
    # Pilar esquinero derecho sobre cara calle (u = 2.38 .. U1+0.14, ya enlazado con Pilar 4!)
    F.box(bm_cr, 2.38, U1 + 0.14, 0.05, V_STR + 0.12, 0.0, 9.08, bevel=0.015)
    # Vano angosto de la cara calle (u = 1.38 .. 2.38): genuinamente rehundido y abierto arriba!
    F.box(bm_oc, 1.36, 2.40, 0.50, V_STR - 0.14, 0.72, 6.18)
    # Ventanuco inferior con celosía perforada nítida y fondo oscuro en cara calle (photo-1!)
    F.box(bm_gl, 1.40, 2.36, V_STR - 0.24, V_STR - 0.10, 2.38, 3.24)
    F.box(bm_cr, 1.36, 2.40, V_STR - 0.18, V_STR + 0.08, 2.26, 2.38)
    F.box(bm_cr, 1.36, 2.40, V_STR - 0.18, V_STR + 0.08, 3.24, 3.36)
    place_pav_celosia(bm_cel, 1.88, V_STR + 0.01, 2.81, "+v", w=0.82, h=0.82, depth=0.12)
    # Balconcillo volado 1-módulo en cara calle (photo-1!)
    F.box(bm_cel_cr, 1.32, 2.44, V_STR - 0.05, V_STR + 0.56, 6.18, 6.30)
    F.box(bm_cel_cr, 1.37, 2.39, V_STR - 0.05, V_STR + 0.46, 6.02, 6.18)
    F.box(bm_cel_cr, 1.32, 2.44, V_STR + 0.36, V_STR + 0.56, 7.16, 7.26)
    F.box(bm_cel_cr, 1.32, 1.44, V_STR + 0.04, V_STR + 0.52, 6.30, 7.16)
    F.box(bm_cel_cr, 2.32, 2.44, V_STR + 0.04, V_STR + 0.52, 6.30, 7.16)
    place_pav_celosia(bm_cel, 1.88, V_STR + 0.46, 6.73, "+v", w=0.84, h=0.82, depth=0.13)

    # ------------------------------------------------------------------
    # 4D. CARA LATERAL CANCHA (-v = V_FLD, visible a la izquierda en photo-2!)
    # ------------------------------------------------------------------
    # Dos pilares flanqueando la ranura vertical ocre central (photo-2!)
    F.box(bm_cr, U0, 1.24, V_FLD - 0.12, V_FLD + 0.72, 0.0, 9.08, bevel=0.015)
    F.box(bm_cr, 2.48, U1 + 0.14, V_FLD - 0.12, V_FLD + 0.72, 0.0, 9.08, bevel=0.015)
    F.box(bm_bs, U0 - 0.04, 1.28, V_FLD - 0.22, V_FLD + 0.76, 0.0, 0.72)
    F.box(bm_bs, 2.44, U1 + 0.26, V_FLD - 0.22, V_FLD + 0.76, 0.0, 0.72)
    # Paño vertical ocre rehundido inferior (Z = 0.0 .. 6.18 m, visible en photo-2!)
    F.box(bm_oc, 1.22, 2.50, V_FLD + 0.08, V_FLD + 0.36, 0.0, 6.18)
    # Abertura rectangular horizontal abierta a la loggia (Z = 7.26 .. 8.00 m) + dintel + nicho ocre arriba!
    F.box(bm_cr, 1.22, 2.50, V_FLD - 0.10, V_FLD + 0.42, 7.98, 8.16)
    F.box(bm_oc, 1.22, 2.50, V_FLD + 0.16, V_FLD + 0.45, 8.16, 9.08)
    # Jambas ocres del nicho superior (photo-2)
    F.box(bm_oc, 1.22, 1.38, V_FLD - 0.08, V_FLD + 0.20, 8.16, 9.06)
    F.box(bm_oc, 2.34, 2.50, V_FLD - 0.08, V_FLD + 0.20, 8.16, 9.06)
    # Balconcillo volado 1-módulo en cara cancha (photo-2 izquierda!)
    F.box(bm_cel_cr, 1.20, 2.52, V_FLD - 0.56, V_FLD + 0.05, 6.18, 6.30)
    F.box(bm_cel_cr, 1.26, 2.46, V_FLD - 0.46, V_FLD + 0.05, 6.02, 6.18)
    F.box(bm_cel_cr, 1.20, 2.52, V_FLD - 0.56, V_FLD - 0.36, 7.16, 7.26)
    F.box(bm_cel_cr, 1.20, 1.32, V_FLD - 0.52, V_FLD - 0.04, 6.30, 7.16)
    F.box(bm_cel_cr, 2.40, 2.52, V_FLD - 0.52, V_FLD - 0.04, 6.30, 7.16)
    place_pav_celosia(bm_cel, 1.86, V_FLD - 0.46, 6.73, "-v", w=0.92, h=0.82, depth=0.13)

    # ------------------------------------------------------------------
    # 4E. FRANJA HORIZONTAL OCRE DOCUMENTADA (Z = 9.08 .. 9.54 m, envuelve todo!)
    # ------------------------------------------------------------------
    F.box(bm_oc, U0 - 0.04, U1 + 0.24, V_FLD - 0.22, V_STR + 0.22, 9.08, 9.52)
    F.box(bm_cr, U0 - 0.02, U1 + 0.20, V_FLD - 0.18, V_STR + 0.18, 9.52, 9.60)

    # ------------------------------------------------------------------
    # 4F. CORONAMIENTO ART DÉCO ESCALONADO (PARAPETO ZIGURAT) + CELOSÍAS REHUNDIDAS (photo-1/2!)
    # ------------------------------------------------------------------
    def add_pierced_wall_u(u_in, u_out, v_min, v_max, z_min, z_max, wv0, wv1, wz0, wz1, stack=1):
        """Muro crema en +u con vano REAL perforado (derrames ocres + vidrio oscuro + celosía blanca)."""
        # 4 tramos crema rodeando el vano (sin tapar nunca la abertura!)
        F.box(bm_cr, u_in, u_out, v_min, wv0, z_min, z_max)
        F.box(bm_cr, u_in, u_out, wv1, v_max, z_min, z_max)
        F.box(bm_cr, u_in, u_out, wv0, wv1, z_min, wz0)
        F.box(bm_cr, u_in, u_out, wv0, wv1, wz1, z_max)
        # Revestimiento ocre de los 4 derrames internos del vano (photo-2!)
        jt = 0.045
        F.box(bm_oc, u_in + 0.02, u_out + 0.005, wv0, wv0 + jt, wz0, wz1)
        F.box(bm_oc, u_in + 0.02, u_out + 0.005, wv1 - jt, wv1, wz0, wz1)
        F.box(bm_oc, u_in + 0.02, u_out + 0.005, wv0 + jt, wv1 - jt, wz0, wz0 + jt)
        F.box(bm_oc, u_in + 0.02, u_out + 0.005, wv0 + jt, wv1 - jt, wz1 - jt, wz1)
        # Vidrio oscuro retranqueado + respaldo crema limpio por el reverso del parapeto
        F.box(bm_gl, u_in + 0.06, u_in + 0.13, wv0, wv1, wz0, wz1)
        F.box(bm_cr, u_in, u_in + 0.06, wv0, wv1, wz0, wz1)
        # Celosía blanca perforada nítida dentro del vano rehundido
        iw = (wv1 - wv0) - 2.0 * jt
        ih = (wz1 - wz0) - 2.0 * jt
        sh = ih / stack
        vc = (wv0 + wv1) * 0.5
        for s in range(stack):
            zc = wz0 + jt + (s + 0.5) * sh
            place_pav_celosia(bm_cel, u_out - 0.09, vc, zc, "+u",
                              w=iw, h=sh - 0.01, depth=0.11, frame_t=0.040, bar_t=0.034)

    def add_pierced_wall_v(face, v_in, v_out, u_min, u_max, z_min, z_max, wu0, wu1, wz0, wz1, stack=1):
        """Muro crema en +v o -v con vano REAL perforado (derrames ocres + vidrio oscuro + celosía)."""
        va, vb = min(v_in, v_out), max(v_in, v_out)
        F.box(bm_cr, u_min, wu0, va, vb, z_min, z_max)
        F.box(bm_cr, wu1, u_max, va, vb, z_min, z_max)
        F.box(bm_cr, wu0, wu1, va, vb, z_min, wz0)
        F.box(bm_cr, wu0, wu1, va, vb, wz1, z_max)
        jt = 0.045
        sgn = 1.0 if face == "+v" else -1.0
        v_j0 = min(v_in + 0.02 * sgn, v_out + 0.005 * sgn)
        v_j1 = max(v_in + 0.02 * sgn, v_out + 0.005 * sgn)
        F.box(bm_oc, wu0, wu0 + jt, v_j0, v_j1, wz0, wz1)
        F.box(bm_oc, wu1 - jt, wu1, v_j0, v_j1, wz0, wz1)
        F.box(bm_oc, wu0 + jt, wu1 - jt, v_j0, v_j1, wz0, wz0 + jt)
        F.box(bm_oc, wu0 + jt, wu1 - jt, v_j0, v_j1, wz1 - jt, wz1)
        v_g0 = min(v_in + 0.06 * sgn, v_in + 0.13 * sgn)
        v_g1 = max(v_in + 0.06 * sgn, v_in + 0.13 * sgn)
        F.box(bm_gl, wu0, wu1, v_g0, v_g1, wz0, wz1)
        v_b0 = min(v_in, v_in + 0.06 * sgn)
        v_b1 = max(v_in, v_in + 0.06 * sgn)
        F.box(bm_cr, wu0, wu1, v_b0, v_b1, wz0, wz1)
        iw = (wu1 - wu0) - 2.0 * jt
        ih = (wz1 - wz0) - 2.0 * jt
        sh = ih / stack
        uc = (wu0 + wu1) * 0.5
        v_cel = v_out - 0.09 * sgn
        for s in range(stack):
            zc = wz0 + jt + (s + 0.5) * sh
            place_pav_celosia(bm_cel, uc, v_cel, zc, face,
                              w=iw, h=sh - 0.01, depth=0.11, frame_t=0.040, bar_t=0.034)

    # 1) Torre esquinera lado calle (v ∈ [-1.35, V_STR], remate horizontal doble escalonado)
    # Núcleo interior retranqueado tras los muros perforados de +u y +v
    F.box(bm_cr, U0, U1 - 0.24, -1.35, V_STR - 0.24, 9.60, 10.68)
    # Cara +u de la torre esquinera con vano REAL perforado + celosía blanca (photo-1/2!)
    add_pierced_wall_u(U1 - 0.24, U1 + 0.14, -1.35, V_STR + 0.12, 9.60, 10.68,
                       wv0=-0.68, wv1=0.08, wz0=9.84, wz1=10.44, stack=1)
    # Cara +v de la torre esquinera con vano REAL perforado + celosía blanca (photo-1!)
    add_pierced_wall_v("+v", V_STR - 0.24, V_STR + 0.12, U0, U1 - 0.24, 9.60, 10.68,
                       wu0=1.48, wu1=2.28, wz0=9.84, wz1=10.44, stack=1)
    # Cornisa doble escalonada de la torre esquinera
    F.box(bm_oc, U0 - 0.04, U1 + 0.22, -1.40, V_STR + 0.20, 10.68, 10.80)
    F.box(bm_cr, U0 - 0.06, U1 + 0.24, -1.42, V_STR + 0.22, 10.80, 10.90)
    F.box(bm_cr, U0 + 0.28, U1 - 0.12, -1.10, V_STR - 0.12, 10.90, 11.10)

    # 2) Volumen interior base del ático (Z = 9.60 .. 10.62 m) + parapeto posterior limpio
    F.box(bm_cr, U0, U1 - 0.42, V_FLD + 0.44, -1.35, 9.60, 10.62)
    F.box(bm_cr, U0, U0 + 0.40, V_FLD + 0.44, -1.35, 9.60, 10.92)
    F.box(bm_oc, U0 - 0.02, U0 + 0.42, V_FLD + 0.44, -1.35, 10.92, 11.02)

    # Parapeto escalonado esbelto de la FACHADA PRINCIPAL (+u, espesor 0.56 m!)
    u_p0, u_p1 = U1 - 0.42, U1 + 0.14
    # Hombro intermedio (v ∈ [-3.75, -1.35]) con vano REAL perforado + celosía cuadrada (photo-1/2!)
    add_pierced_wall_u(u_p0, u_p1, -3.75, -1.35, 9.60, 10.96,
                       wv0=-2.98, wv1=-2.14, wz0=9.88, wz1=10.68, stack=1)
    F.box(bm_cr, u_p0, u_p1, -3.75, -2.55, 10.96, 11.46)
    F.box(bm_oc, u_p0 - 0.02, u_p1 + 0.08, -2.55, -1.35, 10.96, 11.08)
    F.box(bm_cr, u_p0 - 0.03, u_p1 + 0.10, -2.55, -1.35, 11.08, 11.16)
    F.box(bm_oc, u_p0 - 0.02, u_p1 + 0.08, -3.75, -2.51, 11.46, 11.58)
    F.box(bm_cr, u_p0 - 0.03, u_p1 + 0.10, -3.75, -2.51, 11.58, 11.66)

    # CRESTA ZIGURAT ESCALONADA PRINCIPAL (parapeto esbelto lado cancha, v ∈ [V_FLD, -3.75], photo-1/2!)
    v_zig_c = (V_FLD + (-3.75)) * 0.5  # -5.55
    # Tramo base (Z = 9.60 .. 11.46 m) con vano vertical REAL perforado de 2 módulos de celosía!
    add_pierced_wall_u(u_p0, u_p1, V_FLD - 0.12, -3.75, 9.60, 11.46,
                       wv0=v_zig_c - 0.44, wv1=v_zig_c + 0.44, wz0=9.86, wz1=11.38, stack=2)
    # 4 escalones simétricos crecientes hasta el ápice en Z = 12.96 m con moldura ocre escalonada!
    zig_steps = [
        (V_FLD + 0.24, -4.10, 11.46, 11.96),
        (V_FLD + 0.64, -4.50, 11.96, 12.40),
        (V_FLD + 1.04, -4.90, 12.40, 12.74),
        (V_FLD + 1.40, -5.26, 12.74, 12.96),
    ]
    for va, vb, za, zb in zig_steps:
        F.box(bm_cr, u_p0, u_p1, va, vb, za, zb)
        F.box(bm_oc, u_p0 - 0.02, u_p1 + 0.08, va - 0.04, vb + 0.04, zb - 0.11, zb)
        F.box(bm_cr, u_p0 - 0.03, u_p1 + 0.10, va - 0.05, vb + 0.05, zb, zb + 0.07)

    # 3) CRESTA ZIGURAT PERIMETRAL EN LA CARA LADO CANCHA (-v = V_FLD, photo-2 izquierda!)
    v_pf0, v_pf1 = V_FLD - 0.12, V_FLD + 0.44
    u_fld_c = (U0 + U1 - 0.42) * 0.5 + 0.16
    add_pierced_wall_v("-v", v_pf1, v_pf0, U0, U1 - 0.42, 9.60, 11.46,
                       wu0=u_fld_c - 0.42, wu1=u_fld_c + 0.42, wz0=9.86, wz1=11.38, stack=2)
    zig_fld_steps = [
        (U0 + 0.34, U1 - 0.20, 11.46, 11.94),
        (U0 + 0.78, U1 - 0.64, 11.94, 12.38),
        (U0 + 1.24, U1 - 1.10, 12.38, 12.74),
    ]
    for ua, ub, za, zb in zig_fld_steps:
        F.box(bm_cr, ua, ub, v_pf0, v_pf1, za, zb)
        F.box(bm_oc, ua - 0.04, ub + 0.04, v_pf0 - 0.08, v_pf1 + 0.02, zb - 0.11, zb)
        F.box(bm_cr, ua - 0.05, ub + 0.05, v_pf0 - 0.10, v_pf1 + 0.03, zb, zb + 0.07)

    # Losa plana de remate superior oculta tras los parapetos escalonados (evidence="inferred")
    bm_rf_inf = pc.get("Cubierta superior técnica del pabellón", "hormigon_osc", "building", "inferred")
    F.box(bm_rf_inf, U0 + 0.38, U1 - 0.40, V_FLD + 0.42, -1.32, 10.48, 10.66)


# ==============================================================================
# 5. REJA PERIMETRAL DE HIERRO FORJADO Y PORTÓN EXTERIOR (photo-1!)
# ==============================================================================

def build_street_perimeter_fence(pc):
    p_fen = "Cerramiento exterior en piedra y reja de hierro forjado"
    bm_st = pc.get(p_fen, "muro_piedra", "building", "documented")
    bm_br = pc.get(p_fen, "ladrillo_borde", "building", "documented")
    bm_me = pc.get(p_fen, "metal_reja", "building", "documented")

    dr_f = 2.15  # línea de reja a 2.15 m por delante del muro curvo exterior (photo-1!)
    for b in range(N_BAYS):
        th_a = THETA_0 + b * BAY_DTHETA
        th_b = th_a + BAY_DTHETA
        # Pilar de mampostería en piedra con capitel de ladrillo (photo-1!)
        add_arc_box(bm_st, th_a, dr_f, 1.02, 0.38, 0.38, 1.76)
        add_arc_box(bm_br, th_a, dr_f, 1.94, 0.42, 0.42, 0.09)

        t0 = th_a + (0.20 / ARC_R)
        t1 = th_b - (0.20 / ARC_R)
        tm = (t0 + t1) * 0.5
        is_gate = (b == N_BAYS - 1)  # Portón doble junto al pabellón déco (exacto a photo-1!)

        if not is_gate:
            # Murete bajo en piedra + remate de ladrillo
            add_arc_quad_wall(bm_st, t0, t1, dr_f - 0.13, dr_f + 0.13, 0.14, 0.56, segs=2)
            add_arc_quad_wall(bm_br, t0, t1, dr_f - 0.16, dr_f + 0.16, 0.56, 0.65, segs=2)
            # Travesaños horizontales de hierro negro
            for zr in (0.76, 1.48, 1.78):
                add_arc_quad_wall(bm_me, t0, t1, dr_f - 0.022, dr_f + 0.022, zr - 0.022, zr + 0.022, segs=2)
            # Barrotes verticales con perfil escalonado Art Déco en el centro del paño (photo-1!)
            n_pickets = 15
            for k in range(n_pickets):
                frac = (k + 0.5) / n_pickets
                tk = t0 + (t1 - t0) * frac
                dist_c = abs(frac - 0.5) * 2.0  # 0 al centro, 1 en bordes
                h_extra = 0.28 * max(0.0, 1.0 - dist_c * 1.4)
                z_top_p = 1.94 + h_extra
                add_arc_box(bm_me, tk, dr_f, (0.65 + z_top_p) * 0.5, 0.026, 0.026, z_top_p - 0.65)
        else:
            # Portón doble abatible en hierro forjado con coronamiento arqueado (photo-1!)
            for zr in (0.26, 1.05, 1.74):
                add_arc_quad_wall(bm_me, t0, t1, dr_f - 0.026, dr_f + 0.026, zr - 0.024, zr + 0.024, segs=2)
            # Bastidor central del portón doble
            add_arc_box(bm_me, tm, dr_f, 1.12, 0.06, 0.05, 2.00)
            n_pickets = 16
            for k in range(n_pickets):
                frac = (k + 0.5) / n_pickets
                tk = t0 + (t1 - t0) * frac
                # Arco elegante sobre el portón doble
                z_top_p = 1.88 + 0.34 * math.sin(math.pi * frac)
                add_arc_box(bm_me, tk, dr_f, (0.20 + z_top_p) * 0.5, 0.028, 0.028, z_top_p - 0.20)

    # Pilar final de la reja junto a la esquina del pabellón déco
    add_arc_box(bm_st, THETA_END, dr_f, 1.02, 0.38, 0.38, 1.76)
    add_arc_box(bm_br, THETA_END, dr_f, 1.94, 0.42, 0.42, 0.09)


# ==============================================================================
# 6. CONTEXTO: CANCHA ABREVIADA CON LÍNEA DE BANDA + PISTA + ANDÉN (role="context")
# ==============================================================================

def build_context_pitch_and_sidewalk(pc):
    p_pitch = "Cancha abreviada y borde de pista de contexto"
    bm_grass = pc.get(p_pitch, "cesped", "context", "inferred")
    bm_line = pc.get(p_pitch, "linea_cal", "context", "inferred")
    bm_track = pc.get(p_pitch, "pista_tierra", "context", "documented")
    bm_walk = pc.get("Andén curvo exterior de contexto", "anden", "context", "documented")

    th_c0 = THETA_WING_L - 0.015
    th_c1 = THETA_END + (5.20 / ARC_R)
    n_seg = 28

    # Franja de pista / borde de terreno entre el antepecho de tribuna y el césped (photo-3!)
    add_arc_quad_wall(bm_track, th_c0, th_c1, -11.65, -8.85, 0.0, 0.06, segs=n_seg)

    # Césped de la cancha abreviada (franja curva limpia rasante en Z = 0.0 .. 0.04 m)
    add_arc_quad_wall(bm_grass, th_c0, th_c1, -19.20, -11.65, 0.0, 0.04, segs=n_seg)

    # Demarcación nítida de cancha en cal blanca 100% contenida dentro del césped!
    # En los extremos curvos, la cuerda recta y = y_touch queda bien adentro del césped en x ∈ [-16.5, +14.5]
    y_touch = ARC_CY + (ARC_R - 13.80)  # -9.60 (siempre interior al césped en todo el tramo!)
    z_l0, z_l1 = 0.040, 0.052
    add_box(bm_line, -1.0, y_touch, (z_l0 + z_l1) * 0.5, 31.0, 0.16, z_l1 - z_l0)
    # Línea de medio campo perpendicular entrando hacia la cancha
    add_box(bm_line, -1.0, y_touch - 2.30, (z_l0 + z_l1) * 0.5, 0.16, 4.60, z_l1 - z_l0)
    # Líneas cortas laterales (100% contenidas sobre el césped verde)
    for lx in (-16.42, 14.42):
        add_box(bm_line, lx, y_touch - 1.75, (z_l0 + z_l1) * 0.5, 0.16, 3.50, z_l1 - z_l0)

    # Andén curvo exterior (photo-1: acera y sardinel frente al cerramiento)
    add_arc_quad_wall(bm_walk, th_c0, th_c1, -0.10, 4.65, 0.0, 0.14, segs=n_seg)
    # Losa continua rasante bajo la huella completa del edificio (sella Z = 0.0 sin huecos)
    add_arc_quad_wall(bm_walk, th_c0, th_c1, -9.05, 0.0, 0.0, 0.04, segs=n_seg)


# ==============================================================================
# CONSTRUCCIÓN COMPLETA DEL ESTADIO ROMELIO MARTÍNEZ
# ==============================================================================

def build_estadio_romelio_martinez():
    pc = PartCollector()
    build_grandstand_roof_and_structure(pc)
    build_bleachers_and_seating(pc)
    build_curved_exterior_facade(pc)
    build_art_deco_pavilion(pc)
    build_street_perimeter_fence(pc)
    build_context_pitch_and_sidewalk(pc)
    return pc


# ==============================================================================
# PUNTO DE ENTRADA Y EXPORTACIÓN GLB (Y .BLEND OPCIONAL)
# ==============================================================================

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit(
            "Uso: blender -b --factory-startup --python estadio-romelio-martinez.py -- "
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

    pc = build_estadio_romelio_martinez()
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
        "mat-estuco_crema":     ("stucco", 0.42),
        "mat-estuco_ocre":      ("stucco", 0.48),
        "mat-celosia_blanca":   ("concrete", 0.34),
        "mat-hormigon_techo":   ("concrete", 0.50),
        "mat-hormigon_osc":     ("concrete", 0.54),
        "mat-hormigon_base":    ("concrete", 0.46),
        "mat-asiento_rojo":     ("concrete", 0.42),
        "mat-asiento_amarillo": ("concrete", 0.42),
        "mat-asiento_verde":    ("concrete", 0.42),
        "mat-borde_techo":      ("metal", 0.32),
        "mat-metal_reja":       ("metal", 0.36),
        "mat-vidrio_osc":       (None, 0.0),
        "mat-muro_piedra":      ("stone", 0.56),
        "mat-ladrillo_borde":   ("brick", 0.55),
        "mat-cesped":           ("stucco", 0.30),
        "mat-linea_cal":        (None, 0.0),
        "mat-pista_tierra":     ("paving", 0.48),
        "mat-anden":            ("paving", 0.50),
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
