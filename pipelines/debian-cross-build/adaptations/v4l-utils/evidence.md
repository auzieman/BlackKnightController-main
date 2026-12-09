# v4l-utils (2026-12-08)
No Qt GUI tools (qv4l2, qvidcap) on powerpcspe yet: Qt5 build-deps `[!powerpcspe]`, rules adds `-Dqv4l2=disabled
-Dqvidcap=disabled` and `-Nqv4l2 -Nqvidcap` for powerpcspe. This is the same mechanism Debian's rules already uses for
qvidcap on armel/armhf. The libraries (libv4l-0t64, libv4lconvert0t64, libv4l-dev) and CLI tools are unchanged.

Evidence: Uncle Bob (Debian 8 SPE) shipped libv4l-0 and no qv4l2. qv4l2/qvidcap come back with the Qt5 port (debt).
gegl Build-Depends libv4l-dev (t-graphics bd46cd10: gegl dep-wait on libv4l-dev, v4l-utils dep-wait on qtbase5-dev).
