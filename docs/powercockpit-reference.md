# Recovered PowerCockpit reference for BKC

The owner was PowerCockpit's lead QA and trade-show product representative.
BlackKnightController is intended to succeed its node/cluster administration
model. The priority is **core logic and operator workflow**: nodes, clusters,
selected-set actions, reusable images, per-node personalization and durable
results. Bulk source recovery supports that alignment; it is not the product goal.

Start with [the concrete UI/logic alignment](powercockpit-bkc-realignment.md),
then use [the project skill](../.agents/skills/bkc-powercockpit-reference/SKILL.md)
and [scoped prompts](../prompts/powercockpit/architecture.md).

## Verified recovery

Recovered distribution: Turbolinux PowerCockpit 2.0-9, dated May 3, 2002. The populated
local directory is `/home/auzieman/Projects/power-cockpig`; the initially mentioned
`~/Programs/power-cockpit` was not present in this environment.

Read-only media copy on R730:
`/srv/data1/bkc-reference/powercockpit-2.0-9/media`.
Validated extraction:
`/srv/data1/bkc-reference/powercockpit-2.0-9/unpacked-004`.

- 556 original files,366,866,660 bytes; SHA256 inventory retained.
- 128 RPMs and128 other/nested archives extracted:256 archives, zero failures.
- 104,606 archive member records;1,169,376,361 materialized bytes.
- 4,207 files in PowerCockpit application packages, including91 Glade layouts,
 66 `.pl` files and293 `.pm` files. Counts include bundled dependencies and
 interfaces; they are not counts of application implementation modules.

[Receipt and selected source hashes](reference/powercockpit-2.0-9/receipt.json)
and [original media inventory](reference/powercockpit-2.0-9/media-inventory.json)
make the source traceable. The worker also retains `archives.json` (package
metadata/scriptlets) and `members.jsonl` (member hashes, original modes,
link/ownership metadata). Raw media and extracted vendor files stay outside Git.

## What is actually readable

Perl is directly confirmed in deployment/personalization scripts and exported
interfaces. XML preference files, module manifests and GTK/Glade layouts expose
configuration and presentation structure. Several central `.pm` files explicitly
identify themselves as generated SWIG bindings and call compiled code. They give
us the object/method contract, not every internal algorithm. This pass does not
establish Python as the core implementation language.

`Clusterbase.pm` exposes Node, Cluster, QueryCluster, ExplicitCluster,
ClusterElement and NodeScan classes. `Deployment.pm` exposes NodeDeploymentSpec,
DeploymentSpec, DeploymentRecord, DeploymentHistory and Deployer. The guide and
readable personalization script describe configuration independently from image
deployment. These are the strongest anchors for BKC realignment.

## Owner credit recovered

The application XML credits list **Auzie Morgan** under “The PowerCockpit
Development Team” at line41 in `tlcockpit.xml`, `tlcockpit-se.xml` and
`tlcockpit-ee.xml`. See [the exact paths and matched credit](reference/powercockpit-2.0-9/credits-search.json).

## Component provenance

The application RPMs identify their license as `Turbolinux, Inc. - USA`; the
readable personalization script carries a proprietary notice. The distribution
also contains separately licensed GPL/BSD/LGPL and other third-party sources.
`data/cockpit-loader/docs/LICENSE` specifically identifies that loader as GPL.
Package license fields are evidence to inspect, not a substitute for each
component's notices. The bulk archive is not one uniformly licensed codebase.

This intake derives BKC requirements and workflow structure. It does not copy
proprietary application implementation into BKC, recover a license key, decrypt
opaque components or publish vendor media. Any later source reuse must identify
the exact file/component and preserve its license/attribution obligations.

## Repeatability and execution receipt

`tools/powercockpit_intake.py` is the maintained offline intake action. It uses
Python's standard library to decode RPM/CPIO, tar and ZIP without executing
installers, scriptlets or binaries. It keeps each package separate, prevents path
escape, records special files/links instead of activating them, resolves RPM
hardlink contents, strips executable/setuid bits and enforces an expansion budget.
It is an inspection tree, not an installed filesystem.

The initial direct SSH worker preparation was a scoped offline-reference task,
not a BKC live infrastructure change. Its repeatable action and candidate recipe
are retained in `pipelines/powercockpit-reference-intake/`; live catalog dispatch
has not been promoted or tested. This exception receipt prevents a one-off
command trail from being mistaken for an operational BKC deployment.

Validation: five extraction checks passed (script content/modes, symlink
non-activation, path traversal rejection, byte budget and deferred CPIO hardlink
content), plus the complete media run with all 128 RPMs and 256 archives decoded.
Independent post-extraction verification checked all 93,570 materialized file
hashes successfully; see [verification receipt](reference/powercockpit-2.0-9/verification.json).
The current environment lacked pytest; the five test functions were executed
with isolated temporary directories using standard Python. Skill validation
passed using the host Python environment.
