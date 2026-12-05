# openal-soft cross-build adaptation (2026-12-05)
- t-ffmpeg cd28f748 / t-demo-media baa5122a: openal-soft dep-wait only on libpipewire-0.3-dev:powerpcspe (pipewire itself is deep in dep-wait).
- Change: drop libpipewire-0.3-dev from Build-Depends. CMake autodetects backends (ALSOFT_REQUIRE_PIPEWIRE is off), so the ALSA and PulseAudio backends still build; the A1222 runs PulseAudio.
- Unblocks ffmpeg, fs-uae, gst-plugins-bad1.0 (libopenal-dev). Debt: PipeWire backend once pipewire is published.
