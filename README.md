# Virtual Boy Wario Land Recompiled

> [!WARNING]
> **Early preview — playtesters wanted**
>
> This game boots and appears to run well, but hasn’t been fully tested from start to finish.
>
> Build from source or [join RAID](https://discord.gg/Ad9BwSzctP) to request a playtest build.

Play *Virtual Boy Wario Land* on a regular screen, no headset needed. Widescreen
reveals more of every level, an optional full-color mode replaces the red
monochrome, and the original red picture is always one click away. You supply
your own copy of the game.

<table>
  <tr>
    <td colspan="2" align="center">
      <img src="docs/screenshots/color-widescreen.png" width="796" alt="Wario jumping between spiked enemies in full color with an ultra-wide 32:9 view">
      <br><strong>Full color and widescreen</strong><br>The first stage in color at 32:9.
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <img src="docs/screenshots/widescreen.png" width="796" alt="The same stage in the original red, at 32:9">
      <br><strong>Widescreen in the original red</strong><br>Widescreen works with or without color.
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/original.png" width="384" alt="Wario standing under a rock arch in the original 384x224 red view">
      <br><strong>Original view</strong><br>The native 384×224 red picture.
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/color-title.png" width="384" alt="The Virtual Boy Wario Land title screen in full color">
      <br><strong>Color title screen</strong><br>Menus keep their original framing.
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <img src="docs/screenshots/color-menu.png" width="384" alt="The castle options menu in full color, with torches and bats">
      <br><strong>Color menus</strong><br>The options menu with warm stone, torches and bats.
    </td>
  </tr>
</table>

All screenshots are captures of this build.

## Features

Checked boxes indicate available features. Optional features are in the
launcher's **Mods** page.

| Available | Feature | What it adds |
|:---------:|---------|--------------|
| &#9745; | **Widescreen** | Shows more of each level, with the original level artwork. Enemies stay active across the wider view. Choose **Fit to screen**, 16:9, 21:9 or 32:9. On by default; turn it off for the native 384×224 picture. |
| &#9745; | **Full color** | Replaces the red monochrome with a hand-authored color palette. Off by default. An early art pass: some later areas still use plain ivory. |
| &#9745; | **Display modes** | Single eye (the default), stacked eyes, red/cyan anaglyph for 3D glasses, or side by side. |
| &#9745; | **Higher internal resolution** | Renders the original red graphics at up to 4× for a sharper picture. |
| &#9745; | **Save states and rewind** | Quick save and load, a save-state browser, and rewind to undo a mistake. |
| &#9745; | **Keyboard and controller support** | Both Virtual Boy D-pads, remappable for keyboard or controller. |
| &#9745; | **Battery saves** | Your in-game progress is saved when you close the game normally. |
| &#9745; | **Turbo** | Hold to run faster than the original speed. |

## Getting started

Build the game from source with your original cartridge image.

1. Install [Git](https://git-scm.com/), [Python 3.11 or newer](https://www.python.org/downloads/),
   CMake, Ninja, a C/C++ compiler and SDL2 development files.
   - **Windows:** install [MSYS2](https://www.msys2.org/) and run
     `pacman -S mingw-w64-x86_64-gcc mingw-w64-x86_64-cmake mingw-w64-x86_64-ninja mingw-w64-x86_64-SDL2`.
     Build from PowerShell with the MinGW64 binary directory on your `PATH`.
   - **Linux:** install CMake, Ninja, GCC and your distribution's SDL2 development package.
   - **macOS:** `brew install cmake ninja sdl2`.
2. Clone the repository with its submodules:

   ```sh
   git clone --recurse-submodules https://github.com/mstan/WarioLandVirtualBoyRecomp.git
   cd WarioLandVirtualBoyRecomp
   ```

3. Build with your ROM:

   ```sh
   python vbrecomp/tools/build_game.py --game-root . --rom "/path/to/Virtual Boy Wario Land (Japan, USA).vb" --profile release
   ```

   The game is `build-release/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe`
   (no `.exe` on Linux and macOS).
4. Open the game. Select **Browse For ROM** if the launcher asks, set up your
   controls, choose **Widescreen** and **Full color** in **Mods**, then select
   **Play**.

### Which ROM?

The build and the launcher both check the cartridge. Your ROM file is only
read, never changed.

| No-Intro name | Size | CRC32 | SHA-256 |
|---|---|---|---|
| Virtual Boy Wario Land (Japan, USA) | 2,097,152 bytes | `133E9372` | `abfb74c94c07808d368139db2e875cd91608f95e4ab892ac9b9d0442214c7198` |

## Controls

Change any of these in the launcher. Press **Esc** during play for settings.

| Virtual Boy | Keyboard | Controller |
|---|---|---|
| Left D-pad | Arrow keys | D-pad |
| Right D-pad | W / A / S / D | Right stick |
| A / B | X / Z | A / B |
| L / R | Q / E | Left / right bumper |
| Start / Select | Enter / Right Shift | Start / Back |
| Turbo | Tab (hold) | |
| Quick save / load | F5 / F6 | |
| Save-state browser | F7 | |
| Rewind | F8 | |
| Fullscreen | F11 or Alt+Enter | |

Close the game normally to save. When updating, keep `vbrecomp.cfg`,
`keybinds.ini`, `saves/` and `mods/` beside the program.

## Reporting problems

[Open an issue](https://github.com/mstan/WarioLandVirtualBoyRecomp/issues)
with the commit you built, whether Widescreen and Full color were on, and
steps to reproduce the problem. A screenshot and the stage you were in help a
lot. Leave your ROM out of the attachment.

<details>
<summary>Building from source and technical details</summary>

## Build details

The build reads your ROM and translates the game's V810 code into C inside the
build folder. Nothing from the ROM is stored in this repository. The pinned
[vbrecomp](https://github.com/mstan/vbrecomp) engine provides the recompiler,
runtime and build driver, and
[recomp-ui](https://github.com/RetroPortingToolKit/recomp-ui) provides the
launcher.

- `--profile release` is the optimized player build. Leave it out for the
  default `quick` profile, built in `build-quick/`, which compiles faster.
- `--build <dir>` chooses another build folder.
- On Windows, `vbrecomp/tools/build_game.ps1 -GameRoot . -Rom <original.vb>`
  runs the same driver from PowerShell. On Linux and macOS,
  `bash vbrecomp/tools/build_game.sh` takes the Python driver's arguments.
- To keep a test session separate, start the game with `--config <file>`,
  `--mods-dir <folder>` and `--save <file>`.
- **Mods > Install Mod** adds extra `.vbmod` packages.

See the engine's [title-build guide](https://github.com/mstan/vbrecomp/blob/master/docs/TITLE_BUILD.md)
for platform setup, and [enhancement behavior and validation](docs/ENHANCEMENTS.md)
for what the color and widescreen mods cover.

## Repository layout

| Path | Purpose |
|------|---------|
| `game-build.json`, `wario_land.toml` | Build and recompiler settings for this game |
| `src/` | Color and widescreen mod code |
| `mods/color/` | The Full color package |
| `assets/` | Launcher cover art |
| `tests/` | Input routes and color checks |
| `tools/` | Color authoring tools |
| `vbrecomp/` | Pinned engine submodule |
| `recomp-ui/` | Pinned launcher submodule |

</details>

## License

This project's code is released under the [MIT License](LICENSE.md).
Third-party components retain their own licenses.

The *Virtual Boy Wario Land* ROM and any data extracted from it are **not**
in this repository and are not licensed for redistribution.

---

<p align="center">
  <sub><b>R.A.I.D. — Retro AI Development</b> · a Discord for AI-assisted retro reverse-engineering, decomp &amp; recomp</sub>
</p>

<p align="center">
  <a href="https://discord.gg/Ad9BwSzctP"><img src=".github/raid-discord.png" alt="Join the Retro AI Development (R.A.I.D.) Discord" width="200"></a>
</p>
