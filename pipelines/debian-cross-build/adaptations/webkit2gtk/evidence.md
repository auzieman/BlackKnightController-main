# webkit2gtk 2.52.6-1~deb13u1 on powerpcspe

Built proof, not theory:

- **Old rules that built on SPE**: Debian 8 webkitgtk 2.4.8-1 ran stock on Uncle Bob (Debian 8 SPE), with no
  `+powerpcspe` version. Its `debian/rules` lists powerpcspe for strip-`-g` (L50), gives every non-x86/ARM arch
  `-DENABLE_JIT=0 -DENABLE_YARR_JIT=0 -DENABLE_ASSEMBLER=0` (L66, CLoop) and gives 32-bit `-Wl,--no-keep-memory` (L41).
  Source: `/srv/data3/x5000-mirror/reference/uncle-bob-src/webkitgtk-2.4.8/x/debian/rules`.
- **New rules that built on 32-bit big-endian PowerPC**: Debian ports powerpc built webkit2gtk 2.52.6-1 (GCC, not
  clang). The trixie `2.52.6-1~deb13u1` rules are the same for PowerPC; they differ only in armhf clang,
  transitional packages and i386 gamepad. Audit:
  `/srv/data3/x5000-mirror/debian-ports/src/webkit2gtk-2.52.6/AUDIT.txt`.
  - `FORCE_32BIT=ON` and `--no-keep-memory` key on 32-bit.
  - Skia defaults OFF for big-endian, so Cairo is used (OptionsGTK.cmake).
  - JIT is OFF and C_LOOP ON outside x86_64 and ARM64 (PlatformEnable.h).
  - powerpcspe is not in the clang list, so GCC is used.

Adaptation: add `powerpcspe` beside `powerpc` in the two 32-bit memory-saving lists, `-no-integrated-cpp` and
`--param ggc-min-expand=10` (#1125347). That is the old rules' powerpcspe treatment carried into the new package.

## Wave 8: pin the proven 2.52.6 baseline
- Debian ports built `webkit2gtk 2.52.6-1` for big-endian `powerpc` (`libwebkit2gtk-4.1-0 2.52.6-1` in `Packages-powerpc`). The source is mirrored at `/srv/data3/x5000-mirror/debian-ports/src/webkit2gtk-2.52.6` (AUDIT.txt: "Our recorded WebKit attempt used 2.54, not this demonstrated 2.52.6 baseline").
- 2.52.6 has no `architecture-is-little-endian` gate. Skia is OFF on big-endian (Cairo), and JIT is off on 32-bit non-ARM (C_LOOP).
- The adaptation is now against 2.52.6:
  - `powerpcspe` joins `powerpc` in both 32-bit memory-reduction blocks.
  - `ENABLE_GTK4=NO`, with the GTK4 build-deps and the 6.0 packages dropped. Midori 9.0 needs only `webkit2gtk-4.1` (GTK3), and the GTK4 build would double the compile and needs `libgtk-4` for powerpcspe.
- Sysprof and the bubblewrap sandbox follow the rules' own arch/pkg-config guards (both off for powerpcspe).

## GCC SPE internal compiler error (desktop `69bbcbd5`)
- `ArrayPrototype.cpp:688: error: unrecognizable insn ... (ior:SI (subreg:SI (reg:V2SI)) ...)` at `WTF/SIMDHelpers.h:463`, `internal compiler error: in extract_insn` during RTL pass `vregs`.
- Why 2.52.6 built on Debian powerpc and 2.4.8 built on Debian 8 SPE: 2.4.8 had no SIMDe helpers, and plain powerpc has no 8-byte vector mode, so GCC lowers SIMDe's `uint32x2_t` to scalar. Our GCC 14 with the restored SPE backend maps 8-byte generic vectors to SPE `V2SI`, where a pattern is missing.
- An isolated reproducer (same function, WebKit's exact flags) does not ICE, so the crash needs the surrounding inlining. Patching call sites is open-ended: StringCommon.cpp:53/83/146, StringCommon.h:1135 and JSGenericTypedArrayViewPrototype.cpp:255 use the same 8-byte patterns.
- Class fix: `-mno-spe` for powerpcspe (beside Debian's own per-arch SIMDe workaround for riscv). Proven on the SPE g++: the SPE ABI tag and `-mfloat-gprs=double` stay (`efdadd`/`efdmul`, `evldd`/`evmergehi` for doubles, `Tag_GNU_Power_ABI_Vector: SPE`, `ABI_FP: hard float`), and every vector op (`evor`/`evxor`/`evmerge*`) is lowered. `make -pn` shows the flag only on powerpcspe.
- Completion debt: fix the V2SI `ior`-of-subreg pattern in the tabor GCC SPE backend, then drop this flag.
- **Superseded 2026-12-03: `-mno-spe` is an ABI break.** See "-mno-spe broke the double-argument ABI" below.

## Introspection under qemu (t-webkit `dd9b1f7f`)
- With -mno-spe, JavaScriptCore, WebCore and WebKit compiled and linked (7943/7957, no ICE). Then `FAILED: WebKit2-4.1.gir`: the g-ir-scanner dump ran the freshly built library under qemu-user and got `qemu: uncaught target signal 11 (Segmentation fault)`. WebKit's allocator reserves large virtual ranges at startup, a known weak spot for 32-bit guests under qemu-user. Debian ports ran this natively. Whether it also fails on the board is the A1222 check.
- Midori does not need WebKit's gir. It ships `core-9.0/vapi/`, and valac-0.56-vapi bundles `webkit2gtk-4.1.vapi` and `javascriptcoregtk-4.1.vapi`.
- Debian-style `nogir` support added: `-DENABLE_INTROSPECTION=OFF`, `Build-Profiles: <!nogir>` on both gir1.2 packages (control and control-common.in), and the .gir lines dropped from the -dev install lists before dh_install-arch. Enabled for webkit2gtk via `proof.source_profiles`. Checked with `make -pn` with and without nogir.
- Completion debt: gir1.2-webkit2-4.1 / gir1.2-javascriptcoregtk-4.1 (needed by Python/GJS WebKit consumers). Retry natively on the board or with a qemu fix.

## -mno-spe broke the double-argument ABI (Midori t-midori `95dba829`, board 2026-12-03)
- Symptom: Midori 9.0 segfaults at startup in libgobject (`segfault at 4`) after
  `g_param_spec_double: assertion 'default_value >= minimum && default_value <= maximum' failed`.
- An LD_PRELOAD shim on `g_param_spec_double` showed every bad call coming from `libwebkit2gtk-4.1.so.0`
  (`zoom-level min=1.1e-321 max=-nan def=1`, `estimated-load-progress`, `*-storage-ratio`). The defaults were right;
  min and max were garbage.
- Disassembly at the call site: `evmr r7,r29` / `evmr r9,r28`. Each double went into ONE 64-bit GPR. The e500
  ABI that libgobject (and Midori, whose call sites read `lwz r7,0(rX); lwz r8,4(rX)`) uses puts each
  double in a 32-bit GPR PAIR (r7:r8, r9:r10). libgobject read the untouched r8/r10.
- Reproduced on the SPE g++ with a 6-line caller: default flags give pairs, `-mno-spe` gives `evmr`. Adding
  `-mabi=spe` and/or `-mfloat-gprs=double` does not restore pairs. So `-mno-spe` is not just "no SIMD vector
  modes": it changes the calling convention for doubles (and every double-taking API WebKit calls or exports).
- Probably also the g-ir-scanner `signal 11` under qemu below: the dump runs class_init, i.e. these same
  g_param_spec_double calls. Kept `nogir` for this rebuild (one variable); retry gir next.
- New class fix: no `-mno-spe`. `-DSIMDE_NO_VECTOR` keeps SIMDe on its portable array paths, so no 8-byte
  generic vectors reach the SPE V2SI patterns. `tabor-simde-no-vector.patch` (quilt) gates SIMDe's 95
  `HEDLEY_HAS_BUILTIN(__builtin_shufflevector)` uses on `!defined(SIMDE_NO_VECTOR)`: GCC 12+ has the builtin, and
  under NO_VECTOR the operands are arrays (`'__builtin_shufflevector' arguments must be vectors`). Checked on the SPE
  g++: a NEON-pattern TU with the patch + define compiles with zero `ev*` vector insns. No WebKit code outside
  SIMDe uses vector extensions (grep: only a false positive in libpas).
- Lesson for the closure/ABI check: a per-package `-m` flag must be checked for calling-convention effects,
  not only for ABI tags and instruction mix.

## Big-endian SIMD text scanning (A1222, 2026-12-03, with fixed ICU)
- Midori renders 8-bit pages, but example.com showed `<p lang=ar dir=rtl>...</p><p lang=zh>` as text. Its
  `s.js` inserts multilingual HTML with `insertAdjacentHTML`; the string is 16-bit (Arabic/CJK).
- Board probe page: innerHTML `<b>x</b><b>y</b>` ascii 2/2, latin1 2/2, **utf16 0/2**, 16-bit char after the tags
  0/3, DOMParser with CJK 3/6 (html/head/body only); JS `indexOf('<')` on the same 16-bit string is right.
- Cause: `WTF::SIMD::findInterleaved` loads UTF-16 with `simde_vld2q_u8`, and the HTML fast-path parser's
  vectorMatch treats `val[0]` as the low bytes (`HTMLDocumentParserFastPath.cpp:650,814`). vld2 splits memory
  order, which on big-endian puts the high byte first, so `<` (0x003C) is never seen.
- Proof on the board (SPE g++, WTF's SIMDe with SIMDE_NO_VECTOR, the parser's exact match): buffer `Ωabc<def&...`,
  as shipped -1, with the BE swap 4.
- Same class in JSC `Uint8Array` toHex/fromHex (`vreinterpretq_u8_u16`/`u16_u8` and vld2 on 16-bit strings):
  scalar loops on big-endian. Sweep (`vld2`, u8<->u16 reinterpret, uzp/zip) found no other users outside SIMDe.
- `tabor-big-endian-simd.patch` (quilt): swap the vld2 halves under `CPU(BIG_ENDIAN)` in findInterleaved; `#if
  CPU(BIG_ENDIAN) if (false)` around the two hex SIMD blocks.

## Big-endian CompactVariant (YouTube aborts the web process, 2026-12-03)
- youtube.com: WebKitWebProcess `SIGABRT` loop (241 abort traces in 150 s). First build with `--build-id` (lane
  `sbuild.conf`, `0c26efe`) gave `-dbgsym`; symbolized core: `WTFCrashWithInfo` <- `CompactVariantOperations::encodedPayload`
  <- `CompactVariant<Style::Length<..., float>>` <- `Style::canonicalize` (CSS LengthPercentage to style).
- `WTF/wtf/CompactVariantOperations.h` places small payloads with `new (NotNull, &data) T(...)` into a `uint64_t` and
  reads them back through `reinterpret_cast<T*>(&masked)`. On big-endian that is the HIGH bytes: a float sets the top
  byte, hitting `RELEASE_ASSERT(!(data & topByteMask))`, and `payloadMask` would also cut it.
- Board proof (SPE g++, `-O2 -fno-strict-aliasing` as WebKit): shipped float -> top-byte assert, uint16 -> index
  assert, uint8 -> top-byte assert; with offset `sizeof(Storage) - sizeof(T)` all round-trip.
- `tabor-big-endian-compactvariant.patch`: `payloadAddress<T>()` (offset 0 on LE, `8 - sizeof(T)` on BE) at all five
  placement/read sites. Sweep of WTF/WebCore for placement into integer storage found no other site.
- Board after t-webkit `85d94285`: youtube.com renders (skeleton 30 s, content 60 s, icons 120 s), 6 min with no
  cores; ~0.3 CPU-s per second of background JS afterwards.

## Compositing mode without GL (Midori segfault on a YouTube watch page, 2026-12-03)
- `watch?v=jNQXAC9IVRw` on Xvfb: page loads (title at 60 s), then the Midori UI process segfaults at ~70 s, twice in a
  row, and also with `WEBKIT_DISABLE_COMPOSITING_MODE=1`. Not a byte-order bug.
- Core (dbgsym, build-id match): `AcceleratedBackingStore::update` with `r3 = 0` <- `webkitWebViewBaseEnterAcceleratedCompositingMode`
  <- `DrawingAreaProxyCoordinatedGraphics::enterAcceleratedCompositingMode` (IPC from the web process).
- GTK has no GL on Xvfb ("Disabled hardware acceleration because GTK failed to initialize GL"), so
  `AcceleratedBackingStore::create()` returns null and the preferences say accelerated compositing is off. Every web-process
  entry honours that except `DrawingAreaCoordinatedGraphics::graphicsLayerFactory()`, which enters compositing mode
  unconditionally; `PageOverlayController` and the inspector call it without checking the setting.
- `tabor-no-compositing-without-ac.patch`: return a null factory when there is no LayerTreeHost and accelerated
  compositing is off (`GraphicsLayer::create()` accepts null). Behaviour with GL is unchanged.
- Debt: the overlay that triggers it on YouTube is not identified; with no GL such overlays are not drawn. The lasting
  answer on this hardware is GL (radeonsi BE) so GTK gets a backing store.
- After t-webkit `7045a004` the watch page still crashes Midori at ~70 s (normal and nocomp). UI core with dbgsym:
  `HardwareAccelerationManager` byte `0x40` (canUse=0, force=1), GTK GL static 0, transport mode SharedMemory. The UI
  has compositing off; the web process enters it by a path the guard does not cover. WebKit dbgsym is `-g1` (line
  tables, no types), so `tabor-diag-compositing-entry.patch` (TEMPORARY) logs the web-process settings and a backtrace
  at entry. Remove it once the path is fixed.
- t-webkit `8047cadd` (diag build) on the board: the web process now dies first (~50 s), inside the diag block itself:
  `__builtin_return_address(0)` compiled to a load from `48(r1)` (0x2c6, not a frame) and the deref faulted, so the
  log line never printed. Same class as the earlier `return-address-probe.c`; diag code only, nothing shipped uses it.
  The core still gives the entry path: `jsDocumentPrototypeFunction_startViewTransition` <- rAF callback ->
  `Document::startViewTransition` -> `Document::setActiveViewTransition` -> `RenderLayerCompositor::enableCompositingMode()`
  (unconditional) -> `attachRootLayer` -> `WebChromeClient::attachRootGraphicsLayer` -> `WebPage::enterAcceleratedCompositingMode`.
  That is YouTube's `document.startViewTransition()`; `WEBKIT_DISABLE_COMPOSITING_MODE` does not gate it.
- `tabor-no-view-transitions-without-ac.patch` replaces the diag patch: in `WebPage::updatePreferences` (GTK), with
  accelerated compositing off, set `ViewTransitionsEnabled` and `CrossDocumentViewTransitionsEnabled` false. Both gate
  the API by `[EnabledBySetting]`, so pages see no `startViewTransition` and use their fallback (as in browsers without
  the API). `updateSettingsGenerated()` restores them when compositing is on; with GL nothing changes.
  `tabor-no-compositing-without-ac.patch` stays (same contract for overlay/inspector callers).
- Board after t-webkit `397f80de` (`3093ab0`, diag patch removed): `watch?v=jNQXAC9IVRw` on Xvfb, normal and
  `WEBKIT_DISABLE_COMPOSITING_MODE=1`, 200 s each: no cores (Midori and the web process alive). The watch page renders
  completely (player chrome, title, channel, actions); the player shows "Your browser can't play this video": no
  H.264/VP9/AV1 decoder in GStreamer yet (gst-libav/ffmpeg, lane t-ffmpeg) and WebKit asks for gst-plugins-bad
  (fakevideosink, WebVTT encoder).
