# PowerCockpit reference intake

This candidate lane retains the repeatable offline action from the2026-11-07
recovery. It does not install PowerCockpit, alter BKC inventory or deploy a
service. The catalog execution adapter is not yet registered/tested; the
verified entrypoint is the explicit worker CLI below.

On a worker with sufficient disk space, from the repository root:

```sh
umask 077
python3 tools/powercockpit_intake.py --media MEDIA --output NEW_OUTPUT --max-gib 8
python3 tools/verify_powercockpit_intake.py NEW_OUTPUT
```

Use separate media/output trees. Preserve original media; keep extracted vendor
content and possible license data outside Git. The reference tree intentionally
uses non-executable files and metadata-only special files/links. It is not an
installed OS tree and must not be used as one.

See `docs/reference/powercockpit-2.0-9/receipt.json` for the actual R730 output,
source hashes and verified counts. Early diagnostic attempts remain on the
worker; `unpacked-004` is the accepted extraction. No automatic retry loop or
network service activation is part of this lane.
