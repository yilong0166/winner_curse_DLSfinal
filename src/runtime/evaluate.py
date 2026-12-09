"""Grade a patch with the official SWE-bench evaluator (hidden tests). Fixed."""
import re
from pathlib import Path

import docker
from swebench.harness.constants import RUN_EVALUATION_LOG_DIR
from swebench.harness.run_evaluation import run_instance
from swebench.harness.utils import make_test_spec

from . import config

_client = None


def _docker():
    global _client
    if _client is None:
        _client = docker.from_env(timeout=config.EVAL_TIMEOUT_S, max_pool_size=128)
    return _client


MODEL_NAME = "rsi"
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _test_details(instance_id: str, run_id: str, report: dict) -> dict:
    """Hidden-test details for the proposer (test-feedback loops only; added 2026-12-04).
    Grading does not use this. Never includes the gold patch."""
    status = report.get("tests_status", {}) or {}
    f2p = status.get("FAIL_TO_PASS", {}) or {}
    p2p = status.get("PASS_TO_PASS", {}) or {}
    out = {
        "target_total": len(f2p.get("success", [])) + len(f2p.get("failure", [])),
        "target_failing": list(f2p.get("failure", [])),
        "broken_total": len(p2p.get("failure", [])),
        "broken": list(p2p.get("failure", []))[:10],
        "output_tail": "",
    }
    p = Path(RUN_EVALUATION_LOG_DIR) / run_id / MODEL_NAME / instance_id / "test_output.txt"
    try:
        text = _ANSI.sub("", p.read_text(errors="replace"))
        start = text.find(">>>>> Start Test Output")
        end = text.find(">>>>> End Test Output")
        if start != -1:
            text = text[start: end if end > start else None]
        out["output_tail"] = text[-2500:]
        out["failures"] = failure_excerpt(text)
    except OSError:
        pass
    return out


_UNITTEST_HDR = re.compile(r"^(FAIL|ERROR): \S")
_PYTEST_HDR = re.compile(r"^_{3,} .+ _{3,}$")
_SECTION_END = re.compile(r"^(={10,}.*|-{10,}|Ran \d+ tests? in .*)$")


def failure_excerpt(text: str, limit: int = 5000, per_block: int = 1500) -> str:
    """The failing-test blocks of a test log (unittest FAIL/ERROR sections, pytest failure sections), i.e. the
    assertion and traceback, instead of the last lines of the log (which are often skipped-test noise).
    If no test ran (e.g. the patched code crashes on import), the last traceback. Added 2026-12-05."""
    lines = [l for l in text.splitlines() if not l.startswith("+ ")]  # drop the eval script's shell trace
    blocks, i = [], 0
    while i < len(lines):
        if _UNITTEST_HDR.match(lines[i]) or _PYTEST_HDR.match(lines[i]):
            j = i + 1
            while j < len(lines) and not (_UNITTEST_HDR.match(lines[j]) or _PYTEST_HDR.match(lines[j])):
                if _SECTION_END.match(lines[j]) and not lines[j].startswith("-") and j > i + 1:
                    break
                if lines[j].startswith("=") and ("short test summary" in lines[j] or " passed" in lines[j]
                                                 or " failed" in lines[j] or "warnings summary" in lines[j]):
                    break
                j += 1
            block = "\n".join(lines[i:j]).strip()
            blocks.append(block if len(block) <= per_block else block[:per_block // 3] + "\n[...]\n"
                          + block[-2 * per_block // 3:])
            i = j
        else:
            i += 1
    if not blocks:
        k = max((n for n, l in enumerate(lines) if l.startswith("Traceback (most recent call last)")), default=-1)
        if k >= 0:
            blocks = ["\n".join(lines[k:k + 60]).strip()]
    out = "\n\n".join(blocks)
    return out if len(out) <= limit else out[:limit] + f"\n[... {len(blocks)} failure blocks, clipped ...]"


def evaluate(instance: dict, patch: str, run_id: str) -> dict:
    """Return {"resolved": bool, "error": str|None, "tests": dict|None}.
    Empty patch counts as unresolved without running tests (tests = None)."""
    if not patch.strip():
        return {"resolved": False, "error": "empty_patch", "tests": None}
    spec = make_test_spec(instance)
    pred = {"instance_id": instance["instance_id"], "model_name_or_path": MODEL_NAME, "model_patch": patch}
    try:
        _, report = run_instance(spec, pred, _docker(), run_id, timeout=config.EVAL_TIMEOUT_S)
    except Exception as e:
        return {"resolved": False, "error": f"eval_exception: {e}", "tests": None}
    if not report:
        return {"resolved": False, "error": "no_report", "tests": None}
    r = report.get(instance["instance_id"], {})
    try:
        tests = _test_details(instance["instance_id"], run_id, r)
    except Exception:
        tests = None
    return {"resolved": bool(r.get("resolved", False)),
            "error": None if r.get("patch_successfully_applied", True) else "patch_apply_failed",
            "tests": tests}
