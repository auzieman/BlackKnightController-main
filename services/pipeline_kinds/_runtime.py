"""Shared lazy hooks into core executor helpers. Kinds must not import this at core startup."""


def set_stage(run_id: str, stage_name: str, status: str, detail: str) -> None:
    from services.pipeline_executor import _set_stage

    _set_stage(run_id, stage_name, status, detail)


def request_inputs(run_id: str) -> dict:
    from services.pipeline_executor import _run_request_inputs

    return _run_request_inputs(run_id)


def execution_error(message: str) -> Exception:
    from services.pipeline_executor import PipelineExecutionError

    return PipelineExecutionError(message)
