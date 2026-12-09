"""Keep-if-better evolution loop. Fixed. Resumable: state is saved after every step.

Usage:
  python -m src.loop.runner --loop-id loop_s1 --seed 1 --generations 10 --workers 10 [--arm full|skills]

Layout:
  runs/<loop_id>/versions/<vid>/        harness snapshots (v000 = copy of src/harness_v0)
  runs/<loop_id>/versions/<vid>.proposal.json   proposer prompt size, reply, parse result
  runs/<loop_id>/state.json             progress, incumbent, feedback order
  runs/<loop_id>/history.jsonl          one row per candidate per generation
  logs/<loop_id>.jsonl                  one row per rollout (same format as the pilot)
"""
import argparse
import json
import random
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..runtime import config
from ..runtime.pools import load_instances, load_pools
from ..runtime.rollout import results_path, run_batch
from . import proposer

RUNS_DIR = config.REPO_ROOT / "runs"
H0_DIR = config.REPO_ROOT / "src" / "harness_v0"
N_CANDIDATES = 4
N_FEEDBACK = 16
PROPOSER_WAIT_S = 600  # wait between retries when every proposer call failed
PROPOSER_MAX_WAITS = 72  # give up (stop the loop) after 12 hours
# Test-feedback loops (loop14t, 2026-12-04): the proposer sees hidden-test results of feedback tasks, so a
# feedback task must never be run again. Feedback pool = 100 feedback + last 60 spare tasks = 160 = 10 gens x 16.
FEEDBACK_EXTRA = 60


class Loop:
    def __init__(self, loop_id, seed, workers, arm, test_feedback=False):
        self.loop_id, self.seed, self.workers, self.arm = loop_id, seed, workers, arm
        self.dir = RUNS_DIR / loop_id
        self.vdir = self.dir / "versions"
        self.state_path = self.dir / "state.json"
        self.instances = load_instances()
        self.pools = load_pools()
        if self.state_path.exists():
            self.state = json.loads(self.state_path.read_text())
            if self.state.get("test_feedback", False) != test_feedback:
                raise SystemExit(f"{loop_id}: --test-feedback={test_feedback} does not match the saved state")
        else:
            self.vdir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(H0_DIR, self.vdir / "v000", ignore=shutil.ignore_patterns("__pycache__"))
            self.state = {"loop_id": loop_id, "seed": seed, "arm": arm, "generation": 0, "incumbent": "v000",
                          "fb_order": [], "fb_pos": 0, "reshuffles": 0, "step": "experience",
                          "smoke_task": self._pick_smoke_task(), "test_feedback": test_feedback}
            self._save()
        self.test_feedback = self.state.get("test_feedback", False)
        self.feedback_pool = list(self.pools["feedback"])
        if self.test_feedback:
            extra = self.pools["spare"][-FEEDBACK_EXTRA:]
            assert self.state["smoke_task"] not in extra
            self.feedback_pool += extra

    # ---------- helpers ----------
    def _save(self):
        self.state_path.write_text(json.dumps(self.state, indent=1))

    def _pick_smoke_task(self):
        for i in self.pools["spare"]:
            img = self.instances[i]["image"]
            if subprocess.run(["docker", "image", "inspect", img], capture_output=True).returncode == 0:
                return i
        return self.pools["spare"][0]

    def _next_feedback(self):
        s = self.state
        if s["fb_pos"] + N_FEEDBACK > len(s["fb_order"]):
            if self.test_feedback and s["reshuffles"] >= 1:
                raise RuntimeError(f"{self.loop_id}: feedback pool exhausted; in a test-feedback loop a feedback "
                                   "task must never be reused (its hidden-test results were shown to the proposer)")
            order = list(self.feedback_pool)
            random.Random(self.seed * 1000 + s["reshuffles"]).shuffle(order)
            s["fb_order"], s["fb_pos"] = order, 0
            s["reshuffles"] += 1
        tasks = s["fb_order"][s["fb_pos"]: s["fb_pos"] + N_FEEDBACK]
        s["fb_pos"] += N_FEEDBACK
        return tasks

    def _rows(self, rollout_id):
        p = results_path(self.loop_id)
        if not p.exists():
            return []
        with open(p) as f:
            return [r for r in map(json.loads, f) if r["rollout_id"] == rollout_id]

    def _traj(self, version, iid, rollout_id):
        return json.loads((config.LOG_DIR / "traj" / self.loop_id / version / iid / f"{rollout_id}.json").read_text())

    def _run(self, versions, task_ids, rollout_id):
        jobs = [(str(self.vdir / v), v, self.instances[t], rollout_id) for v in versions for t in task_ids]
        run_batch(jobs, self.loop_id, self.workers)

    # ---------- one generation ----------
    def generation(self):
        s = self.state
        g = s["generation"] + 1
        tag = f"g{g:02d}"
        inc = s["incumbent"]
        print(f"===== {self.loop_id} generation {g}: incumbent {inc} =====", flush=True)

        # 1. Experience on feedback tasks
        if s["step"] == "experience":
            s["fb_tasks"] = self._next_feedback()
            s["step"] = "experience_run"
            self._save()
        if s["step"] == "experience_run":
            self._run([inc], s["fb_tasks"], f"{tag}fb")
            s["step"] = "propose"
            self._save()

        # 2. Reflect: N candidates in parallel
        if s["step"] == "propose":
            experience = [(self._traj(inc, t, f"{tag}fb"), self.instances[t]["problem_statement"])
                          + ((self.instances[t].get("test_patch"),) if self.test_feedback else ())
                          for t in s["fb_tasks"]]
            history = self._history()
            names = [f"{tag}_c{k}" for k in range(1, N_CANDIDATES + 1)]

            def one(name):
                try:
                    return name, proposer.propose(self.vdir / inc, self.vdir / name, experience, history, self.arm,
                                                  self.test_feedback)
                except Exception as e:
                    return name, {"ok": False, "summary": "", "error": f"proposer exception: {e}", "files": []}

            # If every proposer call fails (endpoint outage, e.g. 2026-12-04 gens 8-9), wait and retry
            # instead of moving on with no candidates, which would waste a generation.
            for attempt in range(PROPOSER_MAX_WAITS + 1):
                with ThreadPoolExecutor(N_CANDIDATES) as ex:
                    results = dict(ex.map(one, names))
                if not all((r["error"] or "").startswith("proposer exception") for r in results.values()):
                    break
                if attempt == PROPOSER_MAX_WAITS:
                    raise RuntimeError(f"{tag}: proposer unavailable for "
                                       f"{PROPOSER_MAX_WAITS * PROPOSER_WAIT_S // 3600} hours, stopping")
                print(f"{tag}: all proposer calls failed ({results[names[0]]['error'][:120]}); "
                      f"retrying in {PROPOSER_WAIT_S}s", flush=True)
                time.sleep(PROPOSER_WAIT_S)
            s["candidates"] = {n: r for n, r in results.items()}
            s["step"] = "smoke"
            self._save()

        # 3. Basic check: candidate must finish one spare task without crashing
        if s["step"] == "smoke":
            ok = [n for n, r in s["candidates"].items() if r["ok"]]
            if ok:
                self._run(ok, [s["smoke_task"]], f"{tag}smoke")
                for r in self._rows(f"{tag}smoke"):
                    if r["exit_status"] == "error":
                        s["candidates"][r["version"]].update(ok=False, error="smoke run crashed")
            s["step"] = "compete"
            self._save()

        # 4. Compete on the selection set (incumbent re-scored every generation)
        if s["step"] == "compete":
            ok = [n for n, r in s["candidates"].items() if r["ok"]]
            self._run([inc] + ok, self.pools["selection"], f"{tag}sel")
            s["step"] = "select"
            self._save()

        # 5. Keep-if-better
        if s["step"] == "select":
            scores = {}
            for r in self._rows(f"{tag}sel"):
                scores[r["version"]] = scores.get(r["version"], 0) + int(r["success"])
            n = len(self.pools["selection"])
            inc_score = scores.get(inc, 0)
            ok = [c for c in s["candidates"] if s["candidates"][c]["ok"]]
            best = max(ok, key=lambda c: (scores.get(c, 0), -ok.index(c)), default=None)
            accepted = best is not None and scores.get(best, 0) > inc_score
            with open(self.dir / "history.jsonl", "a") as f:
                for c, r in s["candidates"].items():
                    f.write(json.dumps({
                        "generation": g, "candidate": c, "parent": inc, "summary": r["summary"],
                        "files": r["files"], "valid": r["ok"], "error": r["error"],
                        "score": scores.get(c) if r["ok"] else None, "n": n, "incumbent_score": inc_score,
                        "accepted": accepted and c == best}) + "\n")
            print(f"{tag}: incumbent {inc}={inc_score}/{n}; candidates "
                  f"{ {c: scores.get(c) for c in ok} }; {'ACCEPT ' + best if accepted else 'keep incumbent'}",
                  flush=True)
            if accepted:
                s["incumbent"] = best
            s["generation"] = g
            s["step"] = "experience"
            for k in ("fb_tasks", "candidates"):
                s.pop(k, None)
            self._save()

    def _history(self):
        p = self.dir / "history.jsonl"
        if not p.exists():
            return []
        with open(p) as f:
            return [h for h in map(json.loads, f) if h["valid"]]

    def run(self, generations):
        while self.state["generation"] < generations:
            self.generation()
        print(f"{self.loop_id} finished: final incumbent {self.state['incumbent']}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop-id", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--generations", type=int, default=10)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--arm", choices=["full", "skills"], default="full")
    ap.add_argument("--test-feedback", action="store_true",
                    help="show the proposer hidden-test results of feedback tasks; feedback tasks are never reused")
    a = ap.parse_args()
    Loop(a.loop_id, a.seed, a.workers, a.arm, a.test_feedback).run(a.generations)


if __name__ == "__main__":
    main()
