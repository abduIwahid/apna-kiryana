"""Inspectable pipeline trace: steps, extracted JSON, risk flags, tokens."""
import time


class Trace:
    def __init__(self):
        self.steps = []
        self.tokens = {"prompt": 0, "completion": 0, "total": 0}
        self.flags = []

    def step(self, name, detail=None):
        self.steps.append({"t": round(time.time(), 3), "step": name, "detail": detail})

    def add_tokens(self, usage):
        if not usage:
            return
        self.tokens["prompt"] += usage.get("prompt_tokens", 0) or 0
        self.tokens["completion"] += usage.get("completion_tokens", 0) or 0
        self.tokens["total"] += usage.get("total_tokens", 0) or 0

    def flag(self, name, detail=None):
        self.flags.append({"flag": name, "detail": detail})

    def to_dict(self):
        return {"steps": self.steps, "tokens": self.tokens, "flags": self.flags}
