# 带引用的调研 Agent · Agentic RAG 与个人知识库

输入技术问题，Agent 在本地文档和用户笔记中多轮检索、阅读证据，生成带 `[n]` 来源编号的 Markdown 简报。学到新知识时，还可以提交笔记：系统检查重复、归入主题、关联相关笔记，并让新内容进入后续检索。

这是一个可独立运行的 Python 项目。默认使用确定性模型替身，便于离线调试；显式传入 `--api` 后才调用配置的 DeepSeek 等 OpenAI 兼容模型。仓库中同时保留了真实 DeepSeek 运行轨迹。

## 功能

| 场景 | 输入 | 输出 |
| --- | --- | --- |
| 技术调研 | 中文或英文问题 | 带引用简报、检索轮次与运行轨迹 |
| 添加知识 | 标题与零散笔记 | 重复判断、主题、相关笔记 ID 和可检索文档 |
| 修订知识 | 笔记 ID 与新内容 | 更新后的笔记及历史版本 |
| 质量评估 | 内置问题集或真实模型样本 | 检索/引用指标、模型轨迹与报告 |

例如提交“RAG 切块：按标题分段并保留重叠文本”，笔记保存在 `data/rag_docs/user__<id>.md`，元数据写入 `data/rag_docs/index.json`。相同内容会被拦截；`--api` 模式还会用模型判断相近笔记是否只是同义改写，并建议主题与关联。用户笔记以 `user-note://` 标识来源，与公开文档区分。

## 快速开始

需要 Python 3.10+。以下命令均在仓库根目录运行；核心路径不依赖第三方包。

```bash
# 离线调研：确定性策略，不调用模型 API
python projects/p1_research_agent/run_demo.py "MCP 授权流程有哪些安全注意事项？"

# 保存简报到 evals/reports/research_brief.md
python projects/p1_research_agent/run_demo.py "RAG 切块大小如何选择？" --save

# 添加知识；记下返回的 id 用于修订
python projects/p1_research_agent/run_demo.py --learn "RAG 切块" "按标题拆分长文档并保留重叠窗口"
python projects/p1_research_agent/run_demo.py --update <note_id> "按标题拆分，保留重叠并记录来源"
```

真实模型：复制 `.env.example` 为 `.env`，配置 `LLM_API_KEY`、`LLM_BASE_URL` 和 `LLM_MODEL`。模板默认指向 DeepSeek；`.env` 已被 Git 忽略。

```bash
python projects/p1_research_agent/run_demo.py --api "什么是 Agentic RAG？"
python projects/p1_research_agent/run_demo.py --api --learn "RAG 切块" "按标题分段并保留适量重叠"
```

即使已配置 `.env`，不传 `--api` 仍使用离线模式。缺少有效模型配置时，真实模式会报错。

## 工作原理

```mermaid
flowchart LR
    Q[技术问题] --> L[AgentLoop]
    L --> S[search_corpus]
    S --> R[BM25 + TF-IDF / RRF + MMR]
    R --> D[(公开文档 + 用户笔记)]
    L --> C[read_chunk / verify_grounding / compose_brief]
    C --> O[带引用简报]
    L --> T[(JSON 轨迹)]
    N[新笔记] --> K[指纹去重 + 候选比较 + 主题关联]
    K --> D
```

- **Agent 控制流**：`agentkit/loop.py` 实现工具调用循环及步数、工具预算。真实模型决定调用哪项工具；`ScriptedLLM` 是可复现的离线测试替身。本项目没有使用 LangGraph、CrewAI 或 LlamaIndex。
- **检索与引用**：`agentkit/rag.py` 按 Markdown 标题分块，组合 BM25、TF-IDF、RRF 融合和 MMR 去重；中英术语映射缓解中文查询与英文文档的词项差异。chunk 保存来源、章节与标识，引用可回查原文。
- **知识维护**：`knowledge.py` 先以 token 指纹查重，再比较最多 5 条相关笔记；真实模式调用模型判断语义重复、主题与关联。索引保留版本历史，并生成可被调研流程加载的 Markdown。
- **可观察性**：`agentkit/trace.py` 记录模型和工具调用。`groundedness` 是词汇证据覆盖的代理指标，不等于事实正确率。

内置公开技术语料的出处见 [`data/SOURCES.md`](data/SOURCES.md) 和 [`data/rag_docs/manifest.json`](data/rag_docs/manifest.json)。项目不会自动抓取网页。

## 验证与已有结果

```bash
python tests/smoke_standalone.py
python -m unittest discover -s tests
python evals/run_eval.py

# 以下命令会调用已配置的真实模型 API
python scripts/run_live_eval.py
python scripts/run_live_knowledge_eval.py
```

历史离线报告 [`evals/report.json`](evals/report.json) 中，10 个调研案例有 8 个通过，`recall@5 = 0.80`、`groundedness = 0.983`；这些数字属于确定性策略和当前语料。真实 DeepSeek 小样本报告 [`runs/live/report.json`](runs/live/report.json) 记录 3 个问题完成并产生引用，模型为 `deepseek-chat`；[`runs/live/knowledge_report.json`](runs/live/knowledge_report.json) 记录知识去重和关联的真实模型调用。小样本只能证明这些路径可运行，不能推断普遍稳定性。

## 代码导览

| 路径 | 作用 |
| --- | --- |
| [`projects/p1_research_agent/run_demo.py`](projects/p1_research_agent/run_demo.py) | 调研、添加与修订笔记的命令行入口 |
| [`projects/p1_research_agent/research_agent.py`](projects/p1_research_agent/research_agent.py) | 调研执行、模型选择和知识库接入 |
| [`projects/p1_research_agent/knowledge.py`](projects/p1_research_agent/knowledge.py) | 去重、主题、关联、版本管理 |
| [`projects/p1_research_agent/tools.py`](projects/p1_research_agent/tools.py) | 检索、阅读、依据核验与简报工具 |
| [`agentkit/`](agentkit/) | Agent 循环、模型适配、检索和轨迹组件 |
| [`docs/PROJECT_TECHNICAL_REPORT.md`](docs/PROJECT_TECHNICAL_REPORT.md) | 实现细节与技术边界 |

## 当前边界

知识库是单用户本地 Markdown + JSON 存储，没有并发写入锁、权限管理或可视化编辑界面。离线模式仅能做精确指纹去重和简单归类；语义重复判断依赖真实模型。最终简报仍需人工核对引文与原文，特别是多意图和语料未覆盖的问题。
