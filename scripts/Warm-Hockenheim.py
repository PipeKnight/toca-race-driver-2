"""Compile VU1 programs from the player's disc during Windows Easy Setup."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


FRAME_LIMIT = 6200
LIBRARY_NAME = re.compile(r"[0-9a-f]{8}-[a-zA-Z0-9_.-]+\.dll")


def run_setup(command, work, env, log):
    with log.open("wb") as output, subprocess.Popen(
        command, cwd=work, env=env, stdin=subprocess.DEVNULL,
        stdout=output, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW,
    ) as process:
        try:
            status = process.wait(timeout=600)  # a slow PC draws the race slowly
        except subprocess.TimeoutExpired:
            subprocess.run(
                [str(Path(os.environ["SystemRoot"]) / "System32" / "taskkill.exe"),
                 "/PID", str(process.pid), "/T", "/F"],
                stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW, check=False,
            )
            if process.poll() is None:
                process.kill()
            raise
        if status:
            raise subprocess.CalledProcessError(status, command[0])


def still_loads(disc, compiler, runner, cache, names):
    """Whether this runner takes the prepared libraries. A runner removes what a version with other generated code made, so it gets copies."""
    stamp = runner.stat()
    checked = f"{runner} {stamp.st_size} {stamp.st_mtime_ns}\n"
    note = cache / ".easy-setup-loads"
    try:
        if note.read_text(encoding="utf-8") == checked:
            return True
    except (OSError, UnicodeError):
        pass
    with tempfile.TemporaryDirectory(prefix="loads-", dir=cache) as directory:
        work = Path(directory)
        (work / "vu").mkdir()
        for name in names:
            shutil.copyfile(cache / "vu" / name, work / "vu" / name)
        env = {key: value for key, value in os.environ.items() if not key.upper().startswith(("PS2_", "SDL_")) or key.upper() == "PS2_DVD_READER"}
        env.update(PS2_VU_LIVE=str(work / "vu"), PS2_VU_CXX=str(compiler), PS2_EE_LIVE="0", PS2_GS="soft", TEMP=directory, TMP=directory)
        command = [str(runner), "--disc", str(disc), "--game-dir", directory, "--no-record", "--memcard", str(work / "scratch.ps2"), "--frames", "2"]
        try:
            subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           check=True, timeout=120, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        except (OSError, subprocess.SubprocessError):
            return True  # No answer. The game itself tells more than this check could.
        if not all((work / "vu" / name).is_file() for name in names):
            return False
    note.write_text(checked, encoding="utf-8")
    return True


def warm(args):
    vu = args.cache / "vu"
    marker = vu / ".hockenheim-vu1-v1"
    if marker.is_file():
        try:
            recorded = marker.read_text(encoding="ascii").splitlines()
        except UnicodeError:
            recorded = []
        if recorded and all(LIBRARY_NAME.fullmatch(name) and (vu / name).is_file() and (vu / name).stat().st_size > 0
                            for name in recorded) \
                and still_loads(args.disc, args.compiler, args.runner, args.cache, recorded):
            return
        marker.unlink(missing_ok=True)

    # One attempt that failed or was cut off must not hold up every start of the game. Only a new setup or another runner tries again.
    stamp = args.runner.stat()
    attempt = f"{args.runner} {stamp.st_size} {stamp.st_mtime_ns}"
    tried = args.cache / ".hockenheim-tried"
    if not args.progress and tried.is_file() and tried.read_text(encoding="utf-8", errors="replace") == attempt:
        print("The opening was not prepared completely last time. The game compiles the rest while it runs. A new setup tries again.", flush=True)
        return
    args.cache.mkdir(parents=True, exist_ok=True)
    tried.write_text(attempt, encoding="utf-8")

    if args.progress:
        print("progress 0.90 Preparing Hockenheimring VU1 code", flush=True)
    args.cache.mkdir(parents=True, exist_ok=True)
    log = args.cache / "hockenheim-vu1.log"
    with tempfile.TemporaryDirectory(prefix="hockenheim-", dir=args.cache) as directory:
        work = Path(directory)
        staging = work / "vu"
        env = {key: value for key, value in os.environ.items()
               if not key.upper().startswith(("PS2_", "SDL_")) or key.upper() in ("PS2_DVD_READER", "PS2_GPU_BACKEND")}
        env.update(PS2_VU_CXX=str(args.compiler), PS2_VU_LIVE=str(staging),
                   PS2_VU_LIVE_DRAIN="1", PS2_EE_LIVE="0", TEMP=directory, TMP=directory)

        # Create a disposable career with autosave disabled and enter the opening DTM event.
        command = [
            str(args.runner), "--disc", str(args.disc), "--pal", "--no-record",
            "--game-dir", directory, "--memcard", str(work / "scratch.ps2"),
            "--frames", str(FRAME_LIMIT),
        ]
        for press in (
            "2850:start:15", "3350:cross:12", "3650:cross:12",
            "3950:cross:12", "4250:cross:12", "4450:left:12", "4550:cross:12",
            "4850:cross:12", "5100:start:12", "5400:cross:12", "5750:cross:12",
        ):
            command.extend(("--press", press))
        run_setup(command, work, env, log)

        libraries = sorted(file for file in staging.glob("*.dll") if LIBRARY_NAME.fullmatch(file.name))
        output = log.read_text(encoding="utf-8", errors="replace")
        # Menu draws do not use GIF path 1 in the verified setup route.
        if (not libraries or any(not item.stat().st_size for item in libraries) or f"stopped after {FRAME_LIMIT} frames" not in output
                or not re.search(r"^\[gif\] path 1 tags: packed [1-9]", output, re.MULTILINE)):
            raise OSError("The setup run did not reach the race and produce a VU1 cache.")

        vu.mkdir(exist_ok=True)
        for file in libraries:
            target = vu / file.name
            if not target.is_file() or target.stat().st_size == 0:
                file.replace(target)
        complete = work / marker.name
        complete.write_text("".join(f"{file.name}\n" for file in libraries), encoding="ascii")
        complete.replace(marker)
        tried.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for path in ("disc", "runner", "compiler", "cache"):
        parser.add_argument("--" + path, required=True, type=lambda value: Path(value).resolve())
    parser.add_argument("--progress", action="store_true")
    try:
        warm(parser.parse_args())
    except (OSError, UnicodeError, subprocess.SubprocessError) as error:
        print(f"Hockenheimring warm-up: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
