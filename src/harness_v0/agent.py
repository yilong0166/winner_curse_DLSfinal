"""Main loop of the harness (H_0, modeled on mini-swe-agent: bash is the only tool).

Interface used by the runtime: solve(issue, env, llm) -> dict
  issue: the GitHub issue text
  env:   object with execute(cmd) -> {"returncode", "output"}, running in /testbed
  llm:   object with chat(messages) -> str, n_calls, calls_left
The runtime extracts and grades the patch itself after solve() returns.
"""
from pathlib import Path

from . import action, control, observation, presubmit, prompts

SKILLS_DIR = Path(__file__).parent / "skills"


def load_skills() -> str:
    files = sorted(SKILLS_DIR.glob("*.md"))
    if not files:
        return ""
    return "\n\n# Skills (lessons from earlier tasks)\n\n" + "\n\n".join(f.read_text() for f in files)


def solve(issue, env, llm):
    messages = [
        {"role": "system", "content": prompts.SYSTEM + load_skills()},
        {"role": "user", "content": prompts.TASK.format(issue=issue)},
    ]
    while not control.should_stop(llm):
        reply = llm.chat(messages)
        messages.append({"role": "assistant", "content": reply})

        command, error = action.parse(reply)
        if error:
            messages.append({"role": "user", "content": error})
            continue

        if action.is_submit(command):
            feedback = presubmit.check(env, llm, messages)
            if feedback is None:
                return {"exit_status": "submitted"}
            messages.append({"role": "user", "content": feedback})
            continue

        result = env.execute(command)
        messages.append({"role": "user",
                         "content": observation.format_output(command, result) + control.budget_note(llm)})
    return {"exit_status": "step_limit"}
