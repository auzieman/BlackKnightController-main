# BKC issue — lab power-up / power-down pipeline on bkc.edge

September 6, 2026. Operator: leave leftover theme islands for now; the
Auzietek shield crop is good enough. Next ask was a bkc.edge pipeline for
lab power-up / power-down — options form, otherwise the existing script
as a folder pipeline.

Kanboard sync pending.

## Decision

Do not invent a new kind. Wire `pipelines/lab-power-control` with
`executor.json` + `kind: local-command` calling `ops/lab-power.sh`.
Trigger form renders `inputs.allowed` as a `<select>`. `start` / `park`
also require the confirm checkbox so a misclick does not chassis-cycle
bare metal.

## What landed

- `pipelines/lab-power-control/{pipeline.json,defaults.json,executor.json,scripts/run-lab-power.sh}`
- `ops/lab-power.sh` accepts `LAB_SSH_IDENTITY` so the edge container can
  use `/app/keys/bkc_id_rsa`
- `html_templates/pipelines.html.j2` options/select + help text for
  declared inputs
- Edge copies: NFS `runtime/pipelines/lab-power-control` (executor) and
  `dictionaries/pipelines/lab-power-control` (catalog). Current
  `ops/lab-power.sh` is copied next to the wrapper because the Aug 28
  image still has the 147-line ops script.
- Bound `/app/runtime/pipelines` on `blackknight_bkc` + both workers, and
  `pipelines.html.j2` on the web task.
- Aug 28 bound executor still only treated `WORKFLOW_DEFINITIONS` as
  wired. Added `_workflow_config()` live-load (same shape as the laptop
  file) without replacing the monolith. Backup:
  `pipeline_executor.py.bak-20260906-lab-power-live-load`.

September 6, 2026 11:19 PDT — operator: UI acting up loading that
pipeline. Evidence: `GET /pipelines?q=power&pipeline=lab-bringup-health-gate`
took 32015ms. Catalog-signature polls stacked behind it (1–2.7s). Cause:
the new `_workflow_config()` did `executor.json` `is_file()` for every
catalog workflow. ~90 NFS misses on a missing path ≈ 32s, Flask is
single-threaded. Fix: list `/app/runtime/pipelines` once and cache 5s.
In-container after reload: all-supported 6.6ms, signature 148ms, lane
still Wired. Also flattened `stages` to a name list and added
`dictionary.json` so the run map and required-input check stay sane.

September 6, 2026 11:34 PDT — operator: link kinda worked, mostly
says planned. They did queue it. Run `6f0982b3-910d-43bc-a85e-fdbbeb18d9f3`
failed immediately. Events: `'lab-power-control'` twice. Stage stayed
`planned`. That is `KeyError` from `_run_stage_plan` still doing
`WORKFLOW_DEFINITIONS[workflow]`. Catalog/UI live-load was not enough;
the worker stage loop never saw the folder plan. Patched that (and
deploy/undeploy lookups) on the bound Aug 28 executor. Set
`settings_optional` on `executor.json`. Reloaded both workers. Failed
run left as evidence; do not rewrite it.

September 6, 2026 11:42 PDT — operator asked if status is enabled.
Yes: default action, no confirm box. They queued it. Run
`7730d22a-b2ae-4def-8f6c-ba2df497ec93` got into the stage, then
`bad character range a-Z at position 5`. Typo in
`services/pipeline_kinds/local_command.py`: `A-Za-Z` instead of
`A-Za-z`. Copied the fix onto the NFS kinds bind; loader reloads on
mtime. Queue status again.

September 6, 2026 11:44 PDT — operator: just status, start, stop, and
output. Confirm box and extra actions removed. Form is those three.
`stop` still calls `ops/lab-power.sh park`. Last run output sits under
the trigger form.

September 6, 2026 11:59 PDT — operator: false loop. Agree. Two UI
runs failed (KeyError, then `a-Z` regex). I kept force-updating the
web task, which dumped login and left Last output on those failures.
Stopped bouncing. Read-only `run-lab-power.sh status` from the worker
worked: server1/server2/r730 chassis off; ipfire and ESXi ping; ollama
and OpenStack BKC down. Next UI Queue Run should use the fixed kind
without another service update.

September 6, 2026 12:04 PDT — operator: tool worked, powering up.
Run `b3471e20` action `start` completed. IPMI Up/On for server1
`.119`, server2 `.102`, r730-ai-01 `.115`.

## Do not

- Queue `start` or `park` unless the operator asked
- Overwrite the Aug 28 edge `pipeline_executor.py` with the laptop file
- Mutate VM145
