# AlpinE source hub

Bootstrap action creates private auzietek/upstream-e organizations and AlpinE,
and optionally enrolls the supplied operator public SSH key. Push AlpinE's main
branch to its local Gitea origin, then run action=mirrors with ref=<commit>.

The mirrors action reads catalog/sources.json from that AlpinE commit. Native
Gitea pull mirrors refresh upstream every eight hours. Separate writable forks
get alpine-dev branches. Reruns reuse repositories and never reset fork history.
Each failed source is recorded while the remaining sources continue. A run with
any failure exits nonzero. No builds or GitHub pushes occur here.

Uses a scoped auzieman API token retained in gitea-source-automation Secret.
Secrets do not enter logs. Sources/logs/receipt live under
/var/lib/bkc/alpine-sources/runs/<run-id> on edge's control node.

Bootstrap run c262a86b-907f-4751-abc3-cb3b7acdfb66 passed. AlpinE main was pushed
over the operator SSH key. Initial mirror run:
9e4532cb-55cc-4f6b-b859-ed4aa68dc3ab (catalog commit 5aa6d09).
