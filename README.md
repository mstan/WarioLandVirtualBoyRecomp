# Virtual Boy Wario Land Recompiled

A native Windows recompilation of **Virtual Boy Wario Land**, built with
[vbrecomp](https://github.com/mstan/vbrecomp) and the same
[recomp-ui](https://github.com/mstan/recomp-ui) launcher as Zero Racers.

The initial version preserves the original red graphics, 384 x 224 view,
gameplay and audio. Color and adaptive widescreen are future, opt-in stretch
goals tracked under central Beads epic `beads-vb.5`.

<p>
  <img src="docs/title.png" alt="Stock Wario Land title screen" width="49%">
  <img src="docs/gameplay.png" alt="Native Wario Land jumping in the first stage" width="49%">
</p>

## Build and play

Requirements: Windows x64, Git, Python 3.11+, and MSYS2 at `C:\msys64` with
MinGW GCC, CMake, Ninja and SDL2. Initialize the pinned dependencies with
`git submodule update --init --recursive`.

```powershell
.\tools\build.ps1 -Rom 'C:\Games\Virtual Boy Wario Land (Japan, USA).vb'
.\tools\play.ps1 -Rom 'C:\Games\Virtual Boy Wario Land (Japan, USA).vb'
```

The scripts detect native Windows Python; `-Python` overrides its path.
`-Toolchain`, `-Framework` and `-Ui`
accept alternate dependency locations. Add `-Build build-release -Production`
for a player build without the TCP debugger and CPU trace recorder.

The launcher provides ROM selection, controller and keyboard configuration,
display and audio settings, and a Mods menu. No game enhancements are bundled
in the stock version. Select **Browse For ROM**, choose the extracted `.vb`
file, then press **Play**.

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
.\tools\build.ps1 -Rom 'C:\Games\wario_land.vb' -Python 'C:\Path\To\python.exe'
.\tools\validate.ps1 -Rom 'C:\Games\wario_land.vb' -Out validation/boot-01 -Python 'C:\Path\To\python.exe'
```

Use a fresh output directory for each run. `-Route` selects a committed input
route; `-Gates` checks determinism, native/interpreter agreement and deliberate
fault detection. `-NativeOnly` stops on uncompiled instructions. Detailed
captures, ROMs, saves and build products remain ignored.

See [validation results](docs/VALIDATION.md) for the tested routes and limits.
The project build glue follows Zero Racers; cartridge support fixes belong in
the shared framework. See [LICENSE.md](LICENSE.md) for licensing.
