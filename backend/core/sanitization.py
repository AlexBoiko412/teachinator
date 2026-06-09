import html
import re
import uuid

_TAG_RE = re.compile(r"<[^>]*>")
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WS_RE = re.compile(r"\s+")

MAX_TOPIC_LEN = 200

def sanitize_text(value: str, max_len: int = MAX_TOPIC_LEN) -> str:
    if value is None:
        return ""
    text = str(value)

    text = _TAG_RE.sub("", text)
    text = html.unescape(text)
    text = _TAG_RE.sub("", text)
    text = _CTRL_RE.sub("", text)
    text = _WS_RE.sub(" ", text).strip()
    return text[:max_len]

def is_valid_uuid(value: str) -> bool:
    if not value:
        return False
    try:
        uuid.UUID(str(value))
        return True
    except (ValueError, AttributeError, TypeError):
        return False
