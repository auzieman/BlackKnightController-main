# libjpeg-turbo 1:2.1.5-4 on powerpcspe, Java on

- Debian's rules leave powerpcspe out of `JAVA_ARCHS` (`WITH_JAVA=0`), while `--arch-all` still asks for the
  arch:all `libturbojpeg-java` jar. That build failed at `dh_install: libturbojpeg-java missing files: usr/share/java`
  (spot test 8dab5363).
- We have a JDK: OpenJDK 21 zero (21.0.13+9-1~deb13u2+spe3) and default-jdk 2:1.21-76+spe1. Debian 8 had no Java
  package for libjpeg-turbo at all (1:1.3.1-12: libjpeg62-turbo, libturbojpeg1, progs), so this is a step up from
  Uncle Bob, not a regression.
- Adaptation:
  - `debian/rules`: `JAVA_ARCHS += powerpcspe`, so `WITH_JAVA=1`.
  - `debian/control`: `default-jdk:native`, `javahelper:native` and `nasm:native`. javac and the JNI headers come
    from the build machine; `jni_md.h` only switches on `_LP64`, so it is correct for 32-bit; nasm is a build tool.
- Proven by a real sbuild (2026-12-01): `Status: successful`, `Found Java 21.0.13`, `Found JNI`. Produced libjpeg-dev,
  libturbojpeg0 (31 `Java_` JNI symbols) and the libturbojpeg-java jar.
