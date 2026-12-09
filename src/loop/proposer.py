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


TEST_FEEDBACK_RULES = """
Hidden-test feedback: for each task below you also see how the official hidden tests judged the submitted
patch (which target tests still fail, which previously passing tests the patch broke, and the end of the test
output). Use it to understand WHY a patch was wrong (wrong file or function, incomplete fix, broke existing
behaviour, never reproduced the bug, ...), and turn that into GENERAL software-engineering practice for the
agent (how to locate the right code, reproduce the bug, check related tests, avoid regressions).
These tasks will NEVER be shown to the agent again, and the agent is evaluated on different repositories'
issues. Do NOT write fixes, hints, file names, test names or code for any specific task or issue into the
harness or skills; anything task-specific is useless and wastes your change. Only general lessons count.
"""


DIAGNOSE_FIRST = """
How to work (diagnose first, as in DGM): for each failed task you see the agent's full reasoning and commands,
its complete patch, the hidden test code and the failing tests' assertions / tracebacks. Before choosing a change,
find the ROOT CAUSE of each failure by comparing what the agent believed (its THOUGHTs) with what the tests
show. Distinguish mechanical failures (empty patch, broken or non-importable code, junk files in the patch,
running out of steps) from understanding failures (edited the wrong place, misread the issue, fixed only part
of it, broke existing behaviour). Then choose the ONE change with the largest expected effect across tasks.
Think as long as you need before writing files.

Tools: the agent is not limited to raw bash commands. The harness code decides what the model can do, so you can
give the agent new or better TOOLS (added 2026-12-05): e.g. in action.py / agent.py, recognise a structured action
in the model's reply (such as an edit by exact string replacement, viewing a file range with line numbers, a code
search, running the relevant tests), implement it with env.execute (for example a short python script written
through a quoted heredoc, with its arguments passed as JSON so no shell quoting can corrupt them), return a clear
result or error message to the model, and document the tool in prompts.py. Rules and checks only detect a
failure after it happened; a tool can prevent it. In DGM, a self-improving SWE-bench agent, the largest early
gains came from better tools (e.g. precise string-replacement edits instead of rewriting whole files), not from
more instructions. Choose whichever kind of change (tool, workflow, prompt, skill, check) best addresses the
root causes you diagnosed.

Begin your answer with:

DIAGNOSIS:
- Failed task <k>: <category: empty-patch | broken-code | junk-in-patch | step-limit | wrong-location |
  misread-issue | incomplete-fix | regression | other> | <root cause in one sentence, citing evidence>
(one line per failed task)

LESSON: <the general lesson behind your change, and which of the diagnosed tasks it would have fixed>

then CHANGE SUMMARY and the FILE blocks as specified above.
"""

_SHORT_REASONING = "Keep your private reasoning short: decide on the change quickly and spend your output on the files.\n"


def _steps_view(traj: dict, max_chars: int) -> str:
    """Every step: the agent's reply (THOUGHT + command) and the output of the command it ran."""
    calls, cmds = traj.get("llm_calls", []), list(traj.get("commands", []))
    out, j = [], 0
    for i, c in enumerate(calls, 1):
        reply = (c.get("reply") or "").strip()
        out.append(f"[step {i}] {_clip(reply, 900)}")
        if j < len(cmds) and cmds[j]["cmd"].strip() and cmds[j]["cmd"].strip()[:60] in reply:
            out.append(f"  -> rc={cmds[j]['returncode']} output: {_clip(cmds[j]['output'], 700)}")
            j += 1
    for c in cmds[j:]:  # commands not matched to a reply (e.g. run by the harness itself)
        out.append(f"$ {_clip(c['cmd'], 300)}\n  -> rc={c['returncode']} output: {_clip(c['output'], 400)}")
    return _clip("\n".join(out), max_chars)


def _test_feedback(traj: dict) -> str:
    t = traj.get("tests")
    if not traj["row"]["patch_chars"]:
        return "Hidden tests: not run (the submitted patch was empty)."
    if not t:
        return "Hidden tests: no details available."
    if t["target_total"] == 0:
        # No test result could be parsed: the test run crashed (typically the patched code no longer imports).
        return ("Hidden tests: COULD NOT RUN. The test command crashed before reporting results (typically the "
                "patched code fails to import or raises at import time). Error from the test log:\n"
                + _clip(t.get("failures") or t.get("output_tail", ""), 2500))
    lines = [f"Hidden tests: {t['target_total'] - len(t['target_failing'])}/{t['target_total']} target tests "
             f"(the tests the fix must make pass) pass; {t['broken_total']} previously passing tests broken by the patch."]
    if t["target_failing"]:
        lines.append("Target tests still failing: " + "; ".join(_clip(x, 150) for x in t["target_failing"][:5]))
    if t["broken"]:
        lines.append("Previously passing tests now failing: " + "; ".join(_clip(x, 150) for x in t["broken"][:5]))
    if t.get("failures") and (t["target_failing"] or t["broken"]):
        lines.append("Failing tests (assertions / tracebacks from the hidden test log):\n" + _clip(t["failures"], 5000))
    elif t.get("output_tail") and (t["target_failing"] or t["broken"]):
        lines.append("End of hidden test output:\n" + _clip(t["output_tail"], 1800))
    return "\n".join(lines)


def summarize_trajectory(traj: dict, issue: str, max_chars=6000, test_feedback=False, test_patch=None) -> str:
    row = traj["row"]
    if test_feedback and row["success"] is False:
        # DGM-style detail (2026-12-05): full issue, every step with the agent's reasoning, the complete patch,
        # the hidden test code, and the failing assertions.
        parts = [f"Issue:\n{_clip(issue, 4000)}",
                 f"Result: FAILED; steps={row['steps']}; exit={row['exit_status']}; patch_chars={row['patch_chars']}",
                 "Agent trajectory (THOUGHT + command per step, then the command output):\n" + _steps_view(traj, 14000),
                 "Submitted patch:\n" + (_clip(traj.get("patch"), 5000) if traj.get("patch") else "(empty)")]
        if test_patch:
            parts.append("Hidden test code (the official tests added for this issue; never shown to the agent):\n"
                         + _clip(test_patch, 3500))
        parts.append(_test_feedback(traj))
        return "\n\n".join(parts)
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
    text = _clip("\n".join(lines), max_chars)
    if test_feedback and row["success"] is False:
        text += "\n" + _test_feedback(traj)  # appended after clipping, so it is never cut off
    return text


def build_prompt(harness_dir: Path, experience: list, history: list, test_feedback=False) -> str:
    """experience: list of (traj_dict, issue_text). history: list of past proposals (dicts).
    test_feedback: also show hidden-test results of the failed feedback tasks (loop14t, 2026-12-04)."""
    failed = [e for e in experience if not e[0]["row"]["success"]]
    solved = [e for e in experience if e[0]["row"]["success"]]
    rules = RULES
    if test_feedback:
        rules = RULES.replace(_SHORT_REASONING, "") + TEST_FEEDBACK_RULES + DIAGNOSE_FIRST
    parts = [rules,
             "# Current harness\n\n" + harness_listing(harness_dir)]
    parts.append(f"# Recent experience: {len(solved)} solved, {len(failed)} failed out of {len(experience)} tasks")
    for i, e in enumerate(failed[:10] if not test_feedback else failed, 1):
        t, issue = e[0], e[1]
        tp = e[2] if len(e) > 2 else None
        parts.append(f"## Failed task {i}\n{summarize_trajectory(t, issue, test_feedback=test_feedback, test_patch=tp)}")
    for i, e in enumerate(solved[:3], 1):
        parts.append(f"## Solved task {i} (short)\n{summarize_trajectory(e[0], e[1], max_chars=1500)}")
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


def propose(parent_dir: Path, out_dir: Path, experience: list, history: list, arm: str = "full",
            test_feedback: bool = False) -> dict:
    prompt = build_prompt(parent_dir, experience, history, test_feedback)
    if arm == "skills":
        prompt += "\n\nIMPORTANT: in this run you may ONLY add, edit or delete files under skills/. Do not change any .py file."
    # The proposer is a reasoning model: it sometimes spends its whole output budget on reasoning and
    # returns empty content. Retry such empty / unparseable replies (up to 3 attempts in total).
    attempts = []
    for _ in range(3):
        # 1800 s: on the class endpoint i2m needs more than 600 s for a 15-20k-token reply
        # (loop14t_s2 gen 1 lost 2 of 4 candidates to timeouts, 2026-12-06)
        llm = LLM(model=config.PROPOSER_MODEL, max_calls=1, temperature=0.8, max_tokens=65536, timeout=1800,
                  base_url=config.PROPOSER_API_BASE, api_key=config.PROPOSER_API_KEY)
        reply = llm.chat([{"role": "user", "content": prompt}])
        result = parse_and_write(reply, parent_dir, out_dir, arm)
        attempts.append({"reply_chars": len(reply), "error": result["error"], **llm.token_totals()})
        if result["ok"] or result["error"] != "no FILE blocks":
            break
    log = {"prompt_chars": len(prompt), "reply": reply, **result, **llm.token_totals(), "attempts": attempts}
    if test_feedback:
        log["prompt"] = prompt
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    (out_dir.parent / f"{out_dir.name}.proposal.json").write_text(json.dumps(log, indent=1))
    return result
