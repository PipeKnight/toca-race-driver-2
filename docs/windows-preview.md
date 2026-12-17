# Portable Windows release

`RaceDriver2Recomp-Windows-x64.exe` builds locally from your retail PlayStation 2 ISO or DVD CHD on Windows 11 x64. It identifies the game from the boot serial, archive layout and executable. The reference PAL `SLES-52638` version `1.02` has the documented gameplay coverage. See [retail regions and RecompLauncher packaging](recomplauncher.md).

## Set up and play

Keep the downloaded EXE in a writable folder. Open **RaceDriver2Recomp-Windows-x64.exe** again to play after setup. It is the launcher for every session. Setup does not install a second executable or create a Start menu shortcut. If you renamed the download, use that name in the commands below. Easy Setup users can still launch the game from RecompLauncher.

Use `--fullscreen` for the monitor's desktop resolution, including 2560×1440 and 3840×2160. The optional `--render-scale 1` through `--render-scale 4` controls the internal PS2 rendering scale. `--widescreen` requests 16:9 from the game and preserves that picture format on ultrawide displays, with side bars. Higher scale settings need more GPU resources.

Put the executable in a writable folder and open it. Select the ISO or DVD CHD on the first launch. Setup uses the bundled, pinned backend archives and downloads its portable build dependencies. Later launches reuse the selected path and matching local runner. If the disc file moves, open the executable and select the new path or pass it with `--disc`.

The launcher's folder holds the memory card `toca-sles-52638.ps2`, controller settings, caches, and logs. A separate `--data-dir` overrides that location. By default, the toolchain and build files go in `setup` under the data directory. Use `--setup-dir` to place them on a drive with more room. Choose a short setup path to leave room for the toolchain's nested directories.

Run `RaceDriver2Recomp-Windows-x64.exe --help` for all options. These commands prepare the game and launch it after setup from the same directories.

```powershell
& .\RaceDriver2Recomp-Windows-x64.exe --disc 'D:\Discs\DTM Race Driver 2.iso' --setup-only
& .\RaceDriver2Recomp-Windows-x64.exe --direct --fullscreen
```

Use `--replay PATH` to play a native runner controller recording from a matching disc and starting memory card. The runtime log reports whether the replay matched its recorded checkpoints.

Exit from the game before replacing the launcher. Keep the data and setup directories to reuse the existing card and compatible build. If you specified a separate data or setup directory earlier, use the same path again. To remove an installation, first copy out the card and any settings you want to keep.

## Build the executable

Pass the pinned upstream ZIP and libchdr source archive to the package builder on Windows. The builder verifies the source archives and uses the .NET Framework C# compiler supplied by Windows.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\New-WindowsPreview.ps1 -BackendArchive 'C:\Downloads\ps2-native-recomp-v0.0.5.zip' -ChdArchive 'C:\Downloads\libchdr-v0.3.0.tar.gz'
```

The default output is `build/windows-preview-x64/RaceDriver2Recomp.exe`. The package contains source and setup resources. The player's ISO and generated runner stay local.

For offline setup, put the pinned dependency files in `downloads` inside the chosen setup directory before first launch. The upstream fetchers validate the files before unpacking them. [Pinned dependency file names](../scripts/WindowsPreviewSources.psd1)

## Windows host verification

The local candidate prepared an empty backend from the reference ISO and the pinned offline dependencies on Windows 11. It translated 207 game units and built the native runner. The executable, setup, and data directories all contained spaces and brackets, and the launcher started from outside those directories. The setup kept the source ISO at its original path and created no ISO in the setup directory. The test retried outside the agent's command sandbox after the sandbox rejected the MinGit process. See `local/portable-package-001/`.

The invalid ISO fixture returned exit code 2. A direct launch with an unprepared setup directory returned exit code 3. Neither created a build. See `local/portable-package-errors-001/`.

The original executable launched the prepared build with the previously saved '68 Mustang Challenge card. Replacing only the launcher with the build that added `--replay` reused the runner and played the recorded inputs to load the championship. It matched all 332 checkpoints through frame 4,990 on Direct3D 12 and read 147 card pages with zero writes or erases. Both the runner and card kept their original SHA-256 values. The saved challenge showed Road America and Laguna Seca with zero points for both rounds in the reference run. See `local/portable-package-001/before-update.csv`, `local/portable-package-001/after-update.csv`, and `local/portable-package-001/updated-championship-card.log`. [Career result verification](windows-probe.md#finish-a-career-round-and-resume-the-championship)

The tested replacement executable has SHA-256 `09ab390208a5d72c84fab981c494ddb72de05e4b9d5332e3d2b1780b75389c7c`. Both launcher builds used the same reference disc and pinned backend.

## Clean Windows Sandbox verification

The same executable set up the game from scratch in Windows 11 Sandbox build `26100.9606` with networking and virtual GPU acceleration disabled. The guest found no compiler, CMake, Ninja, or Git on its initial PATH. The launcher verified the offline dependencies, translated 207 game units, and built the runner in about 5 minutes and 18 seconds. It read the ISO through a read-only mapping and created no ISO in setup.

Direct launch with software graphics reached frame 780 without a memory card. A fresh process then loaded the copied '68 Mustang Challenge card, matched 332 checkpoints through frame 4,990, and read 147 card pages without writes or erases. Both the prepared runner and card kept their SHA-256 values across direct launches. The save-load run delivered 99.44 seconds of game sound in 121.11 seconds of wall time with no WASAPI underruns or dropped samples. See `local/windows-sandbox-preview-001/evidence/` for the setup, boot, replay, and checksum logs.
