# hatari cross-build adaptation (2026-12-06)
- t-games c30003fd: hatari dep-wait on libcapstone-dev; capstone needs python3-all-dev/cython3 cross (missing).
- capstone is only the debugger's disassembler (CMake finds it optionally); emulation is unaffected.
- Change: drop libcapstone-dev. Debt: re-add when capstone builds (python3 cross producers).
