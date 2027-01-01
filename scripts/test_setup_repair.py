"""Exercise the failure path with a private test directory and no disc."""

import importlib.util
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


@unittest.skipUnless(os.name == "nt", "Windows setup")
class CacheTest(unittest.TestCase):
    def test_interrupted_repair(self):
        source = Path(__file__).with_name("Warm-Hockenheim.py")
        spec = importlib.util.spec_from_file_location("prepare", source)
        stage = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(stage)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vu = root / "vu"
            vu.mkdir()
            marker = vu / ".hockenheim-vu1-v1"
            filename = "12345678-unit.dll"
            marker.write_text(filename, encoding="ascii")
            (vu / filename).touch()
            runner = root / "ps2run.exe"
            runner.write_bytes(b"program")
            with patch.dict(os.environ, PS2_GPU_BACKEND="vulkan"):
                args = SimpleNamespace(cache=root, runner=runner, disc="disc", compiler="cc", progress=False)
                with patch.object(stage, "run_setup", side_effect=OSError("test failure")) as start:
                    with self.assertRaises(OSError):
                        stage.warm(args)
                    env = start.call_args.args[2]
            self.assertEqual(env["PS2_GPU_BACKEND"], "vulkan")
            self.assertFalse(marker.exists())
            self.assertFalse(list(root.rglob("*.ps2")))
