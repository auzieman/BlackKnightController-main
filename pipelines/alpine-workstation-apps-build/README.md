# Signed native companion APK build

This lane builds the reviewed Enaptic, E-control and E-Jamz recipes, retaining the unchanged signed BlackKnight wallpaper package
through native abuild on edge, using the pinned Alpine 3.24.2 base and a retained
compiler image. APKBUILDs and immutable upstream archives are the public build
inputs; see AlpinEifyd/aports and docs/companion-apks.md.

source.json records the staged bundle SHA256, upstream source hashes, compiler
image and optional validation resume run. Large archives are reused on edge only
after SHA256 checks. The source bundle contains recipes and the retained scripts
under templates; source.tgz and generated artifacts remain outside Git.

The private signer is mounted from /var/lib/bkc/alpine-app-signing. Public output
contains only its .rsa.pub key. Never include the signing directory in bundles,
artifacts or public source commits. This signer survives ephemeral containers.

The workstation build initially stopped in its validation tooling after producing valid
signed packages. The accepted final run reused those APKs after exact recipe-hash
comparison, then passed signatures, a clean-root install, installed file checks
and musl ELF linkage. A resume is not authorization to reuse changed recipes or
sources. For a new release, stage updated native recipes and checksum-verified
sources, update source.json/compiler provenance, and clear resume_run.

Build logs remain at /var/lib/bkc/alpine-workstation-apps-build/<run>/build.log. Successful
artifacts are retained in runtime/pipelines/alpine-workstation-apps-build/artifacts/<run>.
Publication is a separate gated lane; no laptop or boot-image mutation occurs.
