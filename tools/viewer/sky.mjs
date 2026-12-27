// The living air of the viewer: sky, sea, birds and the light in the shade. index.html loads this file and
// calls it at a few places; `sky=0` leaves it out and gives the plain sky of before.
//
// One idea holds it together: `airBehind` says what stands behind everything toward a direction,
// the clear sky above the horizon and the far, hazy sea (or the haze over the land) below it. The sky draws
// it, the sea fades into it and so do the hills and the houses (it is their fog), so nothing has a seam.
//
// Two layers: the city (0) and what lives (LIVE: sky, sea, birds). In High the city is drawn once and kept
// as a picture with its distances; while the camera rests only the live layer is drawn again on top of it.
import * as THREE from 'three';

export const LIVE = 1;
export const GROUND = 2;     // a mark on ground, walls and roofs: what is drawn when the land is seen from above
export const ASIDE = 3;      // the tiles' own flat sea: nothing draws it, a click still finds it

// ---------------------------------------------------------------- looks
// Colors of light are linear (1 is a white wall in the sun, about). `top`, `mid`, `low`: the clear sky
// overhead, half way down and at the horizon; `away` and `warm`: the horizon across from the sun and under it.
// land: the country past the last tile, before the haze takes it; pale: that haze seen from high up. thrown: the tone of the light that ground and
// sunny walls throw back into the shade (its brightness is 1); without it the shade keeps three.js's even light.
// band: how fast the horizon's color fades upward; rise: how fast the middle turns into the top; gilt: how much of
// the blue is gone toward the sun.
// lobes: the light round the sun, wide, middle and close. disc: the sun's or the moon's own light, and its size
// in radians. clouds: see `cloudMap`; sunlit, shaded: the light on their two sides; wisp: the high ice clouds.
// stars: how bright they are; height: where the sun stands in the sky, in degrees, when that is not where the light
// comes from (at dusk it is under the horizon, while the last light still falls the way the golden light did).
const EVENING = { base: 1700, heaps: 5, wisps: 8, density: 0.028, soft: 210, lumps: [150, 95, 32], bars: [
  // compass direction, meters away, length, width, thickness, turned by so many degrees
  [240, 15000, 8200, 1200, 330, 4], [213, 19000, 12000, 1500, 330, -5], [228, 11800, 4800, 800, 210, 8],
  [257, 12000, 5600, 1000, 290, 2], [285, 17000, 10000, 1500, 360, -3], [312, 14000, 4600, 1000, 290, 6],
  [195, 13000, 6000, 1000, 280, 5], [170, 16500, 9000, 1300, 330, 0], [140, 13500, 5500, 1000, 300, -6],
  [95, 17000, 10000, 1400, 350, 3], [50, 14000, 7000, 1200, 330, 5], [15, 18000, 9500, 1400, 330, -4],
  [345, 12500, 4400, 1000, 290, 3], [266, 7400, 2400, 900, 280, 14], [201, 6400, 1800, 760, 250, -10],
  [120, 6800, 2400, 900, 300, 10], [20, 7600, 2600, 900, 310, -8]] };     // golden hour and dusk have the same clouds
const LOOKS = {
  noon: {
    top: [0.052, 0.190, 0.560], mid: [0.190, 0.430, 0.840], low: [0.640, 0.820, 0.950],
    away: [0.560, 0.770, 0.950], warm: [0.760, 0.870, 0.930], band: 9.0, rise: 1.7, gilt: 0.0,
    glow: [1.0, 0.90, 0.72], lobes: [0.05, 0.10, 0.42], disc: [40, 38, 33], size: 0.0060,
    clouds: { base: 1150, heaps: 20, bars: [], wisps: 4, density: 0.022, soft: 190, lumps: [210, 105, 34] },
    sunlit: [1.42, 1.36, 1.24], shaded: [0.38, 0.47, 0.62], wisp: [0.95, 0.98, 1.0], wispy: 0.50, reach: 24000,
    deep: [0.010, 0.110, 0.250], shallow: [0.09, 0.36, 0.42], pond: 0.75, beam: [3.0, 2.45, 1.68], glitter: 0.10, sheen: 0.01, clear: 14000,
    foam: [0.94, 0.98, 1.02], sand: [0.66, 0.56, 0.36], land: [0.27, 0.27, 0.15], pale: [0.36, 0.62, 0.92], thrown: [1.17, 0.98, 0.72],
  },
  golden: {
    top: [0.045, 0.130, 0.350], mid: [0.185, 0.325, 0.520], low: [1.000, 0.555, 0.220],
    away: [0.500, 0.335, 0.335], warm: [2.050, 0.850, 0.175], band: 9.0, rise: 1.9, gilt: 1.0,
    glow: [1.0, 0.71, 0.35], lobes: [0.20, 0.50, 2.2], disc: [60, 42, 22], size: 0.0072,
    clouds: EVENING,
    sunlit: [2.55, 1.22, 0.50], shaded: [0.235, 0.205, 0.285], wisp: [1.50, 0.84, 0.50], wispy: 0.62, reach: 30000,
    deep: [0.018, 0.050, 0.085], shallow: [0.10, 0.17, 0.16], pond: 0.42, beam: [4.2, 2.77, 1.60], glitter: 0.075, sheen: 0.01, clear: 11000,
    foam: [1.12, 0.94, 0.77], sand: [0.56, 0.45, 0.28], land: [0.31, 0.23, 0.13], pale: [0.42, 0.46, 0.52], thrown: [1.32, 0.93, 0.60],
    stars: 0, height: 14,
  },
  dusk: {
    top: [0.024, 0.058, 0.185], mid: [0.090, 0.138, 0.305], low: [0.720, 0.300, 0.150],
    away: [0.150, 0.130, 0.245], warm: [1.450, 0.470, 0.110], band: 7.5, rise: 1.7, gilt: 0.35,
    glow: [1.0, 0.46, 0.20], lobes: [0.16, 0.0, 0.0], disc: [0, 0, 0], size: 0.0072,
    clouds: EVENING,
    sunlit: [0.90, 0.34, 0.22], shaded: [0.075, 0.078, 0.150], wisp: [0.80, 0.34, 0.27], wispy: 0.50, reach: 30000,
    deep: [0.008, 0.022, 0.052], shallow: [0.035, 0.066, 0.095], pond: 0.16, beam: [0, 0, 0], glitter: 0.075, sheen: 0.01, clear: 11000,
    foam: [0.30, 0.31, 0.42], sand: [0.13, 0.12, 0.13], land: [0.085, 0.072, 0.075], pale: [0.115, 0.130, 0.205], thrown: [1.22, 0.96, 0.80],
    stars: 0.55, height: -4,
  },
  night: {
    top: [0.0085, 0.0140, 0.0345], mid: [0.0150, 0.0235, 0.0560], low: [0.0330, 0.0490, 0.0960],
    away: [0.0290, 0.0430, 0.0850], warm: [0.0400, 0.0560, 0.1060], band: 6.0, rise: 1.6, gilt: 0.0,
    glow: [0.55, 0.68, 1.0], lobes: [0.012, 0.016, 0.050], disc: [1.12, 1.10, 1.02], size: 0.0080,
    clouds: { base: 1500, heaps: 5, wisps: 3, density: 0.018, soft: 230, lumps: [180, 100, 34], bars: [
      [230, 14000, 8000, 1200, 300, 4], [262, 11000, 4000, 1000, 280, -8], [185, 15000, 7000, 1100, 300, 6],
      [310, 16000, 9000, 1300, 320, 3], [40, 13000, 6000, 1100, 300, -5], [110, 15500, 8000, 1200, 320, 5]] },
    sunlit: [0.150, 0.170, 0.215], shaded: [0.022, 0.026, 0.044], wisp: [0.085, 0.095, 0.120], wispy: 0.35, reach: 26000,
    deep: [0.0036, 0.0090, 0.0240], shallow: [0.009, 0.020, 0.034], pond: 0.06, beam: [0.7, 0.8, 1.05], glitter: 0.22, sheen: 0.10, clear: 12000,
    foam: [0.085, 0.100, 0.135], sand: [0.013, 0.015, 0.020], land: [0.0120, 0.0180, 0.0290], pale: [0.0240, 0.0380, 0.0780],
    stars: 1,
  },
};

// ---------------------------------------------------------------- numbers from the seed
// Every feature draws from its own dice, so a change to one never moves another.
function dice(seed, purpose) {
  let h = 2166136261 ^ seed;
  for (const c of purpose) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const between = (roll, a, b) => a + (b - a) * roll();

// ---------------------------------------------------------------- the air, in every shader
const f1 = (v) => v.toFixed(4);
const BOX_DOTS = 2048;       // the near shadow map, dots along a side
const DOME_BEND = 0.7;       // a round picture of the sky: the zenith in the middle, more room near the horizon
const LOW_CLOUDS = 640;      // meters: the thickest cloud above its flat foot
const ICE_HEIGHT = 8500;     // meters: the thin ice clouds

const AIR = /* glsl */`
uniform vec3 airSun;                               // toward the sun, at night toward the moon
uniform vec3 airTop, airMid, airLow, airAway, airWarm, airGlow, airLobes;
uniform vec3 airShape;                             // see band, rise and gilt in LOOKS
uniform vec2 airFog;
uniform float airReach;                            // meters: how clear the air is over the sea
uniform vec4 airShore;                             // the map of the tiles: xy its middle, zw half its size
uniform sampler2D airCoast;                        // along its edge, by the direction from the middle: 1 water, 0 land
uniform sampler2D airMirror;                       // the sky as a small round picture, blurred in its mipmaps
uniform vec3 airDeep, airBeam, airLand, airPale;
uniform vec3 airSea;                               // mean square slope of the open sea's waves, strength of the glitter, its far sheen

vec2 airDomeAt(vec3 d) {
  float r = 1.0 - pow(clamp(d.y, 0.0, 1.0), ${f1(DOME_BEND)});
  return 0.5 + 0.5 * r * d.xz / max(length(d.xz), 1e-4);
}

// the clear sky toward d, without the disc of the sun and without clouds
vec3 airClear(vec3 d) {
  float y = max(d.y, 0.0);
  float side = 0.5 + 0.5 * dot(d.xz, airSun.xz) / max(length(d.xz) * length(airSun.xz), 1e-4);   // 1 under the sun
  vec3 low = mix(airAway, airLow, smoothstep(0.0, 0.62, side));
  low = mix(low, airWarm, pow(side, 7.0));
  vec3 c = mix(airMid, airTop, 1.0 - exp(-y * airShape.y));
  c = mix(c, low, exp(-y * airShape.x * (1.0 - 0.42 * side * side)));   // the warm band stands higher under the sun
  float g = max(dot(d, airSun), 0.0);
  c *= mix(vec3(1.0), vec3(1.10, 0.90, 0.50), airShape.z * pow(0.5 + 0.5 * dot(d, airSun), 14.0));
  return c + airGlow * (airLobes.x * pow(g, 6.0) + airLobes.y * pow(g, 48.0) + airLobes.z * pow(g, 900.0));
}

// What the sea sends to the eye. v: toward the eye; s: slope of the wave drawn here; m: mean square slope of the
// waves too small to draw; lit: 1 in the sun. rgb: mirrored sky and glitter; a: how much of the light is mirrored.
vec4 airWater(vec3 v, vec2 s, float m, float lit) {
  float rough = sqrt(m);
  vec3 n = normalize(vec3(-s.x, 1.0, -s.y));
  float facing = clamp(dot(n, v), 0.0, 1.0);
  // a rough sea mirrors less at a flat angle than a pond does (Bruneton 2010): that is the line at the horizon
  float f = 0.02 + 0.98 * pow(1.0 - facing, 5.0 * exp(-2.69 * rough)) / (1.0 + 22.7 * pow(rough, 1.5));
  vec3 r = reflect(-v, n);
  r = normalize(vec3(r.x, abs(r.y) + 0.45 * rough, r.z));       // the waves that show lean toward the eye
  vec3 sky = textureLod(airMirror, airDomeAt(r), clamp(6.2 + log2(rough + 0.004), 0.0, 6.0)).rgb;
  // glitter: the share of the small waves that stand just right to mirror the sun
  vec3 h = normalize(v + airSun);
  vec2 need = -h.xz / max(h.y, 0.02) - s;
  float wide = m + 0.0005;
  float share = (exp(-dot(need, need) / wide) + airSea.z * exp(-dot(need, need) / (5.0 * wide))) / (3.14159 * wide);
  float fs = 0.02 + 0.98 * pow(1.0 - clamp(dot(v, h), 0.0, 1.0), 5.0);
  float up = max(v.y, 0.0), high = max(airSun.y, 0.02);
  float open = 1.0 / ((up + sqrt(up * up + wide * (1.0 - up * up))) * (high + sqrt(high * high + wide * (1.0 - high * high))));
  float glint = high * fs * share * open / pow(max(h.y, 0.02), 4.0) * airSea.y;
  return vec4(sky * f + airBeam * glint / (1.0 + 0.10 * glint) * lit, f);
}

// How much sea there is at a spot past the last tile: the coast goes on the way it left the map, sharp at the map's
// edge and softer with the distance.
float airOpen(vec2 at) {
  vec2 p = at - airShore.xy;
  float past = max(abs(p.x) / airShore.z, abs(p.y) / airShore.w) - 1.0;
  float bays = smoothstep(0.0, 0.8, past) * (0.010 * sin(1.7 * past + 1.0) + 0.004 * sin(6.3 * past + 2.0 * sin(2.9 * past)));
  return textureLod(airCoast, vec2(atan(p.y, p.x) / 6.283185 + bays, 0.5), 5.0 * smoothstep(0.0, 6.0, past)).r;
}

vec3 airHaze(vec3 d) { return airClear(normalize(vec3(d.x, 0.0, d.z) + 1e-6)); }

// That land, from the air a patchwork of parcels: sand, orchards in rows, ploughed earth, and paths between them.
// down: how steeply it is looked at; grain: meters under one dot of the screen, where rows and paths blur into one tone.
vec3 airFields(vec2 at, float down, float grain) {
  vec2 p = vec2(0.83 * at.x + 0.55 * at.y, 0.83 * at.y - 0.55 * at.x);
  p += 55.0 * sin(p.yx * 0.0037 + 1.3);
  vec2 size = vec2(210.0, 130.0), cell = floor(p / size), inside = fract(p / size), edge = size * (0.5 - abs(inside - 0.5));
  float whole = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453);                 // most are split in two
  float half_ = whole < 0.35 ? step(0.3 + whole, inside.x) : whole < 0.8 ? step(whole, inside.y) : 0.0;
  float k = fract(43.7 * whole + 0.37 * half_);
  vec3 kind = k < 0.40 ? vec3(1.16, 1.14, 1.10) : k < 0.72 ? vec3(0.62, 0.90, 0.56) : vec3(0.88, 0.78, 0.72);
  if (grain < 4.0) {
    float seen = smoothstep(4.0, 1.2, grain);
    vec2 row = p / 6.5;
    float any = fract(sin(dot(floor(row), vec2(26.65, 41.13))) * 24634.6345);          // no two trees alike
    float tree = smoothstep(0.38, 0.20, length(fract(row) - 0.5 + 0.26 * vec2(any - 0.5, fract(any * 7.3) - 0.5)) / (0.65 + 0.55 * any));
    if (k >= 0.40 && k < 0.72) kind = mix(kind, mix(vec3(0.74, 1.06, 0.68), vec3(0.36, 0.56, 0.32), tree), seen);
    kind = mix(kind, vec3(1.30, 1.24, 1.14), 0.7 * seen * smoothstep(3.4, 2.0, min(edge.x, edge.y)));
  }
  return airLand * mix(vec3(0.95), kind, 0.55 * smoothstep(0.04, 0.20, down));
}

// What stands behind everything toward d: the clear sky, and below the horizon the haze over the land or (sea: 1)
// the far sea.
vec3 airBehind(vec3 d, float sea) {
  if (d.y > 0.0) return airClear(d);
  float above = smoothstep(0.03, 0.30, -d.y);              // from high up the haze is paler and closes sooner
  vec3 haze = mix(airHaze(d), airPale, above);
  float eye = max(cameraPosition.y, 1.5);
  float far = min(eye / max(-d.y, 1e-5), 3570.0 * sqrt(eye));                    // no farther than the horizon
  vec3 land = mix(0.95 * airLand, haze, 1.0 - exp(-far / 3600.0));
  if (sea <= 0.0) return land;
  vec4 w = airWater(-d, vec2(0.0), airSea.x, 1.0);
  return mix(land, mix(w.rgb + airDeep * (1.0 - w.a), haze, 1.0 - exp(-far / (airReach * (1.0 - 0.55 * above)))), sea);
}

// the haze between the eye and a point of the world, on land or (sea: 1) on the water
vec3 airVeil(vec3 color, vec3 at, float sea) {
  vec3 way = at - cameraPosition;
  float far = length(way);
  float k = smoothstep(airFog.x, airFog.y, far);
  return k > 0.0 ? mix(color, airBehind(way / far, sea), k) : color;
}
`;

// clouds, for the shaders that draw them: a round picture of the whole sky (`drawClouds`), seen a little shifted
// because the wind has moved them since it was made
const CLOUDS = /* glsl */`
uniform sampler2D airClouds;                       // r light of the sun (root of a quarter), g light of the sky, b ice, a cover
uniform vec3 airSunlit, airShaded;
uniform vec4 airWisp;                              // rgb light of the ice clouds, a how much they cover
uniform vec4 airWind;                              // meters: xy the low clouds since the picture was made, zw the high ones
uniform vec3 airLayer;                             // x height of the low clouds, y how far they are seen, z of the high ones

vec3 airMoved(vec3 d, float height, vec2 wind) {
  vec2 p = d.xz * height / max(d.y, 0.01) - wind;
  return normalize(vec3(p.x, height, p.y));
}

vec3 airCloudy(vec3 clear, vec3 d, out float through) {
  float y = max(d.y, 0.01);
  float ice = texture2D(airClouds, airDomeAt(airMoved(d, airLayer.z, airWind.zw))).b * airWisp.a;
  vec4 k = texture2D(airClouds, airDomeAt(airMoved(d, airLayer.x, airWind.xy)));
  float g = max(dot(d, airSun), 0.0);
  ice *= exp(-airLayer.z / y / (4.0 * airLayer.y)) * smoothstep(0.01, 0.12, d.y);
  vec3 c = mix(clear, airWisp.rgb * (0.75 + 0.9 * pow(g, 8.0)), ice);
  float seen = exp(-airLayer.x / y / airLayer.y) * smoothstep(0.012, 0.05, d.y);
  vec3 cloud = airSunlit * (4.0 * k.r * k.r) + airShaded * k.g;
  through = (1.0 - ice) * (1.0 - k.a * seen);
  return mix(c, c * (1.0 - k.a) + cloud, seen);
}
`;

const LOW_WIND = [5.5, 3.6];      // meters per second, x and z: the low clouds and the ice clouds
const HIGH_WIND = [9.5, -4.5];

// ---------------------------------------------------------------- clouds
// The clouds are modeled, not noise: heaps and bars are put on a map by hand and by the seed as round lumps on
// a flat foot. A ray through every dot of the round picture then gathers their light once, with real shadows
// inside the cloud; finer lumps shape their skin. The picture is made again only when the light changes.
const MAP = 1024;            // dots along a side of the cloud map
const SPAN = 48000;          // meters it covers before it repeats
const GAP = 16;              // meters per step of its distance channel

function cloudMap(recipe, seed) {
  const top = new Float32Array(MAP * MAP);      // meters above the flat foot
  const body = new Float32Array(MAP * MAP);     // how solid the cloud is there: scraps let the sky through
  const dot = SPAN / MAP;
  const wrap = (i) => ((i % MAP) + MAP) % MAP;
  const lump = (x, z, r, tall, solid) => {
    const cx = x / dot, cz = z / dot, R = Math.ceil(r / dot);
    for (let j = Math.floor(cz) - R; j <= cz + R; j++) {
      for (let i = Math.floor(cx) - R; i <= cx + R; i++) {
        const near = 1 - ((i + 0.5 - cx) ** 2 + (j + 0.5 - cz) ** 2) * dot * dot / (r * r);
        if (near <= 0) continue;
        const k = wrap(j) * MAP + wrap(i), h = tall * Math.sqrt(near);
        if (h > top[k]) { top[k] = h; body[k] = Math.max(body[k], solid); }
      }
    }
  };
  const at = (bearing, away) => [Math.sin(bearing * Math.PI / 180) * away, -Math.cos(bearing * Math.PI / 180) * away];

  const roll = dice(seed, 'heaps');
  for (let k = 0; k < recipe.heaps; k++) {      // fair weather heaps, one to each part of the horizon
    const [x, z] = at((k + roll()) * 360 / recipe.heaps, between(roll, 3600, 17000));
    const size = between(roll, 260, 860), tall = Math.min(0.72 * size, 560) * between(roll, 0.6, 1);
    const turn = roll() * Math.PI, long = between(roll, 1.1, 2.1), solid = between(roll, 0.45, 1);
    for (let i = 0; i < 36; i++) {                // the first ones make its full middle, the last ones are scraps beside it
      const far = Math.sqrt(roll()) * (i < 7 ? 0.45 : i > 28 ? 1.7 : 1), a = roll() * 2 * Math.PI;
      const u = Math.cos(a) * far * long * size, v = Math.sin(a) * far * 0.8 * size;
      lump(x + u * Math.cos(turn) - v * Math.sin(turn), z + u * Math.sin(turn) + v * Math.cos(turn),
           size * between(roll, i < 7 ? 0.36 : 0.2, i < 7 ? 0.6 : 0.46) * (1 - 0.35 * far), tall * Math.max(0.16, 1 - 0.72 * far * far) * between(roll, 0.5, 1),
           far > 1 ? 0.35 : solid);
    }
  }
  const roll2 = dice(seed, 'bars');
  for (const [bearing, away, long, wide, thick, turned] of recipe.bars) {   // long flat bars, broken, thin at their ends
    const [x, z] = at(bearing + between(roll2, -3, 3), away);
    const a = (bearing + turned) * Math.PI / 180;             // along the bar: across the view
    const ax = Math.cos(a), az = Math.sin(a), n = Math.ceil(long / (0.16 * wide));
    const put = (along, off, r, tall, solid) => lump(x + ax * along - az * off, z + az * along + ax * off, r, tall, solid);
    let sway = 0, swell = 0.7;
    for (let i = 0; i <= n; i++) {
      const s = 2 * i / n - 1, ends = 1 - Math.abs(s) ** 2.4;
      sway = 0.9 * sway + between(roll2, -0.13, 0.13) * wide;
      swell = Math.min(1, Math.max(0.12, swell + between(roll2, -0.24, 0.24)));        // some parts tower, some all but part
      const along = s * long / 2 + between(roll2, -0.2, 0.2) * wide, off = sway + between(roll2, -0.42, 0.42) * wide * ends;
      put(along, off, wide * between(roll2, 0.18, 0.42) * (0.3 + 0.7 * ends), thick * swell * (0.2 + 0.8 * ends) * between(roll2, 0.7, 1),
          0.25 + 0.75 * swell);
      if (roll2() < 0.3) put(along, off + between(roll2, -1, 1) * wide, wide * between(roll2, 0.1, 0.26), thick * between(roll2, 0.14, 0.3), 0.22);
    }
  }

  const gap = distances(top, dot);
  const ice = iceClouds(recipe.wisps, dice(seed, 'ice'));
  const data = new Uint8Array(MAP * MAP * 4);
  for (let k = 0; k < MAP * MAP; k++) {
    data[k * 4] = Math.min(255, 255 * top[k] / LOW_CLOUDS);
    data[k * 4 + 1] = Math.min(255, gap[k] / GAP);
    data[k * 4 + 2] = 255 * (1 - Math.exp(-ice[k]));
    data[k * 4 + 3] = 255 * body[k];
  }
  const texture = new THREE.DataTexture(data, MAP, MAP);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

// meters from every dot of the map to the nearest cloud: a ray steps over the empty sky with it
function distances(top, dot) {
  const d = new Float32Array(MAP * MAP);
  for (let k = 0; k < d.length; k++) d[k] = top[k] > 1 ? 0 : 1e9;
  const relax = (k, j, i, far) => {
    const v = d[((j + MAP) % MAP) * MAP + ((i + MAP) % MAP)] + far;
    if (v < d[k]) d[k] = v;
  };
  const side = dot, corner = dot * Math.SQRT2;
  for (let turn = 0; turn < 2; turn++) {          // twice, because the map repeats over its edges
    for (let j = 0; j < MAP; j++) {
      for (let i = 0; i < MAP; i++) {
        const k = j * MAP + i;
        relax(k, j, i - 1, side); relax(k, j - 1, i, side); relax(k, j - 1, i - 1, corner); relax(k, j - 1, i + 1, corner);
      }
    }
    for (let j = MAP - 1; j >= 0; j--) {
      for (let i = MAP - 1; i >= 0; i--) {
        const k = j * MAP + i;
        relax(k, j, i + 1, side); relax(k, j + 1, i, side); relax(k, j + 1, i + 1, corner); relax(k, j + 1, i - 1, corner);
      }
    }
  }
  return d;
}

// Ice clouds: patches of thin hooked threads that fall out of small heads and trail in the high wind.
function iceClouds(patches, roll) {
  const ice = new Float32Array(MAP * MAP);
  const wrap = (i) => ((i % MAP) + MAP) % MAP;
  const dab = (x, z, wide, much) => {
    const R = Math.ceil(2.2 * wide);
    for (let j = Math.floor(z) - R; j <= z + R; j++) {
      for (let i = Math.floor(x) - R; i <= x + R; i++) {
        ice[wrap(j) * MAP + wrap(i)] += much * Math.exp(-((i + 0.5 - x) ** 2 + (j + 0.5 - z) ** 2) / (wide * wide));
      }
    }
  };
  const wind = 1.15;                               // radians: the way the threads trail
  for (let p = 0; p < patches; p++) {
    const px = roll() * MAP, pz = roll() * MAP, lean = wind + between(roll, -0.25, 0.25), big = between(roll, 0.7, 1.3);
    const threads = Math.round(between(roll, 60, 100));
    for (let t = 0; t < threads; t++) {
      let x = px + between(roll, -120, 120) * big, z = pz + between(roll, -46, 46) * big;
      let a = lean + between(roll, 0.7, 1.3);      // the hook: the head falls before the wind takes it
      const long = between(roll, 60, 210) * big, much = between(roll, 0.004, 0.017), wide = between(roll, 1.3, 4.6);
      const bend = between(roll, 9, 34);
      for (let s = 0; s < long; s += 1.4) {
        a += (lean + 0.13 * Math.sin(s / 37 + t) - a) / bend;
        x += Math.cos(a) * 1.4; z += Math.sin(a) * 1.4;
        const k = s / long;
        const fade = Math.sin(Math.PI * Math.min(1, 0.08 + k)) ** 0.8;
        dab(x, z, wide * (0.6 + 1.5 * k), much * fade);
        if (s % 7 < 1.4) dab(x, z, 6 + 7 * k, 0.26 * much * fade);          // the thin veil between the threads
      }
    }
  }
  return ice;
}

// a small solid block of round lumps at three sizes, for the skin of the clouds; it repeats on every side
function lumpBlock(roll) {
  const N = 64, sum = new Float32Array(N * N * N);
  for (const [cells, weight] of [[4, 0.55], [8, 0.3], [16, 0.15]]) {
    const near = new Float32Array(N * N * N).fill(9);
    const cell = N / cells, R = Math.ceil(1.25 * cell);
    for (let k = 0; k < cells ** 3; k++) {
      const x = (k % cells + roll()) * cell, y = (Math.floor(k / cells) % cells + roll()) * cell;
      const z = (Math.floor(k / cells / cells) + roll()) * cell;
      for (let c = Math.floor(z) - R; c <= z + R; c++) {
        for (let b = Math.floor(y) - R; b <= y + R; b++) {
          const row = ((c + N) % N) * N * N + ((b + N) % N) * N, dyz = (c + 0.5 - z) ** 2 + (b + 0.5 - y) ** 2;
          for (let a = Math.floor(x) - R; a <= x + R; a++) {
            const at = row + ((a + N) % N), d = ((a + 0.5 - x) ** 2 + dyz) / (cell * cell);
            if (d < near[at]) near[at] = d;
          }
        }
      }
    }
    for (let k = 0; k < sum.length; k++) sum[k] += weight * (1 - Math.min(1, Math.sqrt(near[k])));
  }
  const texture = new THREE.Data3DTexture(Uint8Array.from(sum, (v) => Math.min(255, 330 * v)), N, N, N);
  texture.format = THREE.RedFormat;
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  texture.wrapS = texture.wrapT = texture.wrapR = THREE.RepeatWrapping;
  texture.unpackAlignment = 1;
  texture.needsUpdate = true;
  return texture;
}

const FULL_SCREEN = 'varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';

const DRAW_CLOUDS = /* glsl */`
precision highp sampler3D;
uniform sampler2D map;
uniform sampler3D lumps;
uniform vec3 airSun;
uniform vec4 layer;          // height of the foot, density, softness of the skin (meters), steps
uniform vec3 skin;           // meters: how far the large, the small and the smallest lumps stand out
uniform vec2 drift;
varying vec2 vUv;

// how deep in cloud a point is, 0 to 1; p.y counts from the flat foot, high: 0 at the foot, 1 at the top
float cloud(vec3 p, out float high) {
  high = 0.0;
  if (p.y < 0.0 || p.y > ${f1(LOW_CLOUDS)}) return 0.0;
  vec4 here = texture(map, (p.xz + drift) / ${f1(SPAN)});
  float top = here.r * ${f1(LOW_CLOUDS)};
  if (top < 6.0) return 0.0;
  high = clamp(p.y / top, 0.0, 1.0);
  vec3 q = vec3(p.x + drift.x, p.y * 1.2, p.z + drift.y);
  float skinAt = (texture(lumps, q / 2350.0).r - 0.66) * skin.x + (texture(lumps, q / 610.0 + 0.37).r - 0.6) * skin.y
               + (texture(lumps, q / 170.0 + 0.71).r - 0.6) * skin.z;
  float inside = min(top - p.y, p.y * 1.8 + 10.0) + skinAt * smoothstep(-0.12, 0.35, high);
  return smoothstep(0.0, layer.z, inside) * here.a;
}

float shade(vec3 p) {        // how much cloud stands between p and the sun
  float sum = 0.0, reach = 0.0, len = 34.0, high;
  for (int j = 0; j < 5; j++) {
    sum += cloud(p + airSun * (reach + 0.5 * len), high) * len;
    reach += len;
    len *= 1.9;
  }
  return sum * layer.y;
}

float lobe(float g, float mu) { return (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5); }

void main() {
  vec2 q = vUv * 2.0 - 1.0;
  float r = length(q);
  float y = max(pow(max(1.0 - r, 0.0), ${f1(1 / DOME_BEND)}), 0.004);
  vec3 d = vec3(q.x / max(r, 1e-5) * sqrt(1.0 - y * y), y, q.y / max(r, 1e-5) * sqrt(1.0 - y * y));
  float mu = dot(d, airSun);
  vec3 way = vec3(0.75 * lobe(0.65, mu) + 0.25 * lobe(-0.3, mu), lobe(0.3, mu), 1.0) * vec3(0.62, 0.26, 0.12);
  float t = layer.x / d.y, end = min((layer.x + ${f1(LOW_CLOUDS)}) / d.y, 46000.0), flat_ = max(length(d.xz), 1e-3);
  float light = 0.0, sky = 0.0, through = 1.0;
  for (int i = 0; i < int(layer.w) && t < end && through > 0.012; i++) {
    vec3 p = vec3(d.x * t, d.y * t - layer.x, d.z * t);
    float gap = texture(map, (p.xz + drift) / ${f1(SPAN)}).g * ${f1(255 * GAP)} - 70.0;
    if (gap > 60.0) { t += gap / flat_; continue; }
    float high, len = 26.0 + 0.0035 * t;
    float in_ = cloud(p, high);
    if (in_ > 0.0) {
      float past = exp(-in_ * layer.y * len);
      float a = shade(p);
      light += through * (1.0 - past) * dot(way, exp(-a * vec3(1.0, 0.33, 0.10)));
      sky += through * (1.0 - past) * mix(0.42, 1.0, high);
      through *= past;
    }
    t += len;
  }
  float ice = 0.0;
  vec2 up = d.xz / d.y * ${f1(ICE_HEIGHT)} / 60000.0;
  ice = texture(map, up).b * (0.55 + 0.75 * texture(map, up * 2.7 + 0.31).b);
  float grain = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
  gl_FragColor = vec4(sqrt(light * 0.25), sky, ice, 1.0 - through) + grain / 255.0;
}`;

// ---------------------------------------------------------------- sky
const SKY_VERTEX = /* glsl */`
varying vec3 vDir;
void main() {
  vec4 eye = inverse(projectionMatrix) * vec4(position.xy, 1.0, 1.0);
  vDir = (vec4(eye.xyz / eye.w, 0.0) * viewMatrix).xyz;
  gl_Position = vec4(position.xy, 1.0, 1.0);          // on the far plane: behind everything already drawn
}`;

const SKY_FRAGMENT = /* glsl */`
varying vec3 vDir;
uniform vec4 airDisc;                                 // rgb its light, a its size in radians
uniform float airMoon;                                // 1: the disc is the moon

// the moon's grey seas, on a disc from -1 to 1
float seas(vec2 p) {
  float s = 0.0;
  s += exp(-dot(p - vec2(-0.32, 0.38), p - vec2(-0.32, 0.38)) * 9.0);
  s += exp(-dot(p - vec2(0.18, 0.42), p - vec2(0.18, 0.42)) * 16.0);
  s += exp(-dot(p - vec2(0.42, 0.16), p - vec2(0.42, 0.16)) * 18.0);
  s += exp(-dot(p - vec2(-0.52, -0.02), p - vec2(-0.52, -0.02)) * 8.0);
  s += 0.7 * exp(-dot(p - vec2(-0.18, -0.36), p - vec2(-0.18, -0.36)) * 14.0);
  return min(s, 1.0);
}

void main() {
  vec3 d = normalize(vDir);
  float line = max(fwidth(d.y), 1e-5);
  vec3 low = vec3(d.x, min(d.y, 0.0), d.z);              // below the horizon
  vec3 c = airBehind(low, airOpen(cameraPosition.xz + low.xz * min(max(cameraPosition.y, 1.5) / max(-low.y, 1e-5), 60000.0)));
  if (d.y > -line) {
    vec3 up = airClear(d);
    float apart = acos(clamp(dot(d, airSun), -1.0, 1.0)) / airDisc.a;
    float through;
    vec3 sky = airCloudy(up, d, through);
    if (apart < 1.3) {
      float soft = max(fwidth(apart), 0.02);
      vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), airSun));
      vec2 p = vec2(dot(d, side), dot(d, cross(airSun, side))) / airDisc.a;
      float face = mix(1.0 - 0.35 * dot(p, p), (1.0 - 0.36 * seas(p)) * (1.0 - 0.12 * dot(p, p)), airMoon);
      sky += airDisc.rgb * face * (1.0 - smoothstep(1.0 - soft, 1.0 + soft, apart)) * through * through;
    }
    c = mix(c, sky, smoothstep(-line, line, d.y));
  }
  gl_FragColor = vec4(c, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  // less than one step of the screen's scale: no bands in a dark or smooth sky
  float grain = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
  #ifdef TONE_MAPPING
    gl_FragColor.rgb += grain / 255.0;
  #else
    gl_FragColor.rgb += grain / 110.0 * pow(gl_FragColor.rgb + 0.004, vec3(0.62)) * 0.5;
  #endif
}`;

// the sky without its disc as a small round picture: the sea, the window panes and the brass mirror it
const MIRROR_FRAGMENT = /* glsl */`
varying vec2 vUv;
void main() {
  vec2 q = vUv * 2.0 - 1.0;
  float r = length(q);
  float y = pow(max(1.0 - r, 0.0), ${f1(1 / DOME_BEND)});
  float flat_ = sqrt(1.0 - y * y) / max(r, 1e-5);
  vec3 d = vec3(q.x * flat_, y, q.y * flat_);
  float through;
  gl_FragColor = vec4(min(airCloudy(airClear(d), d, through), vec3(12.0)), 1.0);
}`;

// Stars: points of light with the sizes of a real sky (few bright, many faint) and a faint band of them.
const STAR_VERTEX = /* glsl */`
attribute vec3 light;
varying vec3 vLight;
uniform float dots, airTime, airStars;
void main() {
  vec3 d = position;
  float much = max(light.r, max(light.g, light.b));
  float through;
  airCloudy(vec3(0.0), d, through);
  // the thick air near the horizon swallows them, and makes them tremble
  float tremble = 1.0 + (0.10 + 0.35 * exp(-d.y * 6.0)) * sin(airTime * (3.0 + 40.0 * fract(d.x * 91.7)) + d.z * 700.0);
  vLight = light * airStars * tremble * through * smoothstep(0.02, 0.42, d.y);
  vec4 eye = projectionMatrix * vec4((viewMatrix * vec4(d, 0.0)).xyz, 1.0);
  gl_Position = vec4(eye.xy, eye.w, eye.w);
  gl_PointSize = dots * (1.25 + 1.5 * smoothstep(0.1, 1.2, much));
}`;

const STAR_FRAGMENT = /* glsl */`
varying vec3 vLight;
void main() {
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  gl_FragColor = vec4(vLight * exp(-3.2 * dot(p, p)), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// the young moon after sunset: a thin sickle, bright on the side of the sun that has just gone down
const SICKLE_VERTEX = /* glsl */`
uniform float airStars;
varying vec2 vAt;
varying float vMuch;
void main() {
  vec3 d = vec3(${f1(Math.sin(4.82) * 0.976)}, 0.218, ${f1(-Math.cos(4.82) * 0.976)});                 // 276 degrees, 12.6 degrees up
  vec3 toSun = normalize(airSun - d * dot(airSun, d)), side = cross(d, toSun);
  float through;
  airCloudy(vec3(0.0), d, through);
  vMuch = through * smoothstep(0.0, 0.5, airStars);
  vAt = position.xy * 1.2;
  vec4 eye = projectionMatrix * vec4((viewMatrix * vec4(d + 0.0105 * (vAt.x * side + vAt.y * toSun), 0.0)).xyz, 1.0);
  gl_Position = vec4(eye.xy, eye.w, eye.w);
}`;
const SICKLE_FRAGMENT = /* glsl */`
varying vec2 vAt;
varying float vMuch;
void main() {
  float line = fwidth(vAt.y) * 1.2;
  float lit = smoothstep(1.0 + line, 1.0 - line, length(vAt)) * smoothstep(1.02 - line, 1.02 + line, length(vAt + vec2(0.0, 0.30)));
  gl_FragColor = vec4(vec3(1.35, 1.22, 0.98) * lit * vMuch, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

function starPoints(roll) {
  const place = [], light = [];
  const band = new THREE.Vector3(0.52, 0.33, -0.79).normalize();       // the pole of the faint band
  const d = new THREE.Vector3();
  const add = (much) => {
    const warm = roll();                                               // blue-white, white, a few orange ones
    place.push(d.x, d.y, d.z);
    light.push(much * (0.80 + 0.25 * warm), much * 0.92, much * (1.12 - 0.42 * warm * warm));
  };
  const anywhere = () => {
    const y = roll(), a = roll() * 2 * Math.PI, flat = Math.sqrt(1 - y * y);
    d.set(Math.cos(a) * flat, y, Math.sin(a) * flat);
  };
  for (let k = 0; k < 2200; k++) {
    anywhere();
    add(Math.min(2.6, 0.105 * Math.pow(1 - roll(), -0.62)));
  }
  for (let k = 0; k < 2600; k++) {
    anywhere();
    const off = d.dot(band);
    if (roll() < Math.exp(-off * off / 0.022)) add(between(roll, 0.04, 0.10));
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(place, 3));
  g.setAttribute('light', new THREE.Float32BufferAttribute(light, 3));
  return g;
}

// ---------------------------------------------------------------- sea
// One wide plane at sea level for the bay and the far sea. Its waves are four layers of one small tile of slopes,
// each with its own size, way and pace (long waves run faster). The tile also keeps the mean square of its
// slopes: where a dot of the screen covers many waves they are not lost but turn into roughness, so the path of
// glitter widens toward the horizon as it does at sea.
const WAVE_TILE = 256;       // dots along its side
const WAVE_LAYERS = [        // meters, turned from the wind (radians), meters per second, slope
  [97, 0.10, 4.6, 0.074], [31, -0.42, 2.9, 0.094], [9.1, 0.55, 1.65, 0.098], [2.7, -0.95, 0.85, 0.078]];
const SEA_LEVEL = 0.07;      // meters: the sheet lies this much too high, and the last waves run up and down the sand in it
const ALL_SLOPES = WAVE_LAYERS.reduce((sum, [, , , much]) => sum + much * much, 0.0008);

function waveTile(roll) {
  const N = WAVE_TILE, all = 120;
  const along = new Float32Array(N * N), across = new Float32Array(N * N), height = new Float32Array(N * N);
  const cos = Float32Array.from({ length: N }, (_, i) => Math.cos(2 * Math.PI * i / N));
  for (let w = 0; w < all; w++) {                  // each wave fits a whole number of times into the tile
    const often = 3 * 14 ** roll(), a = (roll() + roll() + roll() - 1.5) * 1.15;
    const x = Math.round(often * Math.cos(a)), z = Math.round(often * Math.sin(a)), phase = Math.floor(roll() * N);
    const long = Math.hypot(x, z) || 1, much = between(roll, 0.5, 1.5);
    for (let j = 0, k = 0; j < N; j++) {
      for (let i = 0; i < N; i++, k++) {
        const at = x * i + z * j + phase;
        along[k] += much * x / long * cos[at & (N - 1)];
        across[k] += much * z / long * cos[at & (N - 1)];
        height[k] += much * 6 / long * cos[(at - N / 4) & (N - 1)];
      }
    }
  }
  let square = 0, tall = 0;
  for (let k = 0; k < N * N; k++) { square += along[k] ** 2 + across[k] ** 2; tall += height[k] ** 2; }
  const one = Math.sqrt(N * N / square), up = Math.sqrt(N * N / tall);
  const data = new Uint8Array(N * N * 4);
  const byte = (v) => Math.max(0, Math.min(255, Math.round(255 * v)));
  for (let k = 0; k < N * N; k++) {
    const x = along[k] * one, z = across[k] * one;
    data.set([byte(x / 8 + 0.5), byte(z / 8 + 0.5), byte((x * x + z * z) / 16), byte(height[k] * up / 6 + 0.5)], k * 4);
  }
  const texture = new THREE.DataTexture(data, N, N);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

const SEA_VERTEX = /* glsl */`
varying vec3 vAt;
void main() {
  vec4 at = vec4(position, 1.0);
  #ifdef USE_INSTANCING
    at = instanceMatrix * at;
  #endif
  at = modelMatrix * at;
  vAt = at.xyz;
  gl_Position = projectionMatrix * viewMatrix * at;
}`;

// POND: a lake, a river or a basin, always calm, with its own color. CITY: the city's kept picture is at hand (High):
// the bed is seen bent through the water, loses its red with depth, and quays and boats stand mirrored in it.
const SEA_FRAGMENT = /* glsl */`
varying vec3 vAt;
uniform float airTime;
uniform sampler2D seaWaves;
uniform vec2 seaWind;                                 // the way the wind blows
uniform vec3 seaShallow, seaFoam, seaBed;             // light out of shallow water over sand, of foam, of the sand itself
uniform sampler2D seaGround;                          // heights of the land and the sea's bed, from above
uniform sampler2D seaShore;                           // r openness to the waves, g meters to the land / 400
uniform vec4 seaBox;                                  // their corner on the map, 1 / their size
#ifdef CITY
  uniform sampler2D seaCity;                          // the city without its water; a: meters away along the camera's axis
  uniform vec2 seaDot;                                // 1 / its size
  uniform mat4 projectionMatrix;                      // three.js gives it to vertex shaders only
#endif
#ifdef POND
  uniform vec3 pondColor;
#endif

void seaLayer(vec2 p, float size, float turn, float pace, float much, inout vec2 s, inout float m) {
  vec2 x = vec2(seaWind.x * cos(turn) - seaWind.y * sin(turn), seaWind.x * sin(turn) + seaWind.y * cos(turn)), z = vec2(-x.y, x.x);
  vec4 t = texture2D(seaWaves, vec2(dot(p, x) - airTime * pace, dot(p, z)) / size);
  vec2 a = (t.xy - 0.5) * 8.0;
  s += much * (a.x * x + a.y * z);
  m += much * much * max(t.z * 16.0 - dot(a, a), 0.0);
}

// The last waves on the sand: they run up and back, carry a thin lace of foam and leave the sand wet. shelf: meters
// of water over the sand. x: 1 water, 0 none; y: foam; z: how wet the sand is where the water has gone back.
vec3 beach(vec2 p, float shelf) {
  float here = texture2D(seaWaves, p / 63.0).a + 1.3 * texture2D(seaWaves, p.yx / 171.0).a;
  float turn = 0.86 * airTime + 11.0 * here;                             // about 7 seconds from wave to wave
  float run = 0.5 + 0.5 * sin(turn + 0.5 * sin(turn)), broken = texture2D(seaWaves, p / 19.0 + 0.31).a;
  float edge = ${f1(SEA_LEVEL)} * (0.95 - 0.72 * run - 0.30 * (broken - 0.5));
  // foam is a net of thin threads with holes of all sizes, not a cloud
  float a = texture2D(seaWaves, p / 7.3 + 0.004 * airTime).a, b = texture2D(seaWaves, p.yx / 2.9 - 0.003 * airTime).a, c = texture2D(seaWaves, p / 1.1).a;
  float net = max(1.0 - 9.0 * abs(a - 0.5), max(0.9 - 8.0 * abs(b - 0.5), 0.55 - 5.0 * abs(c - 0.5)));
  net = smoothstep(0.0, 0.9, net + 0.7 * (broken - 0.45));
  float front = max(smoothstep(0.010, 0.0, abs(shelf - edge - 0.003)) * (0.6 + 0.4 * c), smoothstep(0.045, 0.0, abs(shelf - edge - 0.012)) * net);
  // a small wave on its way in: it whitens where it gets too steep, a little here and a little there
  float phase = fract((turn + 1.2) / 6.283185), out_ = mix(0.62, edge, phase), d = shelf - out_ - 0.05 * (a - 0.5);
  float roll = smoothstep(0.15, 0.6, phase) * smoothstep(0.42, 0.62, broken + 0.25 * phase)
             * max(smoothstep(-0.012, 0.0, d) * smoothstep(0.035, 0.0, d), net * smoothstep(0.0, 0.02, d) * smoothstep(0.16, 0.0, d));
  float left = smoothstep(edge, edge + 0.05, shelf) * smoothstep(0.45, 0.10, shelf) * net * 0.40 * (1.0 - run);
  return vec3(smoothstep(-0.004, 0.004, shelf - edge), clamp(max(front, roll) + left, 0.0, 1.0),
              smoothstep(0.0, 0.035, shelf + 0.03 * (broken - 0.5)));
}

#ifdef CITY
// What the water mirrors of the city: a walk along the mirrored look through the city's picture. a: how sure.
vec4 mirrored(vec3 at, vec3 r, float grain) {
  float t = 0.35 + 0.5 * grain, before = 0.0;
  for (int i = 0; i < 18; i++) {
    vec4 q = projectionMatrix * viewMatrix * vec4(at + r * t, 1.0);
    vec2 uv = q.xy / q.w * 0.5 + 0.5;
    if (q.w < 0.1 || uv.x < 0.0 || uv.x > 1.0 || uv.y > 1.0 || uv.y < 0.0) break;
    float behind = q.w - texture2D(seaCity, uv).a;
    if (behind > 0.0) {
      if (behind > 1.2 * (t - before) + 0.8) { before = t; t *= 1.42; continue; }     // it passes behind something thin
      for (int k = 0; k < 4; k++) {                   // closer
        float mid = 0.5 * (before + t);
        q = projectionMatrix * viewMatrix * vec4(at + r * mid, 1.0);
        if (q.w - texture2D(seaCity, q.xy / q.w * 0.5 + 0.5).a > 0.0) t = mid; else before = mid;
      }
      q = projectionMatrix * viewMatrix * vec4(at + r * t, 1.0);
      uv = q.xy / q.w * 0.5 + 0.5;
      vec2 edge = smoothstep(0.0, 0.08, uv) * smoothstep(0.0, 0.08, 1.0 - uv);
      return vec4(min(texture2D(seaCity, uv).rgb, vec3(8.0)), edge.x * edge.y);
    }
    before = t;
    t *= 1.42;
  }
  return vec4(0.0);
}
#endif

void main() {
  vec3 way = vAt - cameraPosition;
  float far = length(way);
  vec3 v = -way / far;
  float grain = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
  #ifdef POND
    float depth = 0.9, open = 0.0, land = 0.0;
  #else
    vec2 box = (vAt.xz - seaBox.xy) * seaBox.zw;
    float depth = min(min(box.x, box.y), min(1.0 - box.x, 1.0 - box.y)) > 0.0 ? -texture2D(seaGround, box).r : 1000.0;
    bool inside = depth < 500.0;                                            // a tile is shown here
    vec2 shore = inside ? texture2D(seaShore, box).rg : vec2(1.0);
    float open = shore.r, land = shore.g * 400.0;
  #endif

  // a breath of wind here, none there: patches of rougher and smoother water
  float gust = texture2D(seaWaves, vAt.xz / 830.0 + airTime * 0.0021 * seaWind).a + texture2D(seaWaves, vAt.zx / 370.0 - airTime * 0.0012).a;
  float blow = clamp(1.0 + 1.3 * (gust - 1.0), 0.35, 1.5);
  vec2 s = vec2(0.0);
  float m = 0.0006;
  ${WAVE_LAYERS.map(([size, turn, pace, much], k) => `seaLayer(vAt.xz, ${f1(size)}, ${f1(turn)}, ${f1(pace)}, ${f1(much)} * ${
    ['mix(0.02, 1.0, open)', 'mix(0.13, 1.0, open)', 'mix(0.27, 1.0, open)', 'mix(0.40, 1.0, open)'][k]} * ${k ? 'blow' : '1.0'}, s, m);`).join('\n  ')}
  s *= smoothstep(0.0, 0.5, depth) * 0.75 + 0.25;             // the waves die on the sand

  vec4 w = airWater(v, s, m, 1.0);
  float bent = 1.0 / sqrt(1.0 - (1.0 - v.y * v.y) / 1.78);     // the look bends down into the water
  #ifdef POND
    vec3 deep = pondColor;
  #else
    vec3 deep = airDeep;
  #endif

  #ifdef CITY
    vec2 uv = gl_FragCoord.xy * seaDot;
    float z = 1.0 / gl_FragCoord.w;
    float down = max(texture2D(seaCity, uv).a - z, 0.0) * far / z * v.y;       // meters of water under this dot
    vec2 push = vec2(dot(s, vec2(viewMatrix[0][0], viewMatrix[2][0])), dot(s, vec2(viewMatrix[0][2], viewMatrix[2][2])) * v.y);
    push *= projectionMatrix[1][1] * vec2(seaDot.x / seaDot.y, 1.0) * min(down, 1.6) * 0.22 / z;
    vec4 bed = texture2D(seaCity, uv + push);
    if (bed.a < z) bed = texture2D(seaCity, uv);
    down = max(bed.a - z, 0.0) * far / z * v.y;
    down = mix(down, max(depth + ${f1(SEA_LEVEL)}, 0.0), smoothstep(80.0, 250.0, far));    // far off the picture's distances are too coarse
    #ifndef POND
      bed.rgb = mix(bed.rgb, seaBed, 0.95 * smoothstep(0.05, 1.0, down));      // a little cloudy: the grain of the bed goes first
      if (down < 4.0 && far < 90.0 && open < 1.5) {               // the net of light that the waves throw on the sand
        vec2 on = vAt.xz - 0.6 * down * v.xz / max(v.y, 0.2);
        float n1 = texture2D(seaWaves, on / 5.3 + 0.017 * airTime).a, n2 = texture2D(seaWaves, on.yx / 4.1 - 0.013 * airTime).a;
        float light = max(1.0 - 6.0 * abs(n1 - 0.5), 0.0) * max(1.0 - 4.0 * abs(n2 - 0.5), 0.0);
        bed.rgb *= 1.0 + (2.2 * light - 0.35) * airSun.y * smoothstep(0.05, 0.5, down) * smoothstep(4.0, 1.0, down) * smoothstep(90.0, 30.0, far);
      }
    #endif
    vec3 body = mix(deep, bed.rgb * exp(-vec3(0.62, 0.17, 0.13) * down * (bent + 0.4)), exp(-0.17 * down * bent));
    vec3 c = w.rgb + body * (1.0 - w.a);
    #ifndef POND
      float shelf = mix(down, depth + ${f1(SEA_LEVEL)}, smoothstep(8.0, 20.0, cameraPosition.y));   // from high up the map is more exact
    #endif
    // near the land: what stands there, mirrored, unless one looks straight down into the water or from afar
    float shows = smoothstep(0.04, 0.08, w.a) * smoothstep(700.0, 400.0, far);
    if (shows > 0.0 && (land < 260.0 || depth < 0.0)) {
      vec3 r = reflect(-v, normalize(vec3(-s.x * 0.8, 1.0, -s.y * 0.8)));
      r.y = abs(r.y) + 0.02;
      vec4 seen = mirrored(vAt, normalize(r), grain);
      c = mix(c, seen.rgb * w.a + body * (1.0 - w.a), seen.a * shows * (1.0 - 0.6 * open));
    }
    float solid = 1.0;
  #else
    float thick = max(depth, 0.0) * bent;
    vec3 body = mix(seaShallow, deep, 1.0 - exp(-0.22 * thick));
    float cover = 1.0 - exp(-0.62 * thick);
    float solid = 1.0 - (1.0 - w.a) * (1.0 - cover);
    vec3 c = (w.rgb + body * (1.0 - w.a) * cover) / max(solid, 0.02);
    float shelf = depth + ${f1(SEA_LEVEL)};
  #endif
  #ifndef POND
    if (shelf < 0.8 && open > 0.05) {
      vec3 b = beach(vAt.xz, max(shelf, 0.0));
      float foam = b.y * smoothstep(0.05, 0.5, open) * smoothstep(300.0, 90.0, far);
      #ifdef CITY
        vec3 sand = texture2D(seaCity, uv).rgb;
        vec3 wet = mix(sand, sand * vec3(0.52, 0.50, 0.49) * (1.0 - 0.5 * w.a) + w.rgb * 0.5, b.z);
        c = mix(wet, c, b.x);
        c = mix(c, seaFoam, foam);
      #else
        solid = mix(0.38 * b.z, solid, b.x);                     // black at 0.38: the sand underneath looks wet
        c = mix(vec3(0.0), c, b.x);
        c = mix(c, seaFoam, foam);
        solid = max(solid, foam);
      #endif
    }
  #endif
  #ifndef POND
    float wet = inside ? step(-1.0, depth) : airOpen(vAt.xz);
    if (wet < 1.0) {                                             // past the last tile, or under its edge: the country goes on
      c = mix(airFields(vAt.xz, v.y, 0.0009 * far / max(v.y, 0.05)), c, wet);
      solid = mix(1.0, solid, wet);
    }
  #else
    float wet = 0.0;                                             // a pond lies in the land
  #endif
  gl_FragColor = vec4(airVeil(c, vAt, wet), solid);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// a round sheet of water with fine rings in its middle: it stays under the eye, so its dots stay exact
function waterSheet() {
  const rings = [0, 3, 8, 20, 50, 120, 300, 800, 2000, 5000, 13000, 34000, 60000], arms = 40;
  const place = [0, 0, 0], index = [];
  for (const r of rings.slice(1)) for (let k = 0; k < arms; k++) place.push(r * Math.cos(2 * Math.PI * k / arms), 0, r * Math.sin(2 * Math.PI * k / arms));
  for (let k = 0; k < arms; k++) index.push(0, 1 + (k + 1) % arms, 1 + k);
  for (let r = 1; r < rings.length - 1; r++) {
    for (let k = 0; k < arms; k++) {
      const a = 1 + (r - 1) * arms + k, b = 1 + (r - 1) * arms + (k + 1) % arms;
      index.push(a, b, a + arms, b, b + arms, a + arms);
    }
  }
  return new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(place, 3)).setIndex(index);
}

// ---------------------------------------------------------------- shores
// Once the tiles are in, the land is drawn from straight above as a picture of heights. A second one asks every
// dot of water how far it can see over water in sixteen directions: behind a mole or a quay that is little and the
// water lies calm, off the open coast the waves run.
const FAR_LAND = 400;        // meters: the water's distance to the land counts up to here
const NO_TILE = -1000;       // the height of a spot where no tile is shown
const HEIGHT_VERTEX = `varying float vHeight;
void main() { vec4 at = modelMatrix * vec4(position, 1.0); vHeight = at.y; gl_Position = projectionMatrix * viewMatrix * at; }`;
const HEIGHT_FRAGMENT = 'varying float vHeight; uniform float lowest; void main() { gl_FragColor = vec4(max(vHeight, lowest), 0.0, 0.0, 1.0); }';
const SHORE_FRAGMENT = /* glsl */`
varying vec2 vUv;
uniform sampler2D ground;
uniform vec2 meters;
void main() {
  float open = 0.0, land = ${f1(FAR_LAND)};
  for (int a = 0; a < 16; a++) {
    vec2 d = vec2(cos(float(a) * 0.3927), sin(float(a) * 0.3927)) / meters;
    float reach = 560.0;
    for (int i = 1; i <= 22; i++) {
      float r = 560.0 * pow(float(i) / 22.0, 1.7);
      vec2 at = vUv + d * r;
      if (min(min(at.x, at.y), min(1.0 - at.x, 1.0 - at.y)) < 0.0) break;
      if (texture2D(ground, at).r > 0.25) { reach = r; break; }
    }
    open += reach / 560.0 / 16.0;
    land = min(land, reach);
  }
  float here = texture2D(ground, vUv).r;                          // b: 1 water, 0 land, 0.5 no tile is shown there; a: height
  gl_FragColor = vec4(smoothstep(0.24, 0.56, open), land / ${f1(FAR_LAND)}, here < ${f1(NO_TILE / 2)} ? 0.5 : step(here, -0.2), here / 255.0);
}`;

// The edge of the map as a small ring: in which directions the open sea lies. `edge`: [angle, 1 water or 0 land] of
// the outermost spots of the tiles, or null while the shores are not known (all sea).
const RING = 1024;
function coastRing(edge) {
  const N = RING, sea = new Float32Array(N), all = new Float32Array(N), ring = new Uint8Array(N).fill(255);
  for (const [angle, wet] of edge || []) {
    const k = ((Math.floor(angle / (2 * Math.PI) * N) % N) + N) % N;
    sea[k] += wet; all[k]++;
  }
  for (let k = 0; edge && k < N; k++) {
    let off = 0;
    while (off < N / 2 && !all[(k + off) % N] && !all[(k - off + N) % N]) off++;
    const a = (k + off) % N, b = (k - off + N) % N;
    ring[k] = 255 * (sea[a] + sea[b]) / Math.max(all[a] + all[b], 1);
  }
  const texture = new THREE.DataTexture(ring, N, 1, THREE.RedFormat);
  texture.wrapS = THREE.RepeatWrapping;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.unpackAlignment = 1;
  texture.needsUpdate = true;
  return texture;
}

// ---------------------------------------------------------------- birds
// Swifts chase each other in loose parties over the roofs of the old town, gulls sail in slow circles over the port
// and the beach. A bird is six triangles; its flight is worked out in the vertex shader: every party has one winding
// round, its birds follow it a little earlier or later, lean into the turns, beat their wings a while and glide.
const SWIFT = {              // corners: x along the wing, y up, z back (the beak at -z), in half wing spans; its light
  half: 0.21,
  wing: [[0, 0.02, -0.20], [0, 0.02, 0.16], [0.45, 0.02, -0.27], [0.45, 0.02, -0.27], [0.20, 0.02, -0.031], [1, 0.02, 0.42]],
  body: [[0, 0.03, -0.48], [-0.09, 0, 0.10], [0.09, 0, 0.10], [0, 0.05, -0.40], [0, -0.09, -0.06], [0, 0.02, 0.62]],
  colors: { root: [0.030, 0.026, 0.024], wrist: [0.030, 0.026, 0.024], tip: [0.024, 0.021, 0.020], body: [0.034, 0.029, 0.026] },
};
const GULL = {
  half: 0.66,
  wing: [[0, 0.02, -0.13], [0, 0.02, 0.17], [0.47, 0.02, -0.21], [0.47, 0.02, -0.21], [0.17, 0.02, 0.033], [1, 0.02, 0.14]],
  body: [[0, 0.03, -0.42], [-0.075, 0, 0.36], [0.075, 0, 0.36], [0, 0.05, -0.40], [0, -0.10, -0.05], [0, 0.03, 0.34]],
  colors: { root: [0.46, 0.48, 0.51], wrist: [0.40, 0.42, 0.45], tip: [0.030, 0.030, 0.032], body: [0.84, 0.84, 0.82] },
};

const BIRD_VERTEX = /* glsl */`
attribute vec3 tint;
attribute vec4 party;        // the middle of its round, and where in the round it starts
attribute vec4 round_;       // the two circles the round is made of (meters), and how fast they turn
attribute vec4 bird;         // seconds behind the others, meters to the side, meters above, its own beat
uniform float airTime, half_, soars, tall;
varying vec3 vAt, vTint;
varying float vSeen;

vec3 way(float t) {
  float a = round_.z * t + party.w, b = round_.w * t + 2.7 * party.w;
  return party.xyz + vec3(round_.x * cos(a) + round_.y * cos(b), 0.16 * round_.y * sin(0.61 * b + a), 0.85 * round_.x * sin(a) + round_.y * sin(b));
}

void main() {
  float t = airTime - bird.x, h = 0.12;
  vec3 here = way(t), next = way(t + h), last = way(t - h);
  vec3 ahead = normalize(next - last), side = normalize(cross(ahead, vec3(0.0, 1.0, 0.0)));
  vec3 up = normalize(vec3(0.0, 9.81, 0.0) + 0.8 * side * dot(next + last - 2.0 * here, side) / (h * h));      // it leans into the turn
  side = normalize(cross(ahead, up));
  up = cross(side, ahead);
  float mine = airTime + bird.w * 17.0;
  float works = smoothstep(-0.15, 0.35, sin(mine * mix(1.9, 0.55, soars)) + 0.35 * sin(mine * 0.83) - 0.45 * soars);   // beats a while, glides a while
  float beat = works * mix(0.62, 0.42, soars) * sin(mine * mix(47.0, 15.0, soars));
  float out_ = abs(position.x);
  // the wing: bent at the wrist, a gull's more than a swift's
  float lift = out_ * (mix(0.06, 0.20, soars) + beat) + max(out_ - 0.46, 0.0) * (beat * 0.5 * cos(mine) - mix(0.10, 0.55, soars));
  vec4 eye = viewMatrix * vec4(here + bird.y * side + vec3(0.0, bird.z, 0.0), 1.0);
  // a far bird is drawn a little larger and paler, so that it does not flicker
  float dots = 0.09 * half_ * projectionMatrix[1][1] * 0.5 * tall / max(-eye.z, 0.1), grow = clamp(1.1 / dots, 1.0, 3.0);
  vec3 p = position * half_ * grow;
  p.x *= cos(beat);
  p.y += lift * half_ * grow;
  vAt = here + bird.y * side + vec3(0.0, bird.z, 0.0) + side * p.x + up * p.y - ahead * p.z;
  vTint = tint;
  vSeen = min(1.0, 1.5 / (grow * grow)) * smoothstep(1.5, 4.0, -eye.z) * smoothstep(1500.0, 700.0, -eye.z);
  gl_Position = projectionMatrix * viewMatrix * vec4(vAt, 1.0);
}`;

const BIRD_FRAGMENT = /* glsl */`
varying vec3 vAt, vTint;
varying float vSeen;
uniform vec3 seaFoam;                                 // white in the sun
void main() {
  if (vSeen < 0.02) discard;
  vec3 n = normalize(cross(dFdx(vAt), dFdy(vAt)));
  vec3 v = normalize(cameraPosition - vAt);
  if (dot(n, v) < 0.0) n = -n;
  float sun = dot(n, airSun);
  vec3 color = n.y < 0.0 ? mix(vTint, vec3(max(vTint.r, 0.03)), 0.5) : vTint;                         // paler from below
  vec3 light = seaFoam * (max(sun, 0.0) + 0.30 * max(-sun, 0.0)) * 1.15;                                // some of it comes through a wing
  light += mix(airClear(vec3(0.0, 0.05, 1.0)) * 0.35, airClear(vec3(0.0, 1.0, 0.0)) + 0.18 * airMid, 0.5 + 0.5 * n.y);
  gl_FragColor = vec4(airVeil(color * light, vAt, 0.0), vSeen);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

function birdShape({ wing, body, colors }) {
  const place = [], tint = [];
  const add = (corners, side, color) => corners.forEach(([x, y, z], k) => { place.push(x * side, y, z); tint.push(...color(k)); });
  for (const side of [1, -1]) add(wing, side, (k) => (k === 5 ? colors.tip : k === 2 || k === 3 ? colors.wrist : colors.root));
  add(body, 1, () => colors.body);
  return { position: new THREE.Float32BufferAttribute(place, 3), tint: new THREE.Float32BufferAttribute(tint, 3) };
}

// ---------------------------------------------------------------- light on the city
// What the tiles' own materials get on top of three.js's light:
// - the haze of this sky instead of a flat fog color, before the tone map, so High and Fast show the same;
// - in the shade a cool tone from the part of the sky a wall looks at and a warm one from the ground and the walls
//   across, instead of one even grey; what the sun lights stays as it was;
// - glass, brass and car paint that mirror the sky, or the houses across where those stand in the way (GLOSSY: only
//   looks that have something smooth pay for it);
// - near the walker a second, small shadow box with sharp edges.
// NEAR: the two pictures made round the walker (the shadow box and the heights of the houses) are there.
const LIGHT = /* glsl */`
uniform vec3 airThrown;                            // the tone of the light that ground and walls throw back
uniform bool airTinted;                            // by day; at night the shade keeps its one dark blue
const vec3 AIR_MUCH = vec3(0.2126, 0.7152, 0.0722);
#ifdef NEAR
  uniform sampler2D airHeights;                    // heights of ground and roofs round the walker, blurred in its mipmaps
  uniform vec4 airAbove;                           // its corner on the map, 1 / its size, how much it counts
  uniform float airNear;                           // how much the near shadow box counts
  uniform sampler2D airNearMap;                    // its shadow map
  uniform mat4 airNearBox;                         // from the world into it

  float airRoof(vec2 at, float blur) { return textureLod(airHeights, vec2(at.x - airAbove.x, airAbove.y - at.y) * airAbove.z, blur).r; }
  float airRound(vec2 at) {                        // 1 near the walker, 0 at the edge of that picture and from the air
    vec2 off = abs(vec2(at.x - airAbove.x, airAbove.y - at.y) * airAbove.z - 0.5);
    return airAbove.w * smoothstep(0.5, 0.40, max(off.x, off.y));
  }
#endif

// x: 0 under the open sky, 1 deep in a narrow lane; y: 1 where a wall stands across; z: how steeply one looks up to
// the edge of the roofs across, rise over way
vec3 airClosed(vec3 at, vec3 n) {
  #ifdef NEAR
    float k = airRound(at.xz);
    if (k > 0.0) {
      float across = airRoof(at.xz + n.xz * 2.6, 3.2) - at.y, wide = airRoof(at.xz + n.xz * 9.0, 5.0) - at.y;
      return k * vec3(clamp(max(across / 4.0, wide / 9.0), 0.0, 1.0), smoothstep(-0.5, 1.5, across), max(across / 4.0, wide / 9.0));
    }
  #endif
  return vec3(0.0);
}

// The light of the shade instead of three.js's even one, about as much of it: cool from the part of the sky the
// surface looks at, warm from the ground and most of all from a sunny wall across; darker down in a lane.
vec3 airAmbient(vec3 plain, vec3 n, vec3 closed, float sunny) {
  float much = dot(plain, AIR_MUCH);
  vec3 sky = textureLod(airMirror, airDomeAt(normalize(n + vec3(0.0, 0.9, 0.0))), 5.0).rgb;
  vec3 cool = mix(vec3(1.0), sky / max(dot(sky, AIR_MUCH), 1e-4), 0.55);
  float across = closed.y * max(-dot(n.xz, airSun.xz), 0.0);
  float thrown = clamp(0.28 - 0.26 * n.y + 0.52 * closed.x + 0.55 * across, 0.0, 1.0);
  return mix(plain, much * (1.12 - 0.34 * closed.x + 0.16 * across) * mix(cool, airThrown, thrown), 1.0 - sunny);
}

// What a smooth surface mirrors: the sky, or the houses across and the ground. v: toward the eye; around: their light.
// A dark smooth pane is a window: two sheets of glass with a dark room behind, and none hangs quite straight.
#ifdef GLOSSY
vec3 airMirrored(vec3 v, vec3 n, vec3 at, vec3 closed, vec3 around, float rough, float metal, vec3 color) {
  float pane = smoothstep(0.24, 0.17, rough) * (1.0 - metal) * smoothstep(0.30, 0.10, max(color.r, max(color.g, color.b)));
  vec3 cell = floor(at / 0.9);
  vec3 tilt = fract(sin(dot(cell, vec3(12.7, 31.1, 7.4)) + vec3(0.0, 1.7, 3.1)) * 4375.5) - 0.5;
  vec3 r = reflect(-v, normalize(n + 0.022 * pane * tilt));
  vec3 sky = textureLod(airMirror, airDomeAt(vec3(r.x, max(r.y, 0.02), r.z)), 1.0 + 6.0 * rough).rgb;
  float roofs = closed.z * max(dot(r.xz, n.xz), 0.0);
  return mix(sky, around, smoothstep(0.08, -0.10, r.y - max(roofs, 0.0))) * (1.0 + 1.1 * pane);
}
#endif
`;

// How much of the sun reaches a point: from the wide shadow map, near the walker from the small sharp one. That one's
// place is worked out here for every dot: as a second light of three.js it would cost every corner of the city.
const SUN_SHADOW = /* glsl */`
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
float airSunlit(vec3 at, vec3 n) {
  float k = 0.0, lit = 1.0;
  DirectionalLightShadow s = directionalLightShadows[0];
  #ifdef NEAR
    vec4 box = airNearBox * vec4(at + 0.075 * n, 1.0);
    vec2 off = abs(box.xy * 2.0 - 1.0);
    k = airNear * smoothstep(1.0, 0.85, max(off.x, off.y));
    if (k > 0.0) lit = getShadow(airNearMap, vec2(${f1(BOX_DOTS)}), s.shadowIntensity, -0.00003, s.shadowRadius, box);
  #endif
  if (k < 1.0) lit = mix(getShadow(directionalShadowMap[0], s.shadowMapSize, s.shadowIntensity, s.shadowBias, s.shadowRadius, vDirectionalShadowCoord[0]), lit, k);
  return lit;
}
#endif`;

// three.js's own light code with the loop over the suns, the sky light and the mirrored light changed
const LIGHT_BEGIN = (() => {
  const swap = (text, pattern, by) => {
    if (!pattern.test(text)) throw new Error(`three.js has no ${pattern}`);
    return text.replace(pattern, () => by);
  };
  let text = swap(THREE.ShaderChunk.lights_fragment_begin,
    /#if \( NUM_DIR_LIGHTS > 0 \) && defined\( RE_Direct \)[\s\S]*?#pragma unroll_loop_end\s*#endif/, `
vec3 airAt = cameraPosition + (vec4(-vViewPosition, 0.0) * viewMatrix).xyz, airNormal = inverseTransformDirection(geometryNormal, viewMatrix);
float airSunny = 1.0;
#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
  getDirectionalLightInfo( directionalLights[ 0 ], directLight );
  #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
    if ( receiveShadow ) airSunny = airSunlit( airAt, airNormal );
  #endif
  directLight.color *= airSunny;
  RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
  airSunny *= smoothstep( 0.0, 0.2, dot( geometryNormal, directLight.direction ) );
#endif`);
  text = swap(text, /(for \( int i = 0; i < NUM_HEMI_LIGHTS; i \+\+ \)[\s\S]*?#pragma unroll_loop_end\s*#endif)/, `for ( int i = 0; i < NUM_HEMI_LIGHTS; i ++ ) {
			irradiance += getHemisphereLightIrradiance( hemisphereLights[ i ], geometryNormal );
		}
		#pragma unroll_loop_end
	#endif
	vec3 airIn = vec3( 0.0 );
	if ( airTinted ) {
		airIn = airClosed( airAt, airNormal );
		irradiance = airAmbient( irradiance, airNormal, airIn, airSunny );
	}`);
  return `${text}
#if defined( RE_IndirectSpecular ) && defined( GLOSSY )
  float airGloss = max( 1.0 - smoothstep( 0.28, 0.62, roughnessFactor ), metalnessFactor );
  if ( airGloss > 0.01 ) {
    vec3 airEye = inverseTransformDirection( geometryViewDir, viewMatrix );
    radiance += airGloss * airMirrored( airEye, airNormal, airAt, airIn, irradiance * 0.20, roughnessFactor, metalnessFactor, diffuseColor.rgb );
  }
#endif`;
})();

// ---------------------------------------------------------------- the whole thing
// renderer, scene, camera: the viewer's; seed: of the world; places: { name, at } of the spots the page knows, the
// middle of the old town first; still: time stands at one moment; calm: the visitor
// asked the system for less motion, so nothing moves by itself;
// light: a slower machine (a phone, the software renderer) gets smaller pictures.
export function createSky({ renderer, scene, camera, seed = 1, places = [], still = false, calm = false, light = false }) {
  const color = () => ({ value: new THREE.Color() });
  const U = {                                       // one object per value: every shader reads the same ones
    airTime: { value: 40 }, airSun: { value: new THREE.Vector3(0, 1, 0) },
    airTop: color(), airMid: color(), airLow: color(), airAway: color(), airWarm: color(), airGlow: color(),
    airLobes: { value: new THREE.Vector3() }, airShape: { value: new THREE.Vector3(9, 1.8, 0) },
    airFog: { value: new THREE.Vector2(800, 3000) }, airReach: { value: 12000 }, airShore: { value: new THREE.Vector4(0, 0, 1e6, 1e6) }, airCoast: { value: coastRing(null) },
    airMirror: { value: null }, airDeep: color(), airBeam: color(), airLand: color(), airPale: color(), airSea: { value: new THREE.Vector3(ALL_SLOPES, 0.1, 0) },
    airClouds: { value: null }, airSunlit: color(), airShaded: color(), airWisp: { value: new THREE.Vector4() },
    airWind: { value: new THREE.Vector4() }, airLayer: { value: new THREE.Vector3() },
    airDisc: { value: new THREE.Vector4() }, airMoon: { value: 0 },
    airThrown: { value: new THREE.Vector3(1, 1, 1) }, airTinted: { value: false }, airHeights: { value: null }, airAbove: { value: new THREE.Vector4(0, 0, 1, 0) },
    airStars: { value: 0 }, airLit: { value: 0 }, airNear: { value: 0 }, airNearMap: { value: null }, airNearBox: { value: new THREE.Matrix4() },
  };
  const live = new THREE.Group();
  scene.add(live);
  const alive = (o, order) => {                     // on the live layer, always drawn, never picked by a click
    o.layers.set(LIVE);
    o.frustumCulled = false;
    o.renderOrder = order;
    o.raycast = () => {};
    live.add(o);
    return o;
  };

  // a picture made by one shader over a whole target
  const screen = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  const painter = new THREE.Mesh(screen);
  painter.frustumCulled = false;
  const flatCamera = new THREE.Camera();
  function paint(material, target) {
    const before = renderer.getRenderTarget(), clears = renderer.autoClear;
    painter.material = material;
    renderer.autoClear = false;
    renderer.setRenderTarget(target);
    renderer.render(painter, flatCamera);
    renderer.setRenderTarget(before);
    renderer.autoClear = clears;
  }

  // clouds
  const DOME = light ? 1024 : 2048;
  const domeTarget = new THREE.WebGLRenderTarget(DOME, DOME, { depthBuffer: false });
  U.airClouds.value = domeTarget.texture;
  const cloudMaps = new Map();
  const lightFrom = new THREE.Vector3(0, 1, 0), seenSun = new THREE.Vector3();      // toward the light; toward the sun one sees
  const cloudMaterial = new THREE.ShaderMaterial({
    depthTest: false, depthWrite: false, vertexShader: FULL_SCREEN, fragmentShader: DRAW_CLOUDS,
    uniforms: { map: { value: null }, lumps: { value: lumpBlock(dice(seed, 'lumps')) }, airSun: U.airSun,
                layer: { value: new THREE.Vector4() }, skin: { value: new THREE.Vector3() }, drift: { value: new THREE.Vector2() } },
  });
  const mirrorTarget = new THREE.WebGLRenderTarget(256, 256, {
    depthBuffer: false, type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const mirrorMaterial = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: FULL_SCREEN,
    fragmentShader: AIR + CLOUDS + MIRROR_FRAGMENT, uniforms: { ...U, airMirror: { value: null } } });

  let look = null;
  const blown = new THREE.Vector4();                // how far the wind has carried the clouds, all in all
  const drawnAt = new THREE.Vector4();              // the same when their picture was made
  function drawClouds() {
    const recipe = look.clouds;
    if (!cloudMaps.has(recipe)) cloudMaps.set(recipe, cloudMap(recipe, seed));
    const u = cloudMaterial.uniforms;
    u.map.value = cloudMaps.get(recipe);
    u.layer.value.set(recipe.base, recipe.density, recipe.soft, light ? 90 : 170);
    u.skin.value.fromArray(recipe.lumps);
    drawnAt.copy(blown);
    u.drift.value.set(-drawnAt.x, -drawnAt.y);
    U.airWind.value.set(0, 0, 0, 0);
    seenSun.copy(U.airSun.value);
    U.airSun.value.copy(lightFrom);              // at dusk the sun has gone, but its light still comes from there
    paint(cloudMaterial, domeTarget);
    U.airSun.value.copy(seenSun);
    paint(mirrorMaterial, mirrorTarget);
    U.airMirror.value = mirrorTarget.texture;
  }

  // sky and stars
  const sky = alive(new THREE.Mesh(screen, new THREE.ShaderMaterial({
    vertexShader: SKY_VERTEX, fragmentShader: AIR + CLOUDS + SKY_FRAGMENT, uniforms: U, depthWrite: false })), 5);
  const stars = alive(new THREE.Points(starPoints(dice(seed, 'stars')), new THREE.ShaderMaterial({
    vertexShader: AIR + CLOUDS + STAR_VERTEX, fragmentShader: STAR_FRAGMENT, transparent: true, depthWrite: false,
    blending: THREE.AdditiveBlending, uniforms: { ...U, dots: { value: renderer.getPixelRatio() } } })), 0);
  const sickle = alive(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    vertexShader: AIR + CLOUDS + SICKLE_VERTEX, fragmentShader: SICKLE_FRAGMENT, transparent: true, depthWrite: false,
    blending: THREE.AdditiveBlending, uniforms: U })), 6);

  // sea
  const waves = waveTile(dice(seed, 'waves'));
  waves.anisotropy = Math.min(light ? 2 : 8, renderer.capabilities.getMaxAnisotropy());
  const W = { seaWaves: { value: waves }, seaWind: { value: new THREE.Vector2(0.6, 0.8) }, seaShallow: color(), seaFoam: color(), seaBed: color(),
              seaGround: { value: null }, seaShore: { value: null }, seaBox: { value: new THREE.Vector4(0, 0, 0, 0) },
              seaCity: { value: null }, seaDot: { value: new THREE.Vector2(1, 1) } };
  const waters = [];
  function waterMaterial(defines = {}, more = {}) {
    const m = new THREE.ShaderMaterial({
      defines, vertexShader: SEA_VERTEX, fragmentShader: AIR + SEA_FRAGMENT, uniforms: { ...U, ...W, ...more },
      transparent: true, depthWrite: false,
      // a small constant depth offset lets land at sea level win
      polygonOffset: true, polygonOffsetFactor: 0, polygonOffsetUnits: 2 });
    waters.push(m);
    return m;
  }
  const sea = alive(new THREE.Mesh(waterSheet(), waterMaterial()), 1);

  // The water in the tiles: the sea's own sheets rest (the one wide sheet stands for all of them), lakes, rivers and
  // basins get the calm look in their own color.
  const ponds = new Map();
  function takeWater(o, level) {
    if (level) { o.layers.set(ASIDE); return; }       // not `visible`: in some tiles all the rest hangs on this mesh
    const { name, color: tint } = o.material;
    if (!ponds.has(name)) {
      const m = waterMaterial({ POND: 1 }, { pondColor: { value: new THREE.Color() } });
      m.name = name;
      m.userData = { water: true, shared: true, tint: tint.clone() };
      ponds.set(name, m);
    }
    o.material = ponds.get(name);
    o.layers.set(LIVE);
    o.renderOrder = 1;
  }

  // High: the city without sky, sea and birds is kept as a picture, with its distances in the fourth channel
  const keep = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false,
                                                   minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const keepMaterial = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: FULL_SCREEN,
    uniforms: { city: { value: null }, depths: { value: null }, near: { value: 1 }, far: { value: 1 } },
    fragmentShader: `varying vec2 vUv; uniform sampler2D city, depths; uniform float near, far;
      void main() {
        float d = texture2D(depths, vUv).r;
        gl_FragColor = vec4(texture2D(city, vUv).rgb, d >= 1.0 ? 60000.0 : near * far / (far - d * (far - near)));
      }` });
  const againMaterial = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: FULL_SCREEN,
    uniforms: { city: { value: keep.texture } },
    fragmentShader: 'varying vec2 vUv; uniform sampler2D city; void main() { gl_FragColor = vec4(texture2D(city, vUv).rgb, 1.0); }' });

  // The live layer as a step of the viewer's chain, after the contact shading. It draws over the city's colors and
  // looks at the city's depth, which both buffers of the chain share, but never writes it.
  const livePass = {
    enabled: true, needsSwap: false, renderToScreen: false,
    again: false,                 // true: only the time has moved on, the kept picture is still good
    kept: false,
    setSize(w, h) {
      keep.setSize(w, h);
      W.seaDot.value.set(1 / w, 1 / h);
      this.kept = false;
    },
    render(_, writeBuffer, readBuffer) {
      if (this.again) paint(againMaterial, readBuffer);
      else {
        const u = keepMaterial.uniforms;
        u.city.value = readBuffer.texture;
        u.depths.value = readBuffer.depthTexture;
        u.near.value = camera.near;
        u.far.value = camera.far;
        paint(keepMaterial, keep);
        this.kept = true;
      }
      useCity(true);
      drawLive(readBuffer);
    },
    dispose() { keep.dispose(); },
  };

  function useCity(on) {
    W.seaCity.value = on ? keep.texture : null;
    for (const m of waters) {
      if (Boolean(m.defines.CITY) === on) continue;
      if (on) m.defines.CITY = 1; else delete m.defines.CITY;
      m.blending = on ? THREE.NoBlending : THREE.NormalBlending;
      m.needsUpdate = true;
    }
  }

  function drawLive(target) {
    const { background, matrixWorldAutoUpdate } = scene, clears = renderer.autoClear, seen = camera.layers.mask;
    scene.background = null;               // a background color would clear what is there
    scene.matrixWorldAutoUpdate = false;
    live.updateMatrixWorld(true);
    for (const o of scene.children) if (o.isLight) o.layers.enable(LIVE);     // the same lights, or every look would be compiled again
    renderer.autoClear = false;
    camera.layers.set(LIVE);
    renderer.setRenderTarget(target);
    renderer.render(scene, camera);
    camera.layers.mask = seen;
    renderer.autoClear = clears;
    Object.assign(scene, { background, matrixWorldAutoUpdate });
  }

  // both buffers of the chain on one depth picture
  function chainTarget() {
    return new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthTexture: new THREE.DepthTexture(1, 1) });
  }
  function joinChain(composer) {
    composer.renderTarget2.depthTexture = composer.renderTarget1.depthTexture;
    for (const pass of composer.passes) {        // the later steps must not paint over the kept depth
      if (pass.material) Object.assign(pass.material, { depthTest: false, depthWrite: false });
    }
    // ... nor wipe it: three.js clears a target with its depth before each picture, and without the depth the far land would
    // cover the city as soon as the camera rests. The last step draws on the screen, which has a depth of its own.
    for (const pass of composer.passes.slice(composer.passes.indexOf(livePass) + 1, -1)) {
      const render = pass.render.bind(pass);
      pass.render = (...given) => {
        const clears = renderer.autoClear;
        renderer.autoClear = false;
        render(...given);
        renderer.autoClear = clears;
      };
    }
  }

  // The shores, from the land drawn from above. `box`: [x0, z0, x1, z1] of all tiles; `land`: their group.
  let shoresOf = '';
  function findShores(land, box, version) {
    if (shoresOf === version) return;
    shoresOf = version;
    const [x0, z0, x1, z1] = box, wide = x1 - x0, tall = z1 - z0;
    const dots = (m, most) => Math.min(most, 2 ** Math.ceil(Math.log2(m / 1.6)));
    if (W.seaGround.value === null) {
      W.seaGround.target = new THREE.WebGLRenderTarget(dots(wide, light ? 1024 : 2048), dots(tall, light ? 1024 : 2048), {
        type: THREE.HalfFloatType, format: THREE.RedFormat });
      W.seaShore.target = new THREE.WebGLRenderTarget(wide > 4000 && !light ? 512 : 256, tall > 4000 && !light ? 512 : 256, { depthBuffer: false });
    }
    W.seaGround.value = null;                    // not while it is being drawn
    const above = new THREE.OrthographicCamera(-wide / 2, wide / 2, tall / 2, -tall / 2, 1, 4000);
    above.position.set((x0 + x1) / 2, 3000, (z0 + z1) / 2);
    above.up.set(0, 0, -1);
    above.lookAt(above.position.x, 0, above.position.z);
    above.layers.set(GROUND);
    fromAbove(land, above, W.seaGround.target, NO_TILE);
    shoreMaterial.uniforms.ground.value = W.seaGround.target.texture;
    shoreMaterial.uniforms.meters.value.set(wide, tall);
    paint(shoreMaterial, W.seaShore.target);
    W.seaGround.value = W.seaGround.target.texture;
    W.seaShore.value = W.seaShore.target.texture;
    W.seaBox.value.set(x0, z1, 1 / wide, -1 / tall);
    openSide(box);
    placeBirds();
  }
  const shoreMaterial = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: FULL_SCREEN,
    fragmentShader: SHORE_FRAGMENT, uniforms: { ground: { value: null }, meters: { value: new THREE.Vector2() } } });

  // the heights of a group's ground, walls and roofs as seen by a camera above it; `none`: where nothing stands
  const heights = new THREE.Scene();
  heights.overrideMaterial = new THREE.ShaderMaterial({ vertexShader: HEIGHT_VERTEX, fragmentShader: HEIGHT_FRAGMENT,
    side: THREE.DoubleSide, uniforms: { lowest: { value: 0 } } });
  heights.matrixWorldAutoUpdate = false;
  const oldClear = new THREE.Color();
  function fromAbove(land, above, target, none) {
    const before = renderer.getRenderTarget(), alpha = renderer.getClearAlpha(), clears = renderer.autoClear;
    renderer.getClearColor(oldClear);
    heights.children = [land];
    heights.background = null;
    heights.overrideMaterial.uniforms.lowest.value = none;
    above.updateMatrixWorld();
    renderer.autoClear = false;
    renderer.setRenderTarget(target);
    const gl = renderer.getContext();
    renderer.clear(false, true, false);
    gl.clearBufferfv(gl.COLOR, 0, [none, 0, 0, 1]);
    renderer.render(heights, above);
    heights.children = [];
    renderer.setRenderTarget(before);
    renderer.setClearColor(oldClear, alpha);
    renderer.autoClear = clears;
  }

  // Which way the open sea lies, from the water along the edge of the tiles. The haze behind the land stays haze, the
  // haze behind the water is a far sea.
  function openSide(box) {
    const target = W.seaShore.target, { width, height } = target;
    const data = new Uint8Array(width * height * 4);
    renderer.readRenderTargetPixels(target, 0, 0, width, height, data);
    const spot = (k) => ({ wet: data[k + 2] > 200, known: data[k + 2] > 200 || data[k + 2] < 50, open: data[k] / 255,
                          land: data[k + 1] / 255 * FAR_LAND, top: data[k + 3] });
    shores.spots = { width, height, at: (i, j) => ({ x: box[0] + (i + 0.5) / width * (box[2] - box[0]),
      z: box[3] - (j + 0.5) / height * (box[3] - box[1]), ...spot((j * width + i) * 4) }) };
    shores.water = (x, z) => {                   // is there water at this spot, how open is it, how far is the land, how high the roof
      const i = Math.floor((x - box[0]) / (box[2] - box[0]) * width), j = Math.floor((box[3] - z) / (box[3] - box[1]) * height);
      return i < 0 || j < 0 || i >= width || j >= height ? null : spot((j * width + i) * 4);
    };
    const mx = (box[0] + box[2]) / 2, mz = (box[1] + box[3]) / 2, edge = [], toSea = new THREE.Vector2();
    const step = (box[2] - box[0]) / width, out = Math.hypot(box[2] - mx, box[3] - mz);
    for (let k = 0; k < RING; k++) {             // the last spot of the tiles in every direction
      const a = (k + 0.5) / RING * 2 * Math.PI, x = Math.cos(a), z = Math.sin(a);
      for (let r = out; r > 0; r -= step) {
        const s = shores.water(mx + x * r, mz + z * r);
        if (!s || !s.known) continue;
        edge.push([a, s.wet ? 1 : 0]);
        if (s.wet) toSea.add(new THREE.Vector2(x, z));
        break;
      }
    }
    U.airCoast.value.dispose();
    U.airCoast.value = coastRing(edge);
    U.airShore.value.set(mx, mz, (box[2] - box[0]) / 2, (box[3] - box[1]) / 2);
    if (toSea.length() > 1) W.seaWind.value.copy(toSea).normalize().multiplyScalar(-1).rotateAround(new THREE.Vector2(), 0.45);   // a breeze from the sea
  }
  const shores = { water: () => null, spots: null };

  // ---------------------------------------------------------------- birds
  // `places`: the named spots the page knows (its views and the middle of the old town). Once the shores are known the
  // parties are put there; by night they sleep.
  const flocks = new THREE.Group();
  live.add(flocks);
  function addFlock(kind, soars, birds) {
    const g = new THREE.InstancedBufferGeometry();
    for (const [name, attribute] of Object.entries(birdShape(kind))) g.setAttribute(name, attribute);
    for (const name of ['party', 'round_', 'bird']) {
      g.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(birds.flatMap((b) => b[name])), 4));
    }
    g.instanceCount = birds.length;
    const m = new THREE.ShaderMaterial({ vertexShader: BIRD_VERTEX, fragmentShader: AIR + BIRD_FRAGMENT, side: THREE.DoubleSide,
      transparent: true, depthWrite: false,
      uniforms: { ...U, seaFoam: W.seaFoam, half_: { value: kind.half }, soars: { value: soars }, tall: tallness } });
    flocks.add(alive(new THREE.Mesh(g, m), 2));
  }
  const tallness = { value: 1000 };              // dots from the top of the picture to its foot

  function placeBirds() {
    const roll = dice(seed, 'birds'), swifts = [], gulls = [];
    const isCoast = ({ name }) => /port|corniche|beach|harbou?r/i.test(name);
    const roofs = places.filter((p) => !isCoast(p) && !/street|station/i.test(p.name));
    const party = (list, count, x, y, z, [r1, r2], speed, spread) => {
      const start = roll() * 6.283, turn = (roll() < 0.5 ? -1 : 1) * speed / r1;
      const round_ = [r1, r2, turn, -turn * between(roll, 1.3, 2.4)];
      for (let k = 0; k < count; k++) {
        list.push({ party: [x, y, z, start], round_, bird: [roll() * spread[0], between(roll, -1, 1) * spread[1], between(roll, -1, 1) * spread[2], roll()] });
      }
    };
    for (let k = 0; k < 15 && roofs.length; k++) {
      const at = k < 9 ? roofs[0].at : roofs[k % roofs.length].at, away = Math.sqrt(roll()) * (k < 9 ? 130 : 40), a = roll() * 6.283;
      const x = at.x + away * Math.cos(a), z = at.z + away * Math.sin(a), r1 = between(roll, 24, 58), r2 = between(roll, 7, 20);
      let top = at.y;                            // above the highest roof on their way, a tower aside
      const roofsHere = [];
      for (let i = 0; i < 40; i++) {
        const s = shores.water(x + r1 * Math.cos(i * 2.4) * Math.sqrt(i / 40), z + r1 * Math.sin(i * 2.4) * Math.sqrt(i / 40));
        if (s && s.known) roofsHere.push(s.top);
      }
      if (roofsHere.length) top = roofsHere.sort((p, q) => p - q)[Math.floor(roofsHere.length * 0.85)];
      party(swifts, Math.round(between(roll, 6, 17)), x, top + between(roll, 8, 32), z, [r1, r2], between(roll, 10, 14.5), [2.6, 3.5, 2.5]);
    }
    if (shores.spots) {                          // gulls: over the water's edge, near the port and the corniche
      const { width, height, at } = shores.spots, edge = [];
      for (let j = 1; j < height; j += 2) {
        for (let i = 1; i < width; i += 2) {
          const s = at(i, j);
          if (s.wet && s.land > 6 && s.land < 60) edge.push(s);
        }
      }
      for (const [k, p] of places.filter(isCoast).entries()) {
        const near = edge.map((s) => ({ s, far: Math.hypot(s.x - p.at.x, s.z - p.at.z) })).sort((a, b) => a.far - b.far).slice(0, 220);
        for (let n = 0; n < 4 && near.length; n++) {
          const { s } = near[Math.floor(roll() * near.length)], r1 = between(roll, 13, 34);
          party(gulls, Math.round(between(roll, 4, 8)), s.x, between(roll, 7, 26), s.z, [r1, between(roll, 4, 14)], between(roll, 6, 8.5), [r1 * 0.9, 4, 4.5 - k]);
        }
      }
    }
    for (const m of [...flocks.children]) { m.geometry.dispose(); m.material.dispose(); flocks.remove(m); }
    if (swifts.length) addFlock(SWIFT, 0, swifts);
    if (gulls.length) addFlock(GULL, 1, gulls);
  }

  // ---------------------------------------------------------------- the clock
  // Clouds, waves and birds move while somebody is there: at most PACE pictures a second, only while one costs
  // less than LIMIT, easing to a stop a while after the last touch. A hidden page gets no frames at all.
  const PACE = 30, LIMIT = 25;                 // pictures a second, milliseconds
  const AWAKE = 48, DOZE = 14;                 // seconds without a touch until it slows down, and until it stands
  const clock = { speed: 0, last: 0, touched: performance.now(), drawn: 0, begun: 0, costs: [], slow: null, asleep: false };
  for (const name of ['pointerdown', 'pointermove', 'wheel', 'keydown', 'touchstart']) {
    window.addEventListener(name, () => { clock.touched = performance.now(); }, { passive: true });
  }

  // Moves the time on. True when the camera rests but the air wants a new picture. busy: one is drawn anyway.
  function tick(now, busy) {
    const dt = Math.min((now - clock.last) / 1000, 0.1);
    clock.last = now;
    if (still || calm) return false;
    if (busy) clock.touched = Math.max(clock.touched, now);
    const alone = (now - clock.touched) / 1000 - AWAKE;
    const want = alone < 0 ? 1 : Math.max(0, 1 - alone / DOZE);
    clock.speed += (want - clock.speed) * Math.min(1, 2.5 * dt);
    if (want === 0 && clock.speed < 0.01) {
      if (!clock.asleep) {                     // nobody looks: a good moment to draw the drifted clouds afresh
        clock.asleep = true;
        if (blown.clone().sub(drawnAt).length() > 400) drawClouds();
      }
      return false;
    }
    clock.asleep = false;
    if (!busy && tooSlow()) return false;
    U.airTime.value += dt * clock.speed;
    blown.x += LOW_WIND[0] * dt * clock.speed; blown.y += LOW_WIND[1] * dt * clock.speed;
    blown.z += HIGH_WIND[0] * dt * clock.speed; blown.w += HIGH_WIND[1] * dt * clock.speed;
    U.airWind.value.copy(blown).sub(drawnAt);
    if (busy || now - clock.drawn < 1000 / PACE - 3) return false;
    return true;
  }

  // A view that proved too dear stays still until the camera has moved on or the quality has changed.
  const here = () => `${livePass.enabled} ${Math.round(camera.position.x / 40)} ${Math.round(camera.position.y / 40)} ${Math.round(camera.position.z / 40)}`;
  function tooSlow() {
    if (clock.slow !== null && clock.slow === here()) return true;
    clock.slow = null;
    if (clock.costs.length < 6) return false;
    const middle = [...clock.costs].sort((a, b) => a - b)[3];
    clock.costs.length = 0;
    if (middle > LIMIT) clock.slow = here();
    return clock.slow !== null;
  }

  // `split`: High. The city is drawn without the live layer, which `livePass` adds; otherwise both go in one draw.
  function before(again, split) {
    if (split) camera.layers.disable(LIVE); else camera.layers.enable(LIVE);
    livePass.enabled = split;
    livePass.again = again && livePass.kept;
    if (!split) useCity(false);
    sea.position.set(camera.position.x, SEA_LEVEL, camera.position.z);
    if (scene.fog) U.airFog.value.set(scene.fog.near, scene.fog.far);
    tallness.value = renderer.domElement.height;
    clock.begun = performance.now();
    clock.drawn = clock.begun;
    clock.again = again;
  }

  // how long the graphics card worked on the picture just ordered
  function after() {
    if (!clock.again || still) return;
    const gl = renderer.getContext(), done = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0), { begun } = clock;
    gl.flush();
    const check = () => {
      const ms = performance.now() - begun;
      if (gl.getSyncParameter(done, gl.SYNC_STATUS) !== gl.SIGNALED && ms < 300) { setTimeout(check, 2); return; }
      gl.deleteSync(done);
      clock.costs.push(ms);
    };
    setTimeout(check, 2);
  }

  // ---------------------------------------------------------------- the city's own materials
  // `glossy`: something in it is smooth or of metal; `lit`: window glass that shines in the evening. Every flat has its
  // own moment for that, U.airLit (0 none, 1 all) runs past them. A pane (attribute `pane`) is not there before it.
  function patch(shader, glossy, lit) {
    if (!shader.fragmentShader.includes('#include <lights_fragment_begin>')) return;       // a look without light keeps its own
    Object.assign(shader.uniforms, U);
    const change = (a, b) => {
      if (!shader.fragmentShader.includes(a)) throw new Error(`three.js has no ${a}`);
      shader.fragmentShader = shader.fragmentShader.replace(a, () => b);
    };
    change('#include <common>', `${light ? '' : '#define NEAR'}\n${glossy ? '#define GLOSSY' : ''}\n#include <common>\n${AIR}${LIGHT}`);
    change('#include <shadowmap_pars_fragment>', `#include <shadowmap_pars_fragment>\n${SUN_SHADOW}`);
    change('#include <lights_fragment_begin>', LIGHT_BEGIN);
    change('#include <opaque_fragment>', `#include <opaque_fragment>
      #ifdef USE_FOG
        gl_FragColor.rgb = airVeil(gl_FragColor.rgb, airAt, 0.0);
      #endif`);
    change('#include <fog_fragment>', '');
    if (!lit) return;
    shader.vertexShader = `attribute float pane;\nuniform float airLit;\nvarying float vHome;\n${shader.vertexShader}`
      .replace('#include <project_vertex>', `#include <project_vertex>
        vec4 homeAt = vec4(0.0, 0.0, 0.0, 1.0);
        #ifdef USE_INSTANCING
          homeAt = instanceMatrix * homeAt;
        #endif
        vec3 home = floor((modelMatrix * homeAt).xyz / vec3(8.0, 3.3, 8.0) + 0.01);
        vHome = 0.97 * fract(sin(dot(home, vec3(12.9898, 39.425, 78.233))) * 43758.5453);
        if (pane > 0.5 && airLit <= vHome) gl_Position = vec4(0.0, 0.0, 2.0, 1.0);`);
    change('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      totalEmissiveRadiance *= smoothstep(vHome, vHome + 0.015, airLit);`);
    shader.fragmentShader = `uniform float airLit;\nvarying float vHome;\n${shader.fragmentShader}`;
  }

  // ---------------------------------------------------------------- near the walker
  // Two pictures that go with a camera near the ground, drawn again only when it has walked on some way: a small shadow
  // box (6 cm a dot) and the heights of the houses round it. Higher up both fade out, so nothing jumps.
  const BOX = 61, SUN_AWAY = 500;                                 // half its width, and how far off its sun stands
  const ROUND = 256, ROUND_DOTS = 1024;                           // meters, dots along a side
  const nearSun = light ? null : new THREE.DirectionalLight();    // not in the scene: only three.js's shadow map sees it
  const nearLand = light ? null : new THREE.WebGLRenderTarget(ROUND_DOTS, ROUND_DOTS, { type: THREE.HalfFloatType, format: THREE.RedFormat,
    generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const walker = { box: new THREE.Vector3(Infinity, 0, 0), land: new THREE.Vector3(Infinity, 0, 0), version: -1, high: 0 };
  if (nearSun) {
    nearSun.castShadow = true;
    nearSun.shadow.mapSize.set(BOX_DOTS, BOX_DOTS);
    nearSun.shadow.autoUpdate = false;
    U.airNearBox.value = nearSun.shadow.matrix;
    const maps = renderer.shadowMap, drawMaps = maps.render;
    maps.render = (lights, land, eyes) => {
      drawMaps.call(maps, alone ? [nearSun] : lights, land, alone ? camera : eyes);
      if (nearSun.shadow.map) U.airNearMap.value = nearSun.shadow.map.texture;
    };
  }

  // The near shadows are drawn at their own moment, with only what stands there: in one go with the picture, that would
  // have to hold all things of the city. A camera that sees nothing makes three.js draw the shadow map and no more.
  let alone = false;
  const blind = new THREE.PerspectiveCamera(), speck = light ? null : new THREE.WebGLRenderTarget(1, 1);
  blind.layers.disableAll();
  function drawNearSun() {
    const due = renderer.shadowMap.needsUpdate, before = renderer.getRenderTarget();
    alone = renderer.shadowMap.needsUpdate = nearSun.shadow.needsUpdate = true;
    renderer.setRenderTarget(speck);
    renderer.render(scene, blind);
    renderer.setRenderTarget(before);
    alone = false;
    renderer.shadowMap.needsUpdate = due;
  }

  // the ground or the roofs under the camera, the mean of 40 m round it
  function footing() {
    const { x, y, z } = camera.position;
    let sum = 0, count = 0;
    for (let i = -2; i <= 2; i++) {
      for (let j = -2; j <= 2; j++) {
        const s = shores.water(x + 10 * i, z + 10 * j);
        if (s && s.known) { sum += s.top; count++; }
      }
    }
    return count ? sum / count : y - 2;
  }

  // `land`: the group of the tiles, `version`: it changes with them; `shadows`: they are on; `anew`: draw them again; `fades`:
  // between which heights over the ground both pictures go
  const ahead = new THREE.Vector3(), want = new THREE.Vector3(), across = new THREE.Vector3(), upward = new THREE.Vector3();
  function follow(land, version, shadows, anew, gather = () => {}, fades = [60, 120]) {
    if (!nearSun) return;
    const foot = footing(), near = 1 - THREE.MathUtils.smoothstep(camera.position.y - foot, ...fades);
    U.airNear.value = shadows ? near : 0;
    U.airAbove.value.w = near;
    if (near <= 0) { walker.box.x = walker.land.x = Infinity; return; }
    camera.getWorldDirection(ahead).setY(0);
    want.copy(camera.position).addScaledVector(ahead.normalize(), 25).setY(foot);
    if (version !== walker.version || Math.hypot(want.x - walker.land.x, want.z - walker.land.z) > 40) {
      walker.version = version;
      walker.land.set(Math.round(want.x / 32) * 32, 0, Math.round(want.z / 32) * 32);
      drawNearLand(land);
    }
    if (shadows && (anew || want.distanceTo(walker.box) > 16)) {
      walker.box.set(Math.round(want.x / 18) * 18, Math.round(foot / 6) * 6, Math.round(want.z / 18) * 18);
      gather(walker.box, 0.5 * BOX + 45);        // what stands round the walker, also behind the camera: a tree's shadow is long
      placeNearSun();
    }
  }

  function drawNearLand(land) {
    const { x, z } = walker.land, half = ROUND / 2;
    const above = new THREE.OrthographicCamera(-half, half, half, -half, 1, 4000);
    above.position.set(x, 3000, z);
    above.up.set(0, 0, -1);
    above.lookAt(x, 0, z);
    above.layers.set(GROUND);
    U.airHeights.value = null;                   // not while it is being drawn
    fromAbove(land, above, nearLand, 0);
    U.airHeights.value = nearLand.texture;
    U.airAbove.value.set(x - half, z + half, 1 / ROUND, U.airAbove.value.w);
  }

  function placeNearSun() {
    const toSun = lightFrom, { shadow, target, position } = nearSun;
    const up = BOX * Math.min(1, Math.max(0.5, 1.35 * toSun.y));                    // a low sun sees the ground as a narrow strip
    across.crossVectors(camera.up, toSun).normalize();
    upward.crossVectors(toSun, across);
    const u = 2 * BOX / BOX_DOTS, v = 2 * up / BOX_DOTS, at = target.position.copy(walker.box);
    at.y += 6;
    at.addScaledVector(across, Math.round(at.dot(across) / u) * u - at.dot(across));       // whole dots, so its edges do not crawl
    at.addScaledVector(upward, Math.round(at.dot(upward) / v) * v - at.dot(upward));
    position.copy(at).addScaledVector(toSun, SUN_AWAY);
    Object.assign(shadow.camera, { left: -BOX, right: BOX, top: up, bottom: -up, near: 1, far: 2 * SUN_AWAY });
    shadow.camera.updateProjectionMatrix();
    nearSun.updateMatrixWorld();
    target.updateMatrixWorld();
    drawNearSun();
  }

  // the first picture of a settled view: what needs the land to be there
  function settle(land, box, count) {
    findShores(land, box, `${count} ${box.join(' ')}`);
  }

  const set = (u, rgb) => u.value.setRGB(...rgb, THREE.LinearSRGBColorSpace);
  function wear() {
    const flat = Math.hypot(lightFrom.x, lightFrom.z), up = THREE.MathUtils.degToRad(look.height ?? 0);
    if (look.height === undefined) U.airSun.value.copy(lightFrom);
    else U.airSun.value.set(lightFrom.x / flat * Math.cos(up), Math.sin(up), lightFrom.z / flat * Math.cos(up));
    for (const [name, key] of [['airTop', 'top'], ['airMid', 'mid'], ['airLow', 'low'], ['airAway', 'away'], ['airWarm', 'warm'],
      ['airGlow', 'glow'], ['airDeep', 'deep'], ['airBeam', 'beam'], ['airLand', 'land'], ['airPale', 'pale'], ['airSunlit', 'sunlit'], ['airShaded', 'shaded']]) set(U[name], look[key]);
    set(W.seaShallow, look.shallow);
    set(W.seaFoam, look.foam);
    set(W.seaBed, look.sand);
    U.airLobes.value.fromArray(look.lobes);
    U.airShape.value.set(look.band, look.rise, look.gilt);
    U.airSea.value.y = look.glitter;
    U.airSea.value.z = look.sheen;
    U.airReach.value = look.clear;
    U.airThrown.value.fromArray(look.thrown || [1, 1, 1]);
    U.airTinted.value = Boolean(look.thrown);
    U.airWisp.value.set(...look.wisp, look.wispy);
    for (const m of ponds.values()) m.uniforms.pondColor.value.copy(m.userData.tint).multiplyScalar(look.pond);
    U.airLayer.value.set(look.clouds.base, look.reach, ICE_HEIGHT);
    U.airDisc.value.set(...look.disc, look.size);
    U.airMoon.value = look === LOOKS.night ? 1 : 0;
    U.airStars.value = look.stars || 0;
    stars.visible = look.stars > 0;
    sickle.visible = look.stars > 0 && look !== LOOKS.night;
    flocks.visible = look !== LOOKS.night;
  }

  // `sun`: where the light comes from
  function setLight(mode, sun) {
    look = LOOKS[mode] || LOOKS.golden;
    lightFrom.copy(sun).normalize();
    walker.box.x = Infinity;                     // the near shadows turn with the sun
    wear();
    drawClouds();
  }

  // Between two looks with the same light direction and the same clouds (golden hour and dusk): k 0 the first, 1 the
  // second. Only numbers move, nothing is compiled.
  function blend(from, to, k) {
    const a = LOOKS[from], b = LOOKS[to];
    const mix = (x, y) => x + (y - x) * k;
    look = { ...b };
    for (const key in b) {
      if (typeof b[key] === 'number') look[key] = mix(a[key], b[key]);
      else if (typeof b[key][0] === 'number') look[key] = b[key].map((v, i) => mix(a[key][i], v));
    }
    if (k >= 1) look = b;
    wear();
    paint(mirrorMaterial, mirrorTarget);         // what sea, panes and shade take from the sky
  }

  // what only the evening shows, drawn once beforehand (at no strength) so that its first picture is not late
  function rehearse(on) {
    if (U.airStars.value === 0) stars.visible = sickle.visible = on;
  }

  return { LIVE, GROUND, ASIDE, uniforms: U, setLight, blend, rehearse, tick, before, after, settle, follow, patch, takeWater, livePass, chainTarget, joinChain,
           shores, clock, parts: { sky, stars, sea, flocks, nearSun } };
}
