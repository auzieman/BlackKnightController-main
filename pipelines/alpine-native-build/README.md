# Native AlpinE APK build

Trigger `alpine-native-build` with `ref=<AlpinE commit>`. The dispatcher resolves
that ref in local Gitea, fetches its archive using the existing scoped token,
renders build.sh.j2, delivers it and executes on R730. No private key/token is
copied into the source archive or image.

AlpinE owns recipes, dependency preparation and build/order. BKC owns transport,
the persistent caches, rendered run artifact and common log. Native abuild owns
packaging. Docker compiler images are reused, work/output are keyed by image ID,
and source archives are reused after native checksum verification. The first
run seeds matching archives from the old cache without changing it.

Watch: `ssh lab-ai-worker 'tail -F /var/lib/alpine-build/current.log'`

Each run retains /var/lib/alpine-build/runs/<run-id>/build.log and compiler.id.
Signed repositories live in /var/lib/alpine-build/packages/<image-id>/aports.
The signing key stays in the persistent builder home, outside Git.
No host CPU/memory cap is added; package recipes use five compile jobs.

Initial run: 6ed70553-2a4b-4a47-9bb8-3df181753ede, AlpinE b5ab255. Compiler
preparation started successfully. This is an APK build, not an installed desktop
or completed image acceptance. Runtime/image work consumes its repository next.
