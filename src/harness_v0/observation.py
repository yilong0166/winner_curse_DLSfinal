"""How command output is shown to the model."""

MAX_CHARS = 10000
HEAD_CHARS = 5000
TAIL_CHARS = 5000


def format_output(command: str, result: dict) -> str:
    out = result["output"]
    if len(out) > MAX_CHARS:
        omitted = len(out) - HEAD_CHARS - TAIL_CHARS
        out = (out[:HEAD_CHARS] + f"\n\n[... {omitted} characters omitted. "
               "The output was too long; use more specific commands (e.g. grep -n, head, sed -n). ...]\n\n"
               + out[-TAIL_CHARS:])
    return f"<returncode>{result['returncode']}</returncode>\n<output>\n{out}\n</output>"
