<div align="center">

<img src="assets/banner.zh-CN.svg" alt="CrossTextSieve · 两段中文文本共有三个重叠的双字符片段" width="100%">

**筛出数据集分区之间重复的文本，识别被长记录包裹的短中文片段。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/CrossTextSieve/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

训练记录较长时，即使完整复用测试短语，相似度也可能低于阈值。可先核对重合的字符片段，再决定是否排除记录。

## 一分钟上手 · 短文本被长记录包裹时也能发现

测试短语 `城市绿地` 出现在训练记录 `长期监测城市绿地变化` 中。用 `"unit":"character"` 生成二字符切片，测试侧切片全部被覆盖，而 Jaccard 只有三分之一。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python crosstextsieve.py examples/embedded_excerpt.json --json
```

[完整输入](examples/embedded_excerpt.json) · [完整报告](examples/embedded_excerpt.report.json) · 退出码 `1` · `details.matches[0]`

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

将 `min_containment` 设为 (0,1] 内的值，任一方向的包含率达标或原 Jaccard 达标即标记。按切片集合计数，忽略切片间顺序和重复次数。字符模式拼接规范化后的词串，再按 Unicode 码点切分，因此切片可跨标点和空白。默认 `word` 按词处理。短于切片长度时使用完整字符串作为唯一切片。

<img src="assets/demo.zh-CN.svg" alt="embedded_excerpt.json 的终端结果及退出码 1" width="100%">

## 为什么用 CrossTextSieve

- 全角字符掩盖复制。
- 大小写变化绕过逐字比较。
- 部分重叠无法通过完全匹配发现。

<img src="assets/concept.zh-CN.svg" alt="两段中文文本共有三个重叠的双字符片段" width="100%">

短文本有三种双字符片段，长文本有九种。**三种短文本片段全部重合**，因此即便 Jaccard 低于 0.8，包含率也能触发复核。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python crosstextsieve.py examples/clean.json
python -m pip install .
crosstextsieve examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
crosstextsieve examples/flagged.json
```

## 工作原理

先做 Unicode NFKC 规范化和大小写折叠，再提取连续的单词字符。用相邻单元构成片段集合，逐对比较左右两侧的文本。Jaccard 相似度为交集大小除以并集大小。报告统计全部匹配，并保留前 1,000 对的双方 ID 和分数。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "left": 1,
  "right": 1,
  "pairs_flagged": 1,
  "exact_normalized": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
crosstextsieve examples/clean.json --json > report.json
```

## 输入与输出

`left` 与 `right` 的每条记录都需要本侧唯一的非空字符串 `id`，以及规范化后至少还有一个单元的字符串 `text`。`shingle_size` 取 1 至 8，默认 2。`threshold` 取 (0, 1]，默认 0.8。左右交叉组合最多 250,000 对，两侧合计不超过 2,000,000 个单元。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `left` | 数组 (1) | 数组 (1) |
| `right` | 数组 (1) | 数组 (2) |
| `threshold` | `0.5` | `0.5` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `left` | `1` | `1` |
| `right` | `1` | `2` |
| `pairs_flagged` | `0` | `2` |
| `exact_normalized` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
crosstextsieve [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

精确比较适用于规模受限的集合。没有共享片段的改写无法检出，工具也不使用嵌入向量推断语义相似性。

## 相关项目

[text-dedup](https://github.com/ChenghaoMou/text-dedup) 使用 MinHash、LSH 等方法大规模查找近重复文本。CrossTextSieve 精确报告跨集合的重合情况，保留所有原始记录。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
