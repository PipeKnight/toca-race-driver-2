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

The opening DTM event loaded Hockenheimring and put the player in the red Audi on lap three. A local QA driver used virtual throttle, brake, and left-stick inputs to finish the event. The unmodified windowed runner replayed the recorded input and matched all 871 checkpoints. The Windows WASAPI device received 261.22 seconds of 48 kHz stereo output without an underrun or a dropped sample. Startup compilation slowed some intervals, with sound stretched during 54.70 seconds of playback. See `local/race-auto-check-002/` and `local/race-native-replay-001/`.

The normal runner advanced from the post-race cutscene to the trailer and wrote the 2% career autosave. The card matched the QA run byte for byte and passed the filesystem and ECC checks. The cold run again read 147 pages and wrote zero. It showed 2% in the profile selector, loaded the same progress, and offered the first career season. See `local/career-native-after-intro-001/` and `local/cold-career-001/`.

The original game on PCSX2 2.8.2 cold-loaded a copy of the native career autosave. It opened the same first-season championship selector with the Convertible World Tour and '68 Mustang Challenge offers. The card SHA-256 stayed unchanged through shutdown. The comparison used an isolated PCSX2 profile and a BIOS already configured for RD2 reference runs. See `local/pcsx2-reference/snaps/` and the [PCSX2 portable mode documentation](https://pcsx2.net/docs/configuration/general/#portable-mode).

## Finish a career round and resume the championship

The '68 Mustang Challenge ran both Road America laps with 19 opponents. The ordinary runner matched all 1,888 checkpoints in the recorded input and reached the finish in **8:51.78**. Race Results classified Player 1 in 20th, 3:19.46 behind the winner, and Championship Data recorded zero points for that round. Continuing wrote the between-round autosave and selected Laguna Seca. A cold launch from a copy of the autosave showed Road America's zero points, selected Laguna Seca, and reached the next starting grid. The card passed the filesystem and ECC checks. The cold run read 147 pages and wrote zero. See `local/road-america-native-001/`, `local/road-america-results-continue/`, `local/road-america-career-advance-002/`, and `local/cold-laguna-001/`.

The game's Save Replay screen wrote the Road America race to a separate card. The simulator's Load Replay screen on a cold launch listed Road America with the 1968 Ford Mustang. The game loaded it from the card and played the opening portion through several trackside camera changes on the pit straight and first corner. Pause stopped the field in place. The card passed the filesystem and ECC checks and kept the same SHA-256 during the cold load and playback. See `local/road-america-save-replay-002/`, `local/cold-race-replay-002/`, `local/cold-race-replay-003/`, and `local/cold-race-replay-cameras-001/`.

The cold-loaded Laguna Seca round finished after two laps in **7:25.72**. The ordinary runner matched all 1,587 checkpoints when replaying the recorded inputs. The championship table showed Player 1 tied for ninth with zero points. The game returned to its restart-points screen and offered another attempt at Laguna Seca. On a subsequent cold launch, the same screen showed zero points for both rounds. The final card passed the filesystem and ECC checks. The cold run performed 147 page reads and zero writes, preserving the SHA-256. See `local/laguna-career-001/`, `local/laguna-native-001/`, `local/laguna-career-results-001/`, and `local/cold-championship-result-001/`.

The same Windows build also cold-loaded the championship result with `PS2_GPU_BACKEND=vulkan` on the RTX 4070. It read 147 pages and wrote zero, preserving the final card hash. This was a headless menu and card test. See `local/cold-vulkan-championship-001/`.

## Check simulator modes

The Free Race test selected a one-lap DTM event at Hockenheimring, finished with a 21-car field, and opened Race Results. Player 1 was classified 21st, 3:01.24 behind the winner. The game wrote the profile, returned to the simulator menu, and the card passed the filesystem and ECC checks. See `local/free-race-menu-001/`, `local/free-race-hockenheim-001/`, and `local/free-race-results-001/`.

A cold launch with two virtual pads entered local multiplayer, accepted car choices on both ports, and loaded a six-car split-screen race at Hockenheimring. In the first controller check, player 1 reached 28 km/h while player 2 stayed at zero. In the next check, player 2 accelerated to 18 km/h as player 1 slowed to 5 km/h. The card stayed byte-identical. While the cars overlapped, one rear view showed a stippled blend that cleared when the cars separated. See `local/split-screen-cold-input-001/control-check.png`.

Both players completed a one-lap DTM split-screen race at Adria Raceway. The results classified player 1 fifth in **3:20.65** and player 2 sixth in **3:21.32**. The first player's body showed heavy stippling in the upper view at the finish. Direct3D 12 and the software renderer showed the same effect from the same checkpoint. Comparison with PCSX2 remains open. See `local/adria-split-results-001/` and `local/adria-split-software-check-001/compare.png`.

A two-controller movie selected the same one-lap event in PCSX2 2.8.2 and accepted inputs on both ports. The menu inputs reached the Adria grid with both ABT-Audi TT-Rs. The recorded steering lost alignment with the race line, and both cars reached the outside barrier without reproducing the native finish. Both bodies were opaque in the captured barrier scene. The finish comparison still needs a PCSX2 lap that reaches the line. The movie and screenshot are under `local/pcsx2-reference/`.

The native split-screen finish opened an instant replay from the first player's Square input. The replay used a full-screen trackside camera and showed the field from the same race. Save Replay from the Race Results screen wrote the race to the second slot on a separate card. The card logged 316 page writes and passed the filesystem and ECC checks. PCSX2 2.8.2 cold-loaded the second slot from a copy of that card and showed the Adria field under the same Vodafone gantry. The PCSX2 card retained the source card's SHA-256. The live split-screen finish comparison remains open. See `local/adria-split-watch-replay-001/frames/frame_21820.png`, `local/adria-split-save-005/run.log`, and `local/pcsx2-reference/snaps/adria-saved-replay.jpg`.

The Time Trial test created a ghost slot and drove a Hockenheimring lap with the ABT-Audi TT-R. The lap timer restarted at the line. The game wrote the card when ending the session, and a cold launch listed the stored Hockenheimring ghost as the AMG-Mercedes CLK at **1:53.95**. Load Existing Ghost Car restored the ghost and opened the track. The load and playback read 227 pages and wrote zero, preserving the card hash. The slow Audi lap left the reference time in place. Setting and saving a new personal ghost remains open. See `local/time-trial-hockenheim-001/`, `local/time-trial-exit-confirmed-001/`, and `local/cold-time-trial-load-001/`.

## Open window presentation issue

A separate Direct3D 12 windowed startup logged two long calls while submitting and presenting a frame, at 16.016 and 30.008 seconds. The WASAPI queue ran dry twice, at guest frames 3,615 and 11,801. The run logged no dropped samples. The Windows System event log contained no entries in the test interval. The test established the symptom and left the host-side trigger and reliable desktop input acceptance open. See `local/desktop-input-001/run.log`.

A second cold Direct3D 12 windowed startup used the same executable, ISO, neutral input, starting card, RTX 4070, and WASAPI device. With `PS2_PRESENT_LOG=1` and `PS2_HITCH_LOG=100`, it reached the 13,500-frame limit with no presentation exceeding the 100 ms reporting threshold, no audio underruns, and no dropped samples. The memory card kept the starting SHA-256. The guest clock used the current time on each startup. The pauses did not recur at the original frame numbers in this repeat. See `local/desktop-input-dx12-profile-002/run.log`.

A third cold run replayed the original recording with its original guest clock and starting card. Direct3D 12 matched all 900 checkpoints through frame 13,500. With the same presentation instrumentation, the run logged no presentation over 100 ms, no WASAPI underruns, and no dropped samples. The repeat rules out those recorded guest frames and input as a sufficient trigger on this host. See `local/desktop-input-dx12-exact-003/run.log`.

The first windowed launch from the portable package logged a 7.826-second submit-and-present call and one WASAPI underrun at guest frame 5,738. The 10,000-frame run used the RTX 4070, Direct3D 12, and the newly prepared runner. This launch used the combined timing log. See `local/portable-package-001/direct-championship-card.log`.

The portable launcher replayed that run with the same card and guest clock on Direct3D 12 and Vulkan. Both Mailbox runs matched all 666 checkpoints through frame 10,000. On Direct3D 12, queue submission took 102.9 ms near frame 215. At frame 225, `SDL_PollEvent` took 1,057.1 ms and the emulation thread waited 1,082.1 ms for the window thread. That frame logged the only WASAPI underrun, with about 0.89 seconds of silence overall and zero dropped samples. The Vulkan run logged zero underruns, zero drops, and no presentation over the 100 ms reporting threshold. Windows Sandbox ran in the background during both tests. The cause of the multi-second submit-and-present calls remains open. See `local/portable-package-mailbox-profile-001/run.log` and `local/portable-package-vulkan-profile-001/run.log`.

## Windows Easy Setup and Racing triggers on SLES-52638

The local candidate with the SDL2 and wgpu extraction fixes completed Easy Setup from its ZIP in empty tool and player directories. The disc was identified as PAL `SLES-52638` version `1.02`, and the extracted ELF matched the reference above. Direct Play from the same package reached the 180-frame limit in a separate smoke test with saving disabled.

The pinned backend's SDL virtual controller test passed 62 Classic checks and 64 Racing triggers checks through the PS2 pad protocol after correcting the test's quick-menu input. On Hockenheimring, recorded trigger pressure reached 63 and 254 for both Cross and Square. Adding digital Cross during a partial right-trigger press changed the guest pressure to 255. Releasing Cross restored 127, and releasing the trigger cleared the button. The Audi accelerated with the right trigger and slowed with its brake lights on under the left trigger. The test used an SDL virtual controller and a scratch memory card.

## Hockenheimring cold and repeat frame times

The windowed runs used 1× internal resolution, Vulkan on the RTX 4070, and SDL dummy audio. Both started from the same 0% career card, drove the same virtual pad inputs, and reached frame 5,551 with the same final guest cycle count. Frame captures and presentation diagnostics were enabled in both runs.

| Guest frames | Cache | Frame-time p95 | Longest frame | Frames over 100 ms | VU1 interpreter calls |
| --- | --- | ---: | ---: | ---: | ---: |
| Race entry, 4250–4785 | Cold | 89.24 ms | 296.72 ms | 11 | 319,990 |
| Race entry, 4250–4785 | Repeat | 32.73 ms | 66.82 ms | 0 | 27 |
| On track, 4786–5551 | Cold | 31.27 ms | 63.12 ms | 0 | 109 |
| On track, 4786–5551 | Repeat | 34.24 ms | 62.57 ms | 0 | 47 |

The repeat loaded 36 compiled vector programs before starting the game. Neither run logged a synchronous EE translation pause. The worst cold frame coincided with 8,433 VU1 interpreter calls at frame 4635. Vulkan also reused its shader cache on the repeat. These results identify VU1 warm-up at race entry as the next setup improvement to test. The on-track interval shows no measured frame-time improvement from warming the cache. See `build/rd2-retail/{cold,repeat}/frames.csv`, `run.log`, and `race.inputs`.
