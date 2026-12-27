// The walker of the viewer (tools/viewer/walk.mjs) on a small street made by hand; tests/test_walk.py runs it in node.
// The street lies at height 0, x from -4 to 10 and z from -10 to 10. East of x = 4 a wall 3 m high with a doorway 1.2 m
// wide at z = 0; west of x = -4 a sidewalk 17 cm higher, up to a quay's edge at x = -8, then deep water. A car stands at
// (0, 5), a stall's cloth hangs 2.4 m over (2, -8), somebody stands at (7, 0), a bench 47 cm high at (-1, -7).
import assert from 'node:assert/strict';
import { Walker, pushOut } from '../tools/viewer/walk.mjs';
import { Visit, rehearse, relaxed, onTheWay } from '../tools/viewer/visit.mjs';
import { flocksOf, choose, leaveOut } from '../tools/viewer/flocks.mjs';

const ONE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
const quad = (a, b, c, d) => [[...a, ...b, ...c], [...a, ...c, ...d]];
const floor = (x0, x1, y, z0 = -10, z1 = 10) => quad([x0, y, z0], [x0, y, z1], [x1, y, z1], [x1, y, z0]);
const wall = (x, z0, z1, y0, y1) => quad([x, y0, z0], [x, y0, z1], [x, y1, z1], [x, y1, z0]);

function geometry(triangles) {
  const flat = triangles.flat();
  const position = { count: flat.length / 3, getX: (i) => flat[i * 3], getY: (i) => flat[i * 3 + 1], getZ: (i) => flat[i * 3 + 2] };
  return { index: null, attributes: { position } };
}

function box(w, h, d) {
  const [x, z] = [w / 2, d / 2];
  return [...quad([-x, 0, -z], [x, 0, -z], [x, h, -z], [-x, h, -z]), ...quad([-x, 0, z], [x, 0, z], [x, h, z], [-x, h, z]),
          ...wall(-x, -z, z, 0, h), ...wall(x, -z, z, 0, h), ...floor(-x, x, h, -z, z)];
}

const mesh = (triangles, water = false) => (
  { isMesh: true, geometry: geometry(triangles), matrixWorld: { elements: ONE }, material: { userData: { water } } });

function piece(name, w, h, d, places) {
  const full = geometry(box(w, h, d));
  full.boundingBox = { min: { x: -w / 2, y: 0, z: -d / 2 }, max: { x: w / 2, y: h, z: d / 2 } };
  const array = places.flatMap(([x, y, z]) => [...ONE.slice(0, 12), x, y, z, 1]);
  return { full, mesh: { name, parent: null, count: places.length, matrixWorld: { elements: ONE }, instanceMatrix: { array } } };
}

function street(more = [], pieces = []) {
  const meshes = [mesh([
    ...floor(-4, 10, 0), ...floor(-8, -4, 0.17), ...floor(-20, -8, -3), ...wall(-4, -10, 10, 0, 0.17), ...wall(-8, -10, 10, -3, 0.17),
    ...wall(4, -10, -0.6, 0, 3), ...wall(4, 0.6, 10, 0, 3), ...wall(4, -0.6, 0.6, 2.2, 3), ...floor(1, 3, 2.4, -9, -7), ...more,
  ]), mesh(floor(-20, -8, -0.5), true)];
  const things = [piece('car_taxi', 1.8, 1.4, 4, [[0, 0, 5]]), piece('person_shirt_walk', 0.5, 1.7, 0.4, [[7, 0, 0]]),
                  piece('bench_stone', 1.8, 0.47, 0.5, [[-1, 0, -7]]), ...pieces];
  const tile = { userData: { box: { min: { x: -20, y: -3, z: -10 }, max: { x: 10, y: 3, z: 10 } }, pieces: things },
                 traverse(use) { meshes.forEach(use); } };
  return new Walker(() => [tile]);
}

const walker = street();
const walk = (x, y, z, dx, dz, who = walker) => {
  const feet = { x, y, z };
  who.go(feet, dx, dz);
  return feet;
};
const near = (a, b, text) => assert.ok(Math.abs(a - b) < 0.02, `${text}: ${a}, not ${b}`);

const checks = {
  'a wall stops you a shoulder before it'() { near(walk(0, 0, -5, 8, 0).x, 3.7, 'x'); },
  'you slide along a wall'() {
    const p = walk(2, 0, -5, 4, 3);
    near(p.x, 3.7, 'x');
    assert.ok(p.z > -2.6);
  },
  'a doorway lets you through'() { assert.ok(walk(2, 0, 0, 3.4, 0).x > 5.2); },
  'a curb lifts you'() {
    const p = walk(0, 0, 0, -6, 0);
    near(p.x, -6, 'x');
    near(p.y, 0.17, 'y');
  },
  'the edge of the quay holds you'() {
    const p = walk(-6, 0.17, 0, -6, 0);
    assert.ok(p.x > -8.02);
    near(p.y, 0.17, 'y');
  },
  'the world ends where nothing is drawn'() { assert.ok(walk(-2, 0, 0, 0, 40).z < 10.02); },
  'a car stops you'() { near(walk(0, 0, 0, 0, 6).z, 2.7, 'z'); },
  'you go round somebody, also straight on'() {
    for (const z of [0.05, 0]) assert.ok(walk(5.5, 0, z, 4, 0).x > 7.6);
  },
  'you step over a bench and over a hole of its height, but down no higher step'() {
    assert.ok(walk(-1, 0, -5, 0, -4).z < -8.5);
    const pit = street([...wall(-3, -10, 10, -1, 0)]);
    assert.ok(walk(-6, 0.17, 0, 2.5, 0, pit).x > -3.6);
  },
  'you come down beside a car and under a cloth, never in or on them'() {
    const car = walker.land(0, 5), cloth = walker.land(2, -8);
    assert.ok(Math.abs(car.x) > 1.18 || Math.abs(car.z - 5) > 2.28, JSON.stringify(car));
    near(cloth.y, 0, 'under the cloth');
    assert.equal(walker.land(-14, 0, 2), null, 'nobody lands in deep water');
  },
  'shut in between low things you come out, but never through a wall'() {
    const ring = [[-1.05, 0], [1.05, 0], [0, -1.05], [0, 1.05]].map(([x, z]) => [2.6 + x, 0, z - 5]);
    const yard = street([], [piece('crate', 1.4, 0.7, 1.4, ring)]);       // the crate at the wall goes into it
    const p = { x: 2.6, y: 0, z: -5 };
    for (let k = 0; k < 80; k++) yard.go(p, 0.1, 0);
    near(p.x, 3.7, 'through the crate, up to the wall');
    for (let k = 0; k < 80; k++) yard.go(p, -0.1, 0);
    assert.ok(p.x < 0.6, `still shut in at ${p.x}`);
  },
  'the ear hears who is near, and a roof'() {
    const open = walker.around(0, 0, 0), under = walker.around(2, 0, -8);
    assert.deepEqual([open.people, open.roof, open.tight, open.soft, open.water], [1, false, false, false, Infinity]);
    assert.ok(under.roof === false && walker.around(7, 0, 0, 1).people === 1, 'a cloth of two meters is no roof');
  },
  async 'a guest is led round a car and through the doorway, gently'() {
    const steps = await relaxed(walker, await rehearse(walker, [[0, 0], [0, 9], [-3, 9], [-3, 0], [6, 0]]));
    assert.ok(steps.every((p) => !walker.inThing(p.x, p.y, p.z)), 'through the car');
    assert.ok(steps[steps.length - 1].x > 5.5 && steps.some((p) => p.z > 8.5), 'not to the end of the line');
    const visit = new Visit(steps, { sights: [{ d: 14, slow: 2, up: 0.1, rest: true }] });
    let last = visit.next(0), time = 0, turn = 0, pace = 0, stood = 0;
    for (; !visit.done && time < 120; time += 1 / 30) {
      const at = visit.next(1 / 30), way = Math.hypot(at.x - last.x, at.z - last.z) * 30;
      turn = Math.max(turn, Math.abs(at.yaw - last.yaw) * 30);
      pace = Math.max(pace, way);
      stood += way < 0.02 ? 1 / 30 : 0;
      last = at;
    }
    assert.ok(time < 119 && turn < 0.7 && pace < 1.6 && stood > 2, JSON.stringify({ time, turn, pace, stood }));
  },
  'every thing keeps its own places when only some are drawn'() {
    const at = (list) => list.flatMap(([x, z]) => [...ONE.slice(0, 12), x, 0, z, 1]);
    const thing = (places) => {
      const list = { array: Float32Array.from(at(places)), clearUpdateRanges() {}, addUpdateRange() {} };
      return { mesh: { count: places.length, instanceMatrix: list, matrixWorld: { elements: ONE }, parent: null } };
    };
    const trees = [[1, 1], [9, 9], [2, 2]], stalls = [[5, 5], [0, 0], [7, 7]];
    const things = [thing(trees), thing(trees), thing(stalls)], flocks = flocksOf(things);           // wood and leaves of a tree, a stall
    assert.deepEqual(flocks.map((f) => f.members.length), [2, 1], 'as many stalls as trees are no trees');
    for (const flock of flocks) {
      flock.spots = Float32Array.from({ length: 12 }, (_, i) => [flock.all[(i >> 2) * 16 + 12], 0, flock.all[(i >> 2) * 16 + 14], 1][i % 4]);
      choose(flock, (x) => (x < 6 ? x : -1), false);
    }
    const shown = (k, n) => Array.from({ length: n }, (_, i) => [...things[k].mesh.instanceMatrix.array.slice(i * 16 + 12, i * 16 + 15)].filter((_v, e) => e !== 1));
    assert.deepEqual([shown(0, 2), shown(1, 2), shown(2, 2)], [[[1, 1], [2, 2]], [[1, 1], [2, 2]], [[5, 5], [0, 0]]]);
    for (const flock of flocks) choose(flock, null, true);
    assert.deepEqual([shown(0, 3), shown(2, 3), flocks[1].shown], [trees, stalls, 3]);
    const way = [[0, 0], [1, 1.5], [4, 4]].map(([x, z]) => ({ x, y: 0, z })), gone = onTheWay(way, 0.7);
    assert.deepEqual([gone(1, 0.9, 1), gone(1, 5, 1), gone(1.8, 0.9, 1.5), gone(4.4, 0.9, 4.4)], [true, false, false, true]);
    assert.equal(leaveOut(flocks[0], gone), 1);                                            // the first tree stood on the way
    choose(flocks[0], null, true);
    assert.deepEqual([shown(0, 2), shown(1, 2), flocks[0].shown], [[[9, 9], [2, 2]], [[9, 9], [2, 2]], 2]);
  },
  'who has left the way is no obstacle any more'() {
    const near = () => walker.around(7, 0, 0, 1).people, before = walker.as(0.3).spot({ x: 6, y: 0, z: 0 }, 6.9, 0);
    assert.ok(near() === 1 && Math.hypot(before.x - 6.9, before.z) > 0.2);
    walker.forget(onTheWay([{ x: 6.8, y: 0, z: 0 }], 0.7));
    const after = walker.as(0.3).spot({ x: 6, y: 0, z: 0 }, 6.9, 0);
    assert.ok(near() === 0 && Math.hypot(after.x - 6.9, after.z) < 0.01);
  },
  'a free disc stays, one in the thick of a wall has no room'() {
    assert.deepEqual(pushOut(0, 0, [-1, 0.4, 1, 0.4, 0], 0.3), { x: 0, z: 0 });
    assert.equal(pushOut(0, 0, [-1, 0.2, 1, 0.2, 0, -1, -0.2, 1, -0.2, 0], 0.3), null);
  },
};
for (const [name, check] of Object.entries(checks)) {
  try {
    await check();
  } catch (err) {
    console.error(`${name}: ${err.message}`);
    process.exitCode = 1;
  }
}
