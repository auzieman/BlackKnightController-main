# postgresql-17 (2026-12-08)
- `perl (>= 5.8)` -> `perl:native (>= 5.8)`, `python3-dev` -> `python3-dev:native, libpython3-dev`: the interpreters run
  at build time; PL/Perl and PL/Python link the host libperl-dev / libpython3-dev (Multi-Arch: same). Host perl/python3
  cannot co-install with the cross root's amd64 ones (t-apps-net 48e1168a: "perl:powerpcspe (>= 5.8) not installable").
- Debian profile `pkg.postgresql.nollvm` (proof.source_profiles): no LLVM JIT, as Debian itself builds on powerpc
  (clang/llvm-dev are [!powerpc]); llvm-toolchain-19 is a heavy source not built for powerpcspe.
Evidence: debian-ports powerpc builds libpq5 18.7 and libreoffice-sdbc-postgresql. LibreOffice (libpq-dev), redland.
