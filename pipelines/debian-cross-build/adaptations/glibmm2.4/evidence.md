# glibmm2.4 cross-build adaptation (2026-12-06)
- t-media-core 58685f88: glibmm2.4 2.66.8-1 failed at ninja step 1/507 (`gmmproc` -> `DocsParser.pm: Can't locate XML/Parser.pm`).
- `debian/control` gated `libxml-parser-perl` with `<!nodoc>`, so cross-building with `nodoc` dropped it even though `gmmproc` (host Perl codegen) always requires `XML::Parser`.
- Fix: change `libxml-parser-perl <!nodoc>` to `libxml-parser-perl:native`.
