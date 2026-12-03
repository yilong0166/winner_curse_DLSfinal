"""Grade a patch with the official SWE-bench evaluator (hidden tests). Fixed."""
import docker
from swebench.harness.run_evaluation import run_instance
from swebench.harness.utils import make_test_spec

from . import config

_client = None


def _docker():
    global _client
    if _client is None:
        _client = docker.from_env(timeout=config.EVAL_TIMEOUT_S, max_pool_size=128)
    return _client


def evaluate(instance: dict, patch: str, run_id: str) -> dict:
    """Return {"resolved": bool, "error": str|None}. Empty patch counts as unresolved without running tests."""
    if not patch.strip():
        return {"resolved": False, "error": "empty_patch"}
    spec = make_test_spec(instance)
    pred = {"instance_id": instance["instance_id"], "model_name_or_path": "rsi", "model_patch": patch}
    try:
        _, report = run_instance(spec, pred, _docker(), run_id, timeout=config.EVAL_TIMEOUT_S)
    except Exception as e:
        return {"resolved": False, "error": f"eval_exception: {e}"}
    if not report:
        return {"resolved": False, "error": "no_report"}
    r = report.get(instance["instance_id"], {})
    return {"resolved": bool(r.get("resolved", False)),
            "error": None if r.get("patch_successfully_applied", True) else "patch_apply_failed"}
