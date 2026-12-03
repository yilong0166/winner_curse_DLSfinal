"""Control flow: when to stop, and messages about the remaining budget.

The runtime enforces a hard cap on model calls (llm.calls_left); the harness may stop earlier
or warn the model, but cannot raise the cap.
"""


def should_stop(llm) -> bool:
    return llm.calls_left <= 0


def budget_note(llm) -> str:
    """Extra text appended to an observation. H_0 adds nothing."""
    return ""
