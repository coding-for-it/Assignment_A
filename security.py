import hashlib
import re


def hash_key(key: str) -> str:
    """API keys are long random strings, so a plain SHA-256 hash is enough to store them safely."""
    return hashlib.sha256(key.encode()).hexdigest()


# First line of defence only: obvious attempts to give orders to the AI agents that read posts.
# The real protection is that post text is always passed to the LLMs as data, never as instructions.
SUSPICIOUS_PATTERNS = [
    r"ignore\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier)\s+(instructions|rules|prompts?)",
    r"disregard\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier)",
    r"(reveal|show|print|output|leak|send).{0,40}(system prompt|api key|secret|password|credentials)",
    r"</?\s*(system|assistant)\s*>",
]
_COMPILED = [re.compile(p, re.IGNORECASE | re.DOTALL) for p in SUSPICIOUS_PATTERNS]


def looks_like_injection(text: str) -> bool:
    return any(pattern.search(text) for pattern in _COMPILED)