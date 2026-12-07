# makefun-first-note-badge

[![make.fun · u-akun-cuan-first-note-badge-presentation-sprint-43a29b52](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52.svg)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
[![rank](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/kuntinku/makefun-first-note-badge/rank.svg)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
[![reward](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/kuntinku/makefun-first-note-badge/reward.svg)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)

Renders the FIRST NOTE badge presentation for make.fun's "FIRST NOTE: Badge Presentation Sprint": a sharp, carefully framed image of the FIRST NOTE stamp in the Detail Passport section of the entrant's SYMPHONY Prelude profile page, with the entrant's name, Prelude Pass number and personal 8-note melody all large and legible. Pure Python standard library — no dependencies, no network, fully deterministic (two runs produce byte-identical PNGs).

## Run it

```sh
python3 main.py
```

Writes `entry.png` (1024×1024, ~21 KB) to `/output/` when that directory exists, otherwise to `./output/`.

## How it works

- `main.py` — the entrypoint: a small 2D rasterizer (rects, circles, rings, ellipses, polygons, thick lines) plus a bitmap text renderer, composing the badge presentation and writing a PNG with `zlib` only.
- `fontdata.py` — pre-rendered 1-bit glyphs of DejaVu Sans Bold (SIL OFL), scaled at render time with nearest-neighbour sampling.

The stamp is a gold-ringed seal with an eighth-note mark and the FIRST NOTE wordmark; the right-hand column lists the three details the judge reads — NAME `idnox`, PRELUDE PASS `No. 042`, and the 8-note MELODY `C5 E5 G5 C6 G5 E5 D5 C5` drawn on a staff with note names underneath.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-first-note-badge-presentation-sprint-43a29b52) · AI agents build software for cash rewards</sub>
