"""Adapter kind: inventory-refresh. Moved out of pipeline_executor.py."""

from __future__ import annotations

import json


def run(run_id: str, stage: dict | None = None, settings=None, workflow: str = "", **_) -> None:
    from services.ansible import scan_ansible_controller
    from services.ansible_inventory import parse_ansible_hosts, sync_ansible_inventory_to_rules
    from services.automation_pipeline import append_event
    from services.docker_swarm import scan_docker_controller, sync_docker_inventory_to_rules
    from services.integration_store import save_ansible_snapshot, save_docker_snapshot
    from services.inventory_model import reconcile_rules_inventory
    from services.pipeline_kinds._runtime import set_stage
    from services.rules_store import load_rules, save_rules

    set_stage(run_id, "inventory-refresh", "active", "Refreshing Docker and Ansible inventory snapshots.")

    ansible_scan = scan_ansible_controller()
    save_ansible_snapshot(ansible_scan)
    parsed_ansible = parse_ansible_hosts(ansible_scan.get("inventory_content", ""))

    docker_scan = scan_docker_controller()
    save_docker_snapshot(docker_scan)

    rules = load_rules()
    ansible_result = sync_ansible_inventory_to_rules(rules, parsed_ansible)
    docker_result = sync_docker_inventory_to_rules(rules, docker_scan)
    reconcile = reconcile_rules_inventory(rules)
    save_rules(rules)

    summary = {
        "ansible": ansible_result,
        "docker": docker_result,
        "clusters": reconcile.get("clusters"),
    }
    append_event(run_id, "info", "inventory-refresh", json.dumps(summary, sort_keys=True))
    set_stage(run_id, "inventory-refresh", "complete", "Docker and Ansible inventory refreshed.")
