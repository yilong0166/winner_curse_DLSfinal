"""Model client for the class endpoint. Fixed: harnesses get an instance but cannot change model or sampling.

Every call is recorded, so the trajectory log does not depend on the harness.
"""
import time

from openai import OpenAI

from . import config


class StepLimitExceeded(Exception):
    pass


class LLM:
    def __init__(self, model=None, max_calls=None, temperature=None, max_tokens=None):
        self._client = OpenAI(base_url=config.API_BASE, api_key=config.API_KEY, timeout=600)
        self._model = model or config.EXECUTOR_MODEL
        self._temperature = config.TEMPERATURE if temperature is None else temperature
        self.max_tokens = max_tokens or config.MAX_TOKENS_PER_CALL
        self.max_calls = max_calls if max_calls is not None else config.MAX_STEPS
        self.calls = []  # list of dicts: messages, reply, tokens, latency
        self.deadline = None  # unix time; set by the runtime to enforce the rollout wall-clock cap

    @property
    def n_calls(self):
        return len(self.calls)

    @property
    def calls_left(self):
        return self.max_calls - self.n_calls

    def chat(self, messages):
        """Send a list of {"role", "content"} messages; return the reply text (reasoning stripped)."""
        if self.n_calls >= self.max_calls:
            raise StepLimitExceeded(f"step limit {self.max_calls} reached")
        if self.deadline and time.time() > self.deadline:
            raise StepLimitExceeded("rollout wall-clock limit reached")
        t0 = time.time()
        last_err = None
        for attempt in range(6):
            try:
                resp = self._client.chat.completions.create(
                    model=self._model,
                    messages=messages,
                    temperature=self._temperature,
                    max_tokens=self.max_tokens,
                )
                break
            except Exception as e:  # network errors, 5xx, rate limits
                msg = str(e).lower()
                if "context length" in msg or "context_length" in msg or "maximum context" in msg:
                    # The conversation no longer fits the model's context window: end the rollout
                    # like a step limit (the patch so far is still graded) instead of crashing it.
                    raise StepLimitExceeded("context length exceeded") from e
                last_err = e
                time.sleep(min(60, 2 ** attempt * 2))
        else:
            raise RuntimeError(f"LLM call failed after retries: {last_err}")
        reply = resp.choices[0].message.content or ""
        usage = resp.usage
        details = getattr(usage, "completion_tokens_details", None)
        self.calls.append({
            "messages": [dict(m) for m in messages],
            "reply": reply,
            "prompt_tokens": usage.prompt_tokens if usage else None,
            "completion_tokens": usage.completion_tokens if usage else None,
            "reasoning_tokens": getattr(details, "reasoning_tokens", None) if details else None,
            "latency_s": round(time.time() - t0, 2),
        })
        return reply

    def token_totals(self):
        return {
            "prompt_tokens": sum(c["prompt_tokens"] or 0 for c in self.calls),
            "completion_tokens": sum(c["completion_tokens"] or 0 for c in self.calls),
        }
