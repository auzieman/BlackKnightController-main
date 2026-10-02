"""Adapter kind: event-note. Same behavior as the in-executor branch."""


def run(run_id: str, stage: dict, settings=None, workflow: str = "", **_) -> None:
    from services.automation_pipeline import append_event
    from services.pipeline_executor import _set_stage

    stage_name = str(stage["name"])
    message = str(stage.get("message", "")).strip()
    if message:
        append_event(run_id, "info", stage_name, message)
    _set_stage(run_id, stage_name, "complete", str(stage.get("complete", "Stage completed.")))
