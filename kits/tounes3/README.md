# Tounes Rush kit 3

Animals, plants of the Medina and goods from Ali's game **Tounes Rush** (Opus line, version 19, 24 December 2026), at real
size: donkeys with mint baskets, goats, a sheep with a bow, hens with chicks, a rooster on a crate, dogs, a tortoise, a cat
on a cushion, a cat family in a flower pot, a peacock, a gull with a bambalouni; basil pyramid, banana, pomegranate, lemon
fan, fig tree in a jar, bougainvillea on a bicycle, roses in a copper cauldron; candles, slippers (balghas), octopus pots.

Made by `tools/tounes_kit.py PLAY.html tounes3` (it runs the game's own builders in node and only reads the game).
Where each stands, in `styles/maghreb.toml`: the roles `door_animal`, `roof_animal`, `roof_animal_colonial`, `cat`, `pot`,
`planter`, `souk_cart`, the `[[souk]] ground` lists; how often: `[dressing.animals]`.
To leave them all out, take "tounes3" from `[build] kits` in `citygen/defaults.toml`.
