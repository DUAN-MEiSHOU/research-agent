"""Small, explicit real-model sample; never falls back to scripted policy."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agentkit import Tracer, load_api_llm, load_dotenv  # noqa: E402
from projects.p1_research_agent.research_agent import run_research  # noqa: E402

QUESTIONS = [
    "RAG 检索中的切块大小和重叠有什么取舍？",
    "MCP stdio transport 的主要约束是什么？",
    "MCP 授权流程有哪些安全注意事项？",
]


def main() -> int:
    load_dotenv()
    model = load_api_llm()
    if model is None:
        raise SystemExit("Live evaluation requires LLM_API_KEY and LLM_BASE_URL")
    out = ROOT / "runs" / "live"
    tracer = Tracer(out_dir=out, persist=True)
    cases = []
    for question in QUESTIONS:
        run = run_research(question, use_api=True, tracer=tracer)
        trace = tracer.traces[-1]
        model_names = []
        for span in trace.spans:
            if span.kind != "llm":
                continue
            output = json.loads(span.outputs) if isinstance(span.outputs, str) else span.outputs
            model_names.append(output.get("model") if isinstance(output, dict) else None)
        if not model_names or any(not m or m.startswith("scripted") for m in model_names):
            raise RuntimeError("Evaluation contained a missing or scripted model response")
        cases.append({"question": question, "status": run.status,
                      "citations": run.citations, "tool_calls": run.tool_calls,
                      "model": sorted(set(model_names)), "trace": str(out / f"{trace.run_id}.json")})
    report = {"mode": "live-model", "model_requested": model.model, "cases": cases,
              "completion_rate": sum(c["status"] == "done" for c in cases) / len(cases),
              "citation_rate": sum(c["citations"] > 0 for c in cases) / len(cases)}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
