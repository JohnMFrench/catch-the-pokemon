# Catch the Pokémon

A 120-second catching game for the browser. Janbob stands at the bottom of the
meadow and throws from his raised hand: pull the Pokéball back, let go, hit a
Pokémon, watch the ball wobble three times — it's yours. Built with Phaser 3.
No build step, no internet, no accounts.

## Play it

**As a website — the repo root is the site.** Upload/copy these five things and
it runs anywhere static:

    index.html  style.css  src/  vendor/  assets/   (+ .nojekyll for Pages)

**Offline, one file — double-click:**

    python3 tools/build_standalone.py     # -> dist/pokecatch.html

That build inlines Phaser, every sprite, the font and the code into a single
HTML file, so it runs straight off the filesystem: no server, no Wi-Fi, works
from a USB stick. It is a build artifact, not the thing that gets published.

**From source (better while editing):**

    ./start.sh            # serves http://127.0.0.1:8088 and opens a browser

Any static server works, e.g. `python3 -m http.server 8088`.

**On a phone or tablet on the same Wi-Fi:** run `./start.sh` and open the
"phone / tablet" address it prints, e.g. `http://192.168.1.162:8088/`. The
server binds all interfaces (`--bind 0.0.0.0`), so any device on your network
can reach it — only this folder is shared. Turn the phone sideways; portrait
shows a "turn your phone" screen instead of a squashed game.

No server at all? Airdrop/drop `dist/pokecatch.html` onto the phone and open it
with a browser (Android: fine; iOS: Files can preview HTML but blocks most
scripts, so the LAN URL is the reliable route on an iPhone).

## How to play

- The ball sits in Janbob's raised hand at the bottom of the screen.
- Press on it, drag **down / back** — the dotted arc shows where it will go.
- Let go to throw. Hit a Pokémon to catch it.
- **Or just tap a Pokémon** — the game aims and throws for you. It is the way in
  for a younger player, and it scores **25** instead of 100.
- Pull it **nearly all the way back** and the dotted arc turns **red**: that
  throw is too fast, the ball bounces off and the Pokémon says *Oof!*. The
  threshold is ~90% of a full pull, so only a hard yank bounces.
- Every fourth throw is a **Fast Ball**. It leaves your hand much harder, so the
  dotted arc is a lie — it shows where a normal ball would land and this one goes
  more than twice as far. Aim **short**: put the aim ring between you and the
  Pokémon. It turns green when the throw will actually connect, and the dots go
  red much earlier than usual because it only takes 52% of a full pull to make
  it bounce.
- A bad throw is not wasted: the ball **bounces off the grass** and comes back
  up, and each bounce takes the heat out of the throw, so a ball that has hit
  the ground can still catch. Pulling the sling the wrong way (up) fires it at
  the ground — and it comes back.
- `Esc` ends a round early.

Mouse and touch both work. On a phone, turn it sideways (there's a hint if you
forget). The Fullscreen button is bottom-right.

**iPhone has no Fullscreen API**, so on Safari the button cannot do what it does
on a desktop or on Android — iPhone Safari does not expose
`Element.requestFullscreen` at all (iPad Safari does, and can still refuse). Rather
than leave a dead control, the button detects the missing API and explains the
one route to a chrome-less game: Share → **Add to Home Screen**. Launched from the
Home Screen the page reports `navigator.standalone`, the
`apple-mobile-web-app-capable` / `status-bar-style: black-translucent` tags in
`index.html` drop the browser furniture, and the button hides itself because
there is nothing left to toggle. Two supporting bits matter there:

- `html, body { height: 100dvh }` — `100%` does not follow the URL bar as it
  collapses, so the canvas keeps a strip of itself under it.
- `env(safe-area-inset-*)` on the floating button, plus `viewport-fit=cover`
  already in the head, so it clears the notch and the home indicator.

The layout is unchanged on desktop: with the API present the button enters and
exits fullscreen exactly as before (verified both ways).

## Rules

| | |
|---|---|
| Round length | 120 seconds |
| Sling throw that lands | +100 |
| **Nice throw** — the aim ring is green (the throw will land on a Pokémon) | **+150** |
| **Fast Ball** — lands 2.25× further than the dots; aim short | same points |
| Tap a Pokémon (auto-aim) | +25 |
| Pokémon on screen | up to 4, standing still |
| Pokédex | 94 species to find; caught ones stay caught |
| High scores | top 10, saved in the browser (`localStorage`), with a name — every run is its own row, so the same player can appear more than once |
| New record | beating the best score on the board banners the results card with the old number |

Score and Pokédex are per-browser-profile. Nothing leaves the machine.

**The end-of-round card does not put the cursor in the name field.** The name you
used last is loaded as the *placeholder*, so the usual visit is "tap Save and
play again" — and on a phone, focusing a text field slides the keyboard up over
half the game for a name that is not being changed. Focus goes to the card
instead, which still announces the dialog to a screen reader; `Enter` saves the
remembered name, and tapping the field (or Tab) puts the cursor in it when a new
name really is wanted. When the score does not make the board, the form is not
shown at all and `Enter` does nothing.

## Files

    index.html              page shell + results card (DOM)
    style.css               page, card, buttons, portrait-phone hint
    src/game.js             the whole game (scenes, sling, scoring, storage)
    src/roster.js           which Pokémon can appear
    assets/background.jpg   the hand-drawn meadow (1920x1080, from assets/custom)
    assets/player.png       Janbob, the player: cut from
                            assets/custom/img/player.jpg by tools/build_player.py
    assets/janbob_name.png  the handwritten name off the same sheet (menu only)
    assets/types/<type>.png    8 type badges (64px, alpha) cut from the PokeAPI
                               Generation IX type nameplates, by build_type_badges.py
    assets/balls/<name>.png    the four hand-drawn balls (320px, alpha), cut from
                            assets/custom/img/pokeballs.jpg by tools/build_balls.py
    assets/pokemon/<id>.png 94 sprites, 320px, from the PokeAPI sprites repo
    assets/fonts/Fredoka.ttf  chunky rounded UI font (SIL Open Font License)
    vendor/phaser.min.js    Phaser 3.90
    tools/build_standalone.py  inlines everything -> dist/pokecatch.html (offline)
    tools/verify_site.py    pre-deploy check: every referenced asset exists
    .nojekyll               tells GitHub Pages to serve the folder as-is
    start.sh                local dev server

## The background

`assets/background.jpg` is the crayon drawing from `assets/custom/img/`
(source kept untouched there). It is drawn full-bleed behind every scene.

To use a different drawing, drop it in and rebuild:

    convert your-art.jpg -resize 1920x1080^ -gravity center -extent 1920x1080 \
            -quality 82 -strip assets/background.jpg
    python3 tools/build_standalone.py

If `assets/background.jpg` is missing the game quietly falls back to the
meadow drawn in code (`drawMeadow()` in `src/game.js`), so it never breaks.

## The ball

`BALLS` at the top of `src/game.js` lists the hand-drawn balls and doubles as the
rotation order (see above). `BALL_SIZE` (84) is the sprite frame on screen — the
drawings have paper margins baked in, so the ball itself is a bit smaller than
that number.

The sprites are cut from photos of the crayon sheets by `tools/build_balls.py`
(needs opencv/numpy/pillow, `uv pip install` them or use the project `.venv`):

    python3 tools/build_balls.py                  # the three-ball sheet, named by hue
    python3 tools/build_balls.py --src assets/fastball.jpg --count 1 --name fast

A one-drawing sheet is found by its **pigment**, not by `marks()`: on a big sheet
the paper's own shadow and the table are dark enough to pass as ink and are the
biggest blobs in frame, so the crayon is the only reliable thing to look for.
`--name` exists because the hue guess calls the Fast Ball "orange", and there is
already an orange one. If `assets/balls/` is ever empty the game draws its own
ball with Graphics instead, so nothing breaks.

## Ball rotation

Four balls. Three of them are **cosmetic**: poké, great and master all throw the
same and score the same `pointsPerCatch`. The **Fast Ball is the exception** —
see below.

- The ball in hand cycles **poké (orange) → great (blue) → master (purple) →
  fast (orange/yellow with the black Y) → poké …**, advancing one step per
  throw, and the new ball appears when the thrown one lands.
- The ball in flight keeps the look it was thrown with; the swap happens in
  `resetBall()`, never mid-air.
- Each round starts on the Poké Ball (`ballIndex = 0` in `GameScene.create`).
- Cycle order is the insertion order of `BALLS` in `src/game.js`; delete a key
  and that ball drops out of the rotation, art or not (load failures are
  filtered out at startup).
- If `assets/balls/` is empty the game falls back to one Graphics-drawn ball.

To make one of them worth extra points later, that is the only place to touch —
`finishCatch()` currently adds `CFG.pointsPerCatch` regardless of `ballName`.

## The Fast Ball

`BALL_TRAITS` in `src/game.js` is where a ball stops being cosmetic:

    const BALL_TRAITS = { fast: { power: 1.5, bounceAt: 0.52 } };

`power` multiplies the launch speed only. The dotted arc and the crosshair are
still drawn for a **normal** ball, so a Fast Ball lands 1.5² = **2.25× further
than the dots say**. The player's job is to aim short — between Janbob and the
creature — and let the ball make up the distance. Two things make that a rule
rather than a guess:

- **Green means "this throw lands".** The nice-throw test is judged on the arc
  the ball in hand will actually fly, not on the arc the player is looking at.
  So with a Fast Ball in hand the ring only goes green when the crosshair sits
  *closer to Janbob* than the creature is — the green ring is the game telling
  you to throw softer and let the ball do the rest.
- **Less tolerance for a hard throw.** `bounceAt` is the share of a full pull
  that makes that ball bounce, so the tolerance is stated in the unit the player
  feels. Plain balls sit at 0.81 (that is `CFG.bounceSpeed`, 828 of a 1020 full
  pull); the Fast Ball sits at **0.52** — a fifth tighter than the 0.65 it landed
  on when its speed was only +25%, because at +50% it takes so little pull to
  reach a creature that the "too hard" line has to stay clearly below the pull
  the game wants. Past that the dots turn red and the ball bounces off with an
  *Oof!*. `ballBounceSpeed()` does the conversion, per ball, so raising a ball's
  `power` no longer silently moves its tolerance with it.

Tap-to-throw still lands: `aimPointFor(pk, power)` solves the throw the ball in
hand will actually make, so the auto-aim is never short. Tap throws stay
excluded from nice throws, Fast Ball or not.

## Janbob, the player

`assets/custom/img/player.jpg` is a photo of the crayon drawing of **Janbob**,
the kid you play as. He stands at the bottom of the meadow in every round, and
the ball you throw is the one in his raised hand.

`tools/build_player.py` turns the photo into a game sprite:

1. the sheet was photographed on its side → rotate 90° so he stands up
2. warm indoor light → one global per-channel white balance (same as the balls)
3. the white face is paper → alpha is the drawing's own silhouette, gaps closed
   and enclosed paper filled, so his face stays opaque
4. the handwritten "Janbob" next to him → a second cut-out, used on the menu

Both come out as palette PNGs (40 KB and 18 KB) so the single-file build stays
small. Rebuild with:

    .venv/bin/python tools/build_player.py --preview /tmp/janbob

The cut is anchored on his **right hand** (screen left) — the one he throws
with — and the script prints that point as a fraction of the sprite:

    sprite 440x520  hand x=0.250 y=0.252

`JANBOB_HAND` in `src/game.js` holds those numbers, and the sprite's origin is
set to them, so the ball is pinned to his fingers no matter how he is animated.
`CFG.launcher` is that same point: the throw, the dotted arc and the resting
ball all start at his hand. If you re-cut the art and the printed line changes,
update `JANBOB_HAND` to match or the ball will slide off his hand.

If `assets/player.png` is missing the game falls back to the old sling pad and
draws no character, so nothing breaks.

## Maps

Picked on the menu before the round starts; the choice is remembered in
`localStorage` (`pokecatch.map`) and the round is played entirely from that
map's creature pool. The map name sits in the HUD under the score.

The picker is a **table on its own card**, down the right-hand side: one row per
map, name on the left and the map's types as **badges** on the right — a round
disc in the type's own colour with its white glyph, cut from the official type
nameplates by `tools/build_type_badges.py` (a 200x40 plate is far too wide for a
row, and its word duplicates the label). The chosen row is highlighted in
yellow. It replaced a row of six pills (14 px text over the busiest part of
the drawing) when the sixth map arrived, and it is easier to read at arm's
length on a phone. Up/Down arrows move the selection, so the menu is playable
without a pointer. The menu mascot that used to bob on the grass is gone - it sat
exactly where the card goes, and the menu reads calmer without it.

    Ground & Sky   32 species — normal and flying, plus whatever no other map claims
    Rocky Hill     15 species — rock and ground, Onix through Camerupt
    Blue Sea       15 species — water, Squirtle through Quaxly
    Dark Path      13 species — dark, Umbreon through Zoroark
    Fiery Volcano  21 species — fire, Charmander through Fuecoco
    Electrical Storm 13 species — electric, Pikachu through Togedemaru

A species belongs to **every** map whose types it has, decided by
`mapsForTypes()` in `src/game.js`. A dual type is therefore at home in both: a
Water/Flying Gyarados turns up at sea *and* in the sky, and a Rock/Flying
Aerodactyl on the hill *and* in the sky, and a Fire/Rock Magcargo on the volcano
*and* the hill. Anything no map claims (electric, grass, and the rest) falls back
to the default map, which is what keeps the Pokédex fillable — a strict "normal and flying only" default would have made two
thirds of the roster uncatchable.

Each map draws its own sheet photo through `tools/build_bg.py`, which rectifies
the paper out of the photo, white-balances on the unpainted paper, and crops to
16:9:

    python3 tools/build_bg.py --src assets/rocky-hill.jpg --out16 assets/rocky-hill-16x9.jpg --bias 0.2
    python3 tools/build_bg.py --src assets/blue-sea.jpg   --out16 assets/blue-sea-16x9.jpg   --bias 1.0
    python3 tools/build_bg.py --src assets/dark-path.jpg  --out16 assets/dark-path-16x9.jpg  --bias 0.40
    python3 tools/build_bg.py --src assets/4453.jpg --shift 0.05 --out16 assets/fiery-volcano-16x9.jpg --bias 0.15
    python3 tools/build_bg.py --src assets/4452.jpg --bent --paper-level 210 \
            --fit --out16 assets/electrical-storm-16x9.jpg

`--bias` is how much of the crop's lost height comes off the top: 0 keeps all the
sky, 1 keeps all the ground. Every sheet is roughly 1.1–1.3:1 against a 1.78:1
canvas, so about a quarter of the height has to go somewhere.

**Dark Path is drawn the other way round from the meadow**: a landscape sheet with
the brown path running top to bottom through the middle and the black scribble and
trees on either side. That is the way it was photographed as well, so it takes
**no `--rotate`** — the stored pixels are already upright. The file does carry an
EXIF orientation tag of 6, which would turn it a quarter turn; the tool reads
pixels through PIL rather than `cv2.imread` for exactly this reason. If a sheet
ever really does need turning, the fix is `--rotate`, never trusting the tag.

Because the path runs vertically the crop cannot take a band across it: it keeps
the full width and gives up 26% of the height, 0.40 of that from the top. Both
tree crowns and the top of the path survive; what goes is the bottom of the
foreground forest.

That sheet also needed a detection fallback. On a drawing this dark the biggest
run of bright paper is a white gap *between* crayon strokes, not the sheet — the
component pass finds only 33% of the frame, under the 45% threshold. The fallback
walks the outermost pale pixel of every row and every column, fits a robust line
to each of the four edges, and takes the corners where neighbouring lines cross.
It exists because the earlier plain bounding box could not follow the sheet's
photographed keystone (wider at the bottom): it left a strip of the wooden table
down the left edge and shaved about 100 px off the bottom of the drawing.

The volcano (`assets/4453.jpg`, the straighter of two photos of the same sheet)
runs at **0.15**, nearly top-aligned: the sheet is 1.26:1, so the crop's whole
loss comes off the bottom and the drawing keeps its sky, the smoke clouds and the
full crater with the lava. The cone runs off the bottom edge, which is what the
child drew — the mountain fills the sheet. At 0.45 and above the smoke clouds
start to be sliced; at 0.75 the crater itself is cut.

`--shift 0.05` (new with this sheet) is the horizontal cousin of `--bias`: it
drops 5% of the sheet's width off the **left** and lets the 16:9 crop scale back
up, so the picture slides left and magnifies by 5.3%. That sheet rectified with
about 10 px of bare paper down its left edge, and the rim trim would not take it
(it never ran past half a column). Sliding the sheet is the honest fix - nothing
is retouched, the paper edge simply leaves the frame.

**Electrical Storm is a bent sheet**, and that breaks the perspective quad in a
way the earlier sheets never did. A quad can only be exact at four points, so
where the paper bows outward it keeps a sliver of the wooden table, and where it
bows inward it shaves paper. `--bent` fits each of the four edges as a robust
polynomial instead of a line and unwraps the sheet with a **Coons patch**, so the
real paper boundary lands on the frame edge along its whole length. What the
unwarp still cannot reach — the few pixels where the paper rolls into shadow —
is painted out with the sheet's own paper colour (`remove_table`): the table is
the only dark *warm* thing in these photos, so low `L` with `a` and `b` both
above neutral finds it, and only blobs that touch the frame border are touched,
so a dark shadow inside the drawing is left alone. Crop bias is 0.0: the storm
keeps the yellow ring, the orange bolts and the top of the rain, and gives up the
bottom of the blue lines, which run off the sheet anyway.

**The storm is framed by `--fit`, not by eye**, because framing it by hand kept
leaving an empty side. These sheets do not fill their paper: the child works in
the middle, and the margin photographs as white. `--fit` builds a mask of the
crayon itself (pigment or ink, as against paper), then searches every 16:9 window
and takes the densest one that still keeps `--fit-keep` (0.72) of all the crayon
on the sheet. The frame is chosen by the pencil marks, so a bare paper edge — or
a third of the frame of nothing, which is what the right-hand side had — cannot
happen. Numbers for this sheet: 12.0% of the frame was crayon before, 16.1%
after, and no edge is brighter than the middle any more (a bright edge is what
bare paper looks like).

`--shift-y`/`--zoom`/`--anchor` still exist for when a sheet needs nudging by
hand: `--shift-y 0.10` drops a tenth of the height off the top (the vertical twin
of `--shift`), and `--zoom 1.10 --anchor br` closes in while holding the
bottom-right corner still — holding a corner means the **top and the side away
from it** leave the frame. `--zoom` is magnification, so 1.10 is "10% closer".

`--paper-level 210` (default 228) is the other half of making a very pale sheet
usable: the same white balance, just mapped to a softer off-white, so yellow
electric sprites have something to stand against without dulling the crayon
colours. It scales the whole sheet, so the child's colours keep their
relationship to each other.

The hill runs at 0.2: sun, peak and rocky ground all survive. The sea runs at
**1.0**, bottom-aligned, because anything less sliced the tops off the waves —
the sea foreground is the point of that drawing, so it won. What it costs is the
sun: at 1.0 only the bottom of its rays shows at the top edge. A vertical squash
that kept both would have flattened the picture by roughly 28%, which looks worse
than losing the sun. These numbers were picked by eye from side-by-side crops, so
re-check them if a sheet is redrawn.

Because the drawings put their ground at different heights, the band Pokémon
spawn in belongs to the map (`field:` in `MAPS`), not to one global value:
294–430 on the meadow, 226–366 on the hill, 234–364 on the sea, 226–366 on the
dark path, 230–372 on the volcano, 220–360 on the storm. The non-meadow maps sit deliberately high —
"up towards the top of the screen", not "standing on the horizon", so the horizon
line is not a constraint on where they appear. On the dark path that puts the
creatures up in the tree line, above the point where the path widens; on the
volcano they sit on the upper cone, clear of the lava at the crater.

Within that band the spawn slot matters too. The playfield is split into four
columns and each spawn takes a free one, so nothing lands on top of anything
else; the two columns nearest the middle of the screen draw from the upper 62%
of the band and the outer two from the lower 62%. That keeps the inner pair above
the throwing line — the ball only has to travel 84 px from a sprite's centre to
hit it, and an inner Pokémon sat level with an outer one used to be in the way of
a perfectly good throw. The bands overlap in the middle so a row of four still
reads as scattered rather than as two shelves.

Grey rock creatures on a grey mountain vanished into the art, so every Pokémon
now gets a cream glow outline (Phaser FX, WebGL) plus a soft halo behind it (the
fallback when FX isn't available).

## The Pokédex

Menu → **Pokédex** → tap any Pokémon for a full-screen entry, drawn as the
device itself: red body, blue lens, cream screen. Each entry has large art, type
chips, real height and weight (pulled from PokeAPI), the date you first caught
it, and two facts — one from the games, one real-world science tied to the same
idea: electric eels for Pikachu, spider silk for Scizor, owl feathers for Rowlet,
keratin for Litten, invasive species for Gyarados.

Anything not caught yet opens as a silhouette: "Catch it to unlock this entry!",
and its facts stay hidden.

Facts live in `src/roster.js` beside each species (`dex:` = in-world, `real:` =
real world), so adding a Pokémon means adding all of its data in one place.
`tools/dexdata.json` keeps the height/weight/types that came back from PokeAPI.
The entry screen is the `DexEntry` scene in `src/game.js`; first-catch dates are
stored in `localStorage` under `caughtAt`, keyed by species id.

## Sharp text on any screen

The game lays out at 1280x720 whatever the display, but the canvas behind it is
not 720 rows of pixels on a HiDPI screen. `DPR` in `src/game.js` is the device
pixel ratio, capped at 2; the canvas is created at 1280·DPR × 720·DPR and every
scene calls `crispCamera()` first thing in `create()`, which zooms the camera to
`DPR` and centres the 1280x720 world on it. Text is rasterised at the same ratio
(`resolution: DPR` in `label()`), so glyphs are drawn at 2x instead of being
stretched. World coordinates are unchanged, which is why every layout number in
that file still means what it always meant.

Without it the whole game is a 1280x720 image scaled up to the screen and every
glyph is smeared by that upscale. Measuring the same map table at 2x: 0.2% of
pixels sat on a strong edge before, 1.5% after, with the 99.5th-percentile
gradient going from 51 to 144 — that is the difference between "soft" and "read".

The one trap: with a zoomed camera `pointer.x/y` are **canvas** pixels, not world
ones, so the throw code uses `pointer.worldX/worldY`. A drag read from `x/y` came
out twice as long as the finger moved and hurled every ball at full power.
Interactive zones hit-test through the camera, so they need no change.

## Tuning

The knobs are the `CFG` block at the top of `src/game.js` — no magic numbers
buried in the logic:

    roundSeconds   120     length of a round
    pointsPerCatch 100     score per catch
    maxOnScreen    4       how many are loose at once
    spawnDelay     900     ms between spawns
    hitRadius      58      how forgiving the hit test is (with ballRadius 26)
    maxDrag        170     pull length for a full-power throw
    launchK        6.0     pull distance -> launch speed (170*6 = 1020 max)
    bounceSpeed    828     launch speed that bounces instead of catching (~81%)
    tapPoints      25      what a tap-to-throw catch is worth
    groundY        682     grass line the ball bounces off
    bounceDamp     0.68    share of speed a bounce keeps (tuned to reach the band)
    bounceFriction 0.88    share of sideways speed a bounce keeps
    fieldTop       294     highest a Pokémon can spawn (5% of screen above 330)
    gravity        340     arc of the ball
    spriteSize     142     base on-screen size (farther up = smaller)
    janbob.height  200     how tall Janbob stands (his hand anchors the ball)
    launcher       W/2,560 where the ball is held and thrown from

Easier game for small hands: raise `hitRadius`, lower `gravity`, raise
`maxOnScreen`. Harder: the other way.

## Adding a Pokémon

1. Pick a National Dex number, say 133. (`assets/pokemon_list.txt` is the
   shortlist of names to draw from when adding a batch - seven of the nine in
   it were already in the game.)
2. Download
   `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/133.png`
   into `assets/pokemon/133.png` (resize to 320px wide to keep the file small).
3. Add `{ id: 133, name: 'Eevee' }` to `src/roster.js`.
4. Rebuild the single file: `python3 tools/build_standalone.py`.

Order in `roster.js` is the order of the Pokédex grid, so keep it roughly by
generation.

## Not in v1 (on purpose)

- **Sound.** Nothing yet — no music, no effects. Easy to add with Phaser's
  audio manager once there are actual files.
- Flee timers, per-species catch rates, different ball types, combos.
- Per-species scoring (currently flat 100 so the maths stays obvious to a kid).

## Publish on GitHub Pages

The repo root is the site — no build step, no staging copy, nothing to keep in
sync. Pages serves `index.html`, which pulls `style.css`, `src/*.js`,
`vendor/phaser.min.js` and (at runtime) every file under `assets/`.

Before pushing, check the asset graph:

    python3 tools/verify_site.py      # every roster/ball/background file exists

Then, one time:

    git init -b main && git add -A && git commit -m "Catch the Pokémon"
    gh repo create catch-the-pokemon --public --source=. --remote=origin --push
    gh api -X POST repos/<user>/catch-the-pokemon/pages \
        -f 'source[branch]=main' -f 'source[path]=/'

Site: `https://<user>.github.io/catch-the-pokemon/` — a minute or two after the
first push. `gh api repos/<user>/catch-the-pokemon/pages` shows the build status.

Why the split matters: the page itself is ~2 kB, CSS 5 kB, game code ~55 kB,
Phaser 1.2 MB (cached by the browser after the first load), and the art loads on
demand — 94 sprites at ~50 kB each plus the crayon background at 525 kB. One
6.3 MB file meant a long blank screen on mobile; this way the title screen is up
in about a second and the loader bar covers the rest.

Pages deploys from the branch, so any push to `main` republishes. `dist/` is
git-ignored: it is the offline single-file artifact, not part of the site.

⚠ **Before publishing:** this is a fan project using Pokémon sprites and names
(see Credits). Pages on a free GitHub account is a public site, so publishing
means a Pokémon fan game on a public URL under your name. That is your call, not
something the code can decide. If you would rather keep it private, play over
the LAN with `./start.sh` or hand someone `dist/pokecatch.html`.

## Credits / licence

Pokémon and Pokémon character names are trademarks of Nintendo, Creatures Inc.
and GAME FREAK inc. Sprites come from the [PokeAPI sprites
repository](https://github.com/PokeAPI/sprites). This is a fan project for
personal use — please don't publish it or sell it.
