# Switching from Ultra to 4×

If the grid runs slowly at 6×, open the graphics menu and lower the internal
scale to 4×. Output resolution can stay the same. The change is manual.

When the game starts at 6× or 8× with normal prewarming, it now prepares
the 4× shaders too. This can add startup time. The renderer still allocates
the new VRAM buffers only when switching scales. The default Windows path
for discrete NVIDIA adapters on Vulkan and Direct3D 12 can also transfer
the resolved image directly on the GPU. The ordinary CPU transfer remains
available for diagnostics and texture overrides.

## Regression check

Use the PAL Mustang Challenge Laguna Seca grid on Vulkan with a 1280×720
window. Record 810 fields, changing from 6× to 4× after 180 fields. Check
for prepared and reused 4× programs, an on-device VRAM expansion and a
2044×2044 internal image. For the control, disable both new paths with
`PS2_PREWARM_STANDARD=0` and `PS2_GPU_SCALE_COPY=0`. Restart each run.
Compare captures before and after the switch. Repeat without capture in
reverse order because driver caches can affect the first run.

| Run on RTX 4070 | Largest interval near switch, control | Updated |
| --- | ---: | ---: |
| With four captures | 1282.70 ms | 119.40 ms |
| Without captures, reverse order | 163.46 ms | 47.76 ms |

All four image pairs matched. Only the first control ran out of audio.
The runs shared a driver cache. They show a reduction in the tested pause
and do not isolate the cost of each optimization. Sustained 6× frame rate
is a separate issue. The 8× and Direct3D 12 paths need separate timing.

## Sustained rendering at increased scale

Laguna Seca repeatedly draws small indexed sprites into a 32-bit target. When fixed UVs, region repeat, magnification and negative fixed LOD bias select only the base texture, the renderer can batch the draws at higher scales too. The exact word and depth overlap checks still apply. The live and hardware paths are excluded. To compare with the earlier policy at 2× and above, set PS2_BATCH_BASE_SPRITES=0 for one run and then unset it. Run scripts/check_indexed_feedback.py against the prepared runtime/src/gs/gpu/gpu.cpp with a C++17 compiler.

Repeat the Mustang Challenge grid at Laguna Seca on PAL, at fixed scale and with the same warm game caches. For the 2× Vulkan capture, fields 5690, 5900, 6100 and 6300 matched byte for byte. Snapshot dispatches fell from 625,940 to 6,336 over 815 submissions. These are counts of GPU operations, not wall time.

Without captures, exclude the first 40 fields and measure the next 770. On Windows with an RTX 4070, the two 6× Vulkan runs changed from 42.8 to 45.0 and 38.8 to 43.1 fields/s. Direct3D 12 changed from 33.6 to 43.9. Initial presentation can still stall. The first 40 fields included a 183 ms wait on the updated Direct3D 12 run. The runs do not establish locked 50 Hz or full race stability.
## Restoring a native checkpoint at 6× or 8×

The NVIDIA compute path can upload the original 4 MiB once and let the existing resolve shader populate the samples. This avoids creating and uploading a 144 MiB or 256 MiB temporary array. Other input scales, custom shaders, texture overrides and diagnostic modes keep their previous paths. Set `PS2_GPU_RESTORE=0` to compare, then remove the variable.

On the PAL Laguna Seca grid, load the same native checkpoint at field 5511, resume with the same input and compare the log entry for the state message with `PS2_HITCH_LOG=20`. On an RTX 4070 the 6× message took 201.6 ms on the CPU path and 45.6 ms on the GPU path with Direct3D 12. On Vulkan it took 112.0 and 7.0 ms in the reverse test order. These are individual timings under variable load. The first presentation can still stall. Recorded frames 5550, 5600, 5680 and 5800 matched at 6× on both backends. Frames 5525, 5560, 5590 and 5660 also matched at 8× on Vulkan.

