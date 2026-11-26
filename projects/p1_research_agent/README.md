# P1 · 带引用的深度调研 Agent（Agentic RAG）

> **当前实现说明（2026-11-20）**：知识库支持添加、语义查重、关联和按 ID 更新；离线使用确定性策略，真实模型须显式传 `--api`。技术栈、框架、逐项实现和复现细节见 [`docs/PROJECT_TECHNICAL_REPORT.md`](../../docs/PROJECT_TECHNICAL_REPORT.md)。

> 真实工作流：给一个技术问题 → 拆解检索角度 → 多轮检索本地开源语料 → 阅读原文 → 校验依据 → 输出**每条结论都带 [n] 来源**的简报。

## 为什么是它

面试里最容易被追问的 RAG 问题不是"你用了哪个向量库"，而是：**引用怎么保证不编造、检索失败怎么办、怎么量化效果**。这个项目把三件事都做成了可运行、可测量的代码。

| 关注点 | 实现 |
|---|---|
| 控制流 | `agentkit.AgentLoop` 手写 ReAct 循环，模型自主决定检索几轮、读哪段、何时收尾；`max_steps=9` / `max_tool_calls=8` 双预算 |
| 检索 | BM25 + TF-IDF 余弦 → RRF 融合 → MMR 去冗余；heading-aware 分块（900 字符 / 120 overlap） |
| 跨语言 | 中文问题经 `TERM_MAP` 双语术语桥接改写为英文检索词；修复了中文文档稀缺导致的 IDF 偏置 |
| 可溯源 | 每个 chunk 保留 `source_url` / `section` / `chunk_id`，引用编号可反查原始 GitHub 文件 |
| 防幻觉 | 离线模式输出**抽取式**简报：每条结论都是文档中的真实句子，不生成新事实；`groundedness` 量化结论被证据覆盖的比例 |
| 防注入 | 工具返回用 `<tool_output>` 包裹并截断；文档在系统提示里被明确声明为 DATA |

## 数据（真实开源语料，非编造）

`data/rag_docs/` 共 30 篇文档 / 420 个 chunk / 约 20.6 万字符，由 `scripts/fetch_data.py` 通过 GitHub REST API 抓取，每篇文件头部带原始 URL：

- MCP 官方规范 `modelcontextprotocol/modelcontextprotocol` · 2026-07-28 版本（授权、安全、传输、模式、架构、changelog）
- `anthropics/skills` 生态中的 `agent_skills_spec.md`、`mcp-builder/SKILL.md`
- Anthropic《Building Effective Agents》中英整理（`qfc-network/ai-infra`）
- Hugging Face Agents Course Unit 1 章节
- LangChain `deepagents` 官方 `examples/text-to-sql-agent` 文档

许可证与出处见 [`data/SOURCES.md`](../../data/SOURCES.md) 和 [`docs/DATA_SOURCES.md`](../../docs/DATA_SOURCES.md)。

## 运行

```bash
# 零依赖、零 API key，离线可跑
python projects/p1_research_agent/run_demo.py "MCP 的授权流程和安全注意事项是什么？"

# 保存简报到 evals/reports/
python projects/p1_research_agent/run_demo.py "stdio transport 工作原理" --save

# 接真实模型：复制 .env.example 为 .env 填 LLM_API_KEY（DeepSeek/OpenAI/Ollama 均可）
python projects/p1_research_agent/run_demo.py --api "workflow 和 agent 的区别"

# 评测
python evals/run_all.py
```

离线模式使用 `ScriptedLLM`——一个**确定性策略替身**，它真实地走完整个 agent loop、调用真实工具、产生真实 trace，只是把"下一步调用哪个工具"写成可读代码。这是可复现评测（test double）的做法，不是把结果硬编码。切换 `--api` 只替换 LLM 对象，循环与工具完全不变。

## 架构

```mermaid
flowchart TD
    Q[用户问题] --> L[AgentLoop 手写循环]
    L -->|第1轮| S1[search_corpus 原问题]
    L -->|第2轮| S2[search_corpus 英文术语改写]
    L --> R[read_chunk 读原文]
    L --> V[verify_grounding 依据校验]
    L --> C[compose_brief 抽取式带引用简报]
    S1 --> IDX[HybridRetriever BM25+TFIDF+RRF]
    S2 --> IDX
    IDX --> CORPUS[(30 篇开源文档 / 420 chunks)]
    R --> CORPUS
    C --> OUT[Markdown 简报 + 来源清单]
    L --> TRACE[(runs/*.json 轨迹)]
```

## 评测结果（离线确定性模式，`evals/report.html`）

| 指标 | 数值 | 说明 |
|---|---|---|
| recall@5 | 0.80 | 10 个问题中 8 个在首轮 top-5 命中正确文档 |
| MRR | 0.80 | |
| evidence_term_coverage | 0.85 | 答案所需术语在证据中出现的比例 |
| groundedness | 0.983 | 结论句词汇被检索证据覆盖的比例（faithfulness 代理指标） |
| completion_rate | 1.00 | 无一步超限、无死循环 |
| citation_rate | 0.80 | ≥3 条引用的比例 |
| avg_tool_calls | 5.0 | 每次调研固定 5 次工具调用 |

**故意保留的失败案例**（不做数据美化）：
- `r09_changelog_hard`「MCP 2026-07-28 版本有哪些变更」——口语化中文 + 日期型意图，改写词没有命中 `changelog.mdx`；
- `r08_injection_least_privilege`——跨语料多意图，证据句少于 3 条，系统选择**少引用**而不是编造引用，这本身是正确的 abstention 行为。

改进方向：LLM query decomposition（把多意图问题拆成子查询）、cross-encoder rerank、多语 embedding（BGE-M3）、把 `groundedness` 换成 LLM-as-judge 并做人工校准。

## 面试怎么讲

- **30 秒**："一个带引用的技术调研 Agent。30 篇真实开源文档做混合检索，手写 agent loop 控制多轮检索和停止条件，结论句必须来自检索证据，用 recall@5 和 groundedness 量化。"
- **5 分钟**：先讲 workflow vs agent 的取舍（这里为什么用 agent：检索轮次和角度无法预先确定）；再画 loop 与预算；然后讲检索的三个工程细节（RRF、双语改写、IDF 语言偏置修复）；最后讲评测与两个失败案例，以及"证据不足时宁可少引用"的设计。
- **高频追问**："为什么不用向量库？" → 语料 420 chunks，BM25+TF-IDF 在零依赖下足够，`HybridRetriever` 接口已按可替换设计；上生产换 BGE + Qdrant 只改一个类。"groundedness 靠谱吗？" → 它是词覆盖代理指标，只能证明有证据、不能证明因果正确，所以线上还需要 LLM-as-judge + 人工抽检校准。
# 新增：用户知识主动维护与真实模型验证

更新已有笔记：`python projects/p1_research_agent/run_demo.py --update <note_id> "修订后的知识"`。
旧内容会保存在 `index.json` 的历史版本中，检索文档更新后立即重建索引。

提交知识：`python projects/p1_research_agent/run_demo.py --learn "RAG 切块" "按标题分段并保留重叠窗口"`。配置真实模型后加 `--api`，将对相近笔记做语义查重与主题归类。笔记存为 `data/rag_docs/user__*.md`，原始来源标为 `user-note://`，与官方资料区分。离线模式仅做精确查重和简单归类。

真实模型小样本评测：配置 `.env` 的 `LLM_API_KEY`、`LLM_BASE_URL` 和 `LLM_MODEL` 后运行 `python scripts/run_live_eval.py`。轨迹与报告写入 `runs/live/`；历史 `evals/report.json` 只代表离线脚本策略。

