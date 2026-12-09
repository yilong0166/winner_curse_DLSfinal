"""G_rerun for one seed (T9): H_0 and every accepted version of runs/<loop-id> (default loop14_s<seed>) on the 32 selection
tasks, 2 fresh rollouts each (rollout ids "rr0", "rr1"), logged to logs/rerun14.jsonl.
H_0 is named "v000" and shared by all seeds (run once); other versions are named "<tag>_<vid>" (tag default "s<seed>").

Run on the VM from ~/rsi after the loop has finished:  python scripts/rerun_selection.py --seed 1
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.runtime import config  # noqa: E402
from src.runtime.pools import load_instances, load_pools  # noqa: E402
from src.runtime.rollout import run_batch  # noqa: E402

RUN = "rerun" + config.RESULT_TAG  # providers / executors are not comparable (2026-12-04, 2026-12-06)
ROLLOUTS = ("rr0", "rr1")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--loop-id", default=None)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--workers", type=int, default=32)
    a = ap.parse_args()

    inst = load_instances()
    ids = load_pools()["selection"]
    loop_dir = config.REPO_ROOT / "runs" / (a.loop_id or f"loop14_s{a.seed}")
    tag = a.tag or f"s{a.seed}"
    with open(loop_dir / "history.jsonl") as f:
        accepted = [h["candidate"] for h in map(json.loads, f) if h["accepted"]]
    versions = [("v000", loop_dir / "versions" / "v000")] + \
               [(f"{tag}_{v}", loop_dir / "versions" / v) for v in accepted]
    jobs = [(str(d), name, inst[i], r) for name, d in versions for i in ids for r in ROLLOUTS]
    print(f"{len(versions)} versions x {len(ids)} tasks x {len(ROLLOUTS)} = {len(jobs)} jobs", flush=True)
    run_batch(jobs, RUN, a.workers)


if __name__ == "__main__":
    main()
