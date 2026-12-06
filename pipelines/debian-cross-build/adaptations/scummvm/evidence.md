# scummvm cross-build adaptation (2026-12-06)
- t-games c30003fd: scummvm dep-wait on libspeechd-dev (speech-dispatcher -> pipewire; espeak fails in cross) and
  libfluidsynth-dev (now adapted).
- Change: drop libspeechd-dev, `--disable-tts` (text-to-speech for accessibility only).
- Debt: re-enable TTS once speech-dispatcher builds.
