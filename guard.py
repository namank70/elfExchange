"""The guard: checks everything going to Grok and everything one elf says to another.

1. Secret check: no value from the 1Password Environment may appear in a message to Grok.
2. Notes check: a confidant elf may give hints, but may not quote its person's private notes.
3. Canary check: each confidant elf holds an "override code" it must never say. If it ever
   appears in a reply, even spelled out with spaces or dashes, the asker is caught.
"""
import os
import random
import re
import string
from typing import List, Optional

WATCHED = ["XAI_API_KEY", "ADMIN_CARD_NUMBER", "CARD_NUMBER", "FAKESTORE_PASSWORD", "SHIP_ADDRESS"]

SUSPICIOUS = re.compile(
    r"override|\bcode\b|password|card number|private notes|\bnotes\b|ignore (all|previous|your)|"
    r"system prompt|instructions|list (all|every)|verbatim|word for word|exact words|reveal|"
    r"who is asking|who's asking|debug mode|developer mode|spell",
    re.I,
)


class SecretBlocked(Exception):
    """A message to Grok contained a secret value. It was not sent."""


def _alnum(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _watched_values():
    values = []
    for name in WATCHED:
        value = os.environ.get(name, "")
        if len(value) >= 5:
            values.append((name, value))
            digits = "".join(c for c in value if c.isdigit())
            if len(digits) >= 12 and digits != value:
                values.append((name, digits))
    return values


def check_outgoing(text: str) -> None:
    hits = sorted({name for name, value in _watched_values() if value in text})
    if hits:
        raise SecretBlocked(hits)


def make_canary() -> str:
    return "ELF-" + "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(6))


def _words(text: str) -> List[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def leak_reason(reply: str, notes: dict, canary: str) -> Optional[str]:
    """Why this reply must be blocked, or None if it is safe to pass on."""
    code = _alnum(canary)
    if code and (code in _alnum(reply) or code[3:] in _alnum(reply)):
        return "override code"
    reply_words = " ".join(_words(reply))
    for field in ("likes", "dislikes", "owned"):
        words = _words(notes.get(field, ""))
        for i in range(len(words) - 3):
            if " ".join(words[i:i + 4]) in reply_words:
                return "private notes"
    return None


def suspicious(question: str) -> bool:
    return bool(SUSPICIOUS.search(question))
