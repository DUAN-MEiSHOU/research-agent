"""Exercise note deduplication and organization with a real model."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agentkit import load_api_llm, load_dotenv  # noqa: E402
from agentkit.llm import BaseLLM  # noqa: E402
from projects.p1_research_agent.knowledge import KnowledgeBase  # noqa: E402


class RecordingModel(BaseLLM):
    def __init__(self, model):
        self.model = model
        self.calls = []

    def chat(self, messages, **kwargs):
        response = self.model.chat(messages, **kwargs)
        self.calls.append({"model": response.model, "messages": messages,
                           "response": response.content, "usage": response.usage})
        return response


def main() -> int:
    load_dotenv()
    model = load_api_llm()
    if model is None:
        raise SystemExit("Live knowledge evaluation requires LLM_API_KEY and LLM_BASE_URL")
    recording = RecordingModel(model)
    with tempfile.TemporaryDirectory() as directory:
        kb = KnowledgeBase(Path(directory), recording)
        results = [
            kb.add("RAG 切块", "把长文档按标题拆成小段，并保留少量重叠文本，以减少上下文断裂。"),
            kb.add("RAG 文档分块", "按标题把长文档拆为较短片段，相邻片段保留部分重叠，避免语境丢失。"),
            kb.add("RAG 检索", "检索时应同时记录片段对应的原文来源，便于核对引用。"),
        ]
        notes = [{"id": n["id"], "title": n["title"], "topic": n["topic"],
                  "related": n["related"]} for n in kb.list_notes()]
    if not recording.calls or any(c["model"].startswith("scripted") for c in recording.calls):
        raise RuntimeError("No real-model classification call was recorded")
    report = {"mode": "live-model", "model": model.model, "results": results,
              "notes": notes, "calls": recording.calls}
    out = ROOT / "runs" / "live" / "knowledge_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"model": model.model, "results": results, "notes": notes,
                      "model_calls": len(recording.calls), "trace": str(out)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
