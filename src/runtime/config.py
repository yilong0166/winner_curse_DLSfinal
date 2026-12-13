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

# 2026-12-04: the whole class endpoint went down (all models); USE_OPENROUTER=1 in .env switches to OpenRouter
# with the same models (Qwen3-14B executor, Inkling proposer). Unset = class endpoint, as before.
USE_OPENROUTER = os.environ.get("USE_OPENROUTER", "0") == "1"
if USE_OPENROUTER:
    API_BASE = "https://openrouter.ai/api/v1"
    API_KEY = os.environ.get("OPENROUTER_API", "")
    _EXECUTOR_DEFAULT, _PROPOSER_DEFAULT = "qwen/qwen3-14b", "thinkingmachines/inkling"
else:
    API_BASE = os.environ.get("CLASS_API_BASE", "http://class-endpoint-not-set.invalid/v1")  # set CLASS_API_BASE in .env
    API_KEY = os.environ.get("CLASS_API_KEY", "")
    _EXECUTOR_DEFAULT, _PROPOSER_DEFAULT = "qwen3-14b", "i2m"

EXECUTOR_MODEL = os.environ.get("EXECUTOR_MODEL", _EXECUTOR_DEFAULT)  # 2026-12-01: switched from qwen3.8-27b (too close to ceiling)
PROPOSER_MODEL = os.environ.get("PROPOSER_MODEL", _PROPOSER_DEFAULT)  # 2026-12-04: qwen3.8-27b went offline on the class endpoint; switched to i2m (Inkling) from loop14_s1 gen 9 on
PROPOSER_API_BASE, PROPOSER_API_KEY = API_BASE, API_KEY
# 2026-12-07: PROPOSER_VIA_OPENROUTER=1 sends only the proposer to OpenRouter (same Inkling model as loop14t_s1),
# the executor stays where USE_OPENROUTER puts it. The class i2m fell to ~8 tokens/s, too slow for a 15-20k-token
# proposal (loop14t_s2 gen 3 timed out for 8 hours).
PROPOSER_VIA_OPENROUTER = os.environ.get("PROPOSER_VIA_OPENROUTER", "0") == "1"
if PROPOSER_VIA_OPENROUTER and not USE_OPENROUTER:
    PROPOSER_API_BASE = "https://openrouter.ai/api/v1"
    PROPOSER_API_KEY = os.environ.get("OPENROUTER_API", "")
    PROPOSER_MODEL = os.environ.get("PROPOSER_MODEL_OPENROUTER", "thinkingmachines/inkling")
# Suffix of the held-out / G_rerun log names, so results of different providers / executors never mix
# (2026-12-06): heldout14 = class 14b, heldout14or = OpenRouter 14b, heldout_<model> = any other executor.
if EXECUTOR_MODEL in ("qwen3-14b", "qwen/qwen3-14b"):
    RESULT_TAG = "14or" if USE_OPENROUTER else "14"
else:
    RESULT_TAG = "_" + "".join(ch if ch.isalnum() else "-" for ch in EXECUTOR_MODEL) + ("or" if USE_OPENROUTER else "")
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
