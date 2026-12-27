<p align="center">
  <h1 align="center">TrendR</h1>
  <p align="center"><strong>A research-agent harness for recoverable literature review</strong></p>
  <p align="center">Turn paper discovery, analysis, writing, and verification into a resumable, traceable control plane.</p>
  <p align="center">
    <a href="#trendr-radar">前沿雷达</a> ·
    <a href="#what-trendr-is">What TrendR is</a> ·
    <a href="#current-stack">Current stack</a> ·
    <a href="#minimal-workflow">Minimal workflow</a> ·
    <a href="#next-evolution">Next evolution</a> ·
    <a href="#core-capabilities">Core capabilities</a> ·
    <a href="#quick-start">Quick start</a>
  </p>
  <p align="center">
    <a href="./README_EN.md">English</a> | 中文
  </p>
</p>

## TrendR Radar

**这周的候选里，哪些值得先读？** 前沿雷达把多轮 Paper Scout 检索结果整理成一个离线阅读页。它按论文编号和标题比对历史记录，再从本轮多出的条目中，按主题和原评分选出最多三篇供你核对。

下图来自本地运行的[城市树荫与步行样例](./examples/radar/)。两轮数据均为虚构，来源名称仅用于演示。第二轮有 **16 条候选**，其中 8 条已见、1 条同题异号待核、7 条首次出现在这组记录中。首次出现的论文也可能早已发表。

![雷达总览展示三篇优先阅读的样例及本轮候选构成](./assets/radar/overview.png)

| 追踪主题 | 证据阅读 |
| --- | --- |
| [![按年份和评分查看命中的候选](./assets/radar/topics.png)](./assets/radar/topics.png) | [![对照候选简介和来源，标为待核实并写下示例笔记](./assets/radar/evidence.png)](./assets/radar/evidence.png) |
| 试着把“室内”从排除词中删掉，观察命中数从 8 变为 9。 | 点开第一篇，检查两条路线是否等长。可以先标记“待核实”，再记下需要查证的条件。 |

### 在本地试用

在仓库根目录用 Python 3.10 或更高版本执行，无需 API 密钥或模型调用。

```sh
python3 cli.py radar examples/radar/current \
  --history examples/radar/previous --profile examples/radar/profile.json \
  -o .trendr/demo.html --open
```

阅读判断与笔记保存在当前浏览器。使用自己的数据时，生成的 HTML 会包含检索记录和传入的主题、提示及可选资料。**分享演示时请用样例重新生成**，并将个人页面、快照和备份留在本机。

[阅读器与输入格式](./docs/radar.md) · [可选的单轮盲评与复算](./docs/radar_trial.md)

### 科研资讯预览

按研究者、高校或企业查看论文和动态。在「人物」页，读完论文速览，还可以接着看作者在 X 上的解读。

![科研资讯原型的人物页，左侧是论文和 X 动态，右侧是研究者及其单位](./assets/radar/research-feed.png)

*图中的人物、单位、论文和帖子均为虚构。上方的离线示例暂未包含此原型。*

## 能力上限速览

给定一个研究命题，当前链路的配置上限与历史实测量级：

| 指标 | 实际可达上限 | 理论绝对上限 | 限制来源 |
|------|------------|------------|---------|
| Discovery 轮数 | **A=3 / B=6 / C=10** | CLI 可覆写 | `DEPTH_PRESETS` + `run_state.params.max_rounds` |
| 单次运行时长 | **~5 小时** | resume 后可继续 | state timeout + soft budget |
| 页面访问量 | **600–1000 次** | ~2000 次 | 轮数 × 源数 |
| 候选论文池 | **650 篇** | ~1000 篇 | 去重后收敛 |
| 实际分析论文 | **80 篇**（Depth C） | 80 篇（target_papers 卡口） | CLI 配置值 |
| Obsidian 节点 | **80 张/run**，累积无上限 | 累积数千（多次运行） | 磁盘空间 |
| Zotero 同步 | **手动导入 .bib** | 自动同步（需实现） | Stub |

**当前链路三个关键断点：**

- **分析能力 ≪ 收集能力**：采集上限 650 篇 → 分析上限 80 篇，差距 8×；score 3–4 的 ~500 篇直接丢弃，没有二级索引。
- **深挖配置已参数化，但策略仍粗**：Depth C 现在可从 `run_state` 读取 10 轮配置；下一步问题变成“哪些论文继续深挖”，而不是单纯增加轮数。
- **Zotero 是 Stub，知识"网"缺失**：`references.bib` 已生成需手动导入；`paper-pool.csv` 跨项目索引存在但无可视化；论文"库"有了，节点间关系网络（共引、主题聚类）没有。

历史估算与长期方案见 [`plan/future.md`](./plan/future.md)；当前运行参数以 `cli.py` 和 `run_state.json` 为准。

---

## What TrendR is
TrendR 是一个 **research-agent harness**，核心目标是把文献研究流程从一次性生成改造成可恢复、可追踪、可验证的控制面。

## Current Stack

当前版本是 **v2.1.0**，核心是一个零运行时依赖的 Python 控制面，外部模型、浏览器和知识库都通过 adapter / skill 边界接入。

| 层 | 当前实现 | 说明 |
|----|---------|------|
| Core language | Python 3.10+ | `pyproject.toml` 中 engine core 无第三方运行时依赖 |
| CLI | `cli.py` / `trendr` | `run`、`hotspots`、`hotspots-template`、`resume`、`status`、`radar`、`radar-trial` |
| Engine | `engine/state_machine.py` + `engine/{states,transitions,artifacts,recovery,executors}` | `INIT → DISCOVERY → ANALYSIS → GAP_CHECK → WRITING → VERIFY → DONE` |
| Contracts | CSV / Markdown / BibTeX / JSON | `candidates.csv`、`matrix.csv`、`review.md`、`references.bib`、`verify.json` |
| Runtime adapters | Claude Code / Codex / OpenClaw / CLI | Claude Code 是主 runtime；Codex 与 CLI 走 `CLIAdapter`；OpenClaw 保持 legacy 支持 |
| Agent layer | 4 agents + runtime sibling files | `paper-scout`、`paper-analyzer`、`review-lead`、`verifier` |
| Skill layer | 8 skills + Runtime Router | 共享 `SKILL.md`，按 runtime 切换 `claude-code.md` / `codex.md` / `SOUL.md` |
| Data sources | 9 academic APIs + Lite hotspots | 文献检索走免费学术 API；Lite 已实现 HN / GitHub Trending / Reddit / Product Hunt 稳定 HTTP 采集 |
| Browser automation | Chrome CDP profile `cdp` | JS-heavy 平台通过独立 agent Chrome profile，避免污染日常浏览器 |
| Recovery / QA | heartbeat + watchdog + pytest | `run_state.json`、`heartbeat.json`、`resume_request.json` |

### Tech Stack Chain

```mermaid
flowchart LR
  PY["Python 3.10+ stdlib core"] --> CLI["CLI / slash commands"]
  CLI --> AD["Runtime adapters"]
  AD --> SM["v2 state machine"]
  SM --> AG["Agents + skills"]
  AG --> AR["File artifacts"]
  AR --> VF["Verifier"]
  VF --> OUT["review.md + references.bib + verify.json"]
```

## Minimal Workflow

`lite` 收集热点信号，`basic/full` 运行可恢复的文献综述流程。独立的 `radar` 命令可随时读取已保存的检索结果。

```mermaid
flowchart LR
  T["topic"] --> R["CLI profile router"]
  R -->|lite| H["HotspotsRunner"]
  H --> HA["hotspots_raw / summary / report"]
  R -->|basic| I["INIT"]
  R -->|full| I
  I --> D["DISCOVERY"]
  D --> A["ANALYSIS"]
  A --> G["GAP_CHECK"]
  G -->|coverage gap| D
  G --> W["WRITING"]
  W --> V["VERIFY"]
  V -->|fix needed| W
  V --> DONE["DONE"]
  DONE -->|full post-run| H
```

最小产物流：

```text
topic -> candidates.csv -> notes/ + matrix.csv -> gap_report.md -> review.md + references.bib -> verify.json
```

## Next Evolution

下一步不宜继续堆入口，而应优先把“可跑”进化成“可持续深挖、可复盘、可积累”。

1. **做二级论文池**：把 score 3–4 的候选论文保留下来，形成 `paper-pool.csv` 的待深挖队列；Depth C 不只扩大轮数，还要支持按主题、引用、方法簇二次采样。
2. **把 analyzer 从单轮精读改成分层分析**：先做快速结构化摘要，再对高价值论文补 full note；降低 650 篇候选到 80 篇 notes 之间的信息损失。
3. **强化 verifier 的证据链**：把 `claim -> note -> paper_id -> bib entry` 做成显式可追踪字段，减少“引用存在但 claim 支撑弱”的灰区。
4. **补齐 Zotero / Obsidian 网络层**：保留当前 `.bib` 手动导入路径，同时新增可选 Zotero local API 同步和共引 / 主题聚类视图。
5. **提升运行观测**：把 `logs/latest.log`、`history`、fallback、coverage、verify issue 汇总成一次 run 的 dashboard 摘要，方便恢复和评审。
6. **保持 Lite 独立**：热点监控继续作为 signal intake，不并入核心状态机；Full profile 只做可插拔增强，失败时降级到 Basic。

## Core Capabilities

### 1. Governed State Machine
普通 workflow 常是一次性生成；TrendR 用显式状态机管理研究流程。  
流程不是“写完即止”，而是按状态推进、带回跳和受控重试。  
核心路径是：`INIT → DISCOVERY → ANALYSIS → GAP_CHECK → WRITING → VERIFY → DONE`。  
这让每一步都可判定、可追踪、可恢复。

### 2. Artifact Contracts
普通 workflow 依赖松散中间文本；TrendR 依赖固定产物契约。  
阶段衔接基于结构化文件，而不是上下文猜测。  
典型产物包括：`candidates.csv`、`matrix.csv`、`gap_report.md`、`review.md`、`verify.json`。  
file contracts 让流程具备可恢复、可调试、可复验的工程边界。

### 3. Independent Verification
普通 workflow 常由同一 agent 自评；TrendR 把生成与验证拆分。  
是否完成由 verifier 判断，不由写作 agent 自我宣布。  
verifier 聚焦三类核心检查：citation consistency、claim support、taxonomy coherence。  
因此“完成”是外部判定结果，而不是生成过程附带的主观结论。

### 4. Recovery and Runtime Portability
普通 workflow 中断后常需整段重跑；TrendR 保留 machine-readable state 与 heartbeat。  
系统可基于 `run_state` 与心跳信息做恢复和观测。  
运行时相关逻辑隔离在 adapter 层，核心状态机不与单一平台耦合。  
这使同一控制逻辑可跨 runtime 复用，而不退化成平台脚本集合。

## Why TrendR is not just a prompt workflow
Most literature-review tools are thin prompt workflows: search, summarize, draft in one pass.  
TrendR turns literature review into a controlled research pipeline with governed states, artifact contracts, independent verification, and resumable execution.  
它的核心不是“写综述”，而是“把研究流程管起来”。

## Workflow vs Harness
- one-shot generation vs governed states
- loose intermediate text vs artifact contracts
- self-check vs independent verifier
- restart from scratch vs resumable execution

## Reliability and Engineering Proof
第三层只证明两件事：系统可靠性、工程可扩展性。

评测指标（仅 5 项）：
- `resume_success_rate`
- `citation_detection_recall / citation_detection_precision`
- `high_relevance_coverage`
- `analysis_fallback_trigger_rate`
- `stable_completion_rate vs single-shot baseline`

Engine 已按 `states / transitions / executors / artifacts / recovery` 分层，`state_machine.py` 只保留协调职责并通过 `step()/run()/resume()` 驱动。

详细说明见：
- [`EVALUATION.md`](./EVALUATION.md)
- [`docs/ENGINE.md`](./docs/ENGINE.md)

## Optional Extensions
扩展层只回答“TrendR 还能接什么、扩到哪里去”。核心身份不变：
- core = recoverable literature review harness
- extension = optional signal intake / integrations

### Platform Hotspots
TrendR also supports multi-platform hotspot collection as an optional signal-intake module. This is not the core product identity.

Use it for:
- topic discovery
- context enrichment
- cross-checking public discussion against academic themes

See [`docs/HOTSPOTS.md`](./docs/HOTSPOTS.md).

### Integrations
TrendR can run with thin adapters and optional external tooling. These integrations extend runtime portability, but they are not the product core.

Use it for:
- runtime portability across supported adapters
- optional toolchain composition around retrieval, bibliography, and storage
- controlled boundary management between core pipeline and external systems

See [`docs/INTEGRATIONS.md`](./docs/INTEGRATIONS.md).

## Roadmap
TrendR is evolving along three tracks:
- better research quality and coverage
- stronger control-plane / recovery / observability
- broader runtime and tool integrations

See [`ROADMAP.md`](./ROADMAP.md).

## 选择你的 Runtime

| 场景 | 推荐 Runtime | 理由 |
|------|------------|------|
| 对话式研究、随时提问 | **Claude Code** ← 推荐 | slash command、subagent、SessionStart 恢复 |
| 代码项目内嵌研究 | **Codex** | `skills/*/codex.md` + `agents/*/codex.md` 与代码上下文直接集成 |
| 每日定时自动化、无人值守 | **OpenClaw** | cron + supervisor 长期运行稳定 |

> 三者共用同一套共享知识文件（`skills/*/SKILL.md`）和状态机（`engine/`），只是 runtime-specific sibling 不同。
> 每个 SKILL.md 内置 Runtime Router，自动休眠非当前 runtime 的指令块：OpenClaw 读 `SKILL.md`，Claude Code 读 `claude-code.md`，Codex 读 `codex.md`。

## Runtime 权威文件

TrendR 这套多 runtime 工作流的关键，不是把一份 prompt 硬塞给所有宿主，而是分成“共享知识 + runtime-specific authority files”：

| 层 | OpenClaw | Claude Code | Codex |
|----|----------|-------------|-------|
| Skill 共享知识 | `skills/*/SKILL.md` | `skills/*/SKILL.md` | `skills/*/SKILL.md` |
| Skill runtime 指令 | 内嵌在 `SKILL.md` | `skills/*/claude-code.md` | `skills/*/codex.md` |
| Agent 共享契约 | `agents/*/CONTRACT.md` | `agents/*/CONTRACT.md` | `agents/*/CONTRACT.md` |
| Agent runtime 指令 | `agents/*/SOUL.md` | `agents/*/claude-code.md` | `agents/*/codex.md` |

自动检测顺序：
- 显式 `--platform` / `TRENDR_PLATFORM` 永远最高优先级
- 否则按 `OPENCLAW_SESSION_ID > CODEX_* > CLAUDE_CODE_* > cli`
- 非当前 runtime 的指令块必须视为 `dormant`

## Quick Start

### Claude Code（推荐 · 互动式研究）

```bash
git clone https://github.com/gy-hou/trendr.git
cd trendr
./install.sh --claude-code        # 安装 agent stubs + slash commands
```

在 Claude Code 中：
```
/tr research "multi-agent trading" --depth B
/tr hotspots
/tr status
/tr resume ~/research/my-project
```

### Codex（代码项目内嵌）

```bash
./install.sh --codex              # 安装到 $CODEX_HOME/skills 或 ~/.codex/skills
python3 cli.py run --topic "agentic RAG" --platform codex
```

或在 Codex 会话中按如下顺序读取：
- `CODEX.md`
- `skills/*/SKILL.md`
- `skills/*/codex.md`
- 需要 agent 行为时再读 `agents/*/codex.md`

### OpenClaw（每日自动化 · 定时任务）

```bash
./install.sh --openclaw           # 注册 agents 到 ~/.openclaw/
# 配置每日 cron / launchd（见 plan/future.md §每日定时方案）
openclaw agent --agent review-lead --message "daily hotspots scan"
```

> 如需 Claude Code 无人值守定时运行，见 [`plan/future.md`](./plan/future.md)。

最小输入要求：
- `--topic`：研究主题
- `--platform`：运行时（Claude Code 环境下自动检测，无需显式指定）

See [`docs/USAGE.md`](./docs/USAGE.md).

## 安装落点

不同 runtime 的 installer 会写到不同位置：

| Runtime | 安装命令 | 落点 |
|---------|----------|------|
| Claude Code | `./install.sh --claude-code` | 仓库 `.claude/` 或 `~/.claude/`，以及 `.claude-plugin/` |
| Codex | `./install.sh --codex` | `${CODEX_HOME:-~/.codex}/skills` |
| OpenClaw | `./install.sh --openclaw` | `~/.openclaw/workspace/agents` 与 `~/.openclaw/workspace/skills` |

对应卸载：

```bash
./uninstall.sh --claude-code
./uninstall.sh --codex
./uninstall.sh --openclaw
```

## Run Modes
- `basic`：标准文献综述流水线入口（默认）。
- `full`：在标准流水线基础上启用额外流程（适合完整运行场景）。
- `lite`：轻量模式，适合最小操作路径或配合独立热点命令。

See [`docs/USAGE.md`](./docs/USAGE.md).

## Outputs
- `candidates.csv`：候选论文池。
- `matrix.csv`：结构化分析矩阵。
- `gap_report.md`：覆盖缺口与回跳依据。
- `review.md`：综述正文。
- `verify.json`：独立验证结果。
- `run_state.json`：机器可读运行状态。
- `heartbeat.json`：运行心跳与活性信息。

See [`docs/OUTPUTS.md`](./docs/OUTPUTS.md).

## Reproduce Evaluation
```bash
python3 eval/scripts/run_eval.py --mode trendr --execute
python3 eval/scripts/run_eval.py --mode baseline
python3 eval/scripts/summarize_eval.py
```

查看结果：
- `eval/results/summary_table.md`
- `eval/results/failure_cases.md`

See [`EVALUATION.md`](./EVALUATION.md).

## Troubleshooting
常见排查入口：
- 运行中断恢复：先看 `run_state.json`，再执行 `python3 cli.py resume <project_dir> --platform <runtime>`。
- 缺少 artifact：对照 `run_state.json.current_state` 与 `progress.md` 判断卡在哪个阶段。
- 验证未通过：查看 `verify.json` 的 `issues` 和各检查项。
- fallback 触发：查看 `logs/latest.log` 和阶段 history。
- runtime/adapter 异常：先看 `heartbeat.json`、`run_state.json`、CLI stderr。

See [`docs/TROUBLESHOOTING.md`](./docs/TROUBLESHOOTING.md).

## Reference Docs
- [`docs/USAGE.md`](./docs/USAGE.md)
- [`docs/OUTPUTS.md`](./docs/OUTPUTS.md)
- [`docs/TROUBLESHOOTING.md`](./docs/TROUBLESHOOTING.md)
- [`docs/REFERENCE.md`](./docs/REFERENCE.md)
- [`docs/CLAUDE_CODE_ADAPTER.md`](./docs/CLAUDE_CODE_ADAPTER.md)
- [`plan/future.md`](./plan/future.md) — Claude Code 每日 cron 自动化方案
- [`EVALUATION.md`](./EVALUATION.md)
- [`ARCHITECTURE.md`](./ARCHITECTURE.md)
- [`ROADMAP.md`](./ROADMAP.md)

## License
MIT
