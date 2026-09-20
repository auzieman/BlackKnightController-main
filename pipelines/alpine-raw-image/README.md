# AlpinE raw USB disk image

Uses the completed native APK feed; does not rebuild E packages. `package_run`
must identify a completed alpine-native-build run. Publishes an immutable copy
of its signed APKs/index and public key under ns1's existing /netboot route.
Only public material leaves the builder; signing private keys stay there.

Fetches an exact AlpinE Git commit, renders build.sh.j2 and stages it on R730.
The Alpine container runs alpine-make-vm-image, installed from Alpine 3.24.
That tool owns NBD, partitions, filesystems, kernel and bootloader installation.
The privileged builder uses host NBD devices under a build lock; no physical
disk target is supplied. Output is a new 12GiB sparse raw file per BKC run.

Inputs: ref, package_run, boot_mode (BIOS or UEFI). First proof uses BIOS,
partitioned raw media with the LTS kernel and USB/NVMe/virtio initramfs support.
There is no automatic VM deployment or disk replacement.

Watch: `ssh lab-ai-worker 'tail -F /var/lib/alpine-build/image-current.log'`

Public feed is lab-local HTTP with native APK signatures; public Auzietek
hosting remains a separate promotion. Live image local accounts are described
in AlpinE/image/README.md. VM145 boot validation is required after image build.
