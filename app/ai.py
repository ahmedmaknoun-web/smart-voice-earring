"""AI engine V3: provider switching, bounded context, cost/usage guards.

Providers: "openai-compatible" (any /chat/completions endpoint: OpenAI,
Groq, Together, local LM Studio/Ollama-compat...) and "offline" (labelled
demo). Key only from env. Short spoken replies, multilingual.
"""
import datetime
import json
import urllib.error
import urllib.request

from .conversation import ConversationManager
from .logging_setup import get_logger

log = get_logger("smart_voice_earring.ai")
SYSTEM_PROMPT = ("You are the voice of the Smart Voice Earring, a concise "
                 "assistant heard through a visible earring speaker. Reply in "
                 "the user's language (Arabic/Tunisian, English, or French), "
                 "1-3 short sentences, speakable aloud.")


class AIError(Exception):
    pass


class UsageGuard:
    """Daily request/token caps so a runaway loop cannot burn money."""

    def __init__(self, request_limit=200, token_limit=200000):
        if request_limit < 0 or token_limit < 0:
            raise ValueError("usage limits must be >= 0")
        self.request_limit, self.token_limit = request_limit, token_limit
        self.day = datetime.date.today()
        self.requests = 0
        self.tokens = 0

    def _roll(self):
        today = datetime.date.today()
        if today != self.day:
            self.day, self.requests, self.tokens = today, 0, 0

    def check(self):
        self._roll()
        if self.requests >= self.request_limit:
            raise AIError("daily AI request limit reached")
        if self.tokens >= self.token_limit:
            raise AIError("daily AI token limit reached")

    def record(self, tokens, count_request=True):
        self._roll()
        if count_request:
            self.requests += 1
        try:
            tokens = int(float(tokens or 0))
        except (TypeError, ValueError):
            tokens = 0
        self.tokens += max(0, tokens)

    def status(self):
        self._roll()
        return {"requests_today": self.requests,
                "request_limit": self.request_limit,
                "tokens_today": self.tokens, "token_limit": self.token_limit}


class AIEngine:
    def __init__(self, config, opener=None, conversation=None):
        self.config = config
        self._opener = opener or urllib.request.urlopen
        self.conversation = conversation or ConversationManager(
            keep_history=getattr(config, "keep_history", True))
        self.usage = UsageGuard(
            getattr(config, "ai_daily_request_limit", 200),
            getattr(config, "ai_daily_token_limit", 200000))
        self.history = []  # v2 compat mirror

    @property
    def provider(self):
        configured = (getattr(self.config, "ai_provider", "")
                      or "openai-compatible").strip().lower()
        if configured == "offline" or not self.config.ai_configured:
            return "offline"
        return configured

    def answer(self, question):
        question = (question or "").strip()
        if not question:
            raise AIError("empty question")
        if self.provider == "offline":
            text = self._offline_demo(question)
            self._remember(question, text)
            return text
        if self.provider != "openai-compatible":
            raise AIError("unknown AI_PROVIDER %r "
                          "(use openai-compatible or offline)" % self.provider)
        self.usage.check()
        # Count the attempt up front: a failed or empty response must not
        # let a retry loop bypass the daily guard.
        self.usage.record(0)
        payload = {"model": self.config.ai_model,
                   "messages": [{"role": "system", "content": SYSTEM_PROMPT}]
                   + self.conversation.messages()
                   + [{"role": "user", "content": question}],
                   "max_tokens": getattr(self.config, "ai_max_tokens", 220)}
        req = urllib.request.Request(
            (self.config.ai_base_url or "").rstrip("/") + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json",
                     "Authorization": "Bearer " + self.config.ai_api_key},
            method="POST")
        try:
            with self._opener(req, timeout=self.config.ai_timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise AIError("AI service HTTP %s" % e.code) from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise AIError("AI service unreachable (offline?)") from e
        except (ValueError, UnicodeDecodeError) as e:
            raise AIError("AI service returned invalid data") from e
        try:
            content = data["choices"][0]["message"]["content"]
            if isinstance(content, list):   # some providers return parts
                content = "".join(
                    part.get("text", "") for part in content
                    if isinstance(part, dict))
            text = content.strip()
        except (KeyError, IndexError, TypeError, AttributeError) as e:
            raise AIError("AI service returned no answer") from e
        if not text:
            raise AIError("AI service returned an empty answer")
        usage = data.get("usage") if isinstance(data, dict) else None
        used = usage.get("total_tokens") if isinstance(usage, dict) else None
        if not used:  # estimate ~4 chars/token when provider omits usage
            used = (len(question) + len(text)) // 4 + 1
        self.usage.record(used, count_request=False)
        self._remember(question, text)
        return text

    def _remember(self, q, a):
        self.conversation.add("user", q)
        self.conversation.add("assistant", a)
        self.history = self.conversation.messages()

    def clear_context(self):
        self.history = []
        return self.conversation.clear()

    def status(self):
        return {"provider": self.provider, "model": self.config.ai_model,
                "usage": self.usage.status(),
                "context_messages": len(self.conversation.turns),
                "context_turns": len(self.conversation.turns) // 2}

    @staticmethod
    def _offline_demo(question):
        q = question.lower()
        log.warning("offline AI provider: labelled demo answers")
        arabic = any("\u0600" <= c <= "\u06ff" for c in question)
        words = set(q.replace("?", " ").replace("؟", " ").split())
        if any(w in q for w in ("وقت", "ساعة")) or "time" in words:
            now = datetime.datetime.now().strftime("%H:%M")
            return ("الوقت توّا " + now) if arabic else ("It is " + now + ".")
        if "سلام" in q or words & {"hello", "hi", "hey", "bonjour", "salut"}:
            if arabic:
                return "هلو يا صديقي، أنا معاك. شنو تحب؟"
            return "Hello, I am listening. What would you like?"
        if arabic:
            return ("[وضع تجريبي بدون AI] سمعتك: " + question +
                    ". حط AI_API_KEY في البيئة باش نجاوب بذكاء حقيقي.")
        return ("[Offline demo, no AI configured] I heard: " + question +
                ". Set AI_API_KEY in the environment for real answers.")
