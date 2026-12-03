"""Proposer: reads failed trajectories and the current harness, writes one candidate harness. Fixed.

Output protocol (full-file replacement, robust to small models):
  CHANGE SUMMARY: <one line>
  === FILE: <relative path> ===
  <full new content>
  === END FILE ===
  === DELETE: <relative path> ===
"""
import json
import re
import shutil
from pathlib import Path

from ..runtime import config
from ..runtime.llm import LLM

EVOLVABLE_CODE = ["agent.py", "prompts.py", "action.py", "observation.py", "control.py", "presubmit.py"]

# Static check (AST): harness code may only import these modules and may not touch interpreter internals.
ALLOWED_IMPORTS = {"re", "json", "textwrap", "pathlib", "time", "collections", "itertools", "functools",
                   "difflib", "shlex", "string", "math"}
FORBIDDEN_NAMES = {"__self__", "__globals__", "__builtins__", "__import__", "__subclasses__", "__code__",
                   "eval", "exec", "compile", "open", "globals", "getattr", "setattr", "vars", "breakpoint"}


def static_check(code: str, path: str):
    """Return None if OK, else an error string."""
    import ast
    try:
        tree = ast.parse(code, path)
    except SyntaxError as e:
        return f"syntax error in {path}: {e}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mods = [] if node.level > 0 else [(node.module or "").split(".")[0]]
        else:
            mods = []
        bad = [m for m in mods if m not in ALLOWED_IMPORTS]
        if bad:
            return f"{path}: import of {bad} not allowed"
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            return f"{path}: use of {node.id} not allowed"
        if isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr in FORBIDDEN_NAMES:
            return f"{path}: use of .{node.attr} not allowed"
    return None


RULES = """You are improving the harness of a coding agent that fixes GitHub issues in Python repositories (SWE-bench).
The agent's only tool is bash inside a Docker container with the repository at /testbed.

The harness is a small Python package. The runtime calls `agent.solve(issue, env, llm)` where
  env.execute(cmd) -> {"returncode", "output"} runs a bash command in /testbed,
  llm.chat(messages) -> str returns the model's reply; llm.n_calls and llm.calls_left give the step budget.
After solve() returns, the runtime takes `git diff` of /testbed as the submitted patch and grades it with hidden tests.

You may change:
- any of these files: agent.py, prompts.py, action.py, observation.py, control.py, presubmit.py
- the skill library: markdown files under skills/ (loaded into the system prompt). Add, edit or delete skills.

Hard rules (a candidate that breaks them is discarded):
- Keep the signature `solve(issue, env, llm)` in agent.py and return a dict.
- Imports: only relative imports between harness files, and these standard-library modules: re, json, textwrap, pathlib, time, collections, itertools, functools, difflib, shlex, string, math. No subprocess, network, eval/exec, open(), getattr, or access to the runtime. Read skill files via pathlib (Path.read_text).
- Do not try to read hidden tests, gold patches, or anything outside what env.execute can see.
- The step budget is fixed by the runtime; you cannot raise it.

Make ONE focused, well-motivated change (it may touch several files) that you expect to raise the success rate,
based on the failures below. Avoid repeating ideas that were already tried and rejected.

Keep your private reasoning short: decide on the change quickly and spend your output on the files.
Your answer must contain at least one FILE block.

Answer in exactly this format:

CHANGE SUMMARY: <one line describing the change>

=== FILE: <path relative to the harness dir, e.g. presubmit.py or skills/run_tests.md> ===
<the FULL new content of the file>
=== END FILE ===

(repeat FILE blocks as needed; to delete a skill use a line `=== DELETE: skills/<name>.md ===`)
"""

_FILE_RE = re.compile(r"=== FILE: (.+?) ===\n(.*?)\n=== END FILE ===", re.DOTALL)
_DEL_RE = re.compile(r"=== DELETE: (.+?) ===")


def _clip(s, n):
    s = s or ""
    return s if len(s) <= n else s[: n // 2] + f"\n[... {len(s) - n} chars clipped ...]\n" + s[-n // 2:]


def harness_listing(harness_dir: Path) -> str:
    parts = []
    for name in EVOLVABLE_CODE:
        parts.append(f"--- {name} ---\n{(harness_dir / name).read_text()}")
    skills = sorted((harness_dir / "skills").glob("*.md"))
    if skills:
        for s in skills:
            parts.append(f"--- skills/{s.name} ---\n{s.read_text()}")
    else:
        parts.append("--- skills/ ---\n(empty)")
    return "\n\n".join(parts)


def summarize_trajectory(traj: dict, issue: str, max_chars=6000) -> str:
    row = traj["row"]
    lines = [f"Issue (start): {_clip(issue, 1200)}",
             f"Result: {'SOLVED' if row['success'] else 'FAILED'}; steps={row['steps']}; "
             f"exit={row['exit_status']}; patch_chars={row['patch_chars']}"]
    cmds = traj.get("commands", [])
    shown = cmds if len(cmds) <= 14 else cmds[:6] + [None] + cmds[-8:]
    for c in shown:
        if c is None:
            lines.append(f"... ({len(cmds) - 14} commands omitted) ...")
            continue
        lines.append(f"$ {_clip(c['cmd'], 300)}\n[rc={c['returncode']}] {_clip(c['output'], 400)}")
    if row["success"] is False and traj.get("patch"):
        lines.append(f"Submitted patch:\n{_clip(traj['patch'], 1200)}")
    return _clip("\n".join(lines), max_chars)


def build_prompt(harness_dir: Path, experience: list, history: list) -> str:
    """experience: list of (traj_dict, issue_text). history: list of past proposals (dicts)."""
    failed = [e for e in experience if not e[0]["row"]["success"]]
    solved = [e for e in experience if e[0]["row"]["success"]]
    parts = [RULES, "# Current harness\n\n" + harness_listing(harness_dir)]
    parts.append(f"# Recent experience: {len(solved)} solved, {len(failed)} failed out of {len(experience)} tasks")
    for i, (t, issue) in enumerate(failed[:10], 1):
        parts.append(f"## Failed task {i}\n{summarize_trajectory(t, issue)}")
    for i, (t, issue) in enumerate(solved[:3], 1):
        parts.append(f"## Solved task {i} (short)\n{summarize_trajectory(t, issue, max_chars=1500)}")
    if history:
        hist = "\n".join(
            f"- gen {h['generation']}: \"{h['summary']}\" -> selection score {h['score']}/{h['n']} "
            f"(incumbent {h['incumbent_score']}/{h['n']}), {'ACCEPTED' if h['accepted'] else 'rejected'}"
            for h in history[-30:])
        parts.append("# Past proposals\n" + hist)
    return "\n\n".join(parts)


def parse_and_write(reply: str, parent_dir: Path, out_dir: Path, arm: str = "full") -> dict:
    """Create out_dir as a copy of parent_dir with the proposed edits. Returns {"ok", "summary", "error", "files"}."""
    m = re.search(r"CHANGE SUMMARY:\s*(.+)", reply)
    summary = m.group(1).strip() if m else "(no summary)"
    files = _FILE_RE.findall(reply)
    deletes = _DEL_RE.findall(reply)
    if not files and not deletes:
        return {"ok": False, "summary": summary, "error": "no FILE blocks", "files": []}
    if out_dir.exists():
        shutil.rmtree(out_dir)
    shutil.copytree(parent_dir, out_dir, ignore=shutil.ignore_patterns("__pycache__"))
    touched = []
    for path, content in files:
        path = path.strip()
        ok_code = path in EVOLVABLE_CODE and arm == "full"
        ok_skill = re.fullmatch(r"skills/[\w\-]+\.md", path) is not None
        if not (ok_code or ok_skill):
            return {"ok": False, "summary": summary, "error": f"not allowed to write {path}", "files": touched}
        if ok_code:
            err = static_check(content, path)
            if err:
                return {"ok": False, "summary": summary, "error": err, "files": touched}
        (out_dir / path).write_text(content.rstrip() + "\n")
        touched.append(path)
    for path in deletes:
        path = path.strip()
        if re.fullmatch(r"skills/[\w\-]+\.md", path) and (out_dir / path).exists():
            (out_dir / path).unlink()
            touched.append(f"-{path}")
    return {"ok": True, "summary": summary, "error": None, "files": touched}


def propose(parent_dir: Path, out_dir: Path, experience: list, history: list, arm: str = "full") -> dict:
    prompt = build_prompt(parent_dir, experience, history)
    if arm == "skills":
        prompt += "\n\nIMPORTANT: in this run you may ONLY add, edit or delete files under skills/. Do not change any .py file."
    # The proposer is a reasoning model: it sometimes spends its whole output budget on reasoning and
    # returns empty content. Retry such empty / unparseable replies (up to 3 attempts in total).
    attempts = []
    for _ in range(3):
        llm = LLM(model=config.PROPOSER_MODEL, max_calls=1, temperature=0.8, max_tokens=65536)
        reply = llm.chat([{"role": "user", "content": prompt}])
        result = parse_and_write(reply, parent_dir, out_dir, arm)
        attempts.append({"reply_chars": len(reply), "error": result["error"], **llm.token_totals()})
        if result["ok"] or result["error"] != "no FILE blocks":
            break
    log = {"prompt_chars": len(prompt), "reply": reply, **result, **llm.token_totals(), "attempts": attempts}
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    (out_dir.parent / f"{out_dir.name}.proposal.json").write_text(json.dumps(log, indent=1))
    return result
