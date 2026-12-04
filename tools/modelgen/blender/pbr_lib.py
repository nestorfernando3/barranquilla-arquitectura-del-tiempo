"""Librería compartida de materiales PBR arquitectónicos y UVs métricos para Blender 5.2.

Conecta el set de texturas CC0 en `tools/modelgen/blender/textures/` usando nodos
compatibles con la exportación nativa glTF 2.0 (baseColorTexture * baseColorFactor,
normalTexture y metallicRoughnessTexture deduplicadas por textura).
"""

import os
import bpy
import bmesh

TEXTURES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")

# Escala física por tipo de textura (ciclos UV por metro real)
TEX_UV_SCALE = {
    "stucco":      0.34,
    "concrete":    0.30,
    "stone":       0.38,
    "brick":       0.62,
    "terracotta":  0.55,
    "wood":        0.65,
    "corrugated":  0.75,
    "metal":       0.50,
    "paving":      0.38,
    "glass_block": 1.25,
    "water_pool":  0.42,
}

# Fuerza de mapa de normales por defecto (equilibrada para maqueta arquitectónica nítida)
TEX_NORMAL_STRENGTH = {
    "stucco":      0.42,
    "concrete":    0.45,
    "stone":       0.55,
    "brick":       0.68,
    "terracotta":  0.72,
    "wood":        0.48,
    "corrugated":  0.65,
    "metal":       0.30,
    "paving":      0.52,
    "glass_block": 0.60,
    "water_pool":  0.40,
}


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


def _load_image(filename, colorspace="sRGB"):
    path = os.path.join(TEXTURES_DIR, filename)
    if not os.path.isfile(path):
        return None
    img = bpy.data.images.get(filename)
    if img is None:
        img = bpy.data.images.load(path, check_existing=True)
        img.name = filename
        try:
            img.pack()
        except Exception:
            pass
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def make_pbr_material(name, hex_color, roughness=0.84, metallic=0.02,
                      tex_kind=None, normal_strength=None):
    """Crea un material Principled BSDF compatible con glTF 2.0 y texturas PBR CC0."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    rgba = hex_to_linear_rgba(hex_color)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    if not tex_kind:
        return mat

    # 1. Albedo detail * tint -> glTF baseColorTexture + baseColorFactor
    diff_img = _load_image(f"{tex_kind}_diff.jpg", "sRGB")
    if diff_img is not None:
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = diff_img
        tex_d.location = (-620, 260)

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.clamp_factor = True
        mix.clamp_result = True
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = rgba
        mix.location = (-300, 260)
        nt.links.new(tex_d.outputs["Color"], mix.inputs["A"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    # 2. Roughness map (canal G en textura ORM R=1,G=rough,B=1) * roughness factor
    rough_img = _load_image(f"{tex_kind}_rough.jpg", "Non-Color")
    if rough_img is not None:
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = rough_img
        tex_r.location = (-660, -20)

        sep_r = nt.nodes.new("ShaderNodeSeparateColor")
        sep_r.location = (-420, -20)
        nt.links.new(tex_r.outputs["Color"], sep_r.inputs["Color"])

        mult_r = nt.nodes.new("ShaderNodeMath")
        mult_r.operation = 'MULTIPLY'
        mult_r.use_clamp = True
        mult_r.inputs[1].default_value = roughness
        mult_r.location = (-220, -20)
        nt.links.new(sep_r.outputs["Green"], mult_r.inputs[0])
        nt.links.new(mult_r.outputs["Value"], bsdf.inputs["Roughness"])

    # 3. OpenGL tangent-space Normal map
    nor_img = _load_image(f"{tex_kind}_nor.jpg", "Non-Color")
    if nor_img is not None:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = nor_img
        tex_n.location = (-620, -320)

        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.space = 'TANGENT'
        nmap.inputs["Strength"].default_value = (
            TEX_NORMAL_STRENGTH.get(tex_kind, 0.45) if normal_strength is None else normal_strength
        )
        nmap.location = (-300, -320)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def apply_box_uvs_bmesh(bm, scale=0.38):
    """Genera coordenadas UV métricas proyectadas en caja (triplanar) sin distorsión."""
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if az >= ax and az >= ay:
            # Horizontales (pisos, cubiertas, losas, escalones)
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
        elif ax >= ay:
            # Muros orientados a ±X
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
        else:
            # Muros orientados a ±Y (fachadas principales)
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.x * scale, co.z * scale)


def apply_box_uvs_mesh(mesh, scale=0.38):
    """Aplica proyección UV métrica en caja a una bpy.types.Mesh ya creada."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    apply_box_uvs_bmesh(bm, scale=scale)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def infer_tex_kind_from_material_name(mat_name):
    """Infiere el tipo de textura CC0 adecuado a partir del nombre del material."""
    n = mat_name.lower()
    if any(k in n for k in ("agua", "piscina", "water", "pool")):
        return "water_pool"
    if any(k in n for k in ("bloque", "blq", "glass_block")):
        return "glass_block"
    if any(k in n for k in ("vitral", "vidrio", "glass", "ventana_osc", "foyer", "sombra")):
        return None  # vidrio liso y reflectante sin ruido de estuco
    if any(k in n for k in ("teja", "cubierta_teja", "terracotta")):
        return "terracotta"
    if any(k in n for k in ("ladrillo", "brick")):
        return "brick"
    if any(k in n for k in ("madera", "wood", "caoba", "carp_mad", "puerta_mad")):
        return "wood"
    if any(k in n for k in ("persiana", "corrug", "calamina", "marquesina_met")):
        return "corrugated"
    if any(k in n for k in ("bronce", "hierro", "metal", "acero", "reja", "baranda")):
        return "metal"
    if any(k in n for k in ("plaza", "anden", "calzada", "piso", "atrio", "pavimento", "sendero")):
        return "paving"
    if any(k in n for k in ("piedra", "caliza", "limestone", "sillar", "escalinata", "basamento", "granito", "marmol")):
        return "stone"
    if any(k in n for k in ("concreto", "hormigon", "techo", "losa", "zocalo", "grad")):
        return "concrete"
    if any(k in n for k in ("veget", "pasto", "jardin", "foliaje", "palma")):
        return "stucco"
    return "stucco"


def upgrade_objects_to_pbr(objs, palette_spec=None):
    """Actualiza materiales planos existentes a PBR texturizados + UVs métricos.
    `palette_spec`: dict opcional {mat_name: (tex_kind, normal_strength)} para control fino.
    """
    upgraded_mats = {}
    for obj in objs:
        if obj.type != 'MESH' or not obj.data.materials:
            continue
        old_mat = obj.data.materials[0]
        mname = old_mat.name
        if mname not in upgraded_mats:
            bsdf = old_mat.node_tree.nodes.get("Principled BSDF") if old_mat.use_nodes else None
            if bsdf is None:
                upgraded_mats[mname] = (old_mat, 0.38)
            else:
                rgba = tuple(bsdf.inputs["Base Color"].default_value)
                rough = float(bsdf.inputs["Roughness"].default_value)
                metal = float(bsdf.inputs["Metallic"].default_value)
                if palette_spec and mname in palette_spec:
                    tex_kind, nstr = palette_spec[mname]
                else:
                    tex_kind = infer_tex_kind_from_material_name(mname)
                    nstr = None

                # Reconectar nodos directamente sobre el material existente (conserva nombre exacto!)
                nt = old_mat.node_tree
                old_mat.use_backface_culling = False
                if tex_kind:
                    diff_img = _load_image(f"{tex_kind}_diff.jpg", "sRGB")
                    if diff_img is not None:
                        tex_d = nt.nodes.new("ShaderNodeTexImage")
                        tex_d.image = diff_img
                        tex_d.location = (-620, 260)
                        mix = nt.nodes.new("ShaderNodeMix")
                        mix.data_type = 'RGBA'
                        mix.blend_type = 'MULTIPLY'
                        mix.clamp_factor = True
                        mix.clamp_result = True
                        mix.inputs["Factor"].default_value = 1.0
                        mix.inputs["B"].default_value = rgba
                        mix.location = (-300, 260)
                        nt.links.new(tex_d.outputs["Color"], mix.inputs["A"])
                        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

                    rough_img = _load_image(f"{tex_kind}_rough.jpg", "Non-Color")
                    if rough_img is not None:
                        tex_r = nt.nodes.new("ShaderNodeTexImage")
                        tex_r.image = rough_img
                        tex_r.location = (-660, -20)
                        sep_r = nt.nodes.new("ShaderNodeSeparateColor")
                        sep_r.location = (-420, -20)
                        nt.links.new(tex_r.outputs["Color"], sep_r.inputs["Color"])
                        mult_r = nt.nodes.new("ShaderNodeMath")
                        mult_r.operation = 'MULTIPLY'
                        mult_r.use_clamp = True
                        mult_r.inputs[1].default_value = rough
                        mult_r.location = (-220, -20)
                        nt.links.new(sep_r.outputs["Green"], mult_r.inputs[0])
                        nt.links.new(mult_r.outputs["Value"], bsdf.inputs["Roughness"])

                    nor_img = _load_image(f"{tex_kind}_nor.jpg", "Non-Color")
                    if nor_img is not None:
                        tex_n = nt.nodes.new("ShaderNodeTexImage")
                        tex_n.image = nor_img
                        tex_n.location = (-620, -320)
                        nmap = nt.nodes.new("ShaderNodeNormalMap")
                        nmap.space = 'TANGENT'
                        nmap.inputs["Strength"].default_value = (
                            TEX_NORMAL_STRENGTH.get(tex_kind, 0.45) if nstr is None else nstr
                        )
                        nmap.location = (-300, -320)
                        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
                        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

                scale = TEX_UV_SCALE.get(tex_kind, 0.38) if tex_kind else 0.38
                upgraded_mats[mname] = (old_mat, scale)

        _, scale = upgraded_mats[mname]
        apply_box_uvs_mesh(obj.data, scale=scale)
