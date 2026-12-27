# TrendR 本地前沿雷达

在仓库根目录运行下面的命令。输入为同一研究问题的 Paper Scout 目录，每轮保留十列 `candidates.csv` 和 `search_log.md`。只使用本机文件，页面可以离线打开。Python 3.10 及以上就能生成基础版本。

```sh
python3 cli.py radar CURRENT --history R1 R2 \
  --output radar.html --snapshot pool.json --open
```

- `CURRENT` 为本轮目录。`--history` 后按时间由早到晚列出之前的所有目录。首轮省略该选项。程序拒绝目录重复及已知日期倒序。日期缺失和选题是否一致需要准备者检查。
- `--open` 让默认浏览器打开本机 HTML。文件内嵌所有传入轮次、插画、图标和代码。离开源码目录仍可阅读。重建时用回原来的文件路径，以便同一浏览器找回笔记。原始输入始终只读。
- `--snapshot` 另存本轮完整比对结果。阅读页导出的清单带有 `reading-list` 标记，只适合个人阅读。构建时使用新的输出名或专用输出路径。HTML 与 JSON 各自用临时文件替换。输入验证失败时保留上一次的页面。
- `--plan PATH.md` 在页面内嵌本地方案。若电脑已有 Pandoc，显示排版后的 Markdown，否则显示可阅读的纯文本。相对链接以输出 HTML 的目录为起点。
- 另有独立的 [盲评与复算命令](radar_trial.md)。正式评估请从完整快照准备盲评材料，不向读者交付带排序和提示的日常页面。

## 阅读条件

用 `--profile topics.json` 配置打开页面时的初始主题和可选的人工提示。未提供时先显示全部研究方向。浏览器已保存的主题设置优先。主题举例如下。

```json
{
  "topics": [
    {
      "name": "城市树荫与步行",
      "question": "距离相同时，行人会选择树荫更多的路线吗？",
      "include": "树荫, 遮阴, 林荫",
      "exclude": "室内"
    }
  ],
  "hints": {}
}
```

包含词和排除词按中英文逗号或换行分隔，在标题与条目简介中忽略大小写进行子串匹配。排除优先，`*` 作为包含词代表匹配全部。文本问题用作阅读提示。`hints` 可按源表里的 `paper_id` 提供 `reason`、`highlight`、`first`、`firstCheck`、`second`、`secondCheck`、`action` 字符串。提示属于阅读引导。正文结论需要读者核实。

每个历史轮次只与它之前的记录及当轮已出现的记录比对。常见 DOI 与 arXiv 写法会被规范化。相同标题、不同编号及明确的版本变化留待核对。差集只反映输入表之间的差异，不能直接识别近期首发。基线、全部来源受阻时都不推送。其他轮次从差集里取最多三条符合主题的记录，按原评分递减，分数相同沿用表内顺序。

## 证据与覆盖

`search_log.md` 决定页面显示的主检索状态和查询日期。候选构成图按表里的 `source` 统计。日志可能记载主接口失败但网页补检成功，缺乏日志证据时页面标为待核。仅据日志能判断的范围有限。

可选 `--evidence manual.json` 读取当轮的人工量化记录数组。每条含 `paper_id`、`version`、`locator`、`quote`、`claim` 和 `observed`。最后两项分别是准备核对的断言及人工转录的来源值。字段和明确构造的正反案例见 [开发测试](../tests/test_radar_evidence.py)。核对范围包括数值、方向、分母、预算和限定条件。程序只比较结构化字段，不判定摘录真伪。对应版本有明确冲突时，正式试验 D 组要求先解决冲突或明确跳过。

## 维护

`engine/radar/snapshots.py` 负责读取和规范化，`reader.py` 负责输出，`web/` 下按状态、展示、候选列表、阅读、追踪、数据交换与交互分开维护。`blind.py` 和 `web/ballot.js` 单独生成盲评页面。`evidence.py` 做量化记录比对，`trial.py` 负责冻结、锁定和复算。原 `run`、`resume` 和 `hotspots` 路线独立。图标取自 Lucide，许可见 [LUCIDE-LICENSE.txt](../engine/radar/web/LUCIDE-LICENSE.txt)。

```sh
python3 -m pytest -q tests/test_radar_*.py
```

测试使用开发样例，无法替代独立留出集和真实读者评价。

## 可选的本地文献与机构专栏

传入 `--resources 资料目录` 时，本地 HTML 加载四组附加数据。未指定时保留独立的历史阅读页。附加数据不进入 `--snapshot` 输出、已筛选清单或试验包。HTML 包含本地书目，分享前需核对隐私。

- `馆藏.json` 保存盘点日期和 items。每篇包含 id、key、category、topic、title 和 files。PDF 按 sha256 指向输出页同目录下的 `馆藏原文/<sha256>.pdf`，请在导入前移除原始路径和其他私人字段，程序会把馆藏记录嵌入页面。导入时要先核对文件内容的 SHA-256。
- `本地机构.json` 以本地文献 id 索引，同名 key 必须与馆藏对应。`候选机构.json` 以原始 paper_id 索引。署名条目包含 institutions、basis、可选 note。公开候选附 source，版本变更可附 latestSource。
- `全球观察` 中的 `设置.json` 提供首期 baseline、展示用 schedule 与 description。`高校.json` 和 `实验室.json` 各自提供 orgs 及初始 items。每个机构包括 region（中文大洲名）、country（国家或地区）和 url，可选 label 用于显示简称，bylineNames 用于本地署名精确匹配，`检索入口.json` 按机构 id 提供公开列表页。`周报/YYYY-MM-DD.json` 包含 checks 及新增 items。检查记录逐家标记 ok、partial 或 failed。周报必须有日级发布日期和 HTTPS 出处，禁止重复录入同一机构的同一原始链接。允许没有新增。
- `resources.py` 校验并合并本地数据。`web/collection.js` 与 `web/digest.js` 负责交互。阅读器本身不会进行网络检索或配置自动任务。

离线回归测试见 [test_radar_resources.py](../tests/test_radar_resources.py)。
