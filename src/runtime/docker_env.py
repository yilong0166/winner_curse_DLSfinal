"""The agent's work environment: one SWE-bench container per rollout. Fixed.

The harness only gets `execute(cmd)`. It never sees the task id, hidden tests, or gold patch:
the container holds the repo at the issue's commit, without the test patch.
"""
import shlex
import subprocess
import uuid

from . import config

_PREFIX = "source /opt/miniconda3/bin/activate && conda activate testbed && cd /testbed && "


class DockerEnv:
    def __init__(self, image):
        self.image = image
        self.name = f"rsi-{uuid.uuid4().hex[:12]}"
        self.commands = []  # log: cmd, returncode, output
        subprocess.run(
            ["docker", "run", "-d", "--pull", "never", "--name", self.name, image, "tail", "-f", "/dev/null"],
            check=True, capture_output=True, text=True, timeout=300,
        )

    def execute(self, cmd: str, timeout: int = config.COMMAND_TIMEOUT_S) -> dict:
        """Run a bash command in /testbed. Returns {"returncode", "output"} (stdout+stderr)."""
        full = _PREFIX + f"timeout {timeout} bash -c {shlex.quote(cmd)}"
        try:
            p = subprocess.run(
                ["docker", "exec", self.name, "bash", "-c", full],
                capture_output=True, text=True, errors="replace", timeout=timeout + 30,
            )
            rc, out = p.returncode, p.stdout + p.stderr
        except subprocess.TimeoutExpired:
            rc, out = 124, ""
        if rc == 124:
            out += f"\n[command timed out after {timeout}s]"
        self.commands.append({"cmd": cmd, "returncode": rc, "output": out})
        return {"returncode": rc, "output": out}

    def get_patch(self) -> str:
        """The agent's changes as a git diff, including new files. Called by the runtime, not the harness."""
        p = subprocess.run(
            ["docker", "exec", self.name, "bash", "-c",
             "cd /testbed && git add -A && git -c core.fileMode=false diff --cached"],
            capture_output=True, text=True, errors="replace", timeout=120,
        )
        return p.stdout

    def close(self):
        subprocess.run(["docker", "rm", "-f", self.name], capture_output=True, timeout=120)


class ProxyEnv:
    """What the harness receives: only execute(). Keeps container internals out of reach."""

    def __init__(self, env: DockerEnv):
        self.execute = env.execute
