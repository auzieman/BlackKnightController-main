# zeitgeist cross-build adaptation
- Closure check (desktop `ae619968` + midori, needed by Midori 9.0's `libzeitgeist-2.0-dev`): python3 requested for both arches (host-tool-both-arches). python3/python3-gi, python3-rdflib, raptor2-utils, valac run on the build host, so they are `:native`.
- Verified offline: closure 33/33 OK, 0 conflicts. Ports built libzeitgeist-2.0-0 for powerpc.
