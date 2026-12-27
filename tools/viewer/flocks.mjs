// Which things of a tile the graphics card gets: only those that are in the picture. The parts of one kit piece (its wood, its
// cloth, its glass) stand in the same places and are a flock: one list of all its places, and the wanted ones in front of the
// lists on the card. The page (index.html) says what is wanted.
//
// This file knows no three.js, so that tests/walk_check.mjs can try it: a wrong list puts a thing in the place of another.

// A word that only equal numbers give: two hashes over their bits.
function wordOf(numbers) {
  const bits = new Int32Array(Float32Array.from(numbers).buffer);
  let [a, b] = [17, 23];
  for (const v of bits) {
    a = Math.imul(a ^ v, 16777619);
    b = Math.imul(b + v, 1000003) ^ (b >>> 15);
  }
  return `${bits.length} ${a} ${b}`;
}

// The flocks of a tile's pieces [{ mesh }]. The places alone decide, never the count or the parent: a piece of one material
// hangs beside all the others in the tile.
export function flocksOf(pieces) {
  const flocks = new Map();
  for (const piece of pieces) {
    const { mesh } = piece, all = Float32Array.from(mesh.instanceMatrix.array), key = `${wordOf(all)} ${wordOf(mesh.matrixWorld.elements)}`;
    if (!flocks.has(key)) flocks.set(key, { n: mesh.count, all, members: [], lists: new Set(), wanted: new Int32Array(mesh.count), shown: mesh.count });
    flocks.get(key).members.push(piece);
    flocks.get(key).lists.add(mesh.instanceMatrix);
  }
  for (const flock of flocks.values()) flock.wanted.forEach((_, i) => { flock.wanted[i] = i; });
  return [...flocks.values()];
}

// Take the places for which `gone(x, y, z)` holds out of a flock for good (the page draws the others again). How many went.
export function leaveOut(flock, gone) {
  const { n, all, spots, wanted } = flock;
  let k = 0;
  for (let i = 0; i < n; i++) {
    if (gone(spots[i * 4], spots[i * 4 + 1], spots[i * 4 + 2])) continue;
    all.copyWithin(k * 16, i * 16, i * 16 + 16);
    spots.copyWithin(k * 4, i * 4, i * 4 + 4);
    k++;
  }
  if (k < n) wanted.fill(-1);
  flock.n = k;
  return n - k;
}

// Put the places for which `keeps(x, y, z, reach)` (of `flock.spots`) answers a distance, 0 or more, in front of the lists on
// the card; `whole`: all of them. `flock.shown` is how many; the answer is the distance of the nearest.
export function choose(flock, keeps, whole) {
  const { n, all, spots, wanted, lists } = flock;
  let k = 0, same = true, nearest = Infinity;
  for (let i = 0; i < n; i++) {
    if (!whole) {
      const d = keeps(spots[i * 4], spots[i * 4 + 1], spots[i * 4 + 2], spots[i * 4 + 3]);
      if (d < 0) continue;
      if (d < nearest) nearest = d;
    }
    if (wanted[k] !== i || k >= flock.shown) same = false;
    wanted[k++] = i;
  }
  for (const list of same ? [] : lists) {
    for (let j = 0; j < k; j++) list.array.set(all.subarray(wanted[j] * 16, wanted[j] * 16 + 16), j * 16);
    list.clearUpdateRanges();
    list.addUpdateRange(0, k * 16);
    list.needsUpdate = true;
  }
  flock.shown = k;
  return nearest;
}
