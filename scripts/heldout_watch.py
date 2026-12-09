"""Held-out evaluation that follows a running loop (T9).

Every few minutes, reads runs/<loop-id>/history.jsonl (default loop14_s<seed>) and runs every accepted version that has
no held-out result yet on the 100 held-out tasks (1 rollout each, rollout id "ho0", run "heldout14",
version name "<tag>_<vid>", tag default "s<seed>" as in the validation phase). Exits when the loop has reached the
target generation and all accepted versions are done.

Run on the VM from ~/rsi:  python scripts/heldout_watch.py --seed 1 [--loop-id loop14i_s1 --tag i1] --generations 10
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.runtime import config  # noqa: E402
from src.runtime.pools import load_instances, load_pools  # noqa: E402
from src.runtime.rollout import done_keys, run_batch  # noqa: E402

# Results from different model providers are not comparable: OpenRouter runs get their own log (2026-12-04).
RUN = "heldout" + config.RESULT_TAG  # heldout14 / heldout14or / heldout_i2m (2026-12-06)


def accepted_versions(loop_dir):
    p = loop_dir / "history.jsonl"
    if not p.exists():
        return []
    with open(p) as f:
        return [h["candidate"] for h in map(json.loads, f) if h["accepted"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--loop-id", default=None, help="default loop14_s<seed>")
    ap.add_argument("--tag", default=None, help="version-name prefix in the log, default s<seed>")
    ap.add_argument("--generations", type=int, default=10)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--poll", type=int, default=300, help="seconds between checks")
    a = ap.parse_args()

    inst = load_instances()
    ids = load_pools()["heldout"]
    loop_dir = config.REPO_ROOT / "runs" / (a.loop_id or f"loop14_s{a.seed}")
    tag = a.tag or f"s{a.seed}"
    while True:
        if not (loop_dir / "state.json").exists():  # a new loop the runner has not created yet
            time.sleep(60)
            continue
        # Read the generation before the history, so a finished loop's last acceptance is never missed.
        finished = json.loads((loop_dir / "state.json").read_text())["generation"] >= a.generations
        done = done_keys(RUN)
        jobs = [(str(loop_dir / "versions" / v), f"{tag}_{v}", inst[i], "ho0")
                for v in accepted_versions(loop_dir) for i in ids]
        # H_0 ("v000", shared by all loops) on held-out, once per log
        jobs = [(str(loop_dir / "versions" / "v000"), "v000", inst[i], "ho0") for i in ids] + jobs
        todo = [j for j in jobs if (j[1], j[2]["instance_id"], j[3]) not in done]
        if todo:
            print(f"{time.ctime()} held-out: {len(todo)} rollouts for "
                  f"{sorted({j[1] for j in todo})}", flush=True)
            run_batch(todo, RUN, a.workers)
            continue
        if finished:
            print(f"{time.ctime()} loop finished and all accepted versions evaluated", flush=True)
            return
        time.sleep(a.poll)


if __name__ == "__main__":
    main()
