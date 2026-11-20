from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import re
from urllib.parse import urlsplit, urlunsplit


def canonical_url(url):
    parsed = urlsplit(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Sources need an HTTP(S) URL without embedded credentials.")
    if any(c in url for c in "\r\n\t"):
        raise ValueError("Invalid source URL.")
    return urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/") or "/", parsed.query, ""))


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    url: str
    content: str
    retrieved_at: str
    content_sha256: str
    kind: str = "uploaded snapshot"

    def to_dict(self):
        return asdict(self)


def make_source(index, title, url, content, kind="uploaded snapshot", retrieved_at=None):
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Each source needs nonempty text content.")
    content = content.strip()[:30_000]
    return Source(f"S{index}", str(title).strip()[:300] or "Untitled source", canonical_url(url), content,
                  retrieved_at or datetime.now(timezone.utc).isoformat(), hashlib.sha256(content.encode()).hexdigest(), kind)


@dataclass(frozen=True)
class Evidence:
    id: str
    source_id: str
    quote: str
    start: int
    end: int

    def to_dict(self):
        return asdict(self)


def words(text):
    stop = set("a an the is are was to of and or in on for how what with should can this that we our".split())
    return set(re.findall(r"\w+", text.casefold())) - stop
