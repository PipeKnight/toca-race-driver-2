#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 || $# -gt 3 ]]; then
    echo "Usage: bash scripts/Build-LinuxProbe.sh DISC.iso BACKEND.zip [THIRD_PARTY_CACHE]" >&2
    exit 2
fi

disc=$(realpath -e -- "$1")
archive=$(realpath -e -- "$2")
cache=
if [[ $# -eq 3 ]]; then
    cache=$(realpath -e -- "$3")
fi
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
work="$root/local/linux"
backend="$work/ps2-native-recomp-6753caa7e348e86d3a47f1337602522bc476d17e"
archive_hash=e26e1abcf48cb087fbe246b6a2013410a3d2131b4d490211799171e5fdbd6e04
elf_hash=64457f06ef5331e2627e14b694607fbed9d455f263a3d9e614b69490af4b6ceb
printf '%s  %s\n' "$archive_hash" "$archive" | sha256sum --check --status
mkdir -p -- "$work/temp"
if [[ ! -d "$backend" ]]; then
    unzip -q "$archive" -d "$work"
    find "$backend" -type f \( -name CMakeLists.txt -o -name '*.c' -o -name '*.cpp' -o -name '*.h' \
        -o -name '*.hpp' -o -name '*.inc' -o -name '*.sh' \) -exec sed -i 's/\r$//' {} +
fi
if [[ -n "$cache" && ! -d "$backend/third_party/wgpu-native" ]]; then
    mkdir -p -- "$backend/third_party"
    cp -a -- "$cache/wgpu-native" "$backend/third_party/"
fi

cd -- "$backend"
disc_info=$(python3 scripts/disc.py info "$disc" | tr -d '\r')
if [[ "$disc_info" != *'SLES_526.38;1'* || "$disc_info" != *'VER = 1.02'* || "$disc_info" != *'VMODE = PAL'* ]]; then
    echo "Use the PAL SLES-52638 v1.02 reference disc for this probe." >&2
    exit 2
fi

TMPDIR="$work/temp" CXX="${CXX:-clang++-18}" PS2_JOBS="${PS2_JOBS:-6}" \
    bash scripts/port.sh rd2-sles-52638 "$disc" --native-only --no-explore
printf '%s  %s\n' "$elf_hash" games/rd2-sles-52638/disc/SLES_526.38 | sha256sum --check
