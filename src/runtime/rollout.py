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
from .llm import LLM, EndpointUnavailable, StepLimitExceeded
from .pools import load_instances, load_pools

_write_lock = threading.Lock()
# API outage handling (2026-12-04): a rollout whose model calls failed is not a task result.
OUTAGE_WAIT_S = 600   # wait when most of a batch failed on the API (endpoint down)
OUTAGE_MAX_WAITS = 72  # give up after 12 hours
SPORADIC_RETRIES = 3   # a job that keeps failing on the API while others succeed is logged as "error"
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
    if llm.endpoint_failed:
        raise EndpointUnavailable(f"{version} {iid} {rollout_id}: model API failed")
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
        "row": row, "info": info, "error": err, "patch": patch, "tests": result.get("tests"),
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
    """jobs: list of (harness_dir, version, instance, rollout_id). Skips jobs already logged (resumable).
    Jobs that fail because the model API is unavailable are not logged; they are retried (after a wait if most
    of the batch failed, i.e. the endpoint is down), so an outage never shows up as task failures."""
    config.LOG_DIR.mkdir(exist_ok=True)
    done = done_keys(run)
    todo = [j for j in jobs if (j[1], j[2]["instance_id"], j[3]) not in done]
    print(f"{len(jobs) - len(todo)} already done, {len(todo)} to run", flush=True)
    rows, waits, strikes = [], 0, {}
    while todo:
        new_rows, api_failed = _run_jobs(todo, run, workers)
        rows += new_rows
        if not api_failed:
            break
        key = lambda j: (j[1], j[2]["instance_id"], j[3])
        if len(api_failed) >= max(1, len(todo) // 2):
            waits += 1
            if waits > OUTAGE_MAX_WAITS:
                raise EndpointUnavailable(f"{run}: model API unavailable for {OUTAGE_MAX_WAITS * OUTAGE_WAIT_S // 3600} h")
            print(f"{time.ctime()} {run}: {len(api_failed)}/{len(todo)} rollouts failed on the model API; "
                  f"endpoint looks down, retrying in {OUTAGE_WAIT_S}s", flush=True)
            time.sleep(OUTAGE_WAIT_S)
            todo = api_failed
        else:
            todo = []
            for j in api_failed:
                strikes[key(j)] = strikes.get(key(j), 0) + 1
                if strikes[key(j)] < SPORADIC_RETRIES:
                    todo.append(j)
                else:  # persistent failure on one job while the endpoint works: log it, as before
                    row = {"run": run, "version": j[1], "instance_id": j[2]["instance_id"], "rollout_id": j[3],
                           "success": False, "eval_error": None, "exit_status": "error", "steps": 0,
                           "prompt_tokens": 0, "completion_tokens": 0, "agent_time_s": 0, "total_time_s": 0,
                           "patch_chars": 0}
                    with _write_lock, open(results_path(run), "a") as f:
                        f.write(json.dumps(row) + "\n")
                    rows.append(row)
            if todo:
                print(f"{run}: retrying {len(todo)} rollouts that failed on the model API", flush=True)
                time.sleep(60)
    return rows


def _run_jobs(todo, run, workers):
    rows, api_failed = [], []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(run_one, h, v, inst, r, run): (h, v, inst, r) for h, v, inst, r in todo}
        for k, fut in enumerate(as_completed(futs), 1):
            try:
                row = fut.result()
            except EndpointUnavailable:
                api_failed.append(futs[fut])
                continue
            except Exception:
                h, v, inst, r = futs[fut]
                print("FAILED", (v, inst["instance_id"], r), traceback.format_exc(), flush=True)
                continue
            with _write_lock, open(results_path(run), "a") as f:
                f.write(json.dumps(row) + "\n")
            rows.append(row)
            print(f"[{k}/{len(todo)}] {row['version']} {row['instance_id']} r{row['rollout_id']} "
                  f"success={row['success']} steps={row['steps']} t={row['total_time_s']}s "
                  f"{row['exit_status'][:40]}", flush=True)
    return rows, api_failed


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
