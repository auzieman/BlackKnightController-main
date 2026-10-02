"""Adapter kind: local-command. Same behavior as the in-executor branch."""

from __future__ import annotations

import os
import re
import subprocess


def run(run_id: str, stage: dict, settings=None, workflow: str = "", **_) -> None:
    from services.automation_pipeline import append_event
    from services.pipeline_executor import PipelineExecutionError, _run_request_inputs, _set_stage

    stage_name = str(stage["name"])
    command = str(stage.get("command", "")).strip()
    if not command:
        raise PipelineExecutionError(f"Stage {stage_name} is missing a local command.")
    cwd = str(stage.get("cwd", "")).strip() or None
    timeout = int(stage.get("timeout", stage.get("timeout_seconds", 120)))
    env = os.environ.copy()
    env["BKC_RUN_ID"] = run_id
    for key, value in _run_request_inputs(run_id).items():
        env_key = "BKC_INPUT_" + re.sub(r"[^A-Za-z0-9_]", "_", str(key)).upper()
        if isinstance(value, (str, int, float, bool)) or value is None:
            env[env_key] = "" if value is None else str(value)
    result = subprocess.run(
        command,
        shell=True,
        cwd=cwd,
        text=True,
        capture_output=True,
        timeout=timeout,
        env=env,
        check=False,
    )
    output = "\n".join(part for part in [result.stdout, result.stderr] if part)
    if output:
        append_event(run_id, "info", stage_name, output[-6000:])
    if result.returncode != 0:
        raise PipelineExecutionError(f"Stage {stage_name} failed with exit code {result.returncode}.")
    _set_stage(run_id, stage_name, "complete", str(stage.get("complete", "Stage completed.")))
