# gtk2-engines cross-build adaptation
- Needed at runtime by `mate-themes` (found by apt install simulation on the A1222 on 2026-12-02; runtime Depends sit outside the build closure).
- t-mate-runtime first pass: dep-wait `perlapi-5.40.1:powerpcspe`. `libxml-parser-perl` is loaded by intltool on the build host, but the unqualified Build-Depends asked for the powerpcspe copy, whose Depends pull in perl:powerpcspe. Now `libxml-parser-perl:native`, the same as Debian's other cross-annotated intltool users.
- Closure-check gap: `is_tool` auto-annotates python3-* but not perl modules (lib*-perl that an arch-all tool loads).
