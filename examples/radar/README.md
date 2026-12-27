# Radar demo

这两轮输入是为演示编写的虚构样本。论文、作者、年份、评分和来源统计均为模拟数据，不可作为文献引用。无需联网。

All entries and search logs are fictional and intended for offline testing. The source names demonstrate the input format. No live searches were performed.

| Input | 用途 | Role |
| --- | --- | --- |
| [previous](./previous/) | 第一轮，建立基线 | Baseline of 9 entries |
| [current](./current/) | 第二轮，比较编号和标题 | 16 entries, including one title with a different ID |
| [profile.json](./profile.json) | 主题、筛选词和阅读提示 | Topic, filters and reading prompts |

从仓库根目录运行。Run from the repository root.

```sh
python3 cli.py radar examples/radar/current \
  --history examples/radar/previous --profile examples/radar/profile.json \
  -o .trendr/demo.html --open
```

[中文介绍](../../README.md#trendr-radar) · [English walkthrough](../../README_EN.md#trendr-radar)
