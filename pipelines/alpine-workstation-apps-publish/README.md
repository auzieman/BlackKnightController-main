# Workstation companion feed publication

Consumes the checksum-pinned repository payload described by payload.json.
Publishes four signed companion APKs to an immutable snapshot, retaining the
previous v3.24 symlink target for rollback. Verifies every listed payload byte over
HTTPS and resolves all packages with a clean Alpine client and the existing key.
The base AlpinE repository and signing trust are unchanged. This pipeline updates
the repository landing page; it does not rewrite unrelated articles.
