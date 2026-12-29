"""Connect the pinned WRC Android worker and ordered strip decoder to ps2nr."""
import hashlib
import importlib.util
from pathlib import Path
import shutil
import sys


def once(text, key, value, count=1):
    if text.count(key) != count:
        raise ValueError(f"Unexpected ps2nr source: {key}")
    return text.replace(key, value)


def renderer(shared):
    path = shared / "interactive/prepare.py"
    sys.path.insert(0, str(shared))
    spec = importlib.util.spec_from_file_location("wrc_ordered", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare_gs(gs, shared):
    # Each index is the first of three consecutive vertices. Keep the two
    # trailing vertices when crossing the 64-bit draw mask's boundary.
    adapter = """
namespace gpu {
void ordered_draw(const State &state, const Vertex *mesh, const std::uint8_t *indices, unsigned count) {
    while (count) {
        const unsigned base = *indices;
        std::uint64_t mask = 0;
        unsigned last = 0;
        do {
            last = *indices++ - base;
            mask |= std::uint64_t{1} << last;
        } while (--count && *indices - base < 64);
        draw_strip(state, mesh + base, static_cast<int>(last + 3), mask);
    }
}
}
"""
    anchor = "namespace ps2::gs {\n\nnamespace trace {"
    gs = once(gs, anchor, "namespace ps2::gs {\n" + adapter + "\nnamespace trace {")
    signature = ("void write_packed_run(const std::uint8_t *data, std::uint32_t count, "
                 "std::uint64_t regs, std::uint32_t nreg, std::uint32_t reg) {")
    gs = once(gs, signature, signature + shared.pilot_ordered.PACKED)
    gs = shared.frame_drop(shared.pilot_ordered.INCLUDE + gs)
    # The general PACKED path in ps2nr also bypasses individual kicks.
    gate = "if (draw_mask) gpu::draw_strip(s, strip,"
    return once(gs, gate, "if (draw_mask && !frame_drop::skip(s.ctx[((s.prmodecont & 1u ? s.prim : s.prmode)"
                " >> 9) & 1u].frame)) gpu::draw_strip(s, strip,", 2)


def reflections(runtime):
    """Share the ps2nr TOCA 3 EFU timing across compiled and interpreted entries."""
    path = runtime / "include/ps2/vu_ops.hpp"
    text = path.read_text()
    text = once(text, """    const std::uint8_t *code = g_vu1_code;
""", """    const std::uint8_t *code = g_vu1_code;
    // Keep the new value in r.p for the program exit. Until its issue
    // latency expires an MFP still sees the previous value. This state
    // travels with the packet across compiled/interpreted handoffs.
    bool timed_p = false;
    std::uint32_t p_before = 0, p_due = 0;
    void issue_p(std::uint32_t old, std::uint32_t now, std::uint32_t latency) {
        if (timed_p) { p_before = old; p_due = now + latency; }
    }
    std::uint32_t read_p(std::uint32_t value, std::uint32_t now) const {
        return now < p_due ? p_before : value;
    }
""")
    path.write_text(text)
    path = runtime / "src/vu_micro.cpp"
    text = path.read_text()
    text = once(text, """Entry g_vu1_entry;
""", """Entry g_vu1_entry;

static bool toca_reflections(std::uint32_t pc) {
    if (pc != 0x1D10u && pc != 0x2410u && pc != 0x2428u && pc != 0x2A90u) return false;
    static const bool enabled = os::env("PS2_TOCA_EFU_TIMING") == "1";
    if (!enabled) return false;
    // Fingerprint the three pairs identified by the game's reflection patch.
    std::uint64_t tag = 0, pair;
    for (unsigned at : {0x21B0u, 0x2208u, 0x2210u}) {
        std::memcpy(&pair, g_vu1_code + at, sizeof pair);
        tag = tag * 65599u + pair;
    }
    return tag == 0x78c5a1bd4d8126fcull;
}

static void start_toca_p(std::uint32_t pc) {
    g_vu1_entry.timed_p = toca_reflections(pc);
    g_vu1_entry.p_due = 0;
}
""")
    text = once(text, """        case 0x64: if (ft) for (int i = 0; i < 4; ++i) if (dest & (8u >> i)) r.vf[ft].w[i] = r.p; break;
""", """        case 0x64: {
            const auto value = u.code == g_vu1_code ? g_vu1_entry.read_p(r.p, u.pipe->t) : r.p;
            if (ft) for (int i = 0; i < 4; ++i) if (dest & (8u >> i)) r.vf[ft].w[i] = value;
            break;
        }
""")
    text = once(text, """    const std::uint32_t start_pc = pc & 16383u;
""", """    const std::uint32_t start_pc = pc & 16383u;
    start_toca_p(start_pc);
""")
    text = once(text, """        const ProgramFn fn = lookup(pc);
""", """        ProgramFn fn = lookup(pc);
        const bool timed_jit = g_vu1_entry.timed_p && jit::mode() != 0;
        if (timed_jit) {
            const auto native = g_programs.find(g_entries[(pc & 16383u) >> 3].key);
            fn = native == g_programs.end() ? nullptr : native->second;
        }
""")
    text = once(text, """            const ProgramFn jit = g_entries[(pc & 16383u) >> 3].jit;
""", """            const ProgramFn jit = timed_jit ? nullptr : g_entries[(pc & 16383u) >> 3].jit;
""")
    text = once(text, """            std::uint32_t target = npc;
""", """            std::uint32_t target = npc;
            if (n == 1 && g_vu1_entry.timed_p) {
                if (const auto latency = p_unit_latency(lo, hi)) g_vu1_entry.issue_p(r.p, pipe.t, latency);
                else if (waits_p(lo, hi)) g_vu1_entry.p_due = 0;
            }
""", 2)
    text = once(text, """void run_reference(int n, std::uint32_t address) {
""", """void run_reference(int n, std::uint32_t address) {
    if (n == 1) start_toca_p(address & 16383u);
""")
    path.write_text(text)


def prepare(work, shared, archive, translations):
    source = renderer(shared)
    runtime = work / "engine/runtime"
    gs = runtime / "src/gs/gs.cpp"
    code = prepare_gs(gs.read_text(), source)
    dest = work / "ordered"
    dest.mkdir()
    if translations:
        expected = source.TRANSLATIONS[archive]
        if not expected:
            raise ValueError("Missing pinned translation list")
        for name, digest in expected.items():
            path = dest / name
            shutil.copyfile(translations / name, path)
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError(f"Unverified {archive} translation: {name}")
    # Stage only the new headers in the private SDK. Build the runtime as
    # one unit so every caller sees identical Entry and FlagPipe layouts.
    for name in ("ordered_strip.hpp", "ordered_upload.hpp", "strip_span.hpp", "interactive/frame_drop.hpp"):
        shutil.copyfile(shared / name, gs.parent / Path(name).name)
    reflections(runtime)
    gs.write_text(code)


if __name__ == "__main__":
    _, folder, android, game, local = sys.argv
    prepare(Path(folder), Path(android), game, Path(local) if local else None)
