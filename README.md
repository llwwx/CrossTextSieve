<div align="center">

<img src="assets/banner.svg" alt="CrossTextSieve · Three overlapping bigrams shared by two Chinese passages" width="100%">

**Find copied passages across dataset splits, including short Chinese excerpts embedded in longer records.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/CrossTextSieve/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

A long training record can reuse an entire test phrase and still score below a similarity cutoff. Review the matching shingles before deciding whether to exclude a record.

## One minute · Find a short passage inside a longer record

The test phrase `城市绿地` appears in `长期监测城市绿地变化`. With `"unit":"character"` and two-character shingles, every test shingle is present, while Jaccard is only one third.

Run from the checkout with Python 3.11+. No install needed.

```bash
python crosstextsieve.py examples/embedded_excerpt.json --json
```

[Input](examples/embedded_excerpt.json) · [Full report](examples/embedded_excerpt.report.json) · Exit `1` · `details.matches[0]`

```json
{
  "left": "test",
  "right": "train",
  "similarity": 0.3333333333333333,
  "exact_normalized": false,
  "left_contained": 1.0,
  "right_contained": 0.3333333333333333
}
```

Set `min_containment` in (0,1] to flag either directional fraction in addition to the usual Jaccard test. Fractions use distinct shingles, so order across shingles and repeated counts are lost. Character mode joins normalized word runs before splitting Unicode code points, including across punctuation and spaces. Default `word` keeps word shingles. Very short strings use a single whole-string shingle.

<img src="assets/demo.svg" alt="embedded_excerpt.json · CrossTextSieve terminal output and exit 1" width="100%">

## Why CrossTextSieve?

- Full-width characters hide a copy.
- Case changes evade literal matching.
- A partial overlap survives an exact check.

<img src="assets/concept.svg" alt="Three overlapping bigrams shared by two Chinese passages" width="100%">

The shorter passage contributes three distinct bigrams. **All three occur in the longer passage**, which has nine. Containment can trigger review even though Jaccard falls below 0.8.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python crosstextsieve.py examples/clean.json
python -m pip install .
crosstextsieve examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
crosstextsieve examples/flagged.json
```

## How it works

Apply Unicode NFKC normalization and case folding, then extract word runs. Build sets of consecutive units and compare every cross-collection pair. Jaccard similarity divides the number of shared shingles by the size of their union. The report counts all matches and keeps both IDs and scores for the first 1,000.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from crosstextsieve import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["right"][0]["text"] = "blue sky above"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "left": 1,
  "right": 1,
  "pairs_flagged": 1,
  "exact_normalized": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
crosstextsieve examples/clean.json --json > report.json
```

## Input and output

Each `left` and `right` record needs a nonempty string `id` unique on its side and a `text` string with at least one normalized unit. Set `shingle_size` from 1 to 8 (default 2) and `threshold` in (0, 1] (default 0.8). The limits are 250,000 cross-pairs and 2,000,000 units across both collections combined.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `left` | array (1) | array (1) |
| `right` | array (1) | array (2) |
| `threshold` | `0.5` | `0.5` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `left` | `1` | `1` |
| `right` | `1` | `2` |
| `pairs_flagged` | `0` | `2` |
| `exact_normalized` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
crosstextsieve [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

The exact comparison is intended for bounded collections. It cannot detect paraphrases without shared shingles or infer semantic similarity from embeddings.

## Related projects

[text-dedup](https://github.com/ChenghaoMou/text-dedup) uses methods including MinHash and LSH to find near duplicates at scale. CrossTextSieve reports exact cross-collection overlap and leaves all records intact.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
