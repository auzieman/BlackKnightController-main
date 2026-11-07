# PowerCockpit workflow map for BKC

Evidence root: `docs/reference/powercockpit-2.0-9/receipt.json` gives the verified
worker extraction and source inventory. The manuals use printed section/page
numbers; PDF viewer page numbers differ. Paths below are relative to an
application package's `opt/tlcockpit-2.0/` unless marked media.

| Legacy evidence | Observable operator concept | BKC translation / decision |
|---|---|---|
| User Guide §5.2; clusterbase `packages/clusterbase/defaultclusters.xml`; `NodeSelector.glade`, `NewCluster.glade` | Explicit node lists and refreshed query clusters, node properties and selection | Existing typed Nodes and group selectors; retain query definition and observed membership. Proposed BKC run policy: snapshot target IDs at dispatch, then show later membership changes separately. |
| User Guide §8; administration `preferences/AdminWindow.conf`, `StatusWindow.glade`, `PropReportEditor.glade` | One administration action on selected nodes, status and property reports | One reusable action invoked from node/group view or pipeline, per-target outcome and aggregate comparison. Preserve errors and raw evidence behind summaries. |
| User Guide §22–23; scripting `packages/scripting/tlcfsh/tlcfsh.xml`; workspace `Workspace.pm` | Scriptable operations alongside the GUI | BKC CLI/API/UI share action definitions and worker execution. SWIG wrappers identify interfaces, not the implementation behind them. |
| User Guide §14–17; deployment `preferences/CollectNodeWindow.conf`, `DeployNodesWindow.conf`, `DeploymentRecordEditor.conf`, `deployment.prefs` | Capture, image catalog, logical layout, deployment record, personalization | Separate image asset, layout/profile, deployment instance and validation evidence. Existing BKC capture/redeploy contract owns disk and boot identity. |
| i386linuxdeployment `scripts/personalization/*-config-host.pl`, `linuxostypes.xml`, `scripts/fix-lilo/*` | OS-specific preparation and personalization steps | Typed OS/architecture adapters with declared inputs and verification. Preserve normal Debian package setup. Modern initramfs/UEFI/U-Boot support is a BKC design task, not proven by these old adapters. |
| User Guide §19; deployment `BootActionEditor.glade`, `RedeployBootActionEditor.glade` | Boot-triggered actions and managed redeployment | Existing BKC stage/watchers and explicit lifecycle transitions. Re-enrollment must not blindly replay disk writes. |
| Media `data/cockpit-loader/docs/README.cockpit-loader`, `probe.c`, `modules.c`, `moduleoptions.c`, `init.c` | Small rescue environment, PCI-to-module selection, network setup, secondary shell, control client handoff | Model rescue as an independently usable boot profile; verify storage/network prerequisites and retain a recovery console. Reuse modern kernel/udev/initramfs tooling; do not revive obsolete module ABI. |
| User Guide §1.1.2–1.1.3, §8 | Proxy/multicast distribution, image layering, grouped output comparison | Transport is an adapter selected for environment and workload. Multicast is a future capability, not required for every initial BKC deployment. |
| Application manifests, `preferences/*.conf`, GTK `*.glade` | Modules advertise capabilities; layouts/configuration are separate artifacts | Resource-specific actions and views with reusable inputs/checks; no parallel page for each execution backend. Readability does not make these files open source. |

## Acceptance scenarios

1. Discover three fixture nodes, retain stable identities and facts with sources,
   save an explicit group and refresh a query group. A fact change updates the
   query selection without silently changing an already-dispatched run.
2. Run one harmless property query on the group. Two succeed and one times out.
   UI and CLI agree on per-target outcomes. Retry only the failed target; retain
   original receipts. A transport success cannot turn a failed validator green.
3. Capture a disposable VM into a checksummed manifest, restore to another
   compatible disposable disk, personalize identity, and prove a local-disk boot
   with matching deployment ID. Rescue enrollment alone does not pass deployment.
4. Drop the connection between capture and verification. Retained artifacts and
   stage state permit inspection/resume without repeating destructive writes.

These are proposed BKC acceptance scenarios, not claims of recovered or current
BKC execution. Select one scope per implementation prompt; expand only when its
end-to-end result is proven.
