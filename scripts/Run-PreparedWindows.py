"""Start a prepared Race Driver 2 runner using its installed Python toolchain."""

import argparse
import json
import os
import re
import statistics
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path


SUPPORT = Path(__file__).resolve().parent
PREPARE_FIRST = 'Run --prepare with this disc before using --direct.'


def ensure_pthread_runtime(compiler, runner):
    """Retry transient Windows file locks, including a concurrent first launch."""
    for pause in (0.05, 0.1, 0.2, 0.4, 0.8):
        try:
            return stage_pthread_runtime(compiler, runner)
        except OSError as error:
            if not isinstance(error, PermissionError) and getattr(error, "winerror", None) not in (32, 33):
                raise
            time.sleep(pause)
    stage_pthread_runtime(compiler, runner)


def stage_pthread_runtime(compiler, runner):
    """Repair a cached MinGW runner using its own pinned toolchain."""
    source = compiler.with_name('libwinpthread-1.dll')
    target = runner.with_name(source.name)
    if target.is_file() and target.stat().st_size:
        return
    if not source.is_file() or not source.stat().st_size:
        raise OSError('Missing libwinpthread-1.dll in the LLVM-MinGW toolchain. '
                      'Restore the setup tools and run --prepare again.')
    # Keep partially written DLLs out of the loader search path.
    with tempfile.TemporaryDirectory(dir=runner.parent) as tmp:
        staged = Path(tmp) / source.name
        shutil.copyfile(source, staged)
        staged.replace(target)


def read_identity(disc, backend, archive):
    sys.path.insert(0, str(backend / 'scripts'))
    from disc import Image

    inspect = runpy.run_path(str(SUPPORT / 'Inspect-GameDisc.py'))['inspect']
    manifest = json.loads((SUPPORT / 'recomplauncher.json').read_text(encoding='utf-8-sig'))
    image = Image(str(disc))
    with closing(image.file):
        return inspect(image, manifest['inputs'][0]['check']['ids'], archive)


def report_video(log_path, requested):
    """Emit only known fields to launchers that collect console output."""
    # Do not forward arbitrary log lines, arguments, file paths or environment values.
    fields = {}
    if requested in ("1", "2", "3", "4", "6", "8", "auto", "low-spec", "low-spec-single"):
        fields["requested-scale"] = requested
    patterns = (
        ("window", rb"\[video\] requested [0-9]+x[0-9]+, SDL ([0-9]{1,5}x[0-9]{1,5}), .*"),
        ("viewport", rb"\[video\] surface [0-9]+x[0-9]+, viewport ([0-9.]{3,10}x[0-9.]{3,10}) at [0-9.,-]+, aspect (4:3|16:9|wide-camera)"),
        ("render", rb"\[video\] render ([1-468]x) ([0-9]{1,5}x[0-9]{1,5})"),
        ("api", rb"\[gpu\] graphics API: (Vulkan|Direct3D 12|D3D12|DX12|Metal|OpenGL)(?: .*)?"),
        ("auto-start", rb"\[video\] Auto scale starts at (2x)"),
        ("observed-switch", rb"\[gpu\] resolution scale switched to ([1-468]x)"),
        ("queue-error", rb"\[queue\] Startup (failed)\. Free some memory and restart the game\."),
        ("audio-dry", rb"\[audio\] the device got .*? the queue ran dry ([0-9]{1,9}) times? .*"),
    )
    try:
        # Keep post-run I/O bounded even for long sessions and verbose diagnostics.
        with log_path.open("rb") as stream:
            first = stream.read(65536)
            if len(first) == 65536:
                size = stream.seek(0, 2)
                stream.seek(max(65536, size - 65536))
                if size > 131072:
                    first = first.rpartition(b"\n")[0] + b"\n"
                    stream.seek(-1, 1)
                    if stream.read(1) != b"\n":
                        stream.readline(65536)
                first += stream.read(65536)
    except OSError:
        return
    # Restrict the summary to one observed resolution per scale.
    # Each entry describes sampled display updates, independent of animation FPS.
    cadence = {}
    for line in first.splitlines():
        if not line.startswith((b"[video]", b"[gpu]", b"[audio]", b"[queue]", b"[present]", b"[hitch]")) or len(line) > 512:
            continue
        # Report sampled stalls separately from cadence. A single multi-second
        # wait can disappear in a median. Never forward arbitrary status text.
        if line.startswith(b"[hitch]"):
            # Optional PS2_HITCH_LOG peaks can come from different frames.
            # Do not attribute an entire wait to the GPU or add the peaks.
            for keys, pattern in (
                (("poll",), rb"\[hitch\] SDL_PollEvent took ([0-9]{1,9}\.[0-9]) ms "
                            rb"\(it returned (?:nothing|an event), event type 0x[0-9a-f]{1,8}\)"),
                (("surface", "submit", "present"),
                 rb"\[hitch\] hand-over of a picture took [0-9]{1,9}\.[0-9] ms: flush [0-9]{1,9}\.[0-9], "
                 rb"waiting for the next screen picture ([0-9]{1,9}\.[0-9]), "
                 rb"submit ([0-9]{1,9}\.[0-9]), present ([0-9]{1,9}\.[0-9])"),
                (("frame",), rb"\[hitch\] frame [0-9]+ took ([0-9]{1,9}\.[0-9]) ms: waited for the window "
                             rb"thread [0-9]+\.[0-9] ms, for the sound [0-9]+\.[0-9] ms; the emulation thread "
                             rb"itself used [0-9]+\.[0-9] ms of CPU; sound queued [0-9]+ ms"),
            ):
                match = re.fullmatch(pattern, line)
                if match:
                    for part, raw in zip(keys, match.groups()):
                        key = f"sampled-{part}-ms"
                        if float(raw) >= 50 and float(raw) > float(fields.get(key, 0)):
                            fields[key] = raw.decode("ascii")
                    break
            continue
        if line.startswith(b"[present]"):
            stall = re.fullmatch(
                rb"\[present\] (?:getting the next screen picture: status [A-Za-z0-9_]+ after "
                rb"([0-9]{1,9}) ms \(problem [0-9]+\)|submitting and presenting a picture took "
                rb"([0-9]{1,9}) ms \(slow [0-9]+\))", line)
            if stall:
                key = "sampled-acquire-ms" if stall[1] else "sampled-submit-present-ms"
                delay = int(stall[1] or stall[2])
                if delay >= 100 and delay > int(fields.get(key, 0)):
                    fields[key] = str(delay)
            continue
        if line.startswith(b"[audio] the device got "):
            silence = re.search(rb"\(about ([0-9]{1,7}\.[0-9]{2}) s of silence in between\)", line)
            if silence and silence[1] != b"0.00":
                fields["audio-gap-total-s"] = silence[1].decode("ascii")
        if line.startswith(b"[audio] stretching:"):
            # A dry queue and a tempo correction are different symptoms.
            timing = re.fullmatch(
                rb"\[audio\] stretching: [0-9]{1,7}\.[0-9]{2} s of game sound played as "
                rb"[0-9]{1,7}\.[0-9]{2} s, ([0-9]{1,7}\.[0-9]{2}) s of that stretched "
                rb"\(slowest tempo x[0-9]{1,2}\.[0-9]{2}; ([0-9]{1,7}\.[0-9]{2}) s at the "
                rb"limit of x[0-9]{1,2}\.[0-9], where it runs dry like without stretching\)", line)
            if timing:
                for key, value in zip(("audio-stretched-s", "audio-limit-s"), timing.groups()):
                    if value != b"0.00":
                        fields[key] = value.decode("ascii")
            continue
        rate = re.fullmatch(
            rb"\[video\] cadence (50|60)Hz ([1-468]x) ([1-9][0-9]{0,4}x[1-9][0-9]{0,4}) ([0-9]{1,3}\.[0-9])", line)
        if rate:
            hz, scale, size, observed = (item.decode("ascii") for item in rate.groups())
            if scale not in cadence or cadence[scale][:2] != (hz, size):
                cadence[scale] = (hz, size, [])
            cadence[scale][2].append(float(observed))
            continue
        for key, pattern in patterns:
            match = re.fullmatch(pattern, line)
            if match:
                fields[key] = "/".join(item.decode("ascii") for item in match.groups())
                break
    for scale, (hz, size, samples) in sorted(cadence.items()):
        median = statistics.median(samples)
        fields[f"refresh-{scale}"] = f"{size}/{median:.1f}of{hz}Hz/n={len(samples)}"
        # Lowest sampled interval, not a frame-time percentile.
        if min(samples) < 0.85 * int(hz):
            fields[f"sampled-low-{scale}"] = f"{min(samples):.1f}"
    if fields:
        try:
            print("[report] " + " ".join(f"{key}={value}" for key, value in fields.items()), flush=True)
        except OSError:
            pass  # A closed launcher console must not change the runner status.


def runner_logs(data):
    """Snapshot native logs without guessing the session by timestamp."""
    try:
        return {p for p in (data / "logs").glob("ps2run_*.log")
                if not p.is_symlink() and p.is_file()}
    except OSError:
        return None


def has_present_stall(stream):
    # A long race can put the first stall well outside both ends of the log.
    # Keep one partial record across chunks even if a diagnostic line is huge.
    event = re.compile(rb"(?m)^\[present\] (?:submitting and presenting a picture took |"
                       rb"getting the next screen picture: status [^\r\n]{1,60} after )([0-9]{1,9}) ms ")
    stream.seek(0)
    carry = b""
    while chunk := stream.read(262144):
        data = carry + chunk
        if any(int(match[1]) >= 1000 for match in event.finditer(data)):
            return True
        carry = data[data.rfind(b"\n") + 1:]
        if len(carry) > 160:
            carry = b"!"
    return False


def stalled_vulkan_copy(logs, env):
    """Retry the final copy for a stalled Vulkan session, keeping Vulkan rendering."""
    if (not logs or env.get("PS2_GPU_BACKEND", "").lower() != "vulkan"
            or env.get("PS2_SCALE", "1") not in ("1", "2")
            or env.get("PS2_LOW_SPEC_PROFILE") or env.get("PS2_ONE_THREAD") == "1"
            or any(key in env for key in ("PS2_TOCA_SDL_PRESENT", "PS2_SDL_RENDERER",
                                         "SDL_RENDER_DRIVER", "PS2_TOCA_RETRY_VULKAN"))):
        return False
    try:
        # A successful SDL session ends the retry. Never hunt older logs.
        with max(logs, key=lambda p: p.name).open("rb") as stream:
            header = stream.read(65536).splitlines()
            return (b"[gpu] graphics API: Vulkan (asked for by PS2_GPU_BACKEND)" in header
                    and b"[window] presenting through WebGPU" in header
                    and has_present_stall(stream))
    except OSError:
        return False


def retry_vulkan_copy(logs, env):
    if not stalled_vulkan_copy(logs, env):
        return False
    env.update(PS2_SDL_RENDERER="1", SDL_RENDER_DRIVER="direct3d11")
    print("Previous Vulkan display stall. Keeping Vulkan with an SDL window copy for this session.", flush=True)
    return True


def report_new_session(data, before, env):
    after = runner_logs(data)
    if before is None or after is None:
        return
    created = after - before
    if len(created) == 1:
        requested = env.get("PS2_LOW_SPEC_PROFILE") or ("auto" if env.get("PS2_AUTO_SCALE") == "1" else env.get("PS2_SCALE"))
        report_video(created.pop(), requested)


def start_runner(args, disc, compiler, runner, cache, identity):
    data = args.DataDirectory
    temp = data / 'temp'
    temp.mkdir(parents=True, exist_ok=True)
    (data / 'disc-path.txt').write_text(str(disc), encoding='utf-8')
    command = [str(runner), '--disc', str(disc), '--game-dir', str(data),
               '--fullscreen' if args.Fullscreen else '--window']
    if identity['video'] == 'PAL':
        command.append('--pal')
    if not args.NoSave:
        card = f"toca-{identity['serial'].lower()}.ps2"
        command.extend(('--memcard', str(data / card)))
    if args.Replay:
        command.extend(('--replay', str(args.Replay)))
    if args.Widescreen or getattr(args, "WideCamera", False):
        command.append('--widescreen')
    if args.FrameLimit:
        command.extend(('--frames', str(args.FrameLimit)))

    env = os.environ.copy()
    if getattr(args, "WideCamera", False):
        env["PS2_WIDE_CAMERA"] = "1"
    env.setdefault("PS2_EXACT_GS_READS", "1")
    # The current renderer can switch to native resolution without a restart.
    env.pop("PS2_AUTO_SCALE_MARKER", None)
    if env.get("PS2_AUTO_SCALE") == "1":
        env["PS2_SCALE"] = "2"
    env.update(PS2_VU_CXX=str(compiler), TEMP=str(temp), TMP=str(temp))
    for engine in ('EE', 'VU'):
        name = f'PS2_{engine}_LIVE'
        if not env.get(name):
            env[name] = str(cache / engine.lower())
    if env.get('RECOMPLAUNCHER') == '1' and not env.get('PS2_RECORD'):
        env['PS2_RECORD'] = '0'
    before = runner_logs(data)
    retry_vulkan_copy(before, env)
    status = subprocess.run(command, cwd=data, env=env, check=False).returncode
    report_new_session(data, before, env)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('Disc', 'DataDirectory', 'SetupDirectory'):
        parser.add_argument(f'-{name}', type=Path, required=True)
    parser.add_argument('-Replay', type=Path)
    for name in ('Fullscreen', 'Widescreen', 'WideCamera', 'NoSave', 'InspectDisc'):
        parser.add_argument(f'-{name}', action='store_true')
    parser.add_argument('-FrameLimit', type=int, default=0)
    args = parser.parse_args()
    setup = args.SetupDirectory

    try:
        disc = args.Disc.resolve(strict=True)
        if not disc.is_file() or disc.suffix.lower() not in ('.iso', '.chd'):
            parser.exit(2, 'Use a DVD ISO or CHD.\n')
        config = json.loads((SUPPORT / 'WindowsBackend.json').read_text(encoding='utf-8'))
        key = config['patch_key']
        backend = setup / f"backend-{config['revision']}-{key}"
        if not backend.is_dir():
            raise OSError(PREPARE_FIRST)

        with (setup / '.rd2-setup.lock').open('ab'):
            if disc.suffix.lower() == '.chd':
                reader = backend / 'build' / 'dvd-reader' / 'ps2dvdread.exe'
                if not reader.is_file():
                    raise OSError(PREPARE_FIRST)
                os.environ['PS2_DVD_READER'] = str(reader)
            try:
                identity = read_identity(disc, backend, config['archive'])
            except (OSError, ValueError) as error:
                parser.exit(2, f'Unable to use this disc. {error}\n')
            if args.InspectDisc:
                print(json.dumps(identity))
                return 0

            game = f"{config['prefix']}-{identity['serial'].lower()}-{identity['elf']}"
            directory = backend / 'build' / f'native-{game}'
            runner = directory / 'ps2run.exe'
            compiler = setup / 'tools' / 'llvm-mingw' / 'bin' / 'clang++.exe'
            required = (runner, directory / 'SDL2.dll', directory / '.rd2-ready', compiler, setup / 'tools' / 'env.ps1')
            if not all(path.is_file() for path in required):
                raise OSError(PREPARE_FIRST)

            ensure_pthread_runtime(compiler, runner)

        cache = args.DataDirectory / 'cache' / 'runtime' / key / game
        return start_runner(args, disc, compiler, runner, cache, identity)
    except (OSError, ImportError) as error:
        parser.exit(3, f'Windows direct launch failed. {error}\n')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == "--check-vulkan-copy":
        if stalled_vulkan_copy(runner_logs(Path(sys.argv[2])), os.environ):
            print("sdl")
        sys.exit(0)
    # Setup and direct play must work with the same private DLLs.
    if len(sys.argv) == 4 and sys.argv[1] == "--stage-runtime":
        try:
            ensure_pthread_runtime(Path(sys.argv[2]), Path(sys.argv[3]))
        except OSError as error:
            sys.exit(f"Windows runtime setup failed. {error}")
        sys.exit(0)
    sys.exit(main())
