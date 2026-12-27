# Handoff - the project's memory

Read this once when you start on a new machine, or when a task needs background. Everyday
rules are in `CLAUDE.md`, tasks in `docs/ROADMAP.md`, technical rules in `docs/SPEC.md`, cost
advice in `docs/WORKFLOW.md`, ready prompts in `docs/PROMPTS.md`, and how the lead session works
(method, review techniques, Ali's preferences) in `docs/LEAD.md`.

## The owner

- **Ali**, a mechatronics engineer who also does 3D (Blender 5.2 on a Mac), video and stories.
  Not a software developer: answer in plain language (about B2 English), define jargon, keep
  reports short, and walk through screenshots step by step. Speaks English, French and Arabic.
- Never write the em dash character anywhere (code, docs, commits, answers); use "-".
- His weekly token limit matters. Efficiency is a requirement, but never at the cost of quality.

## The goal

- A procedural generator (a program that builds everything from rules) for a huge invented
  Mediterranean / North African country, Tunisia-like but fictional. It serves games, stories,
  films and more. Agents improve the code; the code builds the world for free.
- Why procedural and not hand-made or AI images: the same seed always gives the same world
  (stories stay consistent), size is only computer time, sessions stay small and cheap, and
  standard glTF files open in Blender, Godot, Unity and Unreal.
- Castles, steampunk or vertical cities are styles on top of the same plan layer (tasks F1-F4),
  not a different project.
- End point: golden-hour streets with textured walls, rich street life, and houses with real
  interiors when a scene needs them (tasks H1-H4).
- Audience: worldwide, but authentically North African. Names must sound Maghrebi (Arabic and
  Berber). Ali saw early names that sounded Hebrew and asked to fix them: `citygen/names.py`
  filters spellings and a test guards it. Arabic script comes with task D5.
- Team: Ali plus Claude. Everything is built so a small team could scale it later (style packs,
  kits, small roadmap tasks).
- **Tounes Rush** is Ali's three.js runner game (claude.ai artifact "Tounes Rush AAA V5.2").
  Its 3D pieces live in `kits/tounes/`, so both projects share one look. Task C6 will export
  run routes from generated cities for the game.

## Where things stand (October 2026)

- Done: v0.1 (country, cities, maps, data, 3D tiles, viewer, Blender scripts), **A0** (Tounes
  kit, street dressing, households and souk trades, night mode, "click a house: who lives there")
  **Q2** (family names that sound Tunisian), **Q1** (rounded, shaded leafy trees), **Q3**
  (bougainvillea curtains instead of lollipops), **P8** (golden hour as the viewer's default, with
  a Noon / Golden hour / Night menu) and **Q4** (Blender 5 beauty renders get the same depth haze
  and warm grade as 3.6 and 4.x, through the compositor node group).
- Since 21 October 2026 the work runs on Ali's Mac through the playbook `docs/PROMPTS.md`: 100
  numbered prompts (`Do prompt N.`), each with its model and effort, one session each; nine Opus
  checkpoints review the work as it goes; every session adds an entry to `docs/WORKLOG.md`.
  After prompt 100, Ali brings the work back to his lead session for a full review.
- From prompt 7, a trial runs the build prompts with DeepSeek V4.1 Flash in OpenCode (free; it
  reads `CLAUDE.md` because there is no `AGENTS.md`). Claude keeps the checkpoints, the big
  designs and the phone page (list in `docs/PROMPTS.md`). Checkpoint 16 judged the trial
  (prompts 7-15): good code and honest reports, but it let speed slip and its tests did not
  look at the drawn result; recommendation: continue with it, checkpoints catch the rest. The
  git tag `before-deepseek` stays as the backup point. DeepSeek usage ended after prompt 19
  (23 October 2026): from prompt 20 the lead session (Opus) runs each prompt with an Opus helper,
  reviews its diff, tests, fingerprint and pictures, fixes, then commits one commit per prompt.
- On 24-25 October Ali ran a model duel: the same free prompt ("improve the weakest asset") for Sonnet 5.5
  high, Opus 5.5 high and Opus 5.5 max, each in its own worktree. All three chose the cemetery cypress.
  Opus high's (best look and value, 8.2 of 10) is merged; Opus max (8.0) did the most careful work at
  about 1.9x the cost and 2.6x the time; Sonnet high (7.5) cost half. Helpers stay on Opus at the
  playbook's effort, max only for hard or risky work. Details: the 25 October entry of `docs/WORKLOG.md`;
  the worktrees stay in `.claude/worktrees/` (Ali: keep them).
- CP4 (prompt 43, 25 October) reviewed prompts 28-42: six fixes (seaside cafe awnings shared a decision
  draw, the station's level core unguarded against the port and edge bands, no cathedral or theatre on
  shallow boulevard blocks (seed 7), dead people defaults, numbers moved to the style, two loosened tests),
  and a byte-identical speed round (full capital CPU about -20%). Reference: `fp-cp4`.
- On 25 October Ali asked for two tracks after prompt 100, written as prompts 101-120 in
  `docs/prompts/10-life-and-polish.md` (prompts 95-97 stay): **K**, every asset polished one by one
  "at least like Léo" (his Blender character), Blender for organic things through prompt 38's export
  (which has carried no city asset yet: the kit has 185 code-made pieces and 58 from the Tounes kit);
  **L**, a city with life: residents with weekly schedules walking the street graph, a clock in the
  viewer, rhythms, traffic, following one person's day, then Godot.
- Prompts 1-5 (tools and fast builds) are done and checked by checkpoint 1 (CP1, 22 October
  2026): fingerprint, before/after pictures, parallel and resumable builds all work as
  documented. Reference for checkpoint 16: `output/checks/fp-cp1.json` (quick build) and the
  pictures `output/checks/cp1-street.png`, `cp1-aerial.png`.
- Prompts 6-15 are done: bougainvillea, golden hour, ambient occlusion, Blender 5 haze, A4a and
  A4b (graded ground, and every prop, door, tree and camera on its surface), A3 (raised
  sidewalks, curbs and the boulevard promenade), S1 (street surfaces and painted markings) and
  A1 (roof parapets and stair rooms). Checkpoint 2 (CP2, 23 October 2026) reviewed them, fixed
  sidewalk corners and paint lines that sank under the asphalt, and won back the build time the
  trial had lost. Reference for checkpoint 27: `output/checks/fp-cp2.json` and
  `output/checks/cp2-street.png`, `cp2-souk.png`.
- Prompts 17-26 are done (facades and street life): textures on walls, roofs and ground, a door
  and windows for every home (20.1), impasses to every landlocked house (20.2), lit windows by
  household, colonial arcades and iron balconies, building massing (cut corners, domes, set-back
  floors, stepped slabs, L villas), greenery (avenue trees, villa gardens, courtyard citrus),
  parked cars and taxis, benches, kiosks and fountains. Checkpoint 3 (CP3, 24 October 2026): an
  independent reviewer and the lead found and fixed paint rows outside parking districts,
  arcade zones at cut corners, lamps inside wider streets, a float in the lit-flat stream key and
  an unbounded cache; a speed round made tiles 26% faster and tests 31 s -> 20 s with
  byte-identical output. Reference for checkpoint 43: `output/checks/fp-cp3.json` and
  `output/checks/cp3-street.png`, `cp3-souk.png`.
- Prompts 28-41 are done (people, landmarks, port, performance): 26 people figures and crowds,
  the kasbah, covered souks, cathedral and theatre, the station with its tracks, quays with a
  breakwater and lighthouse, boats and cranes, the corniche promenade, seaside cafes, the
  Blender kit export, lighter tiles (quantized, -45%), lod1 tiles and the viewer's level of
  detail (whole capital shown in 0.8 s from the air). CP4 (prompt 43) reviewed them on 25 October
  (above); prompt 42 refreshed the phone page on 25 October. Prompts 44-50 (interiors) followed up to
  31 October. Where the work stands now and what is next: always the "Resume here" entry at the top
  of `docs/WORKLOG.md`.
- Seed 42 makes the country **Bodjantouna** with the capital **Goumosbane**.
  `python -m citygen build --quick` writes it to `output/bodjantouna-42/` in about 10 seconds on
  Ali's Mac (20 seconds in the cloud).
- All work is on the git branch `claude/procedural-city-generator-xop72h`. Keep working on it and
  push at the end of every task (GitHub is the backup).
- 3D page for the phone (made from the quick build):
  https://claude.ai/artifact/HMtdFZUV9sGmyPn4q8mKsq . Rebuild it with `tools/make_artifact.py`
  after a big visual step, then publish the folder to that same link from a Claude session.
  It shows the city of 25 October (prompt 42): golden hour, textures, people, the kasbah and the
  cemetery cypresses; it opens in the carpet souk, with the build's 7 views and 3 spots of its own.

## Decisions and lessons (do not relearn them)

- **A finer model goes in the box of the plain one** (`mesh/models.py`, 22 December). `make_kit` swaps the parts of an existing piece before the lit twins are made; the piece's bounds, category and anchor stay, so no car, cafe, window or person moves (`tests/test_models.py` checks the box, the budget and the night glass). Numbers in `[dressing.models.<module>]`, one table per module.
- **One green per leaf clump.** Soft normals do not hide facets when neighbouring faces have different materials: a clump with dark, middle and light faces looks like a cut crystal. Shade by clump, as `trees.py` and `leafy_trees.py` do.
- **A seat needs a surface under its middle.** The people test looks for a level face at seat height exactly under each sitter: a slatted bench must have a slat at y 0, not a gap.
- **Interiors see the back of a facade piece.** `seen_from_inside` keeps faces turned to the room more than `BEHIND` (3 cm) out from the wall: a closed shutter needs a back board that covers the opening.
- **Applied details belong on the finished wall.** `Dresser.building` decides the openings.
  `finished_building` fits the trim after the ground grilles and light panes are known. At quick
  house 775 the bell would otherwise compete with a grille. Scan the finished placements for
  collisions as well as checking that the underlying openings stay put.
- **Changing a prop can remove a window.** The 0.94 m geranium blocked a grille on quick building 981.
  Keeping its crown below 0.66 m restored it. Compare every placement from `build_tile` with the
  style's `dressing.entry` table present and absent. A kit fingerprint alone misses this.
- **Blender on this Mac (12 December)** is named `Blender 5.2.0.app`. If the usual command cannot
  find it, use the existing `--blender "/Applications/Blender 5.2.0.app/Contents/MacOS/Blender"`
  argument to `tools/make_blend.py` outside the sandbox.

- **Two streets can each lie on the other.** `parking.lying_on` is true both ways when their lines run inside each other's surface (a grid street along an arterial): a rule that spares "a street lying on k" must still let the wider one win (`Parking._crossing_streets`, `lamp_spot`), or both dress one curb: 21 pairs of cars stood in each other in the full capital. Ask it of every per-street dressing (rows of trees, benches, terraces).
- **Scan what stands, from the placements** (`lead_things.py`, 3 minutes for the capital's 168 tiles): each thing against the buildings' footprints, the sea, the walks and the boxes of the others (`openings.piece_boxes`). A lamp's box holds its arm, a parasol's its canopy: people under them are no fault.
- **An instanced piece's transform in a tile file is not its origin.** A kit piece is stored around the centre of its box: `TRANSLATION` is that centre, `SCALE` its half-size (a street lamp reads 2.15 m over the street with scale 2.15, a tree at half its height). To check where pieces stand, take the placements of `mesh.tile.build_tile`, never the file's numbers.
- **Row trees keep out of mouths** (`streets._Mouths`, 16 November). `street_trees` deals a height for every spot and leaves the spot empty when it is off every walk and inside the ribbon of a street that meets the row's own at more than `tree_mouth_angle`, or `tree_mouth_deep` m inside one at any angle (a street forking off); a street lying along the row's own (a ring road on the corniche) is no mouth. Removing a tree at the plan moves every later tree's index: its kit variant and turn are dealt again, so most tiles change by bytes while nothing moves.
- **Deal again from a stream of the thing's own.** A marabout dealt onto a cypress keeps its two draws on the `green` stream and takes a new spot from `rng("green", "marabout", block, n)`: no other cemetery, park or tree moves. Where no spot is free it is left out; the buildings after it (kasbah, landmarks, station) then move by one index in that town only.
- **A whole-code checker and a whole-country scan cost machine time, not tokens** (`docs/wip/codecheck-2026-11-16.tar.gz`). Two traps of the checker: Python's `symtable` takes a function named `top` for the module, and a value used only inside a comprehension is not unused. A plan scan must know the designed overlaps (tower on wall, minaret on court or hall) and that a street's `width` holds its sidewalks.
- **A cell with a balcony door on any floor is closed to a bath on all floors** (`spine.dry`): floors of a stack share cells. A bath reached a door by four ways (the choice of cell, `leftovers`, `give`, `unwrap`): any new code that grows a wet room asks `dry`. The stack's doors must not steer the salon or kitchen: that took windows from chambres.
- **A rule shows the fault it was hiding.** Colonial flats with no sdb rose 18 to 30 once a bath could not stand behind a door: those flats had no other place. The answer is in the planner, not in the rule.
- **A brief's number can be stale:** `pytest --runxfail` read 69 of 1,952, not 49 of 2,142: read the test on the code of today before aiming at a bar.
- **A value read once for a whole deck is wrong on a long one.** A deck can cross two arms of a river with land between them at another height: keep a level per wet stretch.
- **A shear in stations gives a true skew bridge.** Map (s, d) to (s + k d, d): faces stay in the plane of the parapet, only stations move, and heights must be read at the moved stations. Each end of a run shifts by its own edge: a ramp wall shifted at the wrong end left holes on 36 of 45 bridges, and no picture from one bank showed it. Test a symmetric rule on both edges, both ends and both signs.
- **What a tile holds depends on which tiles a build has, so reuse must know it.** A bridge whose tile a box leaves out goes to the nearest built one; the tile entry records such guests, or a second box in the same folder draws it twice. A full build keeps every key.
- **Stations nearly equal give a zero gradient.** 37.0 and 37.000000000001336 left a vertex not offset: a 5 m concrete spike. Drop near-equal stations before any `np.gradient`.
- **A ray through every ribbon finds what looking does not.** 116 holes under a fork went to 0 by that test; a soffit cut along one diagonal cannot follow an edge that enters and leaves.
- **Compare tiles against a whole `git archive HEAD`, not `citygen` alone:** without `kits/` every kit piece changes name. "Same, gone, new" by mesh and position proves that streams held. `shapely.segmentize` can return a MultiPolygon for a sliver.
- **A bridge is a street nobody plans around.** Decks are appended after every planning step, so no step sees them and buildings, households, souks and props stay byte-identical; what must know (walks, trees, paint) is told in one line each. A street added any earlier would reach every step that reads the street list.
- **One rule for a viaduct and a low bridge: the least concave majorant of what the deck must clear.** Banks higher than the river needs give a straight line, low banks a ramp and a level top, with no case for either.
- **A negative station wraps round.** `line_interpolate_point` reads a negative distance from the far end: a stone cap at s = -0.05 became a 50 m bar 2 m over the deck of all 31 road arches, and 283 tests passed. Clip every station; look at what a mesh really holds, not at what it should.
- **Roads share corridors.** Two roads on one line each built a bridge, stone parapets inside a concrete deck. Print the pairs before deciding a rule: riders, forks and twins asked for three answers. One structure per crossing, on the widest road, derived from the raw per-road lists, so the order tiles are built in cannot matter. Search by deck plus half a width: a parallel road's deck overlaps though its line does not touch.
- **A flat ribbon has only edges.** Compare what is drawn, mesh on mesh, not the height function: a ford's end met its road at the center and stood 0.31 m proud at an edge.
- **Thinned stations answer "where does the slope end", not "where does a clearance end".** On a straight ramp no station falls where the air runs out: read clearances a meter apart, then thin. A station rounded to 1 mm can land on the wrong side of the value it came from.
- **Read the cross-section before blaming a slope.** A ford stood 1.2 m over its bed because a level slab sat on the high edge of an aslant bank, not because of its ramps: it leans with the land now.
- **An arch needs a rise.** 20 m on a rise of 1.5 m is a flat lid: split by `arch_flat`, never under `arch_least`.
- **A crossing is where a plan was cut, not where a city needs a bridge.** The capital had one for 1.7 km of river: count bridges per kilometer of river, not per crossing.
- **Old cameras and town names go stale when a world changes.** Check that a camera still holds what it says. Heights are absolute: a town at 47 m needs its camera over 47.
- **Carve off the nearest point, never along the line.** A min over all segments of `water + section(distance)` lets a river's own lower reach cut under its banks upstream wherever it falls
  faster than its valley floor rises: banks 40 cm under the water on a 2% reach. Measure the section off the nearest point, numbers soft over about 6 m, so a junction and a meander's neck stay continuous.
- **A rule for the end of a line must know where the end is.** "Comes down to the water at 4% at the steepest", as a line from the mouth, dug every mountain river to that line: trenches of 360 m. The
  gate "ground minus water" showed it in one number. Fade only what still hangs at the mouth.
- **A sample beside a river can land in a lake.** The lowest ground of center and banks took the lake's floor for a bank and held a river 11 m low for kilometers. Cap the drop, and pin an outlet before the running minimum.
- **Never feed a blend a value that jumps.** The height over the nearest segment's water jumps where the nearest segment changes: a 32 cm step in the ground. A blend reads distances, which are continuous.
- **Corner cutting on a long straight moves a road hundreds of meters.** A quarter of a 3 km segment: a road 214 m off a lake ended 460 m inside it. Segmentize first, only for the road that needs it, so no other road moves.
- **Deal first, cut after.** The kinds and names of the neighborhoods are dealt as if no river ran there; a district keeps its id on its largest piece and pieces across the river come last.
  The river then changes its banks, not the city's character.
- **A height field cannot hold what is narrower than its cell.** A 3.5 m stream on an 8 m mesh: draw the cells it crosses on a 2 m grid, with points on their outer edge kept on the coarse edge (no
  crack), each cell split along its flatter diagonal (or a bank saws), one material with colors per point (or every material edge is a stair of cells).
- **Draw flat water cell by cell and let the ground hide it.** The shore is then where the land really meets the level, not the 150 m ring; a closed rim keeps the drawn edge under the ground.
- **A test that saw one building proves nothing.** The slab lit rule passed for months on one slab; 16 of 60 break it on main.
- **One city's rate is one deal, not a rate.** The quick capital's dars passed 165 of 166 on main and looked like a bar; over six other worlds main passes 96.7% and the merged code 96.4%. When a change re-deals a city (here a national road
  500 m longer inside the capital moved the gates, then every lot), compare rates over several worlds before calling a fall a regression.
- **Grep every test of a rule before saying how the tests deal with it.** Three tests held the street graph bar; one was changed, and the slow suite showed the other two.
- **A line judged by its midpoint must first be split where its meaning changes.** A district's edge runs along a river's bank and on along the city limit: as one piece, its midpoint decided for both, so banks lost their quay and arterials ran along the limit (1287 m on one capital). Every number that the helper's gates read stayed fine; a far bank with no street shows in no count of streets.
- **A shape that stops at a width makes a step.** A levee ended where it reached the ground at the bank, but the land beside it kept falling: 4.47 m in 4 cm. Fade the outer part of anything raised over the land.
- **A mask that decides how a shared edge is drawn must be a pure function of position, on the padded grid.** A tile knew its own cells drawn apart but not its neighbor's: a 28 cm slit.
- A rule test sees what its rule says: a balcony "stood in front of its window" by distance for 40 prompts. Ask who uses the
  thing. Count what stands behind each piece over a whole city (`tools/balcony_survey.py`).
- Pieces placed last can still change what is placed first without a draw: rename the placement in place.
- One-sided walls and wall pieces: what floats from behind is cured in the viewer's vertex shader, by the instance's front,
  not by cutting the pieces, which the interiors see from the room.
- A window is measured against the rooms: class dark rooms by the wall they touch before adding any. It showed gables
  (slab) and party walls (colonial, none possible) at once.
- `solid()` snaps to the grid; `polygonal()` leaves a polygon as it is: use it to guard an overlay without moving a plan.
- **Names and identity follow the place** (names-60): `Settlement.id` is only the rank in the list. Every stream about a place reads
  `Settlement.key` (capital 0, else grid cell + 1). A town's or village's place, every place's size, name and lore come from
  its own streams, so a refused place moves only its neighbours. A pin keys on the generated name, which stays with the place.
- **A world change reaches the capital through its roads:** `plan_city` reads where roads cross its boundary, and a shifted crossing
  deals the quick capital's houses anew. Moving a town is never a local change. To prove a cause: plan with the old roads.
- **Tests pick places by what they are, plan bars are rates.** `context.villa_town`, never a settlement number, a house number
  or a town's name; a list of failing houses goes stale with the next plan change. The survey gives the failing numbers of the day.
- **The old bars were won house by house:** a fresh deal of the same capital gives the honest rate. Tests that demand every
  house of a sample overfit to one plan.
- **River beds and hollows (prompt 59).** The terrain can only be cut (`min(terrain, bed + bank)`, prompt 60), so a bed must
  stay under the ground on the whole network: the filled height flies over hollows, and a running minimum per river leaves
  tributaries under their main bed. The running minimum down the network, tributaries first, is the highest bed that never
  rises, never floats and takes every tributary in. But a bed cannot leave a big hollow without a deep trench, so that rule
  only works if every hollow over the two thresholds holds a lake: wet ones up to their spill, and each pocket of a closed
  basin as a basin of its own. Doing both took the worst cut from 59 m to 10 m and 36 km of deep river to none (seed 42).
- **Water does not climb.** Two rules that sounded fine broke this: "a hollow too big for its water drains" and "a pocket
  drains into the lake of its basin". Ask of each hollow where its water goes; a small pit is the only one that may just
  be crossed.
- **A lake needs water that reaches it.** 49 of 87 salt lakes had no river: a look fault (speckle) with a logic cause. Keep
  a dry hollow closed, but show salt only where a river ends. Removing them moves no river, and fewer towns have to move.
- **A lake's size is a look as much as a number.** Pockets keep most of a big basin's water, so a strict balance shrinks
  every chott to a small patch. The first lake keeps its whole basin's inflow on purpose: read it as the basin's floor.
- **Connected cells, one ring.** A shore is drawn per 4-connected piece: water labelled with 8 connections can hold a
  piece no ring shows, and a river then ends or starts where no shore is drawn.
- **Contours need real neighbors.** A box that stops at the mask gives the contour nothing to interpolate at its
  extreme rows: keep one cell of real ground around it.
- **Test a street graph against something else than `Ground.surface`.** Compared with `ground.height` plus the street's
  lift it showed 94 of 595 nodes on bare ground: snapping can put a street's end a few cm past its flat ribbon end.
- **Run graph checks on every settlement.** The quick capital was one part while 8 villages were under the bar.
  A street ending on another's surface is a junction even if center lines never meet; snap rounding only nodes a point
  whose pixel the other line crosses, so give both lines the meeting point as a vertex.
- **One stream per choice for text (prompt 81).** A shared stream drawn in toml order means a new template rewrites
  every later sentence of that district. Adding a list must change nothing.
- **Prove a test can fail.** Remove each rule once and watch its test go red. In this round the pocket test still
  passed with its rule removed (its scene no longer tripped the old rule) and nothing noticed a shore half a cell off.
- **Read the test result before you commit.** A chained command pushed a failing test here; check, then commit.
- **A decision draw and the thing it decides need two streams** (CP4): the seaside cafe tested
  `rng("terrace", "cafe", k).random() < 0.5`, then built the cafe from a fresh copy of that stream, so
  its first pick (the awning) reused the known-small number: never a yellow or cream awning. Decide on
  one path, build on a child path (`rng(..., k, "front")`).
- **Later ground passes undo earlier leveling** (CP4): `Ground` applies the port grading and the city
  limit's edge blend after the station's level core, so a site search must keep the core out of both
  bands (`station._Env._level_inside`). Read the order in `Ground._graded`/`_height` before trusting a
  "level" area.
- **Probe a failing site search with a tracer, not guesses** (CP4): a `sys.settrace` hook counting which
  `return None` line rejected each candidate showed seed 1234's station fails on slope (every site 7-9 m
  of fall > `max_drop` 6) and seed 7's landmarks on block depth (27 m strips, not the lot count).

- **Measure the full capital, not only the quick build** (CP2). Prompts 11-15 each stayed under
  their own budget on the quick build, yet together they doubled `build --area capital
  --workers 8` (27 s to 55 s) and the planner (9 s to 17.5 s). The causes were all "every item
  against every item" loops: crossings buffered every street for every main street, carriageways
  scanned every walk per street, sidewalk bands were clipped against one city-wide union, and
  `Ground.height` sampled the noise terrain at every point even where the edge blend gives it
  weight 0. Use an STRtree or a dict instead, and time the capital after any planner or
  tile change.
- **Speed without changing a byte** (CP3): per-call overhead, not maths, dominated tiles (a 1-point
  `Ground.height` cost 47 us, a 1-point terrain 726 us: 23 Perlin calls; `np.allclose` 15 us). Safe:
  plain-float or stacked versions of elementwise formulas in the same order (`Ground._height_one`,
  `noise._Octaves`), one ground query per tile for many pieces, reusing a result already made from the
  same stream (`Dresser.keep_roof`), replaying `Generator.choice` exactly (`rng.weighted`). Each change
  was checked against the old path on 30,000 points before the fingerprints. Plan pickles differ run to
  run (`stats["seconds"]`): compare plans attribute by attribute, never by one pickle hash.
- **Speed, round two** (CP4): the profile was flat (no function over 8% of tile time), so the wins were
  whole-list work repeated per call and per-process set-up. Look for: a list rebuilt from every street
  or walk inside a per-street method (`Parking.inside`, `Squares.islands`), a shape test run for
  every placement without a cheap bounding-box reject first (`station.keep_off`), one ground query per
  building instead of one per tile (`tile.ring_heights`), and work each tile worker repeats that the
  parent already did (texture images, handed over in the world pickle). cProfile inflates
  many-call functions (a 12 us `rng.stream` shows as 48 us): confirm with a timed run. Check bytes
  on the 24-tile bench (export the heaviest full-capital tiles in one process and compare each .glb
  with `output/full`) before the two fingerprints; the machine's load (other sessions) moved wall
  times by 30%, so compare CPU (`/usr/bin/time` user) too. The quick build now uses 3 tile processes
  (`[build] tiles_per_worker = 3`): its 9 tiles run beside the maps, wall time down, CPU a little up.
- **Test the drawn triangles, not the function against itself** (CP2). The prompt 13 test
  compared `Ground.surface` with the same formula, so it passed while 14% of sidewalk corners
  missed their street (they lie exactly on its outline) and long sidewalk and paint triangles
  (up to 150 m) cut under the ribbon or floated up to 1.8 m. `walk_top` takes the lift of
  streets within `walk_reach`; walks and paint are drawn with points every `walk_step` and
  `paint_step`; `test_drawn_sidewalks_and_paint_stay_above_the_ribbon` checks the triangles.

- **Roof layout** (prompt 15, `city/roofs.py`, `[roofs]`): `roof_layout` is the only place that
  decides a flat roof's parapet band, deck, stair room and door. It runs on
  `roof_stream(seed, city id, k)`, so the tile mesher and `Dresser._roof` get the same answer
  without sharing state. A parapet reuses the building wall as its outer face (free) and adds a
  sloped coping from the outer top down to the inset deck: 2 triangles per edge. Do not build a
  solid band or a flat cap with an inner wall: on the dense old-town tile (tile 13_23, 856
  buildings) the solid band was +51% and a flat cap about +41%, over the +25% budget; the coping
  version is +20.6%. `_coping` needs open rings: strip the closing point before rolling the
  inner ring, or the roll puts the duplicate in the middle and `add_loft` drops every quad (that
  bug made the first parapets invisible).
- **Textures** (prompt 17, `mesh/gltf.py`, `mesh/textures.py`): a palette `texture` +
  `texture_size` becomes a `baseColorTexture`; UVs stay meters and `KHR_texture_transform`
  scales by `1/size`. The sampler is REPEAT with mipmaps (10497 / 9987). Shared images are
  written once by the parent before any worker starts; every tile entry lists the images it uses
  in `files`, so the resume check waits for them. Embedded images are bufferViews without a
  `target` (an image is not an accessor). The fingerprint hashes GLB bytes, so keep new
  top-level JSON keys in their old insertion position (`extensionsUsed` before `meshes`):
  appending one makes every tile "content differs" although the scene is identical. The viewer
  material cache keys on the texture URL and repeat; the phone page stores each image once as
  base64 JSON and maps `textures/<name>` to a blob URL, loaded as `<img>` (prompt 42).
- **Plinths and wall UVs** (prompt 19, `mesh/builder.py`): `v = -(z - z_ref)` with `z_ref` the
  highest ground under the building, so a street sees one continuous course. Splitting a wall at
  `z_ref + height` doubles its vertices; on the dense medina tile that was +14% tile bytes. Apply
  the plinth only to exterior segments within half the street width plus that street's sidewalk
  plus 0.6 m of the wall midpoint (party walls are invisible): +3.5% on the same tile. Compute the
  mask on the *oriented* ring, because `extrude` orients the polygon. Keep the old
  `s1 = cumsum(length); s0 = s1 - length` arithmetic when no mask is given: computing `s0` from a
  cumulative array instead changed two UV bits in every kit piece that uses `extrude`, and the
  fingerprint flagged 47 kit parts as changed.
- **Hip-roof UVs** (prompt 19): planar meter UVs (u along the eave, v up the slope) need the
  slope of *that* face. Long faces use `hypot(W/2, height)`; end faces use
  `hypot((L - W)/2, height)`. Reusing the long slope stretched the end triangles by 22% on a
  10 x 6 m roof; the area test caught it. `np.cross` refuses 2D vectors in this NumPy, so test
  UV area with the determinant `e1x*e2y - e1y*e2x`. A square roof has no ridge: drop triangles
  whose 3D cross product is zero, or the degenerate end quads write NaNs.
- **Texture strength** (prompt 19): plaster at grain 0.45 / mottle 0.5 read flat at street
  level; 0.7 / 0.7 with stain 0.5 is visible but still neutral. The viewer sets anisotropy
  `min(8, max)` on a computer and 2 in the phone/Fast path, with the sampler's mipmaps.
- **Ground textures** (prompt 20, `mesh/tile.py`, `[ground_tint]`): from 150 m up, a ground
  texture's mid-size blotches (mottle, stain) tile into an obvious grid; fine detail averages
  out. Keep ground mottle/stain low (earth 0.2/0.15) and let the `COLOR_0` tint, a pure function
  of world x, y, carry the large variation. Tint values stay at or below 1 (glTF multiplies
  color x texture x COLOR_0), so the textured ground darkens: `urban_ground` was lifted to
  `#D6C7A4` to keep its old tone. A sidewalk piece wraps block corners (it fills about 10% of its
  rotated bounding box), so a per-piece direction was wrong for half of them: the slab direction
  is per triangle, from the nearest street. Ribbon u starts at the street's own distance
  (`line.project`), or the pattern jumps at every tile edge. `MeshBuilder.add` takes optional
  `col`; a part mixing pieces with and without it fills the rest with white. In Blender the glTF
  importer links a textured Base Color (texture x factor x vertex color), so the socket's value is
  default grey: `blender_beauty.py` reads palette colors from `baseColorFactor` in the tiles
  (this also fixes the walls, grey in the beauty look since prompt 19). The COLOR_0 adds about
  17 KB per tile (+9.5% on terrain-only tiles, near the +10% budget). Time the capital against a
  fresh HEAD build in the same minutes: this Mac varied 32 to 37 s for the same code.
- **Parallel tiles** (`TilePool` in `citygen/build.py`): spawn processes start while the parent
  plans and wait for one pickle file (world + plans); each builds its own `TileContext`. Use
  `multiprocessing.Pool`, not `ProcessPoolExecutor`: the Claude sandbox forbids the
  `os.sysconf` call the executor makes. Capital on the M1: 71 s -> 25 s (2.8x); the 9 s of
  planning is now the biggest serial part. The parent's file writing runs while workers load.
  Slow tests: `python -m pytest -q -m slow` (default run skips them, see `pytest.ini`).
- **Blender in the sandbox**: Blender 5.2 crashes in its first second inside any macOS sandbox
  (Claude's or Codex's): it reads the GPU name, gets nothing, and `MTLBackend::metal_is_supported`
  crashes; macOS then shows Ali "Blender quit unexpectedly". All 12 crash reports up to
  2026-10-23 were agents, never Ali. `tools/make_blend.py` now asks macOS (`sandbox_check` via
  ctypes, not an environment variable, which stays set in excluded commands) and stops before
  starting Blender. Checked: sandboxed run stops, the exact excluded command still saves the
  .blend, Ali's own terminal sees no sandbox. Direct `blender ...` calls are not guarded: never use them.
- **Blender kit export** (prompt 38, `tools/blender_kit_export.py`): the second sanctioned way to start
  Blender (it imports `sandboxed()` from `make_blend.py`). One file runs on both sides: in Blender
  (`--inside`, bpy only, no citygen imports) it bakes and exports, printing `blender_kit_export: <kind>
  <json>` lines; outside it writes the manifest and checks each .glb with `read_parts`. Lessons: in
  Blender 5.2 `mesh.materials.clear()` drops the faces' material indices (assign slots in place);
  filter glTF exporter options by `op.get_rna_type().properties` so a renamed option never breaks
  it; no UVs or vertex colors (`read_parts` cannot read Blender's normalized uint16 colors). The
  fixture `tests/data/blender_kit/` re-exports byte for byte the same.
- **Resumable builds** (`citygen/buildkey.py`, `build.py`): `build_key` = SHA-256 of settings (minus
  `output`, `workers`, `area`), the parsed style without `[interiors]` (`NOT_BUILD_STYLE`, since prompt 45;
  before, the style file's bytes), kit manifests and .glb files, every `citygen/**/*.py` but
  `citygen/interior/` (`NOT_BUILD_CODE`) and the sorted planned settlement ids, plus the Python and library
  versions; stored in `summary.json` (with the merged `settings` since prompt 45) and `tiles/index.json`. Plans
  are pickled to `cache/<slug>-<key12>.pkl` right after planning (before tile export can touch
  them); reload resets `plan.settlement` to the world's own object. Tiles are written as
  `.glb.part` then renamed; each finished tile also leaves a note `cache/tiles-<key12>/tile_i_j.json`
  (written by the worker), so Ctrl+C loses only the tiles in flight. A tile is reused when all
  files its entry lists exist (`tile_files`: add texture and lod files to the entry as `files`)
  and the .glb size matches. Maps and data files are skipped when `summary.json` has the same key;
  `summary.json` is deleted before they are written again and written last, so a build stopped
  while writing maps (even with `--force`) never leaves a cut-short map counted as done (CP1 fix).
  Any code edit changes the key, so the first build after an edit is always full. In a test that
  fakes `plan_city`, set `plan.settlement` yourself or the index loses its `views`.
- **Fingerprint** (`tools/fingerprint.py`): hash kit arrays only after skipping `None` ones
  (`tobytes()` of a None array hashes a memory address and differs every run).
  It skips `*.blend` files in the build folder: Ali saves them in Blender, so they always
  "changed" (CP1 fix).
- **Randomness** only from `citygen.rng.stream(seed, *purpose)`, one purpose path per feature, so
  adding a feature never changes the rest of the world.
- **Graded city ground** (prompt 11, `city/ground.py`, `[ground]` in defaults): inside a city the
  terrain height is a blurred (60 m disc), gently terraced copy of the natural terrain; outside
  it is the natural terrain; the two blend over 40 m at the city limit. The blur is an exact disc
  mean of heights sampled once per 8 m world-aligned lattice cell, cached lazily per process and
  interpolated bilinearly, so every tile agrees exactly on shared edges. Do not go back to 17
  samples per cell: that costs about +40% per tile (budget +30%); this way it is +16%. Only
  blocks up to 6000 m2 outside park/cemetery/industrial/port are terraced (0.4 m at most, faded
  over 18 m); bigger blocks would make cliffs. Tiles changed because the whole city ground shifts
  by up to 0.75 m. `TileContext.height` is `Ground.height`; `Ground.surface` adds the street
  ribbon lift (`STREET_LIFT`, highest where streets overlap) and is now the one height reader for
  dressing, gates, street trees, cameras and the index focus. Doors, shop fronts and awnings use
  the surface 0.5 m in front of the wall, because buildings stand 0.15 m back from the street
  edge: sampling at the wall would leave the threshold one lift below the pavement. Walls and
  wall-mounted pieces stay on `Ground.height`.
- **Street surfaces and paint** (prompt 14, `city/paint.py`, `[streets]` and `[streets.surface]`):
  a street ribbon takes its material from its kind; a street whose representative point is in a
  village district gets `earth`. Paint is a list of flat polygons in `plan.paint`, not ribbons:
  a marking is clipped once to the carriageway (`street buffer - sidewalk polygons - the
  promenade strip`), so the test can prove every piece lies inside it. Edge lines use the widest
  sidewalk on each side, not the designed width, because walks narrow at tight streets. A zebra
  bar runs along the street (3 m long, 0.55 m wide) and repeats across the carriageway, so a
  boulevard gets one set on each side of the promenade; crossings sit just outside the interval
  where the other street's ribbon covers the center line. Lift paint 0.03 m above the ribbon
  (0.01 m flickers in aerial views). `plan.json` does not list paint or surfaces, so the
  fingerprint stays on `tiles/*`.
- **Raised walks** (prompt 13, `city/walks.py`, `[streets]`): a sidewalk is `block.buffer(width)
  - block` clipped to the streets' side strips; the side strips leave 5.5 m of asphalt, so a 9 m
  street gets 1.75 m walks and a 12 m street keeps the 3.2 m design width. `CityPlan.walks` stores
  every piece with its street, side and actual width for prompt 14's carriageway lines and later
  arcades, hedges and parked cars. `Ground.surface` adds `curb_height` on a walk, so doors, trees
  and lamps stand on it; doors show a plinth because the building base is not raised. Do not tile-
  clip the polygons: each piece is drawn by the tile holding its centroid, and clipping would add
  a visible cut face at every tile edge. The curb is a vertical skirt from the walk top down to
  the ground, with outward winding (the first version had it reversed and the curb was invisible).
  The boulevard promenade is 8 m wide in 64 m pieces under the middle tree row; keep the piece
  short so a tile's mesh stays local.
- **Family names** mix real lists with made-up nisba names built from Arabic roots and patterns
  (Hamdi = 1a23i from H-M-D), with sound rules and a rude-word blocklist, because random syllables
  sounded Japanese or Italian. D5 can map roots and patterns to Arabic script.
- **Street dressing** (`city/dressing.py`) is built tile by tile from kit pieces and never stored
  in the plan. Which piece plays each part is data: `[dressing.roles]` in `styles/maghreb.toml`.
  Kit pieces are named `<kit>/<piece>`; anchors are explained in `mesh/props.py` and SPEC 6b.
- **Instancing** (`EXT_mesh_gpu_instancing`): one model drawn many times keeps tiles small.
  Blender 3.6 does not read it, Blender 4 and 5 do; `tools/blender_import.py` handles both.
- **Thin cloth and canvas** need real faces on both sides (`add_sheet` in `mesh/builder.py`):
  a double-sided material alone showed black undersides.
- **Vertex colors** are written as 8-bit RGBA (a quarter of the size of floats).
- **Night mode** in the viewer: materials with an `emissive` color glow; lit window glass
  (`glass_lit`, chosen per flat by the household, prompt 21) lights up and `glass_dark` stays dark;
  kit windows light through their `*_pane_lit` pieces, shown at night only; the nearest lamps get
  real lights.
- **Golden hour in the viewer** (prompt 8): the light menu is `PRESETS` in `tools/viewer/index.html`.
  Noon copies the old values exactly (0 pixel difference); golden copies Blender's sun (azimuth
  225, elevation 14). Two traps: three mixes fog *after* tone mapping, so `scene.fog.color` must be
  the display hex (`0xf2d2b0`), not a linear sky value, or the sea gets an orange band; and a
  change of `renderer.toneMapping` needs `needsUpdate` on every material, or they keep the old
  shader. The shadow box is asymmetric at a low sun (700 m across the light, 150 m along its up
  axis) and snaps per axis; PCFSoft with bias -0.0002 and normal bias 0.35 is clean. The sky is a
  dome shader (with three's tone-mapping includes) that only golden shows; noon and night keep the
  plain clear color. The street view looks away from the sun and its 14 degree light cannot reach
  into the canyon, so cast shadows show in the aerial view, not on the road.
- **Ambient occlusion and quality** (prompt 9): one `EffectComposer` serves every mode. Day High is
  RenderPass, GTAOPass, OutputPass, SMAAPass; night enables only UnrealBloomPass on the same chain;
  Fast day is the plain forward renderer and Fast night the bloom-only chain. The quality menu
  defaults to Fast on phones and on SwiftShader and to High on a desktop; `?quality=fast|high`
  forces it. Keep the AO buffer near 1 MP: full resolution at 1280x720 on a normal screen, scaled
  down on a retina buffer, because full 2560x1440 AO cost 45 ms/frame on the M1. SMAA must come
  after OutputPass so it works on display colors. The sky dome is BackSide while the AO normal pass
  is FrontSide, so trees against the sky get no halo. The Poisson denoise needs radius 24 and 48
  samples at that buffer size; the default 10 and 24 left a grainy band along wall bases.
  `?perf=1` logs the frame time and the render cost over 120 frames.
- **Comparing two viewer settings**: `tools/viewer_check.py BUILD "view=souk;view=aerial" --a join=0 --b join=1`
  prints draw calls and pixel differences, `--perf` the frame cost. The High quality has a new random grain at each
  load (0.3 to 0.7 mean difference between two loads of the same thing): judge equality with `quality=fast`.
  GLTFLoader hangs one-material pieces straight under the tile, so siblings are not parts of one piece: ask
  `parser.associations` for the node (the first `joinPlain` moved palms and shutters onto their neighbors).
  `?perf=1` makes the graphics card finish every frame, which more than doubles the gap between pictures in the full
  capital (130 ms against a true 50): `--perf` measures without it since 25 December. Its "ms of work" is still fine.
- **The full capital is `build --area capital --out output/full`** (168 tiles, about 4 minutes with 4 workers). Without
  `--area` the same folder gets the center only (29 tiles) and its index forgets the rest: look at the tile count.
- **Pieces from Tounes Rush**: `tools/tounes_kit.py COPY_OF_PLAY.html tounes3` reads things, animals (posed by the game's
  own `streetShow`) and plants from the one game file since its version 19. A new piece in a role's list changes which
  piece a draw picks, never the number of draws; a new kind of thing gets its own step and stream (`_door_animal`).
- **People from Tounes Rush** (27 December): a step that comes last and gives way to all changes nobody else, and proves it:
  build the tile with and without it and compare every placement. Tiles cannot see each other's last step, so each figure
  stands wholly inside its own tile. Who gets the bytes matters more than how many: with first come, first served the makers
  were missing in their own souk; now a trade comes first, then gates and the sea, then the streets. Look at who stands by
  a mosque, a cathedral or a cemetery: a girl with a balloon was fine, a dancer was not.
- **Test beside helpers who still write** (27 December): `git archive HEAD | tar -x -C COPY`, copy the finished files over it, build and
  test there with the project's `.venv/bin/python`. Nobody's half-written file disturbs the result, and what was tested is exactly
  what goes into the commit. Before `git add`, read the diff of the shared files (`SPEC.md`, `maghreb.toml`, `test_citygen.py`):
  a helper may have written into them since.
- **A pipe hides a failure**: `tools/light.py ... | tail` ends with code 0 even when the guard stopped the job. Write
  `set -o pipefail` first and read the last line: "stopped, it passed 1.5 GB" is no pass.
- **A new step meets tiles without houses** (the harbor, fields): shapely's `points([])` raises. Return early on an empty list, and
  run the harbor tests with it.
- **The contact shading needs a thickness that fits the place**: `thickness` says how deep everything is taken to be. 2 m in the
  street shades a wall a whole step behind somebody; 0.42 m is a person. From the air it is a house (2 to 6 m).
- **Neighbors at home** measure the window or the balcony piece itself (sill, glass, rail) instead of a table of numbers, so
  a new balcony model needs no new numbers; decide who gives way on the candidates alone, then two tiles agree.
- **Shared Assets** (`~/Desktop/Shared Assets`, 27 December): the 3D pieces of both projects as .glb with a picture of each.
  Look there first when a piece is missing (`catalogue.json`, `shared_assets.py sheet "words" out.png`). An `<img>` with width
  and height attributes needs `height: auto` in the CSS, or `aspect-ratio` does nothing. A page opened from a folder may have
  no clipboard: `document.execCommand('copy')` is the fallback.
- **Light models** (`lightGeometry`, 25 December): a small mean difference hides a lost color. The first version scored
  1.2 of 255 and had lost every colored shutter (corners at the back of a shutter pulled its front into the wall): cut
  the same small box out of both pictures and enlarge it six times. Making all four models of every piece at load cost
  5 seconds; made on demand, with number arrays, half a second.
- **Street camera fallback** (prompt 9): when a world has no `views.street` in the index, wait for
  every tile within 200 m before `placeStreetCamera` casts its rays. Otherwise a far tile still
  loading can change the chosen camera from one load to the next.
- **Blender 5**: the physical sky is `MULTIPLE_SCATTERING` with `aerosol_density`. The compositor
  is a `CompositorNodeTree` in `scene.compositing_node_group` and ends in a Group Output, not
  `scene.node_tree` and Composite: add an output socket to `group.interface` first, then the
  Group Output node shows its input. `setup_haze_group` rebuilds the 3.6 chain with the unified
  5.x nodes: `ShaderNodeMath`, and `ShaderNodeMix` set to RGBA, where every data type has its own
  socket, so pick sockets by name plus type ("Factor"/VALUE, "A"/RGBA). Color Balance keeps
  its method in a menu socket (default Lift/Gamma/Gain, the 3.6 method) and its Lift/Gain values
  in RGBA sockets; the old `correction_method`, `lift` and `gain` properties are gone.
- **Leafy trees** (`mesh/trees.py`) are instanced kit pieces, three variants per kind, each with its
  own stream. Undressed tiles keep the light 3-clump tree from `tree_mesh`: merging 200-triangle
  trees 7,900 times into a tile would make it huge.
- **Headless snapshots** run on the CPU and are slow. Use a small `radius` in `--query`.
- **Bougainvillea** (`mesh/climbers.py`, prompt 7) is a curtain of 4-face bracts on a staggered
  grid, not blobs: 38 to 40 clumps from the wall top to a ragged hem, 2 or 3 bent 4-5 sided stems,
  three magenta shades and a few green leaves, 250 triangles per variant, its own stream. The
  clump and tube helpers moved from `trees.py` to `mesh/plants.py`; `clump(..., turn=0, roll=...)`
  keeps wall pieces thin in y. Big clumps spaced apart look like leaves, so density comes from
  overlap, not size. Numbers are in `[dressing.climber]`.
- **Generated textures** (prompt 18, `mesh/textures.py`) wrap only if every step wraps: value
  noise interpolates on a periodic lattice, `_blur` is an FFT Gaussian (Pillow's `GaussianBlur`
  refuses mode `F` on Pillow 13), and strokes go through `_WrapCanvas` at nine offsets. Pattern
  phases matter too: roof tiles start half a tile in from the edge, joints are measured in
  pixels, and the concrete seam is centred at +0.5 px. Keep every image neutral grey; the
  palette color supplies the color. `texture-sheet` is the visual check, and the encoder keeps
  the smaller of PNG and JPEG.
- **Every home's door and windows** (prompt 20.1, `Dresser.door_spot`, `city/openings.py`): new
  choices never draw from `rng("b", k)` and are appended after the old pieces, so a test can dress
  with `every_home` off and on and require the old list as a prefix of the new one. `door_spot`
  replays `_street_side` on a fresh `rng("b", k)` and goes through the same `_entrances` code the
  dresser places doors with; prompts 44, 71 and 79 must read doors there. Ground pieces in the
  overlap boxes count from the door or shop threshold (no ground call). Each `Ground.height` call
  costs about 0.25 ms whatever the number of points (the city edge distance, terrace blocks), so
  the first version made the capital's tile work +20%: thresholds on open ground and garden paths
  now read `Dresser.drawn`, which caches the terrain mesh corners and is seeded by each tile's
  terrain grid (no extra ground call); tile work is now about +12%. Draw paths on the terrain mesh
  (`Ground.drawn`), not on `Ground.height`: the 8 m mesh lies up to 0.18 m above the true height
  on steep terraces, and a ribbon draped on the true height sank under it. Instanced pieces that
  repeat on every slab must be cheap: boxes cost five faces where one shows, and the first slab
  window (270 triangles, 8 variants) added 180 KB per estate tile; one-sided quads (`_faces`) cut
  that to about 30 KB. Instances cost 40 bytes each (translation, rotation, scale as floats).
- **Impasses** (prompt 20.2, `city/impasses.py`, `[impasse]`): `Parcel.frontage` is not a "has a
  street" flag (it measures the block edge, which in the old town is also the city wall and the
  mosque site), so "landlocked" is decided exactly as the dresser sees a facade: the lot inset 0.15 m,
  a wall of `min_front` m with a street surface 1.6 m in front of its middle; a souk wall needs
  `souk_front` (8 m) because the shop takes its middle and the house door must fit beside it. A lane
  runs along a whole lot side (the door may stand anywhere on the wall). One `_Block` per block cost
  9 s on the full capital (per-call shapely overhead x 1,700 blocks); all blocks now advance together,
  one lane per block per round, each step one vectorized call over the active blocks only (a medina
  block needs up to about 300 rounds): 4.3 s. Cutting lots with round joins put arcs of 16 walls at
  every lane bend: the old-town tile got +29% triangles (walls, plinths, parapets); cut with mitre
  joins and simplify 2 cm: +11%. Aim the mouth's first point at the street's center line, not along
  the lane: by an alley's flat dead end it ended outside the street. A branch never starts in a
  mouth node (it would open on the street a second time). Recheck every lot a later cut changes: it
  can take the wall a lot had its door on. Covered mouths and arches use the alley rules (both houses
  tall enough), so few are drawn (quick capital: 39 lanes covered, 6 rooms, 1 arch). The main
  facade is now the best street wall long enough for a door (`DOOR_WALL` 2.3 m): five residential
  houses had a 2 m street wall as main facade and no room for a door on their long arterial wall.
  Cost: full capital 34.8 s -> 42.5 s in the same minutes (planner 10.6 -> 15.5 s, tile work +12%),
  `build --quick` 9.1 -> 9.4 s, old-town tile 6.06 -> 6.74 MB.
- **Lit windows** (prompt 21, `Dresser._light`): light decisions run after every piece is placed
  and swap names only, so the day list is unchanged (a test dresses with `lit_cfg` off and compares).
  Key a flat on geometry (yaw, floor from z, stair section from the block's frame), never on the
  stair door spots or on a per-building list of groups: the `every_home` off/on prefix test dresses
  with different piece sets, and a shared per-building stream would shift every decision. Panes go
  right after their window in the list, for the same prefix reason. Kit windows have no glass
  material and their near-black glass (roughness 0.9) cannot match `glass_dark`, so a pane in front
  of it would change the day picture: the viewer hides `*_pane_lit` nodes by day (day difference
  0.00) and Blender hides objects drawn only in `glass_lit`. The mashrabiya balconies got no pane: their dark
  back panel at z -0.52 sits 1-4 mm behind lattice faces, too tight to avoid z-fighting. Twins first
  cost +8% on light tiles (each twin a full mesh copy); `write_glb` now reuses the accessors of a
  part dict seen before (twins share their dark piece's part dicts): worst +2.0%. At night the
  viewer keeps lights out of the fog (`CLEAR_AT_NIGHT`: `glass_lit`, `lantern_glow`, `tr_glow`,
  `m.fog = false` with `needsUpdate`, back on by day): fogged, lit windows faded toward the dark sky
  from the air, while real lit windows stay warm points across a city. The headless SwiftShader
  snapshot renders lit glass as grey dots at aerial distance; check night glass in a GPU browser.
- **Arcades and iron balconies** (prompt 22, `city/arcades.py`, `Dresser._colonial`): a placed piece's
  +x runs against its wall's direction `u` (+x = (cos yaw, sin yaw), front = (-sin yaw, cos yaw)), so a
  piece that is not centered on its anchor (the corner piece) must be turned accordingly: the first
  version laid every corner piece back over the last bay; the test now checks that corner pieces
  overlap no bay. Symmetric pieces hide this mistake. Non-uniform instance scale (`Placement.stretch`,
  along the wall only) is how one bay piece fits 3.2-4.4 m without changing its height; three.js and
  Blender handle it. Layout the arcade before every home's new doors and give those doors the pillars'
  boxes (wall to pillar), or the doors land behind pillars; the `every_home` prefix test stays exact
  because the arcade depends only on the old street pieces. Doors on the same wall as a cafe need the
  cafe tables pulled under the arcade (`cafe_reach`), else two tables spanning 3.7 m forbid every
  pillar position. Collinear neighbours are not obstacles in front of a wall: find them behind the wall
  line beyond its end (`_side_gap`) and meet half way across the 0.3 m gap between lots. Real wall
  lengths often cannot be cut into 3.5-4.0 m bays (4-7 m, 8-10.5 m...): about half the bays use the
  relaxed 3.2-4.4 m so the arcade stays continuous. Ground pieces must be measured from the drawn
  surface under them, not from the building's highest ground point (wall lanterns were dropped by
  mistake). A square corner piece on a corner 4 degrees off square leaves a sliver: turn it to the
  bisector and close its inner sides. Boulevard palms stand 2.5 m inside the street edge, inside the
  arcade: `tree_spots` moves them at tile level (plan untouched) and turns a moved date palm so its
  lean (toward the piece's -x, about 0.1 m per meter) points over the street, else it can lean back
  into the cornice. The bands must cover the bays turned into a side street too (a corniche palm stood
  in one). Cost: worst quick tile +7.6%, full capital 44.1 -> 43.3 s (CPU +3.5%).
- **Building massing** (prompt 23, `city/massing.py`): runs after households and souks and only sets
  `Building` fields or cuts a footprint inside its old outline, so a test re-plans with `apply_massing`
  patched out and compares buildings, households, souks, streets, trees and stats. Everything that
  reads height or floors goes through `masses(b)`, `floors_at`, `wall_height` (plain buildings return
  `b.height` exactly, so their spans and pieces do not move by a float bit). Draw a massed building as
  one solid: the footprint ring once (mass corners inserted), each segment to the tallest mass there,
  in groups with `add_walls(only=...)`; u stays measured along the whole ring, so bands and plinth
  run on across a step. Drawing each mass as its own box put the base wall (up to its terrace parapet)
  and the set-back floor's wall in one plane, same facing: z-fighting. `_coplanar_overlap` in the tests
  catches it, and it caught a shapely `union` of two rectangles sharing an edge that left a valid
  zero-area spike (villa walls drawn twice): build such outlines from exact corners. A cut corner's
  face stands back from the street, so the dresser's 1.6 m probe missed it (no windows, no arcade):
  faces probe from the old corner point (`massing.probes`, also in `_arcade_zones`). A mitred arcade
  at a 45-degree turn would overlap its terraces by m2 at 3 mm apart: a pier piece (`arcade_bend`,
  `arcade_bend_round`) fills the wedge instead; a run ending at a corner or bend piece holds that end
  when it must shrink (an 8.8 m wall between a neighbour join and a bend lost its bend). A rounded
  corner's middle face stands about 3 m inside the block corner, so its pillars fall on the lot, not
  the sidewalk: allowed for faces. Window walls are checked `window_half` 1.3 m each side: at 0.7 m a
  2.54 m slab window hung past a step joint on a clipped slab. Lead review: the lot corner a cut
  leaves open is paved (`Building.apron`, `apron_mesh`, `Ground.apron_top`). Draping it on its outline
  missed `surface` by up to 5 cm (the two streets' lifts blend over it) and finer cells did not fix it
  (the sidewalk rule at the street edge is a step): `Ground.surface` now interpolates the drawn
  triangles themselves (`ground.apron_cells`, shared with the mesher), so they agree exactly. Draping
  each cell with `add_draped_cap` cost +16% on a tile and a street-direction query per cell: one
  shared-vertex mesh per apron, one paving direction. Give `add_skirt` a closed ring: on an open one
  its `np.allclose` end check (relative tolerance 1e-5, so 7 cm at x = 7000 m) merged two real corners
  and crashed the full capital. Tank stands are an instanced piece
  (as geometry, about 6 KB each); lift rooms are boxes. Cost: worst quick tile +6.8% with the aprons, full capital
  47.0 -> 48.3 s back to back (planner 15.8 -> 16.3 s, CPU +7%).
- **More greenery** (prompt 24, `city/greenery.py`, `[greenery]`, `[dressing.hedge]`): new trees are only
  appended after every older tree (the dresser keys a tree's variant on its index), in a step that runs
  last in the planner, so the massing test re-plans with `greenery` patched out too and checks the
  old trees as a prefix. `mesh.props` imports `city.model`, so `city/greenery.py` imports `dressing` and
  `ARCADE` inside its functions (a top-level import loops when the kit is imported first). Arterial
  trees reuse the dresser's own rules instead of copies: `dressing.arcade_zones`/`band_push` (moved out
  of the `Dresser`), `stair_columns` and `path_to_street` (pure geometry) for the stair paths, the lamp
  stations of `_lamps`; the test checks them against the real dresser (lamps, sampled slabs' paths,
  `tree_spots` moves none). A colonial sidewalk is 3.2 m and the arcade 2.5 m deep, so no tree pit fits
  beside an arcade (trunk needs 2.97 m from the wall, the curb is at 3.2): every colonial candidate lies
  in an arcade band. Lead decision (rule): modern arterials get street trees, arcaded colonial ones do
  not; the arcades are their shade, as on real arcaded streets. Residential arterial walks (2.4 m, attached
  houses) fail `wall_clear`; suburb ones would add about 300 trees on the full capital (style list).
  Villa gardens are cut on the terrain's own triangles: the lots are not planar (median 18 cm off a
  plane, cell twist up to 27 cm), so cells only or a coarse drape would sink under the terrain. With the
  house cut out it cost about 2.5 KB per villa (66 vertices, 73 triangles; suburb tiles +31-37%, worst
  2.41 -> 3.29 MB); lead review: keep the part under the house (hidden by it), about a quarter fewer
  triangles: suburb tiles +25-30%, worst 2.41 -> 3.13 MB. Hedges first used 2 m pieces (33 per villa, +380 KB a tile); pieces of up to
  8 m (the piece is plain along its length, untextured like the crowns) cut that to 11 per villa.
  Hedge corners: a later run stops at the body of a run already planted (not at a computed offset,
  which left 3 m gaps at gentle bends); slivers remain only at 16-20 degree lot corners. Citrus crowns
  keep the Q1 budget (60-200 triangles) plus 14 oranges (8-face clumps, 112 triangles) on their own
  stream `("props", "tree", "citrus", variant, "fruit")`. Cost: full capital 51.4 -> 49.0 s back to
  back (noise; planner +1 s), quick build unchanged.
- **Parked cars** (prompt 25, `mesh/vehicles.py`, `city/parking.py`): `Walk.street`, `side` and `width`
  hold for ONE side of a block only (a sidewalk polygon wraps its whole block and is filed under the
  street nearest its representative point): the boulevard had no sidewalk filed at all, so its edge
  lines lay under the raised walks and its carriageway included them. Measure per side instead
  (`walk_extents`: the sidewalk at the street's edge, min(district `sidewalk_width`, (width -
  min_carriageway) / 2)); `_carriageway` now cuts every sidewalk on the street. Measuring the band
  with a segment intersection was exact too but 3 times slower. The planner left grid streets lying
  on the boulevard's surface (parallel, 8.9 m off its center), one poking out past its end: "a street
  that meets this one" must skip streets lying on it, wholly or running along inside it (`lying_on`),
  or a whole side reads as a junction (lead review: the boulevard had 3 cars, now 6, all it holds).
  Check each car exactly against the obstacles instead of adding a sample of margin to each.
  Instancing cannot recolor, so the 4 color pieces of a type share every part dict: `write_glb`
  writes the geometry once and a color costs about 1.1 KB of JSON. No UVs on car parts (-25% bytes);
  hidden tread faces and a mirror's back face left out; first version +10.7% on a quick tile, now
  +8.8% worst (budget 10%): tile bytes are the tight budget here, not triangles (+7.1% drawn). Do not
  drop the normals to save more: three's GTAO normal pass reads them. A run is laid out whole on
  0.5 m samples (obstacles as point distances, then an exact kit-bounds check per car), so tiles
  agree; replaying a whole `entrances` for every building along a run cost +16% tile work: `front_of`
  replays `_front` alone (its draws come first on `rng("b", k)`), door zones only where a sidewalk is
  narrow enough for them to reach the row, stair paths only from blocks facing the street. Cars sit on
  the surface under their axles with `Placement.tilt` (the instance rotation is yaw after a tilt about
  the piece's glTF z); sitting on the lowest point sank the other end 12 cm on a 7% street. Cost: full
  capital 47.4 -> 51.8 s back to back (CPU +12%, all tile work), `build --quick` 10.6 -> 11.1 s.
- **Benches, kiosks and fountains** (prompt 26, `mesh/furniture.py`, `city/squares.py`): the promenade is
  not all free paving: in the plan the ring road and the corniche run over its two ends (the boulevard
  starts on the ring's center line) and a cross street over its middle, so furniture uses islands (the
  promenade less the surfaces of streets crossing it, not those lying on it). A grid street lying under
  the boulevard puts its own lamps on the promenade (older quirk, not fixed here: one stands 1.3 m from
  the quick fountain; for CP3). The tree piece's box as a crown left no kiosk spot in a 9 m row (crown
  base 2.1-4.1 m, kiosk 2.8 m): crowns are circles of `crown_cover` x half width, and kiosks are placed
  before benches (a bench gives way): full capital 0 -> 2 kiosks. Colonial cut corners all lie in arcade
  bands, so check the band and the surface before dressing the buildings around (kiosk search 0.52 ->
  0.01 s). Full water curtains round a column read as blue glass in the viewer (water opacity 0.82):
  thin double-sided streams instead. The viewer's sea test reads an instanced mesh's box in piece space,
  where a basin's water lies at 0.46 m: it now skips instanced meshes and `water_pool`. The door bench
  role is now `door_bench` (same pieces and draws), so `bench` is the promenade's mix. A fountain removes
  the planned trees it replaces through `tree_spots`, so parked cars and tiles agree. Cost: 0.36 s per
  process on the quick capital, 0.87 s on the full one; full capital 52.4 -> 53.7 s, worst quick tile +1.6%.
- **Finer people** (`mesh/figures.py`): folds that go up and down from column to column vanish under smooth normals:
  give the valleys two corners each (`row(points, creases)`) and leave the ridges soft. Cloth on cloth (scarf, collar)
  must be checked per face, not per point (`clothes.lay`), and rays need a closed body below (`clothes.dummy`: through
  an open armhole the scarf flew away). A skirt of 12 columns cuts corners: a lifted heel came up to 9 cm through it in
  more than half of the moments of the walk, and no picture of the frozen step showed it: test cloth on the whole walk.
  Cut clothes for the box of the plain figure: the first dress was too deep, and the fit squeezed the girl's head flat.
  Skin must reach up behind the edge of hair, beard and scarf, or slits show at nape and ear: look at them on a blue
  ground. `tools/look.py` darkens slivers at the outline of smooth shapes (it turns normals toward the eye); these are
  no holes. Eyes and mouth follow the folds of the skin, else the skin cuts them.
- **People** (prompt 28, `mesh/people.py`): build a figure as a skeleton plus an outfit; limbs as one
  chain of mitred rings (no open joints at a bent knee), robes as one loft from the neckline to the
  hem (a separate torso and skirt cost 16 more triangles for an unseen seam). A seated person's real
  shin is too short for a 0.45 m seat with level thighs (the real thigh slopes down and squashes): the
  sit pose places the knee at seat + knee radius and lets the shin reach the ground (2-6 cm longer;
  it reads right). A hood is the head's ellipsoid scaled up with the face faces removed; with rings at
  -45/0/45 degrees the opening reached the crown and the hood looked like a bald head: rings at
  -45/15/50 put its top at the brow. An octagon's flat sides lie inside its ellipse, so rings fitted
  round legs grow by 1/cos(22.5 degrees) or a shin pokes through a skirt. A skirt above the knee needs
  the thighs drawn. Check shapes with a throwaway z-buffer render first: a painter's sort showed the
  head through its own hood.
- **People in the streets** (prompt 29, `city/crowd.py`, `[people]`): tile bytes are the tight budget, not
  triangles: each figure a tile shows costs its mesh (about 14 KB as written), so all 26 cost 500 KB and a
  light tile (300-800 KB) can afford 2-5. A cast by people count passed the quick build and failed the full
  capital (+15% on 360 KB tiles); `_cast` now keeps the most frequent figures within `bytes_share` of
  `tile_bytes` (within 10% of the written size; people are estimated on the high side). A person belongs
  to the tile holding its origin, but who gives way must agree on both sides of an edge: candidates come
  from sources that do not depend on the tile (street stations, seats, shops), and one gives way to any
  earlier candidate too close whatever becomes of that one (no chain), measured with its pose's largest kit
  box so a tile may still swap the figure. Obstacles across an edge come from a halo (`wall_pieces` of the
  neighbours' buildings, their street props, cars, squares, trees). Kit boxes are too coarse for arcade
  bays, trees, lamps and kiosks with awnings: test the piece's triangles in the person's height band, as
  plan hulls (an upright face is a line) in an STRtree; a union of buffered hulls cost 0.57 s per tile.
  Drawn walks sit up to 5 cm off `Ground.surface` between their 15 m outline points: people stand on the
  walk's own triangles (`_walk_z`); a walk piece is drawn by the tile holding its centroid, so the test adds
  the neighbours' walks. Door benches stood on the terrain at the wall, about 0.2 m below the souk ribbon
  (a sitter's feet sank): `_front` now sets them on `front_surface`, and `tounes/bench_sbs` (ground anchor)
  no longer stands half inside the wall. Doukkana walls are a few mm off straight: sitters 0.26 m out.
  A settlement without streets (quick village 5) crashed `Squares._sabil_fits` (`surface_tree` None): squares
  now query through `_streets`/`_buildings` and give such a place no sabil, kiosk, fountain or bench.
- **The kasbah** (prompt 30, `city/kasbah.py`, `[kasbah]`): a landmark that takes space shifts every later
  house, so every later household (one sequential stream) and every massing choice keyed on the building
  index re-rolls: about half the full capital's tiles change and light tiles swing by car, figure and
  door variants (+8.7% worst, budget 10%); a sample-count guard in a test (pillars on paved corners) fell
  from 6 to 2 for that reason only. Draw the alley crossings first and drop the ones in the kasbah's cut:
  the rest of the old town keeps its crossings. Cut the kasbah rectangle by the old town's outline so its
  outer side IS the rampart line, and leave the outer wall plus the kasbah towers out of the rampart: no
  doubled wall, and the towers close the rampart's ends. A gate's souk must start at a crossing wholly in
  front of the gate tower: the nearest crossing could lie beside it and the street clipped the tower
  (two full-size cities). Battlements: a building with merlons gets no parapet (`roof_layout`), the
  breastwork stands on the roof deck flush with the wall face (no face drawn twice), and each side after
  the first starts `depth` in, so no two boxes share a corner square. A sabil by a monument with
  `arches` keeps clear of its doors (it first landed in the kasbah gate). Lit flats were keyed on
  `round(degrees(yaw))`: a wall at exactly x.5 degrees split one flat in two keys by float noise; the key
  now floors `degrees + 0.5 + 1e-7`.
- **Covered souks** (prompt 31, `city/covered.py`, `mesh/vaults.py`, `[covered_souk]`): one rule, `Covers`,
  built once per city by `TileContext` and handed to the dresser (`dresser._covers`); a dresser alone builds an
  equal one (the test compares stations, heights and lanterns). Nothing is stored in the plan. Souk lines are
  Voronoi zigzags that turn 40-100 degrees at every alley junction, so a vault cannot run straight on: rings at a
  bend are mitred on the bisector (up to `max_turn` 50), sharper bends break the roof (an open crossing), and
  every other station keeps `(w + band_depth) tan(turn / 2)` from a bend, or the inner side of the segment folds
  back over itself. Arches keep clear of bends too, so a bay across a bend is 12-14 m (it reads as the vault
  turning). A run of owned segments i0..i1 needs stations i0..i1 + 1: the first version passed one too few and
  dropped the last segment of every run; the seam test (left tile + right tile == one big tile, same area) caught
  it. Sun through the openings: the viewer's noon sun is 40 degrees high and a shadow texel 0.34 m, so a 0.8 m
  hole through a 0.3 m shell with a 0.3 m curb (a 0.6 m deep shaft, 0.7 m of sideways shift) let almost no light
  in; 1.0 m holes, a 0.25 m shell and a 0.15 m curb let about 0.45 m2 through each, still faint in the headless
  snapshot. Nothing pierces a roof: a kit box is tested against the roof's underside (the intrados inside the
  vault, the fill bottom over the impost bands); every wall piece reaches the band zone, so on a souk wall all
  stays under the band; upper windows behind the vault go (hidden anyway), awnings and lamps are lowered
  instead (`lower`). Cost: about 26 triangles per meter; worst tile +6.0% quick, +6.8% full; capital time
  unchanged (50.0 -> 50.9 s, noise).
- **Boulevard landmarks** (prompt 32, `city/landmarks.py`, `mesh/landmarks.py`, `[landmarks]`): merging lots
  removes buildings, so every later building index, household and massing choice shifts; on the full capital
  light tiles swung +10-17% by door and shutter variants (re-rolled door colors), not by the landmarks. Read
  "boulevard-facing" as the merged site facing the boulevard: a colonial block offers 20-30 m of frontage,
  so a cathedral needs the lots behind the front ones. Check containment with the real footprint, not its
  bounding rectangle: the rectangle with a 1 m2 slack poked 0.15 m into the ring road at a rounded corner.
  Lot unions can be MultiPolygons by hair gaps (cuts that do not quite meet): close with a 2 cm grow and
  shrink. Two facades facing each other across a 34 m boulevard cannot be framed by one camera: one view per
  landmark. Draw in a local frame (s along the facade, d into the lot) shared by planner and mesh, so the
  footprint and the drawn shape agree. Bytes, not triangles, are the cost: a non-indexed cap or face costs 3
  vertices per triangle (32 bytes each); sharing corners (`np.unique`) cut the two landmarks from about 395 to
  335 KB. Parking "fronts" with clearance 0.0 never block a car (`distance < 0` is never true): the landmark
  steps use 0.05; the shop and cafe fronts of prompt 25 still use 0.0 (a latent bug, left for review).
  Metallic dome materials band with the viewer's sky reflection: keep patina matte.
- **Railway station** (prompt 33, `city/station.py`, `mesh/station.py`, `[station]`): cutting ground before
  `make_blocks` shifts the whole plan, not only the lots it takes: the impasse step advances every block
  together, so changing the port's blocks changed old-town lanes and lots too (first changed parcel: an
  old-town one), then every later household and door color. A light colonial tile grew +31.6% from re-rolled
  door, shutter and cafe variants alone (22 piece kinds it did not show before), none of it station geometry.
  The quick capital lies on an 8% coastal slope: no site had less than 3.8 m of fall under a 64 m head
  building, so the station's ground is graded level (`Ground`, `core` = convex hull of head building and
  platforms, level half way between highest and lowest). A plain smoothstep over 24-40 m bent the ground
  enough to sink 15 m sidewalk triangles under the ribbon; the second derivative of `graded + w (L - graded)`
  carries `2 w' graded'`, so on a slope a wider band does not cure it alone. What works: the hull (a T-shaped
  core put a kink in the distance field at its inner corners), smootherstep over 100 m, and walks in that band
  drawn with 10 m outline points (`Ground.walk_step`, shared by mesher, crowd and test: margin 0.109 m for
  0.075 needed). The station tile must stay under +10%: 1 m track samples thinned to what bends need (2 cm)
  halved the rails; posts without ends, shared-vertex strips for canopies, valances, slab sides and dial rings.
  `keep_off` filters placements last in `build_tile` by their kit box, so no rule upstream needs to know about
  the tracks. The people test counted a string lantern hanging 4 m up as a piece under a walker's feet: it
  now skips pieces more than 2 m above the person.
- **Harbor** (prompt 34, `city/port.py`, `mesh/port.py`, `[port]`): a height field cannot hold a vertical wall,
  so the ground steps at the wall line (`Ground` is discontinuous there by design) and the terrain cells a wall
  crosses are cut by the raised side and drawn in two parts, each on its own side's ground; only vertices lying
  on a wall use `Ground.side_height`, so the drawn terrain equals `Ground.height` everywhere else (the test checks
  every vertex of the root tile). Without the split, the triangles crossing the wall left a 2 m sloping strip
  above the water in front of it. The corniche's center line IS the coast (`land`'s 0.8 m contour), its sea half
  lay on the natural beach: the level core takes the whole corniche, and next to a quay's ends the level band
  lifts the corniche's sea edge, so a decaying sea wall runs on along it. Planning last and reading only districts
  and land moved nothing (plan parts changed: landmarks, port, stats). Level must be exact on the quay edge:
  points from `segmentize` fall 1e-12 m outside the core polygon, so the blend uses `w >= 1.0`, not "inside the
  core". Shared-vertex strips (`_grid`, walls, kerb, crown wall) cost about half of `add_skirt`/`add_quads`. The
  quick build (520 m round the center) does not reach the harbor: pictures need `--build-args "--area capital
  --out output/harbor"`. Bytes: sea tiles that receive the breakwater grow far past +10% (full capital: +52% on a
  322 KB sea tile, +166 KB: rubble loft, 815 armour stones at 40 B, crown wall); every other tile stays within
  +7.6%. A throwaway numpy z-buffer render of `build_tile` parts (no water) caught the composition and the
  stones' scale before the two real pictures.
- **Boats, cranes and cargo** (prompt 35, `city/moorings.py`, `mesh/boats.py`, `mesh/cranes.py`, `[port.props]`): a
  new piece kind in a light tile costs its whole mesh, and in glTF each part (material) also costs about 0.8 KB of
  JSON: a 280-vertex boat in 9 materials wrote 15 KB, 7 of them JSON. Cut materials before vertices (a fit-out's
  deck joins its woodwork; the eye is one black almond). Pieces of one family can share part dicts (like the
  cars): the three fishing boats share one hull (renamed strake color only) and the two container stacks share
  all geometry, so a tile writes them once; a fit-out must not use the hull's materials or the merged part is
  no longer shared. One crane model per harbor. Even so, a light harbor tile showing the commercial quay and the
  fishing port together (crane, containers, crates, rails, four boats) grows +19% on the full capital (62_107,
  488 -> 581 KB) and 63_107 +15%: an open question for the lead. The planner's footprint is a `[port.props]
  size` envelope that every piece is built to fit (the test checks the kit vertices; a crane only below 1.5 m,
  its boom reaches over the water), and the draft comes from the same table, so planner and pieces cannot drift
  apart. The headless SwiftShader snapshot hides everything below about 1 m above the sea at a grazing view
  (fishing hulls, decks, a trawler's dark band) while the GPU viewer shows them: judge low harbor things in
  the real viewer (`python -m citygen view`), not only in `before_after` close-ups (unshared hulls gave the
  same picture, so it is not the shared parts). Commercial quay by the mouth, fishing port in the sheltered end:
  realistic and it reads in the "port" view (cranes in front, the fleet behind).
- **Seafront promenade** (prompt 36, `city/corniche.py`, `mesh/corniche.py`, `[corniche]`): the corniche's center
  line is the city limit, so its sea half and the beach lie outside the city and the ground there is the natural
  terrain: the planner can find the water line from `terrain.height` before any `Ground` exists. A walk's top
  normally follows the ground under each point (h + lift + curb); across the promenade that is a 0.65 m cross
  fall (the street lift ends at the corniche's edge and the beach falls away), so a seafront walk is level across:
  `Ground._walk_top` takes the walk top at the nearest point of the stretch's curb line (`Walk.edge`, one line
  shared by all its pieces, so pieces meet at one height). The sea wall is then only the walk's skirt in other
  materials (coping band, stone), down `foot` m under the ground. A width rule with a step (8 m, else 10 m
  where the sand is short) zigzagged the wall where the room hovered at the threshold: `width_for` is
  continuous and widths are averaged over five stations. Side streets ending on the center line graze the band
  with a corner of their surface: they break it only above `cross_area` m2, or the promenade had 8 m holes at
  every junction. The people test adds the neighbours' walks to find the drawn floor: it must add their seafront
  pieces too (`front_meshes`). Bytes: the kit's blue bench (43 KB a tile) took half a light tile's budget, so
  the role `seafront_bench` keeps the iron bench only; the railing as shared-vertex bars is 160 vertices (the
  first, with `add_triangles` bars and lozenges, 1,250 vertices, 44 KB). Two light sea tiles of the full capital
  (60_106, 68_106: the coast runs along the tile row edge y = 54,272 m, so they get the promenade's sea half)
  grow +18-20% (about +45-50 KB: bench, lamp, railing, one figure, paving); quick tiles +5.1% at most. The
  headless snapshot hides the narrow beach and the steps' lower treads (under 1 m above the sea).
- **Seaside cafe terraces** (prompt 37, `city/terraces.py`, `[corniche.terrace]`): only 5 of the 24 quick buildings
  on the corniche have their main wall there (`FRONT_PREF` ranks a side street higher), so the land side gives few
  cafes; kiosk cafes by the railing carry the corniche view. A seaside cafe is decided after the door's draws and the
  door pieces dropped (`del out[first:]`), so `rng("b", k)` makes the same draws and the windows stay; a colonial
  cafe there keeps its draws with `_cafe(tables=False)`. The parasol stands in the table's hole (one placement at
  the table's point), so the people test must ignore a sitter's own parasol pole (`Crowd._shades`) and the overlap
  test pairs them. Obstacles come grown by `Squares` `piece_clear` (0.2): a canopy beside a kiosk needs that too.
  The sea edge bends between stations: place railing-side tables with the width at their own station, not the gap's.
  Passing the whole stretch's pieces to `Squares._obstacles` cost 4.9 s per process on the full capital (it sets
  ground heights for all of them): keep only those near the region (1.9 s with the town's sidewalks;
  `Seafront.placements` skips tiles far from the seafront). Bytes: a kiosk cafe added 20% to the two light sea
  tiles (about 300 KB: the promenade's sea half, no building); pieces now anchor only in tiles holding a
  building (`town_tile`), the drinks kiosk has nine plain materials without UVs (29 -> 21 KB) and the parasol
  shares its canvas corners (12 -> 8 KB). Waiters are often left out by `_cast` (no standing figure kept in a
  seafront tile): "if cheap", as asked.
- **Lighter tiles** (prompt 39, `mesh/gltf.py`, `[tiles] quantize`): measure first (`stats --tiles`); on the
  densest tiles the tile mesh (walls, roofs) and the piece meshes are almost 90% of the bytes, JSON 6%, instance
  data 5%. What paid, on the densest quick tile (8.67 MB): 16-bit positions and 8-bit normals (12 of 32
  bytes per vertex), the weld of equal written vertices (roof caps wrote 3 vertices per triangle: roof_white
  1.19 -> 0.59 MB), one bufferView per kind (167 KB of JSON), 16-bit rotations and no SCALE for unit pieces
  (instances 397 -> 250 KB): 5.33 MB; then no NORMAL on flat faces (4 bytes per flat vertex, vertices kept
  split by normal so readers recompute the same flat normals): 4.67 MB. Test flatness on the written,
  dequantized corners, not the float ones (a 6 cm triangle tilts by degrees at 8 mm steps), and keep the
  tinted terrain's smooth normals by name of the case (`smooth`), not by COLOR_0 (kit pieces carry colors
  too). In three.js, GLTFLoader gives meshes without normals a `flatShading` material clone: compute the
  normals and clear the flag before `shared()`, or the first clone seen shades smooth pieces faceted.
  Welding by position alone (dropping the split) would save about 1 MB more but needs every reader to
  shade flat on its own. What did not: sharing coping vertices (flat shading: 96% of coping
  corners turn more than 20 degrees, only 4% could share; smoothing them would shade every parapet face
  wrong), 16-bit UVs (one texture transform per material across tile mesh, caps and pieces, and Blender's
  importer leaves normalized values in the UV map that `blender_beauty.py` reads as meters; doing it cleanly
  needs per-island UV shifts by whole texture repeats, one fixed range per material for Blender's name-based
  material sharing, and rewriting the importer's Mapping nodes, none checkable here without looking inside
  Blender; worth about -0.45 MB on the densest quick tile, not enough for 3.5 MB anyway). Quantize with a
  **uniform** node scale: a non-uniform one exaggerates slopes in the mesh's own space, where three.js
  raycasts report `face.normal` (the street camera looks for `normal.y > 0.7`). Keep float what is thinner
  than a few steps (8.4 mm): `add_sheet` faces (`MeshBuilder.fine`), edges under `fine_edge` (ropes 3.2 cm,
  cables and rods 2.4 cm), and `water` (the viewer's sea test reads the geometry's own box). Gaps that stay
  safe at 8.4 mm: road paint 3 cm, garden ground 2 cm, roof-room doors 2 cm, station paint 1 cm on flat
  platforms. A piece's quantization scale rides on every instance, so a small piece with many copies stays
  float (12 bytes of SCALE per copy would cost more). Twins must follow their dark piece's choice, or they
  stop sharing accessors. With `quantize = false` the build is byte for byte the old one (fingerprint 0
  changed): the way to prove a refactor of the writer. People: the figure budget stays `bytes_share` of the
  tile's float-size estimate but figures cost their quantized size (`piece_bytes(quantized=True)`), so light
  tiles show more figures and still end 25-48% smaller. The souk and street pictures differ by 0.54 and
  0.30 (edges move by under one quantization step), not 0.00; souk on High (GTAO) 1.01 (noise), night 0.20.
- **Level-of-detail tiles** (prompt 40, `mesh/lod.py`, `[tiles.lod]`): the lod1 terrain keeps the full tile's
  8 m points on every tile edge (border cells fanned onto them from a corner with plain sides): a skirt only
  hides a crack where the lod1 edge is the higher one, and the full tiles have none, so a 32 m edge would
  leave slivers wherever the true ground bulges above the 32 m chord. Normals come from the same 8 m
  differences as the full tile, so the edge also shades alike. Cells a quay wall crosses: refining them to
  8 m cost a harbor tile 22% of its full tile; cutting the 32 m cells with `split_cells` keeps the quay edge
  sharp for a few triangles. Ground queries cost about 220 us each in overhead: one query per tile for all
  blocks and one for all ribbons took the lod pass from 13.8 to 7.7 s of CPU on the full capital (about 3%
  of tile time; capital 57-58 s -> 60-61 s back to back). Vertex clustering gives every triangle its own
  corners: crease normals (smooth under 45 degrees) let rubble and domes share vertices (a harbor lod1
  86 -> 50 KB) while walls stay flat. The lighthouse (2 m wide) needs its own 8-sided lathe: a 3 m cluster
  cell mangles it. Block walls take the color of their nearest building per segment (no extra vertices: a
  skirt's quads are apart anyway), or a colonial street turns one grey from afar. Terrain-only tiles are the
  hardest ratio (11%: the full one is only terrain), not the dense ones (3.6%). Debug renders: a numpy
  z-buffer of `read_parts` (painter's order lies with large water quads) cost no snapshot.
- **Viewer level of detail** (prompt 41, `tools/viewer/index.html`): load every lod1 file before any full
  tile. Mixing full tiles in early by distance made every frame draw them while the rest loaded: the full
  capital from the air covered in 6.9 s and settled in 7 s; lod1 first covers it in 0.8 s and settles in
  about 3 s (old viewer: 94 full tiles, 5-7.5 s). Re-rendering the shadow map on each of 200 swaps cost more than
  the tiles; only a swap whose box meets the shadow frustum marks it dirty. Frame time from the air is
  draw calls, not triangles (a full tile is about 180 meshes, a lod1 tile 2-3; GTAO and the shadow pass draw
  them again): 151-168 -> 84-98 ms on High (street 67 -> 35 ms) in headless Chromium on the M1's Metal (`channel="chromium"`,
  `--use-angle=metal`; the headless shell and the Claude browser pane, when hidden, are no use for GPU
  timings). Snapshots stay deterministic because the want of a tile seen for the first time splits at
  1500 m and depends only on the camera; hysteresis only acts once the camera moves. `citygenReady` is
  live (false while tiles load) and `snapshot.py` checks it again two frames later. A quick build is
  small enough that every tile is full in the street and aerial views (old and new viewer: 0.0 and
  0.003 pixel difference).
- **Old-town tiles** reach about 4.7 MB on the quick build and 5.8 MB on the full capital after prompt 39
  (`tile_65_106`; 8.7 and 11.1 MB before).
- **Cemetery cypress** (25 October, between prompts; `cypress_piece` in `mesh/trees.py`, style
  `[dressing.trees.cypress]`): a bigger kit piece grows its tiles, and the people's byte budget (`bytes_share`
  of the tile) grows with them, so a fingerprint can show walkers changing costume (tile_12_22: 3 hijab
  stand-ins became their own safsari): expected, not a stream bug. Judging looks: each helper's pictures use
  its own camera; for a fair comparison shoot every version with the same `--cam/--look` (`snapshot.py` on
  each build), heights read from the tile's instance translations or `Ground.surface` at the camera's own
  spot (the quick cemetery climbs from about 1 m to 70 m, median 25 m).
- **Phone page** (prompt 42, `tools/make_artifact.py`): the Artifact frame promises blob: images, not `fetch()`
  of blob: URLs, and three.js's glTF loader fetches images (`ImageBitmapLoader`) wherever the browser has
  `createImageBitmap`; a policy `connect-src 'self'` blocks that in Chrome (tested: no textures). So the page
  registers a `TextureLoader` handler for `textures/` (`<img>`). This session's browser shows a sign-in page
  for the live link: test a copy instead, the page wrapped in the host's skeleton (its `meta viewport` with
  `viewport-fit=cover`; without it a phone lays the page out 980 px wide) and served with a strict CSP
  header, at phone size in the browser pane. Hand-picked camera spots go stale when the plan changes (an
  apartment block grew over one, a wall moved onto another): heights from `Ground.surface` + 1.7 m, and
  `clear_spots` skips any spot within 1 m of a building.
- **Interiors design** (prompt 44, SPEC 6c): facts that shaped it. Any `.py` edit changes the build key, so
  an on-demand command reading a build's plan cache would find every build stale after each interior prompt:
  the key now leaves out `citygen/interior/` and the style's `[interiors]` table, and interior-only
  materials live in `[interiors.palette]`. `tools/fingerprint.py` hashes every file of a build folder, so
  interior folders inside it must be skipped by name. A tile drops some of a building's pieces after
  `Dresser.building` (`under_roofs` under a souk vault, `keep_off`): the bridge must replay `build_tile`'s
  order, not just call `building`. The roof stair room is 2.5 m square: no straight or U stair keeps 2 m of
  headroom under it, a square newel stair (3/4 turn per floor) does. Courtyard rings are mostly 2.8 m wide,
  so dar bands are about 2.1 m deep inside: the kbou needs 3 m and appears only in big houses. Slab stair
  doors stand in the window column nearest each section's middle, the same line `Dresser._sections` halves
  at, so flats split on window-column boundaries match prompt 21's lit draws exactly.

- **Interior command** (prompt 45, `citygen/interior/`): the bridge (`Outside`) was checked once against
  `build_tile` for all 1,005 dwellings of the quick build's 9 tiles (0 differ, 46 pieces the tile drops
  after `building` handled); the test keeps three picks (slow, 4 s). Exactness needed the owning tile's
  conditions too: `keep_off` for the port and the props zones runs only when those zones meet the tile.
  The SPEC's hole rule had to change for windows: `window_shutter_*` and `window_slab_*` carry their open
  shutters in `door_*` materials beside the glass, so a window uses its glass and the leaf only without
  glass (a door uses both). `make_interior(..., ctx=)` reuses a loaded `BuildContext`; tests share one
  module `interior_ctx` (about 1 s for all normal interior tests). Wall time of one interior on the quick
  capital: 1 s with Python's start. A build written before prompt 45 is refused (no `settings`).
  Full capital: one interior 1.8-1.9 s in the command (2.5 s wall), plan from the cache.
- **Snapshot browser** (prompt 45, `tools/snapshot.py` `_launch`): on 2026-10-29 Playwright's own Chromium
  was gone from `~/Library/Caches/ms-playwright` (also outside the sandbox). When its executable is missing
  and no other Playwright Chromium is found, the tool launches the installed Google Chrome
  (`channel="chrome"`) and prints one line saying so; `citygen snapshot` and `before_after.py` work again
  without a download. `playwright install chromium` (about 250 MB) only with Ali's yes.
- **Old-town interiors** (prompt 46, `interior/cuts.py`, `rooms.py`, `stairs.py`, `dar.py`, `compact.py`):
  judge them with `tools/interior_plans.py` (no browser) and a one-off script that runs `rooms.check` over
  every dar, compact and small house: the 50-house test fixture passed long before the whole city did.
  Lessons: shapely overlays need a grid (`grid_size=1e-6`) or the two sides of a cut do not union back;
  mixed-dimension results crash later overlays (keep only polygons, `cuts.parts`); bounding-box band
  lines leave wedges against a slanted court side (each side needs its own frame); a fixed `bend` does
  not hide the court (test the sight lines themselves); a skifa needs fallbacks (baffle, screen through
  the depth, L into the next band); the light well of a covered court can cut upstairs rooms off (a
  gallery); thin strips between a stair cell and a wall must join the stair, but only straight beside it;
  room ids must stay unique after merges (`rooms.next_id`); `for ... else` does not run its `else` after a
  `break` (it lost rooms once). Without `[interiors.rooms]` in the style every minimum-size rule silently
  vanished: the style tables are part of the behaviour, rerun the city-wide script after editing them.
  Judge the program, not only the geometry (lead review): the first version passed every geometric check
  while 61 compact houses had no kitchen, a 30 m2 washroom stood beside no bit and kitchens vanished into
  bits. Types must be decided after the merges (`program.assign`), merges must respect them (a service
  never grows past `largest`, doors before merges), and `rooms.check` must test the program
  (`program.problems`) so the fixture and the city-wide script measure it. One ordering bug merged whole
  houses into one room: a door pass ran while the street doors were unassigned.
  Open: 8 of 210 quick-capital dars (7 of 97 sampled in the full capital) still let the street see the
  court, on tight corner lots; 77 of the 416 houses `layout_of` calls compact run the small program (no
  court of 2.6 m fits once slots are refused, or the court crowds it) and now report `small`; `pick:` skips
  fallbacks, so Looks show the layout they name. Of the 339 real compact houses 26 have no skifa.
- **Flats, villas, domed houses, shops** (prompt 47, `interior/spine.py`, `villa.py`, `flats.py`, `koubba.py`,
  `shop.py`): judge them as for 46, with a city-wide survey script that counts the program problems by
  kind, not only pass/fail; every fix moved one count and often broke another, so rerun the whole survey
  (and the lead's two old-town scripts) after each change. Lessons: put the program rules in
  `rooms.check` first (`program.modern_problems`): the first villas passed geometry with 40 m2 bath rooms
  and no salon. Type cells by light, but give every program room a fallback (two narrow cells joined, a
  blind cell) or the room silently vanishes. `R.repair` merges any pair whose partition meets a window:
  a kept couloir swallowed whole salons until every spine line (couloir sides and ends, hall sides and
  back) went through `free_cut`, and the merge now keeps the salon over a chambre (`rooms.RANK`). The
  couloir's orientation decides everything in slab flats: along the windowed walls and in the middle,
  else one band is 9 m deep and blind. Door widths: a wc or sdb carved beside a 1.65 m contact never
  fits a full door; they take the narrow door. Carving a shop changes floor 0's frame (Frame.of the rest
  rotates): keep the whole floor's frame (`Interior.full0`) for the stair corners. Units: a door may only
  join one unit or a common core (`rooms.joinable`), or `connect` happily links flats through each other.
  Slab flats follow prompt 21 only when the split uses the dresser's own `_sections` of each window (a
  window exactly on a draw border belongs to the dresser's side, not to "t < border"); shut windows have
  no lit twin and never light. The quick capital's colonial blocks have no window on floor 0 (stores) and
  many one-sided or triangular lots: the weakest layout. Open (prompt 47): 33 of 270 quick-capital colonial blocks and 190 of 353
  slabs pass every program rule; the flats short of chambres are the ones just over a type threshold (S+2 at
  56-58 m2, S+3 at 83-103 m2), where the door rule's 1.65 m of wall per room does not fit; the lead decides
  (WORKLOG). A shop house whose front stands where its only stair could go gets the warning
  `layout.SHOP_STAIR` (6 of 136; the old-town stair test skips it). Survey output lists only the commonest
  kinds: count crashes separately. Rounds with the lead taught: a merge that lets a way in (palier, hall,
  couloir) take a room hides the real faults (fix the merge, then the counts get worse before better); try
  several layouts per floor and score them with the check's own rules before building rooms
  (`spine.faults`), it moved villas 77% -> 97%; stacked identical floors are the cheap win for time; cap the
  search by unique layouts, not by cuts, or quality drops; develop on a subset, run the whole survey once per
  round, and keep each survey script under a name of its own (the scratchpad is shared). Scratchpad scripts: the lead and the helper
  share the scratchpad folder; give one-off scripts distinct names (a survey47.py was overwritten).
- **Interior walls** (prompt 48, `interior/mesh.py`): take the outer faces from the tile itself, not a
  copy of its logic: `building_mesh` is now `building_walls` + `building_tops` (same order of mesh adds,
  fingerprint 0 changed), and the interior records `building_walls`' quads with a stand-in builder
  (`Recorder`) and cuts holes only in the quads an opening crosses, so plinth, frontage, ground and UVs
  match the tile by construction. Draw inner faces per room from its free floor (the room less each walled
  neighbour grown by half a partition): one rule gives exterior, court and partition faces, mitred
  junctions and no end caps, so nothing z-fights. Find an opening's faces by geometry (parallel, on one
  of its wall's two faces), never by bookkeeping. Modern `arch` passages span the whole shared edge
  (center line to center line): cut them only where both sides have a face. An iron balcony
  (`balcony_iron_long` spans several windows, so the bridge's 0.1 m rule makes it an opening) is a
  railing: no hole (`[interiors.openings] railings`). The wall check (`mesh.faults`) sees plan defects
  `rooms.check` misses: stair cells standing 0.1-0.2 m off an exterior wall (under the roof stair room),
  leaving a sliver of the next room and the stair's partition a few cm behind a window or door; doors
  placed at a partition junction; court openings past a court corner; thin hall strips along colonial
  facades. Through a window hole the legacy kit windows (`props.window`: grille and shutter) showed the back
  of their stone surround, modeled as a solid box 0.02 m into the wall (tan), and of their glass box: the
  interior drops a window or balcony piece's wall-facing faces at or behind the wall face (an interior-only
  copy of its parts, `export.seen_from_inside`; tiles untouched) and adds its own glazed casement with
  see-through `glass_inner` (alpha, the first in the project). The prompt 20.1 pieces are one-sided quads,
  already invisible from inside. Snapshot an inside view
  with a copy of the folder whose index.json `interior` view is moved into a room: the dar's own view
  stands in its court, often behind the court tree.
- **Floors, stairs and roof** (prompt 49, `interior/floors.py`, `stairs.py` geometry, `mesh.stairs_mesh`): make
  the stairs' geometry one set of objects (`stairs.parts`, `well`, `treads`, `rails`) that the mesh draws and
  the tests and surveys check; `floors.overheads` and `floors.slab` are the same functions the drawing uses,
  so a headroom or crossing check measures what Blender shows. The walking line alone hides faults: the
  first survey passed every slab while 154 of 156 quick-capital slab cores (59 of 89 colonial) stood on the
  entry steps of their own door (the steps' 1.7 m width ran under the flights, the centre line between
  them); check the sides of wide steps too. Steep entry steps can have treads of 6 cm: sample every tread,
  not every 0.1 m. A survey copy of HEAD needs the whole tree (`git archive HEAD`, kits included), or the
  facade pieces differ and every "before" number is wrong. Flat roofs: pass a drawer to
  `building_tops(flat=...)` rather than copying `roof_mesh`; the roof rooms' walls join the walls' faces so
  their doors get holes, frames and leaves for free (`depths` of a roof opening: `walls["roof"]`). Slab edges
  must skip the lines where the floor below draws a wall face, or they z-fight with it. Open (plans of 46,
  not touched): old-town entry steps with treads under 0.2 m, steps clipped by a short or bent skifa, a few
  doors whose steps run into the newel cell (WORKLOG prompt 49).
- **Interiors in the viewer** (prompt 50, `tools/viewer/index.html`, `view.Interiors`): three.js turns global
  clipping planes off in the shadow pass (`WebGLClipping.beginShadows`), so a cut with
  `renderer.clippingPlanes` alone left the clipped roof casting its shadow over every room. The tile
  materials carry the same plane too (`clippingPlanes`, `clipShadows`, `renderer.localClippingEnabled`);
  proved by the depth programs' cache key (1 clipping plane) and by hiding every mesh above the cut (same
  picture). At golden hour (sun 14 degrees) most of a cut floor still lies in the shadow of its 1.3 m
  walls: that is right, noon shows the wall shadows plainly. Rays ignore clipping: filter hits above the
  plane. Open the new tab inside the click (`window.open('')`, then set its location): a tab opened after
  the server's answer is a blocked pop-up. The phone page must not probe `api/interior` (a 404 is a console
  error): `make_artifact` swaps `SERVER_API` to false. `before_after.py` copies the working tree's viewer
  into the before side on purpose, so a viewer-only prompt shows a mean difference of 0.00. `view.py` is
  build code for the build key (only `citygen/interior/**` is left out), so editing it makes the build
  stale: until `build --quick` runs again, the server's first interior plans the city again (3.3 s and a
  warning; 1.1 s after the build, then 0.15 s each). Scripts run outside the sandbox (browser checks) see
  another TMPDIR: keep them in `/tmp/claude-501`, not `$TMPDIR`.
- **Plan faults the walls reveal** (open items 47.1 + 48.1, `interior/plancheck.py`): ask the plan the
  walls' own question (`mesh.free`, the room less its walled neighbours grown by half a partition) instead of
  inventing rules: a strip 0.1 m deep beside each opening must lie in that free floor. Check the check first:
  survey `rooms.check` against `mesh.faults` over the whole city (script `h471_mesh.py`), then count both
  ways: "passes the plan check but the walls fault it" must be 0, "the plan check faults it but the walls do
  not" must be real (passages span whole edges, so only their run faced on both sides counts; `mesh.faults`
  tolerates slivers up to 0.15 m that are still plan faults). Most faults were hairlines: cell arms under the
  old 0.05 m2 trim threshold, a host wrapping a carved wc with a 5 mm wedge that "shared" 1.9 m with the
  couloir, so the door went onto the wedge. Fixes that looked general broke more than they fixed: a room-level
  arm trim after the plan (villa 115 -> 93: moved partitions into window zones) and letting the droj take
  every arm (whole ghorfas became landing): keep fixes where the geometry is made. A deeper opening zone
  (`front_keep`) fixed stair cells a sliver off a wall but put stair cells in front of street doors in a
  corner with a ladder (compact ladder warnings 1 -> 14): stair searches use it behind doors only. Slower
  searches: `stairs.surely_unclear` rejects hopeless squares at once, proved byte-identical by hashing every
  third house's rooms.json with and without it (a first version with a round buffer was not). Rounds 2-3:
  classify the failing doors by geometry before fixing (script `h471_cls.py`: palier, thin room, room arm,
  short piece): most were hair strips (0.2 m) of rooms along a U stair box or round a carved wc, and whole
  store rooms a hair wide; a skifa must not give away its strips (the bent entry broke, No. 203). A dar's
  plan can fail the court rule for reasons far from the skifa: replan it without the steps' room rather than
  patch the skifa planner. Relaxing an opening zone for stair placement (`zs(shallow=True)`) cut ladders but
  lost more passes than it won every time it was tried for villas and maisons. Round 4: measure before
  building a lead decision. The street door into the stair cell (B) cannot be built in the old town: the
  stair room is 2.35 m deep inside the facade and a cell holding a 1.74 m door with `clear` needs 2.54 m.
  Villa/maison roof ladders came from two plain geometry facts, found by printing the failing square: the
  wall's face lies a few mm off the 0.05 m search grid (so a "flush" square never was), and the U box
  moved 0.25 m onto the floor under the stair room; give the search flush positions after the grid (so
  passing plans keep their squares) and place the box off the stair room only when the newel then fits.
  A couloir 1.1 m wide leaves 0.95 m clear, under the 1.0 m run an end arch needs: 1.15 m fixed 5, 1.2 m
  broke more (rooms under their minimum). Round 5: retry rather than reserve: planning every house with the
  steps' strip among the opening zones would move cuts in passing houses; planning again only the faulty
  ones (and keeping the new plan only when `rooms.check` finds less) fixed 6 of 7 with no pass lost. A
  room on a lower level needed few changes because the mesh already draws each room's faces from `room.z`
  (raise `height` with it to keep the ceiling); the floor cap, the passage's threshold and its head (keep
  it over floor 0, or the next room has no face for its hole) were the only drawing changes. Print the
  depth that failed before changing a rule: the ladder's 0.05 m buffer took 0.6 mm under `steps_need`.
  Round 6: a new check costs passes before it gains any (the way-in check took 76 old-town houses);
  classify what it flags by what the entry room opens into and touches (`h471d_way.py`) and fix in layers:
  doors first (a chain of dry rooms to the court), then the program (no service on the only way), then
  type trades after the plan (kept only when no fault of a new kind appears: a plain fault count let a way
  fault be traded for a size fault). `rooms.neighbours` never sees the open court on floor 0 (the same-floor
  branch wins); use `pieces_between` for the court. Retry with a rule off only when the rule acted and
  faults other than the entry steps' remain, or every failing house is planned twice. The court seen from
  the street door was cheapest as a slide of the existing openings (`plancheck.bend`, the settle machinery)
  rather than a new skifa plan: 7 of 7. A viewer camera set through `window.citygen` must not call
  `controls.update()` itself, or the frame loop sees no change and draws nothing new.
  Round 7: a fix that removes a fault can remove a thing: the round 6 store trade left 9 houses with no wet
  room at all, which no check saw; count what a dwelling must keep (a wet room) across commits, add the check,
  then move the room (carve an end of another room after the plan, `program.carve_wet`) instead of dropping
  it. Print the polygon a failing door stands on: most villa/maison door and arch faults left were needle
  tips (a zero-width spike, area under 1e-6 m2, so area-based hair trims never see it) along a couloir; a
  corner-angle test (`cuts.despike`) on every spine room fixed 21 houses at once. Doors also need both rooms
  to reach behind them (`rooms.place(deep=)`), not only a long enough shared piece. The entry-steps retry
  (`keep_steps`) works for villas and maisons unchanged (3 of 5). Tiny one-floor villas with no chambre
  are a program limit (49 m2 for hall, salon, cuisine, chambre, sdb, wc): reordering the program only
  trades the missing chambre for a missing cuisine.
  Flats round 1: survey flats in parallel (a spawn pool of 7 processes, each loading the build once:
  `h471f_dump.py`, 3 min for slab + colonial with walls) and hash each rooms.json, so a speed change is
  proved byte-identical over the whole city (0 of 623) and a plan change shows its churn (won, lost,
  passing-but-changed). Run the walls on slabs too: 18 passing slabs had stair doors wholly under floor 0
  (a slope). Ask the search before the plan: 38 of 42 failing colonial blocks failed already in the spine's
  best variant, so fixes after the search could not help; its score also counted a blind cuisine the check
  never asks about. A flat entered on the box's corner (the nearest point to the landing's middle) got a
  0.8 m2 hall on the split line. Retries cost time on every floor of a failing building: remember per region
  whether they won anything below. Exact speed-ups that worked: test a partition only against zones across
  its line, remember tried cuts per region and `cuts.cut` per shape (No. 773 17 s -> 7 s, same bytes).
  Flats round 2: a partition in a window's zone is often geometry, not search luck: a 1.1 m couloir that
  ends at a 0.8 m window cannot keep both sides 0.3 m clear, so no variant passes. Repairing each variant
  before it is scored (trade the window bay between the way and the room, keep it only when the faults
  drop) wins where a repair after the search could not. Score only what the check asks (a flat's
  salle a manger is not asked).
  Flats round 3: a repair inside the search (`assign`) also changes which variant wins first, so passing
  flats churn (17 changed, strip rooms +14); the same repair after the search on the chosen plan changed
  no passing flat. Judging doors before `finish` (rooms and doors made, counted, taken away) told nothing:
  0 of 270 changed, the door faults appear only after `repair`, `connect` and `settle`, and reach before
  `connect` is noise (whole flats "unreached" that pass later). Tiny halls (0.1-0.9 m2) touch only the
  palier and one room: the hall is a program rule, so no merge helps; the search must make a real hall.
  Round 8 (houses): a repair inside the spine search changes which variant wins first, so passing houses
  churn and the guard rooms (blind or strip chambres) grow on the very same houses; the same repair only
  when no variant passed, plus a second plan only for houses the check still faults, changed 0 passing
  houses. Fresh draws are the cheapest general fix: plan a faulty house again with its streams' path +
  ("again", n) and keep the plan with fewer faults (11 old-town houses, 1-2 villas); skip faults no draw
  cures (tile spikes, no U stair, entry steps, a tiny program) or failing houses cost 4x. Guard every
  second plan with the quality measure (`layout.dim`), not only the fault count: a redraw happily trades a
  fault for a strip chambre. Compare the guard on the same houses (`guard.py cmp`) and, for newly passing
  houses, against their failing plans; totals over all passing houses grow with every house won.
  Round 9 (houses' ladders): measure a planned stair form before building it. Way (a), the newel open in
  the entry room over the street door, was coded and then removed: a newel's landing faces the stair
  room's door on every floor (3/4 turn per floor), so the quarter over the street door is fixed by the
  roof; at best it is the last quarter, 2.05 m over floor 0, and old-town street doors stand 2.1-2.7 m
  high over floor 0 (only the high-rise doors, whose entry steps then hit the pier, would pass). Way (b),
  a second newel from the top floor under the stair room (as villas do), won 4 of the 5 two-floor ladder
  houses at once. A keyword argument named like a local variable (`along`) is silently shadowed: the
  survey's hash diff caught 5 houses changed for no reason; always diff hashes, not only counts.
  Round 10 (the way in for modern homes): a new check also changes every retry that counts faults (the
  steps' retry, the tiny house, the sunken hall), so plans move for reasons far from the check; let those
  retries count without the new faults (`layout.plain`) and only the redraws and the check's own repairs
  count them. To compare against HEAD, extract the whole repository (`git archive HEAD | tar -x`), not
  only `citygen` and `styles`: a partial tree plans other houses (it read 168/583 passes for 170/588) and
  shows false guard growth on most houses. Doors first (a door from the reached rooms to the day room is
  enough for most villas), then type trades with a chambre on the way judged by the best of each round
  (taking the first improvement led into dead ends); upper floors failed because the search's first
  faultless variant put the couloir away from the stair box, and the variants that reach it are often
  darker: score the box (an arch's length on any side), break ties by dark rooms, and weigh a moved floor
  against the whole house planned without that choice. A whole block's `rooms.check` takes up to 0.8 s:
  judge a flat's doors by the wall checks of the floors they stand on.
  Round 11 (villas and maisons back to their bars): classify the lost houses by the room between the way and
  the room off it (`cls.py`: gap, hosts touching both). Most upper floors had one chambre wrapping the stair
  box between palier and couloir: carving a couloir-wide strip of it after the plan (the strip joins the
  couloir) won 7 maisons where every search change had made a chambre dark. Each refusal printed its reason
  first: the leftover chambre in two pieces (a hair beside the strip: let small scraps join the couloir), a
  couloir that already has a hole (round a droj: count holes, do not forbid them), a window on a scrap.
  Look at every won plan: a strip joined to its hall by a hair passed every check and the walls; a neck test
  (`buffer(-0.4)` pieces) is the guard. A droj is no passage: a second door off a newel's landing quarter
  crosses its steps (`stairs.landing_quarter`). Time: a fault no second plan cures should stop the second
  plans (survey which: "floor 0 has no cuisine" is cured, "the maison has no sdb" is not); remember
  `rooms.check` per plan state (pickle of the held state, md5) since the retries ask the same plan up to 7
  times; a pass found by a cheap repair should spare the expensive redraws, but compare its dark rooms with
  what the redraws find, or the guard grows (No. 580). A memo of `spine.cut_region` across second plans hit
  only 22%: not kept.
- **Courts in an existing city** (47.2 round A, `city/courts.py`): cut them as the last massing step and
  build the new footprint as `Polygon(old.exterior.coords, holes)`: a `difference` restarts the ring
  elsewhere and the street walls' draws on `rng("b", k)` would move. A court must stay clear of every
  party wall (else it is a notch, not a hole, and a neighbour's open-wall probe may see open ground).
  Prove "only the courted buildings changed" per building (footprint, fields, household, the dresser's
  placements) in HEAD and the tree, then the changed tiles' triangles and placements outside them: the
  only other change is the crowd, whose figures take a byte share of the whole tile (5 more people in two
  tiles). Search courts on a grid but test coverage on the exact dark polygon (footprint less the lit walls'
  `reach` buffer, its convex hull): grid cells missed corners (27 blocks still dark instead of 18). A
  half-diagonal cell margin cost a third of the maison patios; walls run along the frame, half a cell is
  enough. The narrow maison lots (7-9 m) leave no 3 m patio clear of both party walls: 193 of 486 deep
  maisons keep their dark back (a 2.4 m well or 2.0 m side rooms would still leave 112). Facade openings
  are cut through `walls["exterior"]` (`mesh.depths`): court walls of modern homes take that thickness
  (`plan_interior`), or every colonial court window read "the floor reaches into the wall".
- **The window check** (47.2 round B, `plancheck.windows`): measure a new check against HEAD's plans before
  coding (apply it outside the code on a whole-repository HEAD copy: colonial 13 -> 0, slab 215 -> 125, maison
  569 -> 208). Most blind rooms were not geometry but the spine itself: leftover cells typed chambre or salle a
  manger while blind, and a search that never counted them; scoring what the check asks and joining blind
  cells won 22 villas and 183 maisons at once. Scoring it costs time where no variant can light every room (a
  deep slab floor tries every variant: 3.4 times slower); stop a search early when only blind rooms keep its best
  from passing (`blind_cap`). A join with no cap made rooms over their `most`; a join that bends round a corner
  makes L strips: cap it and refuse strips. A planner change for the courts can help one layout and hurt another
  (court cuts: colonial strips down, maisons' cells beyond a 3 m patio blind): switch it by layout and survey
  both. A room with a hole (ringing a light well) is a plan the drawing hid: `interior_plans.py` painted the hole
  white over the court walls. Do not edit the code while a spawn-pool survey is starting: workers import the
  modules on their first job and may mix two versions; finish the run, then edit.
- **The floor-0 allee and the window limit** (47.1 + 47.2, flats helper, 3 November): print the core's place
  in the door's frame before fixing an entry: the 13 blocks whose floor-0 palier nobody reached all had a core
  slid 2.0-2.5 m along the door wall (to clear a court), so floor 0's couloir ran in from the core's own sides
  and the cafe or shop took the street door; widening the couloir to the door (11) and running a ladder core's
  landing along the wall to the door (2) fixed all 13, and the sample block No. 825 left `OPEN_472`. Count what
  a plan can reach before writing a planner: every lit room needs one window, so compare the windows each flat
  holds with the lit rooms its type asks (salon, cuisine, n chambres). Colonial: 458 of 2,049 flats hold fewer
  (S+3 188, S+2 206, S+1 64); on 240 of 1,223 floors the windows do not cover the flats' needs even in sum (135
  even as one flat per floor); only 62 of 270 blocks have enough in every flat (28 more by a split by windows),
  so no room planner reaches 257/270 with today's types, splits and windows. Slabs: 316 of 353 at most (bar 336).
  Measured outside the code: a type capped at the flat's windows less two (the check asking the same) moves
  colonial blocks 1 -> 2 only, faulty flats 1,737 -> 1,695: of the 1,591 window-feasible colonial flats only
  287 pass, the spine spends their windows on couloirs, halls and baths. Two planners were built, measured on a
  39-block sample and removed (kept outside the tree): rooms cut at every window pier along the spine's uncut
  bands, and a couloir round the court or `depth` m behind the lit walls (buffers of the lit wall faces). Kept
  per flat when the search's score plus a walk from the entry was lower, they lowered the flats passing (53 ->
  39): a spine plan that fails the search is still mended by the later stages (redraws with fresh draws, carves,
  type trades), a plan with no draws cannot be redrawn, so the search's score does not predict the final plan.
  Kept only when it scored 1 or less, none was kept: their best scores were 2-20 (rooms missing, the walk, a
  hall under its least, sizes). A planner must reach clean plans by itself before it can replace the spine.
- **Courts against a party wall** (47.2 houses round, `courts.against_for`): a narrow lot's court can stand
  against a party wall and stay a hole: leave the house's own wall (`own` 0.3 m) between it and the
  neighbour. The outer ring, the street draws and every neighbour's probe stay as they were; the interior
  storeys merge the court wall with the party wall (a notch in the floor, no sliver, while `own` + `snug` stays
  under two wall thicknesses), so the spine sees no hole: give it the footprint's courts (`spine.against`) for
  its court cuts, which also kept the guard from growing (36 -> 51 strip or dark rooms without, 34 with, on the
  court houses). The court's party-side wall stays blank (`_court_windows`), and the roof parapet becomes one
  band with two holes, `_coping`'s fallback: look at the parapet in a picture (its hole walls were drawn
  reversed). A grid mask cannot say "against this wall or 2.4 m away": enumerate rectangles in each party
  wall's frame, test walls by distance, and try the candidates in the order of choice a chunk at a time,
  smallest sizes first (Ain Chilel's plan 1.0 s -> about 1.4 s).
- **Count the windows before planning** (47.2 houses round 2): per failing house and floor, windows into home
  rooms against the program's least and the plan's lit rooms, and the spare ones (in ways and baths, second ones
  in a room) against the blind rooms. For Ain Chilel's maisons the windows bind only 10 of 131 failing plans; 59
  have spare windows enough, taken by couloirs and halls (patio houses: the couloir runs along the patio and takes
  its window) or doubled in one room. Local repairs on the spine's cells (join and halve, re-cut a pair) win
  little (5 houses), because the lit neighbour usually has one window and the blind room is a whole band away from
  the facade. The next win is a planner for patio houses that lays the couloir on the blind side (the party walls)
  and the rooms round the patio and on the street, judged by the houses it passes.
- **A repair run last keeps every passing plan** (47.2 houses round 2): a trade or merge that runs inside the
  first stages also makes some first plans pass that the redraw used to replace by better ones (the dark-room
  guard got worse on 4 houses); run it only in a last pass on plans that still fail, and passing plans stay
  byte-identical.
- **Coping rings** (3 November, `mesh/tile.py` `_coping`): a parapet band has two kinds of rings. The building's
  rings (the outline, and a court's ring, whose walls rise to z_top already) are the high side; the deck's rings
  are the low side and need a face looking at the deck. The band around a court has the deck *outside* its
  exterior ring, so there the hole is the high ring (until 3 November every court house, the old town's included,
  had its court coping sloped the wrong way). The fallback is not rare (about 9,600 bands in the full capital,
  mostly merged court bands and outlines with one more point than their inset). `add_walls` faces the right of the
  ring's direction: a clockwise hole (shapely `orient(sign=1.0)`) faces into the hole, a counter-clockwise exterior
  faces out. Prove facing with numbers (a point a hair in front of each triangle), not by eye; a 0.05 m step
  falsely flags walls in front of deck crumbs narrower than that (553 triangles in the full city).
- **Home kit pieces** (prompt 52, `interior/kit_old.py`): budgets of 10-50 triangles leave no room for bottoms and
  backs: `_prism` sweeps a (y, z) profile and skips edges marked None (the floor), `_box(skip=)` drops hidden
  faces. A lathe's UVs run round the axis, so a painted top needs its own planar disc (`_disc`), and a lathe is
  smooth only round its axis: weld it (`_soft`) where its profile must read smooth (the dress form showed
  bands). Texture seams: a band edge, stripe or hatch must be centred on the image edge or have a period dividing
  256 px. Fully metallic materials render black in the viewer (nothing to reflect): metals at 0.4-0.6. The kit
  sheet's 3.2 m walls hid whole rows of small furniture: a ready kit's walls stand 0.4 m over their piece. Check
  pieces with a throwaway z-buffer contact sheet first (about 2 s for 71 pieces, interpolated normals so smooth
  shading shows), then the browser; the lead's first look sent back six pieces a contact sheet showed plainly.
- **The type follows the bays; the bay planner judged by the whole check** (47.2 flats round E): count a flat's
  bays before planning (windows on one wall whose pier holds no partition clear of both are one bay) and let the
  type follow them (`program.flat_type`), the check asking the same of the finished flat. A planner that replaces
  the spine must be clean by itself (program, sizes, the search's faults, no blind lit room, every room against a
  way) and then pass the whole plan check: `layout.flat_bays` plans a faulty block again with the bay plans of
  its faulty flats only, keeps it when no passing flat fails, and replays the spine's cells of the others
  (`flats.spine_cells`): the spine's memo misses on a second plan, the regions come back with their vertices in
  another order (same shape, other WKB). The spine's bands uncut leave the couloir short (`cut_region` stretches
  it to the cells it cut): give `cut_region` the pier places (`piers=`) instead of cutting after it. Slab flats
  (rectangles, windows front and back) reach clean plans (233/353 blocks); colonial flats are 3-7 m deep L and U
  strips round the court, where a couloir beside a chambre needs 3.55 m and must turn the corners: the next
  colonial planner has to walk the ring.
- **Modern home kit pieces** (prompt 53, `interior/kit_new.py`): doors and drawers read when they stand 1.5-2 cm
  proud of a carcass whose front is a darker material (`worktop` behind kitchen doors, `plastic_grey` behind fridge
  doors): the gaps show as lines with no extra geometry. A row of books or goods is one textured box face whose
  UVs map exactly one image row onto one shelf space (`_row`: the material's texture_size v equals the row height);
  its top face samples the image's foot so it shows the items' colours, not the dark gap. UVs are meters divided by
  `texture_size` in the glTF writer: a "one repeat per rug" mapping must span texture_size, not 0..1 (prompt 52's
  rugs had it wrong). Things that rise over a piece's nominal height (the sink's tap) must be in its H, or the
  bounds test fails: give the piece its full H and set `top` to the working surface. A strongly transparent glass
  vanishes in a z-buffer contact sheet and nearly in the viewer: a glass part that must read takes a coloured
  glossy material.
- **An upper floor is a floor with a hall at the landing** (47.2 houses round 3): cutting upper floors with no hall
  let the couloir be any band piece; cut from a hall at the stair landing that becomes the couloir, the upper floor's
  way starts where a real house's does. Applied to every plan it changes most passing plans (193) and loses some:
  keep it as a last pass, gated by a cheap test on the plan in hand (the couloirs share no arch with the palier).
- **A first plan that takes the bay plans** (47.2 flats round F): a block planned twice costs a second plan; plan the
  faulty flats bay by bay in the first plan, chosen by the spine's own score (`flat_score` > 0), and keep the spine's
  cells so a bay plan the whole check faults goes back to them in the second plan, unchanged (a flat sent back
  without its spine cells is searched without the stacked plans of the floors below and comes out other: No. 1263
  lost). Taking every clean bay plan at once saves more time but changes 305 passing blocks: bay plans clean by
  themselves still fault the whole check by their arches and doors (not in the partition, narrowed) and by `nooks`
  growing the couloir; `bayplan.clean` should test those before it can be trusted alone. A dining room no window
  lights is better dropped than kept blind (the check asks none of a flat).
- **Furnishing rules** (prompt 54, `interior/furnish.py`): test a finished furnishing with the very rules that placed
  it (`Furnisher.why` replayed in placing order), or check and placer drift apart (the first check flagged
  mattresses and walk strips the placer allowed). Strict SPEC rules met real plans badly in three places: a walk
  strip from a one-door room's door to its middle forbids the toilet facing the door and the bed across the room
  (the reach test already keeps everything walkable), a door's swept square instead of its quarter disc blocks the
  corner beside the leaf, and a reach test on a room whose own floor has a neck narrower than the path never passes
  (judge against the empty room). An opening's (x, y) is the wall's centre (facade: the outer face): inner points and
  walk boxes start at the wall's face on the room's side (`mesh.depths`). Keep per-room piece lists and a per-storey
  STRtree for the free floor: the first slab took 16 s at full, then 5 s.
- **A plan the check passes is not always one a family would live in** (47.2 houses round 4): a couloir-wide link
  from the landing hall to the band made No. 974 pass with an upper floor that has no couloir at all (palier ->
  chambre, the others through the droj and one chambre after another). Look at the plan pictures of every house a
  new rule wins, and keep a guard for what the check does not ask (`off_landing(bare=True)`: no pass plan whose
  upper floor has no couloir on its palier). Tiny one-floor maisons need a program without a couloir (rooms off
  the salon), not one more cut.
- **Judge a plan by the rooms it will become** (47.2 flats round G): a check run on cells must see what the steps after
  it do to them. `spine.nooks` joins scraps to their neighbours (a 0.66 m2 couloir scrap made No. 1048's couloir 30.1
  m2, over its most 30.0, and every flat went to a second plan): run it on stand-ins (`bayplan.nooked`) inside
  `clean`. What cells cannot show: arches and doors, placed by `spine.doors` and moved by `plancheck.settle`; a test of
  the ways' joints on cells loses blocks the whole check passes. A roof newel's door goes where its square shares a
  side with the palier, not where it faces the roof door across a corner (`newel_rooms(door_to=)`, flats only).
- **Order decides small rooms** (prompt 54 round 2, `interior/furnish.py`): the piece that needs a whole wall or corner
  (bathtub, shower tray, the kitchen run) goes first, and the small ones slide from a wall's ends (`ends`), never from
  its middle. A run of units starts at a corner when its wall has no window, and each next unit tries beside, round
  the corner, then another corner. Try another place (`else`) before a smaller piece. A narrow wc or sdb whose door
  stands in the middle of a long wall cannot hold its fixtures: the planners should put that door near a corner.
- **The street door opens on the stair, whatever stair it is** (47.2 flats round H): a ladder well that the entry
  steps pushed along the door wall left the street door in front of a flat's hall (six slab blocks failed by that
  alone). Build the entry hall from the door, not from the box: the door's width plus `clear`, the steps' depth plus
  their landing, then join the palier. A sunk door is a different problem (the steps' head must land at the well).
- **A wet room's door by its corner** (47.2 flats round I, `plancheck.wet_corners`): move a narrow wc or sdb's door to
  a corner end of its wall, hinged on the corner side, as a last step that takes only places the plan's own `_fits`
  accepts: no check result changes, and the fixtures fit (slab rooms missing a piece 4.1% -> 2.3%). A full partition
  plus `clear` from the corner leaves a 1.5 m sdb 2 cm short of a 0.8 m tray: half a partition plus clear does it.
- **Furnishing design** (prompt 51, SPEC 6d): facts that shaped it. Furniture is interior-only: if its
  pieces went into `kit.make_kit`, every build would make them, the fingerprint would list them and their
  materials would need `[palette]`; as `home/<piece>` in `citygen/interior/` (out of the build key) no tile
  changes. `mesh/textures.py` and `kitsheet.py` are build code: new textile images live in `interior/weave.py`
  (`export.used_images` asks it first) and only the kit sheet's `kit=` hook touches build code (the key changes
  once, no output). The households of `city/life.py` hold members, wealth and trade only: children and elders
  are derived on a stream of their own. Rooms are small: a dar band is about 2.1 m deep inside (a doukkana
  0.8 m and a meida 0.7 m leave a 0.6 m walk), a maqsura about 2.4 m wide (a 1.5 m sedda leaves 0.9 m), a slab
  wc 1.2 m wide: placement must try smaller variants and test reach, not only overlaps. Slots are placed in
  density passes (all sparse first) and draw a fixed four numbers each before any test, so a higher density
  never moves a lower one's pieces and a new slot never shifts another. A lamp glows only when its room's
  facade window is lit, so inside and outside agree at night.

- **A repeating image must be even** (27 December): what is darker or odder than the rest comes back every few meters and reads as stripes or
  camouflage from 30 m. Keep detail inside a block, flatten everything broader (`textures._even`, `_calm`), uneven lengths, even tones.
- **Judge an image on a wall at three distances** (6, 30, 150 m) before a build: it takes seconds and shows the pattern no close-up shows.
- **Effect chains that share a depth picture:** `renderer.autoClear` wipes the depth of the target before every later step, although its material
  neither tests nor writes depth. Only the resting picture showed it, and pictures with `ui=0` never do: look at the real page too.
- **A path for a camera:** a line through streets is not a way. Let the walker rehearse it, look ahead, keep a distance, then relax it like a band;
  smoothing alone cuts corners through people and trees.
- **Tests of a worktree run in that worktree** (`cd` in a subshell): started from the project folder they import the old code there.
- **Fable for strategy** (27 December): give it pictures, numbers and one open question, write your own view down first, then compare. It saw what
  the makers did not: nobody had measured what a guest meets in the first minute.

- 27 December, a speed-up must be compared with the page **without** it, never with another state of itself: the lists of what the camera sees (`cull`) gave
  every piece of one material the places of another one with as many copies (giant windows and mattresses where trees stood). Two pictures of the
  sped-up page agreed perfectly, both wrong. `?cull=0` against the normal page, list by list, found 0 wrong of 7,793 after the fix. It was seen only because
  somebody looked at the very first picture of the walk in the big city: always look there first. And measure there: what the small city hides (9 tiles)
  the full capital shows (44 full tiles, 876,000 things), for example a hitch every 16 m of walking because one shadow map asked for all of them.

## Known weak spots

Tile weight: prompt 39 quantized tiles and dropped flat normals (densest quick tile 8.7 -> 4.7 MB,
full capital 11.1 -> 5.8 MB, all 168 full tiles 310 -> 171 MB); the 3.5 MB goal was relaxed by the
lead (welding flat vertices would break the AO normal pass and Blender/Godot smoothing). Prompt 41
showed that from the air most frame time is draw calls of the full tiles; since 24 December the viewer joins
the plain colors of each kit piece (`joinPlain`), a third of the draw calls are left and the next gain
would be the textured parts and the tile surfaces. Triangles from the air: 36.1 -> 9.8 million a pass since the light
models of 25 December (`lightGeometry`). In a souk they help less (25.2 -> 14.7, and hardly in time): a group is one kit piece in one
512 m tile, and the tiles round the camera count as near as a whole. Groups of 128 m would be the next gain there, and
from the air leaving pieces under a few dots out of the contact shading (High takes 50 ms, Fast 33). Several light tiles went over their per-prompt byte
budgets for reasons the lead accepted (estate windows, harbor and sea tiles, household re-rolls after
landmarks): CP4 should look at them together. Build time crept up again after CP3 (full capital
about 48 s -> 60 s by prompt 40; tests 20 s -> 29 s): CP4 should profile and win time back with
byte-identical output, as CP3 did. Headless snapshots (SwiftShader) draw lit window glass as grey
dots from afar and hide geometry within about 1 m above the sea: judge those in the GPU viewer
(the browser pane; `.claude/launch.json` has viewer entries, untracked). Since prompt 20.2 every dwelling in old towns,
villages, residential and suburb districts opens on a street, alley or impasse (full capital: 6,641
impasses, 160 km; none enclosed). The planner is 4.9 s slower for it (15.5 s on the full capital);
cutting several far-apart lanes per block per round would shorten the old town's 300 rounds.
Modern-estate tiles grew +20% to +37% in bytes with their windows (instances plus piece meshes); prompt 39
cut their instance data to 20 bytes per window (16-bit rotation, no SCALE).

## Checking the look without wasting tokens

- Best: Ali looks himself. Double-click `Open City Gallery.command` (`python -m citygen gallery`):
  every build under `output/` newest first, read live from the folder (new builds appear by
  themselves), each viewer at `/b/<folder with ~ for />/`; `citygen/view.py` `_GalleryHandler`,
  page `tools/viewer/gallery.html`. In the viewer: up/down arrows or W/S move, left/right arrows
  turn (yaw round the camera), A/D step, R/F look up/down (pitch, limited to 83 degrees), Q/E
  down/up, Shift faster, G walks at eye height on the drawn ground (props ignored). `python -m citygen view` opens one build
  (camera spots in the top menu, Night button, click a house). Or open the tiles in Blender:
  `/Applications/Blender.app/Contents/MacOS/Blender --python tools/blender_import.py -- output/bodjantouna-42/tiles`
- One command for a visual change: `python tools/before_after.py --view street` (last commit above
  the working tree, same camera, labelled, difference printed; 0.00 = identical). Options:
  `--ref`, `--cam x,y,z --look x,y,z`, `--kit-sheet --frame PIECE`, `--build-args`, `--no-build`.
  It needs the local web server (outside the sandbox). Both halves use the working tree's viewer.
  The viewer only clamps the camera above the ground once the view first settled (before, the
  camera height depended on tile load order, so snapshots of one world differed from run to run).
  `before_after.py --build-args` adds to `build --quick`: with `--out output/full` it replaces the full
  capital build there with a quick one (41 tiles); rebuild it without `--quick` afterwards.
- Claude takes at most two snapshots per task (`python -m citygen snapshot --view street`; views
  street = the boulevard, souk, aerial, top), then stops and asks Ali. On Ali's Mac `.venv` has
  playwright 1.56.0 because it matches the Chromium already in `~/Library/Caches/ms-playwright`
  (newer versions want a new download of about 250 MB). In a sandboxed Claude session the
  snapshot's small local web server needs local port binding: run it outside the sandbox, or set
  `sandbox.network.allowLocalBinding: true`.
- Every piece of the kit in one grid: `python -m citygen kit-sheet`, then
  `python -m citygen view output/kit-sheet`.
