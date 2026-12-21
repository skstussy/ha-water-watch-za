"""Build local map search points from the same City polygons used for setup."""

import json
from pathlib import Path
from urllib.request import urlopen

from custom_components.ha_water_watch_za.const import GIS


def interior_point(geometry):
    """Pick the midpoint of a wide interior chord, avoiding holes and concave edges."""
    polygons = geometry["coordinates"]
    if geometry["type"] == "Polygon":
        polygons = [polygons]
    best = 0
    point = None
    for rings in polygons:
        ys = [y for _, y in rings[0]]
        for fraction in (0.5, 0.4, 0.6, 0.3, 0.7):
            y = min(ys) + fraction * (max(ys) - min(ys))
            xs = sorted(
                x1 + (x2 - x1) * (y - y1) / (y2 - y1)
                for ring in rings
                for (x1, y1), (x2, y2) in zip(ring, ring[1:], strict=False)
                if (y1 > y) != (y2 > y)
            )
            for left, right in zip(xs[::2], xs[1::2], strict=True):
                if right - left > best:
                    best = right - left
                    point = [round((left + right) / 2, 5), round(y, 5)]
    if not point:
        raise ValueError("No interior point")
    return point


if __name__ == "__main__":
    with urlopen(GIS, timeout=40) as response:
        features = json.load(response)["features"]
    points = {
        f["properties"]["OFC_SBRB_NAME"].strip().upper(): interior_point(f["geometry"])
        for f in features
    }
    target = Path("custom_components/ha_water_watch_za/www/suburbs.json")
    target.write_text(
        "{\n"
        + ",\n".join(
            f"  {json.dumps(k, ensure_ascii=False)}: {json.dumps(points[k])}"
            for k in sorted(points)
        )
        + "\n}\n",
        encoding="utf8",
        newline="\n",
    )
