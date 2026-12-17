// Compile South African relief from Mapzen Terrarium elevation data (USGS / NOAA).
// Run from the repository root with Node 22+, pngjs and sharp. Build-time only.
const fs = require("node:fs");

const { PNG } = require("pngjs");
const sharp = require("sharp");
const { setTimeout: wait } = require("node:timers/promises");
const national = process.argv.includes("--national"),
  regions = national ? { za: [-29, 25] } : { cape: [-33.85, 18.78] },
  cache = "dist/terrain",
  out = "custom_components/ha_water_watch_za/www";
for (const path of [cache, out]) fs.mkdirSync(path, { recursive: true });
const zoom = national ? 6 : 10,
  span = national ? 2300 : 156,
  size = national ? 1600 : 1400,
  world = 256 * 2 ** zoom;
const project = (lat, lon) => [
  (lon / 360 + 0.5) * world,
  ((1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2) * world,
];
async function readTile(x, y) {
  const file = `${cache}/${zoom}-${x}-${y}.png`;
  if (!fs.existsSync(file)) {
    for (let attempt = 0; attempt < 3; attempt++) {
      try {
        const r = await fetch(
          `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${zoom}/${x}/${y}.png`,
          { signal: AbortSignal.timeout(20000) },
        );
        if (!r.ok) throw Error(String(r.status));
        const buf = Buffer.from(await r.arrayBuffer());
        PNG.sync.read(buf);
        fs.writeFileSync(file, buf);
        break;
      } catch (err) {
        if (attempt === 2) throw err;
        await wait(1000 * (attempt + 1));
      }
    }
  }
  return PNG.sync.read(fs.readFileSync(file)).data;
}

async function build([name, [lat, lon]]) {
  const step = span / size,
    tiles = new Map();
  const coord = (x, y) => {
    const phi = lat + ((size / 2 - y) * step) / 111.195;
    return project(
      phi,
      lon +
        ((x - size / 2) * step) / (111.195 * Math.cos((lat * Math.PI) / 180)),
    );
  };
  const [left, top] = coord(-16, -16),
    [right, bottom] = coord(size + 16, size + 16);
  const queue = [];
  for (let y = Math.floor(top / 256); y <= Math.floor(bottom / 256); y++) {
    for (
      let x = Math.floor(left / 256) - 1;
      x <= Math.floor(right / 256) + 1;
      x++
    ) {
      if (x * 256 > right + 12 || x * 256 + 256 < left - 12) continue;
      queue.push([x, y]);
    }
  }
  async function worker() {
    while (queue.length) {
      const [x, y] = queue.shift();
      tiles.set(x + y * 2 ** zoom, await readTile(x, y));
    }
  }
  await Promise.all([worker(), worker(), worker()]);
  function height(x, y) {
    const buf = tiles.get((x >> 8) + (y >> 8) * 2 ** zoom);
    const i = ((x & 255) + 256 * (y & 255)) * 4;
    return buf[i] * 256 + buf[i + 1] + buf[i + 2] / 256 - 32768;
  }
  const len = size + 8,
    heights = new Float32Array(len * len);
  for (let y = 0; y < len; y++)
    for (let x = 0; x < len; x++) {
      const [px, py] = coord(x - 4, y - 4),
        ix = Math.floor(px),
        iy = Math.floor(py);
      const a = px - ix,
        b = py - iy;
      heights[y * len + x] =
        (1 - b) * ((1 - a) * height(ix, iy) + a * height(ix + 1, iy)) +
        b * ((1 - a) * height(ix, iy + 1) + a * height(ix + 1, iy + 1));
    }
  const rgb = Buffer.alloc(size * size * 3);
  const clamp = (v) => Math.max(0, Math.min(1, v));
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      const i = (y + 4) * len + x + 4,
        z = heights[i];
      const dx = heights[i + 1] - heights[i - 1],
        dy = heights[i + len] - heights[i - len];
      const relief = Math.tanh(
        (dx + dy) / 65 +
          (heights[i + 3] +
            heights[i + 3 * len] -
            heights[i - 3] -
            heights[i - 3 * len]) /
            280,
      );
      const coast = clamp((z + 2) / 5);
      const contour =
        z > 40 &&
        Math.abs((z % 200) - 100) < Math.min(20, Math.hypot(dx, dy) * 0.36)
          ? 5
          : 0;
      const tone =
        relief * (national ? 14 : 26) + clamp(z / 1800) * 7 + contour;
      const ocean = clamp(1 + z / 120) * 4;
      const pixel = (y * size + x) * 3;
      rgb[pixel] = Math.max(3, Math.round(6 + coast * (15 + tone * 0.88)));
      rgb[pixel + 1] = Math.round(19 + ocean + coast * (21 + tone));
      rgb[pixel + 2] = Math.round(36 + ocean + coast * (20 + tone * 1.12));
    }
  const result = await sharp(rgb, {
    raw: { width: size, height: size, channels: 3 },
  })
    .webp({ quality: 88 })
    .toFile(`${out}/${name}.webp`);
  console.log(name, result.size);
}
(async () => {
  for (const region of Object.entries(regions)) await build(region);
})();
