"""Find exact normalized duplicates and verified shingle overlaps across two datasets."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "CrossTextSieve"
TAGLINE = "Find exact normalized duplicates and verified shingle overlaps across two datasets."


def _units(text, unit):
    import re
    import unicodedata

    normalized = unicodedata.normalize("NFKC", text).casefold()
    words = re.findall(r"\w+", normalized)
    return tuple("".join(words)) if unit == "character" else tuple(words)


def _overlap(left, right):
    """One intersection suffices for symmetric and directional overlap."""
    shared = len(left & right)
    jaccard = shared / (len(left) + len(right) - shared)
    return jaccard, shared / len(left), shared / len(right)


def analyze(data, base_dir):
    unit = data.get("unit", "word")
    if unit not in ("word", "character"):
        raise ValueError("unit must be word or character")
    containment = num(data["min_containment"]) if "min_containment" in data else None
    if containment is not None and not 0 < containment <= 1:
        raise ValueError("min_containment must be in (0,1]")
    size = integer(data.get("shingle_size", 2), 1, 8)
    threshold = num(data.get("threshold", 0.8))
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be positive")
    tokens_total = 0

    def process(key):
        nonlocal tokens_total
        seen = set()
        rr = []
        for r in rows(data, key):
            k = r["id"]
            s = r["text"]
            if not isinstance(k, str) or not k or k in seen or not isinstance(s, str):
                raise ValueError("invalid row")
            seen.add(k)
            words = _units(s, unit)
            if not words:
                raise ValueError("empty normalized text")
            tokens_total += len(words)
            if tokens_total > 2000000:
                raise ValueError("token bound exceeded")
            shingles = (
                {words[i : i + size] for i in range(len(words) - size + 1)}
                if len(words) >= size
                else {words}
            )
            rr.append((k, words, shingles))
        return rr

    left = process("left")
    right = process("right")
    if len(left) * len(right) > 250000:
        raise ValueError("cross-pair bound exceeded")
    matches = []
    count = 0
    exact = 0
    for a, aw, as_ in left:
        for b, bw, bs in right:
            same = aw == bw
            sim, left_fraction, right_fraction = _overlap(as_, bs)
            captured = containment is not None and max(left_fraction, right_fraction) >= containment
            if same or sim >= threshold or captured:
                count += 1
                exact += int(same)
                if len(matches) < 1000:
                    matches.append(
                        {"left": a, "right": b, "similarity": sim, "exact_normalized": same}
                    )
                    if containment is not None:
                        matches[-1].update(
                            left_contained=left_fraction, right_contained=right_fraction
                        )
    return report(
        count == 0,
        {"left": len(left), "right": len(right), "pairs_flagged": count, "exact_normalized": exact},
        {"matches": matches, "details_truncated": count > len(matches)},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
