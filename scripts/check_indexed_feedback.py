"""Check the batch policy in a patched gpu.cpp without linking the game."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

BODY = r"""
#include <cassert>
#include <cstdlib>
#include <cstring>
#include <string>
namespace os {
std::string env(const char *key) {
    auto *value = std::getenv(key);
    return value ? value : "";
}
}
namespace hw {
bool active;
bool enabled() { return active; }
}

int main(int argc, char **) {
    bool active = argc == 1;
    for (unsigned cfg = 0; cfg < 16384; ++cfg) {
        const unsigned g_scale = 1 + 5 * (cfg & 1);
        const bool g_live = cfg & 2;
        hw::active = cfg & 4;
        const bool fst = cfg & 8;
        const auto region_repeat = [&](const unsigned *) { return cfg & 16; };
        constexpr unsigned PSMCT32 = 0, PSMT8 = 19;
        unsigned setup[15] = {};
        setup[3] = (cfg & 4096) ? PSMCT32 : 2;
        setup[14] = (cfg & 8192) ? PSMT8 : 20;
        const unsigned flags = (cfg & 32) ? 16384u : 0;
        const bool exact_ok = cfg & 64;
        const bool word_conflict = cfg & 128;
        const bool depth_conflict = cfg & 256;
        const bool magnify = cfg & 512;
        const bool higher_levels = cfg & 1024;
        const bool rectangular = cfg & 2048;
        unsigned v = 0, count = 0, prim = 0, rect = 0;
        auto texel_rect = [&](auto...) { return rectangular; };
        struct { unsigned mip_top, mip[1]; } cache{higher_levels ? 3u : 0u, {0}};
        for (int bias : {-2048, -76, -1, 0, 1, 2047}) {
            cache.mip[0] = 0x80000086u | (magnify ? 16u : 0u) | ((static_cast<unsigned>(bias) & 4095u) << 16);
            int calls = 0;
            const auto exact_join = [&]() {
                ++calls;
                return !word_conflict && !depth_conflict;
            };
            bool flush = false;
            POLICY
                    flush = true;
                }
            }
            const bool eligible = !higher_levels || (active && (g_scale == 1 || (cfg & 12288) == 12288) && !g_live && !hw::active &&
                fst && region_repeat(setup) && bias < 0 && flags && magnify);
            const bool tested = higher_levels || !rectangular;
            assert(calls == (tested && exact_ok && eligible));
            assert(flush == (tested && (!exact_ok || !eligible || word_conflict || depth_conflict)));
        }
    }
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gpu", type=Path)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "c++"))
    args = parser.parse_args()
    src = args.gpu.read_text(encoding="utf-8")
    start = src.index("if (cache.mip_top || !texel_rect")
    policy = src[start:src.index("g_why = kWhyTexel;", start)].rstrip()
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "policy.cpp"
        exe = source.with_suffix(".exe" if os.name == "nt" else "")
        source.write_text(BODY.replace("POLICY", policy), encoding="utf-8")
        subprocess.run([args.cxx, "-std=c++17", str(source), "-o", str(exe)], check=True)
        for setting in (None, "0", "1"):
            env = os.environ.copy()
            env.pop("PS2_BATCH_BASE_SPRITES", None)
            if setting is not None:
                env["PS2_BATCH_BASE_SPRITES"] = setting
            subprocess.run([str(exe)] + (["off"] if setting == "0" else []), env=env, check=True)
    print("294912 sprite policy checks passed.")


if __name__ == "__main__":
    main()
