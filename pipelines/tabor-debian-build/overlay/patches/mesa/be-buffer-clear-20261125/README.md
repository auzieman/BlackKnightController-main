# glClearBufferData pattern on big-endian radeonsi (2026-11-25)

Buffer objects are CPU-native. Both clear methods (compute shader and CP DMA DATA) store the
dword clear value LE. `si_pipe_clear_buffer`, the application entry, lowers the pattern to
dwords in native order with `util_lower_clearsize_to_dword` (1/2-byte patterns replicated,
duplicated large patterns reduced), then byte-swaps each dword, so the stored bytes are native.
Internal driver clears (zeroing, metadata) call `si_clear_buffer` directly and are unchanged.
