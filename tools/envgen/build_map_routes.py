#!/usr/bin/python3
"""Build street-routed polylines for #city-map in recorrido-narrativo/highlights.js.

Queries FOSSGIS OSM OSRM pedestrian ('foot') routing (with router.project-osrm.org
fallback) for the 12 consecutive legs between the 13 stops in STOPS_GEO, projects
GeoJSON coordinates into the exact EPSG:3857 560x360 viewport from
tools/envgen/build_barranquilla_map.py, simplifies with Ramer-Douglas-Peucker
(epsilon = 0.85 px), anchors endpoints strictly to STOPS_GEO (x, y), and exports
MAP_ROUTE_LEGS into recorrido-narrativo/highlights.js.
"""

from __future__ import annotations

import json
import math
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HIGHLIGHTS_JS = ROOT / "recorrido-narrativo/highlights.js"

# Exact EPSG:3857 viewport constants from tools/envgen/build_barranquilla_map.py
SVG_W = 560
SVG_H = 360
ASPECT = SVG_W / SVG_H  # 14 / 9
ORIGIN_SHIFT = 20037508.342789244
CENTER_LAT = 10.9956
CENTER_LON = -74.7915
SPAN_Y_METERS = 2960.0
SPAN_X_METERS = SPAN_Y_METERS * ASPECT

RDP_EPSILON_PX = 0.85
ANCHOR_PROXIMITY_PX = 0.5
USER_AGENT = "BarranquillaArquitecturaDelTiempo/1.0"

FOSSGIS_FOOT_URL = (
    "https://routing.openstreetmap.de/routed-foot/route/v1/driving/"
    "{lon0},{lat0};{lon1},{lat1}?overview=full&geometries=geojson"
)
OSRM_FALLBACK_URL = (
    "https://router.project-osrm.org/route/v1/driving/"
    "{lon0},{lat0};{lon1},{lat1}?overview=full&geometries=geojson"
)


def ll_to_3857(lat: float, lon: float) -> tuple[float, float]:
    mx = lon * ORIGIN_SHIFT / 180.0
    my = math.log(math.tan((90.0 + lat) * math.pi / 360.0)) / (math.pi / 180.0)
    my = my * ORIGIN_SHIFT / 180.0
    return mx, my


def compute_bounds() -> tuple[float, float, float, float]:
    cx, cy = ll_to_3857(CENTER_LAT, CENTER_LON)
    xmin = cx - SPAN_X_METERS / 2.0
    xmax = cx + SPAN_X_METERS / 2.0
    ymin = cy - SPAN_Y_METERS / 2.0
    ymax = cy + SPAN_Y_METERS / 2.0
    return xmin, ymin, xmax, ymax


def project_point(
    lat: float, lon: float, bounds: tuple[float, float, float, float]
) -> tuple[float, float]:
    xmin, ymin, xmax, ymax = bounds
    mx, my = ll_to_3857(lat, lon)
    sx = (mx - xmin) / (xmax - xmin) * SVG_W
    sy = (ymax - my) / (ymax - ymin) * SVG_H
    return sx, sy


def parse_stops_geo(source: str) -> list[dict]:
    block_match = re.search(
        r"export const STOPS_GEO = Object\.freeze\(\{(?P<body>[\s\S]*?)\n\}\);",
        source,
    )
    if not block_match:
        raise RuntimeError("Could not find STOPS_GEO in highlights.js")
    body = block_match.group("body")
    entry_re = re.compile(
        r'"(?P<slug>[^"]+)":\s*\{(?P<fields>[^}]+)\}',
        re.MULTILINE,
    )
    stops: list[dict] = []
    for m in entry_re.finditer(body):
        fields = m.group("fields")
        lat = float(re.search(r"lat:\s*([-0-9.]+)", fields).group(1))
        lon = float(re.search(r"lon:\s*([-0-9.]+)", fields).group(1))
        x = float(re.search(r"x:\s*([-0-9.]+)", fields).group(1))
        y = float(re.search(r"y:\s*([-0-9.]+)", fields).group(1))
        stops.append(
            {
                "slug": m.group("slug"),
                "lat": lat,
                "lon": lon,
                "x": x,
                "y": y,
            }
        )
    if len(stops) != 13:
        raise RuntimeError(f"Expected 13 stops in STOPS_GEO, found {len(stops)}")
    return stops


def fetch_route_geojson(
    lat0: float, lon0: float, lat1: float, lon1: float
) -> tuple[list[list[float]], str, float]:
    urls = [
        ("fossgis-foot", FOSSGIS_FOOT_URL.format(lat0=lat0, lon0=lon0, lat1=lat1, lon1=lon1)),
        ("project-osrm-fallback", OSRM_FALLBACK_URL.format(lat0=lat0, lon0=lon0, lat1=lat1, lon1=lon1)),
    ]
    last_err: Exception | None = None
    for profile, url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if data.get("code") == "Ok" and data.get("routes"):
                route = data["routes"][0]
                coords = route["geometry"]["coordinates"]
                if len(coords) >= 2:
                    return coords, profile, float(route.get("distance", 0.0))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as err:
            last_err = err
    raise RuntimeError(f"All routing requests failed: {last_err}")


def point_segment_distance(
    p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]
) -> float:
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    len_sq = dx * dx + dy * dy
    if len_sq == 0.0:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / len_sq))
    proj_x = a[0] + t * dx
    proj_y = a[1] + t * dy
    return math.hypot(p[0] - proj_x, p[1] - proj_y)


def rdp(points: list[tuple[float, float]], epsilon: float) -> list[tuple[float, float]]:
    if len(points) <= 2:
        return list(points)
    start = points[0]
    end = points[-1]
    max_dist = -1.0
    max_idx = -1
    for idx in range(1, len(points) - 1):
        d = point_segment_distance(points[idx], start, end)
        if d > max_dist:
            max_dist = d
            max_idx = idx
    if max_dist > epsilon:
        left = rdp(points[: max_idx + 1], epsilon)
        right = rdp(points[max_idx:], epsilon)
        return left[:-1] + right
    return [start, end]


def clamp_round_pt(x: float, y: float) -> list[float]:
    cx = max(1.0, min(SVG_W - 1.0, x))
    cy = max(1.0, min(SVG_H - 1.0, y))
    return [round(cx, 1), round(cy, 1)]


def polyline_length(pts: list[list[float]]) -> float:
    return sum(
        math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        for i in range(len(pts) - 1)
    )


def simplify_and_anchor_leg(
    raw_projected: list[tuple[float, float]],
    start_anchor: list[float],
    end_anchor: list[float],
) -> list[list[float]]:
    simplified = rdp(raw_projected, RDP_EPSILON_PX)
    mid = [clamp_round_pt(x, y) for x, y in simplified[1:-1]]

    # Drop any adjacent intermediate vertices within 0.5 px of anchored endpoints
    while mid and math.hypot(mid[0][0] - start_anchor[0], mid[0][1] - start_anchor[1]) < ANCHOR_PROXIMITY_PX:
        mid.pop(0)
    while mid and math.hypot(mid[-1][0] - end_anchor[0], mid[-1][1] - end_anchor[1]) < ANCHOR_PROXIMITY_PX:
        mid.pop()

    # Deduplicate consecutive identical rounded points
    dedup_mid: list[list[float]] = []
    for pt in mid:
        if not dedup_mid or pt[0] != dedup_mid[-1][0] or pt[1] != dedup_mid[-1][1]:
            dedup_mid.append(pt)
    mid = dedup_mid

    # If raw OSRM had >= 3 points with a real turn (>= 0.5 px dev) and collapsed to 2,
    # retain the single maximum-deviation intermediate projected vertex.
    if not mid and len(raw_projected) >= 3:
        best_pt: tuple[float, float] | None = None
        best_dev = -1.0
        for p in raw_projected[1:-1]:
            dev = point_segment_distance(p, tuple(start_anchor), tuple(end_anchor))
            if dev > best_dev:
                best_dev = dev
                best_pt = p
        if best_pt is not None and best_dev >= ANCHOR_PROXIMITY_PX:
            cand = clamp_round_pt(best_pt[0], best_pt[1])
            d_start = math.hypot(cand[0] - start_anchor[0], cand[1] - start_anchor[1])
            d_end = math.hypot(cand[0] - end_anchor[0], cand[1] - end_anchor[1])
            if d_start >= ANCHOR_PROXIMITY_PX and d_end >= ANCHOR_PROXIMITY_PX:
                mid = [cand]

    return [list(start_anchor), *mid, list(end_anchor)]


def format_map_route_legs(legs: list[list[list[float]]], stops: list[dict]) -> str:
    lines = [
        "// 12 consecutive street-routed legs: index k routes STOPS[k] -> STOPS[k + 1] (k = 0..11)",
        "// Projected from FOSSGIS OSM pedestrian routing in EPSG:3857 onto SVG viewBox=\"0 0 560 360\".",
        "export const MAP_ROUTE_LEGS = Object.freeze([",
    ]
    for k, leg in enumerate(legs):
        s0 = stops[k]["slug"]
        s1 = stops[k + 1]["slug"]
        lines.append(f"  // Leg {k}: {s0} -> {s1} ({len(leg)} pts)")
        lines.append("  Object.freeze([")
        for x, y in leg:
            lines.append(f"    Object.freeze([{x:.1f}, {y:.1f}]),")
        lines.append("  ]),")
    lines.append("]);")
    return "\n".join(lines)


def update_highlights_js(source: str, formatted_export: str) -> str:
    pattern = re.compile(
        r"(?:// 12 consecutive street-routed legs:[\s\S]*?)?"
        r"export const MAP_ROUTE_LEGS = Object\.freeze\(\[[\s\S]*?\]\);\s*",
        re.MULTILINE,
    )
    if pattern.search(source):
        updated = pattern.sub(formatted_export + "\n", source, count=1)
    else:
        updated = source.rstrip() + "\n\n" + formatted_export + "\n"
    return updated


def main() -> None:
    source = HIGHLIGHTS_JS.read_text(encoding="utf-8")
    stops = parse_stops_geo(source)
    bounds = compute_bounds()

    legs: list[list[list[float]]] = []
    total_poly = 0.0
    total_straight = 0.0
    turning_legs = 0

    print("Building 12 street-routed legs (FOSSGIS OSM pedestrian profile):")
    for k in range(len(stops) - 1):
        a = stops[k]
        b = stops[k + 1]
        raw_coords, profile, meters = fetch_route_geojson(a["lat"], a["lon"], b["lat"], b["lon"])
        raw_proj = [project_point(lat, lon, bounds) for lon, lat in raw_coords]
        start_anchor = [a["x"], a["y"]]
        end_anchor = [b["x"], b["y"]]
        leg = simplify_and_anchor_leg(raw_proj, start_anchor, end_anchor)

        poly_len = polyline_length(leg)
        straight_len = math.hypot(b["x"] - a["x"], b["y"] - a["y"])
        ratio = poly_len / straight_len if straight_len > 0 else 1.0
        total_poly += poly_len
        total_straight += straight_len
        if len(leg) >= 3 and poly_len > 1.01 * straight_len:
            turning_legs += 1

        legs.append(leg)
        print(
            f"  Leg {k:2d}: {a['slug']:25s} -> {b['slug']:25s} | "
            f"profile={profile} osrm_m={meters:6.1f} | "
            f"raw={len(raw_proj):3d} simp={len(leg):2d} | "
            f"poly={poly_len:6.2f}px straight={straight_len:6.2f}px ratio={ratio:.3f}"
        )

    agg_ratio = total_poly / total_straight if total_straight > 0 else 1.0
    print(
        f"\nSummary: turning_legs={turning_legs}/12, "
        f"total_poly={total_poly:.2f}px, total_straight={total_straight:.2f}px, "
        f"agg_ratio={agg_ratio:.4f}"
    )

    if turning_legs < 10:
        raise RuntimeError(f"Expected >= 10 turning legs, got {turning_legs}")
    if total_poly <= 1.05 * total_straight:
        raise RuntimeError(f"Aggregate ratio {agg_ratio:.4f} <= 1.05")

    formatted = format_map_route_legs(legs, stops)
    updated_source = update_highlights_js(source, formatted)
    HIGHLIGHTS_JS.write_text(updated_source, encoding="utf-8")
    print(f"Updated {HIGHLIGHTS_JS}")


if __name__ == "__main__":
    main()
