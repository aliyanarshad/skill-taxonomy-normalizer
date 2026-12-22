"""Extract canonical skills from free text using the alias taxonomy."""

import json
import re
from functools import lru_cache
from pathlib import Path

_TAXONOMY_PATH = Path(__file__).resolve().parents[3] / "data" / "taxonomy.json"

_LOOKBEHIND = r"(?<![A-Za-z0-9_+#.])"
_LOOKAHEAD = r"(?![A-Za-z0-9_+#]|\.[A-Za-z0-9])"
# Short aliases also treat "-" and "&" as part of a word.
_SHORT_LOOKBEHIND = r"(?<![A-Za-z0-9_+#.&-])"
_SHORT_LOOKAHEAD = r"(?![A-Za-z0-9_+#&-]|\.[A-Za-z0-9])"

# Aliases this short are ordinary words or letters, so case matters.
_SHORT_ALIAS_LENGTH = 2
# The taxonomy is lowercase, so the accepted spelling of a short alias is
# listed here. A short alias not listed matches exactly as stored.
_SHORT_ALIAS_SPELLINGS = {"r": "R", "go": "Go", "js": "JS", "c#": "C#"}


@lru_cache(maxsize=1)
def _load_patterns() -> tuple[tuple[re.Pattern[str], str], ...]:
    """Load the taxonomy and compile one pattern per alias.

    Returns:
        Pairs of (compiled pattern, canonical skill), longest alias first.
    """
    with _TAXONOMY_PATH.open(encoding="utf-8") as handle:
        taxonomy = json.load(handle)

    aliases = sorted(
        ((alias, skill) for skill, names in taxonomy.items() for alias in names),
        key=lambda pair: (-len(pair[0]), pair[0]),
    )

    patterns = []
    for alias, skill in aliases:
        if len(alias) <= _SHORT_ALIAS_LENGTH:
            spelling, flags = _SHORT_ALIAS_SPELLINGS.get(alias, alias), 0
            before, after = _SHORT_LOOKBEHIND, _SHORT_LOOKAHEAD
        else:
            spelling, flags = alias, re.IGNORECASE
            before, after = _LOOKBEHIND, _LOOKAHEAD
        regex = before + re.escape(spelling) + after
        patterns.append((re.compile(regex, flags), skill))
    return tuple(patterns)


def extract_skills(text: str) -> dict:
    """Find the skills mentioned in a piece of text.

    Boundary rules:
        There are two sets. For every alias, it must not be preceded by a
        letter, digit, ``_``, ``+``, ``#`` or ``.``, and must not be followed
        by a letter, digit, ``_``, ``+`` or ``#``, or by a ``.`` that leads
        into a letter or digit. A plain full stop is allowed, so "worked in
        Go." matches.

        Aliases of two characters or fewer also must not be preceded or
        followed by ``-`` or ``&``, so "Go-to-market" and "R&D" do not match.
        Longer aliases may touch them, so "Python-based", "AWS-certified" and
        "HTML&CSS" do match.

    Case rules:
        Aliases of two characters or fewer are case-sensitive and match only
        as ``R``, ``Go``, ``JS`` and ``C#``. All other aliases are
        case-insensitive.

    Overlap rules:
        Longer aliases are matched first, and any match overlapping an
        already matched span is skipped.

    Args:
        text: The text to scan.

    Returns:
        A dict with two keys. ``canonical_skills`` is a sorted list of unique
        canonical names. ``matched_aliases`` is a list of the matched
        substrings in order of appearance, with their original casing.

    Raises:
        TypeError: If ``text`` is not a string.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be str, not {type(text).__name__}")

    matches: list[tuple[int, int, str]] = []  # (start, end, canonical skill)
    if text.strip():
        for pattern, skill in _load_patterns():
            for found in pattern.finditer(text):
                start, end = found.span()
                if all(end <= s or start >= e for s, e, _ in matches):
                    matches.append((start, end, skill))
    matches.sort()

    return {
        "canonical_skills": sorted({skill for _, _, skill in matches}),
        "matched_aliases": [text[start:end] for start, end, _ in matches],
    }
