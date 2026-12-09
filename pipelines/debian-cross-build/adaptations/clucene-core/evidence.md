# clucene-core (2026-12-08)
Cross configure stops at CMake try_run() (src/shared/cmake/CheckPthread.cmake CHECK_PTHREAD_RECURSIVE): it cannot run
the recursive-mutex probe (t-apps-net 81378a2a: "try_run() invoked in cross-compiling mode ... _CL_HAVE_PTHREAD_MUTEX_
RECURSIVE_EXITCODE"). Preset `-D_CL_HAVE_PTHREAD_MUTEX_RECURSIVE_EXITCODE=0`: the probe exits 0 when
pthread_mutexattr_settype(PTHREAD_MUTEX_RECURSIVE) succeeds, which glibc 2.41 on powerpcspe does (as on amd64).
Only try_run left unset. LibreOffice Build-Depends libclucene-dev (help search).
