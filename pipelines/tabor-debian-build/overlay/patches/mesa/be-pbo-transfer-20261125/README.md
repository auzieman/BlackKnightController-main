# No GPU texel transfers through buffer objects on big-endian radeonsi (2026-11-25)

Buffer objects are CPU-native (buffer-object contract), while typed fetch and store through
buffer textures or images is LE. Two GPU transfer paths cross that boundary as if both sides
were texels:
- **st PBO helpers**: glTexSubImage from, and glReadPixels/glGetTexImage into, a bound pixel
  buffer, using a texel-buffer view of the PBO;
- **compute-based texture transfers** (`PIPE_TEXTURE_TRANSFER_COMPUTE`): texels stored into a
  buffer the CPU then reads raw.

Change:
- New cap `buffer_texel_fetch_endian_mismatch`: radeonsi sets it on BE, and
  `st_init_pbo_helpers` leaves PBO upload/download disabled when it is set. PBO operations then
  map the PBO on the CPU and go through texture transfers, which convert (be-texel-contract).
- radeonsi keeps `PIPE_TEXTURE_TRANSFER_BLIT` (texel to texel on the GPU, LE to LE, then the
  converting map) and drops COMPUTE on BE.

Still open: application buffer textures (glTexBuffer + texelFetch/imageLoad in app shaders).
For multi-byte formats the fetch converts before the shader sees the value. Fixing that needs a
shader rewrite to a raw load, a reverse, and a manual format decode. Recorded in the L1b map.
