# libgd2 cross-build adaptation
- Producer for libgphoto2 (gvfs gphoto2 backend). t-mate-files `819ae4ee`: libheif dep-wait on libavcodec-dev/libde265-dev (ffmpeg chain).
- Debian ships a `pkg.libgd2.noheif` profile (#1077633) that drops libheif-dev, but its rules still pass `--with-heif=/usr` on trixie. The patch makes `CONFIGURE_HEIF` follow the profile (`--without-heif`); `proof.source_profiles` sets it for libgd2. AVIF stays on (libavif is built).
- **Completion debt:** HEIF in libgd (needs libheif -> libde265 + ffmpeg for powerpcspe).
