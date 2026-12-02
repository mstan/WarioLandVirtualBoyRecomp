# Virtual Boy Wario Land Recompiled

New settings default to **4x internal resolution**. Existing saved settings keep
your choices. Enhanced internal resolution currently applies to stock graphics;
optional color and widescreen presentation retains native resolution.

A native Windows recompilation of **Virtual Boy Wario Land**, built with
[vbrecomp](https://github.com/mstan/vbrecomp) and the same
[recomp-ui](https://github.com/mstan/recomp-ui) launcher as Zero Racers.

The default preserves the original red graphics, 384 x 224 view, gameplay and
audio. Optional **Full color** and **Adaptive widescreen** packages are available
in the shared launcher's Mods menu. Both are experimental and default off.

Version **0.1.3** reduces rendering, color and rewind overhead and fixes
restoring streamed widescreen content after a fresh launch. Both optional
enhancement packages are included in the ZIP. Color remains an early art pass with
incomplete campaign coverage. Both enhancements remain experimental; see the
[October coverage record](docs/COVERAGE-20261018.md) for the tested scope.

<p>
  <img src="docs/color-title.png" alt="Optional color on the Wario Land title screen" width="49%">
  <img src="docs/color-widescreen.png" alt="Wario Land in color with an expanded gameplay view" width="100%">
</p>

## Build and play

Requirements: Windows x64, Git, Python 3.11+, and MSYS2 at `C:\msys64` with
MinGW GCC, CMake, Ninja and SDL2. Initialize the pinned dependencies with
`git submodule update --init --recursive`.

This private project pins the shared public `mstan/vbrecomp` framework used by
Zero Racers. The game repository requires access; the framework and recomp-ui
dependencies use their published upstream revisions.

```powershell
git clone --recurse-submodules git@github.com:mstan/WarioLandVirtualBoyRecomp.git
```

```powershell
.\tools\build.ps1 -Rom 'C:\Games\Virtual Boy Wario Land (Japan, USA).vb'
.\tools\play.ps1 -Rom 'C:\Games\Virtual Boy Wario Land (Japan, USA).vb'
```

The scripts detect native Windows Python; `-Python` overrides its path.
`-Toolchain`, `-Framework` and `-Ui`
accept alternate dependency locations. Add `-Build build-release -Production`
for a player build without the TCP debugger and CPU trace recorder.

The launcher provides ROM selection, controller and keyboard configuration,
display and audio settings, and a Mods menu. Select **Browse For ROM**, choose the extracted `.vb`
file, then press **Play**.

Enable both enhancements and open the launcher:

```powershell
.\tools\play.ps1 -Rom 'C:\Games\Virtual Boy Wario Land (Japan, USA).vb' -Color on -Widescreen adaptive
```

The helper installs the built `.vbmod` packages. You can also install them from
beside the executable using **Mods > Install Mod**. Adaptive follows the window;
fixed `16:9`, `21:9` and `32:9` are also available. Menus retain their original
framing. The two features can be enabled independently; selections are saved
when you press Play. `-Color off -Widescreen off` restores stock presentation.
Use `-Profile <directory>` for separate settings, installed mods and saves.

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

## Validation

The recompiler discovers cartridge code from vectors and resolved references,
then emits C into ignored `generated/`, split at function boundaries for
parallel compilation with lower compiler memory use. The runtime defaults to compiled native
code with V810 instruction interpretation for missing dispatch entries and RAM
code. Native-only validation measures generated coverage separately.

Prepare the independent Beetle reference once, then build with `-Oracle`:

```powershell
.\vbrecomp\tools\prepare-oracle.ps1 -Destination "$PWD\beetle-vb"
.\tools\build.ps1 -Rom 'C:\Games\wario_land.vb' -Oracle beetle-vb -Python 'C:\Path\To\python.exe'
.\tools\validate.ps1 -Rom 'C:\Games\wario_land.vb' -Out validation/boot-01 -Python 'C:\Path\To\python.exe'
```

Use a fresh output directory for each run. `-Route` selects a committed input
route; `-Gates` checks determinism, native/interpreter agreement and deliberate
fault detection. `-NativeOnly` stops on uncompiled instructions. Detailed
captures, ROMs, saves and build products remain ignored.

See [validation results](docs/VALIDATION.md) for the tested routes and limits.
The project build glue follows Zero Racers; cartridge support fixes belong in
the shared framework. See [LICENSE.md](LICENSE.md) for licensing.

## Shared builds

Build from an original cartridge using the engine's shared driver:

```text
python vbrecomp/tools/build_game.py --game-root . --rom <original.vb>
```

This command works on Windows, Linux and macOS. Quick is the default for
local work and review; use `--profile release` for optimized player builds.
Generated code stays in the build tree. See
[vbrecomp title builds](vbrecomp/docs/TITLE_BUILD.md) for developer controls,
the named LLE build and packaging. The shared driver supersedes the older
build recipes below.
