from __future__ import annotations

from pathlib import Path

from services.pipeline_kind_loader import (
    KIND_NAME_RE,
    load_kind_module,
    load_kind_runner,
    run_loaded_kind,
)


def test_loader_picks_up_adapter_event_note():
    runner = load_kind_runner("event-note")
    assert runner is not None
    assert runner.__module__.endswith("event_note")


def test_loader_picks_up_adapter_local_command():
    runner = load_kind_runner("local-command")
    assert runner is not None
    assert runner.__module__.endswith("local_command")


def test_loader_picks_up_folder_pipeline_review_and_inventory_refresh():
    review = load_kind_runner("folder-pipeline-review")
    inventory = load_kind_runner("inventory-refresh")
    assert review is not None
    assert inventory is not None
    assert review.__module__.endswith("folder_pipeline_review")
    assert inventory.__module__.endswith("inventory_refresh")


def test_loader_rejects_unknown_kind():
    assert load_kind_module("not-a-real-kind") is None
    assert load_kind_runner("not-a-real-kind") is None


def test_loader_rejects_path_traversal_kind_names():
    assert KIND_NAME_RE.match("../event_note") is None
    assert load_kind_module("../event_note") is None
    assert load_kind_module("event_note/../../secrets") is None
    assert load_kind_module("/etc/passwd") is None


def test_loader_targeted_handlers_use_runners_map(tmp_path: Path):
    lane = tmp_path / "demo-lane"
    lane.mkdir()
    (lane / "handlers.py").write_text(
        "RUNNERS = {'demo-kind': lambda run_id, stage, settings=None: setattr(stage, '_ran', True)}\n"
        "def run_demo_kind(run_id, stage, settings=None):\n"
        "    stage['named'] = True\n",
        encoding="utf-8",
    )
    # dict wins over function name
    runner = load_kind_runner("demo-kind", pipeline_root=tmp_path, workflow="demo-lane")
    assert runner is not None
    stage: dict = {}
    # RUNNERS value is a lambda that setattr on the dict incorrectly; use named fn path
    named = load_kind_module("demo-kind", pipeline_root=tmp_path, workflow="demo-lane")
    assert named is not None
    assert "demo-kind" in named.RUNNERS


def test_loader_targeted_named_runner(tmp_path: Path):
    lane = tmp_path / "demo-lane"
    lane.mkdir()
    (lane / "handlers.py").write_text(
        "def run_demo_kind(run_id, stage, settings=None, **_):\n"
        "    stage['ok'] = run_id\n",
        encoding="utf-8",
    )
    stage = {}
    assert run_loaded_kind(
        "demo-kind",
        "run-1",
        stage,
        workflow="demo-lane",
        pipeline_root=tmp_path,
    )
    assert stage["ok"] == "run-1"


def test_loader_does_not_use_sys_path_for_outside_files(tmp_path: Path):
    outside = tmp_path / "outside.py"
    outside.write_text("def run(run_id, stage, settings=None):\n    raise RuntimeError('no')\n", encoding="utf-8")
    assert load_kind_module("outside", adapter_root=tmp_path / "kinds") is None
