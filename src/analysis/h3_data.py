"""Load per-(version, task) rollout outcomes of a loop for the H3 analysis.

Sources (all written by the runtime, read only here):
- logs/<loop>.jsonl         selection runs of the loop itself (rollout ids g<NN>sel); incumbents are re-scored every generation
- logs/rerun<tag>.jsonl     G_rerun: H_0 and every accepted version on the 32 selection tasks x 2 (rr0, rr1)
- logs/heldout<tag>.jsonl   G_true: H_0 and every accepted version on the 100 held-out tasks x 1
Version names: the loop log uses "g05_c1"; rerun / held-out logs use "<tag>_g05_c1" (tag t1 = loop14t seed 1). H_0 is "v000".
"""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _rows(path):
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def outcomes(loop="loop14t_s1", tag="t1", result_tag="14or", heldout=False):
    """Return {version: {instance_id: [0/1, ...]}} for the selection set (default) or the held-out set.

    API failures never appear as rows (the runtime retries them), so every row is a real attempt.
    """
    out = defaultdict(lambda: defaultdict(list))
    strip = lambda v: v[len(tag) + 1:] if v.startswith(tag + "_") else v
    if heldout:
        for r in _rows(ROOT / "logs" / f"heldout{result_tag}.jsonl"):
            v = r["version"]
            if v == "v000" or v.startswith(tag + "_"):
                out[strip(v)][r["instance_id"]].append(int(r["success"]))
        return out
    for r in _rows(ROOT / "logs" / f"{loop}.jsonl"):
        if r["rollout_id"].endswith("sel"):
            out[r["version"]][r["instance_id"]].append(int(r["success"]))
    for r in _rows(ROOT / "logs" / f"rerun{result_tag}.jsonl"):
        v = r["version"]
        if v == "v000" or v.startswith(tag + "_"):
            out[strip(v)][r["instance_id"]].append(int(r["success"]))
    return out


def history(loop="loop14t_s1"):
    return _rows(ROOT / "runs" / loop / "history.jsonl")
