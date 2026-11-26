"""Eval suite for project 1. Reusable by `python evals/run_all.py`."""
from __future__ import annotations

from pathlib import Path

from agentkit.eval import EvalCase, EvalSuite
from projects.p1_research_agent.research_agent import run_research

HERE = Path(__file__).resolve().parent


def runner(case: EvalCase) -> dict:
    question = case.payload["question"]
    run = run_research(question, persist=False)
    gold = case.expected.get("gold_files", [])
    first_round_files = [h.chunk.doc_id for h in run.hits[:5]]
    ranks = [i + 1 for i, f in enumerate(first_round_files)
             if any(g in f for g in gold)]
    recall = 1.0 if ranks else 0.0
    mrr = 1.0 / ranks[0] if ranks else 0.0
    joined = " ".join(h.chunk.text.lower() for h in run.hits[:5])
    terms = case.expected.get("required_terms", [])
    term_cov = sum(1 for t in terms if t.lower() in joined) / max(1, len(terms))
    metrics = {
        "recall_at5": recall,
        "mrr": mrr,
        "groundedness": run.groundedness,
        "evidence_term_coverage": term_cov,
        "completion_rate": 1.0 if run.status == "done" else 0.0,
        "citation_rate": 1.0 if run.citations >= 3 else 0.0,
        "step_budget_rate": 1.0 if run.steps <= 9 else 0.0,
        "avg_tool_calls": float(run.tool_calls),
    }
    passed = (run.status == "done" and run.citations >= 3 and run.groundedness >= 0.3)
    return {"passed": passed, "metrics": metrics,
            "details": {"mode": run.mode, "steps": run.steps,
                        "citations": run.citations, "note": f"top1={first_round_files[0][:60] if first_round_files else '-'}"}}


def suite() -> EvalSuite:
    return EvalSuite.from_json("P1 · RAG 深度调研 Agent",
                               HERE / "eval_set.json", runner)
