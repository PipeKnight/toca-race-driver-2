"""A second start while the game runs is refused. The runtime would open it without a memory card."""
from importlib import util
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

SCRIPTS = Path(__file__).resolve().parent
MESSAGE = "The game is already running. Close it before you start it again."


class SecondStartTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name)
        self.lock = self.data / "toca-sles-52638.ps2.lock"

    @unittest.skipIf(os.name == "nt", "the start script of Linux and macOS")
    def test_linux(self):
        import fcntl
        text = (SCRIPTS / "AppRun").read_text(encoding="utf-8")
        block = text[text.index("if ((save && !prepare)); then"):]
        block = block[:block.index("\nfi\n") + 4]
        self.assertLess(text.index(block), text.index('exec "$runner"'))

        def start(save=1, prepare=0):
            script = f"set -euo pipefail; die() {{ echo \"$2\"; exit $1; }}; data=$1 serial=sles-52638 save={save} prepare={prepare}\n{block}\necho plays"
            run = subprocess.run(["bash", "-c", script, "bash", str(self.data)], capture_output=True, text=True)
            return run.returncode, run.stdout.strip(), run.stderr

        self.assertEqual(start(), (0, "plays", ""))
        self.assertEqual(start(), (0, "plays", ""))  # the file stays behind, the lock does not
        with self.lock.open("w") as game:
            fcntl.flock(game, fcntl.LOCK_EX)
            self.assertEqual(start(), (3, MESSAGE, ""))
            self.assertEqual(start(save=0), (0, "plays", ""))  # such a start needs no card
            self.assertEqual(start(prepare=1), (0, "plays", ""))
        self.assertEqual(start(), (0, "plays", ""))

    @unittest.skipUnless(os.name == "nt", "the start script of Windows")
    def test_windows_script(self):
        import ctypes
        text = (SCRIPTS / "Launch-Windows.ps1").read_text(encoding="utf-8-sig")
        block = text[text.index("    if (!$NoSave -and !$SetupOnly) {"):]
        block = block[:block.index("\n    }\n") + 7]
        script = self.data / "start.ps1"

        def start(options=""):
            script.write_text("param([switch]$NoSave, [switch]$SetupOnly)\n$ErrorActionPreference = 'Stop'\n"
                              f"$DataDirectory = '{self.data}'\n$identity = [pscustomobject]@{{serial = 'SLES-52638'}}\n"
                              f"try {{\n{block}\n'plays' }} catch {{ $_.Exception.Message }}\n", encoding="utf-8")
            run = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), *options.split()],
                                 capture_output=True, text=True, stdin=subprocess.DEVNULL)
            return run.stdout.strip()

        self.assertEqual(start(), "plays")
        self.lock.touch()  # a crash left it behind
        self.assertEqual(start(), "plays")
        kernel = ctypes.WinDLL("kernel32")
        kernel.CreateFileW.restype = ctypes.c_void_p
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        game = kernel.CreateFileW(str(self.lock), 0xC0000000, 0, None, 4, 0x04000080, None)  # as the runtime does
        self.assertNotIn(game, (None, ctypes.c_void_p(-1).value))
        try:
            self.assertEqual(start(), MESSAGE)
            self.assertEqual(start("-NoSave"), "plays")
            self.assertEqual(start("-SetupOnly"), "plays")
        finally:
            kernel.CloseHandle(game)
        self.assertEqual(start(), "plays")

    def windows(self):
        spec = util.spec_from_file_location("runner", SCRIPTS / "Run-PreparedWindows.py")
        module = util.module_from_spec(spec)
        with patch.dict(sys.modules, {} if os.name == "nt" else {"msvcrt": MagicMock()}):
            spec.loader.exec_module(module)
        return module

    def test_windows(self):
        module = self.windows()
        args = SimpleNamespace(DataDirectory=self.data, Fullscreen=False, Widescreen=False, NoSave=False, FrameLimit=0,
                               Replay=None, RoadAmericaDirectory=None, DtmModDirectory=None)

        def start():
            with patch.object(module.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
                module.start_runner(args, 'disc.iso', 'cc', 'ps2run.exe', self.data / 'cache', {'serial': 'SLES-52638', 'video': 'PAL'})
            return run.call_args.args[0]

        self.assertIn("--memcard", start())
        self.lock.touch()  # a crash left it behind
        self.assertIn("--memcard", start())
        opened = open

        def held(file, *rest, **more):  # what Windows says while the game holds the file
            if str(file) == str(self.lock):
                raise PermissionError(13, "Permission denied")
            return opened(file, *rest, **more)

        with patch("builtins.open", held):
            with self.assertRaisesRegex(OSError, MESSAGE):
                start()
            args.NoSave = True
            self.assertNotIn("--memcard", start())


if __name__ == "__main__":
    unittest.main()
