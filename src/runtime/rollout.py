"""Run harness versions on tasks and log one JSONL row per rollout. Fixed.

A harness version is a directory with an `agent.py` exposing `solve(issue, env, llm) -> dict`.
The runtime, not the harness, extracts the patch and grades it.

CLI example (pilot):
  python -m src.runtime.rollout --harness src/harness_v0 --version h0 --pool spare --n-tasks 30 \
      --rollouts 3 --workers 16 --run pilot
"""
import argparse
import hashlib
import importlib.util
import json
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from . import config
from .docker_env import DockerEnv, ProxyEnv
from .evaluate import evaluate
from .llm import LLM, StepLimitExceeded
from .pools import load_instances, load_pools

_write_lock = threading.Lock()
_load_lock = threading.Lock()
_loaded = {}


def load_harness(harness_dir):
    """Import a harness directory as its own package, so many versions can coexist in one process."""
    harness_dir = Path(harness_dir).resolve()
    with _load_lock:
        if harness_dir in _loaded:
            return _loaded[harness_dir]
        name = "harness_" + hashlib.md5(str(harness_dir).encode()).hexdigest()[:10]
        spec = importlib.util.spec_from_file_location(
            name, harness_dir / "__init__.py", submodule_search_locations=[str(harness_dir)])
        pkg = importlib.util.module_from_spec(spec)
        sys.modules[name] = pkg
        spec.loader.exec_module(pkg)
        agent = importlib.import_module(f"{name}.agent")
        _loaded[harness_dir] = agent
        return agent


def run_one(harness_dir, version, instance, rollout_id, run, llm_model=None):
    agent = load_harness(harness_dir)
    iid = instance["instance_id"]
    t0 = time.time()
    llm = LLM(model=llm_model)
    llm.deadline = t0 + config.ROLLOUT_TIMEOUT_S
    env, patch, info, err = None, "", {}, None
    try:
        env = DockerEnv(instance["image"])
        try:
            info = agent.solve(instance["problem_statement"], ProxyEnv(env), llm) or {}
            exit_status = info.get("exit_status", "submitted")
        except StepLimitExceeded as e:
            exit_status = "limit: " + str(e)
        patch = env.get_patch()
    except Exception:
        exit_status, err = "error", traceback.format_exc()
    finally:
        if env:
            env.close()
    agent_time = time.time() - t0
    result = evaluate(instance, patch, run_id=f"{run}.{version}.{rollout_id}")
    row = {
        "run": run, "version": version, "instance_id": iid, "rollout_id": rollout_id,
        "success": result["resolved"], "eval_error": result["error"], "exit_status": exit_status,
        "steps": llm.n_calls, **llm.token_totals(),
        "agent_time_s": round(agent_time, 1), "total_time_s": round(time.time() - t0, 1),
        "patch_chars": len(patch),
    }
    traj_dir = config.LOG_DIR / "traj" / run / version / iid
    traj_dir.mkdir(parents=True, exist_ok=True)
    (traj_dir / f"{rollout_id}.json").write_text(json.dumps({
        "row": row, "info": info, "error": err, "patch": patch,
        "llm_calls": llm.calls, "commands": env.commands if env else [],
    }, default=str))
    return row


def results_path(run):
    return config.LOG_DIR / f"{run}.jsonl"


def done_keys(run):
    p = results_path(run)
    if not p.exists():
        return set()
    with open(p) as f:
        return {(r["version"], r["instance_id"], r["rollout_id"]) for r in map(json.loads, f)}


def run_batch(jobs, run, workers):
    """jobs: list of (harness_dir, version, instance, rollout_id). Skips jobs already logged (resumable)."""
    config.LOG_DIR.mkdir(exist_ok=True)
    done = done_keys(run)
    todo = [j for j in jobs if (j[1], j[2]["instance_id"], j[3]) not in done]
    print(f"{len(jobs) - len(todo)} already done, {len(todo)} to run", flush=True)
    rows = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(run_one, h, v, inst, r, run): (v, inst["instance_id"], r) for h, v, inst, r in todo}
        for k, fut in enumerate(as_completed(futs), 1):
            try:
                row = fut.result()
            except Exception:
                print("FAILED", futs[fut], traceback.format_exc(), flush=True)
                continue
            with _write_lock, open(results_path(run), "a") as f:
                f.write(json.dumps(row) + "\n")
            rows.append(row)
            print(f"[{k}/{len(todo)}] {row['version']} {row['instance_id']} r{row['rollout_id']} "
                  f"success={row['success']} steps={row['steps']} t={row['total_time_s']}s "
                  f"{row['exit_status'][:40]}", flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harness", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--pool", required=True, choices=["selection", "feedback", "heldout", "spare"])
    ap.add_argument("--n-tasks", type=int, default=None, help="first N tasks of the pool")
    ap.add_argument("--rollouts", type=int, default=1)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--run", required=True, help="run name; results go to logs/<run>.jsonl")
    ap.add_argument("--only-local", action="store_true", help="skip tasks whose Docker image is not pulled yet")
    a = ap.parse_args()
    instances = load_instances()
    ids = load_pools()[a.pool]
    if a.only_local:
        import subprocess
        ids = [i for i in ids if subprocess.run(["docker", "image", "inspect", instances[i]["image"]],
                                                capture_output=True).returncode == 0]
    ids = ids[: a.n_tasks]
    jobs = [(a.harness, a.version, instances[i], r) for i in ids for r in range(a.rollouts)]
    run_batch(jobs, a.run, a.workers)


if __name__ == "__main__":
    main()
