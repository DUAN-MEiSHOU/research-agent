"""Tools for the research agent. All evidence comes from the local open-source corpus."""
from __future__ import annotations

import re
from typing import Any

from agentkit.rag import HybridRetriever, expansion_terms, groundedness, tokenize
from agentkit.tools import Tool, ToolRegistry


def build_registry(retriever: HybridRetriever, state: dict) -> ToolRegistry:
    """Return a fresh registry bound to this run's evidence store."""
    reg = ToolRegistry(allowed_permissions=("read",))

    def search_corpus(query: str, top_k: int = 5) -> dict:
        """Search the local MCP / Agent Skills / agent-engineering corpus. Use different query angles across rounds."""
        hits = retriever.search(query, top_k=top_k)
        round_no = len(state["rounds"]) + 1
        state["rounds"].append({"query": query, "top_k": top_k})
        seen = {h.chunk.chunk_id for h in state["hits"]}
        for h in hits:
            if h.chunk.chunk_id not in seen:
                state["hits"].append(h)
                seen.add(h.chunk.chunk_id)
        return {
            "round": round_no,
            "query": query,
            "new_evidence": len(hits),
            "total_evidence": len(state["hits"]),
            "results": [{"ref": len(state["hits"]) - len(hits) + i + 1,
                         "chunk_id": h.chunk.chunk_id,
                         "source": h.chunk.source_url,
                         "section": h.chunk.section,
                         "snippet": h.snippet} for i, h in enumerate(hits)],
        }

    def read_chunk(chunk_id: str) -> dict:
        """Read the full text of one retrieved chunk before citing it."""
        for h in state["hits"]:
            if h.chunk.chunk_id == chunk_id:
                return {"chunk_id": chunk_id, "source": h.chunk.source_url,
                        "section": h.chunk.section, "text": h.chunk.text[:4000]}
        return {"error": f"chunk '{chunk_id}' was not retrieved in this run"}

    def list_sources() -> dict:
        """List corpus statistics and the distinct source documents retrieved so far."""
        return {"corpus": retriever.corpus.stats(),
                "documents_seen": sorted({h.chunk.doc_id for h in state["hits"]}),
                "rounds": len(state["rounds"])}

    def verify_grounding(claim: str) -> dict:
        """Check what fraction of a claim's tokens are supported by retrieved evidence."""
        return {"claim": claim[:200], "groundedness": groundedness(claim, state["hits"]),
                "evidence_chunks": len(state["hits"])}

    def compose_brief(question: str, max_points: int = 4) -> dict:
        """Build an extractive, fully cited brief from retrieved chunks.

        It does NOT invent facts: each bullet is a real sentence from a real
        document, chosen by lexical overlap with the question, and carries a
        source reference. Under a real LLM this can be polished further.
        """
        q_tokens = set(tokenize(question + " " + " ".join(expansion_terms(question))))
        sentences: list[tuple[float, str, Any]] = []
        noise = re.compile(r"^(title|description|sidebar|icon|mode|label|status|keywords)\s*:", re.I)
        for h in state["hits"][:12]:
            for sent in re.split(r"(?<=[.!?。；])\s+|\n+", h.chunk.text):
                sent = sent.strip()
                if 35 < len(sent) < 320 and not noise.match(sent) and not sent.startswith("{"):
                    overlap = len(set(tokenize(sent)) & q_tokens)
                    if overlap >= 2:
                        sentences.append((overlap / (1 + len(sent) / 400), sent, h))
        sentences.sort(key=lambda x: -x[0])
        picked, used_docs = [], set()
        for score, sent, h in sentences:
            if h.chunk.chunk_id in used_docs:
                continue
            picked.append((sent, h))
            used_docs.add(h.chunk.chunk_id)
            if len(picked) >= max_points:
                break
        if not picked:
            picked = [(h.snippet, h) for h in state["hits"][:max_points]]
        citations = {h.chunk.chunk_id: i + 1 for i, (_, h) in enumerate(picked)}
        lines = [f"# 调研简报：{question}", "",
                 "## 关键发现（抽取自开源文档）", ""]
        for i, (sent, h) in enumerate(picked, 1):
            lines.append(f"{i}. {re.sub(r'[#*`>]', '', sent).strip()} **[{i}]**")
        lines += ["", "## 来源", ""]
        for i, (_, h) in enumerate(picked, 1):
            lines.append(f"[{i}] {h.chunk.label} — {h.chunk.source_url}")
        lines += ["", "## 检索诊断", "",
                  f"- 检索轮次：{len(state['rounds'])}；累计证据块：{len(state['hits'])}",
                  f"- 查询改写：双语术语桥接（{', '.join(expansion_terms(question)) or '无'}）",
                  f"- 答案 groundedness（词汇覆盖代理指标）：{groundedness(' '.join(s for s, _ in picked), state['hits'])}",
                  "", "> 本报告为抽取式简报，所有句子均来自真实开源文档；接入真实 LLM 后可做生成式综合。"]
        claim_text = " ".join(re.sub(r"[#*`>]", "", s).strip() for s, _ in picked)
        report = "\n".join(lines)
        state["report"] = report
        state["claim_text"] = claim_text
        state["citation_count"] = len(picked)
        # Measure faithfulness on the CLAIMS only, not on headings/URLs/boilerplate.
        return {"report": report, "citations": len(picked),
                "chunks_used": len(picked), "groundedness": groundedness(claim_text, state["hits"])}

    for fn in (search_corpus, read_chunk, list_sources, verify_grounding, compose_brief):
        reg.add(Tool(fn))
    return reg
