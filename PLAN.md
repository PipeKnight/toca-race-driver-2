# Project plan

## Initial Windows milestone

- [x] Identify the reference disc by boot executable, region, revision, and checksum.
- [x] Translate the reference ELF and build the native Windows runner with a pinned upstream release.
- [x] Boot from the ISO through the title screen and open the profile selector.
- [x] Create and autosave a profile on a separate memory card. Cold-load it and verify that the card passes the filesystem and ECC checks.
- [x] Start the opening Hockenheimring event and verify the response to recorded throttle and steering inputs.
- [x] Finish the opening Hockenheimring event. Verify steering, throttle and braking, windowed audio output, the career autosave, and the 2% completion marker after a cold launch.
- [x] Finish an ordinary race from the starting grid. Verify the Road America classification, a saved replay, and the next championship round after a full restart. Cold-load a copy of the native career card in PCSX2.
- [x] Complete both rounds of the first championship across a restart and verify the championship result. The restart-points screen retained the zero-point results for Road America and Laguna Seca.
- [ ] Compare representative race rendering and audio with PCSX2.
- [ ] Reproduce and isolate the two long Direct3D 12 window presentation calls and their associated audio underruns.
- [ ] Prototype VU1 warm-up for the opening Hockenheimring race during Windows Easy Setup. Compare race-entry stalls with a cold cache on the same retail disc. See the [cold and repeat measurements](docs/windows-probe.md#hockenheimring-cold-and-repeat-frame-times).
- [x] Finish a one-lap Free Race, complete a timed lap and cold-load a stored ghost, and verify both controller ports in split-screen.
- [x] Complete a split-screen race and verify that both players are classified.
- [ ] Save a new personal ghost. Exercise the remaining race rules and verify hardware controls.
- [ ] Compare the first player's stippled body at the Adria Raceway split-screen finish with the original on PCSX2.
- [x] Package a portable Windows executable and verify first setup, repeat launch, and in-place launcher replacement with an existing card on the Windows 11 host.
- [x] Set up the portable executable in an offline Windows 11 Sandbox without development tools and cold-load the existing card using software graphics.

## Subsequent milestones

- [x] Compile the x86-64 Linux runner and verify title-screen startup and cold profile loading under WSL2.
- [ ] Verify desktop Linux graphics, audio, input, and race saving. Test the AppImage and ready-to-run `.tar.gz` distribution on SteamOS or Bazzite.
- [ ] Build and verify the macOS runner.
- Record additional PS2 revisions and languages as separate compatibility targets.
- Document the PS2 resource layouts, AI profile lookup, and track selection from evidence on the reference disc. Keep RD3 conversion and runtime work in its own repository.
