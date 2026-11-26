# P1 调研 Agent 技术报告

更新日期：2026-11-20

## 项目概述

面向技术调研问题的本地 Agentic RAG。它在本地开源文档和用户笔记中检索证据，读取原文、检查依据，再输出带来源编号的 Markdown 简报。代码默认可离线运行；用 `--api` 才调用配置的模型。

## 技术栈与框架

| 层 | 当前实现 |
|---|---|
| 语言 | Python 3.10+；核心路径使用标准库 |
| Agent 控制流 | 项目自带 `agentkit.AgentLoop`，手写 ReAct 循环、工具调度、错误恢复与预算；不是 LangGraph/CrewAI |
| 模型适配 | `agentkit.llm.OpenAICompatibleLLM` 使用 `urllib` 调用 OpenAI Chat Completions 兼容端点；已用 DeepSeek 跑过真实模型轨迹 |
| 离线模型 | `ScriptedLLM` 是明确标注的确定性测试替身，不计作真实模型行为 |
| RAG | `agentkit.rag.Corpus`、BM25、TF-IDF、RRF 排名融合、MMR 去重；不依赖外部向量库 |
| 持久化 | Markdown 文档、JSON 知识索引、JSON trace；没有数据库服务 |
| 测试/评测 | `unittest`、项目 `eval_set.json`、检索指标与 HTML/JSON 报告 |

当前语料规模和项目目标适合本地混合检索。`LlamaIndex`、LangGraph、Qdrant 均未用于当前运行路径。

## 主要数据流

```mermaid
flowchart TD
    Q[问题] --> L[AgentLoop]
    L --> T[模型选择工具]
    T --> S[search_corpus]
    S --> R[HybridRetriever: BM25 + TF-IDF + RRF + MMR]
    R --> C[(内置文档 + 用户笔记 Markdown)]
    L --> RC[read_chunk]
    L --> VG[verify_grounding]
    L --> CB[compose_brief]
    CB --> O[带引用简报]
    L --> TR[JSON trace]
```

Agent 的工具由 `projects/p1_research_agent/tools.py` 注册。正常任务会搜索不同角度、读取候选 chunk、核验主张并整理简报；具体工具次序由真实模型决定，离线策略用于可重复回归。工具执行权限限于本地读取和简报生成。

## 功能实现

### 1. 本地混合检索与引用

- `agentkit/rag.py` 按 Markdown 标题切分为 chunk，保留文档 ID、标题、章节、起始行和来源 URL。
- 检索将 BM25 与 TF-IDF 排名用 Reciprocal Rank Fusion 合并，再用相似度过滤冗余 chunk。
- `TERM_MAP` 将常见中文 Agent / MCP 术语桥接到英文语料词项；中英文 tokenization 分开处理。
- `search_corpus` 保存每轮查询与命中，`read_chunk` 只允许读取当前运行检索到的 chunk。
- `compose_brief` 从命中内容选取原文句子并映射 `[n]` 来源；词汇覆盖 `groundedness` 是代理指标，不等于事实正确率。

### 2. 用户知识维护

`projects/p1_research_agent/knowledge.py` 管理用户笔记，文件保存于 `data/rag_docs/user__<id>.md`，`index.json` 保存主题、关联、版本和历史。用户笔记在引用中使用 `user-note://`，不会伪装成官方来源。

- `--learn TITLE CONTENT` 添加笔记；本地 token 指纹先识别相同内容。
- 加 `--api` 时，DeepSeek 对候选笔记做语义重复判断、主题归类和跨主题关联。缺少模型配置时由 CLI 拒绝真实模式，不把离线模式说成语义判断。
- `--update NOTE_ID CONTENT` 更新笔记，先检查是否与其他笔记重复，旧版本保留在 `index.json`，原 Markdown 文档覆盖更新并刷新进程内检索器。
- 该索引是单用户本地文件存储；没有多进程锁、权限管理、知识审核 UI 或自动冲突合并。

### 3. 模型、预算和轨迹

真实模式必须显式使用 `--api`。模型仍遵循同一 `BaseLLM.chat` 接口；真实轨迹在 `runs/*.json` 记录模型、LLM span、工具调用、耗时与 token 用量。离线和真实模式使用不同工具调用预算，避免安静地切换执行模式。

## 启动方式

在项目目录准备 `.env`：

```env
LLM_API_KEY=你的DeepSeek密钥
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

```powershell
# 离线确定性执行
python projects/p1_research_agent/run_demo.py "MCP 授权流程有哪些安全注意事项"

# 真实 DeepSeek 执行
python projects/p1_research_agent/run_demo.py --api "MCP 授权流程有哪些安全注意事项"

# 加入和修订用户笔记
python projects/p1_research_agent/run_demo.py --learn "RAG 切块" "按标题分块并保留重叠窗口"
python projects/p1_research_agent/run_demo.py --update <note_id> "更新后的知识内容"

# 真实调研与知识维护评测
python scripts/run_live_eval.py
python scripts/run_live_knowledge_eval.py
```

## 代码入口

| 功能 | 文件 |
|---|---|
| 主调研入口、模型选择、预算 | `projects/p1_research_agent/research_agent.py` |
| 本地知识添加、去重、关联、版本 | `projects/p1_research_agent/knowledge.py` |
| 工具定义 | `projects/p1_research_agent/tools.py` |
| ReAct loop 与模型接口 | `agentkit/loop.py`、`agentkit/llm.py` |
| 加载、分块、索引、检索 | `agentkit/rag.py` |
| Trace | `agentkit/trace.py` |

## 验证与边界

`tests/smoke_standalone.py` 验证独立运行与引用输出；`tests/test_knowledge.py` 验证重复笔记和更新历史；`scripts/run_live_eval.py` 与 `scripts/run_live_knowledge_eval.py` 生成显式标注为 `live-model` 的模型轨迹。现有真实样本数量很小，只能证明这些具体样本的链路可运行，不足以推断普遍正确率或稳定性。

系统不会自动抓取网页或把用户笔记当作权威资料。离线简报偏抽取式；真实模型可能改变工具顺序和总结质量，因此应同时检查引用与原文。语料扩容、多用户并发或需要语义向量召回时，才考虑把文档存储与检索层替换成 LlamaIndex/Qdrant 等实现。
