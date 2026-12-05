import re
from functools import lru_cache


@lru_cache(maxsize=None)
def _pattern(phrases):
    return re.compile("|".join(r"\b" + re.escape(p.lower()) + r"\b" for p in phrases))


def contains_any(text, phrases):
    if not phrases:
        return False
    t = text.lower().replace("\u2019", "'")
    return _pattern(tuple(phrases)).search(t) is not None