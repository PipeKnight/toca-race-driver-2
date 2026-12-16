"""Start a prepared Race Driver 2 runner using its installed Python toolchain."""

import argparse
import json
import os
import runpy
import subprocess
import sys
from contextlib import closing
from pathlib import Path


SUPPORT = Path(__file__).resolve().parent
PREPARE_FIRST = 'Run --prepare with this disc before using --direct.'


def read_identity(disc, backend, archive):
    sys.path.insert(0, str(backend / 'scripts'))
    from disc import Image

    inspect = runpy.run_path(str(SUPPORT / 'Inspect-GameDisc.py'))['inspect']
    manifest = json.loads((SUPPORT / 'recomplauncher.json').read_text(encoding='utf-8-sig'))
    image = Image(str(disc))
    with closing(image.file):
        return inspect(image, manifest['inputs'][0]['check']['ids'], archive)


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
    env.pop("PS2_AUTO_SCALE_MARKER", None)
    if env.get("PS2_AUTO_SCALE") == "1":
        cache.mkdir(parents=True, exist_ok=True)
        marker = cache / ".auto-native"
        env["PS2_SCALE"] = "1" if marker.is_file() else "2"
        if env["PS2_SCALE"] == "2":
            env["PS2_AUTO_SCALE_MARKER"] = str(marker)
    env.update(PS2_VU_CXX=str(compiler), TEMP=str(temp), TMP=str(temp))
    for engine in ('EE', 'VU'):
        name = f'PS2_{engine}_LIVE'
        if not env.get(name):
            env[name] = str(cache / engine.lower())
    if env.get('RECOMPLAUNCHER') == '1' and not env.get('PS2_RECORD'):
        env['PS2_RECORD'] = '0'
    return subprocess.run(command, cwd=data, env=env, check=False).returncode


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

        cache = args.DataDirectory / 'cache' / 'runtime' / key / game
        return start_runner(args, disc, compiler, runner, cache, identity)
    except (OSError, ImportError) as error:
        parser.exit(3, f'Windows direct launch failed. {error}\n')


if __name__ == '__main__':
    sys.exit(main())
