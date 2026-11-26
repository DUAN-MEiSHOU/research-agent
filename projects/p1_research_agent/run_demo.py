#!/usr/bin/env python3
"""CLI demo for project 1.

    python projects/p1_research_agent/run_demo.py "MCP 授权流程和安全注意事项是什么？"
    python projects/p1_research_agent/run_demo.py --api "..."   # use a real LLM endpoint
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from projects.p1_research_agent.research_agent import learn_note, run_research, update_note  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="*", help="research question (Chinese or English)")
    ap.add_argument("--api", action="store_true", help="force a live OpenAI-compatible LLM")
    ap.add_argument("--save", action="store_true", help="write the brief to evals/reports/")
    ap.add_argument("--learn", metavar="TITLE", help="store and organize a user note; positional text is its content")
    ap.add_argument("--update", metavar="NOTE_ID", help="update an existing note; positional text is its new content")
    args = ap.parse_args()
    if args.update:
        import json
        print(json.dumps(update_note(args.update, " ".join(args.question)), ensure_ascii=False, indent=2))
        return 0
    if args.learn:
        import json
        print(json.dumps(learn_note(args.learn, " ".join(args.question), use_api=args.api),
                         ensure_ascii=False, indent=2))
        return 0
    question = " ".join(args.question) or "MCP 的授权流程和安全注意事项是什么？"
    run = run_research(question, use_api=args.api)
    print("=" * 78)
    print(f"MODE={run.mode}  STATUS={run.status}  STEPS={run.steps}  "
          f"TOOL_CALLS={run.tool_calls}  CITATIONS={run.citations}  "
          f"GROUNDEDNESS={run.groundedness}")
    print("=" * 78)
    print(run.report)
    print("\n--- retrieval rounds ---")
    for i, r in enumerate(run.rounds, 1):
        print(f"  {i}. {r['query'][:100]}")
    print("\n--- trace totals ---")
    for k, v in run.trace_summary.items():
        print(f"  {k}: {v}")
    if args.save:
        out = ROOT / "evals" / "reports" / "research_brief.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(run.report + "\n\n" +
                       "\n".join(f"- round {i}: {r['query']}" for i, r in enumerate(run.rounds, 1)) +
                       "\n\n### Trace\n```\n" + str(run.trace_summary) + "\n```\n",
                       encoding="utf-8")
        print(f"\nSaved to {out}")
    return 0 if run.status == "done" else 1


if __name__ == "__main__":
    sys.exit(main())
