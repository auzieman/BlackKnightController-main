# gcr4 cross-build adaptation
- Producer for gvfs (`libgcr-4-dev`). t-mate-files `122beb55`: gcr4 dep-wait behind gtk4, and gtk4 behind vulkan-loader (cross-tool-missing).
- Debian's rules already build gcr4 with `-Dgtk4=false` off Linux (only `gcr-viewer-gtk4` needs GTK4). powerpcspe takes that branch: `libgtk-4-dev [!powerpcspe]`, `GTK4 = -Dgtk4=false`, and an empty `debian/tmp/usr/bin` so the linux-any install line still matches.
- **Completion debt:** gcr-viewer-gtk4 (needs GTK4 for powerpcspe, which also unblocks webkit2gtk 6.0 and vte gtk4).
