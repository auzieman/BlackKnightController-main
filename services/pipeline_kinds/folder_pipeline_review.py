"""Adapter kind: folder-pipeline-review. Moved out of pipeline_executor.py."""

from __future__ import annotations

import json


def run(run_id: str, stage: dict, settings=None, workflow: str = "", **_) -> None:
    from services.automation_pipeline import append_event
    from services.pipeline_catalog import pipeline_by_id, resolve_pipeline_dictionary
    from services.pipeline_kinds._runtime import execution_error, request_inputs, set_stage

    stage_name = str(stage["name"])
    pipeline_id = str(stage.get("pipeline_id") or "").strip()
    pipeline = pipeline_by_id(pipeline_id)
    if not pipeline:
        raise execution_error(f"Pipeline '{pipeline_id}' is not available in the catalog.")

    resolved = resolve_pipeline_dictionary(pipeline, run_inputs=request_inputs(run_id))
    missing = list(resolved.get("missing", []))
    if missing:
        raise execution_error(
            f"Pipeline '{pipeline_id}' is missing required dictionary values: {', '.join(missing)}"
        )

    stage_spec = next(
        (
            item
            for item in pipeline.get("stages", [])
            if str(item.get("id") or item.get("name") or "").strip() == stage_name
        ),
        {},
    )
    item_spec = next(
        (
            item
            for item in pipeline.get("items", [])
            if str(item.get("id") or item.get("name") or "").strip() == stage_name
        ),
        {},
    )
    evidence = {
        "pipeline_id": pipeline_id,
        "pipeline_name": pipeline.get("name"),
        "source_type": pipeline.get("source_type"),
        "source_layers": [layer.get("source_type") for layer in pipeline.get("source_layers", [])],
        "stage": {
            "id": stage_spec.get("id") or stage_name,
            "action": stage_spec.get("action") or item_spec.get("action"),
            "transport": stage_spec.get("transport"),
            "risk": stage_spec.get("risk") or item_spec.get("risk"),
            "with": stage_spec.get("with", {}),
            "produces": stage_spec.get("produces", []),
        },
        "dictionary": {
            "keys": sorted(str(key) for key in resolved.get("values", {}).keys()),
            "target_host": resolved.get("values", {}).get("target_host"),
            "provisioning_interface": resolved.get("values", {}).get("provisioning_interface"),
            "enable_dhcp_service": resolved.get("values", {}).get("enable_dhcp_service"),
            "dhcp_range_start": resolved.get("values", {}).get("dhcp_range_start"),
            "dhcp_range_end": resolved.get("values", {}).get("dhcp_range_end"),
            "boot_image_name": resolved.get("values", {}).get("boot_image_name"),
            "netboot_root": resolved.get("values", {}).get("netboot_root"),
            "target_vmid": resolved.get("values", {}).get("target_vmid"),
            "target_vm_name": resolved.get("values", {}).get("target_vm_name"),
            "target_vm_boot_nic": resolved.get("values", {}).get("target_vm_boot_nic"),
            "target_vm_boot_bridge": resolved.get("values", {}).get("target_vm_boot_bridge"),
            "target_vm_management_nic": resolved.get("values", {}).get("target_vm_management_nic"),
            "target_vm_management_bridge": resolved.get("values", {}).get("target_vm_management_bridge"),
            "enable_vm_create": resolved.get("values", {}).get("enable_vm_create"),
            "enable_pxe_boot": resolved.get("values", {}).get("enable_pxe_boot"),
            "enable_install": resolved.get("values", {}).get("enable_install"),
        },
        "mode": "review-only",
    }
    append_event(run_id, "info", stage_name, json.dumps(evidence, sort_keys=True))
    set_stage(run_id, stage_name, "complete", str(stage.get("complete", "Folder pipeline review stage completed.")))
