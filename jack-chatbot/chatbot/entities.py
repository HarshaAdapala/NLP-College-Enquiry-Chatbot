"""Course (stream) detection.

The same code path is used for training and for live messages: every course
mention is replaced by the token ``STREAM`` before the intent classifier sees
the text. That way "fees for MBA" and "fees for b.com" look identical to the
classifier, and adding a new course never requires retraining on new phrases.
"""
from __future__ import annotations

import re

STREAM_TOKEN = "STREAM"

# course code -> ways people write it (dots/hyphens are stripped before matching)
STREAM_ALIASES: dict[str, list[str]] = {
    # School of Engineering. Bare "it" is not an alias: it is a normal English word.
    "cse": ["cse", "btech cse", "computer science engineering",
            "computer science and engineering", "btech computer science"],
    "it": ["btech it", "information technology"],
    "aids": ["aids", "ai ds", "ai & ds", "ai and ds", "btech ai & ds", "btech ai ds",
             "btech aids", "artificial intelligence and data science",
             "artificial intelligence"],
    "ece": ["ece", "btech ece", "electronics and communication",
            "electronics and communication engineering", "electronics communication"],
    "eee": ["eee", "btech eee", "electrical and electronics",
            "electrical and electronics engineering"],
    "mech": ["mech", "mechanical", "mechanical engineering", "btech mech",
             "btech mechanical"],
    "civil": ["civil", "civil engineering", "btech civil"],
    # School of Management
    "mba": ["mba", "master of business administration"],
    "bba": ["bba", "bachelor of business administration"],
    # School of Computing
    "bcs": ["bcs", "bsc cs", "bsc comp sci", "bsc computer science",
            "bachelor of computer science"],
    "mcs": ["mcs", "msc cs", "msc comp sci", "msc comp science",
            "msc computer science", "master of computer science"],
    "bca": ["bca", "bachelor of computer applications"],
    "mca": ["mca", "master of computer applications"],
    # School of Commerce
    "bcom": ["bcom", "bachelor of commerce"],
    "mcom": ["mcom", "master of commerce"],
    # Pharmacy and Law
    "bpharm": ["bpharm", "bachelor of pharmacy", "pharmacy"],
    "llb": ["llb", "bachelor of laws", "law"],
}


def normalize(text: str) -> str:
    """Lower-case and drop dots/hyphens so "B.Com", "b-com" and "b com" become "bcom"."""
    text = text.lower().replace(".", "").replace("-", " ")
    text = re.sub(r"\b([bm]) (tech|sc|com|pharm)\b", r"\1\2", text)  # "b tech" -> "btech"
    return re.sub(r"\s+", " ", text).strip()


def _build_pattern() -> tuple[re.Pattern, dict[str, str]]:
    alias_to_code = {a: code for code, aliases in STREAM_ALIASES.items() for a in aliases}
    # longest alias first so "msc computer science" wins over "msc cs"
    ordered = sorted(alias_to_code, key=len, reverse=True)
    body = "|".join(re.escape(a) for a in ordered)
    return re.compile(rf"(?<![a-z0-9])(?:{body})(?![a-z0-9])"), alias_to_code


_PATTERN, _ALIAS_TO_CODE = _build_pattern()


def extract_streams(text: str) -> tuple[str, list[str]]:
    """Return (masked_text, course_codes_in_order_of_appearance)."""
    norm = normalize(text)
    codes: list[str] = []

    def _sub(match: re.Match) -> str:
        code = _ALIAS_TO_CODE[match.group(0)]
        if code not in codes:
            codes.append(code)
        return f" {STREAM_TOKEN} "

    masked = _PATTERN.sub(_sub, norm)
    return re.sub(r"\s+", " ", masked).strip(), codes
