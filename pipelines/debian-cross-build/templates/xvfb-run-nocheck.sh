#!/bin/sh
# Lane builds run with DEB_BUILD_OPTIONS=nocheck: dh_auto_test is a no-op, but many debian/rules wrap it in
# `xvfb-run -a dh_auto_test ...` unconditionally, and xvfb (with its amd64 Mesa) is no longer installed.
# Strip xvfb-run's options and run the command directly; with checks on, defer to the real xvfb-run.
case " ${DEB_BUILD_OPTIONS:-} " in *" nocheck "*) ;; *) exec /usr/bin/xvfb-run "$@" ;; esac
while [ $# -gt 0 ]; do
  case "$1" in
    -e|-f|-n|-p|-s|-w|--error-file|--auth-file|--server-num|--xauth-protocol|--server-args|--wait) shift 2 ;;
    --) shift; break ;;
    -*) shift ;;
    *) break ;;
  esac
done
exec "$@"
