"""Fixed experiment settings. Harnesses cannot change these.

Values marked TBD are set by the pilot (see docs/experiment_design.md §11).
"""
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
LOG_DIR = REPO_ROOT / "logs"


def _load_dotenv():
    env = REPO_ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


_load_dotenv()

API_BASE = os.environ.get("CLASS_API_BASE", "http://209.182.219.81:4010/v1")
API_KEY = os.environ.get("CLASS_API_KEY", "")

EXECUTOR_MODEL = os.environ.get("EXECUTOR_MODEL", "qwen3-14b")  # 2026-12-01: switched from qwen3.8-27b (too close to ceiling)
PROPOSER_MODEL = "qwen3.8-27b"
TEMPERATURE = float(os.environ.get("TEMPERATURE", "1.0"))  # fixed after pilot (2026-12-01)
MAX_TOKENS_PER_CALL = 8192

MAX_STEPS = int(os.environ.get("MAX_STEPS", "30"))  # hard cap on LLM calls per rollout; fixed after pilot (2026-12-01)
COMMAND_TIMEOUT_S = 120  # per bash command
ROLLOUT_TIMEOUT_S = 40 * 60  # wall-clock cap per rollout
EVAL_TIMEOUT_S = 1800  # per evaluation (hidden tests)

DATASET = "SWE-bench/SWE-bench_Verified"
DIFFICULTIES = ("<15 min fix", "15 min - 1 hour")
POOL_SEED = 35200
POOL_SIZES = {"selection": 16, "feedback": 100, "heldout": 100}  # the rest is "spare"
# 2026-12-01: selection grown to 32 by moving the first 16 spare tasks into it (feedback and held-out unchanged).
SELECTION_EXTRA = 16
