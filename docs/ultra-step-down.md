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
