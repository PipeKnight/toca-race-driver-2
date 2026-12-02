# Linux native probe

The Linux build uses the same [PAL reference disc](windows-probe.md) and [pinned backend source archive](https://github.com/exoteric33/ps2-native-recomp/releases/download/v0.0.5/ps2-native-recomp-v0.0.5.zip) as the Windows build. The probe was built with Clang 18, CMake, Ninja, Git, Python 3, the SDL2 development files, and the backend's Vulkan dependencies on Ubuntu 24.04 x86-64.

```bash
disc='/path/to/DTM Race Driver 2.iso'
source='/path/to/ps2-native-recomp-v0.0.5.zip'
bash scripts/Build-LinuxProbe.sh "$disc" "$source"

runner=local/linux/ps2-native-recomp-0.0.5/build/native-rd2-sles-52638/ps2run
data="$PWD/local/linux/player"
mkdir -p "$data"
PS2_GS=cpu "$runner" --disc "$disc" --pal --window --game-dir "$data" --memcard "$data/rd2.ps2"
```

The optional third build argument is a compatible Linux backend's `third_party` directory. When supplied, the script can reuse its wgpu-native files. The disc stays at its original path and the backend links to it from the ignored build directory.

The WSL2 run used the software renderer and dummy audio. It reached the title screen at PAL frame 2,800 and cold-loaded the original Windows test profile at frame 3,420. The card reported 147 page reads and zero writes, and its SHA-256 stayed unchanged. Local evidence is in `local/linux-build.log` and `local/linux/cold-profile-001/`. Desktop graphics, physical controls, audible sound, race completion, and distribution on Linux remain separate acceptance checks.

A second WSL2 run loaded the Windows Hockenheimring checkpoint at frame 13,240 and replayed the recorded pad input through frame 13,901. The race position, speed, and timing HUD matched the Windows captures at frames 13,300, 13,600, and 13,900. The memory card hash stayed unchanged. See `local/linux/race-start-001/`.
