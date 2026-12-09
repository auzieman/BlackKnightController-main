# svt-av1 (2026-12-09)
Debian 2.3.0+dfsg-1 rebuilt at Debian's version (the archive's 2.3.0+dfsg-1+spe1 blocks Multi-Arch: same
co-install for libavif16/wxwidgets3.2 -> filezilla). `nasm | yasm` resolved as nasm:powerpcspe (dep-wait, run c10a5711);
nasm is a build-machine assembler and CMake only enables ASM_NASM on x86, so on powerpcspe the encoder is the portable C
path either way (same as the +spe1 "native assembler tools and portable C" change). -> `nasm:native | yasm:native`.
