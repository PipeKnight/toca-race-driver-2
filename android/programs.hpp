// The boot programs whose translation is in this library. Discs of several countries can hold the same one.
//
// A further program: translate its boot file like the first one, compile the result with -Dgen=gen_NAME
// -Dregister_generated_code=register_generated_code_NAME, put the archive beside the first as libps2game-NAME.a and add a row here.
// Only the program of the chosen disc is registered, so the others cost storage and no work. The table of vector programs is found by
// content and serves them all.
#pragma once
#ifdef PERSONAL
void register_generated_code();
#define TRANSLATION(name) name
#else
#define TRANSLATION(name) nullptr       // the preview without game code interprets
#endif

namespace mobile {
struct Program {
    const char *sha256;                 // of the whole boot file
    void (*translation)();
};
inline constexpr Program programs[] = {
    {"64457f06ef5331e2627e14b694607fbed9d455f263a3d9e614b69490af4b6ceb", TRANSLATION(register_generated_code)},     // SLES_526.38; a public list gives SLES_526.37 the same CRC
};
// Only editions that were tried with their own disc.
inline constexpr char tried[] = "SLES-52638";
}
#undef TRANSLATION
