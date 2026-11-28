"""The one accent-folding rule, shared by every module that compares names."""
from __future__ import annotations

import unicodedata

# Letters that do not decompose into a base letter plus a combining mark.
_FOLD_MAP = str.maketrans({
    "ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "đ": "d", "Đ": "D", "ð": "d", "þ": "th",
    "ı": "i", "İ": "I", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ß": "ss", "ħ": "h"})


def fold(text: str) -> str:
    """Lower-case and accent-free: ``Forlì`` -> ``forli``, ``Lönnroth`` -> ``lonnroth``
    (ł, ø, ß, þ and ı included)."""
    text = unicodedata.normalize("NFKD", text.translate(_FOLD_MAP))
    return "".join(c for c in text if not unicodedata.combining(c)).lower()
