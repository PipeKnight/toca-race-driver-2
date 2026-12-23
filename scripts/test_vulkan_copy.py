from pathlib import Path
import runpy
import unittest

launcher = runpy.run_path(str(Path(__file__).with_name("Run-PreparedWindows.py")))
apply = launcher["configure_vulkan_copy"]


class VulkanCopyTest(unittest.TestCase):
    def test_first_launch(self):
        for scale in ("1", "2", None):
            env = {"PS2_GPU_BACKEND": "vulkan"}
            if scale:
                env["PS2_SCALE"] = scale
            self.assertTrue(apply(env))
            self.assertEqual(env["PS2_GPU_BACKEND"], "vulkan")
            self.assertEqual(env["PS2_SDL_RENDERER"], "1")
            self.assertEqual(env["SDL_RENDER_DRIVER"], "direct3d11")
            self.assertFalse(apply(env))

    def test_guardrails(self):
        self.env = {"PS2_GPU_BACKEND": "vulkan", "PS2_SCALE": "2"}
        for key, value in (("PS2_SCALE", "3"), ("PS2_SCALE", "4"), ("PS2_GPU_BACKEND", "dx12"), ("PS2_GPU_BACKEND", ""),
                           ("PS2_TOCA_SDL_PRESENT", "0"), ("PS2_TOCA_SDL_PRESENT", "1"),
                           ("PS2_TOCA_RETRY_VULKAN", "0"), ("PS2_LOW_SPEC_PROFILE", "low-spec"),
                           ("PS2_ONE_THREAD", "1"), ("SDL_RENDER_DRIVER", "opengl"), ("PS2_SDL_RENDERER", "1")):
            env = {**self.env, key: value}
            self.assertFalse(apply(env))
            self.assertEqual(env, {**self.env, key: value})
