"""Split the benchmark into disjoint task pools, once, with a fixed seed. Fixed.

Usage: python -m src.runtime.pools   -> writes data/pools.json and data/instances.jsonl
"""
import json
import random

from datasets import load_dataset

from . import config

POOLS_FILE = config.DATA_DIR / "pools.json"
INSTANCES_FILE = config.DATA_DIR / "instances.jsonl"


def build():
    ds = load_dataset(config.DATASET, split="test")
    keep = sorted((r for r in ds if r["difficulty"] in config.DIFFICULTIES), key=lambda r: r["instance_id"])
    ids = [r["instance_id"] for r in keep]
    random.Random(config.POOL_SEED).shuffle(ids)
    pools, i = {}, 0
    for name, n in config.POOL_SIZES.items():
        pools[name] = ids[i:i + n]
        i += n
    pools["spare"] = ids[i:]
    extra = config.SELECTION_EXTRA
    pools["selection"] += pools["spare"][:extra]
    pools["spare"] = pools["spare"][extra:]
    all_ids = [x for p in pools.values() for x in p]
    assert len(all_ids) == len(set(all_ids)) == len(ids), "pools must be disjoint and cover the subset"
    config.DATA_DIR.mkdir(exist_ok=True)
    POOLS_FILE.write_text(json.dumps(pools, indent=1))
    with open(INSTANCES_FILE, "w") as f:
        for r in keep:
            f.write(json.dumps(dict(r)) + "\n")
    print({k: len(v) for k, v in pools.items()})


def load_pools():
    return json.loads(POOLS_FILE.read_text())


def load_instances():
    with open(INSTANCES_FILE) as f:
        return {r["instance_id"]: r for r in map(json.loads, f)}


if __name__ == "__main__":
    build()
