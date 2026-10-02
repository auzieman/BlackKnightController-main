# BKC issue — live-load skills, split the executor

September 6, 2026 09:28 PDT. Operator: first OpenShift smoke cluster looks
good. New finding while wiring `trixie-openshift-host-prepare`: edits landed
in `services/pipeline_executor.py`. That file and the main BKC UI/services
must live-load paths. The executor needs a split. BKC must not require a
full container reload every time we learn a new skill.

Kanboard sync pending (OpenStack BKC still off).

## Evidence

- `pipeline_executor.py` is ~16k lines. `WORKFLOW_DEFINITIONS` plus a giant
  `if kind == ...` dispatch. Today's OpenShift validate was added there.
- UI already live-reads folder pipelines. `catalog_signature()` stamps mtimes.
  Readme: `dictionaries/pipelines/` and `pipelines/` reload from disk.
- Executor already has a live path: `_workflow_config()` reads
  `$BKC_PIPELINE_FOLDERS_PATH/<workflow>/executor.json` **before** the Python
  dict. AUZiX lanes already use that (`auzix-release-repository-consolidate`,
  `auzix-base-runtime-repair`, …) with `kind: local-command`.
- `workflow_is_supported()` is what the UI uses for Wired vs Planned. A
  folder with `executor.json` is wired without touching Python.
- What still forces a container rebuild: new **kinds** (Python runners) and
  new `WORKFLOW_DEFINITIONS[...]` entries. Also an image that bakes
  `/app/runtime/pipelines` instead of bind-mounting / git-syncing it.

September 6, 2026 09:31 PDT — operator: three tiers, not two. Core is
inventory/catalog/runs/UI. Ansible, SSH, maybe shared Python structures
are still global but **not** core. Question: the executor is already
huge — did we need to invent more logic?

Answer: **no.** `_run_openshift_k8s_validate` is a copy of the OpenStack
neutron-validate helper: upload a check script, run it over
`remote_ops`. `pipeline.json` already said `action: ssh.script.run`.
`executor.json` + `kind: local-command` already live-loads. The file is
large because each lane grew its own Python clone of "SSH this script"
instead of using the adapter once.

## Three tiers

```text
core      inventory, catalog, runs, queue, RBAC, UI
          services/pipeline_catalog.py, automation_runs, rules_store
          reload only for product bugs

adapters  global, not core: SSH (remote_ops), Ansible, Proxmox client,
          maybe a few shared kinds (folder-pipeline-review, local-command,
          event-note). action_catalog ssh.* lives here.
          change when a transport changes, not when a skill is learned

targeted  pipelines/<id>/  pipeline.json defaults.json executor.json
          scripts/ checks/ memory/
          live-load. this is a skill.
```

Wiring `ssh.script.run` to `remote_ops` is adapter work (once). An
OpenShift-named validate function is targeted logic stuffed into the
wrong tier.

September 6, 2026 09:34 PDT — operator: main loop picks up the split
via a careful include path. Python can dynamically load modules.

Yes. `importlib` in the dispatch loop, not a growing `if kind ==`.
Do **not** append the whole `pipelines/` tree to `sys.path`.

```text
allowlist (include path*)
  adapters  services/pipeline_kinds/<kind>.py
  targeted  pipelines/<id>/handlers.py   (optional)

load    importlib.util.spec_from_file_location
        path.resolve() must stay under an allowlisted root
        reject .., symlinks out, and non-.py

cache   module + mtime_ns; reload only when the file changes
        same idea as catalog_signature()

loop    kind = stage["kind"]
        runner = load_kind(kind) or load_pipeline_handler(workflow, kind)
        runner(run_id, stage)
        miss -> not a new if-branch; fail "unknown kind"
```

`executor.json` stays the usual skill. A `.py` handler is only when
JSON + bash cannot say it. Core never imports targeted modules at
process start.

September 6, 2026 09:35 PDT — first cut, no destroy. Added
`services/pipeline_kind_loader.py` and adapter kinds `event_note` /
`local_command`. Main loop tries the loader, then the existing if-chain.
`pytest --noconftest tests/test_pipeline_kind_loader.py` 7 passed before
and after the loop change. Kanboard still sync pending.

September 6, 2026 09:40 PDT — tested on bkc.edge. Copied loader +
event_note/local_command to NFS runtime, patched the Aug 28 executor
hook, bind-mounted those paths on blackknight_bkc/worker/slow-worker.
Backup: pipeline_executor.py.bak-20260906. In-container: loader module
bkc_kind_event_note, unknown/traversal rejected, foobar still wired,
/api/v1/ready 200. OpenStack still parked.

September 6, 2026 09:44 PDT — second split pass. Moved adapter kinds
folder-pipeline-review and inventory-refresh out of pipeline_executor.py.
Executor wrappers now load those modules. NFS kinds dir picked them up
without a container restart. In-container load: event-note,
local-command, folder-pipeline-review, inventory-refresh. ready 200.
Laptop pytest --noconftest 8 passed. Kanboard still sync pending.

## Split (when we cut)

```text
services/pipeline_executor.py     thin dispatch only
services/remote_ops.py            SSH adapter (already exists)
services/ansible*.py              Ansible adapter (already exists)
services/pipeline_kinds/          few shared kinds, not per-lane
pipelines/<id>/executor.json      targeted stage plan
```

Revert the OpenShift blocks in `pipeline_executor.py` when this is cut.
Replace with `executor.json` that calls existing kinds. Do not add a
fourth copy of upload-and-run.

Do not migrate all 90 lanes in one pass. New lanes go folder-first.
Legacy dict stays until a lane is re-cut.

## Runtime

Web + worker must share the same bind-mount or NFS
(`BKC_PIPELINE_FOLDERS_PATH`). `bkc-runtime-git-sync` is the pull. A new
skill is: drop a folder, UI sees it, trigger-pipeline runs it.

September 6, 2026 10:50 PDT — `lab-power-control` on bkc.edge needed the
same `_workflow_config()` live-load the laptop file already had. The
Aug 28 bound executor still keyed Wired off `WORKFLOW_DEFINITIONS` only.
Patched that hook in place; backup
`pipeline_executor.py.bak-20260906-lab-power-live-load`. Did not replace
the monolith. Folder + `executor.json` now shows Wired.

## Do not

- Invent `proxmox.vm.clone` as a new Python kind.
- Alias `baremetal-openshift-lab-prepare` onto `baremetal-openshift-lab-deploy`.
- Reload the BKC container to teach it kube2 join.
