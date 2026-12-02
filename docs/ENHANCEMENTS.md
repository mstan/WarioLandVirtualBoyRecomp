# Optional color and adaptive widescreen

The October 2026 pass extends the earlier accepted milestone with a culling
fix in widescreen 0.1.1 and broader room-loader coverage. **Color and widescreen
remain experimental**. Color needs further art direction and campaign review.
The [current coverage record](COVERAGE-20261018.md) separates the new tests from
the historical validation below.

Both features use the existing recomp-ui Mods menu and can be selected
independently. The shared build driver packs and stages them beside the game:

```powershell
python vbrecomp/tools/build_game.py --game-root . --rom 'C:/Games/wario_land.vb'
```

Select the desired features in Mods, or use **Install Mod** for a separate
`.vbmod` archive. Press Play to commit selections.
Closing the launcher before Play discards that launcher's pending changes.

The packages contain palette/material data and manifests. Their renderer
providers are compiled into the game executable. The ROM, generated cartridge
code, original sprite sheets and private captures are not distributed.

![Full color and expanded gameplay at frame 2480](color-widescreen.png)

## Color

`src/color_mod.cpp` registers `wario-land.full-color` using the shared
`video.renderer` resource. Each original texel supplies a CHR fingerprint,
unflipped UV, map and BG/OBJ identity. Those select an authored 8x8 color mask;
palette selection does not depend on where the sprite happens to be on screen.
Native black pixels remain black, and the maximum RGB channel retains the
exact original per-eye LED intensity, including fades and column brightness.
Source flips and stereo separation remain in the original rasterizer.

`mods/color/materials.txt` contains 12,955 material records. The current Wario
palette includes yellow clothing, purple overalls, skin and ivory gloves.
Terrain, hazards, hearts, money, keys and text have separate colors. Authoring
used 205 native captures plus 198 paired-eye pose descriptors from the original
normal/small animation banks, yielding 525 player tile fingerprints. The
palette is an original interpretation; it is not a recovered official palette.

`tools/player_catalog.py` decodes the original paired OAM templates and tile
index lists. Native code at `FFF31092` gathers tiles from WRAM `10D8`, using
the list pointer at `1010`, into `28D8`; `FFF3102C` copies selected tiles into
CHR slots 0..63. Captured banks include animation variants. A diagnostic
comparison matched the live CHR gather list in 77 of 83 dense gameplay
captures; six fall between list updates and the corresponding CHR copy.

`tools/explore_video.py` captures source attribution and native banks;
`tools/render_art.py` creates private labeled atlases. `tools/author_color.py`
uses those captures and the pose catalog to emit the committed masks. Its
terrain and pose geometry rules are offline authoring aids, not runtime
screen bands. The engine build driver uses `vbrecomp/tools/pack_mod.py`
to produce deterministic packages.

Color 0.1.1 adds authored pilot, fuselage, wings and undercarriage regions from
both original airplane maps, plus the propeller animation. The first version
explicitly assigned the left airplane ivory and used a different blanket color
for the right eye. Original map coordinates now author the same material roles
into each eye's CHR/UV masks. The runtime still uses only source identities.

Additional captures include the first interior's previously absent CHR enemy
bank and scenery maps 5..8. Walls now use warm rock colors, the walking enemy
has a teal body, gold face and orange feet, and steel hazards have a stronger
blue tint. The updated route has zero visible unmapped pixels in either eye
at all 50 checkpoints, including widened margins, through frame 3450.

![Updated walls and walking enemy in the first interior](color-interior.png)

Color 0.1.2 refines the menu and first-stage bat. The menu uses warm masonry,
carved stone arches, metal sconces and orange flames with yellow centers. All
three original two-tile flame poses are authored. Bat body tiles
110/111/126/127 and wing poses 232..239/248..255 now share purple, pink and
gold materials, replacing the old green/orange tile-range assignments.

The earlier red menu bricks were an authoring error at frame 1470: old airplane
world geometry was still present after the menu CHR bank had loaded. The plane
authoring pass now requires the original pilot-hat fingerprint `13b7d0ab`
before interpreting that complete map. Bat authoring similarly verifies its
original body fingerprint `2558ae1c`. These are offline checks; runtime material
selection still uses captured source identities and unflipped UVs.

![Warm menu stone and orange/yellow flames](color-menu.png)

![Purple/pink bat animation beside the steel hazard](color-bat.png)

Coverage remains the introduction and first-stage/interior material banks,
including captured normal/small Wario variants. Later or unrecognized artwork
uses ivory. The whole campaign and every power-up have not been reviewed.

## Widescreen

`src/widescreen_mod.cpp` registers `wario-land.adaptive-view` using the separate
`video.viewport` resource. Width remains on the original pixel grid at 224
pixels high. Adaptive uses the actual per-eye window aspect, including stacked
stereo. Width is even, at least 384 and at most 2048. Fixed 16:9, 21:9 and 32:9
produce widths 398, 522 and 796. SDL scales uniformly and letterboxes any
remaining mismatch. Native-width and unrecognized scenes retain stock framing.

Wario Land streams only a working window into its rolling 512-pixel BG maps.
Repeating that window would duplicate terrain in the margins. Instead the
provider observes native stage setup at `FFF555F2` and the original streaming
descriptor stores, then captures original level descriptors beside each VIP
eight-row snapshot. Mutable WRAM layout copies are frozen in the same snapshot;
immutable cartridge layouts remain borrowed ROM data. Native queue builders
`FFF56036` and `FFF5612C` establish the original 2x2/4x4 metatile order.

Beyond a submitted normal BG world's horizontal bounds, the shared
`outside_cell` callback resolves the original level-layout byte and metatile
cell. Rendering uses captured CHR, native palettes and flips. Out-of-level
coordinates are transparent. The presentation camera stays within the level
bounds where possible and centers a room narrower than the selected view.
HUD sections anchor left, center and right; eye parallax is preserved.

Widescreen 0.1.1 extends 22 verified original camera-relative visibility and
lifetime branch predicates. Each rule guards the original branch address and
instruction word; unrelated timer constants are untouched. Both native code
and the interpreter use the same predicate rules, preserving the original PSW
and branch cycle cost. The ROM file and generated instruction operands remain
unchanged. Collision and movement continue through the original game routines.

Fixed aspect modes select deterministic simulation bounds at startup. Adaptive
uses the supported maximum width of 2048 for entity bounds, while presentation
follows the window; resizing does not renegotiate simulation bounds. Extra
width is allowed on both sides to cover camera clamping at level edges. Rules
are active only in recognized gameplay scene IDs, and switching widescreen off
restores original bounds. Full signed OBJ positions and per-eye parallax avoid
the original coordinate-wrap seam in widened views.

This automatically fixes the original-width pop-in addressed by
[issue #1](https://github.com/mstan/WarioLandVirtualBoyRecomp/issues/1) when the
existing widescreen feature is enabled. The owner authorized the previously
deferred fix for this pass. There is no separate culling toggle. Untested
scenes and unrecognized layouts still require review; unknown layouts retain
native width. No cross-build or multiplayer compatibility is claimed.

![The shared Mods menu and aspect control](launcher-widescreen.png)

## Historical validation before the October culling fix

The initial implementation's compact record is
[enhancements-summary.json](enhancements-summary.json). Color 0.1.1 has a newer
[color-coverage-summary.json](color-coverage-summary.json), with its route and
upgrade evidence. Detailed captures stay under ignored `validation/`.
The latest [torch-bat-summary.json](torch-bat-summary.json) records color 0.1.2.

| Check | Result |
|---|---|
| Stock/enhanced native process comparison, color 0.1.2 | 67 checkpoints through frame 3450, all nine CPU/memory/device/raw-eye/audio planes equal |
| Native execution, color 0.1.2 | 624,476,390 instructions per process; zero interpreted instructions, fallback or stops |
| VIP replay | Both eyes exactly match original RGB at width 384 at every checkpoint |
| Color composition | Every presented pixel matches its material/UV palette and original maximum-channel intensity |
| Color coverage, 0.1.2 | Zero visible unmapped pixels in either eye at all 67 checkpoints |
| Declared art colors, 0.1.2 | Both-eye flame, stone/sconce and three bat-pose checks pass; the previous palette fails the flame check |
| Upgrade from 0.1.0 to 0.1.1 | Existing package files, enabled features, 21:9 option and exact 64 KiB SRAM preserved; new version persists on restart |
| Preference and restore checks | Default off, both enabled, independent selections and persisted off all pass |
| SRAM round trip | Fresh process loads exact cartridge-created 64 KiB save |
| Real launcher and SDL | Play, keyboard press/release, stacked stereo, pause/resume and five actual client resizes pass |
| Shared runtime CTest | 6/6 pass, including original-cell provenance, camera shift and varying per-eye CT groups |

The 67-checkpoint route includes denser title/propeller, menu flames, bat wings and opening animation,
first-stage movement and jumps, scrolling, small Wario and the next interior's
walking enemy. The separate stock
baseline previously passed an independent Beetle comparison; this enhancement
run compares against that baseline executable, not a new direct Beetle run.
Full-campaign playthrough and production packaging remain outside this proof.

Tested developer executable (Release optimization, TCP/trace enabled):
`7ff6b01ae2bebedca02eff6b0dcf81dd69808b6726c687815b93a15f912e2854`.
Framework revision: `1dac7603074cf8d69f7ce96ff84936ee9d2257f4`.

Historical package hashes for that earlier validation:

- Color 0.1.2: `298df1fa1c03390c712889516cb88dc1c72675e6647c36cb651306c8dcab1bed`.
- Widescreen 0.1.0: `bffb2a80ac9cd0d5c12ea81ab6eaf3ab965795e3e5ce016bee9723df29c6e0b2`.

This color update changes package data and authoring/launcher scripts only.
The executable and shared framework are the same as the initial enhancement
validation; the prior real-window, save and runtime CTest results still apply.

To reproduce with native Windows Python, keep the validated stock executable
available as the baseline and use fresh output directories:

```powershell
python vbrecomp/tools/build_game.py --game-root . --rom 'C:/Games/wario_land.vb' --build build-enhanced --development
python tools/validate_enhancements.py --baseline build/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe --route tests/torch-bat-route.json --aspect 32:9 --out validation/enhancements-new
python tools/check_color_art.py --renders validation/enhancements-new --out validation/enhancements-new/art-checks.json
python tools/validate_enhanced_settings.py --out validation/enhanced-settings-new
python tools/validate_enhanced_window.py --framework vbrecomp --exe build-enhanced/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe --rom roms/wario_land.vb --route tests/gameplay-route.json --color-package build-enhanced/mod-packages/wario-land-color-0.1.2.vbmod --widescreen-package build-enhanced/mod-packages/wario-land-widescreen-0.1.1.vbmod --stereo --out validation/enhanced-window-new --launcher
python tools/validate-ui.py --exe build-enhanced/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe --rom roms/wario_land.vb --enhancements --out validation/launcher-enhanced-new
```

The commands above record the historical developer comparison workflow;
run them only when that specific validation is requested. A normal build uses
the shared driver without those comparison steps. Open
`build-enhanced/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe` with `--rom`
and select the features in Mods. Use the runtime's `--config`, `--mods-dir`
and `--save` paths for an isolated development profile. An installed package
version is immutable; increment its version when changing its contents.

For an existing profile, **Mods > Install Mod** installs the new package and
preserves other feature selections. In a running game, the shared Mods menu
can install `wario-land-color-0.1.2.vbmod` from beside the executable.

To reproduce authoring, keep the original `art-sources-01` captures and dense
`color-animations-01` gameplay captures. Capture `tests/color-coverage-route.json`
with `tools/explore_video.py` for the additional 97 captures: `capture_label`
retains authoring frames between validation checkpoints. Pass all three capture
directories to `tools/author_color.py --captures ...`, then run the
shared build driver again to package and stage the results.

`tests/torch-bat-colors.json` declares the desired flame, stone and bat colors.
`tools/check_color_art.py` checks actual rendered RGB against those palettes
for the selected native source artwork. It checks both allowed colors and
minimum visible counts, so ivory flames or a green/orange bat cannot pass merely
because their texels have material entries. As a negative control, the 0.1.1
capture fails at flame pixel (86,42) in the left eye of frame 1550.
