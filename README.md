# CrossTextSieve

**Find exact normalized duplicates and verified shingle overlaps across two datasets.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Train/test text leakage can survive sample-ID auditing. Compare normalized word shingles exactly across two bounded collections, retaining the matching IDs and similarity.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
crosstextsieve examples/clean.json
crosstextsieve examples/flagged.json --json
```

Or run without installing: `python crosstextsieve.py examples/clean.json`.

## Input contract

left,right: unique id and text per side, shingle_size 1–8 and threshold in (0,1]. Normalization uses Unicode NFKC and casefold, then word tokenization. Max 250k cross-pairs and 2M tokens. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from crosstextsieve import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
left: 1
right: 1
pairs_flagged: 0
exact_normalized: 0
exit: 0
```
### Flagged fixture

```text
left: 1
right: 2
pairs_flagged: 2
exact_normalized: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Related projects

[text-dedup](https://github.com/ChenghaoMou/text-dedup). Text-dedup scales near-duplicate discovery using MinHash and LSH. This tool uses a bounded exact cross-collection Jaccard audit; it never removes data.

## Limits

Exact bounded Jaccard comparison is not a scalable LSH/embedding deduplicator. It cannot detect semantic paraphrases without shared shingles.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
