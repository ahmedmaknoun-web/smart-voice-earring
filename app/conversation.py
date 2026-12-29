"""Conversation manager: bounded context, privacy clear/export (V3)."""
import time


class ConversationManager:
    def __init__(self, max_turns=8, keep_history=True):
        self.max_turns = max_turns
        self.keep_history = keep_history
        self.turns = []          # {role, content, ts}

    def add(self, role, content):
        if not self.keep_history:
            return
        self.turns.append({"role": role, "content": content, "ts": time.time()})
        self.turns = self.turns[-self.max_turns * 2:]

    def messages(self):
        return [{"role": t["role"], "content": t["content"]} for t in self.turns]

    def clear(self):
        n = len(self.turns)
        self.turns = []
        return n

    def export(self):
        return list(self.turns)
