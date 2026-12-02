# Windows 11 native probe

| Reference component | Verified value |
| --- | --- |
| Boot file | `SLES_526.38` |
| Disc revision and video mode | `1.02`, PAL |
| ISO size | 4,687,331,328 bytes |
| ISO SHA-256 | `98b1b77992f7b091b99129060e35e515903ed91fa5ed68007d51038f8af43bdc` |
| ELF SHA-256 | `64457f06ef5331e2627e14b694607fbed9d455f263a3d9e614b69490af4b6ceb` |

Use the [v0.0.5 source ZIP](https://github.com/exoteric33/ps2-native-recomp/releases/download/v0.0.5/ps2-native-recomp-v0.0.5.zip). The build script checks its SHA-256 before extraction. Prepare an upstream Windows toolchain with `scripts/portable.ps1` from that release and use the resulting directory containing `env.ps1`. An existing toolchain prepared for the same backend release can be reused. `-DependencyCache` optionally reuses existing SDL2, wgpu-native, and DXC files from an upstream `third_party` directory.

Run this in a dedicated PowerShell session from the repository root.

```powershell
$disc = 'C:/Discs/DTM Race Driver 2.iso'
$source = 'C:/Tools/ps2-native-recomp-v0.0.5.zip'
$toolchain = 'C:/Tools/ps2-native-recomp-0.0.5/tools/portable'
./scripts/Build-WindowsProbe.ps1 -Disc $disc -BackendArchive $source -PortableToolchain $toolchain
```

In the same session, start the prepared runner with an isolated card.

```powershell
$backend = 'local/ps2-native-recomp-0.0.5'
$data = (New-Item -ItemType Directory -Force 'local/player').FullName
$env:PS2_GS = 'gpu'
$env:PS2_GPU_BACKEND = 'd3d12'
& "$backend/build/native-rd2-sles-52638/ps2run.exe" --disc $disc --pal --window --game-dir $data --memcard "$data/rd2.ps2"
```

The build translated the reference ELF into 207 C++ units and linked the runner with the unmodified upstream runtime. On an RTX 4070 under Windows 11, the Direct3D 12 run reached the DTM Race Driver 2 title screen by PAL frame 2,800 and stopped at frame 2,900. A recorded Start press at frame 2,850 reached the profile selector. Local evidence is in `local/windows-build.log`, `local/boot-002/`, and `local/menu-001/`.

The game formatted a scratch card, created the Player 1 profile, and showed the autosave prompt. The card contained the PAL `BESLES-52638` save and passed the filesystem and ECC checks. A separate process started from power-on with a copy of the card. The profile appeared at frame 3,180 and selecting it showed the successful load prompt by frame 3,420. The cold run read 147 pages, wrote zero pages, and preserved the card SHA-256. See `local/front-end-001/` and `local/cold-profile-001/`.

The opening DTM event loaded Hockenheimring and put the player in the red Audi on lap three. The native runner accepted recorded throttle and analog steering while the race clock advanced. The Audi accelerated from zero to 72 mph and changed heading. The test used the dummy audio driver. Race completion, a result autosave, an audible race comparison, and physical input remain open. See `local/front-end-002/` and `local/drive-001/`.
