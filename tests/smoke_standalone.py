#!/usr/bin/env python3
"""Standalone smoke test for P1 · 带引用的 RAG 深度调研 Agent.

Check bodies are copied verbatim from the whole-portfolio tests/smoke_test.py.
Only the DATA section and the project under test are narrowed to this package.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CHECKS: list[tuple[str, bool, str]] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(condition), detail))
    print(f"  [{'OK' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def main() -> int:
    print("DATA")
    for rel in ['data/rag_docs']:
        p = ROOT / rel
        check(f"{rel} exists", p.exists(),
              f"{len(list(p.glob('*')))} files" if p.is_dir()
              else f"{p.stat().st_size} B" if p.exists() else "")

    print()
    print("P1 research agent")
    from projects.p1_research_agent.research_agent import run_research
    r1 = run_research("MCP 授权流程和安全注意事项", persist=False)
    check("status=done", r1.status == "done")
    check("cited brief", r1.citations >= 3 and "[1]" in r1.report)
    check("real sources", "github.com" in r1.report)

    print("\n" + "=" * 60)
    ok = sum(1 for _, c, _ in CHECKS if c)
    print(f"SMOKE TEST (standalone): {ok}/{len(CHECKS)} checks passed")
    return 0 if ok == len(CHECKS) else 1


if __name__ == "__main__":
    sys.exit(main())
