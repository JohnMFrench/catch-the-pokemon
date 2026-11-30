# Notes for the next session

State of the game as of the end of the previous one. Read this before touching
anything; the README is the player-facing doc, this is the working doc.

## Where things are

    ~/pokecatch                  repo root IS the published site
    https://johnmfrench.github.io/catch-the-pokemon/
    http://192.168.1.162:8088/   dev server (python3 -m http.server 8088 --bind 0.0.0.0)
    dist/pokecatch.html          offline single file (gitignored, ~11.6 MB)

    index.html        shell, meta tags, results overlay, iOS fullscreen panel
    style.css         overlay scrims, results card, safe-area rules
    src/game.js       all scenes + tuning (~1780 lines)
    src/roster.js     94 species, order = dex grid order
    tools/build_bg.py      photo -> rectified 16:9 backdrop
    tools/build_standalone.py
    tools/verify_site.py   asserts every referenced asset exists
    assets/*-16x9.jpg   one backdrop per map

## What is in it

- 6 maps, picked from a table card on the right of the menu (name + type badges,
  Up/Down work too), remembered in `localStorage['pokecatch.map']`:
  ground (meadow), rocky, sea, dark, fire (volcano), electric (storm).
- 94 species; pools are **ground 32 / rocky 15 / sea 15 / dark 13 / fire 21 /
  electric 13**. The storm's 13 = Pikachu, Raichu, Zapdos (already in) plus ten
  added for it: Voltorb, Electrode, Electabuzz, Jolteon, Ampharos, Manectric,
  Luxray, Electivire, Emolga, Togedemaru. Emolga (Electric/Flying) also joins
  the sky.
  The volcano's 21 = the 11 fire species that were already in (and had been
  falling back to the meadow) plus ten added for it: Charmeleon, Ninetales,
  Flareon, Typhlosion, Magcargo, Camerupt, Torkoal, Volcarona, Talonflame,
  Turtonator. Magcargo (Fire/Rock) and Camerupt (Fire/Ground) also join rocky,
  Talonflame (Fire/Flying) also joins the sky - dual types, by design.
- Slingshot throw: 100. Nice throw: 150. Tap-to-throw (auto-aim): 25.
- Bounce: a pull >= ~90% (920 of 1020) bounces off the creature with an "Oof!".
- Pokédex with per-entry screens. The grid is 10 cols x 6 rows a page and
  **pages** past 60 species (84 = 60 + 24, arrows + Left/Right keys); it no
  longer shrinks the cells to fit everything on one screen.
- High scores in `localStorage['pokecatch.v1']`, every run its own row.
- Four balls cycle poke/great/master/**fast**. The first three are cosmetic; the
  Fast Ball multiplies launch speed by 1.5 and nothing else, which means the arc
  the player sees is a normal-ball arc (the dots are deliberately not rescaled),
  the nice-throw ring is judged against the arc the ball will really fly, and the
  bounce limit arrives at 52% of a pull instead of 81% (per-ball `bounceAt`;
  it is NOT derived from `power` any more, precisely so raising the speed does
  not quietly move the tolerance).

Canvas is a fixed 1280x720 logical space, Phaser FIT + CENTER_BOTH.

## Numbers worth not re-deriving

    CFG.roundSeconds 120      pointsPerCatch 100   nicePoints 150   tapPoints 25
    CFG.gravity 340           launchK 6.0          maxDrag 170      minDrag 20
    CFG.bounceSpeed 920       hitRadius 58         ballRadius 26    spriteSize 142
    CFG.maxOnScreen 4         spawnDelay 900       launcher {x:640, y:~560}

    BALL_TRAITS.fast.power 1.5    -> lands 2.25x the arc (1.5^2)
    BALL_TRAITS.fast.bounceAt 0.52-> red dots / "Oof!" from 52% of a full pull
                                     (plain balls: 0.81, i.e. CFG.bounceSpeed).
                                     Stated per ball on purpose: with the old
                                     absolute speed, changing power silently moved
                                     the tolerance too (1.25 gave 0.65).

`DPR` (device pixel ratio, capped at 2) drives BOTH the canvas size (W*DPR x
H*DPR) and each scene camera's zoom, with centerOn(W/2, H/2) so the world stays
1280x720. A new scene must call crispCamera(this) at the top of create() or it
renders 1:1 into the top-left quarter. Input handlers must read
pointer.worldX/worldY: x/y are canvas pixels once the camera is zoomed, and the
sling spent a while throwing at double the drag distance because of it.

Spawn bands, per map (y in the 720-tall space; deliberate, do not "fix" to the
horizon):

    ground 294-430    rocky 226-366    sea 234-364    dark 226-366
    fire 230-372     electric 220-360

Measured art landmarks (frame fractions, for future band work):
sea waterline 42.9%, sea waves from ~79%, hill slope from
~28%; dark path spans x 24-57% full height, tree crowns down to ~45%,
foreground forest from ~50%.

## Art pipeline

    python3 tools/build_bg.py --src assets/rocky-hill.jpg --out16 assets/rocky-hill-16x9.jpg --bias 0.2
    python3 tools/build_bg.py --src assets/blue-sea.jpg   --out16 assets/blue-sea-16x9.jpg   --bias 1.0
    python3 tools/build_bg.py --src assets/dark-path.jpg  --out16 assets/dark-path-16x9.jpg  --bias 0.40
    python3 tools/build_bg.py --src assets/4453.jpg --shift 0.05 --out16 assets/fiery-volcano-16x9.jpg --bias 0.15
    python3 tools/build_bg.py --src assets/4452.jpg --bent --paper-level 210 \
            --fit --out16 assets/electrical-storm-16x9.jpg

`--bias` = how much of the crop's lost height comes off the TOP (0 keeps sky, 1
keeps ground). `--shift` drops that fraction of the sheet's WIDTH off the left
and scales the rest back up, which slides the picture left - the volcano uses
0.05 to push its bare paper rim out of frame. `--shift-y` is the same vertically
(storm 0.10). `--zoom Z --anchor EDGE` magnifies the 16:9 framing and holds one
corner still: br (the default) keeps the bottom-right and so clips top+left,
bl clips top+right, c crops evenly. The storm uses 1.10 anchored br, which takes
out both of its paper rims and the top of the yellow ring with them. `--rotate` exists because phones store the sensor frame and only
set an EXIF tag; PIL is used on purpose so the stored pixels are not
auto-rotated. The sea at 1.0 keeps the waves and gives up the sun; that was a
deliberate trade. The dark path takes **no** rotation: the sheet was drawn and
photographed with the path vertical, its EXIF orientation tag (6) is wrong for
this file, and the 0.40 bias keeps both tree crowns and drops the bottom of the
forest. Judge a sheet by what the child drew: branches grow up from the ground,
the path leaves the bottom edge.

Type badges for the menu: the PokeAPI Generation IX nameplates live in
assets/custom/img/types/ (200x40, coloured pill + white glyph + the word). The
menu wants only the sign, so `python3 tools/build_type_badges.py` cuts the glyph
out of the left of each plate and sets it on a 64 px disc in the plate's own
colour -> assets/types/<type>.png. Which types are needed is derived from MAPS,
and so is the verify_site check, so a new map with a new type loads and is
checked without touching a list.

`--fit` picks the 16:9 window by crayon density instead of by eye: mask pigment
and ink, slide every 16:9 window, take the densest that keeps `--fit-keep` (0.72)
of the sheet's crayon. That is the answer to "the frame keeps leaving a bare
margin down one side" - the storm went from 12.0% crayon in frame to 16.1% and
lost its bright paper edge. `--bias/--shift/--shift-y/--zoom/--anchor` are the
manual controls for the same job.

`--bent` is for a sheet that was curled or propped when photographed, so its
edges are curves: it fits each edge as a robust polynomial and unwraps with a
Coons patch (perspective is only exact at four corners; a bent edge needs the
whole boundary), then paints any leftover table along the frame with the sheet's
own paper colour (`remove_table` - dark *warm* pixels, border-connected only, so
a shadow inside the drawing survives). `--paper-level` lowers what blank paper
maps to; 210 for the very pale storm sheet so yellow sprites have something to
sit against. Both are the fallback chain's third path, not replacements for it:
if the curves cannot be fitted, `--bent` prints so and uses the quad.

Sheet detection falls back to a four-edge line fit when the biggest bright
component covers under 45% of the frame, then to the paper-coloured bounding box
if that fails. The line fit is what a dark drawing needs: a bounding box cannot
follow the photographed keystone (wider at the bottom) and drags in table.

## Deploy and verify

    python3 tools/verify_site.py && python3 tools/build_standalone.py
    git add -A && git commit && git push origin main
    gh api repos/JohnMFrench/catch-the-pokemon/pages/builds/latest \
      --jq '.status + " " + .commit[0:7]'      # must say "built <your sha>"

Two traps, both hit in the last session:

1. `pages/builds/latest` right after a push reports the **previous** build as
   `built`. Poll until the status is built *and* the sha matches HEAD.
2. The page HTML was cache-busted but the browser served a stale `src/roster.js`,
   so a new map showed an empty pool while `curl` proved the edge was current.
   `Network.setCacheDisabled` (or a private tab) before believing a live result.

Also: **a hidden tab cannot enter fullscreen and freezes rAF**. Call
`cdp('Page.bringToFront')` first, or a working button looks broken.

## Known rough edges (not bugs reported, but real)

- The ball's ground-bounce line is still y~682 on every map, so on the sea it
  bounces at the bottom of the frame rather than on the water line.
- The nice-throw ring is the aim arc's endpoint, capped at 90 steps of 1/60 s -
  it is "where the ball is in 1.5 s", not "where it lands". That is what makes
  the bonus a skill; keep the cap if you touch it.
- Tap-to-throw is excluded from nice throws on purpose.
- No sound yet (there is an `assets/custom/audio/gotit.mp3` from the other
  session, unused here).
- Portrait drawing into a 16:9 canvas is handled by banding, not by any smarter
  composition.

## Ideas the user has floated that are not built

- Per-map ground-bounce height.
- More species per map if any pool starts feeling thin (13 is the current
  floor and it was fine, but rocky was 7 once and read as "one Pokémon").

## House rules that came from the user

- The results card must not autofocus the name field: the keyboard eats half a
  phone screen, and the remembered name is a placeholder so "tap Save" is the
  normal path. Focus the card (`#endCard`, tabindex -1), never `#nameInput`;
  `Enter` on the card submits the form so the keyboard flow survives.

- Everything must work on a phone in landscape; touch is primary.
- Scores: no de-dupe, a repeat score appears twice.
- Spawn height: "up towards the top", ignore the horizon.
- Dual-type species live on **both** their maps (`mapsForTypes` returns a list).
- Art is the child's drawings; do not redraw, retouch or recolour them. Crop
  decisions are explained in the README next to the command that made them.
