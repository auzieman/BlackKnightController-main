"""Allowlisted dynamic load of split pipeline kinds. No sys.path dumps."""

from __future__ import annotations

import importlib.util
import os
import re
from pathlib import Path
from types import ModuleType

KIND_NAME_RE = re.compile(r"^[a-z][a-z0-9_-]{0,62}$")
_CACHE: dict[str, tuple[int, ModuleType]] = {}


def adapter_kinds_root() -> Path:
    return Path(__file__).resolve().parent / "pipeline_kinds"


def pipeline_folders_root() -> Path:
    override = os.environ.get("BKC_PIPELINE_FOLDERS_PATH", "").strip()
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[1] / "pipelines"


def kind_module_stem(kind: str) -> str:
    return str(kind).strip().lower().replace("-", "_")


def _is_under(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
        return True
    except ValueError:
        return False


def _load_module(path: Path, module_name: str) -> ModuleType:
    resolved = path.resolve()
    mtime_ns = resolved.stat().st_mtime_ns
    cached = _CACHE.get(str(resolved))
    if cached and cached[0] == mtime_ns:
        return cached[1]
    spec = importlib.util.spec_from_file_location(module_name, resolved)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load pipeline kind module from {resolved}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _CACHE[str(resolved)] = (mtime_ns, module)
    return module


def _kind_file(root: Path, kind: str) -> Path | None:
    if not KIND_NAME_RE.match(kind):
        return None
    candidate = (root / f"{kind_module_stem(kind)}.py").resolve()
    if not candidate.is_file():
        return None
    if not _is_under(candidate, root):
        return None
    return candidate


def load_kind_module(
    kind: str,
    *,
    adapter_root: Path | None = None,
    pipeline_root: Path | None = None,
    workflow: str = "",
) -> ModuleType | None:
    kind = str(kind or "").strip().lower()
    if not KIND_NAME_RE.match(kind):
        return None
    adapters = (adapter_root or adapter_kinds_root()).resolve()
    adapter_file = _kind_file(adapters, kind)
    if adapter_file is not None:
        return _load_module(adapter_file, f"bkc_kind_{kind_module_stem(kind)}")
    workflow = str(workflow or "").strip().lower()
    if not KIND_NAME_RE.match(workflow):
        return None
    pipelines = (pipeline_root or pipeline_folders_root()).resolve()
    handler = (pipelines / workflow / "handlers.py").resolve()
    if not handler.is_file() or not _is_under(handler, pipelines):
        return None
    return _load_module(handler, f"bkc_pipeline_{kind_module_stem(workflow)}_handlers")


def load_kind_runner(
    kind: str,
    *,
    adapter_root: Path | None = None,
    pipeline_root: Path | None = None,
    workflow: str = "",
):
    module = load_kind_module(
        kind,
        adapter_root=adapter_root,
        pipeline_root=pipeline_root,
        workflow=workflow,
    )
    if module is None:
        return None
    runners = getattr(module, "RUNNERS", None)
    if isinstance(runners, dict) and kind in runners and callable(runners[kind]):
        return runners[kind]
    named = getattr(module, f"run_{kind_module_stem(kind)}", None)
    if callable(named):
        return named
    run = getattr(module, "run", None)
    if callable(run) and not workflow:
        return run
    if callable(run) and getattr(module, "__file__", "").endswith("handlers.py"):
        return None
    if callable(run):
        return run
    return None


def run_loaded_kind(
    kind: str,
    run_id: str,
    stage: dict,
    settings: dict | None = None,
    *,
    workflow: str = "",
    adapter_root: Path | None = None,
    pipeline_root: Path | None = None,
) -> bool:
    runner = load_kind_runner(
        kind,
        adapter_root=adapter_root,
        pipeline_root=pipeline_root,
        workflow=workflow,
    )
    if runner is None:
        return False
    runner(run_id, stage, settings, workflow=workflow)
    return True
