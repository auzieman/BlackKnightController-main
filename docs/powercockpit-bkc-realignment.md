# BKC realignment: nodes, clusters and personalization

This is a source-backed implementation direction, not a claim of completed UI
or runtime changes. [Recovery receipt](reference/powercockpit-2.0-9/receipt.json)
identifies exact files and hashes. The owner identified these core concepts as
the important part of PowerCockpit, rather than preserving its old technology.

## Recovered object boundaries

| Confirmed legacy evidence | Meaning for BKC |
|---|---|
| `Clusterbase.pm`: Node `ID`, `getProp`, `setProp`, `props`, change notifications, read/write | A stable node identity with inspectable properties and observed changes. A display name or connection address is not the identity itself. |
| ExplicitCluster `addNode`/`removeNode`; QueryCluster `setQuery`, `setPath`, `runQuery`; Guide§5.2 | Distinguish saved membership from a saved selection query. A collection contains references to nodes rather than separate copies of their properties. |
| `defaultclusters.xml`: named root and NodeProps including address, MAC, name, status, architecture/type | A navigable collection tree and comparable property columns. Preserve BKC's richer typed resources and graph relationships. |
| Administration `AdminWindow.conf`, `StatusWindow.glade`, Guide§8 | Keep the selected set visible while launching actions and reviewing per-target results. |
| `Deployment.pm`: DeploymentSpec, NodeDeploymentSpec, DeploymentRecord, DeploymentHistory | Separate a reusable plan, its per-node binding, a specific run, and its history. An image is not the identity of the resulting node. |
| Personalization defaults contain per-host matching/order; Debian personalization script reads a config file and configures an installed root's hostname/network | Personalization binds reusable content to a target identity. Inspect the resolved values before applying an OS-specific adapter. |

SWIG bindings establish exported interfaces only. Matching, ordering and conflict
resolution inside compiled code have not been reconstructed. The BKC choices
below are explicit design decisions, not invented legacy implementation facts.

## Operator surface

Keep the existing inventory/resource console and graph. Realign the default
workbench around the selected node or collection:

- Left: saved explicit groups and query groups, search, membership count and
  refresh state. Keep platform clusters as typed resources; do not confuse a
  Kubernetes cluster with an arbitrary saved selection.
- Center: selected nodes and comparable properties, reachability, desired versus
  observed state and fact freshness. Preserve selection when opening details.
- Context pane: properties, relationships, applicable actions, personalization
  preview, deployment records and recent results for that selected set.
- Run panel: per-target progress and validation with aggregate comparison;
  expandable raw evidence and retry of selected failures.

Images, profiles and pipelines remain reusable resources reached from this
workbench. The pipeline page remains the recipe/history editor, rather than the
only place an operator can perform an action. Keep useful existing integrations.

## Existing BKC seams, checked in source

| Current implementation | Scoped alignment work |
|---|---|
| `services/inventory_model.py`: `merge_host_config` merges globals, one group's locals and node data; `resolve_group_hosts` enumerates explicit stored members | Add query selection through a shared resolver without replacing existing explicit groups. Return stable node references and selection provenance. `_cluster_records` is identity deduplication, not a user-facing query-cluster implementation. |
| `services/resource_graph.py`, `html_templates/inventory_console.html.j2` already expose typed resources, relationships and selected resource/group context | Add saved/query collection navigation and a persistent selected-set context to this workbench. Avoid another independent inventory UI. |
| `services/action_catalog.py`, `services/remote_admin.py` and pipeline services | Use one action definition with node/group/pipeline launch paths; track per-target results on workers and promote validated facts. Do not make new UI callbacks own SSH orchestration. |
| `services/template_assets.py`: templates and layered variable resolution; existing Trixie/Windows personalization lanes in `services/pipeline_executor.py` | Extract reusable personalization rendering/validation contracts from existing behavior. Preserve working lanes while introducing a reviewed, per-node resolved plan. Do not substitute old Perl network file writers for current distro tooling. |
| `docs/node-json-model.md`, `docs/pipeline-action-model.md`, `docs/pxe-capture-redeploy-and-rescue.md` | These stay authoritative BKC contracts. PowerCockpit evidence sharpens their implementation, rather than replacing them with a parallel schema. |

## Explicit BKC design decisions

A collection references existing node IDs. An explicit collection stores those
IDs; a query collection stores its predicate and scope plus a timestamped result.
Snapshot target IDs when dispatching a run, so a refreshed query cannot silently
add a machine to an already-approved operation. Show selection age and differences.

Resolve a personalization plan for each target, recording profile/template
revision, OS/architecture, requested hostname/network/role and source of each
value. Preserve current precedence initially. If multiple selected groups supply
conflicting values, show the conflict instead of silently applying traversal order.
Keep secrets as references and redact the preview. Record rendered-plan digest,
validation and resulting observed identity separately from desired input.

An image asset is immutable captured content with a manifest/checksum. A
personalization profile is reusable configuration intent. A deployment binds
image, layout/profile, target and per-node resolved plan. A deployment record
captures what actually happened and links to boot/service validation evidence.
Rescue enrollment is an independent lifecycle state, not deployment success.

## Implement in coherent increments

1. **Node/collection workbench:** shared selection resolver, explicit/query
   collections, persistent selected-set context and property comparison. Prove
   that changing query membership does not mutate dispatched run targets.
2. **Reusable grouped action:** invoke one existing harmless probe action from
   the workbench and CLI/pipeline paths. Prove mixed success/failure reporting,
   produced facts and targeted retry without duplicate successful work.
3. **Personalization preview and application:** lift existing variable/template
   behavior into a per-target resolved plan, with visible conflicts and current
   distro adapters. Prove two nodes can share an image yet receive distinct
   identities and retain distinct validation/deployment records.
4. **Capture/deploy/rescue continuity:** connect the existing collectors and
   lifecycle records; validate a disposable restore and its local-disk boot.

These increments are implementation tasks, not performed by this reference
intake. They keep the recovered model useful without turning BKC into a port of
an obsolete toolkit. Use [the focused prompt](../prompts/powercockpit/nodes-clusters-personalization.md)
to begin the first requested slice.
