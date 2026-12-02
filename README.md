# Virtual Boy Wario Land Recompiled

New settings default to **4x internal resolution**. Existing saved settings keep
your choices. Enhanced internal resolution currently applies to stock graphics;
optional color and widescreen presentation retains native resolution.

A native recompilation of **Virtual Boy Wario Land**, built with
[vbrecomp](https://github.com/mstan/vbrecomp) and the same
[recomp-ui](https://github.com/mstan/recomp-ui) launcher as Zero Racers.

The original red graphics, gameplay and audio are preserved. **Widescreen**
is on by default with **Fit to screen**; turn it off for the native 384x224 view.
Optional **Full color** is off by default and remains an early art pass.
Both choices are available in the shared launcher's Mods page.

Release **0.1.3** reduced rendering, color and rewind overhead and fixed
restoring streamed widescreen content after a fresh launch. Both presentation choices are available from the launcher. Color remains an early art pass with
incomplete campaign coverage. Color remains experimental; see the
[October coverage record](docs/COVERAGE-20261018.md) for the tested scope.

<p>
  <img src="docs/color-title.png" alt="Optional color on the Wario Land title screen" width="49%">
  <img src="docs/color-widescreen.png" alt="Wario Land in color with an expanded gameplay view" width="100%">
</p>

## Shared builds and play

Requirements: Python 3.11+, CMake, Ninja, a C/C++ compiler and SDL2 development
files. On Windows use native MinGW tools from PowerShell. Linux and macOS use
the same engine driver; see [the title-build guide](https://github.com/mstan/vbrecomp/blob/master/docs/TITLE_BUILD.md)
for platform setup. Initialize the pinned dependencies first:

```powershell
git clone --recurse-submodules git@github.com:mstan/WarioLandVirtualBoyRecomp.git
```

From the title checkout:

```powershell
python vbrecomp/tools/build_game.py --game-root . --rom 'C:/Games/wario_land.vb'
.\build-quick\vbrecomp\runtime\WarioLandVirtualBoyRecomp.exe --rom 'C:/Games/wario_land.vb'
```

The default is the engine's **quick** player profile. It verifies the original
cartridge and generates C inside `build-quick/generated/`, reusing unchanged
inputs. `--profile release` selects optimized player builds. `--development`
on a quick build enables developer TCP controls and rings; player builds omit
both. CPU-hook recording stays off unless explicitly configured for development.
The engine owns these settings; the title does not choose a compiler profile.

The engine's PowerShell adapter is `vbrecomp/tools/build_game.ps1` with
`-GameRoot . -Rom <original.vb>`. Linux and macOS may use
`bash vbrecomp/tools/build_game.sh` with the Python driver's arguments.
`--build`, `--ui` and the Windows `--toolchain` select alternate locations;
invoke a different engine checkout's driver when reviewing an engine change.
On Linux and macOS the program has no `.exe` suffix.

The build stages cover art and the mod catalog beside the program. The
launcher provides ROM selection, controller/keyboard configuration, display
and audio settings, and Mods. Select **Browse For ROM** if needed, then press
**Play**. The original file stays read-only.

Choose color and widescreen in Mods; their selections are independent and
saved. Adaptive follows the window, while fixed `16:9`, `21:9` and `32:9` are
also available. Menus retain their original framing. Turning Widescreen off
restores the native view. **Display** provides Single eye, Stacked, Red/cyan
anaglyph and Side by side on every title. Single eye is the default; anaglyph
uses red-left/cyan-right glasses. Stock single-eye, stacked and side-by-side
views use the GPU raster at the selected scale when available. Anaglyph uses
native composition; custom color and Widescreen callbacks retain their native
presentation paths. Additional packages use **Mods > Install Mod**. To isolate a play session, pass the
runtime `--config <settings-file>`, `--mods-dir <directory>` and `--save <file>`
paths explicitly.

Color 0.1.2 includes airplane Wario, the propeller animation, warm menu stone,
orange torches, purple/pink bats, first-stage rock walls, steel hazards and
the first interior's enemy, along with captured
normal/small Wario animation banks. Unmapped artwork uses ivory. Widescreen
reveals original level artwork and extends verified camera-relative entity
visibility/lifetime checks to the selected view. The fix applies automatically
when widescreen is enabled; turning the feature off restores original bounds. See [enhancement behavior and validation](docs/ENHANCEMENTS.md)
for the tested scope and authoring workflow.

Keyboard: arrows and WASD control the two D-pads; X/Z are A/B, Q/E are L/R,
Enter is Start and Right Shift is Select. Hold Tab for turbo. Press Escape
for settings during play. Connected controllers have configurable defaults.

Close the game normally to save. Keep `vbrecomp.cfg`, `keybinds.ini`, `saves/`
and `mods/` when updating. The default battery file is `saves/wario-land.sav`
beside the executable's settings file.

## Supported ROM

Your own ROM is required; no ROM or generated cartridge source is committed.
Build and runtime verify the cartridge identity.

| Field | Value |
|---|---|
| Revision | Virtual Boy Wario Land (Japan, USA) |
| Size | 2,097,152 bytes |
| CRC32 | `133E9372` |
| SHA-256 | `abfb74c94c07808d368139db2e875cd91608f95e4ab892ac9b9d0442214c7198` |

## Development and validation history

The recompiler discovers cartridge code from vectors and resolved references,
then emits C under the selected build tree's `generated/` directory, split at
function boundaries. Native code is the default; counted V810 interpreter
fallback handles missing dispatch entries and RAM code before resuming native
execution. Generated code is never committed.

Developer TCP controls require a quick development build:

```powershell
python vbrecomp/tools/build_game.py --game-root . --rom 'C:/Games/wario_land.vb' --development
```

The older route and coverage records describe the scope accepted at those
revisions; they are not extra gates for ordinary player builds. See
[validation results](docs/VALIDATION.md), [the October coverage record](docs/COVERAGE-20261018.md)
and the engine's [development parity guide](https://github.com/mstan/vbrecomp/blob/master/docs/PARITY.md). Shared
cartridge/runtime support belongs in the engine; the title supplies data and
its own hook bodies. See [LICENSE.md](LICENSE.md) for licensing.
