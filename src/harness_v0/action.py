"""Turn the model's reply into a bash command, or a format-error message to send back."""
import re

SUBMIT_MARKER = "COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"
_BLOCK = re.compile(r"```bash\s*\n(.*?)\n```", re.DOTALL)


def parse(reply: str):
    """Return (command, None) on success, or (None, error_message_for_the_model)."""
    blocks = _BLOCK.findall(reply)
    if len(blocks) == 1:
        return blocks[0].strip(), None
    return None, (
        f"Format error: your reply must contain exactly ONE ```bash code block, but it contained {len(blocks)}. "
        "Reply again with a THOUGHT and exactly one bash code block."
    )


def is_submit(command: str) -> bool:
    return SUBMIT_MARKER in command
