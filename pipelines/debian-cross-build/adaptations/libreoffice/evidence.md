# libreoffice (2026-12-08)
GTK VCL plugin only on powerpcspe, for now: the Qt5/Qt6/KF6 build-deps get `[!powerpcspe]`, libreoffice-qt5/-qt6/-kf6
drop powerpcspe from Architecture, and rules sets ENABLE_QT5/QT6/QT6_MULTIMEDIA/KF6=n, BUILD_PLASMA=n for powerpcspe
(Debian's own per-arch pattern). Checked by evaluating debian/rules with dpkg-architecture -apowerpcspe: BUILD_GTK3=y,
QT5/QT6/KF6/BUILD_PLASMA=n.

Evidence:
- Uncle Bob (Debian 8 SPE) shipped libreoffice-gtk, -writer, -calc, -impress, -draw, -math, -base, -pdfimport,
  -java-common, -report-builder-bin; no Qt/KDE plugin.
- debian-ports powerpc builds libreoffice-gtk3, -qt6, -kf6. Qt6/KF6 are port debt (Qt ports), not a drop.

Java: Debian marks powerpcspe java-unsupported (java-common java_unsupported_architectures; every Java build-dep here
is [!powerpcspe]), so ENABLE_JAVA=n, unchanged by this patch. OpenJDK 21 Zero +spe3 exists (cumulative archive):
next step is a Java adaptation (control qualifiers, rules ENABLE_JAVA, build-arch JDK + target jni) to restore Uncle Bob's
java-common / report-builder.
