# Stock validation, September 12, 2026

The stock Windows build passes native-only comparison against the independent
Beetle VB reference through the intro and first stage. Original red graphics,
384 x 224 presentation, guest gameplay and audio remain the defaults. No game
enhancement or game-function replacement is installed.

## Results

| Check | Result |
|---|---|
| Native-only / Beetle gameplay | 27 checkpoints through frame 2730; all ten planes match; 189 byte audits |
| Native execution | 496,082,918 instructions; zero interpreted instructions; zero fallback |
| Interpreter / Beetle gameplay | Same route and instruction count; all ten planes match |
| Determinism and equivalence | Hybrid/hybrid, interpreter/interpreter, hybrid/interpreter, oracle/oracle pass at ten one-frame checkpoints |
| Deliberate fault | Detects the exact injected WRAM byte at offset 65520 at the first checkpoint |
| Launcher | Dashboard, settings, controls and Mods render; supplied ROM shows verified; Play enters the game |
| Window/input | Posted keyboard press/release reaches the pad; presentation matches framebuffer; Escape pauses and resumes |
| Battery saves | 394 nonzero bytes created by the cartridge; full 64 KiB SRAM persists exactly and reloads in a new process |
| Save rejection | Truncated save rejected without overwrite |
| ROM rejection | One-byte-modified cartridge rejected with exit code 2 |
| Debug protocol | Hybrid, interpreter and oracle pass socket, pause, input, read/write, trace rollover, backpressure and reconnect checks |
| CTest | 6 passed, 0 failed |
| Recompiler tests | 84 passed; 5 optional oracle-file tests skipped |
| Mario's Tennis regression | 15 checkpoints through frame 1000; all ten planes match; 185,445,402 native instructions; zero fallback |

The ten comparison planes are CPU, WRAM, SRAM, VIP memory, VIP registers,
canonical device state, left eye, right eye, presentation and stereo PCM.
Each byte-plane hash is audited against captured data. Both processes start
independently and receive the same ROM and declared input schedule.

`tests/gameplay-route.json` covers precautions, alignment, automatic pause,
title animation, brightness settings, opening scenes, first-stage movement,
jumping, attacking, turning and a spike hazard. `tests/boot-route.json` and
`tests/menu-route.json` provide shorter routes. This is an initial stock
bring-up, not a complete-game playthrough. Save validation proves cartridge
SRAM persistence and restart, not progression through every level or save slot.

## Identities

ROM SHA-256:
`abfb74c94c07808d368139db2e875cd91608f95e4ab892ac9b9d0442214c7198`.

Native executable SHA-256:
`ceeb5402b07e56d15e6cbbbcfcc9cbdc33985d4aeb2dedd8aaf0ccd50318bbb5`.

Oracle executable SHA-256:
`7fa0856aa70b7d5a974b2e8e7c8549fef6f11827e306a99aec786e144948ea8e`.
Beetle core revision `1275bd7bddf2166be5a10e45c26c5c2a61370658` with the
framework's observation patch. Recomp-ui pin
`bca0bcc3949ef6f9bbb6b7b021b1ba50c13db4cb`.

Framework commit: `3ccf7d0b0c0e3f10900c42b8e2fc95fa9e7d9e51`.

Build: MinGW GCC 15.2, Release optimization, recomp-ui enabled, TCP and CPU
trace enabled. Production stripping is a separate build option; this validation
applies to the developer executable identified above.

The build helper stages `SDL2.dll` beside the executable. A final standalone
launcher check passed all four UI views with `PATH` restricted to Windows and
System32 (`validation/launcher-standalone-01/report.json`), confirming that the
built game does not require the compiler toolchain on the player's PATH.

Generation discovers 27,136 native regions and 299,552 instruction entries
without game-specific seeds. The body code is partitioned into 37 C sources;
the shared dispatch maps exact guest PCs across them. The framework fixes
discovered during integration are documented in `vbrecomp/docs/WARIO_LAND.md`.

## Reproduce

From this repository, after preparing the oracle and building as described in
the README:

```powershell
.\tools\validate.ps1 -Route tests/gameplay-route.json -NativeOnly -Out validation/native-oracle-new
python .\vbrecomp\tools\cosim.py gates --runtime build/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe --oracle build/vbrecomp/runtime/vb-beetle.exe --rom roms/wario_land.vb --frames 10 --out validation/gates-new --port 4804
python tools/validate-ui.py --exe build/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe --rom roms/wario_land.vb --out validation/launcher-new
python tools/validate-window.py --framework vbrecomp --exe build/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe --rom roms/wario_land.vb --route tests/gameplay-route.json --out validation/window-new --launcher
python tools/validate-saves.py --framework vbrecomp --exe build/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe --rom roms/wario_land.vb --route tests/gameplay-route.json --out validation/saves-new
```

Use native Windows Python and fresh output directories. The initial local build
used `-Framework ../_wt-wario-land-vbrecomp` and
`-Oracle ../_wt-zero-racers-oracle`; the pinned game submodule contains the same
framework changes. Full reports remain in ignored `validation/`; a compact
record is committed as [validation-summary.json](validation-summary.json).

Optional color and widescreen have separate, subsequent evidence in
[ENHANCEMENTS.md](ENHANCEMENTS.md), including a longer native route and real
window resize checks. The stock results and hashes above remain the baseline.

![Shared Wario Land launcher](launcher.png)
