# libjpeg-turbo 1:2.1.5-4 on powerpcspe

Run 620944f3/29197406: install-deps wanted `default-jdk:powerpcspe` and `javahelper:powerpcspe`.

- `debian/rules` already builds without Java for powerpcspe: `JAVA_ARCHS` lists ppc64/ppc64el but neither
  powerpc nor powerpcspe, so `-DWITH_JAVA=0`.
- `debian/control` exempts only powerpc: `default-jdk [!hppa !hurd-any !powerpc]`. Adaptation: add `!powerpcspe`,
  the same treatment Debian already gives powerpc.
- `javahelper` is used as `dh --with javahelper` on the build machine and is arch:all, so it is a native tool:
  `javahelper:native`.

MATE (libmatekbd, libmateweather, librda ...) and WebKit need libjpeg-dev.
