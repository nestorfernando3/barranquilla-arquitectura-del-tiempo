#!/usr/bin/python3
"""Build the self-hosted Barranquilla cartographic basemap for recorrido-narrativo.

Fetches high-DPI (192 dpi) Esri World Dark Gray Base (OpenStreetMap / Esri / HERE
contributors) in exact Web Mercator (EPSG:3857) at a strict 14:9 aspect ratio
(1120x720 -> SVG viewBox 560x360), applies an editorial coastal navy/sea-teal/sand
color grade, encodes to WebP (< 150 KB), and prints exact projected (x, y)
coordinates for all 13 architectural stops and 3 neighborhood labels.
"""

from __future__ import annotations

import math
import subprocess
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT_WEBP = ROOT / "recorrido-narrativo/assets/barranquilla-map.webp"
RAW_CACHE = Path(tempfile.gettempdir()) / "baq-esri-dark-gray-1120x720.png"

SVG_W = 560
SVG_H = 360
OUT_W = 1120
OUT_H = 720
ASPECT = SVG_W / SVG_H  # 14 / 9 = 1.555555...

# Web Mercator (EPSG:3857) half-world circumference in meters
ORIGIN_SHIFT = 20037508.342789244

USER_AGENT = "BarranquillaArquitecturaDelTiempo/1.0"
ESRI_EXPORT_URL = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/"
    "Canvas/World_Dark_Gray_Base/MapServer/export"
)

# Exact OSM / verified WGS84 rooftop coordinates for all 13 Barranquilla stops
STOPS = [
    ("estacion-montoya", 10.98954, -74.77957),
    ("iglesia-san-nicolas", 10.98015, -74.77796),
    ("antigua-aduana", 10.98841, -74.77888),
    ("banco-dugand", 10.98139, -74.77611),
    ("hotel-el-prado", 10.99916, -74.80031),
    ("estadio-romelio-martinez", 10.99382, -74.80706),
    ("cine-rex", 10.98489, -74.77980),
    ("edificio-scadta", 10.98379, -74.77782),
    ("intendencia-fluvial", 10.98578, -74.77583),
    ("teatro-colon", 10.98625, -74.78397),
    ("edificio-garcia", 10.98658, -74.78654),
    ("bellas-artes", 10.99693, -74.79850),
    ("caja-agraria", 10.98392, -74.77728),
]

NEIGHBORHOOD_LABELS = [
    ("EL PRADO", 11.0004, -74.7958),
    ("VÍA 40", 10.9942, -74.7804),
    ("PASEO BOLÍVAR", 10.9832, -74.7838),
    ("CENTRO", 10.9782, -74.7788),
]

# Viewport in EPSG:3857 meters: frames all 13 stops across El Prado, Centro,
# Paseo Bolívar, and Vía 40 / Zona Portuaria while showcasing the real Caño de
# las Compañías, Caño de la Auyama, and Río Magdalena along the eastern shore,
# with zero geographic stretching (exact 14:9).
CENTER_LAT = 10.9896
CENTER_LON = -74.7890
SPAN_Y_METERS = 3220.0
SPAN_X_METERS = SPAN_Y_METERS * ASPECT  # 5008.888... m (exact 14:9 in EPSG:3857)


def ll_to_3857(lat: float, lon: float) -> tuple[float, float]:
    mx = lon * ORIGIN_SHIFT / 180.0
    my = math.log(math.tan((90.0 + lat) * math.pi / 360.0)) / (math.pi / 180.0)
    my = my * ORIGIN_SHIFT / 180.0
    return mx, my


def mercator_to_ll(mx: float, my: float) -> tuple[float, float]:
    lon = (mx / ORIGIN_SHIFT) * 180.0
    lat = (my / ORIGIN_SHIFT) * 180.0
    lat = 180.0 / math.pi * (2.0 * math.atan(math.exp(lat * math.pi / 180.0)) - math.pi / 2.0)
    return lat, lon


def compute_bounds() -> tuple[float, float, float, float]:
    cx, cy = ll_to_3857(CENTER_LAT, CENTER_LON)
    xmin = cx - SPAN_X_METERS / 2.0
    xmax = cx + SPAN_X_METERS / 2.0
    ymin = cy - SPAN_Y_METERS / 2.0
    ymax = cy + SPAN_Y_METERS / 2.0
    return xmin, ymin, xmax, ymax


def fetch_basemap(bounds: tuple[float, float, float, float], force: bool = False) -> Image.Image:
    xmin, ymin, xmax, ymax = bounds
    cache_key = f"{xmin:.1f}_{ymin:.1f}_{xmax:.1f}_{ymax:.1f}"
    cache_file = RAW_CACHE.with_name(f"baq-esri-{abs(hash(cache_key))}.png")

    if not force and cache_file.exists() and cache_file.stat().st_size > 10000:
        return Image.open(cache_file).convert("RGB")

    url = (
        f"{ESRI_EXPORT_URL}"
        f"?bbox={xmin:.4f},{ymin:.4f},{xmax:.4f},{ymax:.4f}"
        f"&bboxSR=3857&imageSR=3857&size={OUT_W},{OUT_H}&dpi=192&format=png32&f=image"
    )
    tmp = cache_file.with_suffix(".tmp.png")
    try:
        subprocess.run(
            ["curl", "-fsSL", "-A", USER_AGENT, "--max-time", "30", url, "-o", str(tmp)],
            check=True,
        )
        tmp.replace(cache_file)
    except Exception:
        tmp.unlink(missing_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as resp:
            cache_file.write_bytes(resp.read())

    return Image.open(cache_file).convert("RGB")


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def grade_map(img: Image.Image) -> Image.Image:
    """Color-grade Esri Dark Gray Base into Barranquilla coastal navy/sea-teal/sand."""
    arr = np.asarray(img, dtype=np.float32)
    lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]

    # Compress bright micro-label spikes (> 108) back toward subtle secondary-street tone
    # so major boulevards (~96..106) stay crisp without tiny distracting white text dots.
    over = np.maximum(0.0, lum - 107.0)
    lum_clean = np.where(lum > 107.0, 107.0 - over * 0.45, lum)

    # Layer masks in raw Esri luminance space:
    # Water: ~28..45, Shoreline transition: ~46..64, Land: ~70..71,
    # Building footprints: ~72..76, Minor streets: ~77..86, Major boulevards: ~87..106
    water_mask = 1.0 - smoothstep(42.0, 62.0, lum_clean)
    shore_mask = smoothstep(38.0, 52.0, lum_clean) * (1.0 - smoothstep(54.0, 67.0, lum_clean))
    bldg_t = smoothstep(71.5, 76.5, lum_clean) * (1.0 - smoothstep(76.5, 81.0, lum_clean))
    minor_t = smoothstep(75.5, 86.5, lum_clean)
    major_t = smoothstep(85.5, 103.5, lum_clean)

    # Editorial palette harmonized with #0c1b29 / #102436
    land_col = np.array([15.0, 31.0, 46.0], dtype=np.float32)        # #0f1f2e deep coastal slate-navy
    bldg_col = np.array([21.0, 41.0, 58.0], dtype=np.float32)        # #15293a whisper-quiet block texture
    water_col = np.array([24.0, 63.0, 88.0], dtype=np.float32)       # #183f58 muted sea-teal Magdalena
    shore_col = np.array([58.0, 114.0, 138.0], dtype=np.float32)     # #3a728a delicate waterfront edge
    minor_col = np.array([56.0, 82.0, 102.0], dtype=np.float32)      # #385266 crisp street grid
    major_col = np.array([124.0, 146.0, 156.0], dtype=np.float32)    # #7c929c warm-ivory slate boulevards

    # Compose land -> subtle blocks -> minor streets -> major boulevards
    out = land_col * (1.0 - bldg_t[..., None] * 0.65) + bldg_col * (bldg_t[..., None] * 0.65)
    out = out * (1.0 - minor_t[..., None]) + minor_col * minor_t[..., None]
    out = out * (1.0 - major_t[..., None]) + major_col * major_t[..., None]

    # Subtle urban park depth variation (lum ~63..70)
    park_mask = smoothstep(62.0, 67.5, lum_clean) * (1.0 - smoothstep(68.2, 70.8, lum_clean))
    park_col = np.array([18.0, 40.0, 52.0], dtype=np.float32)
    out = out * (1.0 - park_mask[..., None] * 0.6) + park_col * (park_mask[..., None] * 0.6)

    # Composite water and delicate coastal contour
    out = out * (1.0 - water_mask[..., None]) + water_col * water_mask[..., None]
    out = out * (1.0 - shore_mask[..., None] * 0.62) + shore_col * (shore_mask[..., None] * 0.62)

    # Subtle edge vignette so the map settles into its architectural border
    yy, xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    nx = (xx / (OUT_W - 1) - 0.5) * 2.0
    ny = (yy / (OUT_H - 1) - 0.5) * 2.0
    vig = 1.0 - 0.12 * np.clip(nx * nx * 0.55 + ny * ny * 0.75 - 0.35, 0.0, 1.0)
    out = np.clip(out * vig[..., None], 0.0, 255.0)

    graded = Image.fromarray((out + 0.5).astype(np.uint8))
    return graded


def project_point(lat: float, lon: float, bounds: tuple[float, float, float, float]) -> tuple[float, float]:
    xmin, ymin, xmax, ymax = bounds
    mx, my = ll_to_3857(lat, lon)
    sx = (mx - xmin) / (xmax - xmin) * SVG_W
    sy = (ymax - my) / (ymax - ymin) * SVG_H
    return sx, sy


def repel_close_points(
    points: list[tuple[str, float, float]],
    min_dist: float = 18.5,
    margin: float = 20.0,
    iterations: int = 80,
) -> list[tuple[str, float, float]]:
    """Minimal iterative repulsion ONLY if any two markers are closer than min_dist."""
    orig = [(x, y) for _, x, y in points]
    coords = [[x, y] for _, x, y in points]
    n = len(coords)

    for _ in range(iterations):
        moved = False
        for i in range(n):
            for j in range(i + 1, n):
                dx = coords[j][0] - coords[i][0]
                dy = coords[j][1] - coords[i][1]
                dist = math.hypot(dx, dy)
                if dist < min_dist:
                    moved = True
                    if dist < 1e-4:
                        dx, dy, dist = 1.0, 0.0, 1.0
                    push = (min_dist - dist) * 0.52
                    ux, uy = dx / dist, dy / dist
                    coords[i][0] -= ux * push
                    coords[i][1] -= uy * push
                    coords[j][0] += ux * push
                    coords[j][1] += uy * push
        for i in range(n):
            coords[i][0] = coords[i][0] * 0.96 + orig[i][0] * 0.04
            coords[i][1] = coords[i][1] * 0.96 + orig[i][1] * 0.04
            coords[i][0] = max(margin, min(SVG_W - margin, coords[i][0]))
            coords[i][1] = max(margin, min(SVG_H - margin, coords[i][1]))
        if not moved:
            break

    return [(points[i][0], round(coords[i][0], 1), round(coords[i][1], 1)) for i in range(n)]


def encode_webp(img: Image.Image, out_path: Path, quality: int = 86) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_png = Path(tmp.name)
    try:
        img.save(tmp_png, format="PNG")
        subprocess.run(
            ["cwebp", "-quiet", "-q", str(quality), "-m", "6", str(tmp_png), "-o", str(out_path)],
            check=True,
        )
    finally:
        tmp_png.unlink(missing_ok=True)
    return out_path.stat().st_size


def main() -> None:
    bounds = compute_bounds()
    xmin, ymin, xmax, ymax = bounds
    lat_s, lon_w = mercator_to_ll(xmin, ymin)
    lat_n, lon_e = mercator_to_ll(xmax, ymax)
    print(f"Geographic viewport: lat [{lat_s:.5f}, {lat_n:.5f}], lon [{lon_w:.5f}, {lon_e:.5f}]")
    print(f"Aspect check: {(xmax - xmin) / (ymax - ymin):.6f} vs {SVG_W / SVG_H:.6f}")

    raw_img = fetch_basemap(bounds)
    graded = grade_map(raw_img)
    size_bytes = encode_webp(graded, OUT_WEBP, quality=78)
    print(f"Wrote {OUT_WEBP} ({size_bytes / 1024:.1f} KB)")

    raw_stops = [(slug, *project_point(lat, lon, bounds)) for slug, lat, lon in STOPS]
    adj_stops = repel_close_points(raw_stops, min_dist=13.5)

    print("\nStop projections (560x360):")
    for (slug, rx, ry), (_, ax, ay) in zip(raw_stops, adj_stops):
        delta = math.hypot(ax - rx, ay - ry)
        print(f"  {slug:26s} raw=({rx:5.1f}, {ry:5.1f})  final=({ax:5.1f}, {ay:5.1f})  delta={delta:4.1f}")

    min_pair = (999.0, "", "")
    for i in range(len(adj_stops)):
        for j in range(i + 1, len(adj_stops)):
            d = math.hypot(adj_stops[i][1] - adj_stops[j][1], adj_stops[i][2] - adj_stops[j][2])
            if d < min_pair[0]:
                min_pair = (d, adj_stops[i][0], adj_stops[j][0])
    print(f"Min pairwise distance: {min_pair[0]:.1f} ({min_pair[1]} <-> {min_pair[2]})")

    print("\nNeighborhood labels (560x360):")
    for name, lat, lon in NEIGHBORHOOD_LABELS:
        lx, ly = project_point(lat, lon, bounds)
        print(f"  {name:16s} ({lx:5.1f}, {ly:5.1f})")


if __name__ == "__main__":
    main()
