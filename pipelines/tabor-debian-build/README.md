# Controlled Tabor MATE lane

Current state: blocked in preflight, no compiler dispatched. build-plan.json is the maintained selected-batch plan and names the exact outstanding repairs, producer review and ordered acceptance gates. Nine complete source sets are reused. The previous uncorrected three-source retry loop must not resume.

BKC is the existing edge Swarm controller. Portable templates live here; lab host and factory values live in dictionaries/pipelines/Tabor_Debian_Build/dictionary.json. scripts/render.py is a small template adapter for the recovered runner, whose executor lacks the newer render-stage primitive. It resolves BKC dictionaries, renders Jinja, records the exact artifact/checksum and configuration layers, and retains stdout/stderr under the BKC run ID. No build features were added to the worker.

Read-only review evidence is retained in BKC runs listed in build-plan.json. The original compatibility failure is run 48a3a143-b07b-4a3a-894d-ba8b5cdeb1d3. Full reports, rendered scripts and results live under /app/dictionaries/artifacts/<run-id>. Review success is not compilation, indexing, installation or hardware acceptance.

Current CLI trigger: python3 /app/bkc_cli.py trigger-pipeline --pipeline-id tabor-debian-build. It records an explicit admission failure while the plan is blocked. The recovered edge CLI lacks run-status; inspect the BKC run page or its existing automation_runs storage API.

Mount qualified source, SDK and active repository assets read-only; use NFS where available or existing local bind mounts. Do not stage input bundles per attempt. Writable compilation roots and a shared bounded cache are separate. Debian source outputs are DSC plus source tar members, not .src.deb. Preserve full package splits. Promote only one latest successful validated source set; failed attempts leave active unchanged. Repository promotion and cleanup remain unimplemented.

User priority: prerequisite libraries and native tools first for both MATE and WebKit. Consumer compilation is held until the complete patched-source dependency closure passes against the actual shared pool. Restricted audit candidates require architecture/profile review; index absence alone never authorizes a rebuild.

Full prerequisite analysis uses dependency-closure.py.j2 and an unmodified hash-pinned export of Forge tools/app-closure-audit.py. It reuses cached metadata, overrides selected sources with their patched audit records and includes independent build dependencies. It writes one reusable metadata workspace, not per-build source/toolchain bundles. Its simulated producer availability is planning evidence only. Run 9b6bc65d-ada5-4a0e-9bd1-bef6feda9d53 records this analysis; source/tool export identity is in memory/closure-tool.json. The template adapter checks rendered Python syntax before execution.
