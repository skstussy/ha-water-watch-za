"""Check the packaged PNG files and their Home Assistant brand dimensions."""

import struct
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "custom_components/ha_water_watch_za"


def size(asset):
    data = (BASE / asset).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert data[25] == 6  # Truecolour with alpha
    return struct.unpack(">II", data[16:24])


def test_brand_assets():
    assert size("www/icon.png") == (128, 128)
    for name in ("icon", "logo", "dark_logo"):
        w, h = size(f"brand/{name}.png")
        assert size(f"brand/{name}@2x.png") == (w * 2, h * 2)
        if name == "icon":
            assert w == h == 256
        else:
            assert w > h and 128 <= h <= 256
    assert size("brand/logo.png") == size("brand/dark_logo.png")
