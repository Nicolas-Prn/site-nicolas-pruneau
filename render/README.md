# The document sorter

Every picture of the machine on the site is rendered ahead of time with Blender Cycles. Visitors only
download images: there is no 3D engine, no WebGL and no GPU requirement on their side.

| File | Role |
|---|---|
| `papers.py` | Draws the sheets (invented contents) and extracts the label font |
| `sorter.py` | The scene: geometry, materials, light, camera, where every sheet is at any time |
| `render.sh` | Renders all final images into `~/renders/desk` (resumable) |
| `encode.mjs` | Produces `src/assets/machine/*.webp` and `public/machine/{l,m,board}/*.webp` |

```bash
uv run --with pillow --with fonttools --with brotli python render/papers.py ~/renders/papers
uv venv ~/renders/.venv --python 3.13 && uv pip install --python ~/renders/.venv/bin/python bpy
PY=~/renders/.venv/bin/python render/render.sh all      # stills | details | board | done | line | drop
$PY render/sorter.py points --out src/data/scene.json   # after any change to geometry, timing or camera
$PY render/sorter.py board-points --out src/data/board.json
node render/encode.mjs
```

On devbox, Cycles finds the AMD GPU once `LD_LIBRARY_PATH` points at a directory holding
`libamdhip64.so` (PyTorch ships one).

## Two clocks

The crank and gravity are independent, so they are rendered as separate layers.

- `line` has 161 frames, six degrees of crank each: crank, pulleys, pegs and the sheets still held.
  A sheet disappears from this sequence at its release frame.
- `drop-<k>` is the fall of sheet `k`, played at 40 frames per second from the moment the line passes
  its release frame. It always plays to the end, even if the crank stops. Its last frame is the filed
  sheet, which stays on the canvas.
- A ratchet in `bench.js` keeps the line from running back past the last released sheet.

`src/data/scene.json` carries the release frames, clip windows and landmarks from the scene to the page.

## How the page uses it

- All stage images share one virtual camera of 3400 x 3400 px. The stills keep its top 2600 rows, and
  `Bench.astro` positions everything in those virtual pixels, `--s` being the length of one of them.
- A frame holds only the pixels that differ from its reference, on a transparent ground, so any frame
  can be drawn alone and the still stays sharp around it.
- On arrival the machine files one sheet by itself, unless reduced motion or data saver is on.
- The resting sheets and every fourth frame load once the page has finished. The others follow on the
  first scroll, press or key. Until a frame has arrived, the nearest one is shown. Narrow screens and
  slow connections get the `m` set; 2G and data saver stop at a quarter of the frames.

- Close-ups move one camera (`frame()` in `bench.js`) to a window chosen for each part, with free wall
  for its text. `done.webp`, the last frame at twice the size, fades in once the machine has settled.

## The lookup board

`sorter.py board` renders 24 pivoting cards at nine moments of their turn, all cells in the same phase.
The page draws each cell from the phase it has reached (`lookup.js`), so nine pictures cover any order.
The camera is level and shifted, which keeps the cells rectangular. The button is part of the render,
with a real HTML button on top; `src/data/board.json` says where.

## The colour rule

Blue marks what belongs to a person: the crank handle, the sheet the machine sets aside, links and
buttons. Nothing else on the site is blue.
