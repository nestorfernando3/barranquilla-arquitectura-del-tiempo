"""Download CC0 architectural PBR textures from Poly Haven (1K JPG) and
prepare optimized 512x512 seamless tileable PBR maps (albedo, normal_gl, roughness)
in tools/modelgen/blender/textures/, plus procedural glass_block & water_pool maps.
"""
import json
import math
import os
import urllib.request
from PIL import Image, ImageChops, ImageEnhance, ImageOps

OUT_DIR = "/Users/nestor/Documents/barranquilla-arquitectura-del-tiempo/tools/modelgen/blender/textures"
os.makedirs(OUT_DIR, exist_ok=True)

# Curated CC0 Poly Haven architectural texture assets
# mode="neutral_tint": convert diffuse to high-key neutral greyscale detail (mean ~0.92)
#   so glTF baseColorTexture * baseColorFactor preserves exact architectural tint colors!
# mode="color": keep natural photographic color variation (slightly lifted for tinting)
ASSETS = {
    "stucco":       ("white_stucco_02",        "neutral_tint"),
    "concrete":     ("brushed_concrete",       "neutral_tint"),
    "stone":        ("plastered_stone_wall",   "neutral_tint"),
    "brick":        ("brick_wall_005",         "color"),
    "terracotta":   ("clay_roof_tiles_02",     "color"),
    "wood":         ("american_walnut_veneer", "neutral_tint"),
    "corrugated":   ("corrugated_iron_02",     "neutral_tint"),
    "metal":        ("metal_plate",            "neutral_tint"),
    "paving":       ("concrete_pavers_02",     "neutral_tint"),
}

HEADERS = {"User-Agent": "BarranquillaArquitecturaDelTiempo/1.0 (CC0 asset fetch)"}


def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def download_file(url, dest):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        with open(dest, "wb") as f:
            f.write(r.read())


def normalize_neutral_detail(img, target_mean=232.0, contrast=1.15):
    """Turn a diffuse map into a clean neutral-white detail multiplier (range ~185..255)
    so multiplying by baseColorFactor adds authentic micro-grain without shifting hue/brightness.
    """
    gray = ImageOps.grayscale(img)
    # Compute mean pixel value
    hist = gray.histogram()
    total = sum(hist)
    mean = sum(i * c for i, c in enumerate(hist)) / max(total, 1)
    # Center around target_mean with controlled dynamic range
    lut = []
    for i in range(256):
        v = target_mean + (i - mean) * 0.55 * contrast
        lut.append(max(165, min(255, int(round(v)))))
    detail = gray.point(lut)
    return Image.merge("RGB", (detail, detail, detail))


def save_orm_roughness(gray_img, dest):
    """Pack grayscale roughness into glTF ORM layout (R=255 AO, G=roughness, B=255 Metallic)
    so metallicRoughnessTexture preserves exact metallicFactor on metals (B=1.0).
    """
    full = Image.new("L", gray_img.size, 255)
    orm = Image.merge("RGB", (full, gray_img.convert("L"), full))
    orm.save(dest, "JPEG", quality=82, optimize=True)


def lift_color_detail(img, lift_mix=0.22):
    """Preserve real material hue (brick/terracotta) while keeping highlights crisp under tint."""
    rgb = img.convert("RGB")
    white = Image.new("RGB", rgb.size, (245, 240, 232))
    return Image.blend(rgb, white, lift_mix)


def process_polyhaven():
    credits = [
        "# Texturas PBR arquitectónicas (CC0 / Dominio Público)\n",
        "Texturas descargadas desde [Poly Haven](https://polyhaven.com/) bajo licencia **CC0 1.0 Universal** (dominio público), optimizadas a 512×512 JPEG para entrega web ligera en GLB:\n",
    ]
    for name, (ph_id, mode) in ASSETS.items():
        print(f"Fetching {name} <- polyhaven:{ph_id} ...")
        files = fetch_json(f"https://api.polyhaven.com/files/{ph_id}")
        # Find diffuse, nor_gl, rough (or arm) at 1k jpg/png
        def pick_url(keys):
            for k in keys:
                if k in files and "1k" in files[k]:
                    entry = files[k]["1k"]
                    for fmt in ("jpg", "png"):
                        if fmt in entry:
                            return entry[fmt]["url"], k
            return None, None

        diff_url, diff_k = pick_url(["Diffuse", "diff", "col"])
        nor_url, nor_k = pick_url(["nor_gl", "Normal"])
        rough_url, rough_k = pick_url(["Rough", "rough", "arm"])

        if not diff_url or not nor_url:
            raise RuntimeError(f"Missing maps for {ph_id}: diff={diff_url}, nor={nor_url}, keys={list(files.keys())}")

        raw_diff = os.path.join(OUT_DIR, f"_tmp_{name}_diff.img")
        raw_nor = os.path.join(OUT_DIR, f"_tmp_{name}_nor.img")
        download_file(diff_url, raw_diff)
        download_file(nor_url, raw_nor)

        # Save 512x512 diffuse
        im_d = Image.open(raw_diff).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
        if mode == "neutral_tint":
            im_d = normalize_neutral_detail(im_d)
        else:
            im_d = lift_color_detail(im_d, 0.16)
        im_d.save(os.path.join(OUT_DIR, f"{name}_diff.jpg"), "JPEG", quality=84, optimize=True)

        # Save 512x512 OpenGL normal map
        im_n = Image.open(raw_nor).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
        im_n.save(os.path.join(OUT_DIR, f"{name}_nor.jpg"), "JPEG", quality=86, optimize=True)

        # Save 512x512 roughness map (extract G channel if arm)
        if rough_url:
            raw_r = os.path.join(OUT_DIR, f"_tmp_{name}_rough.img")
            download_file(rough_url, raw_r)
            im_r = Image.open(raw_r).resize((512, 512), Image.Resampling.LANCZOS)
            if rough_k == "arm":
                im_r = im_r.convert("RGB").split()[1]  # Green = Roughness
            else:
                im_r = ImageOps.grayscale(im_r)
            save_orm_roughness(im_r, os.path.join(OUT_DIR, f"{name}_rough.jpg"))
            os.remove(raw_r)

        os.remove(raw_diff)
        os.remove(raw_nor)
        credits.append(f"- `{name}`: Poly Haven [`{ph_id}`](https://polyhaven.com/a/{ph_id}) (CC0 1.0) — `{diff_k}`, `{nor_k}`, `{rough_k}`")

    # Procedural seamless 512x512 maps for glass_block and water_pool
    make_glass_block_maps()
    make_water_pool_maps()
    credits.append("- `glass_block`: mapa procedural de bloques de vidrio (dominio público, generado localmente)")
    credits.append("- `water_pool`: mapa procedural de ondas de agua para piscina (dominio público, generado localmente)")

    with open(os.path.join(OUT_DIR, "CREDITS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(credits) + "\n")
    print("Done! Saved all PBR textures.")


def make_glass_block_maps():
    """Seamless 4x4 grid of pillowed Art Deco glass blocks (512x512): albedo, normal_gl, roughness."""
    N = 512
    cells = 4
    cell = N // cells
    diff = Image.new("RGB", (N, N))
    nor = Image.new("RGB", (N, N))
    rough = Image.new("L", (N, N))
    dp, npix, rp = diff.load(), nor.load(), rough.load()

    for y in range(N):
        ly = (y % cell) / cell  # 0..1 inside one block
        dy_c = ly - 0.5
        for x in range(N):
            lx = (x % cell) / cell
            dx_c = lx - 0.5
            # Mortar border (0..0.06 and 0.94..1.0)
            edge = min(lx, 1.0 - lx, ly, 1.0 - ly)
            if edge < 0.055:
                dp[x, y] = (232, 228, 218)
                npix[x, y] = (128, 128, 255)
                rp[x, y] = 225
            else:
                # Pillowed glass dome + subtle wavy fluted interior optics
                u = (lx - 0.055) / 0.89
                v = (ly - 0.055) / 0.89
                wave_x = math.cos(u * math.pi) * 0.55 + 0.18 * math.sin(u * 4.0 * math.pi)
                wave_y = math.cos(v * math.pi) * 0.55 + 0.18 * math.sin(v * 4.0 * math.pi)
                nx, ny, nz = -wave_x * 0.45, wave_y * 0.45, 1.0
                inv = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
                r = int((nx * inv * 0.5 + 0.5) * 255)
                g = int((ny * inv * 0.5 + 0.5) * 255)
                b = int((nz * inv * 0.5 + 0.5) * 255)
                npix[x, y] = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
                # Subtle bright translucent glass variation
                shade = int(222 + 24 * math.sin(u * math.pi) * math.sin(v * math.pi))
                dp[x, y] = (shade - 6, shade + 4, shade + 2)
                rp[x, y] = int(38 + 25 * (1.0 - math.sin(u * math.pi) * math.sin(v * math.pi)))

    diff.save(os.path.join(OUT_DIR, "glass_block_diff.jpg"), "JPEG", quality=86, optimize=True)
    nor.save(os.path.join(OUT_DIR, "glass_block_nor.jpg"), "JPEG", quality=88, optimize=True)
    save_orm_roughness(rough, os.path.join(OUT_DIR, "glass_block_rough.jpg"))


def make_water_pool_maps():
    """Seamless 512x512 tropical swimming pool water caustic/ripple maps."""
    N = 512
    diff = Image.new("RGB", (N, N))
    nor = Image.new("RGB", (N, N))
    rough = Image.new("L", (N, N))
    dp, npix, rp = diff.load(), nor.load(), rough.load()
    two_pi = 2.0 * math.pi

    for y in range(N):
        v = y / N
        for x in range(N):
            u = x / N
            # Multi-frequency periodic ripples (strictly tileable on [0,1))
            hx = (0.35 * math.cos(two_pi * (3 * u + 2 * v)) * 3
                  - 0.25 * math.sin(two_pi * (5 * u - 3 * v)) * 5
                  + 0.12 * math.cos(two_pi * (8 * u + 7 * v)) * 8) * 0.08
            hy = (0.35 * math.cos(two_pi * (3 * u + 2 * v)) * 2
                  + 0.25 * math.sin(two_pi * (5 * u - 3 * v)) * 3
                  + 0.12 * math.cos(two_pi * (8 * u + 7 * v)) * 7) * 0.08
            nx, ny, nz = -hx, hy, 1.0
            inv = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            npix[x, y] = (
                int((nx * inv * 0.5 + 0.5) * 255),
                int((ny * inv * 0.5 + 0.5) * 255),
                int((nz * inv * 0.5 + 0.5) * 255),
            )
            caustic = 0.5 + 0.5 * math.sin(two_pi * (3 * u + 2 * v)) * math.cos(two_pi * (4 * u - 5 * v))
            c = int(218 + 34 * caustic)
            dp[x, y] = (c - 10, c + 2, c + 4)
            rp[x, y] = int(20 + 18 * (1.0 - caustic))

    diff.save(os.path.join(OUT_DIR, "water_pool_diff.jpg"), "JPEG", quality=85, optimize=True)
    nor.save(os.path.join(OUT_DIR, "water_pool_nor.jpg"), "JPEG", quality=88, optimize=True)
    save_orm_roughness(rough, os.path.join(OUT_DIR, "water_pool_rough.jpg"))


if __name__ == "__main__":
    process_polyhaven()
